"""Tests for the runner: normal runs, crashes, timeouts, unsafe code, excerpts."""

from functools import partial

from tracebench import safety
from tracebench.models import Dataset, Task
from tracebench.runner import run_dataset
from tracebench.scorers import deterministic

HIDDEN_TEST = "import solution\n\n\ndef test_f():\n    assert solution.f() == 42\n"
FIXED = "def f():\n    return 42\n"


class StubAdapter:
    """Return canned outputs keyed by task id; values may be exceptions."""

    name = "stub"

    def __init__(self, outputs):
        self.outputs = outputs

    def solve(self, task):
        output = self.outputs[task.task_id]
        if isinstance(output, Exception):
            raise output
        return output


def build_fixture(tmp_path, timeouts=(30, 30)):
    """Return a two-task dataset with hidden tests written under tmp_path."""
    tasks = []
    for index, task_id in enumerate(("py-0001", "py-0002"), start=1):
        dir_name = f"task-{index:04d}"
        test_path = tmp_path / "hidden-tests" / dir_name / "test_fix.py"
        test_path.parent.mkdir(parents=True, exist_ok=True)
        test_path.write_text(HIDDEN_TEST)
        tasks.append(Task(
            task_id=task_id,
            language="python",
            error_class="logic",
            prompt="Make f return 42.",
            broken_code="def f():\n    return 0\n",
            hidden_test_path=f"hidden-tests/{dir_name}/test_fix.py",
            max_seconds=timeouts[index - 1],
            notes="",
        ))
    return Dataset(version="fixture-v1", tasks=tasks)


def test_normal_run_records_one_result_per_task(tmp_path, capsys):
    dataset = build_fixture(tmp_path)
    adapter = StubAdapter({"py-0001": FIXED, "py-0002": FIXED})
    scorer = partial(deterministic.test_pass, dataset_root=tmp_path)
    results = run_dataset(dataset, adapter, scorer)
    assert [result.task_id for result in results] == ["py-0001", "py-0002"]
    assert all(result.passed for result in results)
    progress = capsys.readouterr().out
    assert "[1/2] py-0001 ... pass" in progress
    assert "[2/2] py-0002 ... pass" in progress


def test_adapter_crash_is_recorded_and_run_continues(tmp_path):
    dataset = build_fixture(tmp_path)
    adapter = StubAdapter({"py-0001": ValueError("boom"), "py-0002": FIXED})
    scorer = partial(deterministic.test_pass, dataset_root=tmp_path)
    results = run_dataset(dataset, adapter, scorer)
    assert "adapter crashed: ValueError: boom" == results[0].error
    assert results[0].score == 0.0
    assert not results[0].passed
    assert results[1].passed


def test_timeout_is_recorded_and_run_continues(tmp_path):
    dataset = build_fixture(tmp_path, timeouts=(1, 30))
    adapter = StubAdapter({
        "py-0001": "def f():\n    while True:\n        pass\n",
        "py-0002": FIXED,
    })
    scorer = partial(deterministic.test_pass, dataset_root=tmp_path)
    results = run_dataset(dataset, adapter, scorer)
    assert results[0].error == "timeout"
    assert not results[0].passed
    assert results[1].passed


def test_unsafe_import_is_recorded_and_run_continues(tmp_path):
    dataset = build_fixture(tmp_path)
    adapter = StubAdapter({
        "py-0001": "import os\n\n\ndef f():\n    return 42\n",
        "py-0002": FIXED,
    })
    scorer = partial(deterministic.test_pass, dataset_root=tmp_path)
    results = run_dataset(dataset, adapter, scorer)
    assert results[0].error.startswith("unsafe_import")
    assert results[1].passed


def test_undecided_scorer_is_recorded_and_run_continues(tmp_path):
    dataset = build_fixture(tmp_path)
    adapter = StubAdapter({"py-0001": FIXED, "py-0002": FIXED})
    results = run_dataset(dataset, adapter, deterministic.test_pass)
    assert results[0].error.startswith("undecided")
    assert results[1].error.startswith("undecided")


def test_output_excerpt_is_capped_at_500_chars(tmp_path):
    dataset = build_fixture(tmp_path)
    adapter = StubAdapter({"py-0001": "x = 1\n" * 400, "py-0002": FIXED})
    scorer = partial(deterministic.test_pass, dataset_root=tmp_path)
    results = run_dataset(dataset, adapter, scorer)
    assert len(results[0].output_excerpt) == 500
    assert not results[0].passed


def test_workers_run_matches_serial_results(tmp_path):
    dataset = build_fixture(tmp_path)
    adapter = StubAdapter({"py-0001": FIXED, "py-0002": FIXED})
    scorer = partial(deterministic.test_pass, dataset_root=tmp_path)
    serial = run_dataset(dataset, adapter, scorer, workers=1)
    parallel = run_dataset(dataset, adapter, scorer, workers=2)
    key = lambda result: (result.task_id, result.passed, result.score)
    assert [key(result) for result in serial] == [key(result) for result in parallel]


def test_runs_repeats_each_task_consecutively(tmp_path):
    dataset = build_fixture(tmp_path)
    adapter = StubAdapter({"py-0001": FIXED, "py-0002": FIXED})
    scorer = partial(deterministic.test_pass, dataset_root=tmp_path)
    results = run_dataset(dataset, adapter, scorer, runs=2)
    assert [result.task_id for result in results] == [
        "py-0001", "py-0001", "py-0002", "py-0002",
    ]
    assert all(result.passed for result in results)


def test_truncated_flag_set_when_output_exceeds_cap(tmp_path):
    dataset = build_fixture(tmp_path)
    huge = "x = 1\n" * (safety.MAX_OUTPUT_CHARS // 6 + 10)
    adapter = StubAdapter({"py-0001": huge, "py-0002": FIXED})
    scorer = partial(deterministic.test_pass, dataset_root=tmp_path)
    results = run_dataset(dataset, adapter, scorer)
    assert results[0].truncated is True
    assert len(results[0].output_excerpt) == 500
    assert results[1].truncated is False