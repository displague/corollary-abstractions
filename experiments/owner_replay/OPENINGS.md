# Can a tiny reader keep a fact through a change of wording?

[The first judgment study](../../docs/adr/0116-verb-transfer.md)
left 15/32 observations out of memory. Only four had both the
right roles and values. The speaker's verb was always next to
“I”. Treat all results from that writer as development evidence.

## Training and selection

Use the same 1,000 training frames, 154 words, 24 epochs,
three seeds, 9,545 parameters, lexical scores, history and
final question logic. Cross two training changes. Vary the
evidential context of the direct observations and the distance
of both judgment predicates from their subjects. Independently,
insert zero, one or two modifiers before a noun while keeping
its original head as the supervised address. Only training
rendering changes. Add no runtime vocabulary, selectors or rules.
Retain all previous weights. Select both changes together
before seeing any new evaluation data.

On the opened writer expect improved assertion recognition
from varied contexts, better exact object identification from
modifiers, and at least 16 extra correct final answers from both
together over the original 60. Measure all four combinations,
recall of actual edits and all harms. Expect the reader still
cannot distinguish two objects with the same owner and head
but different modifiers. Require a separate test of this case.

## Fresh assessment

Freeze the variants before asking an independent writer for
16 new stories with four contrasting continuations and two
questions each, using the same four-turn protocol. Keep earlier
observations established, avoid ambiguous endorsements of proposed
physical limits, and vary the distance from the subject to the
judgment. Include distractors with the same object name, the
same modifier or the same owner. Reuse previously held-out
verbs in new grammatical contexts to isolate syntax. Have
a separate agent key the results and others read system-hidden
replies. Keep strict single-number scoring and the greedy
192-token local Qwen reference. Count a verb immediately after
“I”, always keeping, always changing and the earlier model as
controls. Compare matched cached scores, absent and shuffled
lookup. Preserve the opened writers, scripts and public replies.

Expect both changes to yield more correct and more exactly
grounded numbers than the unmodified fit on the fresh writer,
but fewer reviewed hits than Qwen. Expect at least eight correct
non-adjacent user verbs and one case where a reused noun is
unsafe. Require native and PyTorch agreement, logged cost, no
new public errors, no lost scripts, no unauthorized revisions and
no retention loss for replacement. A single new writer and opened
vocabulary do not establish general language transfer.
