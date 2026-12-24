# 0211. Follow each cardinal through a shared predicate

## Prediction before fitting

[0209](0209-learned-bindings.md) failed on every new dialogue.
A whole-clause label sequence erases even the overt noun under
coordination. Reuse the two positive training sources, their
length variants and the same 17, 43 and 89 seeds. Condition
each pass on one cardinal. Splice a different annotated counted
phrase alongside the first in training only. Use no held-out
labels, vocabulary list or new phrase rules. Keep all seed
proposals as evidence. A missing or uncertain assertion is a
different question from whether an amount modifies a noun.

Compare the two frozen 0209 fits, immediate adjacency, anchored
readings and independent grammatical checks. Expect higher
recovery of two exact amount and item spans and their common
predicate and site. Expect some spurious proposals on uncertain
accounts. Predict that the cheap control will tie the learned
reader on some short items. An easy attachment is insufficient
evidence for a neural advantage.

In the actual shared Rust session, require joint coverage of
the entire assertion, a witnessed additive coordination, both
nominals, a common predicate and independently checked site.
Preserve the origin of each link. Reject incomplete scope, unsafe
totals and competing interpretations. Test object selection,
order, equal amounts, same-head subsets, two reports, clarification,
a later question and negative controls. Compare to `0676092` and
structural evidence on identical raw user histories. Freeze code
and weights before commissioning independent dialogues. Expect
new correct answers on opened and fresh histories, no unsupported
writes and retention of all previous correct answers. Report
failure on less constrained conversation separately. Include
the actual prompt, both HTTP paths and direct Rust, public replay,
cost and Python footprint. Keep qualification and release gates.
No Ollama, test-specific selection, supplied roles or new settings.


## What changed

`fd8d0c8` freezes three 1,845-parameter Q12 fits. The two earlier
panels are intact. Each pass marks the target number and its
relative positions in the existing lexical window. Inside each
training author separately, insert the counted phrase seven rows
ahead, wrapping within that split. Skip identical heads and gaps.
Supervise both readings of each splice. The coordinator comes from
the first witnessed additive noun pair in the training index. No
negative utterance is taught as a sequence of absent arguments.
Training took 0.62 s for all three on 1,014 views in the pinned
suite. [Fit and controls](../../experiments/rust_executor/src/anchor_fit.rs)
and [weights](../../experiments/rust_executor/src/anchor_weights.rs)
are rebuildable without test data. Positive-only training,
conditioning and augmentation changed together. This does not
isolate their individual effects.

`e74cb3b` freezes the [session integration](../../experiments/rust_executor/src/distributed/observed/paired.rs).
`v1::session::Grounding::anchored` returns up to four source-indexed
readings of the same unedited message. Each local amount–noun edge
requires two seeds that each proposed that entire edge. A contrary
complete majority blocks use. These fits share training data. They
do not establish independent premises. Grammatical checks must
account for both full nominal phrases, a coordinator witnessed
with two cardinal modifiers (pinned EWT training lines 56696–56700),
a definite container with a contents sense and hypernym path or a
present plural copula following both subjects, and the exact site.
A proper name can label a compound only locally. No inference that
a name describes a material. No general distribution of a trailing
location, no implicit addition and no partial commitment of a
failed pair. On failure, the session can expose tentative
`partial.anchors` without accepting a report.

With “The box contains 4 pins and 2 clips”, “How many are in
the box?” opens two live object choices. “Clips” rechecks both
branches against the cited reply. The result gives 2 clips,
then “How many pins are in the box?” gives 4 pins from the
same source. Reversal and equal amounts keep the identities.
A number alone cannot resolve an object dispute. The
[public library tests](../../experiments/rust_executor/tests/session.rs)
check the competing branches, exclusion, citation, subsequent
question, negation, scope, interruption and invalid quantities.
The first structural comparison failed its own test. The old
entry check required a location preposition for that control.
Both arms now admit the same contents openings. Both paths run
through the same verifier and question adjudication. The
structural arm omits the learned evidence and retains earlier
ablations outside this operation.

## What generalized

The separate [tagged sample](../../experiments/rust_executor/fixtures/anchors.tsv)
was commissioned after the weight freeze. Two rows per sentence,
each with its own target, give 24 independent sentences. The
new [blind conversations](../../experiments/live_session/twentythird.json)
were commissioned after the runtime freeze. Neither author saw
implementation, training or earlier probes. Normalized exact
matches to either authored training file were zero in both sets.
The [record](../../experiments/live_session/anchors_live.json)
includes hashes, grades, ablations and routing. No label enters a
runtime. No new phrase rules, Ollama or runtime options.

| Independent paired text, 48 target edges | Exact amount and noun | Also predicate and site |
|---|---:|---:|
| Next word | 7 | — |
| Next two words, post hoc | 41 | — |
| Original / varied whole tuple majorities | 0 / 0 | 0 / 0 |
| Anchored seeds 17 / 43 / 89 | 48 / 47 / 47 | 41 / 42 / 40 |
| Anchored majority | 47 | 42 |

The one-word control is weak. **41 of 48** items have two
words. Always taking two gets those 41. These local comparisons
use each marked number as the index for scoring only. The
earlier readers cannot express two distinct frames in one pass.
Complete pairs on both sides were recovered in 21 of 24
sentences. A complete reading can describe an uncertain or
conditional claim. On the opened 0209 independent set, local
edges improved from 19 and 23 to 24 of 30 and full tuples
from 9 and 9 to 10. Complete spurious proposals rose from 0
and 0 to 2 of 15 denials. Never use a tuple alone as a fact.

## What reached chat

| Histories | Number correct before → after | Clarifications before → after |
|---|---:|---:|
| [Development controls](../../experiments/live_session/pair_controls.json) | 1 → 24 of 30 | 0 → 7 of 7 |
| Previous 24 blind, now open | 0 → 1 of 30 | 0 → 0 of 3 |
| Fresh 24 blind | 0 → 0 of 44 | 0 → 0 of 4 |

All four surfaces agree on these grades. The one retained
development answer is a standalone calculation. The other
23 are new. None of these panels produced a wrong number,
an extra numerical answer or a needless question. A choice of
unit still fails after a numerical response. An unsupported
total can also lose the reports. Missing answers include
same-head sums, mixed totals and hypotheticals. The recovered
earlier answer is four pins in the cedar box. The structural
control ties the combined system turn for turn on these three
panels by kind and grade. **No incremental neural win in chat.**

**The fresh prediction failed.** 84 deferrals and one observation.
On the prompt 81 of 85 decisions used fallback. An opening-only
post-hoc probe found two complete majority proposals on eight
histories (1, 2, 3, 5, 7, 9, 11, 24). This included an interpretation
of “gray ones” that still needs an antecedent. Shared argument
proposals alone do not establish which event occurred. A fronted
location before an existential, a site attached only at the end,
an unverified modifier and an unresolved speaker are different
failures. The only accepted opening concerned spades at two
different locations. The follow-up referred to “the building”.
No witnessed link selected a site. No credit for abstention parity.
Keep the current change for inspectable links and the checked
operation. Test the necessity of the learned veto separately.

## Reproduction and next test

Use the [qualified ordinary build](0206-complement-evidence.md).
In `experiments/rust_executor` set `COROLLARY_ANCHOR_EVAL` to the
absolute path of `fixtures/anchors.tsv` and run
`cargo test --release --locked --offline --lib rebuild_anchors -- --ignored --nocapture`.
Repeat with `fixtures/independent.tsv`. Rebuild checks precede
scoring. The denial vector starts with the row count, followed by
both old panels, three seeds and majority. For each marked fact,
the digit columns in the record use the same order with a
leading adjacency column. Codes 0, 1 and 2 indicate miss, local
edge alone and full tuple. Run `Grounding::anchored` on each raw
opening to reproduce `opening_probe`. Tilde indicates no complete
majority for that anchor. In the repository root, follow
[0207](0207-partial-bindings.md) for live versus `0676092`,
grade only afterward with the [development](../../experiments/live_session/pair_controls-key.json)
and [blind](../../experiments/live_session/twentythird-key.json)
keys. Replay the same user lines separated by `reset` in
`question_controls`. Run `python experiments/live_session_check.py --public results.json`
with a private output path for the standalone regression.
[Costs and scope](../CONSOLIDATION.md). Rebuild and requalify
`0676092` with its v7 resources to roll back.

Next measure why plausible readings fail each independent check.
Compare shared and restricted location interpretations. Preserve
the source through a short question and distinguish an unanswered
question from an intervening change. Compare the actual structural
proposal set and an advisory versus mandatory learned reader on
fresh dialogues. Keep all three panels and the negative evidence.
