# Can nearest-authored lookup keep every poison check?

## Predictions before timing

The [blindness test](../tests/test_corpus_analogy_split.py) calls each
control separately on real and poisoned holdouts. The nearest-authored
control compares rendered C with every distinct authored tree using
character edit distance. I expect many exact matches because C came from
the corpus. Typed reordering can change the rendering, so a miss still
requires a genuine nearest-neighbour search.

Try an exact string check followed by the original edit distance on
remaining candidates whose length difference could still win. Preserve
the original string tie-break and first occurrence under equal keys.
Check equal-distance competitors, repeated keys, a nonexact minimum,
changed context and a deliberately answer-reading control. No query
result may be cached. Predict identical guesses on clean and poisoned
queries, including ties. Compare a small deterministic sample of actual
holdout rows across the four axes against the complete authored pool.
Record candidate counts, calls to edit distance and wall times. Report
any loss of equivalence. A shortcut that only works for exact queries
cannot establish the speed of the whole test.

## Extension after the first sample

The sample contained four exact and three nonexact renderings. In a
second pass repeat the comparison and additionally call the candidate
independently on all 545 clean and 545 poisoned inputs. Expect every
nonexact query to be one of the three measured strings. For these compare
with the original result after making the prediction. For all others
check against the unique authored rendering of C. Require every poison
to change the deliberate oracle's answer.

## Why this can preserve the answer

The [prototype](../experiments/analogy_cost.py) keeps the ordered
`authored_pairs` list and the original character-level edit function.
The [control](../experiments/corpus_analogy_split.py) minimizes
`(edit distance, rendered string)`, keeping the first tied entry.
An exact match has distance zero and every other zero has that same
string. Return the first exact match. Otherwise choose one candidate
nearest in length and measure its actual distance. It gives an upper
bound on the minimum. A single edit changes length by at most one.
Ignore strings with a length gap **strictly greater** than that bound.
Evaluate the same minimum over the surviving entries in original order.

For query `ab`, `ac` costs one. The shorter `a` also costs one
and wins the tie. Pruning at equality would be wrong. With two
identically rendered entries, the first must win even when the payloads
differ. The controls checked all 2,401 query and ordered three-candidate
combinations over seven tiny strings, including duplicates and Unicode.
Changing the payload for an identical query in another call gave the
new answer. Neither implementation stores predictions between calls.

## What was timed

To keep the setup short the regular builder received the 26 smaller
corpora when forming analogous rows. It returned 914 admissions and 398
distinct targets. The family inventory and all four leakage summaries
matched the [committed control report](../experiments/results/corpus_analogy_v07_ceilings.json).
This setup omits the workbook's expensive typed classification. It
does not reproduce the full rejection ledger or establish row-for-row
equivalence with full generation. For the **search pool** the prototype
independently parsed all 12,777 statements including the workbook using
the normal parser. The ordinary context builder produced 11,786 distinct
trees with unique renderings. No generated target occurred in that pool.

| Holdout | Exact matches | Need distance search |
| --- | ---: | ---: |
| Family | 153 | 2 |
| Discipline | 129 | 47 |
| Vocabulary | 68 | 15 |
| Shape | 129 | 2 |
| Total appearances across splits | 479 | 66 |

For each split the sample takes the first new query of each kind in
generator order, skipping previously sampled renderings. That gives
four exact and three nonexact strings. Each timed pair consists of a
clean call and a second call with another target and both provenance
lists cleared. Each implementation receives the same full candidate
list. The original always runs first. This sample deliberately includes
every nonexact rendering and does not estimate the population average.

## Results

Every sampled tree matched the existing control, on both clean and
poisoned inputs in both passes.

| 14 calls on seven rows | Original seconds | Prototype seconds | Original distance calls | Prototype distance calls |
| --- | ---: | ---: | ---: | ---: |
| Initial comparison | 50.387 | 0.469 | 165,004 | 6,478 |
| Repeat | 50.919 | 0.459 | 165,004 | 6,478 |

In a separate loop within the repeat, **1,090 independent prototype
calls took 13.644 seconds**. The 545 poisoned answers all matched their
clean counterparts. The deliberately sighted oracle changed its answer
on all 545. Every nonexact query used one of the three measured strings.
The scorer compared these predictions with the originals only after
both calls. Each exact result had the unique matching rendering.

The prototype counted 176,772 distance evaluations. The original
would make 1,090 × 11,786 = 12,846,740 because its `min` computes
the key once per entry. That is **98.6% fewer distance calls**. The
original count follows directly from its loop. Its wall time on all
1,090 calls was not measured. Character comparisons in the initial
string scan and the length checks cost time too.

Run `python -B experiments/analogy_cost.py` from the repository root.
The JSON includes individual timings, source IDs and answer hashes.
Reported seconds are summed wall intervals around the control calls.
The two processes took 52.719 and 66.578 CPU seconds including setup.
The prototype pairs clean and dirty calls immediately. The gate
evaluates all clean rows first. No gate code changed. This measures one
novelty check, excluded from the blind ceiling. It leaves the other
seven blind controls, training-pattern token comparisons, fixture
construction and release latency unmeasured.

## Moving the exact lookup into the reader

Require all 45 tests of the unmodified analogy module to produce the
same ordered ID and outcome fingerprint in the [shadow replay](RELEASE-SHADOW.md).
Then use the same search function in the normal control. Keep every
candidate eligible for the same minimum, the original character edit
cost, clean and poisoned invocations, full generation and every test.
Retain the exhaustive reference loop for direct comparison. Predict
identical selected payloads on all 2,401 small cases and all 1,090
fixture calls, including nonexact minima, repeated keys and adversarial
ties. No sampling or shared prediction cache in the normal control.

**Matched.** The historical module finished in 535.888 s with the same
45 outcomes. The registry called the substitute 1,635 times, including
the fixture's initial 545 calls. The [shared search](../experiments/nearest_authored.py)
now serves the normal control. On a further run, the original loop took
50.58 s for the sample and the instrumented search took 0.43 s.
All 2,401 small cases passed. On the 1,090-call comparison fixture,
the instrumented path took 13.427 s and 176,772 distance evaluations.
The ordinary registry implementation agreed on every clean and poisoned
query. This checks dispatch to the same search. The independent references
are the exhaustive sample, the exact-match argument and all three distinct
nonexact queries checked above. CPU cost including the extra comparisons
was 79.062 s. [Unit tests](../tests/test_nearest_authored.py) exercise
ties, payload identity, a changed context and the strict length cutoff.

This changes the cost of finding the same minimum. It does not remove
test cases or weaken a release condition. The module replay happened
on the release checkout with an in-process substitution. The integrated
development revision still needs a full suite for its own release.
