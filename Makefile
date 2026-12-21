.PHONY: test test-load run-demo validate-dataset

PYTHON := .venv/bin/python

test:
	$(PYTHON) -m pytest tests/ -q -m "not load"

# The load tier runs 1000 tasks (~4 min); it stays out of the default suite.
test-load:
	$(PYTHON) -m pytest tests/e2e/test_load.py -q

run-demo:
	$(PYTHON) -m tracebench.cli --help

validate-dataset:
	$(PYTHON) -m tracebench.dataset datasets/py-errors-v1