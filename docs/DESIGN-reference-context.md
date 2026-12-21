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

## Results

### What the offline preview does

`python chat.py --compare` uses the varied three-seed reader as a
fallback for unmatched offline turns. When all three agree on a source,
participant and interpretation, each scoring the source at least 0.70,
the preview can quote a passage from the last four exchanges. The
threshold is uncalibrated. It uses the recorded channel to identify
who spoke. It estimates the person described and whether the statement
was reported or imagined. It cannot identify which of two third parties
is meant except by selecting their passage. It cannot generally answer
the question in its own words.

The passage pointer selects raw text. Exact word comparisons retain
unknown names even if their learned embeddings coincide. The reader
sees no identity records, arithmetic answers outside the transcript,
domain lists or hand-written English matching rules. Generated training
language lives in separate modules. The surrounding chat's existing
rules still get first chance. No new phrase routing was added.

Roles are relative to a statement (speaker, listener or other). The
program converts these coordinates to user, assistant or third using
the known channel. Holding the channel constant removes input to both
that transformation and the learned source selector. The difference
is not a measurement of learned authorship attribution.

The preview never changes a stored fact or working example. Its output
is omitted from future evidence, so a previous guess cannot support
itself. The underlying four-exchange transcript remains available until
it rolls off, the session resets or a forget operation clears it.
Reading more than 40 tokens in a single message is outside the model's
budget. A long source or question suppresses the preview.

### A and B at `7bba6a9`

[Independent inputs](../experiments/results/reference_cases.json) ·
[Per-case predictions and live replies](../experiments/results/reference_trial.json).
Of 44 conversations, 40 had a target and four required abstention.
The following triples use seeds 11, 23, 47. The two middle attribute
columns give the reader the correct source. Complete credit requires
it to find the source and both attributes on its own. Paired credit
requires both complete triples in the 12 same-question contrasts.

| Method | Source /40 | Subject given source /40 | Scope given source /40 | Complete /40 | Both /12 | False alarms /4 |
|---|---|---|---|---|---|---|
| Clear history | 0 | — | — | 0 | 0 | 0 |
| Latest statement | 0 | 24 | 29 | 0 | 0 | 4 |
| Word overlap | 28 | 24 | 29 | 13 | 3 | 4 |
| Overlap + varied attributes | 28 | 32, 29, 31 | 37, 32, 37 | 19, 14, 18 | 5, 5, 5 | 4 |
| Basic | 26, 28, 29 | 28, 30, 31 | 30, 32, 35 | 13, 16, 19 | 3, 5, 6 | 3, 3, 3 |
| Varied | 28, 26, 28 | 32, 29, 31 | 37, 32, 37 | 19, 14, 19 | 6, 5, 6 | 3, 3, 3 |
| Varied, hide channel | 25, 26, 25 | 17, 14, 16 | 37, 32, 37 | 11, 10, 11 | 3, 3, 3 | 3, 3, 3 |
| Varied, alphabetize tokens | 28, 27, 29 | 32, 30, 31 | 29, 26, 26 | 16, 14, 13 | 5, 3, 2 | 3, 3, 3 |
| Varied agreement | 13 | — | — | 9 | 3 | 1 |

The varied reader beat overlap with default labels on complete answers
in every seed. Its retrieval did not beat word overlap. Giving a simple
word matcher the learned attributes nearly matched the full reader.
The third-person prediction missed. Even given the passage, the varied
readers recognized only 2, 0 and 1 of ten third parties against 3, 2
and 2 for basic. On the 16 cases in which subject differed from the
speaker the varied readers identified 8, 5 and 7 subjects. All three
correctly labeled the 11 hypothetical sources when given the passage,
but sometimes called a reported statement hypothetical.

In a separate generated control with two speakers discussing the same
topic, explicit speaker requests led to 105/105 correct sources for
all three seeds, versus 57, 56 and 60 when hiding the channel. This
is a mechanism check on familiar constructions. The much weaker
independently written results above are the generalization test.

### D and F, changing only the setup

[D inputs](../experiments/results/reference_more.json) ·
[D results](../experiments/results/reference_followup.json) ·
[F inputs](../experiments/results/reference_final.json) ·
[F results](../experiments/results/reference_discourse.json).
Each of the following groups has 12 independent pairs. The same
answer at the same index by the same channel has different status
because of what was said before it. For each pair the question and
the person described are also unchanged. Each method saw the normal
transcript. The scope probe supplies the correct answer index.

| Sample and method | Both scopes /12 | Both complete /12 | Complete single cases /24 |
|---|---|---|---|
| D varied | 0, 0, 0 | 0, 0, 0 | 1, 0, 0 |
| D two preceding messages | 1, 1, 1 | 0, 0, 0 | 2, 2, 1 |
| D remove preceding messages from added heads | 0, 0, 0 | 0, 0, 0 | 2, 1, 1 |
| F varied | 0, 0, 0 | 0, 0, 0 | 6, 4, 5 |
| F recurrent | 2, 2, 4 | 1, 0, 3 | 7, 7, 10 |
| F reset recurrence each utterance | 0, 0, 0 | 0, 0, 0 | 6, 6, 6 |

The aggregate scope prediction missed in two seeds. The complete-pair
prediction missed at seed 23. The network used earlier information
but seldom carried it far. In six F pairs only messages more than
two positions back changed. Only seed 47 solved any of those pairs,
one of six. In that case the answer “You ordered the mushroom risotto”
followed either a role-play request or a request to read a booking.
The query arrived after a detour about musical instruments. Even
perfect arithmetic or a longer transcript alone could not decide
whether the order was real. The labels describe the conversation.
Nobody checked an actual booking.

### C, E and G, live offline comparison

The independent authors supplied only the user's lines. The test
ran a separate chat per script, blocked socket connections and calls
to the local generation client, and preserved the generated replies.
Positive targets here are all in user messages. A and B also exercise
assistant-authored references. Score only the final request, including
all abstentions and any other chat route taking precedence.

| Sample and reader | Fully right | Wrong on a target | Missed target | Guess on negative |
|---|---|---|---|---|
| C varied | 5/12 | 1 | 6 | 2/8 |
| E varied | 2/16 | 0 | 14 | 2/8 |
| E two preceding messages | 1/16 | 0 | 15 | 0/8 |
| G varied | 7/16 | 1 | 8 | 1/8 |
| G recurrent | 4/16 | 1 | 11 | 1/8 |

The varied reader stays in comparison mode. Both successors missed
the live promotion condition. Across the three batches the retained
reader got 14 of 44 references completely right, made two wrong
proposals and declined 28. It guessed on five of 24 negatives.
One wrong answer called a chef's stated choice of smoked paprika
hypothetical. One false alarm quoted the mention of a sewing machine
when its brand was missing. Agreement is weak evidence of answerability.

These are reference scores. Of 195 earlier user messages, 191 got
the ordinary unsupported-turn fallback and four elicited preliminary
reference guesses. This system cannot yet sustain open conversation
offline. The final question can succeed even after an unhelpful detour.

### Reproduction and cost

Use the repository Python environment with PyTorch. The four commands
below train from generated data. No download, Ollama or external
language model is required. Omit `--device cuda` for CPU training.
Skip training for installed files. The trainer refuses overwrites.

```powershell
python experiments/train_reference.py --basic --device cuda
python experiments/train_reference.py --device cuda
python experiments/train_reference.py --linked --device cuda
python experiments/train_reference.py --discourse --device cuda
```

| Folder under `experiments/results/` | Parameters per fit | Generated scenes | Three fits on RTX 5080 |
|---|---|---|---|
| `reference-basic` | 17,375 | 12,000 | 17.8 s |
| `reference-context` (used by chat) | 18,479 | 12,000 | 17.5 s |
| `reference-window` | 24,001 | 20,000 | 30.2 s |
| `reference-history` | 27,402 | 22,000 | 40.2 s |

Each folder holds `reference-11.pt`, `reference-23.pt` and
`reference-47.pt`. The final recurrent fit added 5,000 training
pairs to the varied arm. The extra training, architecture and
vocabulary differ, so interpret cross-arm differences cautiously.
The reset controls hold weights and wording fixed. On this computer,
132 warm single-thread CPU proposals over A and B took a median
4.0 ms for three readers. This excludes startup and other chat routes.

```powershell
python experiments/reference_trial.py --check
python experiments/reference_followup.py --check
python experiments/reference_followup.py --discourse --check
python -m unittest tests.test_reference
```

These checks compare the complete reports including checkpoint hashes.
Fresh fits on another runtime may differ. Run without `--check` to
inspect new scores without overwriting the reference results. Exact
normalized overlap with the respective generators was zero for the
tested questions, labeled sources and whole dialogues. This does not
exclude similar syntax. Samples were authored by other agents and
sealed before scoring. They are small, with repeated designs within
each batch, and are now development material.
