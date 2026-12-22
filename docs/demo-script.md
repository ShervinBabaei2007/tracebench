# TraceBench demo script (5-minute screen recording)

A practical run-of-show for the demo recording. Commands are real and produce
the real numbers quoted here. Record your screen and narration together; keep
each segment to its time budget.

> Honesty rule: every number you say aloud comes from a run shown on screen.
> Never round up, never claim the traceback numbers describe the real tool.

## 0:00 – 0:30 · What this is

**On screen:** repo root, `README.md` open at the top.

**Say:** "TraceBench measures whether AI developer tools actually fix broken
code. It runs curated broken-code tasks against a tool, scores the fix with
deterministic tests, and publishes honest numbers — failures included."

## 0:30 – 1:15 · The dataset is verified

**Do:** `make validate-dataset`

**On screen:** the output ending in `32/32 tasks verified`.

**Say:** "First, trust: every one of the 32 tasks has a hidden test that fails
on the broken code and passes on the known-good fix. 32 out of 32 verified. If
the ground truth were wrong, the benchmark would be meaningless."

## 1:15 – 2:15 · Baseline run (the control)

**Do:** `tracebench run --tool baseline --dataset py-errors-v1`

**On screen:** progress lines, then
`Pass rate: 0/32 tasks (0.0% [0.0%-10.7%]).`

**Say:** "The baseline is the no-tool control — it hands back the broken code
unchanged. It passes 0 of 32, exactly as it should. The bracket is a 95%
confidence interval; every published number carries one."

## 2:15 – 3:15 · Traceback run (and the honesty caveat)

**Do:** `tracebench run --tool traceback --dataset py-errors-v1`

**On screen:** progress lines, then
`Pass rate: 4/32 tasks (12.5% [5.0%-28.1%]).`

**Say:** "Traceback is the owner's tool. Right now it runs as a clearly-labeled
deterministic stand-in, because the real tool was unavailable offline — so these
4 passes describe the stand-in, not the real tool. It only fixes the missing-import
class. We label that everywhere and will publish real-tool numbers when the tool
exists. We never fabricate."

## 3:15 – 4:15 · Read the report

**Do:** open `reports/traceback-py-errors-v1.html` in a browser.

**On screen:** scroll the headline, the per-class pass-rate table, the per-task
table (note the Scorer column), and the Failures section.

**Say:** "The report is a single static page — no server, no JavaScript
framework. Per-class pass rates, a per-task table, and a failures section. The
failures are the point: they're listed with excerpts. Color is never the only
signal — there are glyphs and text labels for accessibility."

## 4:15 – 5:00 · Leaderboard + limitations + next

**Do:** `tracebench report --html leaderboard.html`, then open it.

**On screen:** the leaderboard table (baseline + traceback stand-in).

**Say:** "The leaderboard compares tools, again with confidence intervals.
Honest limitations: Level 1 process isolation is a convenience boundary, not a
security boundary. The judge scorer exists but stays dormant until it is
calibrated against at least 50 human ratings. Next: real tools on the
leaderboard, judge calibration, and a public v1.0.0 release. A finished, honest
small thing beats an abandoned big one."

## Recording tips

- Use a terminal with a readable font size; pause briefly after each command
  so the output is legible.
- Keep total runtime under 5:00. Trim narration, not the real numbers.
- End on the leaderboard and the honest-limitations line.