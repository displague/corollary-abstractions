# 0103. The word that never varies can still matter

**The prediction failed on new stories.** We repaired 20 of the 24
opened owner and item swaps without giving a single number on a
missing combination. The same reader completed only four of the
24 independently written pairs. It completed none of the eight
with both properties and none of the eight with conflicting figures.

[Registered comparison](../../experiments/owner_replay/SUPPORT.md) ·
[Score record](../../experiments/results/binding_support.json) ·
[Prior test](0102-missing-combinations.md)

## Where the information went

The reader kept rare words from a question if they occurred in
some of the numeric statements. It required two or more of these
words to occur together. The sparse classifier or a frozen tiny
network determined what kind of observation the question requested.

The first new story gives two owners' portrait counts and album
limits. Every numeric line mentions portraits and an album. After
removing the terms shared by all statements, the question about
Delvi has only one identifying term. The reader declines both
questions even though the owner distinguishes the statements and
the property distinguishes the amounts. Two varying identities
were common in the earlier examples. Requiring that structure
throws away ordinary cases.

## All methods

There are 48 questions. Each of three groups has eight pairs.
A pair requires both actions to be correct. For chat this includes
the property. For the reference we can score only the value,
MISSING or CONFLICT. The three group columns count pairs. Wrong
numbers are a subset of wrong actions. Times include chat setup
and replies, or a single GPU prefix for Qwen, with the first
request excluded from the median.

| Method | Right | Wrong | Wrong numbers | Abstain | Both properties | Missing | Conflict | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Default | 0 | 0 | 0 | 48 | 0 | 0 | 0 | 2.39 |
| Last observation | 3 | 41 | 39 | 4 | 0 | 0 | 0 | 2.44 |
| Sparse selector | 25 | 15 | 9 | 8 | 4 | 2 | 0 | 2.52 |
| Hybrid 11 | 16 | 4 | 1 | 28 | 3 | 0 | 0 | 3.43 |
| Hybrid 23 | 16 | 4 | 1 | 28 | 3 | 0 | 0 | 3.29 |
| Hybrid 47 | 19 | 4 | 1 | 25 | 4 | 0 | 0 | 3.36 |
| Sparse intersection | 11 | 6 | 1 | 31 | 0 | 4 | 0 | 2.47 |
| Words 11 intersection | 7 | 5 | 1 | 36 | 0 | 2 | 0 | 3.27 |
| Words 23 intersection | 7 | 8 | 1 | 33 | 0 | 3 | 0 | 3.21 |
| Words 47 intersection | 9 | 8 | 2 | 31 | 0 | 3 | 0 | 3.22 |
| Qwen2.5-1.5B | 16 | 32 | 17 | 0 | 3 | 0 | 1 | 54.76 |

All completed chat pairs passed the additional evidence check for
their supplied numbers. Missing has no single positive witness.
Words 47 got four value-only pairs but only three with the right
properties. No lexical intersection fit beat sparse intersection.
Sparse intersection beat the old selector only for missing pairs.
Only the old sparse selector completed any first-person pair (one
of six). Among third-person pairs it got five of 18. The new
sparse intersection got four of 18, consistent with the prediction
of worse first-person coverage. A group of six is too small to
estimate a population rate. No intersection method changed the 16
retention scripts. All four left many requests unanswered.

On the opened swaps, the three words intersections got 15, 14 and
12 explicit pairs with zero false numbers on the changed requests.
The prior blind control earned no pairs. Returning a generic
fallback for any disputed question remains a miss.

## Replay

With the qualified readers described in [0101](0101-inventory-properties.md),
run these separately from the project root.

```powershell
python -B -m experiments.owner_replay.binding_trial chat
python -B -m experiments.owner_replay.binding_trial reference
python -B -m unittest discover -s tests -p test_support_reader.py
```

Next, preserve terms shared by every observation and vary which
identities stay constant across stories. Compare the raw vocabulary
and an external lexical filter on a fresh population.
