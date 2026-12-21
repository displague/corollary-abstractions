# Replaceable readers and learning a concept during a conversation

Status: proposed before training and opening the two independent sets.

Follow the registered specialist design in [the harness](../DESIGN-interactive-harness.md#35-agent-os-and-many-specialized-models),
the [external lexicon](../DESIGN-concept-tokens.md) and [source comparison](0030-external-rates.md).
Keep the current conversational entry point. A reader proposes a typed
interpretation. Chat owns records, literal bindings, arithmetic and
explanations. Imported code is trusted and explicitly registered. No
dynamic downloads, online fitting or automatic trust in predictions.

## Replacement

Use versioned capabilities and lazy factories. Pin bindings per chat
through resets. Compare paired outcomes including false answers,
whole sessions, protected probes and bounded cost. Preserve the old
implementation for rollback. Expect the candidate from the source
comparison to be rejected despite its improved total. Exercise a
successful replacement, incompatible and unavailable implementations,
and a speed improvement with equal results. This applies to chat
readers, leaving formal verification and the separate receipt track
unchanged.

## Common English experiment

Use the pinned local spoken COCA word, lemma and part-of-speech sample.
Reserve whole documents before selecting the 5,000 common forms.
Pretrain a small contextual encoder on grammatical tags and compare
with the majority tag for each word. Compare three seeds against
the same architecture trained only on generated semantic supervision
with the same vocabulary. Retain a simple position control. Do not
use evaluation scripts to create training examples or revise weights.
Learn the turn type and positions of the name and contents in a
definition. Keep an exact session lexicon with quantities and source
text. A regular plural may point back to the singular. The target
is a narrow class of countable containers. No claim of open-domain
language acquisition, durable memory or arbitrary grammar.

Two separately authored files A and B have twelve new four-turn
dialogues each and sixteen standalone negative turns each.
Original SHA-256 values are
`f6d54809407d2635432ca29ed9e86e83ac53b95ba8eaf61a7d65024e168468d0`
and `515641abd7a103e4d8a6c3ea2dea5e0d65183c604cc035de43c59acd2c14e57f`.
Test the whole conversation using predicted history. Require the
right name, unit, capacity, count, current contents, remaining space
and subsequent definition. Record false writes. Repeat with changed
numeric values and the same checkpoints. Block network and local
generation. Keep the user's example as a development check only.
Predict that contextual tagging beats word lookup on unseen documents,
pretraining improves complete conversations at two or more seeds,
the learned consensus makes fewer false writes than position, and at
least one new conversation succeeds. Report misses as well as wins.
Keep this opt-in until independent evidence justifies wider use.

## Retention amendment before opening the conversations

On 111,719 reserved tagged positions contextual accuracy began at
88.4–88.6% but dropped to 51.1–63.0% after semantic training. The
known glippet exchange succeeded. Add a third arm at each seed.
Replay a random batch of spoken training examples at each semantic
step with one additional tagging loss. Keep the initial state and
the semantic labels fixed. Expect every replay seed to recover at
least 85% tag accuracy. This tag split informed that choice. Future
claims need a new sample.

For the experimental concepts option use replay as the starting
reader if all three seeds retain 85% and the known exchange works.
Otherwise retain the original English reader. Assess any challenger
against that incumbent on identical conversations with the protected
example and an 85% tag retention requirement. Include checkpoint
size and warm single-thread p95 for three voters, with a budget of
500,000 parameters and 25 ms. The untrained tag head of the task-only
control cannot meet a tagging contract. A lower score only justifies
keeping an incumbent inside the experiment. Keep the feature opt-in.
Limit definitions to one new word and one plural contents word. Number
selection is learned to distinguish a pronoun from a magnitude.
Require two of three identical proposals after a 0.75 intent cutoff
per seed. This is an engineering threshold without calibration.
