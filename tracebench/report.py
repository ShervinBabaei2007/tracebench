"""Build JSON and HTML reports from run results."""

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from tracebench import __version__, safety
from tracebench.models import Dataset, Report
from tracebench.stats import format_rate_with_interval


def _class_counts(dataset, results):
    """Count passed and total tasks per error class."""
    counts = {}
    for task, result in zip(dataset.tasks, results):
        entry = counts.setdefault(task.error_class, {"passed": 0, "total": 0})
        entry["total"] += 1
        entry["passed"] += int(result.passed)
    return counts


def pass_rates_by_class(dataset, results):
    """Aggregate the pass rate per error class across results."""
    counts = _class_counts(dataset, results)
    return {
        cls: entry["passed"] / entry["total"] for cls, entry in counts.items()
    }


def build_report(dataset, tool, results):
    """Assemble a Report from a dataset, tool name, and run results."""
    return Report(
        dataset_version=dataset.version,
        tool=tool,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        harness_version=__version__,
        isolation_level=safety.ISOLATION_LEVEL,
        results=results,
        pass_rate_by_class=pass_rates_by_class(dataset, results),
        runs_per_task=1,
    )


def write_json_report(report, path):
    """Write the report as JSON with stable field order and 2-space indent."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(report)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def render_html_report(report, dataset, tool_note=""):
    """Render the report as a single self-contained HTML page."""
    classes_by_task = {task.task_id: task.error_class for task in dataset.tasks}
    template_dir = Path(__file__).parent / "templates"
    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    template = env.get_template("report.html.j2")
    overall_passed = sum(1 for result in report.results if result.passed)
    overall_total = len(report.results)
    class_stats = _class_counts(dataset, report.results)
    class_rows = [
        (
            cls,
            class_stats[cls],
            format_rate_with_interval(class_stats[cls]["passed"], class_stats[cls]["total"]),
        )
        for cls in sorted(class_stats)
    ]
    return template.render(
        report=report,
        classes_by_task=classes_by_task,
        class_rows=class_rows,
        overall_passed=overall_passed,
        overall_display=format_rate_with_interval(overall_passed, overall_total),
        tool_note=tool_note,
    )