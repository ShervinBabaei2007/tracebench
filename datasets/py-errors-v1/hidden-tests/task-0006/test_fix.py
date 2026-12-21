"""Hidden test for py-0006: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_count_vowels_includes_first_character():
    assert solution.count_vowels("apple") == 2
    assert solution.count_vowels("rhythm") == 0
