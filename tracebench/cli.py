"""Command-line entry point for TraceBench."""

import argparse
import sys
from functools import partial
from pathlib import Path

from tracebench import __version__
from tracebench.adapters import ADAPTERS, available_adapter_names
from tracebench.dataset import DatasetError, list_dataset_versions, load_dataset
from tracebench.report import build_report, render_html_report, write_json_report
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

    subcommands.add_parser("datasets", help="List available dataset versions.")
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


def _cmd_run(args):
    """Run one tool against one dataset and write both report formats."""
    if args.tool not in ADAPTERS:
        names = ", ".join(available_adapter_names())
        print(
            f"Unknown tool '{args.tool}'. Available tools: {names}. "
            f"See 'tracebench run --help' for usage.",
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

    dataset_dir = DATASETS_ROOT / args.dataset
    dataset = load_dataset(dataset_dir)
    adapter = ADAPTERS[args.tool]()
    scorer = partial(test_pass, dataset_root=dataset_dir, unsafe=args.unsafe)
    results = run_dataset(dataset, adapter, scorer)
    report = build_report(dataset, adapter.name, results)

    report_dir = Path(args.report_dir)
    stem = f"{args.tool}-{args.dataset}"
    json_path = report_dir / f"{stem}.json"
    html_path = report_dir / f"{stem}.html"
    write_json_report(report, json_path)
    tool_note = getattr(adapter, "stand_in_note", "")
    html_path.write_text(render_html_report(report, dataset, tool_note), encoding="utf-8")

    passed = sum(1 for result in results if result.passed)
    total = len(results)
    print(f"Reports written: {json_path} and {html_path}")
    print(f"Pass rate: {passed}/{total} tasks ({format_rate_with_interval(passed, total)}).")
    return 0


def main(argv=None):
    """Parse arguments and dispatch the requested command."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "datasets":
            return _cmd_datasets()
        return _cmd_run(args)
    except DatasetError as exc:
        print(f"Dataset error: {exc} Fix the dataset files and retry.", file=sys.stderr)
        return 1
    except OSError as exc:
        print(
            f"Harness error: {exc} Check write permissions and disk space, then retry.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())