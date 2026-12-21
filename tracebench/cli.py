"""Command-line entry point for TraceBench."""

import argparse

from tracebench import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tracebench",
        description="Measure whether AI developer tools actually fix broken code.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"tracebench {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())