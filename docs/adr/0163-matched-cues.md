# 0163. Break a shortcut before adding more teaching examples

## Before seeing the next conversations

In the [previous independent set](0162-learn-assignments.md) both
names precede both quantities in every uncertain example and in
none of the answerable ones. In those 24, whether the second name
immediately follows “to”, “for” or “upon” predicts the reversal
perfectly. This post-hoc observation about the writer cannot
establish that any particular model used those cues.

Give a new writer 12 triples to author. Within each, keep both
name and quantity order and the recipient preposition before
each name fixed. Preserve the rate and the question. Change
only the statement. Require both ownership directions and one
unresolved allocation per triple, in varying order. Have a
different reader label the texts. Seal replies and state from
the same frozen configurations. Do not change training or chat.
Check that the cues cannot separate the three outcomes.

Predict the new assignment panel will complete fewer than six
pairs given units, offer at least one unwarranted assignment and
complete at most one triple in chat. Check individual seeds,
accepted links, wrong links and unsupported results. Completing a
triple requires two correct answers with units and withholding a
number in the third case. Also report the stricter result requiring
both answers to have the right premises and no unsupported write.
Keep the earlier set visible. These remain small author-specific
diagnostics with no language-model comparison.

## What survived the change in writer

The [36 histories](../../experiments/balanced_inputs.json) arrived
as triples in varying order. An independent reader supplied the [keys](../../experiments/balanced_keys.json).
All 22 assemblies' response and state [hashes](../../experiments/balanced_seals.json)
were fixed before I opened the keys. The parent groups the two
answerable cases first for scoring, preserving their internal order,
followed by one unknown per triple. `original_rows` maps back to
the input file. The seals cover the original order. The earlier
post-hoc shortcut got no pair right.

The diagnostic supplies the units and examines only the statement.
Wrong links include offers on unknowns. The action decision is
the earlier per-seed choice whether to record an observation.

| Component | Both links correct /24 | Complete pairs /12 | Wrong links | False offers /12 |
|---|---:|---:|---:|---:|
| Frozen mask | 0 | 0 | 4 | 0 |
| Unique owners | 1 | 0 | 4 | 0 |
| Learned scorer alone | 8 | 3 | 10 | 2 |
| With action decision | 0 | 0 | 6 | 0 |
| Scorer on numbers beside the supplied unit | 9 | 3 | 18 | 4 |

All three individual new scorers completed at least one pair
(3, 2, 1). The panel alone completed triples 1, 5 and 12 on
the two affirmative cases. This is evidence of some sensitivity to
the surrounding words. Applying the original action decisions
removed all three. The [diagnostic](../../experiments/assignment_diagnostic.py)
uses no score-driven changes to chat.

In [complete chat](../../experiments/results/assembled_assignments.json)
the reviewed, masked and learned panels produced identical replies
and memory traces. All three had 0 correct, 1 wrong, 23 unscored
and zero extra numbers on 12 unknowns. Each produced 64 replies
ending in a question mark across the 108 turns. None completed a
triple. In the seventh group the boxes initially contained 32 and
56 tiles. “Then they traded boxes” changed who had enough tiles
for 21 mosaics. The reader still used 32 for Rinva, giving 12.
Seed 23 alone verified the other member of this pair. We would
have missed the failure by checking just that number.

## Which information is unavailable?

- In 14 statements (nine answerable), the existing scanner
  identified additional number words, often “one” referring to
  an object. This excluded them from the two-literal scorer.
  The evaluator-only restriction to numbers directly before the
  supplied unit removed all 14 exclusions. It gained one correct
  assignment, added eight wrong links and solved no new pairs.
  The experiment supplies information and changes the reader's
  input. It is unsafe as a replacement.
- All 36 were now encodable, yet opposite answers in groups
  4, 8, 9 and 11 shared exactly the same network input. Treating
  each distinct unseen word as a local identity reduced this to
  9 and 11. Repeated color labels became distinguishable. New
  anonymous IDs cannot decide whether the first unfamiliar word
  means “smaller” or “larger”, or “won” or “lost”. Preserving
  spelling distinguished all four. Neither change was fed to the
  network. Distinguishable encodings alone confer no accuracy.
- The earlier frozen representation also collided on 4, 9 and
  11. No evidence points to a new arithmetic defect.

These are different authors and the latter prompts often require
multi-clause reference, comparison or a state transition. The
score gap does not isolate a preposition effect. Never use these
opened cases as a fresh test of a future fit. Compare an external
word relation with local identity and explicit unknowns on new
material. Track whether valid links survive the action decision.

Reproduce with the [same commands](0162-learn-assignments.md#reproduction).
The component report's `balanced` and `linked` blocks separate
the original and the supplied-unit restriction.

## Cost and independent checks

[The forward replay](../../experiments/results/assembled_assignments.json)
took 213.01 seconds here across 22 workers, each with 2,032
histories and 2,714 user messages. The learned panel's worker
used 728 MB peak working set including its interpreter and buffers,
with 4.53 seconds of setup. Median and p95 reply times in
milliseconds were 1.15 and 5.24 for the first writer, 1.04 and
3.64 for the second. Many replies asked questions. These single
measurements on a shared host include no release checks or
like-for-like language model timing.

A review found that the source position in the final proof must
include number words encountered before a digit. The scorer now
checks that ordinal, the span and the exact unit token below
each rate and amount. This catches a first quantity pointing to
the last occurrence of the same unit in earlier readers. A bad
link in the table for chat includes those source errors. Replaying
every assembly after this change preserved the sealed outputs and
the numeric outcomes. The [focused tests](../../tests/test_assignment_reader.py)
also corrupt the unit index and the proof order independently.
