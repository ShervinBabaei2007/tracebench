# TraceBench

TraceBench is an open-source benchmark that measures whether AI developer tools actually fix broken code, using deterministic task-level scoring on versioned, curated datasets.

Status: under construction (Phase 0 scaffold). No published results yet.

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