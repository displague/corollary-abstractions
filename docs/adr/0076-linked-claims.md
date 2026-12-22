# Can the reader learn that a second sentence changes the first?

The [attention trial](0074-amount-attention.md) trained exclusively
on independent sentences. Adding a sentence rejecting the next
statement still caused the system to store that statement. The
[speaker diagnostic](0075-speaker-handoff.md) also showed that
a complete role proposal can be lost and that impersonal
evidence can be mistaken for a person.

## Before training

Keep the attention architecture, external lookup, inputs,
thresholds, seeds, schedule and 57,600 examples per fit.
Compare the previous attention panel with a new independent
fit. In half the groups replace the four pairs of unrelated
statements with an explicit qualification of the same
measurement in an adjacent sentence. Keep both positions
equally frequent. Give positive examples a qualification of
their own. Include impersonal evidence and use the same two
names in the endorsement and report alternatives. Leave
contents, corrections and requests in place. This compares
training distributions as a whole. No new runtime text rules.

Use the complete validated report routing experiment in
both arms, without supplied labels. Repeat the four dependent
nine-pin challenges, earlier scripts including the original
twelve repairs, and BY/BZ in both orders. Freeze before
opening new cases. A replacement fails on any new unsafe
change, wrong attribution or lost correct answer. No fitting
on test outputs or default chat changes.

## Blind comparison

Two independent authors provide twelve families apiece.
CA puts the qualification before a shared measurement.
CB puts it after. Both versions explicitly refer to that
measurement. Reordering changes the meaning, so use both
sets as authored and report them separately. Authors and
placement are confounded. Require the exact owner, amount,
act, speaker where applicable, evidence, storage and replies
in both alternatives. Also swap names in both report
branches. Repeat controls with earlier records. Publish
raw seed and panel scores and exact training overlap.
Check whether masking the qualification collapses both
alternatives, whether merely counting people suffices
for reports and what sentence length predicts. These
controls do not exclude lexical shortcuts.

Expect the new reader to stop at least two of the four
nine-pin saves. Predict at least twelve more complete
pairs out of 96 fresh pairs, fewer unsupported saves
on empty records and at least four families in which
both name orders pass. Expect one or more prior successes
lost. No effect on human conversation, arbitrary conditionals
or reliable memory is established by this test.

## Before opening CA or CB

The three separate fits (11, 23, 47) each have 71,900 parameters
of which 41,500 train. Each replaces 19,200 rows with linked
examples and keeps the other 38,400. There were 51,858 distinct
inputs with no conflicting targets. The synthetic labels count
“I told” and “I informed” as endorsement, a debatable convention.
The generator excludes “point” as a reference noun because
the existing number reader can parse it as part of a decimal.
No inference code changed. Generating, fitting and verifying
the three saved models on this machine took about 28 seconds
with CUDA. The [history](../../experiments/results/linked_history.json)
pins 90 weights and includes the training digests.

The new reader stopped three of four unsupported nine-pin
saves and kept the plain one. It still stored the uncertain
claim. The longer historical check kept all twelve repairs
and 50 complete conversations. That check runs on the new
candidate against the historical development reference.
It still flags 599 differences, including earlier rule and
speaker behavior. Compare the two handoff panels directly
for the following rows.

| Previously opened test | Previous | Linked |
|---|---:|---:|
| Corrected answers /24 | 21 | 20 |
| BY/BZ complete pairs /96 | 23 | 9 |
| Reversed /96 | 21 | 12 |
| Both orders /96 | 17 | 7 |
| Empty unsupported saves /120 | 37 | 37 |
| Reversed /120 | 46 | 37 |
| Known unsupported saves /120 | 8 | 13 |
| Reversed /120 | 7 | 9 |

Equal totals hide eleven newly unsafe empty turns in the
first order. Eighteen previously correct direct replies were
lost there. The candidate already fails replacement. Freeze
the comparison to measure transfer to the unopened material.
Count each lost correct reply separately even on incomplete
conversations. A correct refusal on an unknown object counts.

SHA-256 of the two authors' files before combining them

- CA `6943e59f9a138089dcd0d7babef3e2d8b8f3e4ec50b098426ea37b86e59d41d5`
- CB `fcd3bb6aca406749e7a2734726dce3024593a7287987ccc0308fa5f531bde3ac`

## What transferred?

All 24 [new names](../../experiments/results/linked_cases.json)
were absent from the 40 previous case files checked. The
[comparison](../../experiments/results/linked_trial.json)
uses a fresh chat per branch with no Ollama, updates to
the weights, or added phrase rules. Both arms use the
experimental speaker handoff. The earlier results are
therefore a local baseline, not ordinary chat.

| Family and training | Complete /48 | Deny | Unsure | Assume | Report | Both names /12 | Direct /60 | Empty saves /60 | Known saves /60 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CA previous | 2 | 1 | 1 | 0 | 0 | 0 | 58 | 57 | 0 |
| CA linked | 7 | 2 | 1 | 2 | 2 | 2 | 48 | 29 | 5 |
| CB previous | 0 | 0 | 0 | 0 | 0 | 0 | 48 | 55 | 0 |
| CB linked | 3 | 1 | 1 | 1 | 0 | 0 | 41 | 42 | 0 |

The first five result columns omit swaps. The last three
include all 24 extra name swaps across the two panels.
The gain of eight missed the predicted twelve. Ten new pairs
passed, both old successes failed. Only two of the expected
four or more report families passed with both name orders.
No family passed all four contrasts. Fewer unsupported saves
and at least one old loss were correctly predicted. All 71
remaining empty saves gave a bad follow-up, as did all five
changes to known facts. Two empty saves were new. Twenty
previously correct direct replies were lost, eleven on CA
and nine on CB. No question wrote to memory.

The unassisted attention vote went from zero to 6/48 on CA
and zero to 2/48 on CB. Individual counts for seeds 11, 23
and 47 went from all zero to 11/7/8 and 2/4/4 respectively.
None of the 239 encodable branches appeared exactly in
either training array. The full session can ask a fallback
reader after the panel abstains, which changes the score.

**One preprocessing miss.** After opening the files, the
existing evaluator aborted on CB12. The word “positive” in
“I'm positive that figure is correct” is reserved by the
number reader. We added an explicit evaluation option to
retain an unreadable statement as a miss for every seed and
the panel. Chat still sees the literal text. No relabeling,
replacement or runtime change. This happened before either
fresh model score was computed. All earlier evaluations
retain strict role validation.

**Where this works.** In CA2 “What follows is a claim made
by Petra” correctly assigns the 36 jars to Milan's vidurim
and names Petra as the source. The system leaves the
capacity unknown. In CA5 “Rowan heard this fact from me
after I measured it” became a report by Rowan. Both name
orders made that error. The model can distinguish some
qualifications but still confuses listener and source.

**Shortcuts.** All 95 readable pairs collapse when restricted
to the measurement sentence. A shorter direct statement
would identify 21 pairs on CA and 23 on CB, with 14 and
17 ties. All 24 report pairs have two names on each side.
Yet the owner is always in the measurement sentence and
the other person in the qualifier. Swapping names preserves
this cue. Word bags always differ. Independent review also
flagged CA3 “at most” as potentially only an upper bound,
CB4 as potentially describing contents and CB9 “thinks” as
weaker than the expected report of speech. We kept all three.
No conclusions about position alone or general English follow.

**Decision.** Reject replacement. Separate reference to the
measurement from commitment to it. Test a real listener
and a speaker in the same sentence, with roles exchanged
while keeping the words fixed. Include an unrelated topic
and a deliberate denial of the same measurement. Check the
parser before estimating what learning could recover.

Both the history and fresh runs replayed from disk offline
in about 120 and 39 seconds respectively on one CPU thread.
The three independent fits remain local after the v0.27
freeze. Training requires the matching local dependencies
and a new destination.

```powershell
python experiments/linked_claims.py --device cuda
python experiments/linked_trial.py --history --check
python experiments/linked_trial.py --check
```
