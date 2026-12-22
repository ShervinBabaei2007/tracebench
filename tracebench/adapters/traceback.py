"""Traceback adapter: the owner's tool, or a deterministic local stand-in."""

import os
import re
import shlex
import subprocess

from tracebench import safety
from tracebench.adapters.base import ToolAdapter
from tracebench.models import Task

TOOL_COMMAND_ENV = "TRACEBENCH_TRACEBACK_CMD"
STAND_IN_NOTE = (
    "The traceback adapter ran as a deterministic local stand-in: the real "
    "Traceback tool was unavailable offline, so these numbers describe the "
    "stand-in, not the real tool."
)
STDLIB_MODULES = (
    "collections",
    "datetime",
    "functools",
    "heapq",
    "itertools",
    "json",
    "math",
    "random",
    "re",
    "string",
    "statistics",
    "textwrap",
    "time",
)


class TracebackAdapter(ToolAdapter):
    """Deterministic stand-in; the real Traceback tool was unavailable offline."""

    name = "traceback"
    label = " (stand-in)"
    note = STAND_IN_NOTE

    def solve(self, task: Task) -> str:
        """Return the tool's proposed fix for the task."""
        command = os.environ.get(TOOL_COMMAND_ENV)
        if command:
            return self._delegate(command, task)
        return self._stand_in_fix(task.broken_code)

    def _delegate(self, command, task):
        """Send the prompt and broken code to a configured command via stdin."""
        completed = subprocess.run(
            shlex.split(command),
            input=task.prompt + "\n" + task.broken_code,
            capture_output=True,
            text=True,
            timeout=min(task.max_seconds, safety.MAX_WALL_SECONDS),
        )
        return completed.stdout

    def _stand_in_fix(self, code):
        """Add missing stdlib imports for modules the code references."""
        fixed = code
        for module in STDLIB_MODULES:
            uses_module = re.search(rf"\b{module}\.", fixed)
            has_import = re.search(rf"^\s*import\s+{module}\b", fixed, re.M)
            if uses_module and not has_import:
                fixed = f"import {module}\n" + fixed
        return fixed