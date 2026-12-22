# How many distinctions survive the vocabulary?

This is a diagnostic on already opened BM/BN records.
The prior ordered input admits at most 64 of 96 labels.
Do not fit or select a model using these responses. Keep
all current chat readers and data unchanged.

Compare the original vocabulary to four additional
representations before training anything else.

1. Preserve the equality pattern of unknown words. Assign
   opaque IDs by first occurrence in each individual text,
   with no sharing between texts. Two different new verbs
   in the same positions may remain indistinguishable after
   swapping if neither recurs. Predict at least three more
   complete families become distinguishable, mostly in BN.
2. Add the existing common English vocabulary stored with
   the replay concept readers to the original lexical IDs.
   Check agreement across the three archived seeds. No
   expansion using words from evaluation. Predict this
   will make at least five more families distinguishable.
3. Combine both changes. Predict at least one improvement
   over each intervention and at least two families still
   blocked.
4. Keep the exact spelling of unknowns as a reference
   upper bound for discriminability. Predict no conflicts.

Compute collisions and the exact label ceiling globally,
plus local separability per quartet. Preserve quantity
masking and every existing lexical ID. Check the original
projection against both ordered models and the recorded
input counts. Verify that a consistent renaming of the
anonymous words does not change that representation.
Do not ship the word list. Distinct encodings show what
information is available to learn from. They establish
neither semantics nor better answers.

## Outcome

The [audit](../../experiments/results/quantity_vocabulary.json)
confirmed each forecast. Turn-local identity recovered four
BN families. Adding the existing replay lexicon recovered
thirteen across both sets. Together they recovered fourteen
and still lost BM4 and BM10. Exact spelling eliminated the
remaining collisions. The baseline's recovered list initially
included its own eight separable families. Correcting that
field to an empty list left all bounds and comparisons intact.
No new weights, words in the runtime, or chat results.
