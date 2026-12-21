"""Hidden test for py-0031: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_discount_boundary():
    assert solution.discount(100) == 90.0
    assert solution.discount(50) == 50
