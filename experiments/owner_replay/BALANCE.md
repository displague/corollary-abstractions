# Can the reader ignore misleading word endings?

The [previous test](../../docs/adr/0121-counted.md) lost 23 items
when only a modifier ended in “s”. Register these tests before
training. Keep all five previous groups, the two uses of external
knowledge and the corrected-request experiments separate.

## Training and selection

Keep the 320 project examples, fixed vocabulary, architecture,
independent seeds 11, 23 and 47, batches, optimizer, 24 epochs and
zero to two inserted modifiers. Assign an independent fair bit
to the ending of each generated modifier and counted item. Use
a private random stream so changing those features changes no
other generated tokens, positions, masking or shuffling. Measure
the frequencies on a fixed render sample. Never modify evaluation
or real corpus words as part of training.

Compare with and without the 238 EWT training examples, using the
same masks and sampling schedule as their respective earlier fits.
**Select the balanced project-only vote** before evaluation. EWT
dev stays evaluation-only. A shared external lexicon may interpret
speaker judgments independently of the noun pointer.

## Sentence assessment

Repeat both earlier writers, the opened contrasts, eligible EWT
development and all four controlled final-s conditions. Preserve
the 23 test cases and their 18 distinct encodings. Compare all
five older votes, individual seeds, first and last words, suffix,
second position and both unknown-token controls. Require parity
with the qualified Rust panel, save all independent checkpoints
and reproduce the scores from the main checkout.

After freezing the weights ask a new writer for 16 pairs with one
integer and one owner per sentence, a container and a counted item.
Require an actual change of offset within every pair. Cross
irregular plurals and modifiers ending in “s” with counts and limits,
varied clause orders and head-before-number examples. Obtain an
independent key. Retain deviations. Report unique encoded inputs,
hits, both members, exact roles, abstentions, errors, and time.
Expect at least 16/23 in the failing modifier-only intervention
and at most four hits between best and worst flag settings, at
least 24/32 counted items and 20/32 both nouns on the new writer,
and more complete item pairs than either unknown-word control.
Test whether retaining EWT improves development at a cost on the
new writer. Do not switch selection after scoring.

## From positions to conversations

Require a separate registration and a full Chat comparison. Use
ordinary turns and independently keyed histories after the
candidate freezes. Check corrections and rejected proposals, missing
sources, the previous writers, public responses and scripts.
Record wrong insertions even when no number is returned. A
component win by itself cannot qualify a reader for Chat.
