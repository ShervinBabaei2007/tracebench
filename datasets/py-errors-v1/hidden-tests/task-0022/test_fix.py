"""Hidden test for py-0022: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_swap_ends():
    assert solution.swap_ends([1, 2, 3]) == [3, 2, 1]
    assert solution.swap_ends([7]) == [7]
