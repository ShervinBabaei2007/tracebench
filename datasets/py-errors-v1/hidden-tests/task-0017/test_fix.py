"""Hidden test for py-0017: fails on the broken code, passes on the reference fix."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_quadruple_awaits_double():
    assert asyncio.run(solution.quadruple(3)) == 36
