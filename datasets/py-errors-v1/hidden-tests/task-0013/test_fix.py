"""Hidden test for py-0013: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_age_line():
    assert solution.age_line("Ada", 36) == "Hello Ada, you are 36 years old."
