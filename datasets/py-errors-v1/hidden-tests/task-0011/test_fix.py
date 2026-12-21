"""Hidden test for py-0011: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_most_common():
    assert solution.most_common(["a", "b", "a"]) == "a"
    assert solution.most_common(["x", "x", "y"]) == "x"
