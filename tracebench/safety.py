"""Subprocess and container execution helpers giving TraceBench its isolation."""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_WALL_SECONDS = 120
MEMORY_LIMIT_MB = 512
MAX_OUTPUT_CHARS = 1024 * 1024
CONTAINER_IMAGE = "tracebench-runner:latest"
CONTAINER_DOCKERFILE = Path("docker/Dockerfile.runner")

DANGEROUS_MODULES = frozenset({
    "ctypes",
    "http",
    "importlib",
    "multiprocessing",
    "os",
    "pickle",
    "shutil",
    "socket",
    "subprocess",
    "sys",
    "urllib",
})


class UnsafeImportError(Exception):
    """Raised when code imports a dangerous module without opt-in."""


def find_dangerous_imports(code):
    """Return the sorted dangerous module names imported by the code."""
    found = set()
    pattern = r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)"
    for match in re.finditer(pattern, code, re.M):
        root = match.group(1).split(".")[0]
        if root in DANGEROUS_MODULES:
            found.add(root)
    return sorted(found)


def _ensure_safe(source_code, unsafe):
    """Refuse to run code importing dangerous modules without opt-in."""
    if unsafe:
        return
    dangerous = find_dangerous_imports(source_code)
    if dangerous:
        raise UnsafeImportError(f"imports dangerous modules: {', '.join(dangerous)}")


def _bootstrap_source(kind):
    """Return a bootstrap script that applies the memory limit before running."""
    limit = MEMORY_LIMIT_MB * 1024 * 1024
    header = (
        "import resource, sys\n"
        f"resource.setrlimit(resource.RLIMIT_AS, ({limit}, {limit}))\n"
    )
    if kind == "pytest":
        return header + "import pytest\nsys.exit(pytest.main(sys.argv[1:]))\n"
    return header + "import runpy\nrunpy.run_path('script.py', run_name='__main__')\n"


def _cap_output(completed):
    """Cap captured streams at the per-task output limit."""
    for stream in ("stdout", "stderr"):
        value = getattr(completed, stream, None)
        if value is not None and len(value) > MAX_OUTPUT_CHARS:
            setattr(completed, stream, value[:MAX_OUTPUT_CHARS])
            completed.truncated = True
    return completed


def _write_files(tmp_path, files):
    """Write every file into the temporary directory."""
    for name, content in files.items():
        (tmp_path / name).write_text(content, encoding="utf-8")


def _run_isolated(files, argv, timeout):
    """Write files into a fresh temp directory and run argv under the limits."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        _write_files(tmp_path, files)
        completed = subprocess.run(
            argv,
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=min(timeout, MAX_WALL_SECONDS),
        )
        return _cap_output(completed)


def docker_available():
    """Return True when a Docker daemon answers within the probe timeout."""
    if shutil.which("docker") is None:
        return False
    try:
        completed = subprocess.run(["docker", "info"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return completed.returncode == 0


def isolation_ready():
    """Return True when Docker and the runner image are both available."""
    if not docker_available():
        return False
    try:
        probe = subprocess.run(
            ["docker", "image", "inspect", CONTAINER_IMAGE],
            capture_output=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return probe.returncode == 0


def _run_in_container(files, argv, timeout):
    """Write files into a temp directory and run argv in an isolated container."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        _write_files(tmp_path, files)
        command = [
            "docker", "run", "--rm",
            "--network=none",
            f"--memory={MEMORY_LIMIT_MB}m",
            "-v", f"{tmp_path}:/work:ro",
            "-w", "/work",
            CONTAINER_IMAGE,
            *argv,
        ]
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=min(timeout, MAX_WALL_SECONDS),
        )
        return _cap_output(completed)


def run_pytest_on_solution(test_source, solution_source, timeout, unsafe=False,
                           isolation=1):
    """Run a hidden test against solution code in an isolated subprocess."""
    _ensure_safe(solution_source, unsafe)
    files = {"solution.py": solution_source, "test_fix.py": test_source}
    if isolation == 2:
        argv = ["python", "-m", "pytest", "test_fix.py", "-q", "-p", "no:cacheprovider"]
        return _run_in_container(files, argv, timeout)
    files["_bootstrap.py"] = _bootstrap_source("pytest")
    argv = [sys.executable, "_bootstrap.py", "test_fix.py", "-q"]
    return _run_isolated(files, argv, timeout)


def run_python_script(source, timeout, unsafe=False, isolation=1):
    """Run Python source as a script in an isolated subprocess."""
    _ensure_safe(source, unsafe)
    if isolation == 2:
        return _run_in_container({"script.py": source},
                                 ["python", "script.py"], timeout)
    files = {"script.py": source, "_bootstrap.py": _bootstrap_source("script")}
    return _run_isolated(files, [sys.executable, "_bootstrap.py"], timeout)