# Which two amounts did the question ask about?

## Protocol before counting

[Wider memory](TURN-PROGRAMS.md#more-quantities) added 77 net
correct and 222 net wrong answers on the opened two-turn SVAMP
test. On the [fifth writer](TURN-PROGRAMS.md#the-fifth-writer)
the new reader often used the right two numbers with the wrong
operation. Check whether this remains the main problem with more
numbers, using the earlier, frozen arithmetic reader.

Replay every history, matching the existing hashes of both replies
and all strict grades. Compare narrow, wide with and without the
admission vote, wide with the inferred sentence boundary, and the
wide first-two sum. All methods use the same earlier checkpoint
roster. No new training or runtime settings. Check all 1,000 items
and both turns. Read the equation metadata only for scoring after
inference. Keep every body size, all refusals, failed executions,
earlier tools, unbound equations and operands in questions visible.

For each executed memory program where two distinct mentions in
the earlier turn uniquely bind the published equation, compare
the unordered pair of addresses and the operation independently.
Separate reversed subtraction or division when both match. Assess
correct numbers from different programs. On these same opportunities
count how often always taking the first two, or always taking the
last two, finds the right pair. Neither control gets an operation
label. The two-amount case is a vacuous check on address selection.

On bodies with three or four amounts, predict at least 60 incorrect
pairs despite a correct operation, at least ten wrong operations
with the right pair, and more wrong pairs overall than wrong
operations for wide actual-boundary arithmetic. Predict at least
ten more correct pairs than the better fixed position baseline.
An optimistic intervention can repair one component including
direction on a certified execution and leave all other replies
alone. Count *additional* hits, excluding accidental numerical
successes. Expect neither single repair to reach the strict
numeric reference's 441. These are label-assisted counts of
opportunities, never results for a proposed reader.

Group by the exact trimmed body string. Compare all unordered pairs
of rows with distinct fully bound source programs, including missing
predictions. Count an exact contrast only if both executed programs
match the respective keys. Predict at least ten pairs changing only
the operands at fixed operation, and fewer than half of those
solved by wider arithmetic. Expect at least one such contrast
with equal answers. Record unique bodies because these comparisons
are dependent. This test inspects already opened material. It
cannot replace independent new questions.

## Result and a second test before crossing questions

**The exact-body contrast prediction failed.** There were zero
qualifying contrasts. On three and four amounts, 109 certified
executions got the operation right but used the wrong pair. The
reverse occurred 43 times. On these 336 executions the reader
chose the right pair 152 times versus 84 for first and 120 for
last. All thresholds for these predictions held. The first
[report](results/turn_operands.json) stays intact.

The [earlier family audit](../docs/adr/0097-question-families.md)
used masked words. Different numbers can force a different legal
program even with no help from the question. For the opened
follow-up, group by tokenized body with literal values hidden.
Keep all original scores. On distinct questions without literal
quantities, try **both** final questions on **both** histories.
Run every such combination before taking account of labels.
Require both original keyed programs to use source operands, both
to be executable on each body with nonnegative and distinct answers.
Keep exact source and literal positions, varying only the last
question on each body. Group counts by the change in the two keys.
An exact success requires all four executions to have the expected
program. A system blind to the question cannot do that. Check the
fixed sum and wider actual-boundary policy, with original diagonals
matching the earlier hash. Include the inferred-boundary control.

Predict at least ten eligible contrasts with the operation fixed
and the unordered pair changed, fewer than half solved by wider
arithmetic, and at least ten cases where the wider reader uses
the same program for both questions on at least one body. Expect
zero eligible pure reversals because exact division and subtraction
cannot run both ways on distinct nonnegative values. These crossed
requests test consistency of program selection. Numeric substitutions
may invalidate implicit assumptions or inflections. They are not
new human-verified questions or an independent public benchmark.

## Where the wider reader loses answers

The [operand audit](turn_operands.py) reproduced both replies
on all 1,000 original sessions for each of the five policies.
All five gave 416 premature numbers. Wide with the actual turn
got 248 right, 510 wrong and 242 unscored in the original study
(2.06 ms median). Of the 242 without an execution, 12 had no
attempt, 183 failed admission and 47 returned no program.
Among the 758 executions, seven require a quantity in the question
and 189 lack a uniquely bound binary equation. This leaves 562
executions with both operands keyed to source mentions.

| Amounts in body | All | Executed with source key | Exact | Wrong pair only | Wrong operation only | Both wrong |
|---|---:|---:|---:|---:|---:|---:|
| One | 12 | 0 | 0 | 0 | 0 | 0 |
| Two | 359 | 226 | 130 | 0 | 96 | 0 |
| Three | 477 | 228 | 81 | 66 | 36 | 45 |
| Four | 152 | 108 | 28 | 43 | 7 | 30 |
| Total | 1,000 | 562 | 239 | 109 | 139 | 75 |

There were 184 wrong pairs versus 118 wrong operations on three
and four quantities, counting joint failures in both columns.
Of 109 pair errors at the right operation, four nevertheless
gave the right number. Correcting just the pair and direction on
certified executions could add 105 hits to the 248, giving 353.
Correcting only operation and direction across all body sizes
could add 139, giving 387. Both fall short of 441 as predicted.
The aggregate ordering reverses because on two quantities the
unordered pair is forced. Direction alone cannot fail on these
executions. Swapping distinct operands makes the other subtraction
negative and the reverse division inexact or undefined.

The reader's 152 correct pairs on 336 executions compare with
120 for the last two and 84 for the first two. All refer to
the same opportunities. Feasibility of the calculation can still
reveal the right pair. The gain is not evidence of grammatical
binding by itself. There were no eligible contrasts on exactly
equal body strings, including none with equal answers. The latter
prediction also failed. The zero denominator leaves the predicted
fraction solved untested.

## Crossed questions

[All three original reply hashes](results/turn_cross.json) held
across 2,124 sessions per method, 1,000 original and 1,124 crossed.
Of 562 question pairs, 238 lacked certification, three had the
same key, 222 failed execution and seven tied. The remaining 92
share 50 masked bodies and 130 original rows. A crossed operand
repeated a value in two blocks. Both failed. Keep positional keys.

| What changed | Pairs | Four programs executed | Same guess on either body | Four exact |
|---|---:|---:|---:|---:|
| Pair | 56 | 42 | 16 | 4 |
| Operation | 13 | 10 | 2 | 4 |
| Both | 23 | 12 | 3 | 1 |

Wide actual-boundary arithmetic solved 9/92, the inferred boundary
also solved nine, and fixed addition solved zero. The same-guess
column requires an actual repeated program on at least one of the
two bodies. The two original programs alone were both correct on
the same nine blocks as the full check for the actual boundary.
Crossing did not disqualify any of these wins. All predictions for
the second test held, including no eligible reversals.

A future test should vary entity and operation independently on
the same quantities. Make the wrong choices executable. Check
the selected program even when an earlier component answered.
Report whether any change also improves unmodified public inputs
and fresh questions before considering replacement.

## Training material before rescreening

The two-quantity [training screen](results/turn_fit.json) excluded
101 strict MAWPS rows with other arities. Expect at least 50 with
three or four amounts in the source and none in the request. Check
the original authored boundary, unique mentions, executable
distractors at the **same operation** and whether hiding the
question forces a choice of the wrong pair. Expect fewer than
five bodies where that choice actually varies, and at least 20
with a different legal pair yielding a different answer. Keep
all public test rows out of training. Publish counts only.

## What the existing training examples can teach

[Rescreening](turn_distractors.py) retained 98 of the 101,
with three excluded for amounts in the question. There were 97
three-quantity stories and just one with four. All 98 had a
different pair giving a different legal answer under the same
operation in at least one orientation. Seven stories repeated a
value. The keys point to mentions by position. The [screen](results/turn_distractors.json)
found 48 additions, 42 subtractions, eight products and no
divisions. All 98 masked bodies were distinct. All three
predictions held. A source-only lookup could fit every pair in
these data. That is a limitation of the training examples, not
a measurement of a model's performance.

Next, keep these examples as a separate condition. Add matched
training histories that change just the requested pair, with
legal alternative operations on the same facts. Compare to
the identical class and training budget with one question
repeated per history. Compare broken cross-turn word links and
a hidden request. Preserve ordinary Chat, earlier wrong answers
as regression evidence, the original admission vote and all
frozen fits. Check fresh independently written contrasts with
executable distractors and missing evidence.

## Reproduction

Use the [operation study prerequisites](TURN-PROGRAMS.md#cost-and-reproduction)
and one CPU thread. Run from the checkout root. The [first audit](turn_operands.py)
took 15.99 seconds, the [crossed test](turn_cross.py) 18.99
and training-data inspection 2.98. These process times include
imports and validation. There was no new training, generation,
public test fitting or change to Chat. Reports contain aggregates
and hashes only.

```powershell
python -B experiments/turn_operands.py
python -B experiments/turn_cross.py
python -B experiments/turn_distractors.py
python -B -m unittest tests.test_turn_operands tests.test_turn_sources
```
