"""Hidden test for py-0018: fails on the broken code, passes on the reference fix."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_run_all_awaits_gather():
    assert asyncio.run(solution.run_all([1, 2])) == [10, 20]
