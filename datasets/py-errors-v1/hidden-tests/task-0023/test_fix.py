"""Hidden test for py-0023: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_row_total():
    assert solution.row_total([[1, 2, 3], [4, 5, 6]], 1) == 15
    assert solution.row_total([[7, 8]], 0) == 15
