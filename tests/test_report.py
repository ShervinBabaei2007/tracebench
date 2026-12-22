"""Tests for report building: JSON schema, field order, HTML, leaderboard."""

import json

import pytest

from tracebench import __version__
from tracebench.models import Dataset, Result, Task
from tracebench.report import (
    ReportError,
    build_report,
    leaderboard_entries,
    load_reports,
    measure_run_disk,
    pass_rates_by_class,
    render_html_report,
    render_leaderboard_html,
    write_json_report,
)

EXPECTED_KEY_ORDER = [
    "dataset_version",
    "tool",
    "created_at",
    "harness_version",
    "isolation_level",
    "results",
    "pass_rate_by_class",
    "runs_per_task",
]


def make_dataset_and_results():
    """Return a small dataset and matching results for report tests."""
    tasks = [
        Task(task_id="py-0001", language="python", error_class="logic",
             prompt="p", broken_code="b",
             hidden_test_path="hidden-tests/task-0001/test_fix.py",
             max_seconds=30, notes=""),
        Task(task_id="py-0002", language="python", error_class="off-by-one",
             prompt="p", broken_code="b",
             hidden_test_path="hidden-tests/task-0002/test_fix.py",
             max_seconds=30, notes=""),
    ]
    results = [
        Result(task_id="py-0001", tool="stub", passed=True, score=1.0,
               scorer_name="test_pass", seconds=0.1, output_excerpt="fixed"),
        Result(task_id="py-0002", tool="stub", passed=False, score=0.0,
               scorer_name="test_pass", seconds=0.2, output_excerpt="broken"),
    ]
    return Dataset(version="fixture-v1", tasks=tasks), results


def test_json_report_has_required_fields_and_stable_order(tmp_path):
    dataset, results = make_dataset_and_results()
    report = build_report(dataset, "stub", results)
    path = tmp_path / "report.json"
    write_json_report(report, path)
    text = path.read_text(encoding="utf-8")
    payload = json.loads(text)
    assert list(payload.keys()) == EXPECTED_KEY_ORDER
    assert payload["dataset_version"] == "fixture-v1"
    assert payload["harness_version"] == __version__
    assert payload["isolation_level"] == "level-1"
    assert payload["runs_per_task"] == 1
    assert len(payload["results"]) == 2
    assert text.splitlines()[1].startswith('  "')


def test_pass_rates_by_class_aggregates_per_error_class():
    dataset, results = make_dataset_and_results()
    rates = pass_rates_by_class(dataset, results)
    assert rates == {"logic": 1.0, "off-by-one": 0.0}


def test_html_report_contains_class_table_and_failures_section():
    dataset, results = make_dataset_and_results()
    report = build_report(dataset, "stub", results)
    html = render_html_report(report, dataset, tool_note="stand-in note")
    assert "<caption>Pass rate per error class</caption>" in html
    assert '<th scope="col">' in html
    assert '<th scope="col">Scorer</th>' in html
    assert "<h2>Failures</h2>" in html
    assert "py-0002" in html
    assert "stand-in note" in html
    assert 'lang="en"' in html
    assert "&#10007; fail" in html


def test_html_escapes_tool_output():
    dataset, results = make_dataset_and_results()
    results[0].output_excerpt = "<script>alert('x')</script>"
    report = build_report(dataset, "stub", results)
    html = render_html_report(report, dataset)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_html_report_shows_wilson_intervals():
    dataset, results = make_dataset_and_results()
    report = build_report(dataset, "stub", results)
    html = render_html_report(report, dataset)
    assert "100.0% [" in html
    assert "0.0% [" in html


def make_report_payload(tool="stub", passed_count=1, total=2):
    """Return a minimal valid report payload for leaderboard tests."""
    results = []
    for index in range(total):
        passed = index < passed_count
        results.append({
            "task_id": f"py-{index + 1:04d}",
            "tool": tool,
            "passed": passed,
            "score": 1.0 if passed else 0.0,
            "scorer_name": "test_pass",
            "seconds": 0.1,
            "output_excerpt": "excerpt",
            "error": "",
        })
    return {
        "dataset_version": "fixture-v1",
        "tool": tool,
        "created_at": "2026-12-21T00:00:00+00:00",
        "harness_version": __version__,
        "isolation_level": "level-1",
        "results": results,
        "pass_rate_by_class": {},
        "runs_per_task": 1,
    }


def test_load_reports_refuses_malformed_json(tmp_path):
    (tmp_path / "bad.json").write_text("{not json")
    with pytest.raises(ReportError, match="not a readable JSON report"):
        load_reports(tmp_path)


def test_load_reports_refuses_missing_fields(tmp_path):
    payload = make_report_payload()
    del payload["isolation_level"]
    (tmp_path / "partial.json").write_text(json.dumps(payload))
    with pytest.raises(ReportError, match="isolation_level"):
        load_reports(tmp_path)


def test_load_reports_missing_directory_names_the_fix(tmp_path):
    with pytest.raises(ReportError, match="Run 'tracebench run' first"):
        load_reports(tmp_path / "nope")


def test_leaderboard_entries_carry_intervals_and_label_stand_ins():
    reports = [
        make_report_payload(tool="traceback"),
        make_report_payload(tool="baseline", passed_count=0),
    ]
    entries = leaderboard_entries(reports)
    labels = [entry["tool_label"] for entry in entries]
    assert labels[0] == "traceback (stand-in)"
    assert "baseline" in labels
    for entry in entries:
        assert "% [" in entry["rate"]
    stand_in = entries[0]
    assert "stand-in" in stand_in["note"]


def test_leaderboard_html_is_accessible_and_self_contained():
    entries = leaderboard_entries([make_report_payload()])
    html = render_leaderboard_html(entries)
    assert 'lang="en"' in html
    assert "<caption>" in html
    assert '<th scope="col">' in html
    assert "<script" not in html
    assert "<link" not in html


def test_pass_rates_handles_repeated_task_results():
    dataset, results = make_dataset_and_results()
    repeated = results + [Result(
        task_id="py-0001", tool="stub", passed=False, score=0.0,
        scorer_name="test_pass", seconds=0.1, output_excerpt="x",
    )]
    rates = pass_rates_by_class(dataset, repeated)
    assert rates["logic"] == 0.5


def test_build_report_records_runs_and_isolation():
    dataset, results = make_dataset_and_results()
    report = build_report(dataset, "stub", results,
                          runs_per_task=3, isolation_level="level-2")
    assert report.runs_per_task == 3
    assert report.isolation_level == "level-2"


def test_write_json_report_enforces_disk_limit(tmp_path, monkeypatch):
    monkeypatch.setattr("tracebench.report.REPORT_DISK_LIMIT_BYTES", 10)
    dataset, results = make_dataset_and_results()
    report = build_report(dataset, "stub", results)
    with pytest.raises(ReportError, match="disk limit"):
        write_json_report(report, tmp_path / "big.json")


def test_measure_run_disk_sums_file_sizes(tmp_path):
    first = tmp_path / "a.txt"
    first.write_text("abc")
    second = tmp_path / "b.txt"
    second.write_text("de")
    missing = tmp_path / "missing.txt"
    assert measure_run_disk([first, second, missing]) == 5


def test_html_shows_truncated_marker():
    dataset, results = make_dataset_and_results()
    results[0].truncated = True
    report = build_report(dataset, "stub", results)
    html = render_html_report(report, dataset)
    assert "truncated at 1 MB" in html


def test_run_variance_section_appears_for_multi_run_reports():
    task = Task(task_id="py-0001", language="python", error_class="logic",
                prompt="p", broken_code="b",
                hidden_test_path="hidden-tests/task-0001/test_fix.py",
                max_seconds=30, notes="")
    dataset = Dataset(version="fixture-v1", tasks=[task])
    results = [
        Result(task_id="py-0001", tool="stub", passed=True, score=1.0,
               scorer_name="test_pass", seconds=0.1, output_excerpt=""),
        Result(task_id="py-0001", tool="stub", passed=False, score=0.0,
               scorer_name="test_pass", seconds=0.1, output_excerpt=""),
        Result(task_id="py-0001", tool="stub", passed=True, score=1.0,
               scorer_name="test_pass", seconds=0.1, output_excerpt=""),
    ]
    report = build_report(dataset, "stub", results, runs_per_task=3)
    html = render_html_report(report, dataset)
    assert "Run variance" in html
    assert "1.00" in html
    assert "0.00" in html


def test_run_variance_hidden_for_single_run_reports():
    dataset, results = make_dataset_and_results()
    report = build_report(dataset, "stub", results)
    html = render_html_report(report, dataset)
    assert "Run variance" not in html