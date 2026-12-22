# Learn the definition and the owner of each amount

Start from `689fa68`. The original [conditional study](0032-conditional-relationships.md)
is development data now. Its 25 incomplete dialogues first failed
at the definition (12), relation (5) or report (8). Some reports
never reached the reader because the numeric filter rejected
ordinal words as possible fractions. Others were accepted as lists
in mention order, which cannot represent arbitrary object order.

## Predictions before fitting

Train a small bidirectional reader at seeds 11, 23 and 47. Use
synthetic training only. Let a definition proposal copy its bearer,
unit and capacity. For an observation predict a role for each amount,
distinguishing object count, unindexed contents and positions 1–6.
Keep quantities and the record in chat. Verify units against the
record and require a complete, unique assignment before updating it.
Keep the predicate network frozen. Introduce no new phrase matching
in the interpreter. Keep the previous path independently replayable.

Expect at least eight recoveries out of 25, with all seven original
successes retained, better definition coverage and at least six of
the eight original observation misses resolved. Don't reinterpret a
hypothetical as a fact just to fit a scored case. Report changes to
prior false writes. Compare definition-only and report-only additions
before attributing gains to either. Keep weights fixed during chat.

## Blind evaluation

Two independent authors each supply 16 dialogues with unseen terms
and 16 challenges after a definition. Half of each positive set
gives contents in sequence, half uses explicit ordinals out of order.
Seal the original file hashes before inspecting either. Evaluate
the same live chat with and without the new reader. Also supply the
definition and rule to isolate object assignment. Check exact values,
ordered positions, rule and answer. Count wrong answers separately.
Score the same scripts with a control assigning predicted contents in
mention order. Measure how often this control can succeed even by
chance. Check encoded overlap and score changed inventories. Test
the previous 48 definition conversations, standalone negatives,
active records and known illustrations for retention.

Expect the new reader to improve complete chat in both sets, and
to recover over half the shuffled lists with the setup supplied
at each seed. Expect assignment by mention order to fail on every
shuffled list with a different canonical sequence. Expect some
unsupported inputs to look like teaching. Keep a candidate optional
if it adds false writes or loses protected examples. Do not tune the
reader on the fresh sets. Keep release checks separate from this
development pass.

Sealed E and F file SHA-256 values in order are
`f8c91a2c93e65d2f3d0988e3f0fa68432ff5f4eb52c0b2385806e8b8304ca5a0`
and `00a24f6482b38df5bf187af4a2aa58eb4be58b28de4eac298748900dabe6f9b3`.
