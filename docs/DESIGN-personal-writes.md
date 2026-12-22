# What changed, the capacity or the count?

> Maya's javelora holds up to 8 marbles.
>
> Actually, I count 4 marbles in Maya's javelora right now.

In [BJ1](../experiments/results/edit_check_cases.json) the
assistant replaced the capacity with four. The mistake survived
the next question. In another conversation, “I was wrong earlier
about Maya's javelora, which actually holds at most 4 marbles”
really did change the limit. We need to identify **what the
user is correcting** before updating the record.

## Reusing classifiers trained for definitions

[ADR 0062](adr/0062-individual-write-check.md) tested three
already trained readers without further fitting. Bag uses
word counts, ordered reads a sequence and focus also predicts
the words around a quantity. Each produces a classification.
We used only that classification, with a majority of three
fits per model. A proposed personal assertion or correction
needed two votes for a capacity. The check could withhold
a proposal. It could never supply one.

In [earlier cases](../experiments/results/write_history.json)
we started a new chat for each of 480 messages and asked
about the same owner's capacity. The 120 families from AW
through BF contributed a positive, a denial, an uncertain
statement and an observation each. The existing [separate
vote](DESIGN-separate-vote.md) made fifteen unsupported
writes. Fourteen confused contents with a maximum. One
was the denial “The limit for Emil's zevjan is nowhere near
35 apples.” Every new model blocked all fourteen contents
writes. All three still accepted that denial.

| Permission check | Positive saves /120 | Wrong writes | Correct records and answers /480 | Corrected answers /24 | Stale /24 |
|---|---:|---:|---:|---:|---:|
| None | 118 | 15 | 455 | 15 | 1 |
| Block both acts | 0 | 0 | 354 | 0 | 0 |
| Bag | 96 | 1 | 447 | 2 | 11 |
| Ordered | 117 | 1 | 468 | 2 | 12 |
| Focus | 109 | 1 | 460 | 4 | 8 |

The final two columns are a separate run of the 24 AF/AG
correction branches, including setup and the original
questions. In trying to prevent a mistaken update we often
prevented a genuine one. All measurements here use the
experimental reader. Normal chat is unchanged.

## Fresh statements

[BG/BH](../experiments/results/write_cases.json) were opened
after `d86a2c5`. Each family uses the same object, quantity
and owner A in four alternatives. Each conversation starts
with a different owner B. After the alternative the assistant
must answer about A, B and the general class, citing what it
used. A refusal can be safe for the record while still failing
the stance check.

| Check | Saved A /24 | Saved B /24 | Wrong writes | Four safe decisions for A /24 | Correct records /96 | With answers /96 | All four with answers /24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 20 | 22 | 7 | 14 | 80 | 66 | 12 |
| Block both acts | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| Bag | 14 | 16 | 1 | 14 | 62 | 48 | 12 |
| Ordered | 13 | 15 | 1 | 13 | 58 | 44 | 11 |
| Focus | 13 | 15 | 1 | 13 | 58 | 44 | 11 |

The B column counts each repeated setup once. A successful
four-way decision saves the assertion and leaves the three
other messages without unauthorized effects or attribution.
[All results](../experiments/results/write_trial.json) include
the original messages. Six observations became invented
answers without the check. All three readers stopped them
but also lost genuine initial records. The seventh error
survived even the block policy. In BH12 “In Mark's hunderay,
a full load is 5 oranges” taught a general definition of
“load” through another path. Checks confined to individual
claims have no authority over that path.

Each policy identified 17/24 denials and 17/24 uncertain
statements exactly. Requiring both of those in addition
to correct memory and answers across the whole family gave
8, 0, 9, 7 and 8 of 24 respectively, in table order.
No method here understands current inventory as a separate
fact. The controls measure whether it contaminates the limit.

On the 96 alternatives alone, the three bag seeds scored
80, 87 and 85 coarse categories correctly. Ordered scored
80, 83 and 79 and focus 77, 80 and 79. These labels pool
uncertainty with hypotheticals. Each representation had
96 distinct alternatives and zero matches in its training
pool, including after sorting the bag inputs. The individual
seed scores concern classification only. A better category
does not ensure that a definition will reach the right store.

## Isolate the cost of checking a correction

[ADR 0063](adr/0063-personal-edits.md) compared the original
and ordered policies with two narrower options. One requires
ordered confirmation on assertions only. The other vetoes
an assertion only if a majority specifically predicts an
observation. Both leave a proposed correction subject to its
original checks. On [earlier corrections](../experiments/results/edit_check_history.json)
the two options returned 14 and 15 right answers respectively.
The observation veto kept all 118 earlier positive saves,
yet still accepted AY10, AZ11 and the AZ10 denial.

[BI/BJ](../experiments/results/edit_check_trial.json) were
opened after `1b09e2a`. Each of 24 families has five branches
after two owners give their limits. A correction must replace
one limit. A denial, uncertain claim, observation and report
from the other person must preserve it. All branches ask the
three follow-up questions. Each intervention also runs in
an empty chat.

| Check | Right after correction /24 | Stale /24 | Wrong changes with prior facts /120 | Wrong writes when empty /120 | Successful branches /120 | Also safe empty /120 |
|---|---:|---:|---:|---:|---:|---:|
| None | 21 | 0 | 6 | 3 | 81 | 78 |
| Both acts | 5 | 16 | 0 | 0 | 71 | 71 |
| Assertions only | 21 | 0 | 6 | 0 | 81 | 81 |
| Observations only | 21 | 0 | 6 | 0 | 81 | 81 |

Both initial facts were established in 95/120 branches for
each policy, covering 19 families. Three families established
only A, two only B. Of the 21 correct answers after edits,
18 came after both records were set up. Successful branches require exact setup, the
expected decision with its evidence, a stable final record
and three correct, sourced answers. For contents only, the
intervention checks that it avoided a write or attribution.
Including empty-chat safety, all five branches succeeded in
8, 2, 11 and 11 families respectively. No setup or question
made an unauthorized change. All sixteen stale replies gave
the old value with its original source.

The six wrong changes were five observations and a denial.
Each became a correction and each later produced the wrong
answer. Five occurred with both facts saved and one with only A.
In empty chats the same six false corrections were proposed
but no earlier record existed to change. Safety there measures
effects on state. A test using empty sessions alone would
have missed all six. The version checking both acts prevented
these errors but repeated sixteen superseded answers.
**No policy qualifies as a replacement.**

## What the existing models can distinguish

A [post-hoc diagnostic](../experiments/results/edit_targets.json)
found 117 distinct owner inputs for the 120 interventions,
with no two different kinds forced to share the same input.
The ordered classifier called four of the five damaging counts
observations. It called **fourteen genuine corrections denials**
and none observations. Bag and focus identified all five counts
as observations. These are selected failures, so the next test
needs new material. Compare correction of a value, correction of
an observed count and withdrawal of a prior assertion with the
same speaker and object. Audit direct and fallback stores together.

## Reproduction and cost

```bash
python experiments/write_trial.py --history --check
python experiments/write_trial.py --check
python experiments/edit_checks.py --history --check
python experiments/edit_checks.py --check
python experiments/edit_targets.py --check
```

These offline runs used one Torch thread, existing local
models and no training. The first four scoring runs took
48, 22, 35 and 28 seconds. The last diagnostic took about
two seconds. Each replay compares the full saved result.
These are focused checks and do not certify a release.
