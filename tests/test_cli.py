"""Tests for the TraceBench CLI."""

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


def test_help_flag_works(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--help"])
    captured = capsys.readouterr()
    assert exit_info.value.code == 0
    assert "fix broken code" in captured.out


def test_datasets_lists_available_versions(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    dataset_dir = tmp_path / "datasets" / "fake-v1"
    dataset_dir.mkdir(parents=True)
    (dataset_dir / "dataset.json").write_text("{}")
    assert main(["datasets"]) == 0
    assert "fake-v1" in capsys.readouterr().out


def test_unknown_tool_exits_nonzero_with_options(capsys):
    assert main(["run", "--tool", "bogus", "--dataset", "x"]) == 2
    captured = capsys.readouterr()
    assert "baseline" in captured.err
    assert "traceback" in captured.err


def test_unknown_dataset_exits_nonzero_with_options(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "datasets").mkdir()
    assert main(["run", "--tool", "baseline", "--dataset", "nope"]) == 2
    assert "Available datasets: none" in capsys.readouterr().err


def test_workers_below_one_exits_nonzero_with_fix(capsys):
    assert main(["run", "--tool", "baseline", "--dataset", "x", "--workers", "0"]) == 2
    assert "--workers" in capsys.readouterr().err


def test_runs_below_one_exits_nonzero_with_fix(capsys):
    assert main(["run", "--tool", "baseline", "--dataset", "x", "--runs", "0"]) == 2
    assert "--runs" in capsys.readouterr().err


def test_isolation_two_without_docker_names_the_fix(monkeypatch, capsys):
    monkeypatch.setattr("tracebench.safety.isolation_ready", lambda: False)
    assert main(["run", "--tool", "baseline", "--dataset", "x", "--isolation", "2"]) == 2
    err = capsys.readouterr().err
    assert "docker build" in err
    assert "--isolation 1" in err