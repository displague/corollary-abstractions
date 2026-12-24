# 0209. Learn a shared reading of the amount, object and place

## Registered comparison

[0208](0208-scoped-observations.md) produced no complete observation
on any of 29 segments of unseen openings. Test a shared token
representation for the amount, counted item, predicate and place.
Do this before requiring a complete reading of an event. Use pinned
EWT usage, lexicon features and neural scores on the original words.
Preserve independently supported alternatives. Ground the proposed
links against the later question and the original utterance.
Interpretation scores alone cannot authorize a conclusion.

Commission two independent sets of original training sentences
with positive statements, requests and negative controls. Neither
author sees the code or evaluation histories. Hold out genitive
constructions, relative clauses and coordinated quantities with
an omitted noun from positive training. Check for contamination.
Freeze the three seed checkpoints before commissioning independent
tagged examples and natural conversations. Use the exact same
question and history for old, structural and learned comparisons.
Keep the two training authors separate for cross-validation.
Measure complete span recovery, errors on unsupported readings
and the structural or distance control. No result from training
data counts as transfer. Preserve the weights and rebuild recipe.

Predict that all three fits improve joint span recovery over
fixed proximity on held-out simple sentences but miss most of
the withheld constructions. Expect at least one new supported
answer on opened conversations and at least one on new ones.
Expect no improvement in the public arithmetic aggregate. Check
intervening claims, same numbers at different locations, reversals,
uncertainty, competing scopes, negative examples, controls and
source citations. Test the actual no-switch prompt and both live
HTTP paths against the direct Rust library. Count deferrals and
unsupported answers, including regressions hidden by a changed
route. Preserve qualified rollback to `f6b2ebd`. No new phrase
rules, generated premises or Ollama. Keep the release gates intact.


## Additional control before opening independent tags or conversations

The original three fits are frozen in `f954853`. The two authors
favored long noun phrases. On open probes the models left every
role blank for "The box contains 5 lemons." All three found the
complete spans for "The red box contains 7 yellow lemons." This is
evidence of a possible length shortcut. Add one second fit for the
live candidate, retaining the former checkpoint for comparison.
During training only, remove premodifiers within either or both
labeled noun phrases. Keep heads, all other tokens, the unmodified
examples and every denial. Balance the controls by repeating them
four times in total. Recompute contextual features. Keep architecture,
seeds and evaluation fixed. Train within each author split. Predict
higher complete recovery on short spans, with a risk of more false
proposals. Report both fits. The 60 independently tagged sentences
have already been authored and remain unopened. Commission the next
natural conversations after freezing the executable candidate.


## Results and decision

[Live and span evidence](../../experiments/live_session/grounding_live.json)
covers `f6b2ebd` and `55d14c3`. The latter uses the executable
and checkpoints frozen at `79a5cc2`. A Python compatibility
refactor at the first cut triggered the historical revision
seal. Restored the exact Python reader. See [0210](0210-ordinary-expressions.md).
No training on the independent inputs. Only the length-varied
panel serves proposals. The original fit is a test-only contender.

The token model uses five contextual positions, 109 inputs, a
16-unit rectified layer, five output roles and 32 training epochs.
It uses pinned English Web Treebank training usage and Open English
WordNet 2025 projection v7. Fixed-point inference uses 1,845 signed
16-bit parameters per seed, 11,070 raw weight bytes per panel.
Rebuilding the three original fits took 100 ms and the varied
ones 361 ms on the independent evaluation run, excluding data
loading, cross-validation and compilation. All six reproduced
exactly. There are 185 authored lines, 712 training instances
after augmentation including repeated denial examples. A screen
of 568 distinct normalized forms found no exact matches among
the 60 independent lines or 2,059 distinct saved live messages.
Normalization lowercases and takes runs of ASCII letters and
digits. This does not rule out syntactic overlap.

| Fitting comparison | Complete /137 across authors | Spurious /48 | Simple /15 | Query /15 | Withheld construction /15 | Spurious /15 |
|---|---:|---:|---:|---:|---:|---:|
| Original panel | 92 | 2 | 9 | 11 | 0 | 0 |
| Nearest, original | 81 | 1 | 10 | 11 | 0 | 1 |
| Length variation | 84 | 8 | 8 | 13 | 1 | 0 |
| Nearest, varied | 83 | 7 | 8 | 11 | 0 | 1 |

The final four columns are independent. Nearest uses the same
contextual features and training labels. It is a stronger comparison
than a fixed adjacency rule. Independent varied seeds 17/43/89
got 21/22/19 of 45 positives including 20/21/19 on simple facts
and queries combined. The nearest varied control got 19/30
there. The prediction that every seed would improve fails.
Panel exactness on single-word item or place spans rose from 6
to 8 of 22. Four independent wins gained, two lost overall.
The one recovered withheld construction was a relative clause.
The revised majority returned five wrong positive tuples and
no complete tuple on 18 more positives. The two panels cannot
be ordered by a single score. Keep the earlier one available.
Do not equate eight false complete proposals across authors
with either eight wrong answers or safe interpretation.

## What reaches ordinary chat

Each model labels an entire raw clause. Require two matching
complete tuples. The three seeds share a lineage. A proposed
count must cover the cardinal, noun phrase, predicate and complete
site with no leftover condition. Require independent evidence for
the grammatical roles. A container as subject requires an OEWN
path to container, an attested singular predicate and the contents
sense 02706727-v. A locative link requires UD case evidence and,
when bridging to a container subject, a lexical interior reading.
A directional sense alone does not establish position. The reply
states the current-contents assumption because capacity remains
possible. Do not convert an old placement event into a confirmed
inventory. A site can now select a count through the existing
bounded reconsideration. Matching numbers at two sites do not
license choosing one without a discriminator. There are no new
word or phrase triggers for counts.

| Dialogue | Numerical targets | Needed clarifications | Native prompt turns |
|---|---:|---:|---:|
| [Open checks](../../experiments/live_session/integration.json) | 16/17 | 3/3 | 45/51 |
| [Independent](../../experiments/live_session/twentysecond.json) | 0/30 | 0/3 | 0/69 |

The open panel includes one standalone sum. The structural
ablation answered that sum only. The prior Rust session answered
none and the prior prompt got the sum through fallback.
The remaining 15 new answers include switched locations,
disagreement resolution and the follow-up. No incorrect numerical
conclusion, extra numerical answer or needless clarification here.
One correction was missed. All six earlier panels retained their
scores. The older red-drum conversation now gets 42 liters on
the requested drum, then fails to track the driver. The earlier
rate, possession and disputed-account problems remain only
partially covered. Do not pool these overlapping evaluations.

**The independent conversation prediction failed.** All 69 turns
were direct deferrals. Both HTTP paths agreed and the prompt
fell back. No answer or targeted clarification resulted. In a
post-hoc probe of the whole first turn, `Grounding::analyze`
had a complete proposal for 10/18 open checks, 0/20 prior and
0/24 new conversations. This is a separate diagnostic from
clause segmentation. A second object, a named speaker or a
relative clause can invalidate the entire tuple. Several
coordinated quantities cannot even be expressed by a single
five-role sequence. Failure to build a complete interpretation
also hides useful competing evidence from downstream search.

## Replay and next decision

With the [ordinary resources and qualification](0206-complement-evidence.md),
set `COROLLARY_BINDING_EVAL` to the absolute path of
[the independent TSV](../../experiments/rust_executor/fixtures/independent.tsv).
From `experiments/rust_executor` run `cargo test --release --locked
--offline --lib rebuild_bindings -- --ignored --nocapture`.
The test verifies both panels before opening the supplied data.
For the original fit alone use `f954853`. Rebuild results include
per-row codes in the seed order in the evidence. Use the
[open key](../../experiments/live_session/integration-key.json)
and [independent key](../../experiments/live_session/twentysecond-key.json)
only after collecting replies by [0207](0207-partial-bindings.md).
Run `question_controls` on the same user lines with `reset`
between histories. Its five policies include the matched structural
control. The ablation file uses first letters of reply kind and
grade in conversation order. Observation digests use sorted-key
compact JSON, zero-based history and turn positions.
See [coverage and costs](../CONSOLIDATION.md).

Next test independently scored argument links with shared
predicates, multiple objects, site restrictions and ellipsis.
A second clause should only invalidate conclusions that depend
on it. Preserve the governing source for each relation. Compare
against the frozen complete-tuple models on both rejection and
recovery before deciding whether to replace either.
