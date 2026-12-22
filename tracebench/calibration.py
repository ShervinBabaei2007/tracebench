"""Agreement statistics for judge calibration (spec section 8, phase 3)."""

from collections import Counter


def bin_scores(scores, edges):
    """Map each score to a category label using shared bin edges."""
    labels = []
    for score in scores:
        level = sum(1 for edge in edges if score >= edge)
        labels.append(f"bin-{level}")
    return labels


def cohens_kappa(ratings_a, ratings_b):
    """Return Cohen's kappa for two equal-length lists of category labels."""
    if len(ratings_a) != len(ratings_b):
        raise ValueError("rating lists must be the same length")
    total = len(ratings_a)
    if total == 0:
        raise ValueError("rating lists must not be empty")
    observed = sum(1 for a, b in zip(ratings_a, ratings_b) if a == b) / total
    count_a = Counter(ratings_a)
    count_b = Counter(ratings_b)
    categories = set(count_a) | set(count_b)
    expected = sum(
        (count_a[category] / total) * (count_b[category] / total)
        for category in categories
    )
    if expected == 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1.0 - expected)


def calibration_summary(judge_ratings, human_ratings, edges):
    """Bin both rating sets and return the kappa plus the category counts."""
    judge_bins = bin_scores(judge_ratings, edges)
    human_bins = bin_scores(human_ratings, edges)
    return {
        "kappa": cohens_kappa(judge_bins, human_bins),
        "samples": len(judge_bins),
        "judge_bins": dict(Counter(judge_bins)),
        "human_bins": dict(Counter(human_bins)),
    }