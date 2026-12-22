# DRAFT — public post (for Shervin's review before publishing)

> Status: DRAFT. Public claims require the owner's sign-off (spec §18). Every
> number below comes from a real run on 2026-12-21; do not publish edited
> numbers without re-running and re-verifying.

---

# Does your AI coding tool actually fix broken code? Probably not — and now you can measure it.

AI developer tools are everywhere, and the demos are impressive. But a demo is
not a benchmark. When a tool says it "fixes bugs," what happens when you point
it at real broken code and check whether the fix actually works?

I built **TraceBench** to answer that with evidence instead of vibes. It is an
open-source harness that measures whether AI developer tools actually fix broken
code, using deterministic scoring on curated, versioned datasets.

## How it works

Each task is a small piece of broken Python code plus a hidden test. The test
is verified two ways before it ships: it must **fail** on the broken code and
**pass** on a known-good reference fix. A tool under evaluation gets the task
prompt and the broken code — never the hidden test, never the reference fix.
Whatever fix the tool proposes is run against the hidden test in an isolated
subprocess. Pass or fail, the result is recorded.

The current dataset, `py-errors-v1`, has 32 tasks across 8 error classes:
`nonetype`, `off-by-one`, `import`, `type-error`, `async-misuse`, `index`,
`syntax`, and `logic`. All 32 hidden tests are verified to fail on the broken
code and pass on the reference fix.

## Why deterministic scoring

A benchmark you can't reproduce isn't a benchmark. TraceBench headlines
**deterministic** scores — test-pass, exact-match, regex, exit-code — not an
LLM judge's mood of the day. Every published number carries a 95% Wilson
confidence interval, and every failure stays in the report. Failures are the
point; hiding them would be marketing, not measurement.

An LLM judge exists in the codebase but is deliberately **dormant**: it only
activates after calibration against at least 50 human ratings, with the
agreement statistic (Cohen's κ) published. No calibration, no judge numbers.

## The honest numbers (so far)

On `py-errors-v1`, with Level 1 process isolation, one run per task:

| Tool | Passed | Pass rate (95% Wilson) |
|---|---|---|
| baseline (no-tool control) | 0/32 | 0.0% [0.0%-10.7%] |
| traceback (deterministic stand-in) | 4/32 | 12.5% [5.0%-28.1%] |

The baseline is the no-tool control: it returns the broken code unchanged and
passes nothing, as it should.

**Important caveat, stated plainly:** the "traceback" numbers describe a
*deterministic local stand-in*, not a real AI tool. The real tool was
unavailable offline during this run, so the stand-in only fixes the
missing-import class. I label it as a stand-in everywhere — in the report, the
leaderboard, and here. Real-tool numbers will be published only when a real
tool produces them. I will not fabricate a score to make the chart look better.

## What it is not

- It is **not** a security sandbox. Level 1 process isolation is a convenience
  boundary, not a security boundary; it cannot fully block network access. Only
  a Level 2 container makes a containment claim, and only with limits enforced.
- It is **not** a leaderboard of many tools yet. Right now it compares the
  no-tool baseline and one labeled stand-in. Adding real tools is the next step.
- It is **not** judge-scored yet, by design.

## What's next

- Put real AI tools on the leaderboard (with the owner's sign-off on tool
  selection).
- Calibrate the judge against 50+ human ratings and publish the agreement.
- Cut a public `v1.0.0` release.

TraceBench is a single-maintainer open-source project. The code is MIT; the
dataset content is CC BY 4.0. The guiding rule for the whole project: a
finished, honest small thing beats an abandoned big one.

---

*Draft notes for Shervin: confirm the headline framing, the stand-in caveat,
and the "what's next" list before publishing. Adjust the title to your voice.
The numbers are real (run 2026-12-21) — if you re-run before publishing, update
them from the fresh output rather than editing by hand.*