"""Hidden test for py-0005: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_total_sums_all_elements():
    assert solution.total([1, 2, 3]) == 6
    assert solution.total([10]) == 10
