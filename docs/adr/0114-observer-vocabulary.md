# 0114. Where the denial disappeared

**Preserve the word before optimizing the reader.** On a regression
script the [observer](0113-observer-roles.md) saw these two lines.

> Tara's lufel holds 12 pins.
>
> Pavel denied that Tara's lufel holds 25 pins.

It read both as assertions, asked which limit to use, and then cited
the denied 25 when asked why. Replacing “denied” with “confirmed”
doesn't change a single word ID or positional flag entering any
of the three neural readers. All sixteen [opened contrasts](../../experiments/owner_replay/OBSERVER-LOSS.md)
behaved that way. They have the same casing, final-s flag and
unknown-word ID at the crucial position. Identical inputs cannot
give different decisions with these frozen weights. The full
text survives for citations. The sparse classifier could
distinguish eight pairs at input and changed one decision.
All sixteen pairs produced identical linked replies through
the quantity question. These are eight handpicked verb pairs
in two contexts. [Decisions and script](../../experiments/results/observer_loss.json)

## Would an external vocabulary help?

We gave a diagnostic classifier seven labeled pairs at a time,
holding out both members of the eighth. Each unit vector difference
points from the negative member toward the positive. Sum the
training differences, normalize and score each unseen word with
a dot product. A positive sign predicts affirmation, a negative sign
predicts the opposing side and a tie abstains. This is a test of
lexical transfer, without a Chat intervention or updates to either
encoder. The eight contrasts were chosen after observing the failure.
They are oppositions in these contexts, with varying strength.

| Bare words | Right / wrong / ties | Both signs /8 | Ordered /8 | Flips at least as good /256 | Warm batch ms |
|---|---:|---:|---:|---:|---:|
| Exact identity | 0 / 0 / 16 | 0 | 0 | 256 | 0.039 |
| Character trigrams | 9 / 7 / 0 | 1 | 5 | 222 | 0.182 |
| WordNet domains | 11 / 5 / 0 | 4 | 5 | 44 | 0.030 |
| MiniLM | 15 / 1 / 0 | 7 | 8 | 4 | 18.38 |

All four inputs distinguish every pair. Exact identity offers no
direction for held-out words. MiniLM placed “endorsed” above
“contradicted” yet scored both negative. Pair ordering gets to
know which two words to compare. Each of the 256 controls independently
flips the labels within a subset of pairs and refits all eight folds.
The table counts assignments including the original. Those folds
share training words. The check describes this selection only.

[All contexts and signed scores](../../experiments/results/observer_vocabulary.json)
include two more runs on the identical verbs inside sentences.
Pooled MiniLM got both signs for five pairs with “I” and four
with “Pavel”, despite getting all eight orderings both times.
These results support all three predictions about bare words.
They do not show that the classifier understands endorsement.
“I confirmed” and “Pavel confirmed” can be equally affirmative
about the observer's attitude while differing in the evidence
for the user's own commitment.

## Cost and next test

The [existing encoder](../../experiments/role_vectors.py) uses the
locally pinned all-MiniLM-L6-v2 snapshot. Its parameters take
90,852,864 bytes. Loading and checking the encoder took 3.68 s.
The 15-domain Open English WordNet index covered all 16 words
and took 335 ms to check and load. Timings above are medians of
five warm batches of **16** feature constructions on one CPU
thread, excluding our initial word splitting and classifier.
MiniLM includes its own tokenizer. The two sentence batches
took 52.56 and 51.89 ms. There is no claim of a free lookup
or of better Chat timing. Keep the 1.5B reference out of this path.

Next, compare precomputed external features against the same
reader with shuffled and absent features. Hold out entire verb
families and writers. Cross the source's attitude with the
speaker's acceptance, keep the numbers fixed, and score the
selected evidence as well as what was said. Demand a new
conversation test before promoting any vocabulary.

Use the [observer prerequisites](0113-observer-roles.md) and
locally verified WordNet and MiniLM assets. The system interpreter
for the external feature check has Transformers. The project
interpreter supplies the six readers.

```powershell
& $py -B -m experiments.owner_replay.observer_loss
python -B -m experiments.owner_replay.observer_vocabulary
& $py -B -m unittest tests.test_observer_vocabulary
```
