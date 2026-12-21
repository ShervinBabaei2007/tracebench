# Contributing to TraceBench

Thanks for your interest in improving TraceBench! This guide covers local
setup, proposing tasks and tool adapters, and reporting bugs.

## Local development setup

1. `git clone <repo-url> && cd tracebench`
2. `python3 -m venv .venv`
3. `.venv/bin/pip install -e ".[dev]"`
4. `make test` — the full suite must pass
5. `make validate-dataset` — every hidden test must verify (32/32)

Always use `.venv/bin/python`, `.venv/bin/pip`, and `.venv/bin/tracebench`.

## Proposing a task

Released dataset versions are immutable — new tasks go into a new dataset
version (e.g. `py-errors-v2`), and task IDs are stable and never reused.

1. Create `datasets/<new-version>/` with `dataset.json`, one hidden test per
   task (`hidden-tests/task-NNNN/test_fix.py`), and one reference fix per
   task (`reference-fixes/task-NNNN/fixed.py`).
2. Write the broken code yourself or license it properly — never copy from
   Stack Overflow or blogs without attribution. No personal data, customer
   code, or secrets, ever.
3. Hidden tests must import the candidate as `solution`, be deterministic,
   fail on the broken code, and pass on the reference fix.
4. Give every task a unique `task_id`, a `max_seconds` timeout, and curator
   notes that describe the symptom without giving the answer.
5. Verify with `.venv/bin/python -m tracebench.dataset datasets/<new-version>`
   — every task must report OK.
6. Open a pull request. The maintainer applies the review checklist below.

See `docs/adding-a-task.md` for a complete worked example.

## Proposing a tool adapter

1. Add one file per tool under `tracebench/adapters/` (max ~100 lines).
2. Subclass `ToolAdapter`, set `name`, and implement `solve(task) -> str`.
3. Never import scorers or know how scoring works inside an adapter.
4. State in the class docstring which tool version it was tested against.
5. If the tool is a stand-in or simulation, label it clearly (set
   `stand_in_note`) — stand-in results are never presented as real.
6. Register the adapter in `tracebench/adapters/__init__.py` and add tests.

See `docs/adding-a-tool.md` for a complete worked example.

## Reporting bugs

- Normal bugs: open a GitHub issue with your TraceBench version
  (`tracebench --version`), the exact command, and the observed output.
- Security vulnerabilities: follow `SECURITY.md` (private disclosure only).
- Suspicious published numbers: open an issue naming the number and the run
  that produced it. Every published number must be reproducible.

## Maintainer review checklist

- [ ] Broken code is original or properly licensed; no copy-paste from
      Stack Overflow or blogs without attribution.
- [ ] Hidden test exists, is deterministic, and passes on the reference fix.
- [ ] Task has `max_seconds`, curator notes, and a unique `task_id`.
- [ ] No personal data, no customer code, no secrets anywhere in the task.
- [ ] Error class matches an existing class, or a new class is proposed with
      5+ tasks to justify it.
- [ ] `make test` and dataset verification pass; comment audit (spec §17)
      passes on the diff.

## Code style

Comments are at most two sentences and explain why, not what. Docstrings are
one sentence, present tense. Functions stay near 30 lines with at most three
parameters. Stdlib first; new dependencies need a one-line justification.