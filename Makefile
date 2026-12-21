.PHONY: test run-demo validate-dataset

PYTHON := .venv/bin/python

test:
	$(PYTHON) -m pytest tests/ -q

run-demo:
	$(PYTHON) -m tracebench.cli --help

validate-dataset:
	$(PYTHON) -m tracebench.dataset datasets/py-errors-v1
