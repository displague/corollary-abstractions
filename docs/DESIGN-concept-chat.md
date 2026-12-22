# Can a chat learn a new word without training?

[Decision record](adr/0031-reader-replacement.md) · [Training](../experiments/train_concepts.py)
· [First comparison](../experiments/results/concept_trial.json)

On main, use `python chat.py --concepts --compare` with the replay
checkpoints. [Try the conversation](NATURAL-QUESTIONS.md#teach-a-term-during-chat).
The experimental reader can acquire a new container name, its unit
and capacity from a sentence. A later count and a report about the
contents update the session record. The definition can survive a
detour. `reset` and process exit erase this memory. No checkpoint
changes when a person teaches a word.

## What is replaceable

The [chat registry](../experiments/reader_registry.py) follows the
[harness design](DESIGN-interactive-harness.md#35-agent-os-and-many-specialized-models).
It covers five capabilities so far. The older formal controller and
the other routes in chat keep their own implementations.

| Version 1 capability | Request and proposal | Current choice |
|---|---|---|
| `rates` | A masked `external_rates.Request` goes to `classify` for a label. Chat validates it with the vocabulary guard. | Ordered. The support candidate yielded 37 versus 35 correct but lost a protected cookie sequence and fell from 11 to 10 complete dialogues. |
| `concepts` | A `concepts.Request` goes to `classify` for a `Proposal` with an action and token addresses. The session checks references and performs arithmetic. | Composed. The underlying models are the three replay fits. |
| `relations` | A `relation_types.Utterance` goes to `classify` for a `Parse` with a predicate and word addresses. The session validates the references and computes membership. | [Ordered](DESIGN-conditional-relationships.md). Uses the concept reader for the initial definition. |
| `objects` | Predict token roles for a new definition or a report about an existing term. Copy the addressed values into the record after checking units, counts and positions. | [Checked](DESIGN-object-quantities.md). Can decline a proposed definition or report. |
| `claims` | A `claims.Request` includes the known container and unit. The proposal supplies a stance, predicate and speaker address. Only an accepted assertion can install a rule. | [Paired marked](DESIGN-claims.md) in experimental `--concepts` if installed. The prior relation reader handles conditional rules if this binding is unavailable. |

Register trusted factories by capability, integer version and unique
name. The first one supplies the initial choice. Bind once per chat.
The binding loads on demand and a missing checkpoint gives no action.
Pass the same registry when constructing subsequent chats. Here is
how to start with the previous reader for comparison.

```python
# Run with experiments on the Python import path.
from concepts import register
from dialogue import Chat, WEIGHTS
from source_chat import rate_registry

readers = rate_registry(WEIGHTS.parent)
register(readers, WEIGHTS.parent, default="replay")
chat = Chat(registry=readers, concepts=True)
```

`Registry.replace` consumes paired measurements from a trusted
evaluator. Missing groups, mismatched cases, wrong versions,
unavailable candidates, failed protected probes or a drop in any
scored group block promotion. Within the parameter and latency
budgets, require a quality gain or identical outcomes with fewer
parameters or at least 10% faster p95 by default. Promotion affects
new bindings in the process. `rollback` restores the previous
choice for new chats. Existing bindings stay pinned through reset.
No automatic discovery, disk installation or durable activation is
implied. We changed the checked-in default after both tests passed.
The [live comparison](../experiments/concept_binding.py) replays the
decision independently of that default.

## Before opening C and D

The first two sets were sealed before fitting and opened after
`a1864d1`. Both English panels failed to complete any of the 24
conversations, though the replay panel accepted 10 new definitions.
The position control completed 13 but wrote 25 unsupported records
in 32 attempts. The task-only panel completed three, with two false
writes. The predicted pretraining advantage failed. Two of three
individual replay seeds completed one conversation each. The protected
example worked for every panel, even position. It has little value
as a claim of generalization.

The first run stopped at the final tagging check before saving the
report. The CPU differed by 1–5 correct positions from GPU evaluation
on 111,719 tags. Repeating on the training device reproduced all six
counts exactly. We added a device option for that check and reran
the unchanged dialogue scoring.

Examining the first set suggested an experiment. The model often
chose the right action but pointed to a descriptive noun instead
of the new word. Once chat knows the term and its contents, an
unambiguous reference may already be recoverable from the record.

Keep the three replay weights and their handling of new definitions
fixed. For follow-ups, combine majority action selection with exact
references to a stored term, contents and a unique quantity. Keep
the existing proposal if the narrower operation does not apply.
No additional training or phrase patterns. Include attempts to write
unrelated contents after a valid exchange. Predict more complete
dialogues and no additional false writes. Run the replacement test
separately on development A/B and fresh C/D. Require a pass on both
and a working protected example to change the initial binding of
the experimental option. Keep prior readers available independently.

Two more independent sets with the same counts have original hashes
`1cd67b2b3076690c52570330accbd2746ed97cf601a4b7c66346164f8f0d21e6`
and `64b215f8bf4cc1fc89b01f544bd5703dfd03db87e84bbb4761bb4f2592117f25`.
The first two sets are development evidence from this point on.

## Development result before the second test

Session binding on A/B recovered six complete dialogues and increased
correct turns from 25 to 33. Both readers wrote two false definitions.
Neither changed the record in eight additional, known interruption
probes. The script measures those separately. The timing check uses
80 warm turns of the glippet script, with all three voters on one CPU
thread. The same input type now exposes the previously stored unit
label to the composition. No magnitude or answer enters the network.
The original replay network ignores this additional field.

## Fresh comparison

We froze the composition at `63f4fd2` before opening
[C and D](../experiments/results/concept_more.json).
[Predictions and case-level state](../experiments/results/concept_binding.json)
preserve successes and failures.

| Reader | Definitions /24 | Correct turns /96 | Complete /24 | Wrong turns | False writes /32 |
|---|---:|---:|---:|---:|---:|
| First unfamiliar word and adjacent unit, plus positional follow-ups | 15 | 58 | 13 | 12 | 29 |
| Replay panel | 11 | 28 | 1 | 0 | 0 |
| Same replay panel with exact session references | 11 | 30 | 3 | 0 | 0 |

Both replacement decisions passed. Two additional successes came
from reusing the unit in the stored definition during a fill report.
The combined reader missed 66 of 96 turns. All three full successes
were in C. It completed none of D. The position control demonstrates
how far a shortcut can get on a fixed four-turn sequence. In this
sample the clearest gain over that control was avoiding unsupported
definitions. There is no broad advantage on conversation accuracy.

For instance the new reader understood “A ralgup is a tiny purse that
holds a maximum of 6 coins.” After the speaker collected ten and
reported two coins apiece it calculated 20 in use and 40 spare. That
case is now a regression test. The initial 24 concepts and the next
24 were all distinct, absent from the model vocabulary and introduced
by other agents. No training example matched verbatim after
tokenization. Replacing names, units and values with training symbols
revealed three matching turns on A/B and five on C/D. Near-paraphrases
are possible. The ralgup exchange had no such exact matches.

Replaying C/D with changed capacity, count and occupancy preserved
every positive turn's status for both learned panels. The evaluator
checks the new numerical results, hashes parameters before and after,
and blocks local generation and network connections. Both panels
also preserved the original record on eight known interruptions.
The small test covers single terms with one quantity at a time.
Multiple referents, a pronoun like “one” beside another quantity,
and negated or hypothetical statements can still be misinterpreted.
An accepted record is the system's reading of the speaker's words.
It carries no independent verification.

## Common English and grammar

Use the hash-pinned spoken word/lemma/tag sample from
[the local data manifest](../data_sources/manifest.json). Split by
document before building the vocabulary. Of 262 documents, 235
supplied 1,016,059 training positions and 27 supplied 111,719 reserved
positions, including punctuation. We used the first two characters
of the primary grammatical tag. The vocabulary combines 5,000
frequent alphabetic forms and training vocabulary, 5,029 entries in
all. New words share an unknown embedding but retain distinct
addresses in the original text. Number words and digits share a
symbol. The reader sees a plural-ending feature.

Each bidirectional GRU has 150,176 parameters. Three voters together
use 450,528. We compared seeds 11, 23 and 47 with matched initial
weights. Train for three passes on grammatical tags in the English
arms. Then train all arms for nine passes on the same 11,640 generated
examples with intent and pointer supervision. The replay arm also
sees a randomly sampled tag batch on each step. The scratch arm uses
the vocabulary and skips the tagging task. The training generator
contains language constructions. Chat adds no matching rules for
definition or correction phrases.

| Tagging condition | Correct positions out of 111,719 |
|---|---|
| Majority per encoded word ID | 91,553 |
| Literal word majority, unseen words assigned `nn` | 94,510 |
| English encoding before the conversation task | 98,760 / 98,929 / 98,869 |
| After the conversation task alone | 57,092 / 64,551 / 70,345 |
| After the conversation task with replay | 99,189 / 99,309 / 99,251 |

The 85% retention prediction held at every seed. We used this tag
split to motivate replay, so a future confirmation needs new
documents. Tagging accuracy measures local grammatical categories.
It does not establish the ability to understand whole sentences.
On the first 24 conversations, individual English fits completed
3, 0 and 0 scripts, replay fits 0, 1 and 1 and task-only fits 4, 2
and 5. The task-only control is useful for dialogue even though it
cannot stand in for a trained tagger.

## Reproduce

The installed checkout has all nine checkpoint files under
`experiments/results/concept-readers/`. Chat needs just `replay-11.pt`,
`replay-23.pt` and `replay-47.pt`. The original two arms and replay
ran separately in 18.6 and 15.4 seconds including preparation on an
RTX 5080 Laptop GPU. Fit in an empty output directory with PyTorch
and the pinned local archive. Training refuses to overwrite files.

```powershell
python experiments/train_concepts.py --device cuda
python experiments/concept_trial.py --check --archive data_sources/archives/coca-samples-wlp.zip --tag-device cuda
python experiments/concept_binding.py --check --require-promotion
python experiments/compare_readers.py
python -m unittest tests.test_reader_registry tests.test_concepts tests.test_external_rates
```

Omit the archive and device options for a CPU dialogue replay on
the installed weights. `--check` verifies the stored predictions
and hashes. New training runs can produce different bytes. Without
`--check`, scripts print fresh results. The comparison recomputes
timing and the promotion decision each time. The promoted reader's
warm p95 was about 3 ms on one CPU thread in the known exchange.
That excludes startup. No licensed archive is included in git.
