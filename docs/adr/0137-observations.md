# 0137 • Let an answer and its user premise coexist

**Status** Accepted for experiments only. Follows [event roles](0136-event-roles.md).

## Context

The pending-turn gate treats an assistant answer as consumption of
the user's observation. The ordinary Chat still has the last four
user messages. Blind retention removes that gate but puts older and
unrelated quantities at risk.

## Decision

Compare [paired readers](../../experiments/OBSERVATIONS.md) through
the same optional fallback. Use only original user strings, drop all
temporary history at return, and rely on the existing session reset.
Support and an ordered program are graded judgments. Exact mention
addresses, spelling and lemma links, whole-number execution and the
source quotation stay outside the fits. Keep every seed and previous
reader. Compare a category-preserving composition separately. No route
receives an expected answer, task, writer or target group.

Keep the [arithmetic kernel](../../experiments/ROLE-KERNEL.md) and
[lexical alignment](../../experiments/OBSERVATION-NATIVE.md) separately
replaceable, with typed Python controls. Verify the ordered outputs
and whole Chat evidence. Keep native code optional, use the trusted
local build and reject mismatched qualifications. Defer any promotion
to a separate decision with retention and release evidence.

## Consequences

This can use corrected amounts when both are restated. It cannot splice
a partial update into an earlier measurement. Recency among individually
plausible readings may choose the wrong event. A support score cannot
certify an actor or verb. Measure exact provenance and abstentions apart
from visible correctness. Earlier solvers can still preempt the fallback.
The published chat, previous weights and receipt experiments stay intact.

## Evidence

The [fresh paired histories](../../experiments/observation_blind.json)
included successive statements from the user with quantities for
different people, a correction versus someone else's account, and
an interrogative versus a statement of fact. Each participant saw
the same 112 user messages across 32 independent sessions. The
candidate used individual observations from Chat's four-turn window.
We trained on paired utterances, never a gold conversation state.

| Offline path | Correct / 22 | Wrong | Unscored | Numbers without support / 10 | Median session ms |
|---|---:|---:|---:|---:|---:|
| Frozen adjacent Words | 2 | 3 | 17 | 2 | 2.76 |
| New learned links | 4 | 2 | 16 | 2 | 2.14 |
| Same training without links | 8 | 6 | 8 | 8 | 2.07 |
| Token overlap with frozen arithmetic | 18 | 4 | 0 | 9 | 2.73 |
| Qwen shared prompt, reviewed | 16 | 6 | 0 | 9 | 647.12 |
| Qwen numeric prompt, reviewed | 18 | 4 | 0 | 10 | 569.84 |

The primary prediction failed. The learned reader refused most
supported requests, including every correction and digit selector.
It recovered three earlier, nonadjacent observations with the
correct operation and operands. Both unsupported commitments
answered questions about quantities floated in earlier questions.
The overlap control used a trained arithmetic ensemble. Its
selector alone is symbolic. It located all 22 relevant messages
on this sample and supplied answers on nine requests with no
justified source. Its accuracy tie with numeric Qwen is narrowly
scoped. Decisions to withhold answers remain unreliable.

For example, a user described 15 boxes of six pens, then 14 boxes
of eight. The overlap reader returned 112 on the correction and
90 when the second count was someone else's. Its latest-source
control always used 112. Conversely, it answered 42 after both
“Did Tomas sell 17 regular passes and 25 student passes?” and the
corresponding assertion. Equality of words can identify what is at
issue without establishing its truth.

Across 1,750 standalone public questions the experiment kept all
prior Words responses. It got 355/1,250 language questions against
358 for the [archived shared prompt](../../experiments/results/long_reference.json).
The exact expression engine accounts for 500/500 further answers.
The [conversation replay](../../experiments/results/observation_replay.json)
preserved 11/16 script completions. One changed turn repeated 51
after a catalog correction, where the frozen reader abstained.
That failure blocks promotion even though the coarse score held.

## Reproduction

See [protocol, training correction, failures and commands](../../experiments/OBSERVATIONS.md).
The 12 additional local files total 625,260 bytes. Retain the
original contaminated-training control separately. Only the six
corrected fits entered the independent histories. No public tag,
automatic reader replacement or new runtime switches follow here.
