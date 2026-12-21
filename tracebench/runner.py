"""Orchestrate adapter x dataset x scorer runs into recorded Results."""

import subprocess
import time

from tracebench import safety
from tracebench.models import Result
from tracebench.scorers.deterministic import ScorerUndecided, scorer_name

EXCERPT_LIMIT = 500


def _scorer_failure(exc):
    """Return the recorded error reason for a scorer-level failure."""
    if isinstance(exc, subprocess.TimeoutExpired):
        return "timeout"
    if isinstance(exc, safety.UnsafeImportError):
        return f"unsafe_import: {exc}"
    if isinstance(exc, ScorerUndecided):
        return f"undecided: {exc}"
    return f"scorer crashed: {type(exc).__name__}: {str(exc)[:200]}"


def _run_task(task, adapter, scorer):
    """Run one task through the adapter and scorer, recording failures as data."""
    started = time.monotonic()
    name = scorer_name(scorer)

    def record(output, score, passed, error, scorer_used):
        """Build this task's Result from the shared run state."""
        return Result(
            task_id=task.task_id,
            tool=adapter.name,
            passed=passed,
            score=score,
            scorer_name=name if scorer_used else "",
            seconds=round(time.monotonic() - started, 3),
            output_excerpt=output[:EXCERPT_LIMIT],
            error=error,
        )

    try:
        output = adapter.solve(task)
    except Exception as exc:
        reason = f"adapter crashed: {type(exc).__name__}: {str(exc)[:200]}"
        return record("", 0.0, False, reason, False)
    try:
        score = scorer(task, output)
    except Exception as exc:
        return record(output, 0.0, False, _scorer_failure(exc), True)
    return record(output, score, score >= 1.0, "", True)


def run_dataset(dataset, adapter, scorer):
    """Run every task through the adapter and scorer, printing progress."""
    results = []
    total = len(dataset.tasks)
    for position, task in enumerate(dataset.tasks, start=1):
        result = _run_task(task, adapter, scorer)
        status = "pass" if result.passed else "fail"
        print(f"[{position}/{total}] {task.task_id} ... {status}")
        results.append(result)
    return results