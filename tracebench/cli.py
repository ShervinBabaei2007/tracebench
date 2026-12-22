"""Command-line entry point for TraceBench."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from functools import partial
from pathlib import Path

from tracebench import __version__, safety
from tracebench.adapters import ADAPTERS, available_adapter_names
from tracebench.dataset import DatasetError, list_dataset_versions, load_dataset
from tracebench.report import (
    REPORT_DISK_LIMIT_BYTES,
    ReportError,
    build_report,
    leaderboard_entries,
    load_reports,
    measure_run_disk,
    render_html_report,
    render_leaderboard_html,
    write_json_report,
)
from tracebench.runner import run_dataset
from tracebench.scorers.deterministic import test_pass
from tracebench.stats import format_rate_with_interval

DATASETS_ROOT = Path("datasets")


def build_parser():
    """Build the argparse parser for the TraceBench CLI."""
    parser = argparse.ArgumentParser(
        prog="tracebench",
        description="Measure whether AI developer tools actually fix broken code.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"tracebench {__version__}",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    run_parser = subcommands.add_parser(
        "run",
        help="Run a tool against a dataset and write JSON and HTML reports.",
    )
    run_parser.add_argument(
        "--tool", required=True, help="Adapter name to evaluate."
    )
    run_parser.add_argument(
        "--dataset", required=True, help="Dataset version, e.g. py-errors-v1."
    )
    run_parser.add_argument(
        "--report-dir",
        default="reports",
        help="Directory for the generated reports (default: reports/).",
    )
    run_parser.add_argument(
        "--unsafe",
        action="store_true",
        help="Allow dangerous-module imports in tool output. Local-only opt-in.",
    )
    run_parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Parallel task workers (default: 1).",
    )
    run_parser.add_argument(
        "--runs",
        type=int,
        default=1,
        help="Runs per task for nondeterministic tools (default: 1, minimum 1).",
    )
    run_parser.add_argument(
        "--isolation",
        type=int,
        choices=(1, 2),
        default=1,
        help="1 = subprocess isolation (default); 2 = Docker container.",
    )

    subcommands.add_parser("datasets", help="List available dataset versions.")

    report_parser = subcommands.add_parser(
        "report",
        help="Generate a static leaderboard HTML page from report JSON files.",
    )
    report_parser.add_argument(
        "--reports-dir",
        default="reports",
        help="Directory containing report JSON files (default: reports/).",
    )
    report_parser.add_argument(
        "--html", required=True, help="Output path for the leaderboard HTML file."
    )
    return parser


def _cmd_datasets():
    """Print the available dataset versions."""
    versions = list_dataset_versions(DATASETS_ROOT)
    if not versions:
        print("No datasets found. Add one under datasets/<version>/dataset.json.")
        return 0
    print("Available datasets:")
    for version in versions:
        print(f"  {version}")
    return 0


def _validate_run_args(args):
    """Return a non-zero exit code for invalid run options, else None."""
    if args.workers < 1:
        print(
            "--workers must be at least 1. Pass a positive integer, e.g. --workers 4.",
            file=sys.stderr,
        )
        return 2
    if args.runs < 1:
        print(
            "--runs must be at least 1. Pass a positive integer, e.g. --runs 3.",
            file=sys.stderr,
        )
        return 2
    if args.tool not in ADAPTERS:
        names = ", ".join(available_adapter_names())
        print(
            f"Unknown tool '{args.tool}'. Available tools: {names}. "
            f"See 'tracebench run --help' for usage.",
            file=sys.stderr,
        )
        return 2
    if args.isolation == 2 and not safety.isolation_ready():
        print(
            f"Level 2 isolation requires Docker and the image '{safety.CONTAINER_IMAGE}'. "
            f"Build it with: docker build -t {safety.CONTAINER_IMAGE} "
            f"-f {safety.CONTAINER_DOCKERFILE} . Or run with --isolation 1.",
            file=sys.stderr,
        )
        return 2
    versions = list_dataset_versions(DATASETS_ROOT)
    if args.dataset not in versions:
        available = ", ".join(versions) if versions else "none"
        print(
            f"Unknown dataset '{args.dataset}'. Available datasets: {available}. "
            f"Run 'tracebench datasets' to list versions.",
            file=sys.stderr,
        )
        return 2
    return None


def _build_manifest(args, dataset, adapter, started_at, finished_at, tasks_run):
    """Return (run_id, manifest_text) capturing this run's conditions."""
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    manifest = {
        "run_id": run_id,
        "harness_version": __version__,
        "dataset_version": dataset.version,
        "tool": adapter.name,
        "isolation_level": f"level-{args.isolation}",
        "workers": args.workers,
        "runs_per_task": args.runs,
        "judge_budget_usd": os.environ.get("TRACEBENCH_JUDGE_BUDGET_USD", "unset"),
        "started_at": started_at,
        "finished_at": finished_at,
        "python_version": sys.version.split()[0],
        "platform": sys.platform,
        "tasks_run": tasks_run,
    }
    return run_id, json.dumps(manifest, indent=2) + "\n"


def _cmd_run(args):
    """Run one tool against one dataset and write both report formats."""
    invalid = _validate_run_args(args)
    if invalid is not None:
        return invalid
    dataset_dir = DATASETS_ROOT / args.dataset
    dataset = load_dataset(dataset_dir)
    adapter = ADAPTERS[args.tool]()
    scorer = partial(
        test_pass, dataset_root=dataset_dir, unsafe=args.unsafe, isolation=args.isolation
    )
    started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    results = run_dataset(dataset, adapter, scorer, workers=args.workers, runs=args.runs)
    finished_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    report = build_report(
        dataset, adapter.name, results,
        runs_per_task=args.runs, isolation_level=f"level-{args.isolation}",
    )

    report_dir = Path(args.report_dir)
    stem = f"{args.tool}-{args.dataset}"
    json_path = report_dir / f"{stem}.json"
    html_path = report_dir / f"{stem}.html"
    write_json_report(report, json_path)
    tool_note = getattr(adapter, "stand_in_note", "")
    html_text = render_html_report(report, dataset, tool_note)
    run_id, manifest_text = _build_manifest(
        args, dataset, adapter, started_at, finished_at, len(results)
    )
    projected = (
        measure_run_disk([json_path])
        + len(html_text.encode("utf-8"))
        + len(manifest_text.encode("utf-8"))
    )
    if projected > REPORT_DISK_LIMIT_BYTES:
        raise ReportError(
            f"Run artifacts would use {projected} bytes, exceeding the "
            f"{REPORT_DISK_LIMIT_BYTES}-byte per-run disk limit; stop and free space."
        )
    html_path.write_text(html_text, encoding="utf-8")
    manifest_dir = Path("runs") / run_id
    manifest_dir.mkdir(parents=True, exist_ok=True)
    (manifest_dir / "manifest.json").write_text(manifest_text, encoding="utf-8")

    passed = sum(1 for result in results if result.passed)
    total = len(results)
    print(f"Reports written: {json_path} and {html_path}")
    print(f"Manifest written: runs/{run_id}/manifest.json")
    print(f"Pass rate: {passed}/{total} tasks ({format_rate_with_interval(passed, total)}).")
    return 0


def _cmd_report(args):
    """Generate a static leaderboard HTML page from the report JSON files."""
    try:
        reports = load_reports(Path(args.reports_dir))
    except ReportError as exc:
        print(f"Report error: {exc}", file=sys.stderr)
        return 1
    if not reports:
        print(
            f"No report JSON files in {args.reports_dir}. Run 'tracebench run' first.",
            file=sys.stderr,
        )
        return 1
    out_path = Path(args.html)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html = render_leaderboard_html(leaderboard_entries(reports))
    out_path.write_text(html, encoding="utf-8")
    print(f"Leaderboard written: {out_path}")
    return 0


def main(argv=None):
    """Parse arguments and dispatch the requested command."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "datasets":
            return _cmd_datasets()
        if args.command == "report":
            return _cmd_report(args)
        return _cmd_run(args)
    except DatasetError as exc:
        print(f"Dataset error: {exc} Fix the dataset files and retry.", file=sys.stderr)
        return 1
    except ReportError as exc:
        print(f"Report error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(
            f"Harness error: {exc} Check write permissions and disk space, then retry.",
            file=sys.stderr,
        )
        return 1
    except Exception as exc:
        print(
            f"Harness error: {type(exc).__name__}: {exc}. Report this bug with "
            "'tracebench --version' and the command you ran.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())