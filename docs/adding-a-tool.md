# Adding a tool adapter

An adapter is the only place that knows how to talk to a specific tool.
Everything else in TraceBench is tool-agnostic. This guide walks through one
complete worked example: a hypothetical deterministic tool called
`examplebot` that uppercases code comments.

## Steps

1. **Create `tracebench/adapters/examplebot.py`** (max ~100 lines).
2. **Subclass `ToolAdapter`**, set `name`, and implement `solve(task) -> str`.
3. **Never import scorers** or reference scoring inside an adapter.
4. **State the tested tool version** in the class docstring.
5. **Label stand-ins honestly** with `stand_in_note` if the adapter is not
   the real tool.
6. **Register it** in `tracebench/adapters/__init__.py`.
7. **Add tests** in `tests/test_adapters.py`.

## Worked example: the `examplebot` adapter

`tracebench/adapters/examplebot.py`:

```python
"""Examplebot adapter: a hypothetical deterministic example tool."""

from tracebench.adapters.base import ToolAdapter
from tracebench.models import Task


class ExamplebotAdapter(ToolAdapter):
    """Upper-cases comments; tested against examplebot 0.1 (hypothetical)."""

    name = "examplebot"

    def solve(self, task: Task) -> str:
        """Return the task's broken code with comments upper-cased."""
        lines = []
        for line in task.broken_code.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("#"):
                indent = line[: len(line) - len(stripped)]
                lines.append(indent + stripped.upper())
            else:
                lines.append(line)
        return "\n".join(lines) + "\n"
```

`tracebench/adapters/__init__.py` registration:

```python
from tracebench.adapters.examplebot import ExamplebotAdapter

ADAPTERS = {
    "baseline": BaselineAdapter,
    "examplebot": ExamplebotAdapter,
    "traceback": TracebackAdapter,
}
```

`tests/test_adapters.py`:

```python
def test_examplebot_uppercases_comments():
    from tracebench.adapters.examplebot import ExamplebotAdapter

    task = make_task(broken_code="# todo\nx = 1\n")
    assert ExamplebotAdapter().solve(task) == "# TODO\nx = 1\n"
```

## External tools and stand-ins

- If the real tool is unreachable, ship a clearly-labeled deterministic
  stand-in and set `stand_in_note` — the note is rendered in reports and the
  leaderboard. Never present stand-in results as real tool results.
- A tool that runs as an external command may read the prompt and broken
  code from stdin and write its fix to stdout; cap the wall time with
  `min(task.max_seconds, safety.MAX_WALL_SECONDS)`.

## Rules recap

- One file per tool; adapters never import scorers.
- `solve` returns the tool's answer as text; crashes are recorded by the
  runner, never raised into it.
- Every published number about the tool must come from a real run.