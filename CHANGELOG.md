# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `py-errors-smoke`: 5-task subset of py-errors-v1 for CI smoke runs.
- Regression CI workflow (`.github/workflows/ci.yml`) with pass-rate diff checks.
- Static leaderboard generator (`tracebench report --html ...`) per spec §24.
- Parallel execution (`--workers`, ThreadPoolExecutor) with thread-safe memory limiting via a bootstrap runner script.
- Multiple runs per task (`--runs`, minimum 1) with every run's score stored in the report.
- `--isolation 2` container isolation (network off, memory-capped, read-only work mount) with `docker/Dockerfile.runner`.
- Run manifests (`runs/<id>/manifest.json`, gitignored) capturing every run's conditions.
- 2 GB per-run disk check across JSON, HTML, and manifest artifacts (checked before writing).
- Output truncation flag (`Result.truncated`) surfaced in JSON and HTML reports.
- Run variance (median and range per task) shown for multi-run reports.
- Judge calibration tooling (`tracebench/calibration.py`): Cohen's κ, shared score binning, and a calibration summary — ready for use once a local judge model and 50+ human ratings exist.
- Claude Code adapter (`claude`): registered and stub-tested; a real cloud AI tool that needs a paid Claude login the owner does not have, so it stays off the leaderboard until access exists.
- rulefix adapter: a deterministic, clearly-labeled rule-based auto-fixer (missing colons + missing stdlib imports) — a non-AI comparison tool. Adapter labeling was generalized so the leaderboard labels each tool honestly from its registry.
- Release tooling pinned in dev extras (`build`, `twine`); `python -m build` + `twine check` pass on 0.1.0 artifacts.

## [0.1.0] - 2026-12-21

Initial MVP release: a working evaluation harness with a validated dataset,
deterministic scoring, isolated execution, and honest dogfood numbers.

### Added

- Package scaffold (`tracebench` 0.1.0): dataclass models, CLI, packaging, pytest suite.
- Dataset `py-errors-v1`: 32 hand-authored Python tasks across 8 error classes; every hidden test verified to fail on the broken code and pass on the reference fix (`make validate-dataset`, 32/32).
- Dataset loader with loud validation (errors name the exact task and field) and subprocess-based ground-truth verification.
- Safety execution helpers (Level 1 isolation): subprocess with timeout capped at 120s, 512 MB memory limit, ~1 MB output cap, dangerous-import refusal without `--unsafe` (local-only opt-in).
- Deterministic scorers: test-pass, exact-match, regex, exit-code — pure functions that never crash a run.
- Adapters: `baseline` (no-tool control) and `traceback` (clearly-labeled deterministic local stand-in; the real tool was unavailable offline; delegates to `TRACEBENCH_TRACEBACK_CMD` when configured).
- Runner: per-task failure isolation (adapter crash, timeout, unsafe import, undecided scorer recorded as data), progress output, 500-char excerpt cap.
- Reports: stable-field-order JSON plus an accessible, offline HTML page (per-class pass rates, per-task table with scorer column, failures section).
- CLI: `run`, `datasets`, `--version`; unknown tools/datasets exit non-zero with options listed; every error names the fix.
- Test tiers: unit + E2E (mini-dataset fixture, real CLI, stub adapters) + load (1000 synthetic tasks via `make test-load`, memory-bounded).
- 95% Wilson score intervals on every published number (HTML reports, CLI summary, README), implemented once in `tracebench/stats.py`.
- Judge scorer (dormant until calibrated): pinned prompt version, local-first delegation, budget cap with `judge_stopped: budget_exhausted`, per-call usage logging, harness-version-invalidated cache.
- Dogfood results (2026-12-21, py-errors-v1, Level 1): baseline 0/32, 0.0% [0.0%-10.7%]; traceback stand-in 4/32, 12.5% [5.0%-28.1%]. Example reports committed under `docs/examples/`.
- Governance docs: CONTRIBUTING.md, SECURITY.md, CODE_OF_CONDUCT.md (Contributor Covenant v2.1).
- Contribution guides: docs/adding-a-task.md, docs/adding-a-tool.md.

### Changed

- `Report` dataclass field order fixed: required fields now precede defaulted ones (the module was previously unimportable).
- Leaderboard is static HTML per spec §24 (no JavaScript framework), which supersedes the "(React)" mention in §8; decision recorded in docs/methodology.md.
- Docker image intentionally skipped per spec §25: `pip install` covers the single-machine workflow, so an image would add maintenance without removing real friction.

### Notes

Honest status of pending items (not gaps in the harness itself):

- Judge calibration needs ≥50 human ratings plus a published agreement statistic — a human task; the judge stays dormant until then, and deterministic scores remain the headline.
- PyPI publishing is pending owner credentials and authorization.
- The demo screen recording and the CI badge (no GitHub remote configured yet) are pending human tasks.
- The 2 GB total-run disk check is not implemented yet; documented in docs/methodology.md.