"""Hidden test for py-0007: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_row_sum_includes_n():
    assert solution.row_sum(4) == 10
    assert solution.row_sum(1) == 1
