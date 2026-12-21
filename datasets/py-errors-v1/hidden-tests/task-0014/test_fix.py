"""Hidden test for py-0014: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_repeat():
    assert solution.repeat("ab", 3) == "ababab"
    assert solution.repeat("x", 1) == "x"
