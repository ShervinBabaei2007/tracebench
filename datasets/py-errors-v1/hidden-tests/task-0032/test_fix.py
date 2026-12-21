"""Hidden test for py-0032: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_percent():
    assert solution.percent(25, 200) == 12.5
    assert solution.percent(1, 2) == 50.0
