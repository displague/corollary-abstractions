# Learning a term from a conversational introduction

Start at `a98b0b4`. Among the 26 failed M/N introductions, 15
split the three object readers, ten had no proposed definition and
one proposed an invalid definition. A/B/E/F and J/K/M/N are now
development. Keep the paired claim reader, agreement experiments,
earlier quantity readers and vocabulary fixed. Change only definition
recognition in the object binding. No new phrase tests at inference.

## Predictions before fitting

Generate descriptions with incidental objects, settings, relative
clauses, connected sentences and counterexamples about the same
numbers. Predict whether to adopt a definition, and point to the
term, unit and amount separately. Compare ordered and pooled
representations with the same input. Include identity of repeated
words as a structural feature in both. Fit seeds 11, 23 and 47.
Expect at least 10 additional exact M/N introductions, at least
two additional full conversations with the paired claim reader and
more correct name links than pooled input. Expect some incorrect
writes on non-definitions. Check the original term sessions and
the 12 recovered rules explicitly.

Compare three-way agreement to a majority. If at least two readers
see a definition but lack the required agreement on its arguments,
ask for clarification without storing. Score a scripted, explicit
restatement separately. It supplies the missing information and
cannot count as unaided success. Never solicit confirmation on a
clear negative just to inflate the recovery score.

## New test

V and W are two independently authored sets of 18 three-turn
conversations with two non-teaching alternatives each. Both put the
capacity before the name half the time. Score fields, exact writes,
accidental writes, questions for clarification, original and changed
inventory, and all three seeds. Count a safe contrast pair only
with a correct corresponding adoption. Expect at least six additional
unaided exact definitions, four more safe pairs and two more complete
scripts over the incumbent. Predict agreement avoids at least one
bad write compared with majority. Audit masking overlap and keep
all checkpoints. This first study leaves the binding in shadow.
No training from test conversations, Ollama or network use in trials.

Nominate the ordered unanimous reader in advance. It can ask when
two readers detect a definition but they disagree on slots. The
majority reader may use two matching complete proposals. A confident
slot has probability at least 0.65, a definition at least 0.95.
For each clarification, also measure the same session after a full
restatement in the form “A [name] can hold [amount] [units].”
The extra response is scripted, carries the ground truth and costs
a turn. Report requests on non-definitions as unwanted prompts.

Original V and W SHA-256 hashes, respectively

`d4a2ef32f314d85c58e71401779e295ba1fe583c70b535d8dbf37fc324e9b686`
`7d5ac8d054520402707d544f76778ebe94be8e851f9333d3a846a14322c4c061`.

## Development adjustment before opening

The first ordered fit got 22/36 M/N definitions and four completions
but no benefit from eight prompted short restatements. It could
no longer set up the glippet retention test. On “A mivlet is a box
that holds six beads” scores were 0.50, 0.95 and 0.89, all below
the threshold before rounding. Keep this failure, thresholds and
the original training runs. Compare a matched second run with extra
sampling of short sentences and less word masking in the final
epochs. Predict recovery of the glippet setup and at least half the
prompted introductions. Keep the original unordered control and
report its matched second run as well. Compare both voting policies
on the second ordered run. Preserve the first reference and withhold
any candidate that loses prior protected outcomes.

The replay fit reached 24/36 M/N with one wrong definition
(“folder” in M11). Four of five scripted restatements recovered
the definition. The glippet setup works again. Keep the initial
ordered panel as the originally nominated comparison. Report replay
and majority separately. Missing active context is a lost check,
never a successful refusal. Keep the standard retention harness
strict outside this diagnostic.
