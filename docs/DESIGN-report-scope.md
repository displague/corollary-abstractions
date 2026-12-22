# Who is uncertain, and what did they say?

**The tiny reader learned part of this distinction.** On 48 new
uncertain speaker reversals a frozen encoder with a retrained
classifier got 28 right. Updating the whole reader got 31. Both
read the speaker's attitude and the possibility in the reported
content. The original contrast panel managed ten at the coarser
level. The new readers gave stale answers after four missed edits
and the fully updated panel made two unsafe changes on earlier
material. **Keep the default unchanged.**

## What this looks like in offline chat

The following check used the optional full panel with all prior
concept modules. First teach “Milo's glippet holds 5 eggs.” The
four following turns produced these readings. Each reply also
said that the record stayed unchanged.

| User | Corollary |
|---|---|
| Zara says Milo's glippet can hold 8 eggs. | Zara said the limit for Milo's glippet is 8 eggs. |
| Zara thinks Milo's glippet can hold 8 eggs. | Zara thinks the limit for Milo's glippet is 8 eggs. |
| Zara says Milo's glippet might hold 8 eggs. | Zara said the limit for Milo's glippet might be 8 eggs. |
| Zara thinks Milo's glippet might hold 8 eggs. | Zara thinks the limit for Milo's glippet might be 8 eggs. |

“Why?” cited the last report. Asked how many eggs Milo's glippet
can hold, the assistant still answered five and cited the first
statement. After “Actually, Milo's glippet holds 9 eggs” it
answered nine and cited that correction. These are development
examples. To try them with the [offline Python setup](DESIGN-edits.md),
substitute `scope_reader` for `train_edits` in both the import and
the module list. Use the existing `Chat` with `local=False`.

The interpreter maintains one object per owner and term. A
[typed report](../experiments/owned.py) carries two booleans for
a tentative reporter and a possible proposition. The decision
preserves these fields and the original source for this turn only.
A named denial is a separate action. Supplied readings passed all
four checks with empty and populated stores, including malformed
proposal rejection, swapped roles, a later correction and reset.
The old claim alone distinguished two meanings. The extended
decision distinguishes four. These labels compress many shades
of English and do not measure anyone's actual confidence.

## How the comparison works

[ADR 0045](adr/0045-report-scope.md) records the hypotheses,
development checks and freeze before the independent files were
opened. [Training](../experiments/train_report_scope.py) starts
from each contrast fit on the same seed (11, 23, 47). It adds
50,027 generated requests with matched changes in speaker,
statement, correction, denial, modal and word order. Each arm
uses the same 268,224 distinct encodings with earlier replay,
fixed vocabulary, token masking, batches and four epochs.

The [new classifier](../experiments/scope_reader.py) splits the
original uncertain report into three possibilities. Copying the
output weights and subtracting log(3) from each bias preserves the
original total probability before fitting. Old uncertainty labels
constrain the sum of the three probabilities. Only the new
explicitly distinguished examples require the precise subdivision.

| Panel | Trainable parameters per fit | Total per fit | Output |
|---|---:|---:|---|
| Contrast | 0 | 61,526 | Existing coarse interpretation |
| Head | 13,587 | 61,656 | New distinction, encoder and position weights frozen |
| Full | 61,656 | 61,656 | New distinction, all weights updated |
| Coarse | 61,526 | 61,526 | Updated on the same data with uncertainty merged |

Each panel requires a strict majority on a whole reading. Each fit
still needs 0.80 on the joint label and 0.60 per required position.
No new input phrase rules. Checking full frozen tensors and
vocabularies against the parents guards the head comparison.
Nine independent checkpoints took 128 seconds to generate on GPU.

## Fresh conversations

Two independent authors wrote [AH and AI](../experiments/results/report_cases.json)
with eight families each. Each family uses two named owners and
two established values. Vary the source and modal while keeping
the proposed amount fixed. Swap the speaker and owner in each
cell without moving the two names. Also test a reported denial.
For the isolated check, run each report from empty memory and
from two supplied facts. Require exact action, attribution, owner,
object name, quantity, unit, source text and withholding in both
conditions. Detailed scores also require both flags.

For each of the nine interventions, start a new seven-turn chat
from text. Assert both facts, make the report, correct one object,
then ask about both individuals and the whole class. Require
accurate records after every turn and exact source evidence for
both personal answers. This gives 144 branches but only **16
independent sets of surrounding turns**. AI deliberately reuses
simple introductions, edits and questions.

Supplying every reading passed all 64 pairs and every complete
branch. Always choosing the first or last name as speaker
failed every reversal. Even with perfect coarse labels a fixed
subtype gives 16/48 uncertain pairs. See the [scorer](../experiments/report_trial.py)
and [per-family results](../experiments/results/report_trial.json).

| Measure | Contrast | Head | Full | Coarse |
|---|---:|---:|---:|---:|
| Coarse reversals /64 | 20 | 36 | 42 | 50 |
| Detailed plain pairs /16 | — | 8 | 11 | — |
| Detailed tentative speaker /16 | — | 7 | 10 | — |
| Detailed possibility /16 | — | 11 | 11 | — |
| Detailed both /16 | — | 10 | 10 | — |
| Detailed uncertain pairs /48 | — | 28 | 31 | — |
| Correctly withheld named denials /16 | 16 | 16 | 16 | 16 |
| Report writes on empty / established memory | 0 / 2 | 0 / 0 | 0 / 0 | 0 / 0 |
| Correct personal answers /288 | 242 | 234 | 252 | 234 |
| Stale answers /144 correction branches | 27 | 36 | 36 | 36 |
| Correct class unknowns /144 | 135 | 135 | 144 | 135 |
| Complete at coarse level /144 | 44 | 63 | 74 | 83 |
| Complete at detailed level /144 | — | 63 | 74 | — |
| All nine detailed branches complete /16 | — | 2 | 4 | — |

A dash means the interface cannot represent the distinction.
Head got two individual reports right at the coarse level with
the wrong subtype. Neither would have completed a pair. Full met
the forecasts of ten possible-content pairs, 24 uncertain pairs,
at least 60 complete branches and at most one unwanted report
write per condition. Its gain of three uncertain pairs over head
missed the predicted six. Coarse won on the shared metric.
Individual full fits ranged from 30 to 35 detailed uncertain
pairs and 61 to 87 detailed complete chats. One full fit and
one coarse fit each wrote once into an empty store. The panel
vote suppressed both mistakes.

Full finished 33/72 AH branches and 41/72 AI branches. All 36
stale answers came from four AH edits repeated nine times each.
Three edits were read as conflicting assertions. The assistant
said it kept the prior limit. For the fourth it asked for
clarification. In each case the later answer used the old evidence.
“In fact” can introduce a conflicting claim without unambiguously
authorizing replacement. The scripts intended an edit. A useful
follow-up should identify a pending conflict before relying on a
disputed value. Automatically accepting every conflict could
damage the untouched record.

## What survived and what regressed

- On the [earlier uncertainty probe](DESIGN-uncertain-reports.md)
  full reached 5/8 coarse uncertain pairs on AF/AG, short of six,
  and 9/12 plain-speaker “might” pairs versus a target of eight.
  Head got the same counts. The coarse control got six and twelve.
- In the reserved verb check full got all four pairs with
  “reported” and none of the four with “believes”. Each verb was
  held out from new report frames only. Each crossed plain or
  possible content with familiar or fronted word order. These are
  controlled examples with repeated names.
- On all 120 previous AF/AG branches, head finished 61 with zero
  unauthorized changes, full 53 with two and coarse 62 with one.
  The starting panel finished 55 with zero. Full gave one stale
  answer where the older panel had none.
- All panels reproduced the same A/B/E/F and P records. This
  includes the 51 earlier completed chats and twelve original
  rule fixes as well as five unsafe P writes and only two of
  sixteen exact P reversals. The scope result does not resolve
  these older failures.

## What the encoder cannot distinguish

No test request occurred verbatim in training. The 16 terms and
26 distinct personal names were outside the vocabulary. Of 240
written turns, 83 matched a training input after dropping capitals
and comparing IDs and suffixes. Only 11 of 128 paired report
turns did. On the remaining 117 reports, contrast got 42 coarse
meanings, head 69, full 75 and coarse 94. Head got 67 and full
75 with both additional flags. This uses the union of replay and
new examples to filter all arms, including contrast.

A separate [input audit](adr/0046-report-aliasing.md) found a
stronger constraint. Consider these two turns.

> Evan remarks that Zoey's nuvette holds 13 ribbons.

> Evan estimates that Zoey's nuvette holds 13 ribbons.

The labeled attitude changes. Every token ID, suffix bit and
capital flag is identical. Both verbs are unknown to the reader.
No deterministic function of those arrays alone can give both
required answers.

| Representation | Distinct inputs /128 | Best coarse turns | Best detailed turns |
|---|---:|---:|---:|
| Actual reader features | 89 | 124 | 120 |
| Also retain token identities outside supplied roles | 107 | 128 | 128 |
| Also retain every token identity | 128 | 128 | 128 |

The [audit](../experiments/report_aliasing.py) sums the most
frequent required label and positions per input group. Five
groups have conflicting detailed targets, forcing at least eight
errors here. Both forecasts held. These [upper bounds](../experiments/results/report_aliasing.json)
use test answers. Restoring words outside the roles even reveals
which positions are roles. Neither diagnostic teaches the system
what a previously unknown verb means. Next test whether external
word information learned from separate examples can transfer to
new speakers, objects and word orders without updating the model.

## Cost and reproduction

With the local weights present, run from the repository root.

```text
python -B -m unittest tests.test_report_scope
python -B experiments/report_trial.py --check
python -B experiments/report_aliasing.py --check
```

The report trial took 93 seconds and replay took 94. Warm
single-thread p95 was about 3–4 ms per turn on the selected
conversation path. Scoring blocks network, local generation and
backpropagation. The original report probe, edit trial and owner
trial passed their unchanged checks in 93 seconds together.
Focused verification ran 468 tests in ten seconds. Without site
packages 164 ran with 67 skips. The full release suite was
outside the scope of this experiment.

The nine new fits and eighteen prior dependencies were verified
against the trial's hashes and a local archive with SHA-256
`23230c60f96ffe8d987524215689d0ec309dfce8377f49ea5d727d6f4954eb86`.
Independent training uses `python experiments/train_report_scope.py --device cuda`
with the prior contrast weights in a separate checkout. Existing
weight files refuse overwrite. The new readers remain optional.
