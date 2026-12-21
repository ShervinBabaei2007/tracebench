"""Subprocess execution helpers giving TraceBench its Level 1 process isolation."""

import re
import resource
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_WALL_SECONDS = 120
MEMORY_LIMIT_MB = 512
MAX_OUTPUT_CHARS = 1024 * 1024
ISOLATION_LEVEL = "level-1"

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


def _apply_memory_limit():
    limit = MEMORY_LIMIT_MB * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))


def _cap_output(completed):
    """Cap captured streams at the per-task output limit."""
    for stream in ("stdout", "stderr"):
        value = getattr(completed, stream, None)
        if value is not None and len(value) > MAX_OUTPUT_CHARS:
            setattr(completed, stream, value[:MAX_OUTPUT_CHARS])
            completed.truncated = True
    return completed


def _run_isolated(files, argv, timeout):
    """Write files into a fresh temp directory and run argv under the limits."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        for name, content in files.items():
            (tmp_path / name).write_text(content, encoding="utf-8")
        completed = subprocess.run(
            argv,
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=min(timeout, MAX_WALL_SECONDS),
            preexec_fn=_apply_memory_limit,
        )
        return _cap_output(completed)


def run_pytest_on_solution(test_source, solution_source, timeout, unsafe=False):
    """Run a hidden test against solution code in an isolated subprocess."""
    _ensure_safe(solution_source, unsafe)
    files = {"solution.py": solution_source, "test_fix.py": test_source}
    argv = [sys.executable, "-m", "pytest", "test_fix.py", "-q"]
    return _run_isolated(files, argv, timeout)


def run_python_script(source, timeout, unsafe=False):
    """Run Python source as a script in an isolated subprocess."""
    _ensure_safe(source, unsafe)
    return _run_isolated({"script.py": source}, [sys.executable, "script.py"], timeout)