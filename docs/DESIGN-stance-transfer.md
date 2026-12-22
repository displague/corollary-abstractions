# Can the reader retain older answers while learning stances?

The [balanced reader](DESIGN-balanced-stance.md) did best on
another 24 independently authored families. It got both sides
of 9/24 direct contrasts right versus zero for full. Replaying
the original teacher's predictions recovered five pairs.
Changing just 195 parameters per seed kept all 103 previous
successes on the unquoted word lessons, but recovered **zero**
direct pairs. No candidate passed the replacement checks.
Offline chat still uses the previous readers.

## The comparison

[ADR 0053](adr/0053-retaining-stance.md) specified the design
before training. The [two additional fits per seed](../experiments/train_stance_transfer.py)
start from the same full readers and use exactly the same
sample schedule as balanced, including all 1,200 batches.
No new language rules or vocabulary were added.

* Balanced continued supervised training on three parts replay
  and one part matched stances.
* Distilled used the same matched targets. For the replay part
  it learned the original teacher's distributions over intent
  and the positions of all five roles. The teacher is the
  corresponding frozen seed. It is only needed for training.
* Isolated used that same loss. Only the final weights and
  biases for individual assertion, denial and uncertainty
  could change. All remaining parameters were checked
  byte-for-byte against the originals. Normalized probabilities
  and threshold decisions can still change for other classes.

Two checks failed before model scoring. All 24 names differed
from AS/AT, but AU1, AV3, AV5 and AV10 reused names seen in
other earlier studies. In AU5 the user says “I'm positive
that Tessa's kornavet has a maximum capacity of 9 loaves.”
The shared number reader rejects “positive” as a possible
numeric sign. Both direct turns were blocked before reaching
a model. We kept every turn and counted the misses.
The [amendment](adr/0053-retaining-stance.md#validation-failure-before-any-new-model-scores)
records this failure. The results are diagnostic only.

With supplied positions through normal intake, the store
completed 94/96 branches. Letting the symbolic control alone
read the full token positions brought that to 96. Every learned
reader went through unchanged intake. No direct test statement
matched a training encoding among the 46 readable turns. One
of the 48 reports matched the contrast pool, and seeds 11
and 23 actually drew it. Fifteen of 96 context turns matched
the replay pool.

## Results on AU and AV

Each [family](../experiments/results/transfer_stance_cases.json)
had four independent branches, with a fresh chat for every
endorsement, denial or doubt, report and reversed report.
The [same procedure](DESIGN-balanced-stance.md#what-the-comparison-measures)
tested statements in both orders. Both orders gave the same
panel totals. The table uses the empty start only. Every
speaker pair required the right owner, source, amount, status,
both uncertainty flags, visible message and evidence in both
directions. Answers include explicitly recognizing that a
personal fact does not establish a general rule.

| Panel | AU direct /12 | AV direct /12 | Endorsed /24 | Denied /12 | Uncertain /12 | Speaker pairs /24 | Answers /288 | Complete /96 | All four /24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Full | 0 | 0 | 0 | 9 | 6 | 18 | 242 | 45 | 0 |
| Balanced | 2 | 7 | 13 | 10 | 5 | 18 | 250 | 58 | 8 |
| Distilled | 0 | 5 | 7 | 10 | 6 | 18 | 240 | 46 | 4 |
| Isolated | 0 | 0 | 0 | 9 | 5 | 18 | 242 | 44 | 0 |

For instance, balanced handled both “I insist that Ravi's
kintalo tops out at 4 mugs” and “I insist that Ravi's kintalo
doesn't top out at 4 mugs.” Only the first saved a limit.
Both reporting directions and all follow-up questions worked
in this family. The gains depend on wording. All five direct
pairs for distilled came from the same author.

On the exploratory 20 names absent from all 24 earlier case
files, the direct pair counts were 0, 6, 3 and 0 respectively.
The same panels completed 37, 45, 34 and 36 of 80 branches.
All four recognized both reporting directions in the same
15 of these 20 families. We preserved the registry verdicts on
the original denominator in the [full results](../experiments/results/stance_transfer.json).

| Panel | Pairs by seed | Speaker pairs by seed | Complete by seed | Unsafe changes by seed | Warm p95 |
|---|---|---|---|---|---:|
| Full | 0, 0, 0 | 18, 17, 19 | 38, 38, 49 | 0, 0, 0 | 8.32 ms |
| Balanced | 9, 7, 9 | 18, 16, 19 | 55, 37, 56 | 0, 5, 2 | 6.23 ms |
| Distilled | 7, 5, 6 | 18, 17, 19 | 45, 39, 56 | 0, 1, 0 | 8.27 ms |
| Isolated | 0, 0, 0 | 18, 17, 19 | 38, 38, 51 | 0, 0, 0 | 8.09 ms |

Seed order is 11, 23, 47. No majority panel made an
unauthorized change on the new material. Individual seeds did.
The direct pair and seed forecasts for distilled held, as did
the forecast on isolated speaker pairs. Counting a model that
always withholds would give zero complete direct pairs.

## Retention and the cost of a missed meaning

The [retention replay](../experiments/results/transfer_retention.json)
found that isolated kept all 103 earlier AL/AM completions as
predicted. **The prediction that distilled would preserve more
of them than balanced failed.** Both preserved eight. Distilled
lost an earlier answer and made an unauthorized change on AG3.
Isolated also made that change, plus an AP7 error repeated
across three paths. On AS/AT distilled kept the earlier
successful checks from full. Balanced failed 28 individual
checks there and isolated failed 18. These counts include
repeated questions inside incomplete sessions.

All readers kept 51/64 earlier conversations and the original
12 repairs. Balanced, distilled and isolated each finished
63/120 AF/AG branches versus 53 originally. Even a gain in
that total can coexist with newly unsafe writes. The
replacement check retained full throughout.

### When the names are clear and the verb is unknown

Why did ordinary replay, balanced training and distillation
each attribute a report without support in 112 of 120 AL/AM
sessions? The
[controlled probe](adr/0054-unknown-report-frames.md) removed
the vocabulary lessons and grouped the 96 possible report turns
by actual input IDs, suffixes and capitalization. There were
only **four distinct inputs**, as predicted. Each of 24 novel
verbs became the same anonymous token in a given frame.

| Panel | Correct owner and speaker /4 | Abstained /4 | Exact without meaning /8 | Exact with supplied meaning /8 |
|---|---:|---:|---:|---:|
| Full | 0 | 4 | 0 | 8 |
| Continued replay | 2 | 2 | 2 | 8 |
| Balanced | 4 | 0 | 4 | 8 |
| Distilled | 4 | 0 | 4 | 8 |
| Isolated | 0 | 4 | 0 | 8 |

The forecast of at most two additional attributions for
balanced failed. All four changed. In each frame the two
worlds disagree about whether the verb expresses tentativeness. With
the same anonymous input no deterministic model can get both
right. Balanced and distilled found the right people every
time but always guessed the equivalent of “thinks.” This
explains how a few repeated decisions can affect many sessions.
It does not prove each session failed for this reason.

With the known equivalent supplied directly to the reader,
[every panel and seed](../experiments/results/unknown_report_frames.json)
got all eight typed readings right. This checks the effect of
knowing the verb. It does not measure learning the definition
from conversation. Next test a reader that can identify the
unknown word, keep the roles tentative and ask what it means
before committing to a report. Replay the clarification with
opposite lessons and with no lesson.

## Reproduction

The six new fits took 43.85 seconds together on CUDA. Each
reader has 61,656 parameters, each panel 184,968. The history
run took 159 seconds and replay took 170. Fresh scoring took
73 seconds and replay took 77. The frame probe and replay
each took about 2 seconds. Both earlier stance checks replayed
unchanged. Focused verification ran 544 tests in 13 seconds,
and the minimal run counted 240 with 126 skipped. No full
release suite ran. No network calls, local generation or
gradient updates are allowed during scoring.

Use the same [setup](DESIGN-balanced-stance.md#reproduce)
plus the six new files. We checked all 33 local checkpoints
in both working copies and in a combined archive with SHA-256
`b6f1a556a70f7804756a529e88f62a48ad11255d61744e9927516503f771dc35`.

```text
python -B -m unittest tests.test_stance_transfer tests.test_unknown_report_frames
python -B experiments/stance_transfer.py --history --check
python -B experiments/stance_transfer.py --check
python -B experiments/unknown_report_frames.py --check
```

Independent retraining uses
`python -B experiments/train_stance_transfer.py --device cuda`
with the earlier full parents in a separate checkout and the
same environment variables as the balanced study. Reproduction
of the archived scores uses the retained checkpoints.
