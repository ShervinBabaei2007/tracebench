"""Confidence intervals for published pass rates (spec section 20)."""

import math


def wilson_interval(passes, total, z=1.96):
    """Return the 95% Wilson score interval (low, high) for a pass rate."""
    if total == 0:
        return (0.0, 1.0)
    p = passes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    spread = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return (max(0.0, center - spread), min(1.0, center + spread))


def format_rate_with_interval(passes, total):
    """Format a pass rate with its Wilson interval, e.g. 78.3% [71.2%-84.1%]."""
    rate = passes / total if total else 0.0
    low, high = wilson_interval(passes, total)
    return f"{rate:.1%} [{low:.1%}-{high:.1%}]"