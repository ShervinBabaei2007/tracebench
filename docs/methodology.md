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

Deterministic-first is the design: headline numbers must not depend on a model's mood. The planned scorers, in order of preference:

1. **test-pass** (primary for code tasks) — apply the tool's fix to a copy of the broken code, run the hidden test; pass = tests pass.
2. **exact-match** — output equals the expected string after whitespace normalization.
3. **regex** — output matches a required pattern.
4. **exit-code** — a script exits 0.

Each scorer is a pure `(task, tool_output) -> float` function in `[0.0, 1.0]`; an undecided scorer returns `0.0` and records the reason instead of crashing the run. Scorer implementation and unit tests land in Phase 1 Task 2 — they are not part of this dataset commit. An LLM judge is a later phase (Phase 3), admitted only after calibration against human ratings with a published agreement statistic.

## Isolation and known limitations

- Hidden tests and candidate fixes never run in the same process as TraceBench. Every execution is a subprocess with a timeout, a restricted working directory (a temp directory per run), and no shell. This is Level 1 isolation.
- Plainly: Level 1 process isolation is a convenience boundary, not a security boundary. It cannot fully block network access, and a determined task could still attempt to touch files outside its working directory. Only Level 2 (containers, Phase 5) makes a containment claim, and only with the limits below actually enforced.
- Resource limits defined by this methodology (enforcement lands with the runner and `safety.py`, Phase 1): wall time per task = the task's `max_seconds` capped at 120s; memory 512 MB; output 1 MB per task (marked `truncated` beyond that); total run disk 2 GB.
- Code importing dangerous modules is refused without an explicit `--unsafe` opt-in, documented as local-only. This check ships with `safety.py` (Phase 1 Task 3).

## Reproducing numbers

- Dataset verification: `make validate-dataset` (schema + ground truth for all 32 tasks).
- Test suite: `make test`.
- No benchmark run numbers are published yet. Every future number will state the dataset version, tool, harness version, isolation level, and runs per task, plus the exact command that produced it.

## License

Code: MIT (see `LICENSE`). Dataset content — tasks, prompts, broken code, hidden tests, and reference fixes: CC BY 4.0.