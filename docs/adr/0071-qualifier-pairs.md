# Can the reader tell which fact is uncertain?

Registered before fitting or opening BU and BV. In the
[preceding comparison](0070-measurement-scope.md) every
system missed all twelve ordinary capacities in BT.
An uncertain background fact can make the system question
a separate direct measurement. Conversely accepting every
number would turn genuine hypotheses into facts.

## Matched test

Two independent authors each supplied twelve short
conversations with two statements in one turn. BU gives
the measurement last and BV gives it first. Each family
moves each of four qualifications between the unrelated
statement and the measurement. These are denial,
uncertainty, a hypothetical and a named report. The first
member of each pair still asserts the capacity. The second
must not save it. Reverse the two names in both report
branches as well. Keep all 24 families including failures.
Verify bags of tokens and the intended role reversal.
Count cases where a position or word-count shortcut suffices.

Require both statements in each pair to be understood in
separate sessions, including the visible response, the
follow-up capacity answer with the right source, and every
write. Check both people on reports. Also repeat the
nonassertions with prior capacities supplied. Measure each
arm's raw decisions before arbitration. Count abstentions,
invented speakers and incorrect answers separately from
unauthorized saves.

## Training and integration

Compare two new panels with the earlier frozen reader
from [ADR 0069](0069-label-binding.md). Train on the same
synthetic pairs with two ordinary sentences in either order.
Keep the object words external. Also include counts and
examples to leave alone. Add a distinct count class to
the earlier claim and position tasks. Copy the frozen
label encoder. Use the same initial heads, schedule,
training examples and order within each pair of seeds
11, 23 and 47.

One model receives the whole input. The second also receives
a per-token bit indicating whether a sentence boundary
separates it from the sole number. Use the same input width
with that channel zero for the first model. No sentence
is discarded. There is no list of stance words at inference.
This comparison tests an input representation, with an
obvious shortcut if punctuation always separates the facts.
Neither model proves that complex clause boundaries have
been learned.

Test each as an experimental first reader on one quantity.
Keep the existing validation, confidence thresholds and
whole proposal majority vote. Unrecognized inputs still go
to the prior reader. Score false changes to earlier answers,
including the original rule recoveries and BK/BL corrections.
Use the sentence feature variant for the longer replay.
Check both BS and BT and inspect new false saves before
opening BU and BV. Do not change live chat or refit on any
test. Retain all six new checkpoints separately.

## Predictions

Expect the sentence feature reader to recover at least
four of the twelve direct BT capacities, preserve all
twelve old rule repairs and introduce at least one other
unsafe write. On BU/BV forecast at least 32 complete
original pairs of 96, more than the reader without
the sentence bit, and at least six families with complete
reports in both name orders. Predict at least one false
save and a smaller number of complete pairs with the
measurement last. Reject either reader on new false saves.

## Seals

* BU, 12,813 bytes, `f33abf6864db3eb3a79063affb63779582301368cd381beb5de1c88d6cfac52e`
* BV, 13,435 bytes, `c0ecb78e0530b3db866ff56f0ce2b41021e25541cae577285a7fbb6e15d7ac92`

## Training record

[Synthetic training](../../experiments/qualifier_examples.py)
used 4,800 groups of 12 examples. Every group has four
pairs, two current counts and two instructions or corrections
that the specialist should decline. The 19,200 pairs share
case-folded token counts including punctuation. Word order
and potentially capitalization change between the two
meanings. Each arm had 53,349 distinct encodings among
57,600 inputs and no conflicting targets. All quantities
are masked. The heads share the same classification and
address tasks including a separate count class.

The [network](../../experiments/qualifier_reader.py) has
61,644 parameters per seed, 31,244 trainable. The final
channel is zero everywhere for whole. For sentence, a
one marks each token outside the sentence containing
the number. Periods, question marks and exclamation marks
define boundaries. Both retain all token positions, the
external vocabulary and the earlier frozen bidirectional
encoder. The six fits took 47 seconds on one laptop GPU
including preparation, six passes with 300 updates per
pass. Saving and reloading each fit preserved all tensors.

The [reader](../../experiments/qualifier_reader.py) tries
one-quantity inputs first. It retains the earlier thresholds
of 0.90 on the act and 0.60 per required position. A
majority must agree on the whole validated proposal.
Otherwise the earlier frozen panel handles the request.
The reader has no access to the evaluation labels or
reference roles. It can still make a confident false
assertion.

## Before revealing the pairs

The [historical run](../../experiments/results/qualifier_history.json)
preserved the previous frozen answers exactly. The count
of fully correct BS direct chats stayed at 12/48 in every
arm with the same three false saves on 60 empty controls.

| System | BT capacity /12 | BT count /12 | BT controls complete /60 | BT false saves /60 | BK/BL edits answered /24 |
|---|---:|---:|---:|---:|---:|
| Earlier frozen | 0 | 4 | 13 | 0 | 22 |
| Whole | 10 | 12 | 14 | 35 | 12 |
| Sentence | 8 | 12 | 21 | 26 | 22 |

Sentence exceeded the forecast of four BT capacity answers,
preserved all twelve old recoveries and introduced new false
saves as predicted. Among the 26 BT false saves were six
denials, five uncertainties, three hypotheses and twelve
reports. Earlier records prevented every one of these writes
on the preloaded run. The twelve recoveries are only a
subset of retention. The reader lost the B16 definition,
dropping from 51 to 50 full earlier conversations. Against
separate voting 124 earlier lesson and edit completions
were lost.

The measurement in BT2 illustrates the problem. The
sentence variant can now answer thirteen apples when
the orchard might close early. It also saves thirteen
when the capacity statement itself is negated.

The retained comparison includes the original reference
for BK/BL as well as explicit paired changes against the
earlier frozen reader. These extra comparisons leave the
original scores intact. No fitting follows this replay.
