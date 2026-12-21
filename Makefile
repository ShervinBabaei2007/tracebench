.PHONY: test run-demo

PYTHON := .venv/bin/python

test:
	$(PYTHON) -m pytest tests/ -q

run-demo:
	$(PYTHON) -m tracebench.cli --help