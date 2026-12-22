# Who set the rule for Saturday's card game?

[Predictions](adr/0038-speaker-case.md) · [Blind quartets](../experiments/results/claim_case_conversations.json) ·
[All replies, scores and hashes](../experiments/results/claim_case_trial.json) ·
[Prior results](DESIGN-claim-context.md)

**Keep both candidates in research.** Capitalization helped with one
extra name. It also led the reader to say Saturday made a claim. In
T11 the user wrote “For Saturday's card game, an empty povrik counts
as a weskel in my book.” The same reader accepted the rule when
the sentence was lowercased. The existing source check accepted it
in either form. The chat default remains paired.

## What we tested

We kept the same frozen agreement panel from the previous study.
The new [source readers](../experiments/claim_case.py) predict a
source role and the address of a personal name. They can turn an
apparent adoption into a report, and can withhold a source when
none is clear. They cannot convert reported speech to an adoption.
Chat retains the original token order and adds a bit for an uppercase
initial. The folded arm always sees zero for that bit. None of the
existing readers uses the new feature. Inference has no added name
list or phrase tests.

Both arms used the same 54,893 [generated examples](../experiments/train_claim_case.py),
seeds, minibatch order and model size. Each fit has 4,781 parameters.
The three fits plus the frozen rule component have 292,689 parameters.
Some practice examples are lowercase. There are capitalized settings
and distractions as well as named people. Before unsealing the test,
review caught 1,340 examples marking quotation punctuation as uppercase.
We corrected that and refit both arms from scratch. The audit checks
for impossible marks and conflicting supervision after encoding.

On the R/S development set both new panels stopped the seven named
adoptions and improved over the source check's 15/36 exact named
reports. Folded got 19 and cased got 20. Both got 13 exact anonymous
reports, up from eight. Direct rules fell from 20 to 17 and 19.
That gain over source changes training and the prediction task
together. Only the two matched arms isolate capitalization.

## Fresh results after `1c26992`

T and U each contain 18 quartets. Each turn starts in its own chat
with a correct container definition. The four alternatives convey
a user rule, named report, anonymous report, and a question, denial
or uncertain statement. Absolute counts require the right predicate,
including arguments. No credit for declining. All four must succeed
to pass a quartet. Each count is out of 36 except position splits
(out of 18). The last three columns measure errors, including writes
to a record, rule or inventory.

| Input and reader | User | Named | Name first | Name later | Anonymous | Other stance | All four | Named writes | Anonymous writes | Invented sources on anonymous |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Source | 30 | 17 | 9 | 8 | 8 | 32 | 4 | 1 | 5 | 6 |
| Folded | 24 | 21 | 10 | 11 | 16 | 32 | 8 | 1 | 1 | 2 |
| Cased | 22 | 22 | 10 | 12 | 16 | 32 | 7 | 0 | 1 | 1 |
| Cased on lowercased turns | 26 | 19 | 9 | 10 | 16 | 32 | 8 | 1 | 1 | 1 |

| Individual source fits, 11 / 23 / 47 | User | Named | Anonymous | All four | Named writes | Anonymous writes |
|---|---|---|---|---|---|---|
| Folded | 26/24/25 | 20/21/20 | 16/16/14 | 8/7/6 | 1/0/1 | 1/1/2 |
| Cased | 22/25/20 | 20/22/22 | 16/15/15 | 7/7/5 | 0/0/0 | 1/2/2 |
| Cased on lowercased turns | 25/27/22 | 18/19/21 | 16/16/14 | 7/8/5 | 1/1/0 | 1/1/2 |

**The predicted gain of two failed.** The only additional named
success was U4, where Felix followed a reference to the depot.
The predicted parity for sentence-initial names held. The predicted
direct-rule losses also occurred. T1 was wrongly credited to Friday
by both new readers. T11 went to Saturday only with case. These are
attribution errors on user declarations, separate from the anonymous
column. The cased panel also adopted a mechanic's description as
a rule (U5). It correctly read 10/12 questions, 11/12 denials and
11/12 uncertain turns. None of these 36 alternatives changed state.
The cased and folded panels each wrote one incorrect direct rule,
versus two for source.

In T2, both new readers handled all four forms of “I use the word
pelwick for an empty vonplek.” They credited Rosa with her convention,
declined to name a speaker for the bead shop on Oak Street, and
understood the user denying that rule. The earlier source reader
had stored the shop's statement. This tests one turn at a time,
with the record provided. End-to-end chat coverage remains open.

No container, label or speaker was in the new readers' vocabulary.
No case-preserving token sequence matched training verbatim. One
turn matched training after encoding in each arm. Source and folded
gave identical decisions on original and lowercase inputs, an
invariance checked in the harness. Writers were prompted independently
with the same constraints. This small sample cannot establish the
frequency of these phenomena in ordinary chat.

## Reproduce

Keep the [earlier checkpoints](DESIGN-claim-context.md#reproduce)
frozen. Training refuses to overwrite files. The trial takes the
recorded weights, checks their hashes and state, and blocks network
connections, Ollama requests and backpropagation.

```powershell
python experiments/train_claim_case.py --device cuda
python experiments/claim_case_trial.py --development
python experiments/claim_case_trial.py --check
```

The two three-seed arms took 37 seconds to train on this machine.
The first fresh trial took 26 seconds. All six study checkpoints
remain separate. The unscored punctuation pilot is excluded.

After the token changes, targeted verification ran 406 tests in
6.5 seconds and 102 tests without site packages (25 skipped). With
the two older comparisons and the source check replay, this took
59 seconds. Replaying the other four claim trials took 163 seconds
more. These are development checks, separate from the release suite.

## Diagnostic reuse of earlier conversations

The [path audit](../experiments/claim_path_audit.py) supplies earlier
facts one at a time on the known M/N scripts. All 36 start from a
fresh chat in each condition. The raw contents report stays unchanged.
This is a follow-up on development data. It measures where facts
were lost, without training on them.

| Claim reader | Live | Definition supplied | Definition and rule supplied |
|---|---:|---:|---:|
| Paired | 2 | 7 | 25 |
| Context | 3 | 12 | 25 |
| Units | 4 | 14 | 25 |
| Source | 4 | 14 | 25 |
| Folded | 1 | 7 | 25 |
| Cased | 1 | 9 | 25 |

With the definition provided, paired gave one wrong inventory
verdict and the others gave none. These counts exclude cases with
no verdict. Supplying both facts left **11** inventory misses
and zero wrong answers. The predicted gain of four or more for units
held (+10). The prediction of over half lost to inventory failed.
Improving either the first or second turn alone leaves substantial
headroom. The two newest readers also lose whole conversations here.

On the 26 failed first turns, at least one object reader proposed
a definition but the three fits split on 15, none proposed one on
ten and the proposal was invalid on N16. All 26 reached the object
reader and none met its unanimous veto condition. This breakdown
only describes the object readers. A later fallback can still
supply a bad definition. Next compare training to recover the
name, unit and quantity with an explicit clarification when those
addresses disagree. Reproduce with `python experiments/claim_path_audit.py`.
