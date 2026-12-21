"""Tests for the subprocess execution and dangerous-import helpers."""

import subprocess

import pytest

from tracebench import safety

PASSING_TEST = "import solution\n\n\ndef test_f():\n    assert solution.f() == 42\n"


def test_find_dangerous_imports_detects_listed_modules():
    code = "import os\nimport math\nfrom socket import socket\n"
    assert safety.find_dangerous_imports(code) == ["os", "socket"]


def test_find_dangerous_imports_ignores_clean_code():
    code = "import math\n\n\ndef f(x):\n    return math.sqrt(x)\n"
    assert safety.find_dangerous_imports(code) == []


def test_run_pytest_on_solution_returns_zero_for_passing_solution():
    completed = safety.run_pytest_on_solution(PASSING_TEST, "def f():\n    return 42\n", 30)
    assert completed.returncode == 0


def test_run_pytest_on_solution_returns_nonzero_for_failing_solution():
    completed = safety.run_pytest_on_solution(PASSING_TEST, "def f():\n    return 0\n", 30)
    assert completed.returncode != 0


def test_run_pytest_on_solution_refuses_dangerous_imports():
    solution = "import socket\n\n\ndef f():\n    return 1\n"
    with pytest.raises(safety.UnsafeImportError):
        safety.run_pytest_on_solution(PASSING_TEST, solution, 30)


def test_run_pytest_on_solution_unsafe_opt_in_runs_dangerous_code():
    solution = "import socket\n\n\ndef f():\n    return 42\n"
    completed = safety.run_pytest_on_solution(PASSING_TEST, solution, 30, unsafe=True)
    assert completed.returncode == 0


def test_run_python_script_returns_exit_code():
    completed = safety.run_python_script("raise SystemExit(3)\n", 30)
    assert completed.returncode == 3


def test_run_pytest_on_solution_times_out_on_hanging_solution():
    test_source = "import solution\n\n\ndef test_f():\n    solution.f()\n"
    solution = "def f():\n    while True:\n        pass\n"
    with pytest.raises(subprocess.TimeoutExpired):
        safety.run_pytest_on_solution(test_source, solution, 1)