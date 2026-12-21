"""Deterministic scorers: plain functions turning tool output into a 0.0-1.0 score."""

import re
from pathlib import Path

from tracebench import safety


class ScorerUndecided(Exception):
    """Raised when a scorer cannot decide, carrying the reason for the result."""


def _normalize_whitespace(text):
    """Collapse every whitespace run in the text into single spaces."""
    return " ".join(text.split())


def _wall_timeout(task):
    """Return the task's timeout capped at the harness wall-time limit."""
    return min(task.max_seconds, safety.MAX_WALL_SECONDS)


def test_pass(task, tool_output, *, dataset_root=None, unsafe=False, isolation=1):
    """Score 1.0 when the hidden test passes on the candidate fix, else 0.0."""
    if dataset_root is None:
        raise ScorerUndecided("no dataset root provided to resolve the hidden test path")
    test_path = Path(dataset_root) / task.hidden_test_path
    if not test_path.is_file():
        raise FileNotFoundError(f"hidden test file not found: {test_path}")
    test_source = test_path.read_text(encoding="utf-8")
    completed = safety.run_pytest_on_solution(
        test_source, tool_output, _wall_timeout(task),
        unsafe=unsafe, isolation=isolation,
    )
    return 1.0 if completed.returncode == 0 else 0.0


def exact_match(task, tool_output, *, expected=None):
    """Score 1.0 when output equals the expected string after whitespace normalization."""
    if expected is None:
        raise ScorerUndecided("no expected output provided")
    if _normalize_whitespace(tool_output) == _normalize_whitespace(expected):
        return 1.0
    return 0.0


def regex(task, tool_output, *, pattern=None):
    """Score 1.0 when output matches the required pattern, else 0.0."""
    if pattern is None:
        raise ScorerUndecided("no required pattern provided")
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        raise ScorerUndecided(f"invalid pattern: {exc}") from exc
    if compiled.search(tool_output):
        return 1.0
    return 0.0


def exit_code(task, tool_output, *, unsafe=False, isolation=1):
    """Score 1.0 when the tool output runs as a script and exits 0."""
    completed = safety.run_python_script(
        tool_output, _wall_timeout(task), unsafe=unsafe, isolation=isolation
    )
    return 1.0 if completed.returncode == 0 else 0.0


def scorer_name(scorer):
    """Return the display name of a scorer function or functools.partial."""
    func = getattr(scorer, "func", scorer)
    return getattr(func, "__name__", "unknown")