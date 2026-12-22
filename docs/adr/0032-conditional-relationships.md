# Learn the direction and condition of a new relationship

Proposed before training or opening any of the three sealed files.
Follow the [session lexicon](0031-reader-replacement.md). Keep one
opt-in conversation at `python chat.py --concepts`. The target is
one-step classification by contents, including cases where the
speaker introduces the category before the thing it applies to.

A reader should point to the bearer, the new label and any threshold.
It also distinguishes observations from rules, and an optional count
of objects from their individual contents. The interpreter owns exact
names, record identity, list order, arithmetic, scope and the
comparison operators. Training constructions stay in the generator.
No new question, condition or correction phrases in the interpreter.
Do not update weights or call a generative service during evaluation.

## Comparison

Train three seeds for an ordered reader, a word-order blind control
and a reader with frozen features from the earlier English replay
model. Keep checkpoints independent. The ordered panel is the initial
choice. Use a majority of matching proposals. Measure first-noun
and last-noun controls separately from predicate selection. Check
the effect of the old definition reader using a second run supplied
with the correct initial record. A new definition fallback must
preserve the previous concept results including negative probes
before it can be enabled. Avoid selecting by the blind scores.

A and B each have 16 independently authored three-turn scripts and
16 standalone challenges after a definition. In each positive script
check the original definition, conditional relationship and the
classified object positions. Change their contents and reuse the
rule. Include boundary cases at equality. Measure unwanted rule
writes on questions, reports and other statements. C has 20 pairs
with the same words and reversed roles, 13 holding noun order fixed.
Score both members together, reporting direction alone and direction
with predicate. Keep the user's illustration as a development example.

Expect ordered input to beat the bag on direction pairs at all three
seeds and beat both positional controls on fixed-order pairs. Predict
some wrong or missing interpretations on unfamiliar grammar, at least
one completely correct new dialogue and at least one unsupported rule
proposal. Expect frozen English features to improve complete dialogues
on at least two seeds. Record overlap with training, failures and any
evaluation adjustments. None of the tests is a general grammar exam.

Original SHA-256 values, in A/B/C order, are
`4de1196a532d0d033a12ff1dbda6fc9f148badc76de7d76b32b71622bf7d0005`,
`640246b41ab1010d05b2d340241ed24af8911def1977e934e6caf22ed044d914`
and `75e93fe05083a66c5435a2c1616102269742e44a9e158b4b794cc5d0586ae4d0`.

## Development decisions before unsealing

An initial fit exposed eight conflicting examples after masking
the nouns. We discarded it, fixed the supervision, added a collision
check to the trainer and refit all nine checkpoints on 32,768 turns.
Use a 0.70 action threshold and two identical complete proposals
out of three. The interpreter checks addresses, unit compatibility
when specified, arity, capacity and object count.

On the old 48 dialogues, 64 independent negatives and eight active
interruptions, the ordered reader preserves each outcome. Using its
definition predictions as a fallback changes 63 to 67 correct turns
out of 192, zero to 21 wrong answers and two to eight false writes.
Both complete nine dialogues. Reject that fallback. Keep the earlier
composed definition reader. Preserve original checks and separate
results with the initial record supplied from actual chat results.

## Exploratory comparison after opening the test

The ordered panel completed 7/32 and got 6/20 reversal pairs.
The pooled control cannot distinguish anonymous nouns of the same
form. Test a more informative symbolic competitor before interpreting
the margin. Retrieve the closest training turn by multiset Dice
similarity of adjacent encoded word pairs. Transfer its addresses
by minimum word edit distance. Require exact token matches at the
copied addresses. Keep the existing definition reader, interpreter,
scripts and scoring. Expect some successful scripts but fewer than
seven and at least one false rule. This is an exploratory control
on visible examples. Do not change the trained readers or chat.

## What changes when only the rule changes?

The changed-list check still leaves the learned rule fixed. On the
16 numeric scripts, compare two new sessions with identical inventories
and definitions. Move only the threshold by one so every item at
equality must change its status. Also run all 32 positive scripts with
the two invented names exchanged everywhere. These are interventions
on existing scripts, not new blind evidence. Expect every ordered
success to survive renaming and both readings of the threshold, and
expect low overall coverage.
