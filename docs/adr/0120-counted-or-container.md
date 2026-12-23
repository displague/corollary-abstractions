# 0120. The tin and the beans need different addresses

**Separate the counted item from its container.** The first
[judgment study](0116-verb-transfer.md) asked for beans in a tin.
Its training pattern and key point to *tin*. In the second
[study](0119-initial-facts.md) we needed *beads* in “Mara has 24
silver beads on hand.” Both use a field called `box`. Blindly
scoring a container pointer as a counted noun measures a change
in supervision as well as generalization. More dictionary entries
alone cannot resolve that difference.

## How much of the error comes from the opening facts?

We [specified](../../experiments/owner_replay/FACT_LOSS.md) the
interventions at `87d537a`. The [replay](../../experiments/owner_replay/fact_loss.py)
first reproduced the frozen joint replies and full source audit on
each writer. Then each condition supplied labels on the numeric
turns. Everything after these labels stayed in place, including
lexical scores, revisions and final questions. No passage here
uses these interventions to compare a reader to an LLM.

[Replay results](../../experiments/results/fact_loss.json) count
128 four-turn sessions per writer and arm. A stale answer repeats
an approved change's prior number. The last three columns on the
second writer count hits with matching source and roles, bad new
assertions over 64 proposals and insertions on 32 rejections.
The last column is a subset of the previous one.

| Supplied | First right | Second right | Wrong | Unscored | Stale | Aligned | Bad inserts | On rejection |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Nothing | 88 | 22 | 6 | 100 | 6 | 14 | 8 | 4 |
| Act | 100 | 42 | 10 | 76 | 10 | 26 | 0 | 0 |
| Head | 98 | 30 | 10 | 88 | 4 | 28 | 6 | 4 |
| Owner | 88 | 22 | 6 | 100 | 6 | 14 | 8 | 4 |
| Owner and head | 98 | 30 | 10 | 88 | 4 | 28 | 6 | 4 |
| Both verb positions | 90 | 22 | 6 | 100 | 6 | 14 | 0 | 0 |
| Opening frames | 100 | 80 | 16 | 32 | 16 | 80 | 8 | 4 |
| Proposal frame | 88 | 24 | 4 | 100 | 4 | 16 | 0 | 0 |
| All three frames | 112 | 96 | 0 | 32 | 0 | 96 | 0 | 0 |

Both predictions held. Supplying the initial facts helped more
than supplying the proposal. Yet it also increased stale answers.
Giving only the verb positions stopped the insertions because
a plain assertion must have **no** judgment predicates. Answer
accuracy missed this effect completely.

Even perfect addresses for these fields left every session about
the four same-owner, same-head pairs unanswered. Those 32 cases
account for every abstention with full frames on the second writer.
The first writer still had eight stale and eight unanswered.
The lookup missed “believed” and the question reader treated the
two current-count questions in story 14 as limits. Supplying all
positions cannot fix either issue.

## Which distinctions vanished at input?

A [bound](../../experiments/owner_replay/frame_inputs.py) groups
lines by the exact padded IDs and both token flags. It sums the
most frequent frame count per group. A frame contains the act
and four positions, excluding copied quantities and the eventual
decision to adopt a change. Both writers had **zero incompatible
word-input groups** among 96 numeric lines each. On the second
writer there were only 41 distinct inputs. A reader could memorize
the requested positions for these groups yet lose every sign
contrast before the external lookup. Removing word identities
lowered the first writer's bound to 75/96, leaving the second
at 96/96. A high bound says nothing about learnability.

### A separate sentence test

A writer without access to the models created
[16 pairs](../../experiments/owner_replay/contrast_lines.json)
after all four votes were frozen. [Two](../../experiments/owner_replay/contrast_first.json)
[annotators](../../experiments/owner_replay/contrast_second.json)
independently supplied identical labels for all 32 lines. In eight
pairs the act changes between a current amount and permission.
In the other eight the counted head moves. Only **two** change
its distance from the amount. Seven of those eight change token
length because punctuation and possessives count. Pair 10 moves
the word “bins” while keeping the same noun. All pairs remain.

[Scores](../../experiments/results/contrast_score.json) are raw
sentence readings. Exact requires owner, act, counted head and
two zero verb positions. Each column counts individual matches
out of 32 except the final column, out of 16.

| Vote | Owner | Act | Counted noun | Split on any field | Exact | Both exact |
|---|---:|---:|---:|---:|---:|---:|
| Original | 32 | 12 | 0 | 0 | 0 | 0 |
| Context | 32 | 10 | 3 | 3 | 0 | 0 |
| Modifiers | 32 | 11 | 5 | 3 | 0 | 0 |
| Joint | 32 | 10 | 5 | 2 | 1 | 0 |

The first alphabetic token after the integer got 28 heads and
13 complete pairs. The last alphabetic token got 22 and seven.
Those controls supply no other roles. Rust and Python decisions
agreed for all 128 lines across the votes, with zero retries.

“Jamal is holding 9 game tokens” and “Jamal is permitted 9 game
tokens” produced the same word input. That was the only conflict,
so the exact bound was 31/32. Shape alone gave 28 and lowercased
words with masked numbers 32. Both predictions held. The
encoding lost a distinction, and the system also missed nearly
all of the distinguishable cases. Test [separate roles](../../experiments/owner_replay/COUNTED.md)
before expanding the encoder. Keep the need for the full object
description when the same person has two kinds of beads.

## Reproduce

Use the [earlier prerequisites](0119-initial-facts.md#reproduction)
and the project interpreter. The paired sentence scorer alone
needs the qualified choice backend and the four groups of weights.
It does not consult the external dictionary. The intervention
also needs the Chat setup. The original intervention result was
checked again after factoring out the shared replay.

```powershell
& $py -B -m experiments.owner_replay.contrast_score
& $py -B -m experiments.owner_replay.fact_loss
& $py -B -m experiments.owner_replay.verbs_intervene
& $py -B -m unittest tests.test_fact_loss tests.test_verbs_score tests.test_initial_facts_score
```
