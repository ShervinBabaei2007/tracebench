"""Hidden test for py-0010: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_hypotenuse():
    assert solution.hypotenuse(3, 4) == 5.0
    assert solution.hypotenuse(5, 12) == 13.0
