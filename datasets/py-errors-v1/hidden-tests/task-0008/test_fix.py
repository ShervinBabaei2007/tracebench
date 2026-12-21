"""Hidden test for py-0008: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_factorial():
    assert solution.factorial(5) == 120
    assert solution.factorial(1) == 1
