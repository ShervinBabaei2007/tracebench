"""Hidden test for py-0020: fails on the broken code, passes on the reference fix."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_outer_awaits_inner():
    assert asyncio.run(solution.outer()) == 5
