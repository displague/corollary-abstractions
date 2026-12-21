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

## Follow-up after publishing the second sample

Keep the scored version at `59a5f04` and its captures at `d9673a9`.
For the next change, treat those six cases as development examples.
Test whether a corrected name and an explicitly stated occupation
survive four unrelated exchanges and disappear on reset. A claim
of firsthand experience from a generator must not count as knowledge.
Check direct recall of an accepted calculation against its stored factor.

Get a third, independent writer to supply six short conversations
without seeing previous probes or implementations. Freeze code before
opening the questions. Compare offline, local and a fresh local session
per turn. Expect local history to help informal conversation. Predict
at least one whole-exchange failure on fresh language. Treat invented
personal details about either participant as failures even if the final
answer is fluent. Do not pool these results with the previous samples.

## After the third replay

Freeze the raw results at `aa4ad40`. One local answer promised an
outbound reply despite the absence of tools. Reject that class of
commitment, including claims made in future tense. Expect first-person
offers to help draft a message to remain available. Keep the original
failure visible in the captured replay. This guard cannot validate
arbitrary prose.

## Preserve the working example across hypothetical edits

At `3e6fe8f` a 50-mile daily rate over 50 days gave 2500 miles,
then all three subsequent changes went to the prose model. They
did so even with the correct number visible in the history.

Predictions before testing the revised path

* Counting whole days off numbered 3, 6, …, 48 leaves 34 walking
  days and 1700 miles. Rounding 50/3 or treating every third day
  as a rest after three full walking days gives the wrong result.
* Undoing the schedule and halving the daily distance gives 1250.
  Keeping that rate while halving 50 days gives 625. The original
  rate would give 1250 in 25 days. Inspect both coordinates because
  two different edits can have the same total.
* The original report, if any, must remain unchanged. A new
  calculation should own subsequent undo. An invalid compound edit
  must not silently commit its first clause.
* Check the calendar calculation against explicit enumeration and
  the original constant-rate path. Freeze before opening six more
  dialogues from a writer without access to these examples. Expect
  at least one miss on different wording. Keep post-inspection
  regressions separate from the first replay.

At `8decaa4` no new dialogue finished. In the next iteration treat
the six as development cases. Predict that separating the request
for a total from its edits, checking the first rest date, and undoing
one field while keeping the others can recover more than half.
Counterexamples should include a conflicting old value, a mismatched
activity and a request without a definite change. Test these before
considering learned interpretation.
