# 0104. Keeping the item that every statement mentions

**Keep constant terms in the comparison. Do not deploy the reader.**
When two people both store portraits, the item still matters to the
question. [Removing common terms](0103-shared-words.md) erased it.
Keeping those terms took the sparse reader from 4 to 13 complete
pairs on the opened set and from 6 to 12 with another writer.
That reader still made 18 wrong decisions on the latter 48 questions.

[Predictions](../../experiments/owner_replay/REPEAT.md) ·
[Original evidence](../../experiments/results/binding_support.json) ·
[Replication](../../experiments/results/repeat_support.json) ·
[Diagnostic](../../experiments/results/noun_probe.json)

## A different writer

An independent agent wrote 24 histories and a second agent verified
the labels before scoring. The first and last groups each include
four stories with a constant person or item and four where both vary.
Each group includes two first-person stories. The middle group omits
one person-item combination. No additional training or phrase rules.
The same strict Qwen2.5-1.5B prompt allows both MISSING and CONFLICT.
A pair requires both independent continuations to be right. Chat
must also state the correct property. The reference only supplies
an action or number. Wrong numbers are included in wrong actions.

| Method | Right | Wrong | Wrong numbers | Abstain | Both /8 | Missing /8 | Conflict /8 | Pairs /24 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Default | 0 | 0 | 0 | 48 | 0 | 0 | 0 | 0 | 2.32 |
| Blind | 5 | 37 | 37 | 6 | 0 | 0 | 0 | 0 | 2.52 |
| Earlier sparse selector | 23 | 16 | 14 | 9 | 6 | 1 | 0 | 7 | 2.58 |
| Sparse, varying terms | 17 | 9 | 2 | 22 | 2 | 4 | 0 | 6 | 2.52 |
| Sparse, all shared terms | 30 | 18 | 7 | 0 | 5 | 4 | 3 | 12 | 2.44 |
| Remove suggested verbs with no noun entry | 26 | 21 | 6 | 1 | 3 | 3 | 3 | 9 | 2.49 |
| Remove all suggested verbs | 20 | 15 | 4 | 13 | 2 | 3 | 1 | 6 | 2.54 |
| Words 11, varying | 14 | 8 | 3 | 26 | 1 | 3 | 0 | 4 | 3.24 |
| Words 23, varying | 14 | 8 | 2 | 26 | 2 | 2 | 0 | 4 | 3.16 |
| Words 47, varying | 13 | 8 | 2 | 27 | 1 | 3 | 0 | 4 | 3.18 |
| Words 11, all | 19 | 18 | 5 | 11 | 1 | 3 | 2 | 6 | 3.14 |
| Words 23, all | 26 | 16 | 6 | 6 | 6 | 2 | 2 | 10 | 3.17 |
| Words 47, all | 19 | 18 | 9 | 11 | 2 | 3 | 1 | 6 | 3.26 |
| Qwen2.5-1.5B | 15 | 33 | 15 | 0 | 1 | 0 | 0 | 1 | 75.16 |

A less stringent check compares values alone. Words 11 and 23 with
varying terms rise to five pairs each and words 11 with all terms
to eight. All other value pair counts match the table. A stronger
check requires the right literal source for a number and both
sources for a conflict. Each dictionary arm loses one pair on this
check. Other chat counts hold. The GPU reference was asked for a
value or action alone, so source accuracy is unavailable. Timings
cover the full CPU chat history or one GPU prefix, excluding
loading and the first request.

The directional prediction held in all three seeds. Sparse with
all shared terms completed 3/6 first-person pairs and 3/8 conflict
pairs. On the older swaps it kept 20/24 with no false quantities.
Its four changed retention scripts veto promotion. In both relay
orders, a clarification replaced a generic fallback, which may be
useful. But a denial also became a conflicting assertion and a
specific explanation about a disputed reading rate disappeared.
An accurate source address alone cannot tell us whether the speaker
endorses the number.

## When external evidence removes useful meaning

The pinned Open English WordNet 2025 index took 774 ms to build
locally, excluded from the table. The [lookup](../../experiments/owner_replay/support_repeat.py)
found 35,273 potential verb forms and 47,639 noun forms. The
conservative filter removed four correct responses and gained none.
It failed the error-rate prediction. The destructive control lost
11 and gained one, as expected for ambiguous vocabulary.

The existing verb index adds regular third-person inflections.
Explicit noun forms alone omit plural spellings. Consequently
`pencils` could look like a verb with no noun interpretation.
After opening the results we [tested](../../experiments/owner_replay/noun_probe.py)
the same inflection expansion on nouns. The extra pass took 343 ms.
It found corresponding singular entries for all 13 discarded types,
recovered four correct answers and lost none. The resulting response
hash is identical to the unfiltered reader. This diagnoses a lookup
error and gives no evidence for adding that cost to ordinary chat.

## Reproduce

Use the previous [local setup](0101-inventory-properties.md)
and the pinned WordNet archive. No network lookup occurs.

```powershell
python -B -m experiments.owner_replay.support_repeat chat
python -B -m experiments.owner_replay.support_repeat reference
python -B -m experiments.owner_replay.noun_probe
python -B -m unittest discover -s tests -p test_support_repeat.py
```
