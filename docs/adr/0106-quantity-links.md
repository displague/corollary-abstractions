# 0106. Which mention belongs to the question?

**Keep all twelve controls and reject the replacement.** Explicit
links helped the tiny readers on the public data. They did little
for new language. Under the same strict prompt the reference
solved 30/80 on the independently written requests and 285/1,000
on SVAMP. No linked seed beat it on either task. A [different
prompt](0091-requested-program.md) previously gave the reference
505 on SVAMP.

[Predictions](../../experiments/ROLE-LINKS.md) ·
[Fits](../../experiments/results/role_training.json) ·
[Reader scores](../../experiments/results/role_trial.json) ·
[Reference](../../experiments/results/role_reference.json) ·
[Full chat](../../experiments/results/role_session.json)

## What the reader sees

Train on 3,600 [prior requests](../../experiments/question_worlds.py),
four usable GSM8K terminal examples and 3,600 requests from
[18 further families](../../experiments/role_worlds.py). In 600
scenes the second subtraction names the same two operands in
reverse. In 600 requests the subject of a needed observation is
absent. The four labels per new scene are distinct. Inspecting
only the statement allows at most one exact program per four.
The [screen](../../experiments/role_data.py) found no exact or
half-Jaccard trigram matches against the preserved public and
independent sets, including the 101 held terminal chains.

The [reader](../../experiments/role_reader.py) receives masked
literal positions. An exact spelling can connect a phrase near a
number to the context of that word elsewhere, even outside the
vocabulary. Nearby occurrences weigh more. Shared words are
discounted. The network selects the operator and both addresses
jointly, or proposes MISSING. Python checks integer execution.
All four arms share 23,573 parameters, a fixed training schedule
and three initializations. The zero arm keeps lexical overlap
flags. The shuffled control permutes recipients, sometimes leaving
a link in place. The context arm still knows length and mention
positions. All arms use the same imperfect last-sentence boundary.

## Performance by seed

Order within a cell is 11, 23 and 47. A missing action is correct
only on an explicit missing target. An invalid execution earns
nothing. No sign or divisibility filter chose another answer.
SVAMP is open development data. The 40 new pairs were created and
keyed by independent agents before fitting. The older 24 pairs are
an additional diagnostic. Qwen2.5-1.5B-Instruct received one
request at a time and the same signed-integer instructions throughout
the new and public panels.

| Method | SVAMP /1,000 | Groups /117 | Public direction /63 | New /80 | Pairs /40 | New direction /16 | Older direction /24 |
|---|---|---|---|---|---|---|---|
| Context | 118, 81, 76 | 0, 0, 1 | 0, 0, 0 | 10, 10, 14 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Zero | 76, 82, 103 | 0, 0, 0 | 0, 0, 0 | 4, 9, 12 | 0, 1, 2 | 0, 0, 0 | 0, 0, 0 |
| Shuffled | 106, 102, 58 | 2, 3, 0 | 3, 3, 0 | 7, 16, 11 | 0, 3, 1 | 0, 0, 0 | 1, 0, 0 |
| Linked | 114, 132, 119 | 7, 3, 5 | 8, 2, 5 | 15, 21, 18 | 1, 3, 3 | 0, 0, 1 | 0, 1, 4 |
| Qwen | 285 | 9 | 5 | 30 | 4 | 0 | [3](0098-question-order.md) |

| Unrouted method | Exact public programs /755 | Wrong numbers /1,000 | MISSING /1,000 | No result /1,000 | Unsupported numbers /8 |
|---|---|---|---|---|---|
| Linked 11 | 109 | 591 | 268 | 27 | 6 |
| Linked 23 | 129 | 628 | 125 | 115 | 5 |
| Linked 47 | 112 | 682 | 116 | 83 | 5 |
| Qwen | unavailable | 677 | 0 | 38 | 6 |

The expected reversal advantage over both controls held for the
public and earlier signed groups, and failed on new reversals.
All three missed the five-pair forecast. Contrary to prediction,
all three beat zero and shuffled on total public answers. The
wrong-number prediction on missing requests held in every seed.
No comparison established a useful general reader.

Public single-question linked medians ranged from 0.596 to 0.600 ms
on CPU, versus 77.901 ms on GPU. The full reference took 127.619 s,
447.8 ms per correct public answer. The pinned logs include first
and p95 times, unanswered questions and elapsed cost per success.
These are local observations with concurrent release work. Training
took about three minutes for 12 independent files (1,286,904 bytes).
Per-fit times exclude input preparation. Repeating all 12 evaluations
reproduced every untimed score and output digest.

## When all three agree in chat

The same unanimous proposal ran through the ordinary Chat interface
on all four public tasks. It saw no task name. Two formal tasks
remained at 250/250 each and counting stayed at zero. SVAMP rose
from 17 to 27, with 17 gains, seven losses and 78 wrong numbers on
previously unscored cases. The overall result went from 517 correct,
81 wrong and 1,152 unscored to 527, 151 and 1,072 respectively.
These numeric tasks count the 61 explicit MISSING replies as
unscored. Five script transcripts changed. Four previously passing
scripts failed, including the two-rider history and schedule edits.

The median declined from 8.19 to 2.30 ms and p95 rose from 9.01 to
11.09 ms, with the underlying Python readers on both sides. This
is not the comparison against [qualified native chat](0089-native-quantity.md).
Replacing the generic fallback alone would still add 78 wrong
numbers for 17 gains. Agreement cannot justify the change.

## Repeat

Use the previous [training inputs](0091-requested-program.md),
the four public archives, prior default weights and the pinned local
GPU model for the separate reference. Training requires new paths.
The frozen reader directory is `experiments/results/role-readers`.
Rebuild it with an external report path to retain the original
timing ledger. Verification checks each refit against the committed
digests before evaluation.

```powershell
python -B experiments/fit_roles.py experiments/results/role-readers ../fit-receipt.json
python -B experiments/role_trial.py --verify
python -B experiments/role_trial.py
python -B experiments/role_score.py reference
python -B experiments/role_session.py
python -B -m unittest discover -s tests -p "test_role*.py"
```
