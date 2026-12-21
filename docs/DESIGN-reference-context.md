# Carrying an assumption between adjacent turns

## Prediction after the first blind test and before the second

The [first study](adr/0029-dialogue-reference.md) froze at `7bba6a9`.
On 40 fresh references, the varied models got 19, 14 and 19 complete
against 13 for word matching. Word matching picked 28 source addresses.
The models picked 28, 26 and 28. Given the right passage they identified
only 2, 0 and 1 of ten third parties. In live comparison mode five of
12 targets were fully right. The chat guessed on two of eight negatives.
Keep those results. All three original sets are now development material.

A single-utterance scope head must give the same label to the same
utterance regardless of the surrounding story. Give another reader
access to the two preceding messages. Train with pairs where an
introduction changes a later statement's status. Teach short references
to a preceding topic and include more varied third parties. Keep the
same exact-quotation boundary, three seeds and agreement rule. Preserve
both older models. Use a matched ablation that removes cross-turn
input during inference to distinguish the effect of context from
additional training. This is an ablation at test time, with possible
distribution shift.

Set D has 12 independently authored pairs. Hold question and target
utterance fixed. Change its status by changing the context. Measure both
statuses correct given the source and both complete triples without
it. The earlier reader should be unable to get both scopes in a pair.
Predict the new one will solve at least three scope pairs and at least
one complete pair at each seed. Set E has 24 new user scripts with 16
references and eight negatives. Predict at least as many fully correct
responses under three-way agreement as the prior model with no increase
in false alarms. Keep the comparison tentative even if this succeeds.
Never use these new cases for fitting, tuning thresholds or patching
language. All comparisons use CPU inference, local generation disabled.

Append 4,000 generated pairs (8,000 messages-in-context examples)
to the 12,000 varied training scenes. Use the same optimizer settings
and nine passes. In the application prefer these new weights only if
they meet the live comparison criterion above and improve on the
older reader for paired scope under all three seeds. Otherwise retain
the existing application default. In both cases retain the checkpoints
and publish the results.

## Second results and final comparison registered before opening F or G

At `59721c3` the two-message window gave one correct scope pair and
no complete pairs at each seed. On four of 12 pairs that window
contained literally identical evidence on both sides. Live agreement
got one of 16 positives and made zero false proposals on eight negatives.
The previous version got two positives and made two false proposals.
The window arm missed the bar. Keep its results and do not promote it.

For the last test, train a forward recurrent state over all available
utterances. Include setup, intermediate questions, answers and unrelated
changes of topic during training. Keep channel labels and exact lexical
equality. Test if this state carries information when the setup is more
than two messages back. Include fresh F (12 matched pairs) and G
(16 user references and eight negatives). Predict that each seed gets
both scopes in at least three pairs, beats resetting the state, and
solves at least one pair in full. Compare against the original varied
reader. Keep all prior scores intact. Only use the new arm in chat
if all seeds improve paired scope over resetting state and the live
agreement count improves strictly with no more wrong proposals or
negative triggers than the original. No further fitting on these sets.
