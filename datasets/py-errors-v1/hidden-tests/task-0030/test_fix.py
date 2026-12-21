"""Hidden test for py-0030: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_is_weekend():
    assert solution.is_weekend("saturday") is True
    assert solution.is_weekend("sunday") is True
    assert solution.is_weekend("monday") is False
