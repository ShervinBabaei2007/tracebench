# Adding a task

Released dataset versions are immutable, so a new task goes into a **new
dataset version**. This guide walks through one complete worked example:
adding `py-0033` to a new version `py-errors-v2`.

## Steps

1. **Pick the error class.** It must be one of the canonical classes
   (`nonetype`, `off-by-one`, `import`, `type-error`, `async-misuse`,
   `index`, `syntax`, `logic`) or a new class justified by 5+ tasks.
2. **Write the broken code yourself.** Original or properly licensed only —
   never copy from Stack Overflow or blogs without attribution. No personal
   data, customer code, or secrets.
3. **Write the reference fix.** The smallest correct change that makes the
   hidden test pass.
4. **Write the hidden test.** Deterministic; imports the candidate as
   `solution`; fails on the broken code; passes on the reference fix.
5. **Create the dataset files** (layout below), with a unique `task_id`
   (never reuse a retired ID), `max_seconds`, and curator notes that
   describe the symptom without giving the answer.
6. **Verify:** `.venv/bin/python -m tracebench.dataset datasets/py-errors-v2`
   must print OK for every task.
7. **Open a pull request.** The maintainer applies the checklist in
   CONTRIBUTING.md.

## Worked example: a missing `return` (class `nonetype`)

`datasets/py-errors-v2/dataset.json` entry:

```json
{
  "task_id": "py-0033",
  "language": "python",
  "error_class": "nonetype",
  "prompt": "The function `double(value)` must return twice its argument. It currently returns None. Fix the bug.",
  "broken_code": "def double(value):\n    value * 2\n",
  "hidden_test_path": "hidden-tests/task-0033/test_fix.py",
  "max_seconds": 30,
  "notes": "The doubled value is computed but never returned."
}
```

`datasets/py-errors-v2/hidden-tests/task-0033/test_fix.py`:

```python
"""Hidden test for py-0033: fails on the broken code, passes on the reference fix."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import solution


def test_double():
    assert solution.double(21) == 42
```

`datasets/py-errors-v2/reference-fixes/task-0033/fixed.py`:

```python
def double(value):
    return value * 2
```

Verification output that must appear:

```
[OK  ] py-0033 (nonetype): fails on broken code, passes on reference fix
```

## Rules recap

- `dataset.json` never contains hidden-test content or reference fixes.
- Hidden tests live only under `hidden-tests/`; reference fixes only under
  `reference-fixes/`.
- The verifier runs every hidden test in a subprocess — never in-process.