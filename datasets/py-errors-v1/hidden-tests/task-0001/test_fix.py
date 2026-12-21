"""Hidden test for py-0001: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_average_returns_mean():
    assert solution.average([2, 4, 6]) == 4.0
    assert solution.average([1, 2, 3, 4]) == 2.5
