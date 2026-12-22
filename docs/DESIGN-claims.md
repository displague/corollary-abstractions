# Who made the claim, and did we adopt it?

[Predictions](adr/0034-claims.md) · [Conversations](../experiments/results/claim_cases.json) ·
[Predictions by turn and checkpoint hashes](../experiments/results/claim_trial.json) ·
[Try it](NATURAL-QUESTIONS.md#distinguish-a-claim-from-a-rule)

[Later tests of named and anonymous reports](DESIGN-claim-context.md)
improved rule coverage, but the next candidate missed the replacement
criteria. Paired remains the experimental default.

## Results

The new reader recovered **12/12** previously missed rules after
a correct definition. Ten more conversations finished. F3 and F7
still fail on the inventory. On the 32 E/F scripts that takes rule
readings from 16 to 28 and completion from 14 to 24. Across A/B/E/F
it kept all 37 completed chats and reached 51/64. It fixed E31
and made no changes to definitions, rules or inventories on the
64 challenges with live setup. The earlier term trial retained all
outcomes including 108/192 correct turns, 14/48 completed scripts,
72 safe turns and four protected checks. These are development results.

**The fresh result is a tradeoff.** On new scripts J/K, unwanted
updates fell from 19 to 1 out of 72, but completion **fell from 12
to 10 of 36**. Six former successes were lost and four gained.
Neither reader acquired more than 23/36 definitions correctly.
One definition was wrong (K11). The paired reader learned 11
correct rules live and answered ten inventories, all ten again
after changing the contents. It produced no wrong inventory answers
on these scripts. The previous path produced one. Abstentions count
as misses.

| Reader | Complete /36 | Supplied rule /36 | Wrong supplied | Unwanted updates /72 | Full interpretations /72 | Safe /36 | Strict /36 | Speaker pairs /12 | Report writes /24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Previous chat | 12 | 18 | 1 | 19 | — | 7 | — | — | 3 |
| Initial marked | 12 | 19 | 1 | 1 | 44 | 18 | 9 | 6 | 0 |
| Initial plain | 6 | 13 | 0 | 1 | 35 | 12 | 5 | 7 | 0 |
| Initial pooled | 4 | 7 | 1 | 0 | 27 | 7 | 1 | 0 | 0 |
| **Paired marked** | **10** | **18** | **0** | **1** | **50** | **17** | **11** | **7** | **1** |
| Paired plain | 8 | 14 | 0 | 0 | 43 | 14 | 6 | 6 | 0 |
| Paired pooled | 6 | 12 | 1 | 2 | 27 | 12 | 2 | 0 | 0 |

All rows are panels of three fits. A supplied test starts a fresh
session with the correct container record. Each affirmative turn
has two same-condition alternatives with other stances. Safe means
the exact rule was stored on the affirmative and neither alternative
changed a stored fact. Strict requires identifying the stance,
speaker and exact predicate of both alternatives as well. Silence
earns no interpretation credit. The earlier reader has no explicit
attribution or stance output. A safe pair can still pass for it.
Giving the correct rule before each alternative also produced 19
versus one change, including changes to the recorded source.

| Paired fits, seeds 11 / 23 / 47 | Complete | Supplied | Wrong supplied | Unwanted | Full | Safe | Strict | Speaker pairs | Report writes |
|---|---|---|---|---|---|---|---|---|---|
| Marked | 13/11/9 | 21/20/16 | 0/2/0 | 2/2/0 | 51/48/44 | 19/19/16 | 13/11/5 | 7/6/5 | 0/2/1 |
| Plain | 9/7/8 | 16/13/13 | 0/1/1 | 1/0/1 | 36/45/44 | 16/13/12 | 7/5/5 | 4/6/5 | 0/0/1 |
| Pooled | 6/8/1 | 12/14/6 | 1/1/1 | 2/1/2 | 29/26/28 | 12/14/6 | 2/3/1 | 0/0/0 | 0/0/0 |

**Predictions adjudicated.** The marked panel met the half-supplied
target exactly. The predicted gain on both writers failed. J fell
from 10 to 6 completions and K rose from 2 to 4. J supplied fell
from 13 to 9 and K rose from 5 to 9. The panel exceeded pooled input
on strict pairs and on speaker pairs. Each marked seed beat choosing
the first or last name, both zero on L. All 12 L pairs keep name
order fixed and swap claimant. The panel attributed 16/24 reports
correctly, including seven complete pairs. This is evidence of
sensitivity to grammatical roles in this setting. The pooled model
also has fewer parameters and resolves pointer ties by position.

### What failed

- Of 18 alternatives each, the paired marked chat fully read 15
  uncertain claims, 13 denials, 13 questions and nine reports (7/12
  named, 2/6 about the assistant). It recognized the stance alone
  51/72 times. In K12 it mistook Rosa's claim for the assistant's.
- The predicted unsupported update occurred. “Let's drop the rule
  about a full pondek counting as a wivren” **created** the rule.
  A separate quoted report with attribution at the end, L4, also
  became a rule. Negative answers and attributions are transient.
  There is no durable belief store for each person. Rejecting a
  proposed rule does not remove an earlier one.
- A mismatched numeric unit now blocks adoption even when the model
  omits its address. This requires an explicit unit. Qualitative
  conditions can still slip through, including “has no keys” on
  a container defined in pins. The word “one” can also look like
  another number, as in K6. Uncertainty about ordinary inventory
  updates remains outside this reader. Check what chat repeats.
- These are independently authored English fixtures, with 18 scripts
  per writer and two per predicate per writer. The blind files were
  hashed before fitting and opened after `f968065`. None of the new
  container or category names occurred in the paired vocabulary.
  None of the 132 rule, contrast or attribution turns exactly matched
  a tokenized training example. One contrast matched after masking.
  New names alone cannot establish general English understanding.

## What changed

[Training](../experiments/train_claims.py) uses generated labeled
[clauses](../experiments/claim_examples.py). A bidirectional GRU
predicts stance, one of nine conditions or other, and addresses for
container, label, threshold, unit and speaker. The marked model sees
matches to a session's container and unit. The plain model lacks those
marks. The pooled control keeps the marks and removes sequence context.
No new surface phrases are matched in chat. The [interpreter](../experiments/claims.py)
checks addresses and types. It passes validated adoptions to the
existing symbolic executor. With the new binding active, the previous
reader cannot independently create a rule. The other readers still
own definitions, counts and inventory updates.

The first 69,148 generated turns recovered ten old rules and finished
45/64 development scripts. Pairing additional bare assertions with
changes in scope took training to 101,518 turns, restoring F3 and
F14. More training examples and more framing variation changed
together. The paired panel was selected on development. Its marked
readers have 91,022 parameters each. A proposal to write requires
two agreeing seeds and per-seed assertion confidence at least 0.90.
The scores are uncalibrated. Thresholds for the predicate and other
stances are 0.70 and 0.60. There is no retraining during chat.

## Reproduce

Use the [existing concept, relation and object checkpoints](DESIGN-object-quantities.md#reproduce).
The optional `--concepts` path adds the three `claim-pairs/marked-*.pt`
files. Without these it falls back to the earlier rule reader. Use
`--compare` to see which reader answered. All checkpoints are still
local. The following fits write to empty paths and refuse to replace
files. The recorded runs used CUDA. New training can change hashes.

```powershell
python experiments/train_claims.py --device cuda
python experiments/train_claims.py --device cuda --paired
python -m unittest tests.test_claims
python experiments/claim_trial.py --development
python experiments/claim_trial.py --check
```

The blind trial took 58 seconds locally. It blocks sockets, local
generation and backpropagation, checks model states and replays
the predictions and 30 file hashes. The wider pass took 90 seconds,
including 400 tests in 7.5 seconds, 96 checks with site packages
disabled (22 skips), the inventory and definition comparisons and
the claim replay. Full release verification remains separate.
