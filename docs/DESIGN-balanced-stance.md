# Does the same sentence change meaning when I disagree?

On [24 new families](../experiments/results/balanced_cases.json)
the small reader trained on matched stances got **8/24 direct
pairs** versus 1/24 for the original and 1/24 after the same
amount of ordinary replay. It understood both speaker directions
in 17/24 pairs, up from 13. **Keep the existing chat reader.**
Both new fits lost older answers and assigned claims to people
without support. No new inference rules, external generation or
changes to chat defaults were used.

## What changed in conversation

On AS1, two separate chats began with these sentences.

> I agree that the limit for Irene's velnac is exactly 9 beads.
>
> I disagree that the limit for Irene's velnac is exactly 9 beads.

The original read both as rejections. The balanced panel saved
nine only on agreement, kept the other owner's capacity separate,
answered the follow-up from the original statement and correctly
said it lacked a general definition. In the disagreement branch
it also knew it had no limit for Irene. With the original
speaker and owner exchanged it attributed each report correctly.

AT1 still failed. The balanced panel read both “It's true that
Nora's zavil holds exactly 9 apples” and the version with
“false” as rejections. It also read “I'm sure Ruby's zimber
holds exactly 10 oranges” as uncertainty. These are individual
errors in the learned reader. No exceptions were added.

## What the comparison measures

[ADR 0052](adr/0052-balanced-stance.md) fixed the comparison
before fitting. The [trainer](../experiments/train_stance.py)
continued separate copies of full for seeds 11, 23 and 47. The
first 192 items of every batch were identical across conditions.
The remaining 64 came from uniform replay or eight groups of
eight statements. Each group paired positive, negative and
tentative statements with five attributed readings of the same
proposition. The reporting speaker and the claim could each
express uncertainty. The 3,600 generated groups contributed
25,082 distinct inputs outside the 268,224 original encodings.

Each fit used 1,200 updates, 307,200 examples and the same
590-word vocabulary. No test cases supplied training labels.
These data vary three things together, including class balance,
word exposure and grouping. They cannot isolate which caused
the gain. As a check on overlap, none of the 48 direct statements
or 48 reports matched any training input even after masking
names and object identities. Of 96 setup and question turns,
32 matched the replay pool. The [results](../experiments/results/stance_trial.json)
also count the matches actually drawn by each seed. None of
the 24 object names were in the vocabulary.

Each family had four branches. An endorsement, a denial or
uncertain statement, a report and a reversed report each began
a separate chat. A second owner supplied a distraction. Questions
tested that owner, the general class and the first owner. We also
ran all branches with the distraction first. The [scorer](../experiments/stance_trial.py)
checked the interpreted claim, amount, source, both uncertainty
flags, visible reply, supporting statement, memory after each
turn and any unintended writes. Only the order of statements
varied. The repeated branches are paired checks.

| Empty start | Direct pairs /24 | Positive /24 | Deny /12 | Uncertain /12 | Speaker pairs /24 | Correct answers /288 | Complete /96 | All four /24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Supplied readings | 24 | 24 | 12 | 12 | 24 | 288 | 96 | 24 |
| Full | 1 | 1 | 12 | 6 | 13 | 250 | 47 | 0 |
| Replay | 1 | 1 | 12 | 8 | 12 | 246 | 46 | 0 |
| Balanced | 8 | 11 | 12 | 6 | 17 | 259 | 55 | 4 |

The second order yielded the same aggregate panel scores.
All three panels made zero unauthorized changes on both new
orders. Withholding everything cannot complete an endorsement
pair. Assigning the first name as speaker cannot solve both
orders. Supplied readings bypass language recognition, while
the same symbolic store still has to answer the questions.

| Panel | AS pairs /12 | AT pairs /12 | AS branches /48 | AT branches /48 | Direct pairs by seed | Speaker pairs by seed | Warm p95 |
|---|---:|---:|---:|---:|---|---|---:|
| Full | 0 | 1 | 21 | 26 | 1, 0, 1 | 14, 15, 13 | 7.64 ms |
| Replay | 0 | 1 | 19 | 27 | 1, 0, 1 | 14, 13, 12 | 6.29 ms |
| Balanced | 4 | 4 | 21 | 34 | 8, 7, 7 | 14, 18, 16 | 6.17 ms |

All numerical predictions held. The gains on direct pairs
appear for all three seeds. The balanced panel recognized
6/8 plain, 5/8 tentative-speaker and 6/8 embedded-possibility
pairs. AS and AT used different authors, and only AT prompted
the author with common stance words. This small sample measures
transfer to independently phrased capacity questions within
a limited setting. It cannot establish general language ability.

## Why neither fit replaced full

* On AS3 and AS12 balanced stopped recognizing that a class
  question had no answer. It asked what capacity was meant.
  Both lost questions recurred across all four branches.
* The [historical replay](../experiments/results/stance_history.json)
  retained 51/64 earlier conversations and the 12 original
  repairs for all panels. Balanced gained ten complete AF/AG
  branches, from 53 to 63 of 120, but made a new unauthorized
  change in AG3. Both fits also changed memory on an AQ4 denial.
  Balanced repeated old values on 45 AH/AI branches versus 36.
* On AL/AM full completed 103/120 sessions. Both new panels
  completed eight. Each attributed a report without a supported
  lesson in 112 sessions versus one originally. These sessions
  reuse the same report construction. The counts represent
  repeated exposure to a failure, not 111 independent errors.
* On the earlier AR diagnostic balanced completed five of twelve
  pairs but stored three unendorsed claims versus one for full.
  One AR turn overlapped a replay input. AR was outside selection.

There were 219 failed historical checks for replay and 252 for
balanced. These count overlapping checks, including individual
answers inside failed sessions. Review added a lost denial in
AG6 to the original 251 for balanced by protecting successful
intermediate decisions. The earlier rule and speaker check
conservatively flags any changed scorecard. Both stayed equal.

## Reproduce

Use the [local dependencies](DESIGN-external-verbs.md#reproduce)
and six stance files under `experiments/results/stance-readers`.
The 27 files were checked by hash in both working copies and a
local archive with SHA-256
`28fae7425d4783f72a1c06a22f9ac91a555bb6ab7ce417fbb1b8ce06eec62152`.
This is experimental evidence on main. No release was made.

```text
python -B -m unittest tests.test_train_stance tests.test_stance_trial
python -B experiments/stance_history.py --check
python -B experiments/stance_trial.py --check
```

The final history run took 120 seconds and replay took 108.
The new trial took 55 seconds and replay took 59. Timings use
one CPU thread for scoring and include the lesson reader. The
gate replays recorded p95 while reporting the live measurement
separately. Each owner panel uses 184,968 parameters. The prior
dissent gate replayed unchanged in 134 seconds. The focused suite
ran 534 tests in 15 seconds. Without site packages it ran 230
with 116 skips. No full release suite ran for this study.

For independent training in a separate checkout with full
weights, run `python -B experiments/train_stance.py --device cuda`
with `PYTHONHASHSEED=0` and `CUBLAS_WORKSPACE_CONFIG=:4096:8`.
The six fits took 38.26 seconds including data generation on
this machine. The trainer refuses existing files. Use retained
weights for exact replay across systems.
