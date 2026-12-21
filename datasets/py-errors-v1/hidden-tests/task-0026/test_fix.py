"""Hidden test for py-0026: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_totals():
    assert solution.totals([1, 2]) == 6
    assert solution.totals([0]) == 0
