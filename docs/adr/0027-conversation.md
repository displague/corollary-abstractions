# One session for conversation and calculation

Status — Proposed for v0.27. See the [roadmap](../ROADMAP-v0.27.md).

## Problem

A runner describes an ability, asks about three days, explores a hypothetical
speed change, transfers the ratio to density and returns to personal distance.
The old prompt asks for a multiplier on the introduction and loses the thread.
A person's capacity alone cannot establish an actual distance.

## Decision and predictions before integration

Use one public chat loop. Separate reported observations and conditional
answers from hypothetical edits, formula lookups and optional local prose.
Let the session describe its own available evidence, active readers and
memory limits. A topic switch should invalidate an outstanding yes/no request.
A hypothetical should never silently overwrite a report.

* Predict a conditional 60 miles, exact 4/3 speed and density ratios and a
  return to the conditional distance on the supplied five turns. A constant
  60 will fail a changed-rate control. A fresh session should ask for the rate.
* Check confirmations, corrections, interruptions, aliases, reset, provenance,
  unknowns and ordinary conversation. Count failures on additional dialogues
  separately from the example that drove the design.
* Check both CLI paths, missing weights and offline startup. Measure cold launch
  separately from warm replies and optional generation. Target warm checked
  turns under 100 ms on the development machine.
* Keep the existing comparison and receipt experiments isolated. Re-run
  relevant regression and frozen result checks. No release qualification or
  general language or transfer claim follows from these checks.

## Trade-offs

A small in-memory coordinator can explain what it used, but has finite
coverage. Local generation can supply breadth at a latency and reliability
cost. Keep it opt-in, with no tools or authority to commit facts. Preserve
the individual research entry points for reproducing experiments.

## Second sample planned after inspecting the first six dialogues

Freeze the session and ask a new writer without access to the code or
the first sample for six additional conversations. Use the writer's
whole-dialogue criteria. Count a clarification as incomplete if the
answer is determined. Expect at least one miss on varied wording even
with local conversation enabled. Compare to a fresh session per turn.
Do not fit this second sample in this change. Keep the two samples and
the user's motivating example separate.
