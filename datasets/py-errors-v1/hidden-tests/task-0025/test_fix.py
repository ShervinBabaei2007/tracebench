"""Hidden test for py-0025: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_area():
    assert solution.area(3, 4) == 12
