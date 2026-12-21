"""Hidden test for py-0029: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_is_passing_boundary():
    assert solution.is_passing(60, 60) is True
    assert solution.is_passing(59, 60) is False
