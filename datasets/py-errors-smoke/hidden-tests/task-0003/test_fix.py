"""Hidden test for py-0003: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_city_of_handles_missing_geo():
    assert solution.city_of({"geo": {"city": "Tabriz"}}) == "Tabriz"
    assert solution.city_of({}) == "unknown"
