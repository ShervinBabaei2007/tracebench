"""Hidden test for py-0002: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_format_name_handles_empty_input():
    assert solution.format_name(" ada lovelace ") == "Ada Lovelace"
    assert solution.format_name("") == "Anonymous"
