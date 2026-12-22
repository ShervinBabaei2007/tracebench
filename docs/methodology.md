# Methodology

How TraceBench's dataset was built, how it is verified, and what current numbers can and cannot claim.

## Dataset: py-errors-v1

- 32 hand-authored Python tasks: 8 error classes × 4 tasks each — `nonetype`, `off-by-one`, `import`, `type-error`, `async-misuse`, `index`, `syntax`, `logic` (the canonical class names from the spec).
- Selection rationale: each class is a common failure mode AI coding tools actually hit in real Python code. Every task is small (one function or module), self-contained, and deterministic, so scores reflect the fix and not environment noise.
- All broken code is original, hand-authored for this dataset. Nothing is copied from Stack Overflow, blogs, or customer code. No personal data and no secrets appear in any task.
- Every task carries a unique `task_id` (stable, never reused), a `max_seconds` timeout (30s), a prompt for the evaluated tool, and curator notes that describe the symptom without giving the answer.

## Layout and immutability

```
datasets/py-errors-v1/
├── dataset.json                        # public metadata only
├── hidden-tests/task-NNNN/test_fix.py  # private test files
└── reference-fixes/task-NNNN/fixed.py  # reference fixes (answer key)
```

- `dataset.json` never contains hidden-test content or reference fixes: a scorer must not be able to read its own answer key by accident. The loader passes hidden-test paths explicitly to the scorer.
- Reference fixes live in the repository because curators need them for verification. Evaluated tools receive only the prompt and broken code — never the hidden tests or the reference fixes.
- Dataset versions are immutable: `py-errors-v1` is never edited after release; corrections get `py-errors-v2`. Retired task IDs are never reassigned.

## Ground-truth verification

Every hidden test must fail on the broken code and pass on the reference fix. This is checked by running each hidden test in a subprocess — never in the same process as TraceBench:

1. `make validate-dataset` loads and schema-validates the dataset (loud failures naming the exact task and field).
2. For each task, the verifier writes the broken code — then the reference fix — as `solution.py` into a temporary directory, copies the hidden test beside it, and runs pytest there with a timeout of the task's `max_seconds`.
3. The broken run must exit non-zero; the fixed run must exit zero.

Hidden tests import the candidate fix as module `solution` from their own directory; the verifier places the candidate there as `solution.py`.

**Result:** 32/32 tasks verified on 2026-12-21 (Python 3.14.4, pytest 9.0.2) — every hidden test fails on the broken code and passes on the reference fix. Reproduce with `make validate-dataset`.

## Scoring

Deterministic-first is the design: headline numbers must not depend on a model's mood. The four deterministic scorers, in order of preference:

1. **test-pass** (primary for code tasks) — apply the tool's fix to a copy of the broken code, run the hidden test in an isolated subprocess; pass = tests pass.
2. **exact-match** — output equals the expected string after whitespace normalization.
3. **regex** — output matches a required pattern.
4. **exit-code** — a script exits 0.

The runner applies test-pass to every py-errors-v1 task (all are Python code tasks). exact-match, regex, and exit-code are implemented and unit-tested for other task types; py-errors-v1 does not use them yet. Each scorer is a pure `(task, tool_output) -> float` function in `[0.0, 1.0]`; a scorer that cannot decide records the reason and scores 0.0 instead of crashing the run. Scorers never read `dataset.json` — hidden-test paths come only from the runner. An LLM judge is a later phase (Phase 3), admitted only after calibration against human ratings with a published agreement statistic.

## Isolation and known limitations

- Hidden tests and candidate fixes never run in the same process as TraceBench. Level 1 (default): every execution is a subprocess with a timeout, a fresh temporary working directory, and no shell. Level 2 (`--isolation 2`): execution runs in a Docker container with `--network=none`, a 512 MB memory cap, and a read-only work mount. Every report records its `isolation_level`.
- Enforced (`tracebench/safety.py`): wall time per task = the task's `max_seconds` capped at 120s; memory 512 MB per run (a bootstrap runner script applies `resource.setrlimit` inside each child — thread-safe); captured output capped at ~1 MB per task; refusal to run code importing dangerous modules (`os`, `sys`, `subprocess`, `socket`, and others) without an explicit `--unsafe` opt-in, documented as local-only.
- Known gaps, stated honestly: the `truncated` flag is set on capped runs but not yet surfaced in report JSON (the report schema is fixed by the spec). The 2 GB per-run disk check applies to report writes; total disk usage across all run artifacts is not measured yet.
- Plainly: Level 1 process isolation is a convenience boundary, not a security boundary — it cannot fully block network access. Level 2 makes a containment claim (network off, memory-capped) but assumes the host Docker daemon itself is trustworthy.

## Production hardening (Phase 5)

- **Parallel execution:** `--workers N` (default 1, ThreadPoolExecutor) runs tasks in parallel; each worker gets its own isolated temp working directory inside the safety helpers, and progress lines print from the collecting thread so they never interleave. Verified: `--workers 4` produces identical per-task scores to serial (E2E test) and completes the 1000-task synthetic dataset.
- **Multiple runs per task:** `--runs N` (minimum 1) repeats each task consecutively; every run's score is stored in the report and `runs_per_task` records the count. Deterministic tools default to 1 run (spec §6).
- **Isolation levels:** Level 2 requires the `tracebench-runner` image — build it once with `docker build -t tracebench-runner -f docker/Dockerfile.runner .`; without Docker or the image the CLI refuses with build instructions.
- **Run manifest:** every `tracebench run` writes `runs/<id>/manifest.json` (harness version, dataset, tool, isolation, workers, runs, judge-budget setting, start/end timestamps, Python version, platform) so a reader can reconstruct the run's conditions. `runs/` and `.judge-cache/` are gitignored.
- **Release verification:** `python -m build` and `twine check` pass on the 0.1.0 artifacts. PyPI upload is pending owner credentials and authorization; the distribution Docker image is intentionally skipped per spec §25.

## Judge scorer (Phase 3 — implemented, dormant until calibrated)

- `tracebench/scorers/judge.py` implements the judge: pinned prompt version (`judge-prompt-v1`), local-first delegation via `TRACEBENCH_JUDGE_CMD` (stdin = judge prompt, stdout = JSON verdict), malformed or out-of-range verdicts raise `judge_error` and are never silently scored, timeouts retry twice then mark the judge unavailable, a budget cap via `TRACEBENCH_JUDGE_BUDGET_USD` (unset = no cap with a one-time warning; exhausted = judge scoring stops with `judge_stopped: budget_exhausted` while deterministic scoring continues), per-call usage logging (`runs/<id>/judge-usage.jsonl`), and a `.judge-cache/` cache keyed on prompt + output + model + harness version (a harness version change invalidates the whole cache).
- **The judge is dormant in runs:** calibration requires ≥50 human ratings on judge-scored outputs plus a published agreement statistic (Cohen's κ) before first use — a human task that has not happened yet. Deterministic scores remain the headline; the report's Scorer column separates deterministic from judge scores visually.
- Cloud API use is an explicit, owner-approved opt-in; API keys live in environment variables only (`TRACEBENCH_JUDGE_API_KEY`), never in code, fixtures, reports, or logs.

## Hardening (Phase 2)

- **Timeouts:** a hanging task is recorded (`error="timeout"`) and the run continues — verified by runner and E2E tests.
- **Determinism:** two identical runs produce identical per-task scores and class rates — verified by `test_determinism_two_identical_runs`.
- **Excerpt cap:** tool output excerpts are capped at 500 chars in the runner — verified by `test_output_excerpt_is_capped_at_500_chars`.
- **Output cap:** captured subprocess output is capped at ~1 MB per task in `safety.py`.
- **Error messages:** every CLI error names what failed and what to do next (spec §12).

## Dogfood results (Phase 1)

Run on 2026-12-22 against py-errors-v1 (32 tasks), harness 0.1.0, Level 1 isolation, 1 run per task:

| Tool | Passed | Pass rate (95% Wilson interval) |
|---|---|---|
| baseline (no-tool control) | 0/32 | 0.0% [0.0%-10.7%] |
| traceback (deterministic stand-in) | 4/32 | 12.5% [5.0%-28.1%] |
| rulefix (deterministic rule-based, not AI) | 5/32 | 15.6% [6.9%-31.8%] |

Every published number carries a 95% Wilson score interval, computed in one place (`tracebench/stats.py`) and never reimplemented inline. Intervals appear in the HTML reports, the CLI summary, the README, and the leaderboard.

**The traceback numbers describe a stand-in, not the real tool.** The real Traceback tool was unavailable offline, so the Phase 1 `traceback` adapter is a clearly-labeled deterministic local stand-in: it adds missing stdlib imports for modules the code references, which is why only the `import` class passes. The adapter delegates to an external command when `TRACEBENCH_TRACEBACK_CMD` is configured; real-tool numbers will be published when the tool is available. No number in this project is picked from a lucky run, and no failure is dropped from a report.

**rulefix is a deterministic rule-based tool, not an AI tool.** It applies two generic auto-fix rules — add a missing colon to compound-statement header lines, and add missing stdlib imports — which is why it passes the `import` class plus one `syntax` task. Its score reflects those rules only, and the leaderboard labels it `(deterministic)`.

Example reports (JSON + HTML) live in `docs/examples/`. The `reports/` directory stays gitignored because reports are run artifacts; committing the tool examples under `docs/examples/` and linking them from the README satisfied the acceptance requirement without changing `.gitignore`.

## Leaderboard (Phase 4)

- `tracebench report --html leaderboard.html` generates a static, self-contained leaderboard from the report JSON files — no server, no database, no JavaScript framework (spec §24 governs; it supersedes the "(React)" mention in §8, decision recorded in CHANGELOG.md).
- Every rate carries a 95% Wilson interval; the generator refuses malformed or incomplete reports, and each tool is labeled honestly from the adapter registry (e.g. `(stand-in)`, `(deterministic)`).
- Accessibility and performance budgets met: semantic tables with captions and scoped headers, `lang` attribute, zero external requests, page far below the 200 KB budget.
- The leaderboard compares three labeled tools (baseline, traceback stand-in, rulefix). Comparing *real AI tools* still needs tool access — the owner has no paid Claude and the copilot CLI is not installed — so that stays pending (tool selection is an owner decision, spec §18).

## Reproducing numbers

- Dataset verification (schema + ground truth, 32 tasks): `make validate-dataset`
- Test suite (unit + end-to-end tiers): `make test`
- Load tier (1000 synthetic tasks, a few minutes): `make test-load`
- Dogfood runs: `tracebench run --tool baseline --dataset py-errors-v1` and `tracebench run --tool traceback --dataset py-errors-v1`
- Leaderboard: `tracebench report --html leaderboard.html`
- Every published number states its dataset version, tool, harness version, isolation level, and runs per task; the report JSON carries all of them.

## License

Code: MIT (see `LICENSE`). Dataset content — tasks, prompts, broken code, hidden tests, and reference fixes: CC BY 4.0.