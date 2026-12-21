"""Hidden test for py-0028: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_count_up():
    assert solution.count_up(4) == 6
    assert solution.count_up(1) == 0
