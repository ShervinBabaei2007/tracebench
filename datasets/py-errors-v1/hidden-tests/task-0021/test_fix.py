"""Hidden test for py-0021: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_last_item():
    assert solution.last_item([10, 20]) == 20
    assert solution.last_item(["x"]) == "x"
