"""Deterministic rule-based fixer adapter: a labeled non-AI comparison tool."""

import re

from tracebench.adapters.base import ToolAdapter
from tracebench.models import Task

# Generic auto-fix rules, applied in order; each is a common real-world bug.
STDLIB_MODULES = (
    "collections",
    "functools",
    "itertools",
    "json",
    "math",
    "re",
)
HEADER_KEYWORDS = ("def", "elif", "else", "except", "finally", "for", "if", "try", "while")


class RulefixAdapter(ToolAdapter):
    """Applies generic rule-based fixes; deterministic, not an AI tool."""

    name = "rulefix"
    label = " (deterministic)"
    note = (
        "rulefix is a deterministic rule-based auto-fixer (missing colons and "
        "missing stdlib imports); it is not an AI tool, so its score reflects "
        "those rules only."
    )

    def solve(self, task: Task) -> str:
        """Return the broken code with generic rule-based fixes applied."""
        return self._fix_missing_colons(self._add_missing_imports(task.broken_code))

    def _add_missing_imports(self, code):
        """Prepend imports for stdlib modules the code references but omits."""
        fixed = code
        for module in STDLIB_MODULES:
            uses = re.search(rf"\b{module}\.", fixed)
            imported = re.search(rf"^\s*import\s+{module}\b", fixed, re.M)
            if uses and not imported:
                fixed = f"import {module}\n" + fixed
        return fixed

    def _fix_missing_colons(self, code):
        """Append a colon to compound-statement header lines that omit it."""
        lines = code.splitlines()
        for index, line in enumerate(lines):
            stripped = line.strip()
            first_word = stripped.split(":", 1)[0].split("(", 1)[0].split(" ", 1)[0]
            if first_word in HEADER_KEYWORDS and not stripped.endswith(":"):
                lines[index] = line + ":"
        return "\n".join(lines) + ("\n" if code.endswith("\n") else "")