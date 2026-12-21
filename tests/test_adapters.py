"""Tests for the tool adapters."""

import pytest

from tracebench.adapters import ADAPTERS, available_adapter_names
from tracebench.adapters.base import ToolAdapter
from tracebench.adapters.baseline import BaselineAdapter
from tracebench.adapters.traceback import TracebackAdapter
from tracebench.models import Task


def make_task(broken_code="def f():\n    return 0\n"):
    """Return a minimal fixture task."""
    return Task(
        task_id="py-0001",
        language="python",
        error_class="logic",
        prompt="Fix it.",
        broken_code=broken_code,
        hidden_test_path="hidden-tests/task-0001/test_fix.py",
        max_seconds=30,
        notes="",
    )


def test_registry_lists_both_adapters():
    assert available_adapter_names() == ["baseline", "traceback"]
    assert set(ADAPTERS) == {"baseline", "traceback"}


def test_base_adapter_solve_raises():
    with pytest.raises(NotImplementedError):
        ToolAdapter().solve(make_task())


def test_baseline_returns_broken_code_unchanged():
    task = make_task()
    assert BaselineAdapter().solve(task) == task.broken_code


def test_traceback_stand_in_adds_missing_import():
    broken = "def circle_area(radius):\n    return math.pi * radius ** 2\n"
    fixed = TracebackAdapter().solve(make_task(broken_code=broken))
    assert fixed.startswith("import math\n")
    assert "math.pi" in fixed


def test_traceback_stand_in_leaves_imported_code_unchanged():
    code = "import math\n\n\ndef f(x):\n    return math.sqrt(x)\n"
    assert TracebackAdapter().solve(make_task(broken_code=code)) == code


def test_traceback_stand_in_note_labels_results():
    assert "stand-in" in TracebackAdapter.stand_in_note


def test_traceback_delegates_to_configured_command(monkeypatch):
    monkeypatch.setenv("TRACEBENCH_TRACEBACK_CMD", "cat")
    task = make_task()
    output = TracebackAdapter().solve(task)
    assert output == task.prompt + "\n" + task.broken_code