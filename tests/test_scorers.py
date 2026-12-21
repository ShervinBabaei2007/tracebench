"""Tests for the deterministic scorers."""

import subprocess

import pytest

from tracebench import safety
from tracebench.models import Task
from tracebench.scorers import deterministic

PASSING_TEST = "import solution\n\n\ndef test_f():\n    assert solution.f() == 42\n"


def make_task(**overrides):
    """Return a tiny fixture task with optional field overrides."""
    fields = {
        "task_id": "py-0001",
        "language": "python",
        "error_class": "logic",
        "prompt": "Fix the bug.",
        "broken_code": "def f():\n    return 0\n",
        "hidden_test_path": "hidden-tests/task-0001/test_fix.py",
        "max_seconds": 30,
        "notes": "",
    }
    fields.update(overrides)
    return Task(**fields)


def write_hidden_test(dataset_root, source=PASSING_TEST):
    """Write a hidden test file at the fixture task's path."""
    test_path = dataset_root / "hidden-tests" / "task-0001" / "test_fix.py"
    test_path.parent.mkdir(parents=True, exist_ok=True)
    test_path.write_text(source)


def test_test_pass_scores_one_when_hidden_test_passes(tmp_path):
    write_hidden_test(tmp_path)
    score = deterministic.test_pass(
        make_task(), "def f():\n    return 42\n", dataset_root=tmp_path
    )
    assert score == 1.0


def test_test_pass_scores_zero_when_hidden_test_fails(tmp_path):
    write_hidden_test(tmp_path)
    score = deterministic.test_pass(
        make_task(), "def f():\n    return 0\n", dataset_root=tmp_path
    )
    assert score == 0.0


def test_test_pass_is_undecided_without_dataset_root():
    with pytest.raises(deterministic.ScorerUndecided):
        deterministic.test_pass(make_task(), "def f():\n    return 42\n")


def test_test_pass_fails_loudly_when_hidden_test_file_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        deterministic.test_pass(make_task(), "x", dataset_root=tmp_path)


def test_test_pass_ignores_dataset_json(tmp_path):
    # Hidden-test isolation: the scorer reads only the hidden test, never dataset.json.
    write_hidden_test(tmp_path)
    (tmp_path / "dataset.json").write_text("{not valid json}")
    score = deterministic.test_pass(
        make_task(), "def f():\n    return 42\n", dataset_root=tmp_path
    )
    assert score == 1.0


def test_test_pass_refuses_dangerous_imports(tmp_path):
    write_hidden_test(tmp_path)
    with pytest.raises(safety.UnsafeImportError):
        deterministic.test_pass(make_task(), "import os\n", dataset_root=tmp_path)


def test_test_pass_unsafe_opt_in_runs_dangerous_code(tmp_path):
    write_hidden_test(tmp_path)
    score = deterministic.test_pass(
        make_task(),
        "import os\n\n\ndef f():\n    return 42\n",
        dataset_root=tmp_path,
        unsafe=True,
    )
    assert score == 1.0


def test_test_pass_times_out_on_hanging_solution(tmp_path):
    write_hidden_test(
        tmp_path, "import solution\n\n\ndef test_f():\n    solution.f()\n"
    )
    task = make_task(max_seconds=1)
    with pytest.raises(subprocess.TimeoutExpired):
        deterministic.test_pass(
            task, "def f():\n    while True:\n        pass\n", dataset_root=tmp_path
        )


def test_exact_match_scores_one_after_whitespace_normalization():
    score = deterministic.exact_match(make_task(), "hello  world", expected="hello world")
    assert score == 1.0


def test_exact_match_scores_zero_on_mismatch():
    score = deterministic.exact_match(make_task(), "hello there", expected="hello world")
    assert score == 0.0


def test_exact_match_is_undecided_without_expected():
    with pytest.raises(deterministic.ScorerUndecided):
        deterministic.exact_match(make_task(), "anything")


def test_regex_scores_one_on_match():
    assert deterministic.regex(make_task(), "abc 123", pattern=r"\d+") == 1.0


def test_regex_scores_zero_on_non_match():
    assert deterministic.regex(make_task(), "abc", pattern=r"\d+") == 0.0


def test_regex_is_undecided_on_invalid_pattern():
    with pytest.raises(deterministic.ScorerUndecided):
        deterministic.regex(make_task(), "abc", pattern="[(")


def test_exit_code_scores_one_when_script_exits_zero():
    assert deterministic.exit_code(make_task(), "print('ok')\n") == 1.0


def test_exit_code_scores_zero_when_script_fails():
    assert deterministic.exit_code(make_task(), "raise ValueError('boom')\n") == 0.0


def test_exit_code_times_out_on_hanging_script():
    task = make_task(max_seconds=1)
    with pytest.raises(subprocess.TimeoutExpired):
        deterministic.exit_code(task, "while True:\n    pass\n")