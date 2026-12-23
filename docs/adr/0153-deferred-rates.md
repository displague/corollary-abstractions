# 0153. What if the rate comes before the problem?

## Prediction before checking supplied roles

In [the independent histories](0152-recover-edits.md) neither
experimental session stored a proportional problem even once.
The rate can arrive before a total, before we know whose share
matters and before there is a question. Keep it as a directed
relationship with two literal addresses. A later observation
should fill the input without modifying either term of the rate.
An explicit replacement changes the active input or rate while
preserving the earlier version. A question selects a subject.
Check the derived assertion by cross multiplication.

Ask an independent annotator who has only the user turns for
rate addresses, revised rate addresses, asserted amounts by
owner, and the target. Supply no computed answer. Require each
literal to come from the cited turn. Use the existing quantity
parser first. Measure missing or displaced addresses when a
number is written as a word. Do not add a phrase matcher or
silently interpret a different literal at the same index.
Keep any evaluator-provided literal values separate from a raw
reader. This is a component ceiling on opened examples.

Predict at least 18/24 correct with supplied links and available
literal values, at least six of eight complete reversals and
zero answers on unsupported questions. Expect at least one
unavailable spelling. Compare with the first owner regardless
of question, swapping rate direction, and never applying
corrections. A supplied target and evidence filter cannot
establish understanding of grammar, ownership or uncertainty.
Only a separately blinded comparison through ordinary chat
can establish that.

## Opened diagnostic

An independent annotator provided [rate and owner addresses](../../experiments/integration_roles.json)
from messages alone. An address is a one-based turn and ordinal.
Position zero represents a supplied per-one basis in two histories.
After review found that a dropped word could shift ordinal positions,
a separate annotator marked [source spans](../../experiments/integration_spans.json)
without the answers. Require the parser to reproduce every marked
character span on each referenced turn. Reject if any disagree.
This retained the original result. The [exact relation](../../experiments/rate_relation.py)
binds the last asserted amount for the requested owner and the latest
rate. Its answer carries those addresses. The checker rejects a
different subject, stale amount or rate, or a failed cross product.
It shares the binding code and cannot certify the interpretation.

| Supplied premises | Right /24 | Wrong | Unavailable | Complete pairs /8 | Extra /8 |
|---|---:|---:|---:|---:|---:|
| Linked | 22 | 0 | 2 | 7 | 0 |
| First owner | 15 | 7 | 2 | 0 | 7 |
| Reversed rate | 0 | 22 | 2 | 0 | 0 |
| No revisions | 14 | 8 | 2 | 7 | 0 |

All four predictions held. Rows 11 and 21 begin “Three rolls”
and the parser only sees the later 12. Supplied roles include the
decision to omit unsupported facts, so the zero extra answers
measure enforcement alone. Train a reader to propose evidence
addresses and status from raw turns. Keep the missing-numeral
case as an upstream failure. Repeat on new independent histories.
