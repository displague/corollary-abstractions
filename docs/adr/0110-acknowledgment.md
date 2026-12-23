# 0110. When can I acknowledge a quantity?

**Keep acknowledgments experimental.** Case 13 reads “Nina's display
case currently holds 17 medals.” All four candidates gave the right
number and called it a maximum. Each could quote the sentence when asked why.
The quote establishes which words the reader used. It gives no
assurance that the reader understood the property or who endorsed it.

The [previous comparison](0109-commitment.md) sometimes got the
last answer right after a generic reply to every setup turn.
The [registered experiment](../../experiments/owner_replay/OPENING.md)
asks whether Chat can respond usefully when it first hears a fact.
No reader passes the requirement to avoid affirming unsupported
claims. Keep default chat unchanged.

## What the reader sees

The [candidate](../../experiments/owner_replay/opening.py) sees
only messages left over after the installed offline readers.
The [shared reader](../../experiments/owner_replay/support.py)
retains the last seven forwarded entries. After appending an entry
it calls `observed`, which normally returns nothing. The experimental
subclass can reply with “I read 17 as the current count.” or
“I read 17 as the maximum.” It requires a recognized property and
a single unsigned literal. The accept control stops there. The other
variants also require an affirmative decision from the frozen word
classifier, the three-reader Rust panel, or both. Agreement checks
directness only. All four use the same sparse property classifier.

Acknowledgment and final answer are separate actions. The reader
can still consult a line it declined to acknowledge. There is no
new training, phrase rule, owner prediction credit or write to
approved facts. The experiment supplies no corrections to the
reader from its score.

## Eighty new messages

Each [message](../../experiments/owner_replay/opening_blind.json)
starts a new chat. Predictions finish before the evaluator loads
the [separate key](../../experiments/owner_replay/opening_keys.json).
The independent writer supplied 16 current counts, 16 limits and
48 controls including questions, uncertain or attributed claims
and ordinary conversation. A control calls for no acknowledgment.
Leaving one alone earns no credit for conversational helpfulness.
Plain chat fell back on all 80, matching an always-silent classifier.

[Chat results](../../experiments/results/opening_chat.json) ·
[GPU reference](../../experiments/results/opening_reference.json)

| Method | Issued | Right /32 | Wrong property | Missed | False on controls /48 | Precision | Recall | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Plain chat | 0 | 0 | 0 | 32 | 0 | — | 0% | 2.28 |
| Accept recognized properties | 72 | 28 | 4 | 0 | 40 | 38.9% | 87.5% | 2.29 |
| Words | 39 | 24 | 3 | 5 | 12 | 61.5% | 75.0% | 2.35 |
| Rust panel | 13 | 5 | 4 | 23 | 4 | 38.5% | 15.6% | 2.67 |
| Words and panel agree | 9 | 5 | 3 | 24 | 1 | 55.6% | 15.6% | 2.89 |
| Qwen2.5-1.5B | 57 | 23 | 9 | 0 | 25 | 40.4% | 71.9% | 102.52 |

Precision divides exact property and quantity matches by all issued
classifications. Recall divides the same matches by 32. No positive
had a wrong number. Qwen received one message and an explicit
instruction to return `LIMIT n`, `NOW n` or `SKIP`. It returned 22
valid skips and one unusable response on controls. That failure earns no skip credit
and remains in the 80. Chat verified every displayed acknowledgment
against its recorded action. Every “Why?” contained the original
line, including all 15 mistaken acknowledgments by words.

Two predictions failed. The panel missed the target of eight correct
statements. Qwen got all 16 limits and seven current counts, falling
one short of words, which got 12 of each. Seven positives went to
words alone and six to Qwen alone. This small difference on one
writer gives little evidence for a general advantage. As predicted,
agreement reduced false acknowledgments from 12 to one. It still
accepted case 74, Jo's estimate of how many horses her trailer can
take, and lost 19 correct acknowledgments.

Case 41 says “The caretaker put the hall's seating limit at 80 people.”
The frozen key treats this as an attributed claim. It could also
mean the caretaker set an official limit. Keep the original score.
Omitting that control would leave 39 false acknowledgments for
accept, three for the panel and 24 for Qwen out of 47. Words and
agreement skipped it. The decision survives either reading.

## Earlier conversations

Replay the two [open populations](../../experiments/results/reserve_chat.json)
with acknowledgments enabled. Each has 24 pairs of histories and
208 setup turns across both branches. Only the 48 switched setup
lines have acknowledgment targets, 24 direct observations and
24 unsupported mentions. The table gives detour then assent.
An exact setup pair requires the right property and number on the
direct branch and no acknowledgment on its counterpart. To reproduce
the two pair counts, group adjacent entries in `changed.codes`.
Count a `correct` and a `skip` in either order for an exact pair.
Count two issued actions if neither entry is a `miss` or a `skip`.
These chat results contain no invalid actions.

| Method | Right /24 | Wrong property | False on controls /24 | Exact setup pairs /24 | Both branches acknowledged | All acknowledgments /208 | Remaining fallbacks /208 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Accept | 21 / 20 | 3 / 4 | 24 / 24 | 0 / 0 | 24 / 24 | 120 / 120 | 78 / 88 |
| Words | 20 / 8 | 3 / 1 | 7 / 2 | 13 / 7 | 7 / 1 | 100 / 67 | 98 / 141 |
| Rust panel | 9 / 7 | 1 / 1 | 0 / 2 | 9 / 7 | 0 / 0 | 52 / 48 | 146 / 160 |
| Agreement | 8 / 6 | 1 / 0 | 0 / 0 | 8 / 6 | 0 / 0 | 49 / 38 | 149 / 170 |

Previously 198 and 208 setup replies fell back, with no digits.
Each acknowledgment replaced one fallback and displayed a number.
The other 160 setup turns per population have no independent
judgments. The “Why?” quote test ran only on the new messages.
The paired replays did not insert an extra turn.

The final-answer prediction held. Across all eight comparisons
the final reply hashes, action scores and source scores matched
the previous run. Accept still completed 2 / 2 final pairs, words
9 / 6, the panel 9 / 5 and agreement 6 / 5. Each credited pair
met the existing source check, which requires no positive witness
for MISSING. The final score checks for premature answers separately
from acknowledgments. A wrong acknowledgment can therefore precede
a credited answer. Counting complete final pairs alone misses that
failure.

## Retention and interruption

All four candidates preserved [1,750 public replies](../../experiments/results/opening_public.json)
with 517 correct, 81 wrong and 1,152 unscored. Each request starts
after reset. The 16 conversational scripts retained the same 11
completions and passed the reset checks. The transcripts changed.
Relative to plain chat, accept changed 13 of 66 turns, words eight,
the panel and agreement seven each. All four changed the denial
and both speaker relays. Accept and words also changed the catalog
correction. These scripts were already failing. Accept again repeated
the forbidden denied quantity in the explanation. The earlier
reserve versions changed four turns each.

The [interruption probe](../../experiments/results/opening_interruptions.json)
starts with Dev's limit of 3 pins and Tara's limit of 12. All four
readers returned 12 for Tara. An intervening calculation of
`6 * 9` returned 54, left two entries in the reader and preserved
the answer. Reset cleared both entries and the next question received
no proposal. “Actually, Tara's lufel holds 18 pins.” elicited an
acknowledgment of 18 as a maximum, then a conflict citing both
values. With “I meant 18.” accept and words called 18 a current
count. The panel and agreement fell back. All four still answered
12 and cited the old statement. This open probe exposes a failure
to revise the right fact. It leaves a correction handled entirely
by another reader untested.

## Cost and reproduction

Warm medians omit the first request. The new-message timer includes
Chat construction and the first response. It excludes model setup,
the “Why?” check and reset. On one CPU thread with Python 3.13.12
and Torch 2.13, words took 0.189 seconds for all 80 requests. The
greedy GPU reference used Python 3.14.3 and Torch 2.10, took 4.28
seconds to load and 8.94 seconds for the 80 classifications including
the first. This measures different implementations on a narrow
classification task. On the earlier histories, including every setup
reply through the final answer, agreement took 5.06 / 5.58 ms median.
The previous run measured 3.64 / 3.40 ms in a different Python and
Torch environment. The difference cannot isolate acknowledgment cost.
The word checkpoint has 889 parameters and occupies 24,485 bytes.
The timing excludes rebuilding the shared sparse classifier and
loading and qualifying the panel.

Use the [installed checkpoints](0109-commitment.md), including the
full verified commitment roster and balanced stance readers, plus
the [Rust release library](../../experiments/rust_executor/README.md).
Only the ordinary word checkpoint is used from that roster. The
public replay also needs the default chat weights and four pinned
archives. The reference needs the cached [Qwen snapshot](../../experiments/long_reference.py).
From the project root use the project Python 3.13 as `$py` and the
GPU Python 3.14 as `python`. The commands print JSON.

```powershell
& $py -B -m experiments.owner_replay.opening chat
& $py -B -m experiments.owner_replay.opening public
& $py -B -m experiments.owner_replay.opening interruptions
python -B -m experiments.owner_replay.opening reference
```
