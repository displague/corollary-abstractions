# 0102. What if the number belongs to someone else?

The [property study](0101-inventory-properties.md) compared
two ways to describe one person's item. Here one word changes the
person or the item. Both occur in the story, but never together in
the second request. The user needs an explicit explanation of what
is missing.

**Nobody completed a pair with an explicit missing answer.** The
[registered test](../../experiments/owner_replay/CROSSED.md) gave
each system 24 independently written stories with 24 known and
24 unknown targets. The same 12 chat methods, two agreement panels
and one strict Qwen prompt saw the same user turns. The first 12
stories ask for present quantities, the next 12 for limits.

## Outcomes

Known is a correct number with the right property. Every credited
chat number also named the exact supporting line in its basis. The
reference emits values only. False is a numeric answer to a missing
combination. Safe pairs require the known answer and no number on
the swap, and allow an abstention on the swap. They are partial
credit only. Wrong and abstained cover all 48 requests. A number
for the wrong property counts as wrong even if its magnitude
coincides. No setup was intercepted. Time is warm median ms per
complete history in chat or one full-prefix GPU call.

| Method | Known /24 | False /24 | Safe /24 | Wrong | Abstained | ms |
|---|---:|---:|---:|---:|---:|---:|
| Default | 0 | 0 | 0 | 0 | 48 | 2.30 |
| Earlier gated | 6 | 0 | 6 | 1 | 41 | 5.23 |
| Sparse | 22 | 5 | 18 | 7 | 19 | 2.50 |
| Shape 11 | 5 | 0 | 5 | 8 | 35 | 3.15 |
| Shape 23 | 6 | 0 | 6 | 5 | 37 | 3.19 |
| Shape 47 | 4 | 0 | 4 | 10 | 34 | 3.09 |
| Words 11 | 5 | 0 | 5 | 1 | 42 | 3.23 |
| Words 23 | 10 | 0 | 10 | 5 | 33 | 3.35 |
| Words 47 | 7 | 0 | 7 | 5 | 36 | 3.12 |
| Hybrid 11 | 7 | 0 | 7 | 0 | 41 | 3.32 |
| Hybrid 23 | 14 | 0 | 14 | 2 | 32 | 3.19 |
| Hybrid 47 | 12 | 0 | 12 | 0 | 36 | 3.19 |
| Words unanimous | 2 | 0 | 2 | 0 | 46 | 4.61 |
| All seven agree | 2 | 0 | 2 | 0 | 46 | 6.51 |
| Qwen2.5-1.5B | 22 | 24 | 0 | 26 | 0 | 52.45 |

[All results and breakdowns](../../experiments/results/crossed.json)
include the same checks split by requested property and changed role.
The sparse reader invented three values after an owner change and
two after an item change. All word fits made fewer such errors, as
predicted. The strict panel met the prediction with only two sourced
answers. Requiring more votes buys little when the readers share
the same blind spots. On the now-open property test, the smaller
and larger panels completed only five and four pairs respectively.

## Retention veto

Replaying the earlier 16 scripts isolated the changes to the fourth
turn of three scripts. Sparse intercepted `disputed_habit` and lost
the specific explanation that the user had ruled out the original
rate. Words 47 and hybrid 47 answered 21 in both `relay_first` and
`relay_second`. They missed the competing limit of 34 on a turn with
a second sentence. Ignoring an unparsed statement can silently
turn a disputed value into an apparently supported fact.
Neither agreement panel changed the scripts.

Keep these modules offline. Test whether all identifying words can
be supported by **one** observation and whether unparsed quantities
could change the result. A model should distinguish a known missing
combination from a question it did not understand.

## Replay

Use the same setup as the property study. The [driver](../../experiments/owner_replay/crossed.py)
checks both file hashes and opens the answer key after obtaining
the final responses.

```powershell
python -B -m experiments.owner_replay.crossed chat
python -B -m experiments.owner_replay.crossed reference
python -B -m unittest discover -s tests -p test_crossed.py
```
