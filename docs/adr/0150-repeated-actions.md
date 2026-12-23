# 0150. Can a repeated action identify a recipient?

## Predictions before scoring

[ADR 0149](0149-unseen-people.md) left at least one assignment
pair indistinguishable even with exact name identity. Before
more training, test how much a small symbolic matcher and a
pinned external vocabulary recover. This is a component study
with source and output units supplied, outside ordinary Chat.
No new checkpoints, edits to the frozen network or runtime
phrase rules.

An independent writer creates eight pairs each using repeated
names, repeated positions or occupations derived from verbs.
Keep first mentions and both literal positions in order. Add
eight superficially similar negatives without a supported full
assignment. Another annotator labels the shuffled 56 messages.
Freeze model and matcher outputs before reading labels. Include
all 12 earlier assignment prefixes as a separate opened check.

Compare the three frozen panels with nearest-position matching,
exact recurrence, a short spelling-prefix control and direct
WordNet derivations. For each possible pair of owners choose
the best evidence paths from names to literals. Measure whether
two distinct lexical links help and whether abstaining without
such links improves restraint. Count both sourced amounts or
neither. Preserve ties, false writes and negative controls.
Inspect how many pairs each input can actually distinguish.

Predict the collapsed network cannot distinguish any of the
name repetitions. The primary network should distinguish all
eight, yet solve fewer than four complete reversals in that
group. Expect explicit role recurrence to improve on positions
alone, WordNet to recover at least three occupational reversals
and one more than spelling alone, and a false write with every
permissive matcher. Expect that requiring two lexical links
will lose simple name-only cases. Time index construction and
warm scoring separately. Do not interpret supplied roles or
positions as conversational accuracy or release evidence.

## Opened follow-up prediction

The first capture selected “and” as one side of 24 proposed
links, and two synthetic tests exposed a similar problem with
“has” and “the”. Keep that capture and grading unchanged.
Test the same algorithms with lexical destinations restricted
to spellings of OEWN person nouns. Keep the distance function,
source words, name and amount tokens, fallbacks and tie policy.
Predict fewer than 17 wrong positive splits in the WordNet
arm, better than two complete role-noun reversals, at least
one false write on negatives and no change in the positional
control. This result needs fresh replication.

Commission a second independent set of the same size before
opening the filtered results. Predict at least one more complete
role reversal with the filter than without it on the new set,
no clear lead over filtered spelling on occupation reversals,
and at least one unsupported assignment. Keep every method,
including both unfiltered and filtered variants. Hold weights
and all distance and tie policies fixed.

## Decision

[Results and reproduction](../../experiments/REPEATED-ACTIONS.md).
Keep typed candidate evidence. Reject automatic writes. The
person-noun filter lifted complete role reversals from two
to four on both sets. Filtered prefix and WordNet returned
the same assignments on the independent replication, with
34 right, eight wrong and six unanswered. None of the eight
replication negatives drew a complete pair from the filtered
matcher. Every wrong assignment included an observer. The
frozen neural reader got nine right on each set, all on
name repetitions. Test grammatical attachment and whether
the assignment was actually made before any promotion.
