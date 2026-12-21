"""Hidden test for py-0015: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_digit_sum():
    assert solution.digit_sum(123) == 6
    assert solution.digit_sum(9000) == 9
