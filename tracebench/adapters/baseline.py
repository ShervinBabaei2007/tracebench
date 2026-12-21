"""Baseline adapter: the no-tool control group."""

from tracebench.adapters.base import ToolAdapter
from tracebench.models import Task


class BaselineAdapter(ToolAdapter):
    """No-tool control: returns the broken code unchanged (harness 0.1.0, no tool)."""

    name = "baseline"

    def solve(self, task: Task) -> str:
        """Return the task's broken code unchanged."""
        return task.broken_code