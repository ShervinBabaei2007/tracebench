"""Tests for report building: JSON schema, field order, and HTML content."""

import json

from tracebench import __version__
from tracebench.models import Dataset, Result, Task
from tracebench.report import build_report, pass_rates_by_class, render_html_report
from tracebench.report import write_json_report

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