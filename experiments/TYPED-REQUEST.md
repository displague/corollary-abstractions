# What did the question ask us to do?

## Protocol before fitting

A blanket count gave [99 extra wrong numbers](../docs/adr/0133-source-counts.md).
[Improving the noun spans](../docs/adr/0134-noun-boundaries.md)
made 72 unscored and repaired three. Try to learn when a user
is asking about a count, an operation on stated amounts, or
neither. No new phrase matcher, task identity, access to answer
keys, change to plain Chat or dependence on Ollama.

Use the existing tiny inventory architecture with two decisions.
A pooled vote estimates whether a request for an answer is
supported. Token votes can point to the person the source concerns,
the person queried and the category being counted. After a
prediction, compare people for literal identity in the utterance.
Names in the new examples are freshly generated. Two identical
model inputs may require opposite outcomes after identity binding.
Treat this as a test of external identity and address transfer.
The network alone cannot distinguish those cases.

Use the earlier masked inventory lessons, new named examples
including observers, matched and unmatched requests, denied
or tentative sources and edits, prices, standalone assertions,
unrelated questions, the earlier generated word problems and
the strictly screened MAWPS training rows. Cap the vocabulary
at 512 entries and fit seeds 11, 23 and 47 separately for
eight epochs. Hold onto the three checkpoints regardless of
outcome. No held-out answers enter fitting. Check both complete
word overlap and encoded collisions.

Use the same ordinary offline Chat fallback and one adjacent
unanswered message as before. Evaluate a self-contained message
and allow the previous source for follow-ups without new explicit
quantities. Answer a category request using lexical evidence.
For a binary request, reuse [frozen role readers](../docs/adr/0107-english-sources.md)
and an exact executable program. Nothing may update the fact store.
Preserve the original wording and show any shortening of a term
used for lookup. A proposed membership or operation can be wrong.

Preselect the full typed system with the three-seed words arithmetic
panel before running. Compare the same system without checking
owners, without access to preceding messages, with question-masked
arithmetic, signed arithmetic, absolute difference and no arithmetic.
Also test unfiltered arithmetic after the earlier counted reader
as a coverage control. Include plain Chat, the earlier symbolic
reader and each prior regression. Compare Torch and Rust on the
selected answers and evidence, including decisions to withhold.
Keep public performance, script changes, first turns, refusals
and responses entering a history separate.

Expect at least 300 right on the two public language tasks and
more mistakes than default. Expect at least one control with
masked or constant operation selection to reach 250. We do
not predict a general win from this. Compare the 358 shared
prompt language reference and the 505 numeric reference on SVAMP.
Keep all 1,750 outcomes together. Predict a loss on an earlier
writer and at least one additional wrong assertion, price or
unsupported control despite the trained decision.

Freeze all proposals and complete the public and two opened writer
comparisons before commissioning another independent test.
Use 12 new paired situations with opposed follow-ups, including
a different owner, a disputed observation, a price, a proposed
revision and different mathematical requests. Keep same-turn
controls and count both sides, wrong numbers on unsupported
questions, sources and abstentions. Compare on the same complete
histories with the shared-prompt reference, blind review, no
source and a shortcut. Predict at least one correct owner pair
lost without identity checking and at least one failure due to
a modifier, price or speech act. Report all costs and misses.
A trial on this material alone cannot promote a default.

## Secondary comparison after inspecting all nine opened replays

Words reached 355 language answers with 441 wrong. The unfiltered
control reached 464 with 729 wrong. Keep these results and the
original selection. Before commissioning new material, give the
same broad reader two capability-blind arithmetic controls. Hide
the question in the arithmetic scorer or always take the absolute
difference. These controls retain the normal upstream Chat and
inventory decisions. The unfiltered arm ignores speaker and
utterance type. Any win requiring those omissions is unacceptable.

Also test a secondary candidate. Use the frozen type, role
addresses and literal identity veto to admit an utterance. Then
use the earlier symbolic category search on a predicted category
instead of requiring a complete second learned tag sequence.
When the classifier selects a binary calculation, require either
the original vote or, separately, at least half of the valid
arithmetic probability mass. Compare the latter threshold on the
broad reader too. No probability here is calibrated. Expect lower
coverage with the threshold and at least one arithmetic shortcut
above the shared reference's 358 language answers. Expect a loss
on split requests when gating a symbolic search. These secondary
comparisons cannot change the original selection.

## Before commissioning the new writer

Keep all seventeen variants, including the corresponding Torch
path and masked and difference controls for the second scoped
system. Test the shared prompt on the complete histories. Include
the existing numeric instruction on the same histories as a second
comparison. Expect fewer missing numbers for that instruction and
at least one more wrong commitment on an unsupported question.
Ask for visible numerical claims on a blinded list including
numbers stated before a trailing Boolean. Report review separately
from strict formatting. Retain first replies and their timing.
An eligible identity pair needs two correct owner addresses, not
just an answer followed by an abstention.

## Diagnostic after seeing the captures

The selected reader assigned the spoons to both people. Audit raw
token addresses on all named examples independent of gate, boundary
and final answer. Predict fewer than half with both exact and at
least one error with both names absent from the model vocabulary.
As a diagnostic only, substitute exact source and queried person
addresses at the point of the identity check. Predict removing the
wrong spoon answer without repairing a single cause of abstention.
Compare to an unconditional veto on any missing person. Neither
oracle can count towards a benchmark or select a reader.

For grading, report a pair with the right number and no scorable
number on the unknown side as an upper bound. Separately require
the ordinary Chat fallback or an explicit decoded Unknown from
the reference on that side. A malformed answer or a Boolean is
insufficient. For a supported owner pair require actual evidence
on the answered side and correct addresses on both sides with a
veto on the mismatch. Distinguish timing for each complete
conversation from the timing of a single public reply.
