"""Scale test: 1000 synthetic tasks complete with bounded memory."""

# The run takes minutes (1000 hidden-test subprocesses), so the tier is
# marked 'load' and run with 'make test-load' instead of the default suite.

import json
import os
import resource
import subprocess
import sys

import pytest

from make_synthetic import write_dataset

STUB_SOURCE = "import sys\nsys.stdout.write('def f():\\n    return 42\\n')\n"


def peak_memory_mb():
    """Return this process's peak RSS in MiB, or None where unmeasurable."""
    if not hasattr(resource, "getrusage"):
        return None
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        return usage / (1024 * 1024)
    return usage / 1024


@pytest.mark.load
def test_load_1000_tasks_completes_with_bounded_memory(tmp_path):
    dataset_dir = tmp_path / "datasets" / "synthetic-v1"
    write_dataset(dataset_dir, 1000)

    stub_path = tmp_path / "stub.py"
    stub_path.write_text(STUB_SOURCE)
    env = {**os.environ, "TRACEBENCH_TRACEBACK_CMD": f"{sys.executable} {stub_path}"}
    completed = subprocess.run(
        [sys.executable, "-m", "tracebench.cli", "run", "--tool", "traceback",
         "--dataset", "synthetic-v1"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=1800,
        env=env,
    )
    assert completed.returncode == 0, completed.stderr

    report_path = tmp_path / "reports" / "traceback-synthetic-v1.json"
    report = json.loads(report_path.read_text())
    assert len(report["results"]) == 1000
    assert all(result["passed"] for result in report["results"])

    peak = peak_memory_mb()
    if peak is None:
        print("memory assert skipped: resource.getrusage unavailable here")
    else:
        assert peak < 500, f"peak memory {peak:.0f} MB exceeds 500 MB"