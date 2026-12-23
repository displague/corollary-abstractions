# Reuse shape strings for renamed slots within a single matcher load

## Prediction before measurement at 7ad9884

The prior [shape profile](SHAPE-PROBE.md) measured 49.503578 seconds
in the current production shape search and 4,186,860 candidate orderings.
The same canonical tree of operators and repeated slots can occur with
other slot names. A bijective renaming preserves every shape-key tie,
arrangement count, candidate ordering and first-occurrence placeholder
string. The search returns a tree, but `skeleton` returns its rendered
shape. Cache only that string, within one real matcher load. Key it on
ordered tree structure, literal representation, recurring-slot identity
and the shape rules. Keep all typed rendering and every other matcher
operation. A cache that erases recurrence entirely must fail a control.
An explicit commutativity argument will use the ordinary function.

Run the real `ValidationAndDeltaTests.test_every_matcher_summary_key_is_gated`
method twice with ordinary setup and teardown at `7ad9884`. Run ordinary
first, then a fresh scope holding the experimental shape table. Require
identical ordered parsed nodes, problem strings, complete reports and
successful outcomes. Compare the full report against the pinned retained
forward WRITE log at `af95758`, and the test's success against the pinned
full v0.28 outcome evidence. The relevant fixture trees and test module
have no changes between these revisions. Predict at least 1,000 cache
hits out of 12,777 untyped calls and a 20% reduction in matcher load time.
Measure both complete test intervals, load timings, report hashes, and
cache calls. Inspect same-key recurrence, numeric type, above-budget
fallback, changed commutativity and budget in the focused controls. No
production or release policy change. Both executions still do real
validation of the matcher-summary contract; they do not stage or write a
candidate. No full discovery.

## Result: alpha-equivalent shape strings

Both executions passed with 12,777 identical ordered parsed nodes and
zero parser problems. Each complete matcher report matched the pinned
retained v0.28 guarded run, SHA-256
`af599658b2cd8e5c9df3f527ddbaa3a228c70a240c9acd7bd43d2ad49f33dc57`.
The full suite stream was independently matched to its published hash
and the selected test's `ok` status was present once. See the [record
of both timings](../experiments/results/shape_reuse.json).

| Measurement | Ordinary | Alpha cache |
|---|---:|---:|
| Matcher load (s) | 55.594156 | 52.513484 |
| Complete test (s) | 80.284710 | 53.582926 |
| Cache hits | — | 1,347 |
| Cache misses | — | 11,430 |

The hit prediction held. The matcher-load reduction was only 5.5%,
missing the 20% prediction. The larger observed test difference includes
initial fixture and digest effects and has no independent timing control.
These are single measurements on one host with no filesystem cache
eviction. The optimization is modest and remains opt-in. A per-load
cache of shape strings cannot be treated as a retained test pass.

The ordered comparison uses the full list of `ParsedNode` records.
Their `shape` field contains each rendered skeleton, so a changed
string fails before the aggregate report comparison can suffice.

## Second prediction before measurement

The comments in `_tie_blocks` explain that its grouping is invariant
under child arrangements. In `_shape_arrangements`, however, the
matcher calculates that same grouping for each product of rearranged
children. Precompute the block boundaries for the original arguments,
apply those boundaries to every product, and preserve the original
permutation and product iteration order. Similarly, compare the two
original sides of a symmetric relation once. Keep the original
arrangement count and budget check unchanged. Unlike alpha reuse this
has no table of results from other statements.

Require a differential test of the full ordered candidate list,
including duplicates, nested tied children, symmetric relations and
custom commutativity sets. Compare complete matcher results using
another ordinary/shadow pair of the same real WRITE summary test,
with a new ordinary baseline. Expect at least a 10% reduction in matcher
load time and an identical retained report. Count arrangement visits
and test outcomes. This is a second isolated trial, not a compound
optimization with the alpha cache. No test gate changes.

## Result: invariant tie-block partitions

The [differential controls](../tests/test_shape_reuse.py) checked all
15 combinations of five trees and three commutativity sets. Every
ordered list of candidate trees, including duplicate representations,
matched the original exactly. The real test passed in both arms, all
12,777 ordered parsed nodes matched, no parse problems occurred, and
both complete reports again matched the retained digest above.

| Measurement | Ordinary | Invariant partitions |
|---|---:|---:|
| Matcher load (s) | 56.216880 | 54.080936 |
| Complete test (s) | 57.326128 | 55.059406 |
| Arrangement recursion visits | — | 372,160 |

The [record](../experiments/results/shape_blocks.json) shows a 3.8%
matcher-load reduction, missing the 10% prediction. The test interval
fell 4.0%. A repeated partition calculation was avoidable but the
measured savings are small. The two prototypes have not been combined,
measured for tails, or applied to production. The full release gate
continues to execute every original test. These probes do not shorten
publication by a demonstrated number of minutes.

## Reproduce

Run in the project checkout with unchanged scripts, data, prover,
schema and the real WRITE test source from `af95758`. This condition
was checked by comparing the fixture trees at the measured `7ad9884`
with the historical revision. The probe verifies the pinned retained
forward WRITE worker JSON and full v0.28 `suite.err` in `RECEIPTS`.
An additional preflight checks the exact fixture tree against the
historical revision before and after each comparison. Use the project
Python, a quiet checkout, and send output outside the checkout or to
the terminal, as the test's real class integrity checks remain active.
The test takes fresh disposable replicas and calls the actual matcher.

```powershell
python -B -X utf8 -m unittest tests.test_shape_reuse -v
python -B -X utf8 -m experiments.shape_reuse "$RECEIPTS"
python -B -X utf8 -m experiments.shape_reuse "$RECEIPTS" --blocks
```

Four focused tests passed. The measured commands used Windows and the
project Python. The second reproduction option replaces the arrangement
function alone. Both replacements are scoped to one loader call and
restored on exit. They assume a fixed single-threaded parser implementation
and do not model arbitrary changes to callable bindings during a load.
