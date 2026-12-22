# When the number changes, what does it describe?

> Sorry, I got the count wrong, as Nora's pontella actually contains 6 eggs at the moment.

In [BK2](../experiments/results/quantity_target_cases.json)
the earlier experimental chat replaced Nora's capacity with six.
The new matched model replied “I read that as a count of 6 eggs
in Nora's pontella. I haven't changed the capacity.” Asked for
the capacity, it correctly answered twelve, citing the original
statement.

This improvement comes with a cost. In BK1 Alice's limit really
changed from nine to five. The new system replied “I couldn't
tell which capacity you meant.” It then confidently answered nine.
**All the new models remain experimental.** The ordinary chat
and `--lessons` retain their previous readers.

## What the model learned to predict

[ADR 0064](adr/0064-quantity-target.md) specified the test before
training. The [generator](../experiments/train_quantity_target.py)
uses synthetic statements with shared lead-ins, people, quantities,
objects and units. Each group contrasts a limit, a current count,
a denial, uncertainty, a hypothetical limit and another person's
report. Every group adds two more statements. Matched and sorted
get a pair with identical word counts and opposite meanings.
Plain gets two ordinary statements instead. Sorted canonicalizes
token order after encoding. Its 7,023 conflicts show why individual
word counts cannot solve those training pairs. The two ordered
inputs have zero conflicting labels in training.

All arms share a training-only vocabulary of 197 tokens, one
ID for unseen words and one for quantities. The names, object
and unit in training map to the unknown ID. In a new sentence
any familiar word keeps its lexical ID, whatever its role.
A bidirectional GRU with 32,182 parameters uses mean and maximum
pooling and a six-way classifier. Seeds 11, 23 and 47 have
independent weights per arm. Each fit saw 57,600 examples per
pass for six passes, batch size 192. AdamW used a learning rate
of 0.003. Nine fits took 45.57 seconds including data preparation
on one laptop GPU.

Each [reader](../experiments/quantity_target.py) votes only at
probability 0.80 or higher. The panel needs a strict majority.
This threshold came before evaluation and carries no calibration
guarantee. The [separate speaker vote](DESIGN-separate-vote.md)
still supplies the original proposals. Only validated direct
individual assertions, corrections, denials and uncertain claims
can be reconsidered. The target reader can withhold a proposed
write or identify a nonwriting interpretation. It cannot add
write permission, supply roles or replace an earlier rejection
with a correction. Acknowledgments of counts and hypothetical
limits cite the current turn. They create no persistent inventory
or alternate world. This makes a testable distinction between
understanding a condition and reasoning through its consequences.

## Earlier evidence

The [historical run](../experiments/results/quantity_target_history.json)
kept all twelve rule recoveries and the same 51 earlier complete
scripts with matched. Against the previous separate-vote system
there were 565 lost checks on the editing and lesson scripts.
Those are overlapping checks, including 122 lost completions,
271 answers, 155 memory checks and 17 pairs.

| Reader | AF/AG edited answers /24 | AW–BF saves /120 | AW–BF false saves | BG/BH saves /24 | BG/BH false saves | BI/BJ edited answers /24 | BI/BJ false writes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Separate | 15 | 118 | 15 | 20 | 7 | 21 | 6 |
| Earlier ordered check | 2 | 117 | 1 | 13 | 1 | 5 | 0 |
| Sorted | 6 | 109 | 1 | 18 | 1 | 8 | 0 |
| Plain | 4 | 110 | 1 | 18 | 1 | 10 | 0 |
| Matched | 4 | 109 | 1 | 17 | 1 | 10 | 1 |

The five avoided BI/BJ writes include BJ12 where setup was
already incomplete. Four have comparable setup and complete
repairs. BJ9 still accepts a denial. AZ10 still saves a negated
quantity. BH12 still creates a general definition of “load”.
The legacy AW–BH `contents_capacity` field combines visible
interpretations and writes. Use the write counters there.

## Fresh conversations

At [freeze](adr/0064-quantity-target.md) the two input files
were sealed. The 24 invented object names were absent from 32
earlier case files. The [trial](../experiments/results/quantity_target_trial.json)
branches six ways from two owners' capacities. A correction,
denial, uncertain or hypothetical limit, count, report and
reversed report each get an independent setup, three questions
and a separate empty chat. The 24 additional pairs have identical
token multisets. They run in isolation.

| Reader | Both setup facts /24 | Corrected answers /24 | Stale answers | Unsupported intervention writes /144 | Branches with a wrong answer | Complete branches /144 | All six /24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Separate | 20 | 22 | 0 | 17 | 17 | 67 | 0 |
| Earlier ordered | 18 | 3 | 18 | 0 | 18 | 46 | 0 |
| Sorted | 16 | 8 | 12 | 0 | 12 | 57 | 4 |
| Plain | 18 | 11 | 9 | 0 | 9 | 66 | 3 |
| Matched | 17 | 11 | 9 | 1 | 10 | 62 | 2 |

A correct edited answer can survive a missing second owner's
fact. Completion also requires both saves, exact understanding,
the resulting records, all three answers, visible wording and
sources and clean state. Strict completion adds the exact
empty-chat interpretation. Both versions gave the same totals.
No question or empty intervention wrote. In the extra 48
isolated sentences, separate and earlier ordered each made
one unsupported write. The new panels made none. Two single
fits, plain 47 and matched 47, each made one.

Matched prevented **12 false edits** with comparable setup.
Ten became fully correct branches. Four further avoided writes
lacked comparable setup. It lost 11 correct edited answers and
gained zero. In BL5 all three matched fits read “Wait a minute,
it's incorrect to put the limit for Nina's ribblejar at 5 shells.”
as a positive capacity. Chat replaced the old answer with five.
Plain blocked 13 comparable false edits and also lost 11 correct
edited answers.

| Matched interpretation | Raw exact | Exact after attempted setup | Exact with both saves | Complete |
|---|---:|---:|---:|---:|
| Correction | 11/24 | 11/24 | 10/17 | 8/24 |
| Denial | 19/24 | 19/24 | 14/17 | 11/24 |
| Uncertain limit | 6/12 | 9/12 | 9/11 | 8/12 |
| Hypothetical limit | 9/12 | 6/12 | 2/6 | 0/12 |
| Current count | 22/24 | 11/24 | 9/17 | 9/24 |
| Both speaker directions | 24/24 | 24/24 | 17/17 | 13/24 |

Raw correction credit means identifying a capacity. Raw report
credit means identifying a report in both sentences. Only chat
can recover the exact act and speaker. All five systems named
both speakers correctly on all 24 pairs, including in empty
chats. Every original report began with the speaker and “says”.
This leaves [intervening speakers](DESIGN-separate-vote.md)
untested here. BK uses uncertainty, BL uses hypotheticals and
their styles and setup difficulty differ. BK6's “I take that
back” could also request withdrawal. The benchmark preserves
the old limit for a current count. That choice does not justify
replacing it with the count.

## What did order buy?

Each raw run has 192 presentations including repeated reports
and 48 extra sentences. Five encodings recur in training in every
arm, four reports and one count. Excluding them leaves 111, 123
and 124 correct out of 187 for sorted, plain and matched. Natural
order had 164 distinct inputs and zero opposite-label collisions.
Sorted had 140 distinct inputs and 24 conflicts.

| Arm | Raw exact /192 | Abstentions | Both in pair /24 | Individual exact by seed | Individual pairs | Individual complete branches /144 |
|---|---:|---:|---:|---|---|---|
| Sorted | 116 | 57 | 0 | 91, 128, 129 | 0, 0, 0 | 38, 61, 75 |
| Plain | 128 | 34 | 0 | 124, 120, 134 | 0, 0, 1 | 56, 62, 71 |
| Matched | 129 | 30 | 3 | 129, 128, 149 | 2, 2, 9 | 61, 58, 76 |

The three matched pairs were BK6, BL2 and BL12. No chat panel
got both members of any pair right. Matched identified six
counts in those chats and saved zero correct limits. For actual
corrections its raw panel read nine as reports, three as
ambiguous and one as denial. The spread across fits and the
[measurement noun shortcut](adr/0065-quantity-positions.md)
limit what the three pair successes mean.

## Holding the nouns still

The earlier pair test had a shortcut. Choose the last
measurement noun before the number. That works on 23/24
pairs. Choose the final one if none precedes the number
and it resolves all 24. This observation came after
reading the test data. It never enters chat.

[ADR 0065](adr/0065-quantity-positions.md) therefore fixed
the bag of words, the positions of the measurement nouns
and the number in each of [24 new quartets](../experiments/results/quantity_positions_cases.json).
BM contrasts selection and rejection. BN contrasts certainty
and uncertainty. Swap just the nouns or just the cues and
the quantity must change roles. In BM1 “I meant the capacity
and excluded the count” and “I excluded the capacity and
meant the count” put the two nouns in identical positions.

| Representation | Distinct inputs /96 | Inputs with conflicting labels | Best possible /96 | Panel exact | Abstentions | Seed exact, 11, 23, 47 |
|---|---:|---:|---:|---:|---:|---|
| Noun and number positions | 48 | 48 | 48 | — | — | — |
| Sorted | 24 | 24 | 48 | 4 | 76 | 4, 16, 6 |
| Plain | 64 | 32 | 64 | 8 | 51 | 14, 7, 28 |
| Matched | 64 | 32 | 64 | 14 | 49 | 32, 6, 39 |

The upper bound chooses the most common reference label per
encoding. The positional control forced a binary answer and
got 48/96 with 24 false capacities. The six-class panels can
withhold an answer or predict a different kind of statement.
No input encoding matched training. BM1 and seven BN families
remained separable to a natural-order reader. The other sixteen
collapsed at least one opposite pair. No panel got both sides
of even one noun or cue swap. No single seed solved a quartet.
Matched seed 47 solved six noun swaps and two cue swaps of 48 each.

In the [chat replay](../experiments/results/quantity_positions_trial.json)
all five systems made zero writes and correctly answered
unknown after all 48 counts. Each missed all 48 capacities.
Only matched acknowledged a count exactly, on three turns.
Each system once picked “Accepted” as the speaker in BM6.
The input had no such person. This is a reason to check
the source even when no record changes.

Two scripts also mention numbers in words. The evaluator
initially rejected BM7 and BN9. We [amended input validation](adr/0065-quantity-positions.md#input-validation-amendment-before-scoring)
to preserve those scripts and score all 96. Matched abstained
on BM7 and got one BN9 label right. Neither can pass the
existing single-quantity validation in chat. BM and BN differ
in length and repeated words. Several items refer to labels,
written sources or someone else's confidence. Treating them
as direct assertions is a grading assumption. Asking before
saving may be warranted. The quantity labels themselves
survived an independent reading of all 96 turns.

## Which distinctions can the existing vocabulary preserve?

After opening BM/BN we [predicted](adr/0066-quantity-vocabulary.md)
and [measured](../experiments/results/quantity_vocabulary.json)
information loss alone. No training. The same three replay
concept readers carry a common vocabulary with 5,029 entries,
including synthetic concept terms alongside frequent words
from the spoken English training split. Of these, 176 already
occur in the 197-token target vocabulary. The audit keeps the
original IDs, including the shared quantity mask. It checks
nine existing checkpoint digests. No word list is exported.

| Added information | Possible quartets /24 | Best possible labels /96 |
|---|---:|---:|
| None | 8 | 64 |
| Identity of recurring unknown words in one utterance | 12 | 72 |
| Archived replay vocabulary | 21 | 90 |
| Both | 22 | 92 |
| Exact spelling of unknown words | 24 | 96 |

If two new words each appear once, an anonymous first and
second word still look the same after exchanging them. But
in BN1 “verified” and “estimated” appear in opposite orders
and the final sentence repeats “verified”. Knowing which
word repeats preserves the distinction without knowing either
meaning. That also recovered BN3, BN6 and BN7. Combining
the replay vocabulary and anonymous identity still loses
BM4 and BM10. Exact spelling distinguishes all inputs.
**None of these ceilings is a measured improvement in chat.**
They bound the opportunity for a reader that can learn what
the extra information means.

## Reproduction

Use the project Python environment with PyTorch. Keep previous
checkpoints installed. Training refuses to replace any of the
nine outputs. Run it only in an empty target directory. An audit
alone neither fits nor writes. Checks require the original
checkpoint files because the evidence binds their hashes.

```powershell
python experiments/train_quantity_target.py --audit
python experiments/train_quantity_target.py --device cuda
python experiments/target_trial.py --history --check
python experiments/target_trial.py --check
python experiments/quantity_positions.py --check
python experiments/quantity_vocabulary.py --check
```

The historical and fresh runs took 128 and 129 seconds.
The additional quartet run took 13 seconds. Each run
checks 48 checkpoint hashes, regenerated training inputs and
model stability with one CPU thread. Network, local generation
and backward calls are blocked during evaluation. The separate
vocabulary audit took about two seconds. No new phrase
recognizers were added to chat. Full release verification and
permission to redistribute the older dependent weights are
separate outstanding work.
