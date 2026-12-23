# 0173. Keep possible noun heads before choosing a unit

## First hypothesis

Independent training-only prototype. The initial registration,
written before inspecting the training results, is transcribed
below. It had no access to the conversation inputs or answers.

> A lexical ranker trained only on EWT should improve on the
> next-token control for nonadjacent heads. Overall gains are
> uncertain given the prevalence of adjacent heads. Shape-only
> ranking may approach the majority-distance control. Keep all
> candidates and feature contributions. Hold out physical EWT
> documents with FNV-1a(newdoc id) modulo 5 equal to zero. Use
> only the training file. Study ASCII integer tokens attached as
> nummod to noun or proper noun heads, including subtypes. Report
> coverage of alphabetic-containing candidates in the following
> four token rows. Compare immediate, farthest, longest, training
> majority offset, shape and lexical ranking. Fit softmax with
> 12 passes, step 0.08 and shrinkage of active weights by 0.001.
> Use surface, suffix and noun-frequency features in lexical mode.
> Measure runtime and feature counts. No holdout tuning.

On the first fold the lexical model got 107/112, nearest
available by majority offset 96, shape 96, immediate 86. There
were four regressions and 15 gains against the stronger offset
control, 25/26 nonadjacent attachments recovered. The model
scored 19/22 unseen heads correctly. This conditional task is
easier than detecting a count in raw language.

## Before cross-validation or conversation scores

Reproduce that run and do the remaining four document folds
once without tuning. Include out-of-window misses in a second
denominator. Preserve per-row predictions and training identity.
Expect a net gain on nonadjacent heads and at least one fold with
a regression on adjacent heads. Keep fold zero as the downstream
contender regardless of the other results. Preserve exact weights
including both feature sets. Reconstruct vocabulary counts only
from licensed training data. Keep inference independent of fitting.

Follow the [split-quantity failure](0172-split-quantities.md).
An independent reader supplied 108 noun head addresses across all
36 now-open histories, plus a rate unit and a requested unit per
history. Use labels only after prediction. Measure exact heads
and both ends of the rate. Retain alternatives with their raw
score and span. Compare the learned reader with immediate and
nearest alphabetic candidates and a constraint-only join. Form
a join when the question unit occurs as a head on two different
turns and a compatible larger unit connects the third quantity
to one of those two turns. Count alternatives even on the same
turn. Permit exact repetition and EWT-derived inflection evidence.
Treat the result as conditional on a unit rate, never authority
to assert such a rate or ownership.

Expect more exact head links than adjacency on the 24 failures.
Predict that global compatibility alone recovers most modifiers
and that the ranker can also lose a correct attachment. Contrast
both on the exact same proposals. Keep failed rows, declines and
the wrong exchange in the integrated results. Do not use these
open examples for a claim of transfer to fresh conversations.
No new phrase handlers, production flags or app entry points.

## Findings

[The Rust ranker](../../experiments/rust_executor/src/attachment.rs)
reproduced fold zero. This is a small **linear** softmax model,
without a neural encoder. Features include distance, spelling,
suffixes, shape and noun frequency of the candidate and intervening
tokens. One deterministic fit per feature set per split. No random
initialization or optimization seeds. Each of 540 documents is
held out once. Training sets overlap, so the five numbers are not
independent replications.

| Test subset | Eligible | Immediate | Majority distance | Shape | Lexical |
|---|---:|---:|---:|---:|---:|
| Fold 0 | 112 | 86 | 96 | 96 | 107 |
| Fold 1 | 145 | 106 | 123 | 121 | 139 |
| Fold 2 | 124 | 104 | 111 | 106 | 117 |
| Fold 3 | 105 | 84 | 95 | 93 | 103 |
| Fold 4 | 91 | 58 | 75 | 73 | 86 |
| Total | 577 | 438 | 500 | 489 | 552 |
| Nonadjacent | 139 | 0 | 62 | 62 | 126 |
| Unknown head spelling | 66 | 47 | 50 | 51 | 56 |

Compared with majority distance the lexical model gained 65
and lost 13, including adjacent heads. Its advantage comes
from nonadjacent links. The control received all 438 adjacent
heads. Lexical ranking got 426. There were 592 annotated
digit-to-noun attachments in all, including four beyond the
window and eleven outside the candidate spelling constraint.
Counting those misses gives 552/592. Immediate abstained 65
times within the eligible group. Farthest and longest got 121
and 364. See the [complete out-of-fold decisions](../../experiments/results/attachment_folds.json).
These rows condition on a gold relation. They cannot measure false
offers on dates, verb arguments or unrelated numbers.

### Transfer to the opened conversations

[An independent annotation](../../experiments/lesson_use/attachment_sources.jsonl)
supplied addresses for grading only. Each complete link here requires
the three numeral-to-noun links, both ends of the rate and the
occurrence in the question. The first 12 histories give every
method 36/36 heads and 12/12 full links. They cannot discriminate.

| On the 24 prior failures | Heads right / wrong / withheld | Full links right / wrong / withheld |
|---|---:|---:|
| Immediate and nearest | 64 / 8 / 0 | 14 / 0 / 10 |
| Frozen lexical, then compatibility | 72 / 0 / 0 | 22 / 0 / 2 |
| Unique structural evidence | 70 / 0 / 2 | 20 / 0 / 4 |
| Joint structural evidence and lexical score | 72 / 0 / 0 | 22 / 0 / 2 |

[All proposals and contributions](../../experiments/results/attachment_study.json)
survive through the comparison. In “3 sleeves of filters” the
shared word “of” could masquerade as a repeated unit. Lexical
ranking removed that ambiguity in two histories. In “The box
label says 3 masks per box” both occurrences of “box” remain.
Neither receives a unique citation. The predicted lexical losses
appeared in EWT, none in these conversations. The scope is at
most 12 context integers, 24 messages, 512 characters per turn
and 256 joins, with a separate 512-pair morphology cap. Exceeding any limit withholds selection.

The 22 include incomplete histories. A unit link establishes
neither possession nor the meaning of the rate. The reader can
correctly link a noun while missing the action completely.
This finding earns a place as a proposer. It earns no new chat
answers. Test owner and action evidence next. Keep exchange and
authority checks independent of these weights.

### Checkpoints, cost and reproduction

[Ten checkpoints](../../experiments/attachment_weights.json)
include each shape and lexical fit. Each contains the split and
feature schema, vocabulary fingerprint and ordered coefficient
bits. Feature names and counts derive from the pinned EWT file,
kept external. Loading regenerates the feature inventory from
the training partition without fitting. Only fold zero lexical
is used on conversations. Include the ten checkpoint strings in the next
research release. They are outside the v0.29 cut. The real-valued scores are ranking
features of related proposals, without calibrated probability.
A signed assertion or a write cannot follow from these scores.

Under the [same setup](0172-split-quantities.md) the five folds
including training and restoration took 789 ms in the Rust worker,
peak 61.1 MiB. The trained forward and reverse workers ran in 231
and 169 ms for all 36 histories, including the vocabulary load,
with peak below 42 MiB. Median warm proposal times were 19.9
and 20.35 microseconds before serialization. No general chat timing.
Two local compilations reproduced the same coefficients. The
weights and decisions have independent digests. Never compare
floating point training implementations by assuming portable bits.

Run `python -B -S evaluate.py --saved` or use the live runner with
the corpus and frozen model setup. To reproduce the fit independently
after the locked release build, run the following from the root.

```python
import sys
sys.path.insert(0, "experiments")
import attachment_evaluation as a
weights, report = a.fit()
assert a.digest(weights) == a.MODEL_PIN
assert a.digest(report["folds"]) == a.FOLD_PIN
```

Review found that nonempty witness lists could pass a superficial
check and that earlier spelling proposals were lost. The worker now
retains all considered morphology pairs, including support and
conflicting rows. The live independent check verifies plural noun,
lemma or transformation and distinct document witnesses against
the pinned EWT source. All 34 spelling pairs in this comparison
were selected. The saved replay relies on the recorded digest
without accessing EWT. Removing the added sidecar reproduced
the original prediction digest
`ae175cefabea331554adadd7ec7ecba3f6015207a00e1946f90bcdd9a15ea30e`.

This checker verifies the supplied witnesses. It does not perform
a second exhaustive search for omitted conflicting attestations.
