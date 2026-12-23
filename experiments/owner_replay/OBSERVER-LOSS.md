# Is the denial still present at the input?

A script about a 12-pin container produced a conflict after Pavel
denied a capacity of 25. The [frozen reader](OBSERVER.md) called
both statements assertions. Before fitting anything else, test
whether the words that distinguish denial from confirmation survive
the 154-word input table.

Use these eight matched pairs of past-tense verbs, each in “I ...
that Tara's lufel holds 25 pins.” and “Pavel ... that Tara's lufel
holds 25 pins.”. Keep the original first line in both cases.

| Positive | Negative |
|---|---|
| confirmed | denied |
| verified | disputed |
| established | challenged |
| demonstrated | refuted |
| proved | disproved |
| affirmed | rejected |
| accepted | contested |
| endorsed | contradicted |

Compare the complete encoded inputs to each neural readout and
the sparse reader's retained features. Report raw decisions from
all three word fits, the word vote, the shape vote and the sparse
alternative. Count how many pairs are distinguishable at each
stage. Include the actual original script through Chat. Expect the
word vote to lose at least half the pairs before inference, shape
to lose every pair and sparse features to preserve more distinctions
than the neural vocabulary. Nobody should infer that a report by
Pavel establishes what the user believes. Different decisions alone
do not establish correct semantics. This is an opened diagnostic,
outside the independent comparison.

## Follow-up after the input check

The word and shape inputs coincide for all sixteen pairs. Test
what the existing external tables preserve. Use the eight verb
pairs once each, withholding both words in the tested pair.
Predict the polarity of each held-out verb by the sign of its
cosine with the average positive-minus-negative direction from
the other seven pairs. Ties abstain. Require both signs for a
pair. Also test how often the two scores are ordered correctly,
which is easier and requires knowing the pair. Compare exact word
identity, boundary-marked character trigrams, the 15 Open English
WordNet verb domains and the frozen local MiniLM encoder. Use the
bare word and then the two fixed contexts independently. Do not
pool the nearly duplicate contexts as independent observations.
Run all 256 within-pair label flips, refitting the direction each
time. Report the fraction at least as good on complete pairs.
This is a descriptive check on selected contrasts. Even a perfect
result would say nothing about who endorsed the statement.

Expect all eight bare MiniLM pairs to be distinguishable and
at least four complete, fewer complete pairs from WordNet, and
no complete pairs from exact identity. Keep preprocessing and
warm query timing separate from the main benchmark. No generative
model, word-specific branches or use in Chat.
