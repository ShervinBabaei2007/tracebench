"""Hidden test for py-0012: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_is_digits():
    assert solution.is_digits("123") is True
    assert solution.is_digits("12a") is False
