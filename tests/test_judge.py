"""Tests for the judge scorer: validation, budget, cache, and usage logging."""

import json
import subprocess
import sys

import pytest

from tracebench.models import Task
from tracebench.scorers import judge
from tracebench.scorers.judge import (
    JudgeBudget,
    JudgeBudgetExceeded,
    JudgeConfig,
    JudgeError,
    cache_key,
    score_with_judge,
)

VALID_REPLY = '{"score": 0.75, "reason": "ok", "prompt_tokens": 10, "completion_tokens": 5}'


def make_task():
    """Return a minimal fixture task."""
    return Task(
        task_id="py-0001",
        language="python",
        error_class="logic",
        prompt="Fix the bug.",
        broken_code="def f():\n    return 0\n",
        hidden_test_path="hidden-tests/task-0001/test_fix.py",
        max_seconds=30,
        notes="",
    )


def write_stub(tmp_path, reply, counter_path=None):
    """Write a judge stub command that prints the given reply."""
    stub = tmp_path / "judge_stub.py"
    prefix = ""
    if counter_path is not None:
        prefix = f"open({str(counter_path)!r}, 'a').write('call\\n')\n"
    stub.write_text(
        f"import sys\nsys.stdin.read()\n{prefix}sys.stdout.write({reply!r})\n"
    )
    return f"{sys.executable} {stub}"


def make_config(tmp_path, command, **overrides):
    """Return a JudgeConfig with temporary cache and usage paths."""
    fields = {
        "command": command,
        "budget": JudgeBudget(budget_usd=1.0),
        "usage_log": tmp_path / "usage.jsonl",
        "cache_dir": tmp_path / "cache",
        "timeout": 10,
    }
    fields.update(overrides)
    return JudgeConfig(**fields)


def test_judge_returns_score_and_logs_usage(tmp_path):
    command = write_stub(tmp_path, VALID_REPLY)
    config = make_config(tmp_path, command)
    score = score_with_judge(make_task(), "def f():\n    return 42\n", config)
    assert score == 0.75
    entry = json.loads(config.usage_log.read_text().strip())
    assert entry["prompt_tokens"] == 10
    assert entry["completion_tokens"] == 5


def test_judge_malformed_output_raises_judge_error(tmp_path):
    command = write_stub(tmp_path, "not json at all")
    config = make_config(tmp_path, command)
    with pytest.raises(JudgeError, match="judge_error"):
        score_with_judge(make_task(), "x", config)


def test_judge_score_out_of_range_raises_judge_error(tmp_path):
    command = write_stub(tmp_path, '{"score": 1.5, "reason": "ok"}')
    config = make_config(tmp_path, command)
    with pytest.raises(JudgeError, match="judge_error"):
        score_with_judge(make_task(), "x", config)


def test_judge_timeout_marks_unavailable_after_retries(tmp_path):
    stub = tmp_path / "slow_stub.py"
    stub.write_text("import time\ntime.sleep(5)\n")
    config = make_config(tmp_path, f"{sys.executable} {stub}", timeout=1)
    with pytest.raises(JudgeError, match="unavailable"):
        score_with_judge(make_task(), "x", config)


def test_judge_budget_exhausted_stops_scoring(tmp_path):
    command = write_stub(tmp_path, VALID_REPLY)
    budget = JudgeBudget(budget_usd=0.0)
    config = make_config(tmp_path, command, budget=budget)
    with pytest.raises(JudgeBudgetExceeded, match="budget_exhausted"):
        score_with_judge(make_task(), "x", config)


def test_uncapped_budget_warns_once(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv(judge.JUDGE_BUDGET_ENV, raising=False)
    budget = JudgeBudget()
    budget.before_call()
    budget.before_call()
    assert capsys.readouterr().err.count("uncapped") == 1


def test_judge_cache_hit_skips_the_command(tmp_path):
    counter = tmp_path / "calls.txt"
    command = write_stub(tmp_path, VALID_REPLY, counter_path=counter)
    config = make_config(tmp_path, command)
    first = score_with_judge(make_task(), "def f():\n    return 42\n", config)
    second = score_with_judge(make_task(), "def f():\n    return 42\n", config)
    assert first == second == 0.75
    assert counter.read_text().count("call") == 1


def test_judge_cache_invalidated_by_harness_version(tmp_path, monkeypatch):
    counter = tmp_path / "calls.txt"
    command = write_stub(tmp_path, VALID_REPLY, counter_path=counter)
    config = make_config(tmp_path, command)
    score_with_judge(make_task(), "def f():\n    return 42\n", config)
    monkeypatch.setattr(judge, "__version__", "9.9.9")
    score_with_judge(make_task(), "def f():\n    return 42\n", config)
    assert counter.read_text().count("call") == 2


def test_cache_key_changes_with_harness_version(monkeypatch):
    key_before = cache_key("prompt", "output", "model")
    monkeypatch.setattr(judge, "__version__", "9.9.9")
    key_after = cache_key("prompt", "output", "model")
    assert key_before != key_after