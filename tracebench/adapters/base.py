"""Base class for tool adapters."""

from tracebench.models import Task


class ToolAdapter:
    """Turns a task into a tool call and returns the tool's answer."""

    name = "unknown"
    label = ""     # Leaderboard suffix, e.g. " (stand-in)" or " (deterministic)"
    note = ""      # Honesty note shown beside the tool on the leaderboard

    def solve(self, task: Task) -> str:
        """Return the tool's proposed fix (or answer) as text."""
        raise NotImplementedError