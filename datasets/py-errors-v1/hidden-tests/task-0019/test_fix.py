"""Hidden test for py-0019: fails on the broken code, passes on the reference fix."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_collect_uses_async_for():
    assert asyncio.run(solution.collect()) == [0, 1, 2]
