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
