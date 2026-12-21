# Ground one conversation in a replaceable source

Proposed before training or opening either independent test file.
Follow [dialogue reference](0029-dialogue-reference.md) and the
[quantity experiments](../DESIGN-quantity-revision.md).

## Goal

Let a person point the existing chat at a small local notebook of
constant proportions. A tiny model should determine what is being
asked, while the source supplies the words and numbers and the
calculator handles the answer. Changing the notebook should change
the result immediately in a new session. It should be possible to
trace an answer to one row. This tests a single operation with
unfamiliar labels. No live browsing or arbitrary document understanding
is implied.

## Contract

Read a user-selected UTF-8 JSON object with a source label and rate
rows. Treat each row as an independently supplied assumption. Require
positive integers and distinct units. Repeated identical or reversed
unit pairs are ambiguous. Do not convert an estimate into a user fact
or silently round an indivisible quantity. Quote the row in the basis.
Leave existing chat unchanged when no notebook is supplied.

Resolve whole unit names to possible rows by equality. Mask the selected
row's two labels and a single input count before encoding. Train a
recurrent reader on abstract examples with both directions, shorter
follow-ups and negative turns. It chooses which role is given, whether
to reuse the previous direction, or to pass. No example words, question
patterns or lists of correction phrases in the inference path. Keep a
short-lived row and direction for a follow-up. Drop them on reset or
a detour. Use the ordinary chat's existing explanation turn.

## Evidence to collect

Two independently authored files A and B contain 44 positive
turns in 28 conversations and 14 negative turns. Seal their hashes and
freeze source and weights before examining test content. No authored
test question or notebook supplies training data. Compare a positional
baseline attaching a number to an adjacent unit, a sorted-word reader
and an ordered reader. Use the same masked inputs and computation.
Train both arms at seeds 11, 23 and 47. Require agreement to show a
model reading. Count exact row, direction, value and rational result,
wrong answers, nonanswers, both turns correct under the reader's own
history and proposals on negatives. Check the live chat offline and
rerun it with changed source amounts and unchanged weights. Also test
missing weights, ambiguous sources, absent information and resets.

Predict that position will be competitive on first turns. Expect
the ordered readers to beat the sorted controls on complete two-turn
conversations at all three seeds, and at least one to beat position
on revisions. Expect errors on new wording and at least one unwanted
proposal. A score tie or loss to the simple control is a finding.
Evaluate the full chat separately from the reader. Keep any new
capability opt-in and cite assumptions. This is a research interface,
not a verified source of real-world rates.

## Audit before opening A or B

The initial training encoder treated both Boolean values for presence
of history as present. Discard that development run. The corrected
encoder sees 2,836 openings and 3,658 examples with context across
6,494 training examples. Nine epochs, AdamW at 0.004, batch 128,
18% word masking outside role and number symbols. Train ordered and
alphabetized sequences separately. Preserve the corrected checkpoints
under `source-rates`. The numerical vocabulary can reject unsupported
compound values. A new row needs both labels. A shorter revision with
new vocabulary cannot silently borrow a unit. The position baseline
can carry a previous direction for a bare count. Report direction
selection separately from exact arithmetic where possible.

Add an independent stress set C before scoring. A matched pair uses
the same rate and word multiset twice with opposite given roles.
Expect the sorted raw classifier to solve zero complete pairs and
the ordered one to solve more than position on at least one seed.
The adjacent-unit guard can reject proposals. Report decisions
before that guard to avoid crediting it as a learned distinction.
Include negatives mentioning both names and a count. Do not adjust
the reader using those test conversations.

Original UTF-8 files were sealed individually before scoring. The
combined fixture has a separate normalized digest in the report.

| Set | SHA-256 |
|---|---|
| A | 30bd2daeeea6d3fc2062610760791e476e104c2df16dc2906fcfba92c1088ff5 |
| B | e2d79c6ba077b1c08a6a77d634c90b6fe37342b1b44142da7f7e4100c9bc2e5d |
| C | 6e7fded16a3be877416cd2866f1309ea411e8c75652a5c717e7a08ccea168774 |

The first import at `e5e6feb` stopped before scoring. Source A
included a description longer than the provisional 96-character
limit. Raise that metadata limit to 256 printable characters while
retaining the 64 KiB file limit. The model never sees this label.
Keep the unmodified files, checkpoints and decision logic.
