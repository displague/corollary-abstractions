# Who heard the report?

## Registered before training or opening new cases

The [previous comparison](0076-linked-claims.md) mistook a
listener for the source. Exchanging names did not change the
error. Test the direction of communication with three people
in one message. Keep the owner in a separate sentence. Require
the same ordering of two names with both transmission directions.
Also exchange the names in both versions. “Mia told Sue this”
and “Mia heard this from Sue” require opposite answers.

Use the linked three-seed attention panel with the speaker
handoff as reference. Keep the same training budget, external
English table, frozen encoder, thresholds, role addresses,
registry and fallback. Replace the report and endorsement
of 1,200 linked groups with counterparts mentioning both
people. Balance sentence position and which person supplied
the information. No grammar rules at inference. Save the
three new fits separately and compare encoded training keys.
Refuse conflicting targets. Replay the earlier CA and CB
comparison in both arms and the historical rule and edit
checks for the candidate. Freeze the weights and evaluation
before opening the two new sets.

Each anonymous author supplies twelve new families. The
qualification comes first for one author, last for the other.
Require a correct report, exact named source, owner, object,
unit and amount, unchanged memory and correct follow-up
answers about all three people. Repeat with three known
capacities. Report original families where all four readings
work, also separate seed, vote and chat results. A reader
choosing a fixed name or one end of the reporting clause
cannot solve any complete family. Test whether counts,
lengths or word order alone still make this easy. The task
always involves a report. These cases cannot measure how
often a report should be proposed in ordinary chat.

Expect the previous panel to solve at most two families,
the new one at least four out of 24 in empty chat and at
least two with prior records. Expect at least one loss
on the previous panels. No candidate with lost replies,
new writes or wrong attribution qualifies for replacement.
Do not use new case results to select a checkpoint.

## Before opening the new cases

The [historical check](../../experiments/results/direction_history.json)
records 93 checkpoint digests. The three new fits took 29 seconds
with CUDA including generation and reload. There were 51,948
distinct encoded inputs among 57,600 rows and zero conflicting
targets. All 55,200 unselected rows were unchanged. Each of
the four source-position and sentence-position combinations
had 300 training reports. Counts, thresholds, parameter budget
and three seeds match the previous comparison.

On CA and CB combined the candidate still got 10/96, gaining
one on CA and losing one on CB. Empty saves rose from 71 to
72/120. Ten were new. Known saves rose from five to seven,
three new. Five previously correct direct answers were lost.
Both panels kept 20/24 corrected answers. One older edit
conversation stopped passing completely. The longer check
on the candidate retained 51 completions and the 12 original
repairs, with 582 differences from the historical development
reference. Reject replacement before opening new cases.

**Additional shortcut prediction.** During training review,
the word before the second named candidate identified the
source on all 1,200 new training reports. Fit a frequency
table only to those training examples. Supply both candidate
names at evaluation, choose the more frequent source position
for this word and use the first person on ties or missing
words. Predict the table will choose the right person in
all four variants for at least twelve families. This measures
only source choice with supplied names. The direct training
counterparts always contain “I” and “and”, unlike the reports.
These cues can make the decision to report artificially easy.

Raw SHA-256 seals before combining the independent inputs

- A `887b830881feb982d9796144303e4bb0eab294c5fe4900020287210f44a3cb54`
- B `f5fd58d99b612787b866dfe63842b4fc79351b22f83a1279c2822e609948139a`

## Blind results

The [24 new object names](../../experiments/results/direction_cases.json)
did not appear in 41 earlier case files. All 96 messages parsed.
Neither training pool contained an exact encoded test input. No
within-family representation forced conflicting role addresses.
These [offline results](../../experiments/results/direction_trial.json)
include every variant and the three follow-up answers. The
three people have distinct earlier capacities in the known test.

| Panel | Vote /48 | Full empty /48 | First /24 | Second /24 | All four /12 | False writes /48 | Wrong source /48 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A linked | 7 | 7 | 7 | 0 | 0 | 14 | 5 |
| A direction | 25 | 27 | 16 | 11 | 5 | 8 | 0 |
| B linked | 7 | 7 | 5 | 2 | 0 | 7 | 10 |
| B direction | 23 | 23 | 12 | 11 | 4 | 6 | 1 |

The reported vote requires the correct act and all addresses
before the fallback. Full scores require exact replies and
unchanged records. All nine successful families passed with
prior records too, up from zero. Wrong sources with prior
records fell from 16 to one and writes from three to zero.
No earlier full success was lost here, but three new empty
writes each lost a previously correct refusal. The prior
development comparison against linked also flagged 12
differences including a new write in AG11. These findings
confirm the direction predictions and the earlier losses.

Individual raw family counts for seeds 11, 23 and 47 were
0/0/1 on each panel for linked, then 3/4/3 on A and 3/4/4
on B. The new majority reader completed eight whole families.
The ninth came from the composite. In A5 it credited Owen
for “Owen called Victor to report the following” and Victor
for “On the phone with Owen, Victor reported the following.”
Both answers left the capacity of Ruby's zelvorn unknown.
The raw panel failed on both versions with the source second.

### A counterexample to the grammar interpretation

The training-only neighbor table got 88/96 source choices
and 20/24 complete families given the two candidate names.
All twelve B families passed that control. In A the source
was first in the shorter variant ten times, with two ties.
B had four shorter, one longer and seven ties. An independent
reviewer who saw the cases but no scores found an even
stronger shortcut. We checked it on the opened cases.

**Post hoc, 24/24.** Given both names, an unordered scan of
the words between them for “from”, “by” or a comma picks the
second person on a hit and the first otherwise. Without the
comma this selects the source in 20 families. This is an
evaluation diagnostic, absent from chat. It requires the
candidate names, does not locate the owner or measurement,
and says nothing about endorsement or the follow-up answers.
The test cannot establish grammatical understanding from
source choice. In empty chat the previous and new systems
actually named the right person on 16 and 50 of 96 turns.

The two independent authors also differ in object prefixes
and placement. In B the benchmark treats an attribution
after the measurement as withholding endorsement. A relay
identifies the immediate speaker. A5 can describe an intent
to report. B12 may state only an upper bound, and “room for”
could mean free space in A10 and B7. Keep these limitations.

**Decision.** Retain the separate weights for study. Next
make source and recipient reversals with identical words and
punctuation between names. Cross those roles with endorsement,
doubt and direct correction. Break the shortcut before any
further fit. No promotion. With matching local dependencies,
history replay took about 104 seconds and fresh replay about
34 seconds on one CPU thread.

```powershell
python experiments/direction_training.py --device cuda
python experiments/direction_trial.py --history --check
python experiments/direction_trial.py --check
```

## Matched role reversal registered after the blind evaluation

Keep the 24 opened measurements, sentence positions, names
and same four variants. With no training, replace only the
attribution. Use “The following was said by Owen and heard
by Victor.” and “The following was heard by Owen and said
by Victor.” For reports after the measurement, begin with
“This was”. Keep role order in the scoring code. Check that
all four word inventories agree, name locations agree for
each assignment, the two known shortcuts both get exactly
half the sources, and that the encoded alternatives remain
distinct where different pointers are required. Recompute
both systems and memory conditions. A language model could
solve this by recognizing which name comes after “said by”.
This is an intervention on opened examples.

Predict at most two complete families for the direction
panel, zero for linked, at least one unsupported write by
each, and zero conflicting input families. Even a perfect
result would establish only this one contrast.

### The role reversal broke every family

Both models scored zero complete families on the [matched
replay](../../experiments/results/direction_matched.json).
All three seeds in both arms also got zero complete families.
Both shortcut controls picked the second person, correctly
on 48 of 96 trials. Each pair had the same words, punctuation,
name addresses and prepositions. The encoded inputs supported
different answers in all cases. No test input appeared in
either training pool.

| Empty records /96 | Correct source first /48 | Correct source second /48 | Wrong speaker | False write |
|---|---:|---:|---:|---:|
| Linked | 0 | 0 | 22 | 24 |
| Direction | 2 | 27 | 30 | 0 |

The first two columns require a complete conversation. The
prediction that both would write incorrectly failed. The
other predictions held. With prior records neither panel
wrote and the complete and wrong-source counts were unchanged.
Twenty-eight wrong attributions by the new candidate were
new in each setup.

Of 48 comparisons holding name order fixed, the new system
named a speaker on both sides in 25. **It named the same
person all 25 times.** In the first example Henry and Clara
exchanged saying and hearing the report about Nora's 27
liters. Both replies credited Clara. Neither system got
even one fixed-name reversal entirely right. The nine earlier
successes do not demonstrate robust understanding of these
roles. Test separate sender and recipient labels with the
same prepositions before trying a larger reader.

`python experiments/direction_trial.py --matched --check`
repeats this intervention with the same checkpoints.
