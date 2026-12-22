# TraceBench

TraceBench measures whether AI developer tools actually fix broken code, using deterministic task-level scoring on versioned, curated datasets.

Phase 1 dogfood (2026-12-22, py-errors-v1, 32 tasks, Level 1 isolation) compares three honestly-labeled tools: the no-tool baseline passed 0/32 (0.0% [0.0%-10.7%]); the Traceback stand-in passed 4/32 (12.5% [5.0%-28.1%]); and the deterministic rule-based tool rulefix passed 5/32 (15.6% [6.9%-31.8%]). The real Traceback tool was unavailable offline, so its numbers describe a stand-in; rulefix is deterministic by design, not an AI tool. Every published number carries a 95% Wilson score interval.

Status: under construction (Phase 1). No published release results yet.

## Install

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Quick start

```bash
make validate-dataset
tracebench run --tool baseline --dataset py-errors-v1
```

The run writes `reports/baseline-py-errors-v1.json` and `.html`, and ends with `Pass rate: 0/32 tasks (0.0% [0.0%-10.7%]).`

## What it measures

Each task pairs broken Python code with a hidden test that fails on the broken code and passes on a reference fix. A tool receives the prompt and the broken code; its proposed fix is scored by running the hidden test in an isolated subprocess. Every failure is reported — failures are the point. Limitations: Level 1 process isolation is a convenience boundary, not a security boundary (see [docs/methodology.md](docs/methodology.md)).

## Datasets

- `py-errors-v1` — 32 hand-authored Python tasks across 8 error classes. Every hidden test is verified to fail on the broken code and pass on the reference fix (`make validate-dataset`).

## Example reports

- [baseline (no-tool control)](docs/examples/baseline-py-errors-v1.html) · [traceback stand-in](docs/examples/traceback-py-errors-v1.html) · [rulefix (deterministic)](docs/examples/rulefix-py-errors-v1.html) · [leaderboard](docs/examples/leaderboard.html) — JSON alongside each report; regenerate the leaderboard with `tracebench report --html leaderboard.html`.

## Docs

- [Methodology](docs/methodology.md) — task selection, ground-truth verification, scorer definitions, isolation limits, reproduction commands.

## Releasing and token security

To publish a release: bump the version in `pyproject.toml` and `tracebench/__init__.py`, add a `CHANGELOG.md` entry, then run `python -m build`, `twine check dist/*`, and `twine upload dist/*` (username `__token__`, password = your PyPI token), then `git tag` the release.

Token hygiene:

- Keep PyPI tokens in a password manager or environment variable — never in code, fixtures, reports, commits, or chat logs.
- Revoke any token that was exposed (for example, pasted into a chat): PyPI → Account settings → API tokens → Revoke. Revoking never affects packages you already published.
- For CI releases, prefer Trusted Publishing (GitHub Actions + OIDC): no token is created, stored, or pasted, so nothing can leak.

## License

Code: MIT (see `LICENSE`). Dataset content: CC BY 4.0.