"""Hidden test for py-0004: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_clamp_covers_all_ranges():
    assert solution.clamp(5, 1, 10) == 5
    assert solution.clamp(-3, 1, 10) == 1
    assert solution.clamp(42, 1, 10) == 10
