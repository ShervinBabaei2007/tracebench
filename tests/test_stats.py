"""Tests for the Wilson interval helpers."""

from tracebench.stats import format_rate_with_interval, wilson_interval


def test_wilson_interval_empty_total_returns_full_range():
    assert wilson_interval(0, 0) == (0.0, 1.0)


def test_wilson_interval_zero_passes_has_positive_upper_bound():
    low, high = wilson_interval(0, 32)
    assert low == 0.0
    assert 0.0 < high < 0.2


def test_wilson_interval_all_passes_has_positive_lower_bound():
    low, high = wilson_interval(32, 32)
    assert high == 1.0
    assert 0.8 < low < 1.0


def test_wilson_interval_brackets_the_point_estimate():
    low, high = wilson_interval(4, 32)
    assert low <= 4 / 32 <= high


def test_wilson_interval_stays_within_zero_one():
    for passes in range(0, 11):
        low, high = wilson_interval(passes, 10)
        assert 0.0 <= low <= high <= 1.0


def test_format_rate_with_interval_includes_percent_and_bracket():
    formatted = format_rate_with_interval(4, 32)
    assert formatted.startswith("12.5% [")
    assert formatted.endswith("]")
    assert "-" in formatted