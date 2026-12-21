"""End-to-end tests: the real CLI against the mini-dataset fixture."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "mini-dataset"

FIX_ALL_STUB = "import sys\nsys.stdout.write('def f():\\n    return 42\\n')\n"

MIXED_STUB = """import sys

FIXES = {
    "py-0001": "def f():\\n    return 42\\n",
    "py-0002": "def f():\\n    return 7\\n",
    "py-0003": "def f():\\n    while True:\\n        pass\\n",
    "py-0004": "def f():\\n    return 42\\n",
    "py-0005": "def f():\\n    return 8\\n",
}

text = sys.stdin.read()
for task_id, fix in FIXES.items():
    if "(" + task_id + ")" in text:
        sys.stdout.write(fix)
        break
"""


def run_mini_dataset_cli(tmp_path, tool, stub_source, extra_args=()):
    """Copy the mini-dataset fixture into tmp_path and run the real CLI there."""
    shutil.copytree(FIXTURE_DIR, tmp_path / "datasets" / "mini-dataset")
    stub_path = tmp_path / "stub.py"
    stub_path.write_text(stub_source)
    env = {**os.environ, "TRACEBENCH_TRACEBACK_CMD": f"{sys.executable} {stub_path}"}
    command = [sys.executable, "-m", "tracebench.cli", "run", "--tool", tool,
               "--dataset", "mini-dataset", *extra_args]
    return subprocess.run(
        command,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=300,
        env=env,
    )


def read_report(tmp_path):
    """Load the JSON report the CLI wrote under tmp_path."""
    report_path = tmp_path / "reports" / "traceback-mini-dataset.json"
    return json.loads(report_path.read_text())


def test_happy_path_all_tasks_pass(tmp_path):
    completed = run_mini_dataset_cli(tmp_path, "traceback", FIX_ALL_STUB)
    assert completed.returncode == 0
    report = read_report(tmp_path)
    assert all(result["passed"] for result in report["results"])
    assert set(report["pass_rate_by_class"].values()) == {1.0}
    manifests = list((tmp_path / "runs").glob("*/manifest.json"))
    assert len(manifests) == 1


def test_mixed_results_match_expected_per_task_scores(tmp_path):
    completed = run_mini_dataset_cli(tmp_path, "traceback", MIXED_STUB)
    # Task failures are data, not harness errors: the run still exits 0.
    assert completed.returncode == 0
    report = read_report(tmp_path)
    by_id = {result["task_id"]: result for result in report["results"]}
    assert by_id["py-0001"]["passed"] is True
    assert by_id["py-0002"]["passed"] is False
    assert by_id["py-0003"]["error"] == "timeout"
    assert by_id["py-0004"]["passed"] is True
    assert by_id["py-0005"]["passed"] is False
    assert report["pass_rate_by_class"] == {"logic": 1.0, "off-by-one": 0.0}


def test_unknown_tool_adapter_exits_nonzero_with_options(tmp_path):
    completed = subprocess.run(
        [sys.executable, "-m", "tracebench.cli", "run", "--tool", "bogus",
         "--dataset", "mini-dataset"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode != 0
    assert "baseline" in completed.stderr
    assert "traceback" in completed.stderr


def score_rows(report):
    """Return the comparable score fields of every result in a report."""
    return [
        (row["task_id"], row["passed"], row["score"], row["error"])
        for row in report["results"]
    ]


def test_determinism_two_identical_runs(tmp_path):
    run1 = tmp_path / "run1"
    run2 = tmp_path / "run2"
    first = run_mini_dataset_cli(run1, "traceback", MIXED_STUB)
    second = run_mini_dataset_cli(run2, "traceback", MIXED_STUB)
    assert first.returncode == 0 and second.returncode == 0
    report1 = json.loads(
        (run1 / "reports" / "traceback-mini-dataset.json").read_text()
    )
    report2 = json.loads(
        (run2 / "reports" / "traceback-mini-dataset.json").read_text()
    )
    assert score_rows(report1) == score_rows(report2)
    assert report1["pass_rate_by_class"] == report2["pass_rate_by_class"]


def test_workers_four_matches_serial_run(tmp_path):
    serial_dir = tmp_path / "serial"
    workers_dir = tmp_path / "workers"
    serial = run_mini_dataset_cli(serial_dir, "traceback", MIXED_STUB)
    parallel = run_mini_dataset_cli(
        workers_dir, "traceback", MIXED_STUB, ("--workers", "4")
    )
    assert serial.returncode == 0 and parallel.returncode == 0
    serial_report = json.loads(
        (serial_dir / "reports" / "traceback-mini-dataset.json").read_text()
    )
    parallel_report = json.loads(
        (workers_dir / "reports" / "traceback-mini-dataset.json").read_text()
    )
    assert score_rows(serial_report) == score_rows(parallel_report)
    assert serial_report["pass_rate_by_class"] == parallel_report["pass_rate_by_class"]