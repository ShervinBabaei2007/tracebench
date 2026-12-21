"""Hidden test for py-0024: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_average_pair():
    assert solution.average_pair([[1, 2], [3, 4]]) == 5.0
    assert solution.average_pair([[10, 20]]) == 30.0
