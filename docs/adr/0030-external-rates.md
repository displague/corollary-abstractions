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
