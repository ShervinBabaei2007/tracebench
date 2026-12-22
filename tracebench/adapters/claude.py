"""Claude adapter: Anthropic's Claude Code CLI as a real, cloud-hosted tool."""

import re
import shutil
import subprocess

from tracebench import safety
from tracebench.adapters.base import ToolAdapter
from tracebench.models import Task

CLAUDE_BIN = "claude"


class ClaudeAdapter(ToolAdapter):
    """Fixes tasks via Claude Code -p; targets Claude Code 2.1.346 (cloud, nondeterministic)."""

    name = "claude"

    def solve(self, task: Task) -> str:
        """Return Claude Code's proposed fix for the task."""
        if shutil.which(CLAUDE_BIN) is None:
            raise RuntimeError(
                "claude CLI not on PATH; install Claude Code or choose another tool"
            )
        prompt = (
            f"{task.prompt}\n\nBroken code:\n{task.broken_code}\n\n"
            "Reply with ONLY the complete fixed code, no explanations or markdown fences."
        )
        completed = subprocess.run(
            [CLAUDE_BIN, "-p", prompt],
            capture_output=True,
            text=True,
            timeout=min(task.max_seconds, safety.MAX_WALL_SECONDS),
        )
        if completed.returncode != 0:
            raise RuntimeError(
                f"claude exited {completed.returncode}: {completed.stderr[:200]}"
            )
        return _extract_code(completed.stdout)


def _extract_code(text):
    """Return the code from a markdown fence when the tool wraps its answer."""
    match = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.DOTALL)
    return match.group(1) if match else text