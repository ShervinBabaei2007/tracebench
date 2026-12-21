"""Hidden test for py-0009: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_circle_area():
    assert abs(solution.circle_area(2.0) - 12.566370614359172) < 1e-9
