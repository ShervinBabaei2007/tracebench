"""Build JSON and HTML reports from run results."""

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

from jinja2 import Environment, FileSystemLoader

from tracebench import __version__
from tracebench.adapters import ADAPTERS
from tracebench.models import Dataset, Report
from tracebench.stats import format_rate_with_interval

REPORT_DISK_LIMIT_BYTES = 2 * 1024 * 1024 * 1024

REQUIRED_REPORT_FIELDS = (
    "dataset_version",
    "tool",
    "created_at",
    "harness_version",
    "isolation_level",
    "results",
    "runs_per_task",
)


class ReportError(Exception):
    """Raised when report files cannot be used to build a leaderboard."""


def _class_of(dataset):
    """Map task IDs to their error classes."""
    return {task.task_id: task.error_class for task in dataset.tasks}


def _count_by_class(class_of, results):
    """Count passed and total results per error class."""
    counts = {}
    for result in results:
        cls = class_of.get(result.task_id, "unknown")
        entry = counts.setdefault(cls, {"passed": 0, "total": 0})
        entry["total"] += 1
        entry["passed"] += int(result.passed)
    return counts


def pass_rates_by_class(dataset, results):
    """Aggregate the pass rate per error class across results."""
    counts = _count_by_class(_class_of(dataset), results)
    return {
        cls: entry["passed"] / entry["total"] for cls, entry in counts.items()
    }


def _run_variance(results):
    """Return per-task median and score range across repeated runs."""
    scores_by_task = {}
    for result in results:
        scores_by_task.setdefault(result.task_id, []).append(result.score)
    variance = []
    for task_id in sorted(scores_by_task):
        scores = scores_by_task[task_id]
        variance.append({
            "task_id": task_id,
            "runs": len(scores),
            "median": median(scores),
            "low": min(scores),
            "high": max(scores),
        })
    return variance


def measure_run_disk(paths):
    """Return the total on-disk size of the given artifact files in bytes."""
    total = 0
    for path in paths:
        candidate = Path(path)
        if candidate.is_file():
            total += candidate.stat().st_size
    return total


def build_report(dataset, tool, results, runs_per_task=1, isolation_level="level-1"):
    """Assemble a Report from a dataset, tool name, and run results."""
    return Report(
        dataset_version=dataset.version,
        tool=tool,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        harness_version=__version__,
        isolation_level=isolation_level,
        results=results,
        pass_rate_by_class=pass_rates_by_class(dataset, results),
        runs_per_task=runs_per_task,
    )


def write_json_report(report, path):
    """Write the report as JSON with stable field order and 2-space indent."""
    text = json.dumps(asdict(report), indent=2) + "\n"
    if len(text.encode("utf-8")) > REPORT_DISK_LIMIT_BYTES:
        raise ReportError(
            f"Report exceeds the {REPORT_DISK_LIMIT_BYTES}-byte per-run disk "
            "limit; stop the run and free space before writing."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def render_html_report(report, dataset, tool_note=""):
    """Render the report as a single self-contained HTML page."""
    classes_by_task = {task.task_id: task.error_class for task in dataset.tasks}
    template_dir = Path(__file__).parent / "templates"
    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    template = env.get_template("report.html.j2")
    overall_passed = sum(1 for result in report.results if result.passed)
    overall_total = len(report.results)
    class_stats = _count_by_class(_class_of(dataset), report.results)
    class_rows = [
        (
            cls,
            class_stats[cls],
            format_rate_with_interval(class_stats[cls]["passed"], class_stats[cls]["total"]),
        )
        for cls in sorted(class_stats)
    ]
    run_variance = _run_variance(report.results) if report.runs_per_task > 1 else []
    return template.render(
        report=report,
        classes_by_task=classes_by_task,
        class_rows=class_rows,
        overall_passed=overall_passed,
        overall_display=format_rate_with_interval(overall_passed, overall_total),
        run_variance=run_variance,
        tool_note=tool_note,
    )


def load_reports(reports_dir):
    """Load every report JSON in the directory, refusing malformed files."""
    root = Path(reports_dir)
    if not root.is_dir():
        raise ReportError(
            f"Reports directory not found: {root}. Run 'tracebench run' first."
        )
    reports = []
    for path in sorted(root.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise ReportError(f"{path} is not a readable JSON report: {exc}") from exc
        missing = [field for field in REQUIRED_REPORT_FIELDS if field not in payload]
        if missing:
            raise ReportError(f"{path} is missing report fields: {', '.join(missing)}")
        reports.append(payload)
    return reports


def leaderboard_entries(reports):
    """Build leaderboard rows with Wilson intervals; stand-ins are labeled."""
    entries = []
    for payload in reports:
        results = payload["results"]
        total = len(results)
        passed = sum(1 for result in results if result["passed"])
        adapter_cls = ADAPTERS.get(payload["tool"])
        stand_in = adapter_cls is not None and bool(adapter_cls.stand_in_note)
        tool_label = f"{payload['tool']} (stand-in)" if stand_in else payload["tool"]
        note = adapter_cls.stand_in_note if stand_in else ""
        entries.append({
            "tool_label": tool_label,
            "dataset": payload["dataset_version"],
            "passed": passed,
            "total": total,
            "rate": format_rate_with_interval(passed, total),
            "date": payload["created_at"],
            "isolation": payload["isolation_level"],
            "note": note,
        })

    def sort_key(entry):
        rate = entry["passed"] / entry["total"] if entry["total"] else 0.0
        return (-rate, entry["tool_label"])

    entries.sort(key=sort_key)
    return entries


def render_leaderboard_html(entries):
    """Render the leaderboard as a single self-contained HTML page."""
    template_dir = Path(__file__).parent / "templates"
    env = Environment(loader=FileSystemLoader(template_dir), autoescape=True)
    template = env.get_template("leaderboard.html.j2")
    return template.render(entries=entries)