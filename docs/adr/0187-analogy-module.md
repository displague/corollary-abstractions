# 0187. Does the faster lookup change the full module result?

## Before measurement

[The retrieval comparison](0186-exact-retrieval.md) saves almost
two minutes on a local rendered pool. Replay the six original
analogy tests in a fresh process at tag v0.29.0. In memory only,
substitute the Rust source-index search for the single nearest
list comprehension. Keep all corpus builds, original weighted
Python similarity computation, loader, specialization checks,
case order and controls intact. Compare inputs and all winner
indices and distances against the prior receipt after prediction.
Measure the whole process, intermediate file cost, search and
actual case spans. Require failure on a bad input digest,
truncation or wrong winner in the harness. Compare with a fresh
original no-checkpoint evaluation in a separate process, without
the adapter. Preserve both failures and improvements.

Expect all six passes, identical ordered fingerprints and identical
complete evaluation output. Predict a reduction greater than
60 seconds against the measured 307.082 s tag process. A single
local comparison is insufficient to replace release checks. No
source changes to the original evaluation, test or release gate.

## Results

**124.695 seconds less in this six-test process.** All predictions
held. The original module took 307.082 seconds in [ADR 0184](0184-fixture-costs.md).
The shadow took 182.388 seconds, 40.6% less. These were individual
observations at different times with other work on the host.
A fresh unmodified `experiments/corpus_analogy.py --out FILE`
took 186.404 seconds for the no-checkpoint evaluation alone and
ran concurrently with the shadow. The two complete evaluation
files were identical, 941 bytes each on this Windows host, SHA-256
`b43c64592017d50ca87895f117f94eec35d6d44f56e80780431f005a4db164b3`.

| Component | Original seconds | Shadow seconds |
|---|---:|---:|
| Import and load | 1.417 | 1.411 |
| Class setup | 60.054 | 58.865 |
| Live baseline | 184.884 | 60.794 |
| Empty specialization ledger | 59.091 | 59.554 |
| All six within unittest | 305.331 | 180.587 |

[Measured spans and checks](../../experiments/results/analogy_shadow.json)
preserve the original order and status digest. The substitution
used 1,810,994 bytes of temporary input. Serialization and writes
took 5.616 ms. Launch through output took 69.385 ms, of which
45.596 ms elapsed inside the query loop. Total adapter cost
including verification and negative controls was 84.342 ms.
That is logical input size. No physical device wear is inferred.

## Reproduction boundary

Start from the isolated timing procedure in ADR 0184 at tag
`v0.29.0`. In the loaded test module only, use a temporary copy of
the `evaluate` function in memory. Replace just the `nearest` list
comprehension with a call receiving `authored` and `actual_targets`.
Require the replacement site to occur exactly once. In a fresh
temporary directory write those two lists as in [ADR 0186](0186-exact-retrieval.md)
and run `nearest_render` from `b796006`. Only after the worker exits,
check both fingerprints, row count, source indices, distances,
exact count and weighted mean against [the prior receipt](../../experiments/results/nearest_render.json).
Return the indicated authored strings to the original similarity
loop. Fail on any discrepancy. Reverse the pool, truncate output,
then replace the first result with index -1 and distance zero in
separate checks. Each corruption failed on the intended invariant.
Restore the test module's original function and check object identity.
The reference process imports the original evaluator directly.
Neither process writes to the released source tree.

This does not time checkpoint decoding. The original six cases
do exercise vocabulary refusal, novelty, reconstructibility and
a missing ledger. Both the blind last-slot rule and the symbolic
control remain perfect on this narrow population. This establishes
no language gain. No alternate discovery path is enabled. Three
fresh corpus builds still dominate. Test a pinned projection of
the required matcher fields, retaining independent regeneration
and all rejection diagnostics, before changing the gate.
