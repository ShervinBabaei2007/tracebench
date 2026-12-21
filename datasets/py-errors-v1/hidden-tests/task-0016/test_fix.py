"""Hidden test for py-0016: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_total_prices():
    assert solution.total_prices(["10", "20"]) == 30
    assert solution.total_prices(["0", "5"]) == 5
