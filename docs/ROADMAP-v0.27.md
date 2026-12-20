# Roadmap v0.27 — Did my correction take effect?

[Previous release](RELEASE-v0.26.0.md) · [Audit](TRIAGE-v0.26.md) ·
[Design](DESIGN-corrected-requests.md) · [Outside review record](../reports/design-direction-v0.27.json)

In the [scaling conversation](NATURAL-QUESTIONS.md) two readers could
agree and still reverse the direction of a change. A person can fix the
question and the calculator immediately replaces its answer. What if the
original request can still take effect? A message that arrives after the
correction can describe an earlier event, or the old request really can
run late. We need a way to tell a person which occurred.

## 1. First establish what the record can distinguish

**Related development work.** The [simulated timer](DELAYED-CORRECTIONS.md)
separates a speaker's room exception from a fixed plan. Its 72 worlds
check the conditions at the deadline. Its receipt examples predate
this construction. Neither supplies the independent histories, paired
observation times or sealed labels required here. §§1–2 remain open.

**Scheduled prerequisite for §2.** Use synthetic events and a fixed,
unambiguous correction. Choose the exact population and freeze it in a
reviewable commit before writing the reporter. Require independent case
authorship and labels. Publish the event rules, every report cutoff and
the expected outcome for each generation. Include all required contrasts
in the [construction plan](DESIGN-corrected-requests.md), with at least
one true completion, one tie and a report on each side of an observation.
Reserve development cases for illustration.

**Prediction.** One pair with identical observation times but different
effect times should separate two answers to “Was it already superseded?”
Another with identical times and targets but different parents should
separate two answers to “Did the current request complete?” An earlier
report must be identical for identical visible histories. An impossible
pair or missing label stops construction.

Before running the reporter, publish the class counts and best possible
scores from the information each control receives. Run the four fixed
controls, two on each question. A control with enough information to
get everything right cannot test the need for the hidden distinction.
Freeze the exact corruptions, detection stages and expected results.
Keep the first failed construction visible if any control needs repair.

## 2. Report just what was visible

**Scheduled only after §1.** Build the bounded offline reporter and a
separate verifier. Check the event history, identifiers, payloads and
three judgments per generation against the sealed labels at every cutoff.
Record what stage the action reached, whether the request was current at
application and whether it completes the request current at report time.
The verifier must work from the original events without trusting the
reporter's intermediate conclusions or seeing a future event at a cutoff.

**Prediction.** Exact agreement on every case, including a late report
of a superseded effect and a tie that licenses no claim of completion.
Execute every registered corruption and check the specified response.
One missing or extra report, one wrong label, or one undetected edit
defeats the corresponding claim. Publish the full table including misses.
A pass licenses a claim only about the synthetic records under the stated
clock and identity assumptions. No devices, actuation or speech.

## 3. Parked work

**Local chat maintenance.** The [session](NATURAL-QUESTIONS.md)
preserves a named prior multiplier across a correction with “only”.
The comparison now shows isolated wins and reversals. These checks
use existing data and do not answer the human wording question.

The [audit](TRIAGE-v0.26.md) §§2–4 and [backlog](BACKLOG.md) retain the
individual reasons and reopening conditions. No older proposal is a
prerequisite of §§1–2.

- Keep the human wording comparison open. It needs independent speakers,
  unseen grammatical families and a common budget for corrections.
  Measure accepted wrong answers and abandonment. A later study can vary
  the speaker's wording against fixed histories once §2 has a result.
- [Declaration repair](DESIGN-repairable-refusal.md) awaits a funded
  corpus and edit rules frozen before construction. HANDBACK has four
  recorded decisions through v0.26. The naming review answered **no**.
  A local alias still leaves the broader library unnamed.
- STRANGER-GATE's ban on untrusted routes into the library write gate
  continues after four cycles. No proposed input here can write to it.
  The cost ledger was deferred ten times through v0.26, counting from
  v0.17. There is no throughput or energy reading in this plan.
  DIMENSION remains parked until an evaluation could expose a units error.
- The other two finalists from the [review](DESIGN-corrected-requests.md)
  need independent intermediate traces or validated word replacements.
  Neither can identify the action that a receipt belongs to.

## 4. Release evidence

Record the manifest, controls, denominators and outcomes in
[ANALYSIS](../experiments/ANALYSIS.md), discoveries in
[DISCOVERIES](DISCOVERIES.md) and construction failures in
[BACKLOG](BACKLOG.md). Require a complete green suite at a frozen
revision with retained evidence, the seven ledger checks with explicit
verdicts, the two-release audit and the next independent design review.
Report any unmet §1 or §2 condition with its effect on the claim.
