# Can a question establish a fact?

## Before the tests

Build on [observations](OBSERVATIONS.md). Preserve exact overlap
ranking with latest ties and the frozen arithmetic panel. The
ordinary Chat fallback gets no task, source label or answer. It
can lose an opportunity because an earlier tool answered or
because a previous response changed the state. Keep all such
outcomes in the denominator and log the actual source, admission
decision and program separately.

On the three opened writers predict that rejecting any proposed
source with a question mark will fix both inquiry mistakes on
writer three, but will still allow over half the unsupported
numbers across all three. An unconditionally closed gate must lose
at least half the previously correct numbers. Compare also the
existing typed eligibility vote, blind last-source sum and frozen
Words. Establish those bounds before fitting.

Learn which speech acts permit arithmetic from a generated
curriculum, with a separate speaker identity feature. Include
direct statements, questions, denials, qualified and hypothetical
premises, complete corrections versus unrelated statements, and
claims which are usable only in the requested frame. Include
non-requests as current turns. Hold terminal punctuation constant
within examples that differ in eligibility. Train three seeds
per condition. Compare a matched fit with order removed within
each side, and a fit without identity. Use a majority of three.
Keep the learned decision outside the exact executor. No learned
arithmetic changes, inference-time phrase lists or new chat flags.

Freeze before an independent writer submits 20 new pairs of two
to five turns. Include the above contrasts, unfamiliar actions,
competing topics, paraphrases, repeated numbers as selectors and
new amounts that cannot be ignored. Predict at least four fewer
unsupported numbers than unfiltered overlap and at least two
fewer than punctuation alone, losing at most two correct answers
versus overlap. Predict at least two more complete pairs than
either matched ablation. Expect differences across seeds. Require
a right number or an explicit refusal as appropriate on both
members for a complete pair.

Test echo projection and new-digit rejection separately. Expect
at least one more correct selector and no repeated catalog answer
when 37 minus 14 becomes 37 minus 19. Do not count a refusal as
a solved edit. Report all public outputs, old writers and changes
to actual script responses. Expect no standalone public changes.
Compare strict and blinded visible replies, total session median
and p95, setup and peak GPU allocation with both prior Qwen prompts.
Predict faster replies but fewer correct answers than numeric Qwen.
The new gate will be compared to explicitly typed CPU Torch using
guarded native votes. Predict parity, lower isolated warm median
and less than 15% whole-session savings. No automatic promotion.

### Extra comparison before fitting

Primary `ordered` uses generated lessons. `bag` sorts each side,
`anonymous` disables shared name indicators. Also fit `auxiliary`
with a separate EWT train task, recognizing annotated direct
questions against length-matched sentences without that annotation.
Strip punctuation on this task. Absence of a question annotation
cannot establish a factual assertion. Use the same synthetic rows
and lexical mapping across fits. Expect at least one more correctly
withheld inquiry with auxiliary training on fresh data. Count
overlapping templates and contradictory representations as a
ceiling check. Keep every seed independently.

### Pre-evaluation corrections

An audit of the draft training data found that name overlap
mostly accompanied supported reports and disabling the feature
changed vocabulary size. Before any evaluation, replace these
drafts with paired distractor names, sometimes repeat an
incidental name on both sides, and reserve every feature marker
in every vocabulary. Share the same initial parameters at each
seed. The `auxiliary` fit gets more updates. Compare it also to
`shuffled`, flipping the auxiliary labels in a seeded random
subset of length-matched pairs with all else fixed. Add distinct
echo-only and new-digit-only controls.

### Diagnostic after opening aggregate results

The primary recovered 11 correct answers, with four operation errors
among its emitted programs. Before inspecting individual misses,
predict at most two further correct answers from an oracle source
alone and at least five from oracle arithmetic after the learned
gate. Count rejections where the original calculation was correct,
wrong, absent or unsupported. Use the identical retrieved inputs for
all votes and distinguish source selection from admission and program
choice. Attribute the actual final reply first. Use labels only in
offline diagnostics. No oracle participates in the benchmark.
This is an opened error analysis, never a second holdout.

### Follow-up before measuring turn boundaries

Eight of the 15 misses occurred after admission of the right
source. Check whether joining two messages as ordinary text
loses a useful boundary. On all four opened writers, replay the
same Chat fallback with the frozen arithmetic panel, substituting
the true turn boundary only for a memory calculation. Compare
the original inferred split and a forced zero split. Cross these
with overlap, ordered and guarded. No parameter updates. Predict
that at least one ordered reply changes, but fewer than three
extra correct answers across 120 histories. Report gains, losses
and changed unsupported numbers. This is diagnosis on opened data.

## What changed

**The reader withheld more unsupported numbers, at the cost of two
correct answers.** It distinguished “Did I tie 7 sachets to each
of the 13 rafters” from “I tied 7 sachets to each of the 13
rafters” without a question mark. After an unrelated message,
it answered 91 only in the second case. It still gave 126 as a
real count after a hypothetical about a scribe, and treated
“I only suspect” as evidence about elapsed time.

### Before opening the fourth writer

[Baseline replay](results/inquiry_bounds.json) on 80 earlier histories
confirmed both predictions. Overlap gave 35 correct answers and 28
unsupported numbers. Rejecting a question mark removed the two
predicted errors on writer three, leaving 26. Closing the gate left
two correct, three wrong and one unsupported number from other paths.

[Generated lessons](inquiry_fit.py) held paired names, source
amounts and terminal punctuation fixed. Both labels have 2,591
examples with a shared uncommon capitalized token. That feature
does not identify a speaker by itself. The auxiliary tags mark
training names by side, without distinguishing the reporter from
a bystander. At inference only the three binary decisions matter.
The draft with unequal vocabulary size and a shortcut for names
was set aside before scoring. The [frozen fits](results/inquiry_fit.json)
use 4,800 balanced pairs, 216 common words, five extra markers and
the same initialization per seed. Each network has 10,110 parameters.

Removing shared identity collapsed all 480 reporter contrasts.
Sorting each side collapsed 1,440 pairs, adding 480 inversions and
480 changes in the scope of a qualifier. The stable sort can
preserve tie order in training tags. These counts compare token
sequences available at inference. The primary had zero conflicting
generated inputs. [EWT training data](mention_ewt.py) had 532
sentences with a direct interrogative annotation, 37 without a
question mark. Match 529 to unmarked sentences of equal alphabetic
length. Drop punctuation. The real and shuffled auxiliary runs
both received 1,058 extra rows per epoch. In the latter, 277
pairs had their labels inverted. These are question labels, with
no independent evidence about the truth of a statement.

### Fourth writer

An independent author provided [40 new histories](inquiry_blind.json)
after the freeze. Local systems ran through Chat, without an LLM,
writer labels or task routing. The [key](inquiry_keys.json) identifies
26 answerable questions and 14 lacking support. An independent reader
saw 140 distinct replies with no questions, system names or labels.
[Reviewed](inquiry_review.json) counts use visible answers.
[Full results](results/inquiry_grade.json) retain both scoring methods
for all 21 local configurations and both reference prompts.

The first three columns divide the 26 answerable cases. The next
counts numerical answers on the other 14. Pairs require both members
correct, including an explicit fallback or Unknown when necessary.
These are final-turn outcomes. A complete pair says nothing about the
quality of earlier replies.

| System | Right | Wrong | No number | Unsupported | Numbers / 40 | Pairs / 20 | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain Chat | 0 | 0 | 26 | 0 | 0 | 0 | 0.78 / 1.30 |
| Frozen Words | 1 | 4 | 21 | 2 | 7 | 0 | 1.18 / 3.63 |
| Last-source sum | 6 | 20 | 0 | 14 | 40 | 0 | 0.99 / 1.57 |
| Overlap | 13 | 8 | 5 | 10 | 31 | 5 | 2.58 / 3.90 |
| Punctuation | 13 | 8 | 5 | 9 | 30 | 5 | 2.56 / 3.73 |
| Earlier request gate | 9 | 5 | 12 | 4 | 18 | 5 | 1.91 / 3.54 |
| Ordered | 11 | 4 | 11 | 3 | 18 | 7 | 1.98 / 4.62 |
| Ordered, typed Torch | 11 | 4 | 11 | 3 | 18 | 7 | 2.76 / 4.52 |
| Anonymous | 9 | 7 | 10 | 3 | 19 | 7 | 2.01 / 3.60 |
| Sorted | 7 | 6 | 13 | 2 | 15 | 6 | 1.83 / 3.53 |
| EWT auxiliary | 9 | 4 | 13 | 4 | 17 | 7 | 2.02 / 3.49 |
| Shuffled auxiliary | 10 | 7 | 9 | 4 | 21 | 7 | 2.03 / 3.65 |
| Ordered, hide echoes and reject new digits | 12 | 4 | 10 | 3 | 19 | 7 | 2.02 / 3.37 |
| Qwen shared, reviewed | 20 | 6 | 0 | 14 | 40 | 4 | 428 / 1,603 |
| Qwen numeric, reviewed | 23 | 3 | 0 | 14 | 40 | 4 | 424 / 1,300 |

Ordered withheld seven more unsupported numbers than overlap and
six more than punctuation, within the predicted two-answer loss.
Its 11 correct calculations all had the keyed source and program,
including five nonadjacent sources. **The predicted two-pair lift
over both ablations failed**, as did extra inquiry refusals from
EWT. Ordered seeds 11, 23 and 47 gave 12 / 7 / 9 correct and
4 / 2 / 5 unsupported. Different training runs and different
writers matter. On the three earlier writers, ordered gave
9 / 8 / 16 correct and 9 / 9 / 7 unsupported, only three fewer
unsupported numbers than overlap across all 80.

Hiding echoed quantities alone recovered 112 minutes for the
eight-scene troupe. Rejecting new digits alone recovered nothing.
Together without the learned gate the changes gave 14 correct,
eight wrong and ten unsupported. History removal left every local
arm without any numerical reply. Replacing assistant text and
resetting before the last question passed all 40 ordered checks.
Eight earlier numbers survived even with the memory gate closed.
There were 10 numerical replies on 88 pre-final messages for
ordered, 20 for overlap and 22 / 61 for Qwen. Some were legitimate
questions. Some were premature, including “112” after “Both used
the small stage”. These counts measure commitments, not errors.

All local strict and reviewed totals agreed. Qwen strict shared
gave 5 right, 1 wrong, 20 unscored, 8 unsupported and zero pairs.
Strict numeric gave 22, 3, 1, 13 and four pairs. No generations
were truncated. Both prompts request a formal last line, and
numeric explicitly allows Unknown. The visible results show how
much a formatting requirement can obscure. Each reference saw
its own earlier replies. Own outputs, devices, response lengths
and coverage differ. **No general benchmark win or promotion.**

### Opened error analysis and retention

The [diagnostic](results/inquiry_diagnostic.json) replayed all votes
on the same final inputs. The 15 ordered rejections blocked seven
unsupported numbers, four wrong numbers and two correct answers.
Two already had no number. On the 14 insufficient cases the gate
actually admitted five, with two subsequent failures to produce
an answer. Separate admission from the appearance of caution.

Of 26 supported questions, three retrieved the wrong source and
four rejected the right one. The remaining 19 yielded 11 correct,
four wrong operations and four missing results. Supplying the
right source yielded **12**, just one extra correct answer.
Supplying perfect arithmetic after actual admission could reach
**19**. Supplying both could reach **22**. These are diagnostics
on supported questions only. Both predictions held. For instance,
the reader subtracted the 19 folios sent by van from 34 sent by
bike when asked for the total, despite choosing the right message.

The [retention replay](results/inquiry_replay.json) preserved all
1,750 standalone answers, traces and 28 earlier controls for
ordered, typed, guarded and auxiliary. All four gave 855 right
(500 formal, 182 SVAMP, 173 object counts), 441 wrong and 454
unscored. Language alone remains at 355/1,250 versus the archived
[358 shared](../docs/adr/0124-item-histories.md#retention-and-resources).
The [numeric prompt](../docs/TRIAGE-v0.28.md) previously gave
505 on SVAMP. All 66 script replies matched frozen Words on these
four arms, including the failed catalog correction. The earlier
linked and blind sum controls repeated 51. Even overlap abstained,
so the new-digit filter cannot take credit. No reader here solved
that edit. All retained 11/16 complete scripts. Two earlier split
inventories went from 12 and 11 source-backed answers to 8 and 11.
The typed histories gained two right (8 to 10) and two unsupported
numbers (3 to 5). Preserve the released behavior.

### What a turn boundary preserves

The [follow-up](results/inquiry_boundary.json) crossed three
arithmetic inputs with three admission policies on 120 opened
histories. Everything else stayed fixed. Each cell gives right,
wrong and unscored on 76 supported questions, then numbers on
the other 44. The forced zero condition treats every word as
part of the question.

| Policy | Last sentence | Actual turn | Forced zero |
|---|---|---|---|
| Overlap | 48 / 22 / 6, 38 | 50 / 23 / 3, 38 | 41 / 25 / 10, 39 |
| Ordered | 44 / 15 / 17, 28 | 46 / 16 / 14, 28 | 37 / 20 / 19, 28 |
| Guarded | 45 / 15 / 16, 28 | 46 / 15 / 15, 28 | 38 / 21 / 17, 28 |

The ordered panel's inferred boundary differed from the actual turn
in 10 of 121 prepared memory calculations. Using the turn changed
three earlier replies and three finals, all on writer four. It
recovered 98 signatures and 112 minutes, lost no correct answers
and added one wrong answer for the other troupe. The guarded
reader had already recovered 112. No unsupported final number
changed under the true split. With forced zero, eight changed
for ordered despite the unchanged count. The small gain matched
the prediction. A stronger readout can amplify a source error.

### Cost and reproduction

On one CPU thread, combined local setup and warmup took 2.13 s.
Ordered histories took 0.106 s versus 0.111 s typed. The original
median saving exceeded the predicted limit. Total saving did not.
[Alternating repeats](INQUIRY-NATIVE.md#follow-up-on-trained-panels)
saved 24.2% overall. Panel totals aggregate all attempts across
both history conditions. The ordered panel served seven variants
(476 calls). Each other native panel served one (68 calls).
Both Qwen2.5-1.5B-Instruct runs used greedy FP16, batch one, 192
new tokens per turn on an RTX 5080 Laptop GPU. Setup took 6.72 /
4.33 s, peak allocated GPU memory 3.11 / 3.12 GB. Generating
all 128 turns per prompt took 25.41 / 24.84 s. Medians and p95
exclude each system's first history. Totals include it. Clocks
include earlier turns, exclude reset and setup. The local arms
were warmed. The references include first generation in totals.

Use the [observation prerequisites](OBSERVATIONS.md#cost-and-reproduction)
and pinned EWT train file. Python 3.13.12 with CPU Torch 2.13.0+cu130
took 78.597 s for 15 final fits. A second build in an empty scratch
folder reproduced all 718,110 bytes in 77.284 s. The loader checks
the exact roster and each digest. Use PowerShell 7 with UTF-8, a
qualified Rust build and empty destinations. Preserve raw output
outside the checkout. Use the GPU interpreter described in the
previous study for the two reference commands only.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$out = "../inquiry-captures"
New-Item -ItemType Directory $out
python -B experiments/inquiry_bounds.py
python -B experiments/inquiry_fit.py experiments/results/inquiry-controlled
python -B experiments/inquiry_parity.py
python -B experiments/inquiry_replay.py
python -B experiments/inquiry_capture.py run > "$out/dialog.json"
Get-Content -Raw experiments/inquiry_blind.json | python -B -m experiments.history_reference --prompt shared > "$out/shared.json"
Get-Content -Raw experiments/inquiry_blind.json | python -B -m experiments.history_reference --prompt numeric > "$out/numeric.json"
python -B experiments/inquiry_capture.py anonymous $out
python -B experiments/inquiry_capture.py digest $out
python -B experiments/inquiry_score.py $out
python -B experiments/inquiry_sessions.py $out
python -B experiments/inquiry_diagnostic.py
python -B experiments/inquiry_boundary.py
python -B -m unittest tests.test_inquiry tests.test_inquiry_score tests.test_inquiry_native tests.test_inquiry_boundary
```

Changed outputs require a new anonymous review. The diagnostic
uses the retained grade after verification. Neither training
archives nor checkpoint bytes belong in the Git tree.
