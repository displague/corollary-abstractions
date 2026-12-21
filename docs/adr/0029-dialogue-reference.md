# Can a small reader find a statement across a change of subject?

Proposed on December 21, 2026 after the [quantity and chat study](../DESIGN-quantity-revision.md).
Registered before opening three independent files or training a reader.

## What the reader sees

Use the original strings in the last four exchanges with channel
identifiers, followed by a user question. No structured user facts,
topic names, annotated spans, pretrained embeddings, language service,
or hand-coded linguistic tests. Keep exact words and their equality
outside learned parameters. Encode each utterance with a small shared
recurrent network. Learn from generated dialogue, with random
participants, topics, objects and switches of perspective. Surface
constructions are training data only. Compare candidates with the
question and each other. Include a learned no-reference option.

Select one utterance or none. Its channel tells us who spoke. That
is supplied metadata, never a prediction from voice or authorship
style. Separately predict whose action, assignment or preference
the utterance describes (user, assistant, someone else) and whether
it was reported or imagined. A reported choice is what was said.
It has no status as a verified real-world event. Use these outputs
only to point back to a verbatim passage. Never update a fact, change
a calculation, or use a hypothesis to perform an action.

## Checks and predictions

Freeze three fits (seeds 11, 23 and 47) and the application decision
before examining any new evaluation language. Independently authored
sets A and B supply alternating speaker histories. A has 16 references
and four missing or unrelated turns. B has 12 pairs, each with the
same last question but changed context. Evaluate all 44. C has 20
different user scripts including eight negatives. Run the actual chat
offline on C with no scripted assistant messages. Record coverage,
false replies, correct complete references and any differences between
the isolated reader and what chat displays. The request is for
understanding context. These tests do not measure free generation.

Compare most recent turn, exact word matching with inverse document
frequency, and dropping context (always decline). The first two
assume a reported statement about its speaker. Include a stronger
hybrid using the matched address with learned subject and scope.
Ablate channel metadata and word order at evaluation. Measure both
the source address and the two properties when the correct source
is given. Require address, subject and scope simultaneously for full
credit. Declines on a positive count as misses. Report both sides
correct on changed-context pairs and performance where speaker and
subject differ. Inspect normalized training overlap. Do not train
on or tune to these sets.

Predict that all three seeds beat the word matcher with default
labels for complete positive references, and use the speaker channel
to improve subject accuracy. Expect at least one complete contrast
pair per seed. Predict at least one seed will lose to the hybrid on
some measure of retrieval, and some unrelated turns will attract
wrong proposals. If agreement still makes mistakes, keep the result
explicitly tentative in offline comparison mode. This work is
independent of the receipt and corrected-request experiments.

## Development observation before the blind run

The initial narrow generator yielded 583, 582 and 581 correct source
or absence choices on 600 more examples of its own kind (seed 12345).
Manual probes exposed errors on contractions and on another person's
quoted first person. Preserve those checkpoints as `reference/`.
In a second arm vary half the surface realizations with an independent
random stream, including contractions, embedded speech and possessives.
Hold the abstract roles, topics and example counts fixed. Vary some
questions as well. Expect improved subject accuracy on other people's
statements, and no reliable improvement on address alone. Use the
second arm in chat regardless of the result. Both arms use 12,000
generated histories, nine epochs, AdamW at 0.004 and batches of 128.
Direct comparison mode requires all three complete readings to agree,
each with source softmax at least 0.70. This threshold is a heuristic,
not a calibrated probability of correctness.

## Training label audit before opening any evaluation language

Review identified a generator bug. Some questions asked who spoke while
the generator used who the speaker described. Another construction
replaced a person's name with a relation but still asked about the name.
The first two development fits remain local. Exclude both from scoring.
Keep names present in relational descriptions. Teach a separate query
head for which channel to retrieve by having both speakers discuss
the same topic and asking about one statement. Predict that removing
the channel will especially hurt source selection on those examples.
Test this mechanism on held-out generated scenes as well as measuring
the independently authored cases. Preserve the same two training arms,
seeds, costs in examples and thresholds. Their new directories are
`reference-basic` and `reference-context`.

The network predicts relative roles in a statement. Mapping speaker
and listener to the channel and its opposite is exact, as is reading
the speaker of a selected passage. This experiment cannot show that
the model inferred an author from style. The input limit is 40 tokens
per utterance. Count longer examples and suppress a chat proposal
if the source or question exceeds that limit.
