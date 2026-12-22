"""Tests for the judge-calibration agreement statistics."""

import pytest

from tracebench.calibration import bin_scores, calibration_summary, cohens_kappa


def test_bin_scores_uses_shared_edges():
    scores = [0.1, 0.5, 0.9]
    assert bin_scores(scores, [0.34, 0.67]) == ["bin-0", "bin-1", "bin-2"]


def test_cohens_kappa_perfect_agreement_is_one():
    ratings = ["pass", "fail", "pass", "fail"]
    assert cohens_kappa(ratings, ratings) == 1.0


def test_cohens_kappa_complete_disagreement_is_negative_one():
    a = ["pass", "fail", "pass", "fail"]
    b = ["fail", "pass", "fail", "pass"]
    assert cohens_kappa(a, b) == -1.0


def test_cohens_kappa_chance_agreement_is_zero():
    a = ["pass", "pass", "fail", "fail"]
    b = ["pass", "fail", "fail", "pass"]
    assert cohens_kappa(a, b) == 0.0


def test_cohens_kappa_rejects_mismatched_lengths():
    with pytest.raises(ValueError):
        cohens_kappa(["a"], ["a", "b"])


def test_cohens_kappa_rejects_empty_lists():
    with pytest.raises(ValueError):
        cohens_kappa([], [])


def test_cohens_kappa_single_category_is_defined():
    assert cohens_kappa(["a", "a"], ["a", "a"]) == 1.0


def test_calibration_summary_reports_kappa_and_counts():
    judge = [0.9, 0.1, 0.8, 0.2]
    human = [0.95, 0.05, 0.7, 0.3]
    summary = calibration_summary(judge, human, [0.34, 0.67])
    assert summary["samples"] == 4
    assert summary["kappa"] == 1.0
    assert summary["judge_bins"] == {"bin-2": 2, "bin-0": 2}