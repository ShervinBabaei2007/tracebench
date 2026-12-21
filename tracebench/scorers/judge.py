"""LLM-as-judge scorer: secondary, calibrated before use, never silent."""

import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from tracebench import __version__

JUDGE_PROMPT_VERSION = "judge-prompt-v1"
JUDGE_TIMEOUT_SECONDS = 60
JUDGE_BUDGET_ENV = "TRACEBENCH_JUDGE_BUDGET_USD"
JUDGE_COMMAND_ENV = "TRACEBENCH_JUDGE_CMD"
CACHE_DIR = Path(".judge-cache")
LOCAL_JUDGE_PRICE_USD_PER_MTOK = 0.0
# A real pinned model needs its published per-token price added here.

JUDGE_PROMPT = """You grade whether a tool's fix correctly repairs broken code.

Task prompt: {prompt}

Broken code:
{broken_code}

Tool's proposed fix:
{tool_output}

Reply with a single JSON object: {{"score": <0.0 to 1.0>, "reason": "<one sentence>", "prompt_tokens": <int>, "completion_tokens": <int>}}"""


class JudgeError(Exception):
    """Raised when the judge is unavailable or returns malformed output."""


class JudgeBudgetExceeded(Exception):
    """Raised when judge scoring must stop because the budget cap is hit."""


class JudgeBudget:
    """Track judge spending against the configured budget cap."""

    def __init__(self, budget_usd=None):
        if budget_usd is None:
            raw = os.environ.get(JUDGE_BUDGET_ENV)
            budget_usd = float(raw) if raw else None
        self.budget_usd = budget_usd
        self.spent_usd = 0.0
        self.warned = False

    def before_call(self):
        """Warn once when uncapped, or raise when the cap is exhausted."""
        if self.budget_usd is None:
            if not self.warned:
                print(
                    f"WARNING: {JUDGE_BUDGET_ENV} is unset; judge costs are uncapped.",
                    file=sys.stderr,
                )
                self.warned = True
            return
        if self.spent_usd >= self.budget_usd:
            raise JudgeBudgetExceeded(
                f"judge_stopped: budget_exhausted after {self.spent_usd:.4f} USD "
                f"of {self.budget_usd:.4f} USD"
            )

    def record(self, cost_usd):
        """Add an estimated judge cost to the running total."""
        self.spent_usd += cost_usd


@dataclass
class JudgeConfig:
    """Configuration for one judge deployment."""

    command: str
    price_per_mtok: float = LOCAL_JUDGE_PRICE_USD_PER_MTOK
    budget: JudgeBudget = field(default_factory=JudgeBudget)
    usage_log: Path | None = None
    cache_dir: Path = CACHE_DIR
    timeout: int = JUDGE_TIMEOUT_SECONDS


def judge_prompt(task, tool_output):
    """Build the pinned judge prompt for a task and tool output."""
    return JUDGE_PROMPT.format(
        prompt=task.prompt, broken_code=task.broken_code, tool_output=tool_output
    )


def cache_key(prompt, tool_output, judge_model):
    """Return a cache key invalidated automatically by harness version."""
    payload = f"{prompt}\n{tool_output}\n{judge_model}\n{__version__}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_cached_score(cache_dir, key):
    """Return the cached judge score for a key, or None on miss or corruption."""
    path = Path(cache_dir) / f"{key}.json"
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    score = payload.get("score") if isinstance(payload, dict) else None
    valid = isinstance(score, (int, float)) and not isinstance(score, bool)
    if valid and 0.0 <= score <= 1.0:
        return float(score)
    return None


def store_cached_score(cache_dir, key, score):
    """Write a judge score into the cache directory."""
    path = Path(cache_dir) / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"score": score}) + "\n", encoding="utf-8")


def append_usage(log_path, *, judge_model, prompt_tokens, completion_tokens, cost_usd):
    """Append one judge call to the run's JSONL usage log."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": judge_model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "estimated_cost_usd": cost_usd,
    }
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")


def estimate_cost_usd(prompt_tokens, completion_tokens, price_per_mtok):
    """Estimate judge cost in USD from token counts and the model price."""
    return (prompt_tokens + completion_tokens) / 1_000_000 * price_per_mtok


def _run_judge_command(command, prompt, timeout):
    """Run the judge command once and return the completed process."""
    return subprocess.run(
        shlex.split(command),
        input=prompt,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _call_judge(command, prompt, timeout):
    """Run the judge command with timeout retries, then validate the reply."""
    for attempt in range(3):
        try:
            completed = _run_judge_command(command, prompt, timeout)
            break
        except subprocess.TimeoutExpired as exc:
            if attempt == 2:
                raise JudgeError("judge_error: judge unavailable after 3 timeouts") from exc
            time.sleep(0.1 * (attempt + 1))
    try:
        reply = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise JudgeError(f"judge_error: malformed judge output: {exc}") from exc
    score = reply.get("score") if isinstance(reply, dict) else None
    invalid = (
        isinstance(score, bool)
        or not isinstance(score, (int, float))
        or not 0.0 <= score <= 1.0
    )
    if invalid:
        raise JudgeError(f"judge_error: judge score missing or out of range: {score!r}")
    return reply


def score_with_judge(task, tool_output, config):
    """Score tool output with the configured local judge command."""
    prompt = judge_prompt(task, tool_output)
    key = cache_key(prompt, tool_output, config.command)
    cached = load_cached_score(config.cache_dir, key)
    if cached is not None:
        return cached
    config.budget.before_call()
    reply = _call_judge(config.command, prompt, config.timeout)
    prompt_tokens = int(reply.get("prompt_tokens") or 0)
    completion_tokens = int(reply.get("completion_tokens") or 0)
    cost = estimate_cost_usd(prompt_tokens, completion_tokens, config.price_per_mtok)
    config.budget.record(cost)
    if config.usage_log is not None:
        append_usage(
            config.usage_log,
            judge_model=config.command,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=cost,
        )
    store_cached_score(config.cache_dir, key, float(reply["score"]))
    return float(reply["score"])