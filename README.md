# TraceBench

TraceBench is an open-source benchmark that measures whether AI developer tools actually fix broken code, using deterministic task-level scoring on versioned, curated datasets.

Status: under construction (Phase 1 in progress). No published benchmark results yet.

## Datasets

- `py-errors-v1` — 32 hand-authored Python tasks across 8 error classes. Every hidden test is verified to fail on the broken code and pass on the reference fix (`make validate-dataset`). See `docs/methodology.md`.

Dataset content is CC BY 4.0; code is MIT (see `LICENSE`).

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Usage

```bash
make test          # run the test suite
tracebench --version
```