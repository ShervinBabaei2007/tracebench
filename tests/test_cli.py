"""Smoke tests for the Phase 0 CLI scaffold."""

import subprocess
import sys

import pytest

from tracebench import __version__
from tracebench.cli import build_parser, main


def test_version_flag_prints_version(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    captured = capsys.readouterr()
    assert exit_info.value.code == 0
    assert __version__ in captured.out


def test_parser_has_description():
    parser = build_parser()
    assert "fix broken code" in parser.description


def test_installed_console_script(capsys):
    completed = subprocess.run(
        [sys.executable, "-m", "tracebench.cli", "--version"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0
    assert __version__ in completed.stdout