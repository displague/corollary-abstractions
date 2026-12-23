# 0177. What was counted?

[ADR 0175](0175-quantity-routes.md) lost parts of five units
despite both correct values, owners and source messages. A
shared spelling can also hide the difference between two
kinds of thing. Recovering the requested words alone would
allow the question to introduce a premise.

## Training registration and result

A separate worker registered the following protocol in its
isolated directory before fitting, without seeing any of the
conversation inputs or keys. This is its protocol as registered.

> Before fitting. The only input is the pinned UD English EWT train file, 15,040,965 bytes and FNV-1a 6a3ba6513df416bf. Entire documents are partitioned by FNV-1a UTF-8 document ID modulo 5, zero held out. No outside text, examples or gold labels at inference.
>
> Population: pairs of successive integer-indexed tokens (right ID = left ID + 1) both entirely Unicode alphabetic, from the same sentence. Positive exactly when the left token has its basic UD head equal to the right token's ID and base relation amod or compound, and the right POS is NOUN or PROPN. Nominal coordination, verbal boundaries, other dependency relations (including nominal modifiers), reversed relations, and unattached adjacent nouns are negatives. Evaluate a hard-negative slice with gold right NOUN/PROPN and gold left NOUN/PROPN/ADJ but a negative target. These labels audit the slice only. No claim about non-adjacent relations, compound span grouping, or conversational semantics.
>
> Predict from surface-only lexical marginals reconstructed from training documents (POS and modifier/head edge counts with smoothing), spelling and fixed suffix flags. Fit a tiny sigmoid-output tanh MLP by deterministic shuffled SGD, 3 seeds 11/23/47, 8 passes, width 8, fixed hyperparameters. Compare each seed with adjacency-only (every eligible pair positive) and an analytical cheap control combining train-smoothed left and right edge odds adjusted by edge prior. Use fixed .5 decisions. Report accuracy, precision, recall, Brier score, 10 equal-width-bin calibration ECE, hard-negative false-positive count/rate, among-seed disagreements and seedwise results. Report the held-out unseen-word subset as scope evidence. Mutation controls: changed corpus fails the pin, malformed/nonfinite weights fail schema, swapping left/right on held-out positives should lower scores on average; this last probe measures direction sensitivity, not counterfactual gold. Hypotheses: most eligible pairs are negative, MLP improves precision and accuracy over adjacency; recall need not exceed adjacency. MLP should beat cheap control Brier and hard-negative FP at similar recall; if it fails, retain exact scores without tuning. Weight roundtrip must reproduce every held-out probability bitwise. The inference API rebuilds lexical marginals from the pinned corpus and loads all three seed parameter sets on one text line, without fitting. No lexical tables or raw examples in snapshots.

Across the 29,461 held-out adjacent pairs, 2,434 had the
target relation. The three tiny networks improved accuracy
from 94.80% for the cheap control to 95.49–95.68%, precision
from 87.26% to 88.11–89.38% and recall from 43.34% to
51.52–55.09%. Always joining the words got 8.26% accuracy.
Always declining would get 91.74%. **The calibration and hard
negative predictions failed.** Brier score went from 0.03502
to 0.03550–0.03796. Hard errors increased from 103/816 to
110–122/816. With an unseen word only 24–56 of 722 positive
relations were found versus 89 by the control. The training
features use the training observations' own aggregate counts.
A future fit should test out-of-fold features for calibration.
The three seeds share a corpus, feature construction and task.
Treat them as one source of support.

## Before measuring unit expressions

Keep the frozen graph, conditional arithmetic and owner choices
from ADR 0175. Propose full expressions for every route using
the question and all measurements in the requested unit. These
are the direct amounts and the output of the common rate when
used. No answer can enlarge a term using the question alone.
Retain the original candidate and each source address. Do not
substitute a different number after a failed check.

Compare the original word, longest common contiguous expression,
adjacent grammatical links under the cheap control, each network
and their majority. Evaluate an additional conservative choice
that uses shared text while withholding a phrase if a proposed
grammatical connection extends past the supported boundary. Limit
to four words and decline overlong spans. Treat a disagreement
about the evidence as unresolved. Keep both conservative and
local owner arms visible. Report primary owner review separately,
measure both sources and the exact unit, and count unsupported
answers on incompatible expressions even if values happen to match.
No new phrase handlers, training on conversation text or Ollama.

Expect copying common text to recover at least four of the five
misses in the opened 32. Expect it to beat the neural proposal
on the new exact-unit test but make at least one unsupported
claim when a modifier changes. Predict the boundary check will
suppress at least one such claim without losing more than two
strict successes. Check corruption of each source and previous
operating points. No inference about unseen lessons from this
targeted benchmark.

The independent writer authored 16 pairs, twelve reversals
and four changes meant to break compatibility. Another grader
read only the 32 input histories. Keep both keys sealed until
the Rust worker, scoring contract and proposal streams are fixed.
Byte pins in order of input, author and second reading follow.

* `a6855d396330ef7c01693cc7f25defbfb87504cb34d091f933c559c1ac804a73`
* `9ff2e6433d32a6b8b76897f4a936096810799a32100690c352d3735e1e30ba6e`
* `3479f8b985d3ec7c6a81026a23f14207be1c26fc450fcecbed28e7fe91b44894`

## Open screen before the new histories

A locked Rust rebuild reproduced all 819 parameters. Training
took 793 ms in this repeat. The primary owner gate combined with
common text recovered all five strict misses, going from four
to nine on the opened independent set. The neural panel kept
four. Withholding contested boundaries gave seven and lost one
strict success on layout plus two on mixed. The strongest local
reading with shared text gave 18 strict answers here but still
issued three extra answers on the prior paired set.

All 102 earlier cases, including two adversarial controls,
preserved the complete underlying proposal, assignment and
reply records. Every proposed expression retained spans for
each requested-unit source. The independent Python evaluator
agreed with Rust within 3.34e-16 on these edge scores. The
whole forward evaluation at the preceding cut took 548.63 s
on the shared machine and reproduced the ten recorded digests,
including `351c7328cdb70fd3279fdc972342e68e464ad8e92752a38315d0db2fecfa5052`
for ADR 0175. This clock excludes release discovery.

An independent review found that the same following words
can occur in the question and both sources. “Tokens were
damaged” could then become the unit. A weaker grammatical
proposal can pass the original boundary check. Also, that
check considers only the question and can miss a modifier
in the measurement. Keep the original comparison and add a
strict agreement control before seeing the new cases. Require
the grammatical panel to return the same maximal expression
when starting separately at every output-unit address. Expect
fewer strict wins, with at least one withheld fragment. Neither
control checks the complete input side of a conversion. A
head shared by two distinct types of container can still be
misleading. Decline to grade a disputed key until reconciled.

Rechecking all earlier histories with the added control gave
a largest observed score difference of 5.56e-16 or less. Strict
agreement gave four of 30 under the primary gate in the last
opened group. The grader now reconstructs the full conditional
sentence and explanation from the underlying claims. Mutation
tests change the owner, rate and cited message separately.

## New comparison

The [inputs](../../experiments/lesson_use/units_inputs.jsonl)
and both [author](../../experiments/lesson_use/units_key.jsonl)
and [second](../../experiments/lesson_use/units_second.jsonl)
readings were kept apart until capture. Both keys agreed
on all eight scored fields. Freeze `91b3b3bdd6db077283dfdff32f7a2ee234733547`.
Before opening the keys the complete local file including
clocks hashed to `a8ef8fa0127a12292ca275f7640d50cb1fca9a2737afd4b69b373bda2390f172`.
The [recorded comparison](../../experiments/results/expression_study.json)
reconstructs the sealed decisions with SHA-256
`6e029c3f799c357087fbabde6c1c67382b16a5f3e7d345b6b2c0b4ffaf814630`.

**The primary policy asked on all 32.** Seven had no selected
route. On the other 25, between six and 24 competing readings
reached the decision. For example an introduction lists Mira
and Wes and the Heather and Juniper lots. A later statement
explicitly gives Heather to Mira and Juniper to Wes. The reader
also offered pairings built from the list or across messages.
The local and event projections also withheld every time. This set
cannot discriminate the expression variants on those policies.
It is a miss for the prediction about extra answers. There
was no opportunity for the boundary check to avert one.

| Expression | Primary strict /28 | Filtered strict /28 | Filtered complete /12 | Term alone /28 |
|---|---:|---:|---:|---:|
| One word | 0 | 2 | 1 | 2 |
| Shared text | 0 | 20 | 10 | 24 |
| Cheap odds | 0 | 2 | 1 | 2 |
| Three neural fits, each and panel | 0 | 2 | 1 | 2 |
| Shared with boundary check | 0 | 16 | 8 | 19 |
| Agreement at every source | 0 | 2 | 1 | 2 |

**Filtering** was an existing control in ADR 0174. It retains
a unique locally resolved frame with a repeated predicate and
no caution. It can discard genuine conflicts. With shared
text, all 20 projected answers here passed the source checks
and the other twelve were withheld, including four incompatible
cases. The same policy still gave three wrong values and one
extra on the earlier paired conversations and misidentified a
second owner on mixed. The panel missed 14 full units on cases
where the number and sources otherwise worked. The boundary
check lost four strict filtered claims. Keep all alternatives.
No default change.

The last column is an additional **post-hoc** probe before
owner selection. It scores only the exact question expression
projected from the selected path. Shared text returned the
fragment “filters” on the incompatible metal versus paper
example. The boundary comparison declined it at a cost of five
right expressions elsewhere. A repeated phrase supplies no
proof of compatibility. The set has only four incompatibilities
and the same writer used similar introductory constructions.
This is weak evidence about unrestricted conversation.

## Costs and replay

Use `python -B -S evaluate.py --saved` to replay grades and
the [prior live setup](0175-quantity-routes.md#replay-and-cost)
to recheck the corpus, [independent scores](../../experiments/edge_checks.py)
and all aligned spans. The largest score difference on the
new cases was 7.22e-16 or less. Run `python -B -S experiments/edge_checks.py`
with EWT present to check confusion matrices and mutations.
The [locked Rust binary](../../experiments/rust_executor/src/bin/lesson_reasoning.rs)
accepts `check-edges data_sources/archives/ewt/en_ewt-ud-train.conllu experiments/unit_edge_weights.txt`.
Use `train-edges` with the same input and a fresh output file
to refit. The [weight line](../../experiments/unit_edge_weights.txt)
has SHA-256 `916acf2f03c60c2a0a286785da311046567511b8f260b717e93f7183cdd98562`
excluding the line break. These three snapshots follow v0.29.

The full capture of 32 histories took 6.949 s, including the
previous three modes in both orders and repeated backend checks.
The forward expression process took 564 ms with a 54.4 MiB
peak. The comparable prior process took 419 ms with 54.0 MiB.
After startup, per-history medians were 630 versus 308
microseconds. The added work includes serializing each
alternative and rating each source. No end-to-end latency win.

Next distinguish an introductory list from an assertion
about who has what. Demand support on each role and preserve
a real contradiction. Hold shared text and filtered control
fixed. Test reversals, denied and planned assignments and
withdrawals against lists that differ only in role evidence.
