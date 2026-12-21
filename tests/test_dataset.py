"""Tests for the dataset loader and ground-truth verification."""

import json

import pytest

from tracebench.dataset import DatasetError, load_dataset, verify_task

DEFAULT_TEST_CODE = """import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_ok():
    assert True
"""

FIXTURE_TASK = {
    "task_id": "py-0001",
    "language": "python",
    "error_class": "nonetype",
    "prompt": "Fix the bug.",
    "broken_code": "def f():\n    return 0\n",
    "hidden_test_path": "hidden-tests/task-0001/test_fix.py",
    "max_seconds": 30,
    "notes": "",
}

SOLUTION_TEST_CODE = """import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_f():
    assert solution.f() == 42
"""


def write_fixture_dataset(tmp_path, tasks, version="test-v1"):
    """Write dataset.json, hidden tests, and reference fixes under tmp_path."""
    public_tasks = []
    for task in tasks:
        public_task = {
            key: value
            for key, value in task.items()
            if key not in ("test_code", "fixed_code")
        }
        public_tasks.append(public_task)

        hidden_test_path = public_task["hidden_test_path"]
        if not hidden_test_path:
            continue
        test_path = tmp_path / hidden_test_path
        test_path.parent.mkdir(parents=True, exist_ok=True)
        test_path.write_text(task.get("test_code", DEFAULT_TEST_CODE))

        fix_dir = tmp_path / "reference-fixes" / test_path.parent.name
        fix_dir.mkdir(parents=True, exist_ok=True)
        (fix_dir / "fixed.py").write_text(task.get("fixed_code", "x = 1\n"))

    (tmp_path / "dataset.json").write_text(
        json.dumps({"version": version, "tasks": public_tasks})
    )
    return tmp_path


def test_valid_dataset_loads(tmp_path):
    dataset_dir = write_fixture_dataset(tmp_path, [dict(FIXTURE_TASK)])
    dataset = load_dataset(dataset_dir)
    assert dataset.version == "test-v1"
    assert len(dataset.tasks) == 1
    task = dataset.tasks[0]
    assert task.task_id == "py-0001"
    assert task.error_class == "nonetype"
    assert task.max_seconds == 30
    assert task.notes == ""


def test_duplicate_task_id_is_rejected(tmp_path):
    second = dict(FIXTURE_TASK, hidden_test_path="hidden-tests/task-0002/test_fix.py")
    dataset_dir = write_fixture_dataset(tmp_path, [dict(FIXTURE_TASK), second])
    with pytest.raises(DatasetError) as exc_info:
        load_dataset(dataset_dir)
    assert "duplicate task_id 'py-0001'" in str(exc_info.value)


def test_missing_field_is_rejected_with_task_and_field_name(tmp_path):
    task = dict(FIXTURE_TASK)
    del task["prompt"]
    dataset_dir = write_fixture_dataset(tmp_path, [task])
    with pytest.raises(DatasetError) as exc_info:
        load_dataset(dataset_dir)
    message = str(exc_info.value)
    assert "missing required field 'prompt'" in message
    assert "py-0001" in message


def test_unknown_error_class_is_rejected(tmp_path):
    task = dict(FIXTURE_TASK, error_class="magic")
    dataset_dir = write_fixture_dataset(tmp_path, [task])
    with pytest.raises(DatasetError) as exc_info:
        load_dataset(dataset_dir)
    assert "error_class" in str(exc_info.value)


def test_unknown_language_is_rejected(tmp_path):
    task = dict(FIXTURE_TASK, language="ruby")
    dataset_dir = write_fixture_dataset(tmp_path, [task])
    with pytest.raises(DatasetError) as exc_info:
        load_dataset(dataset_dir)
    assert "language" in str(exc_info.value)


def test_empty_hidden_test_path_is_rejected(tmp_path):
    task = dict(FIXTURE_TASK, hidden_test_path="")
    dataset_dir = write_fixture_dataset(tmp_path, [task])
    with pytest.raises(DatasetError) as exc_info:
        load_dataset(dataset_dir)
    assert "hidden_test_path" in str(exc_info.value)


def test_missing_hidden_test_file_is_rejected(tmp_path):
    dataset_dir = write_fixture_dataset(tmp_path, [dict(FIXTURE_TASK)])
    (dataset_dir / FIXTURE_TASK["hidden_test_path"]).unlink()
    with pytest.raises(DatasetError) as exc_info:
        load_dataset(dataset_dir)
    message = str(exc_info.value)
    assert "hidden_test_path" in message
    assert "py-0001" in message


def test_non_integer_max_seconds_is_rejected(tmp_path):
    task = dict(FIXTURE_TASK, max_seconds="30")
    dataset_dir = write_fixture_dataset(tmp_path, [task])
    with pytest.raises(DatasetError) as exc_info:
        load_dataset(dataset_dir)
    assert "max_seconds" in str(exc_info.value)


def test_ground_truth_verification_passes_for_good_fixture(tmp_path):
    task = dict(
        FIXTURE_TASK,
        test_code=SOLUTION_TEST_CODE,
        fixed_code="def f():\n    return 42\n",
    )
    dataset_dir = write_fixture_dataset(tmp_path, [task])
    dataset = load_dataset(dataset_dir)
    ok, detail = verify_task(dataset.tasks[0], dataset_dir)
    assert ok, detail


def test_verification_detects_test_that_passes_on_broken_code(tmp_path):
    task = dict(
        FIXTURE_TASK,
        broken_code="def f():\n    return 42\n",
        test_code=SOLUTION_TEST_CODE,
        fixed_code="def f():\n    return 42\n",
    )
    dataset_dir = write_fixture_dataset(tmp_path, [task])
    dataset = load_dataset(dataset_dir)
    ok, detail = verify_task(dataset.tasks[0], dataset_dir)
    assert not ok
    assert "passed on the broken code" in detail