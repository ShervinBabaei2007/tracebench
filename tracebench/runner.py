"""Orchestrate adapter x dataset x scorer runs into recorded Results."""

import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial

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

    def record(output, score, passed, error, scorer_used, truncated=False):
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
            truncated=truncated,
        )

    try:
        output = adapter.solve(task)
    except Exception as exc:
        reason = f"adapter crashed: {type(exc).__name__}: {str(exc)[:200]}"
        return record("", 0.0, False, reason, False)
    # Cap the tool's answer at the per-task output limit so untrusted tools
    # cannot flood the report; record whether the cap cut anything off.
    truncated = len(output) > safety.MAX_OUTPUT_CHARS
    output = output[:safety.MAX_OUTPUT_CHARS]
    try:
        score = scorer(task, output)
    except Exception as exc:
        return record(output, 0.0, False, _scorer_failure(exc), True, truncated)
    return record(output, score, score >= 1.0, "", True, truncated)


def _print_progress(position, total, task, result):
    """Print the runner's per-task progress line."""
    status = "pass" if result.passed else "fail"
    print(f"[{position}/{total}] {task.task_id} ... {status}")


def run_dataset(dataset, adapter, scorer, workers=1, runs=1):
    """Run every task through the adapter and scorer, printing progress."""
    tasks = [task for task in dataset.tasks for _ in range(runs)]
    total = len(tasks)
    if workers <= 1:
        results = []
        for position, task in enumerate(tasks, start=1):
            result = _run_task(task, adapter, scorer)
            _print_progress(position, total, task, result)
            results.append(result)
        return results
    # Each worker gets its own isolated temp working directory inside safety;
    # progress is printed from the collecting thread, so lines never interleave.
    run_one = partial(_run_task, adapter=adapter, scorer=scorer)
    results = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        streamed = pool.map(run_one, tasks)
        for position, (task, result) in enumerate(zip(tasks, streamed), start=1):
            _print_progress(position, total, task, result)
            results.append(result)
    return results