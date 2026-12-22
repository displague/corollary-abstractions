# Learning a conditional label in conversation

This records the first frozen trial. [The follow-up](DESIGN-object-quantities.md)
uses the same predicate models and adds definition and object readers
in the existing chat. The six original checkpoints remain independently
usable.

[Try it in chat](NATURAL-QUESTIONS.md#teach-a-condition) ·
[Predictions](adr/0032-conditional-relationships.md) ·
[Test conversations](../experiments/results/relation_cases.json) ·
[Predictions by model and turn](../experiments/results/relation_trial.json)

A tiny reader can sometimes learn from one sentence that a word
applies to an object under a condition. The main limitation is
understanding all the sentences in sequence. **Seven of 32** fresh
conversations worked from beginning to end. All seven still worked
when a second report reversed the membership of every item.

## What the chat learns

> A glippet is a container that holds twelve marbles.
>
> A glippet becomes a florp when it's completely full.
>
> I have three glippets containing twelve, eight and twelve marbles respectively.

The [concept reader](DESIGN-concept-chat.md) copies the name, unit
and capacity. The [relationship reader](../experiments/relation_reader.py)
selects an action and points to words. For the second turn it predicts
`full`, with `glippet` as bearer and `florp` as label. On the third
turn it identifies the count separately from the contents. The
[interpreter](../experiments/relations.py) looks up the capacity,
keeps duplicate amounts in order and compares each one with 12.
Items 1 and 3 qualify. Item 2 needs four more marbles. “Why?”
retrieves the definition, rule, report and individual comparisons.

Only the session record changes. A later report replaces the list.
A new count clears it. Reset clears both terms and rules. The rule
expresses a reversible classification of current contents. Chat
doesn't infer a permanent transformation or learn an arbitrary new
operation. It has nine predicates, namely full, empty, partly full,
below capacity, and five comparisons against a threshold. It takes
single-word names, regular plurals in `s`, one known container per
rule, up to 32 labels, and lists of 2–16 integers within the capacity
and the 40-token input limit. A conflicting recognized rule keeps
the earlier definition. Inspect the echoed reading.

## What the experiment measured

Three independent writers supplied sets A, B and C. The
[decision record](adr/0032-conditional-relationships.md) pins
their original files. Commit `4574f2f` froze the readers and
scorer before unsealing. No evaluation turn matched a training
turn verbatim after tokenization. The invented nouns were absent
from both reader vocabularies. After masking, three positive
definitions, one positive rule and four negative setup definitions
matched training inputs. No positive report or reversal matched.
None of the ordered panel's seven successful scripts contained an
encoded training match. Similar constructions can still occur.

A and B each have 16 positive scripts and 16 challenges. Each
positive needs the correct initial record, rule direction, operator,
threshold, ordered values, matching positions and displayed count.
The second inventory uses a standard follow-up that exchanges
qualifying and nonqualifying amounts. A supplied-record run skips
only the initial definition. Negatives test unwanted writes after
a definition. The evaluator blocks network, local generation and
backpropagation, and compares parameter digests before and after.

| Reader | Correct rule /32 | Complete /32 | Also changed contents /32 | Complete with record supplied /32 | False rule writes in chat /32 |
|---|---:|---:|---:|---:|---:|
| Ordered, selected in advance | 15 | 7 | 7 | 13 | 0 |
| Unordered pool | 0 | 0 | 0 | 0 | 0 |
| Ordered with frozen English features | 16 | 7 | 7 | 12 | 0 |
| Example retrieval, exploratory | 9 | 4 | 2 | 8 | 5 |

The initial definition succeeded 20/32 times and 25/32 times
on negative setups. With all 32 negative setups supplied, the
three panels still wrote zero rules and retrieval wrote seven.
The ordered panel wrote zero incorrect rules on positive scripts.
Individual ordered seeds each wrote one rule on an unsupported
live turn. The prediction of unsupported writes held for individual
fits and failed for the panel. This is a small sample. The
ordered panel completed 6/16 from A and 1/16 from B. It missed
lists with ordinal references, repeated units or a count at the
end. Supplying definitions gave 9/16 and 4/16 respectively.

### Does order matter?

C contains pairs with the same multiset of words. For example,
“In our game, a delkin is what we call a full marvek.” reverses
roles in “In our game, what we call a full delkin is a marvek.”
The ordered panel got both. Here the noun order is identical.
Score the raw proposal before looking up any known noun. A pair
gets credit only if both directions are correct.

| Reader | Single directions /40 | Pairs /20 | Fixed noun order /13 | Both directions and predicates /20 |
|---|---:|---:|---:|---:|
| First noun as bearer | 21 | 4 | 0 | — |
| Last noun as bearer | 19 | 3 | 0 | — |
| Unordered pool | 0 | 0 | 0 | 0 |
| Ordered | 14 | 6 | 3 | 6 |
| Frozen English features | 21 | 9 | 4 | 9 |
| Retrieval | 20 | 5 | 2 | 4 |

The first-noun strategy got more individual directions right than
the ordered panel. It failed on every fixed-order pair. The pooled
network ties identical anonymous words by construction. Its zero is
a weak control. The [exploratory comparison](../experiments/relation_retrieval.py)
uses the same training examples and encoded tokens, ranks them by
multiset Dice similarity on adjacent pairs including the start symbol,
then transfers pointers along a minimum edit path. Ties prefer the
first generated example and diagonal alignment. All addressed tokens
must match in the encoding. This control was specified after seeing
the neural results. It was never enabled in chat.

### Intervention and retention checks

In [two further checks](../experiments/results/relation_interventions.json)
we exchanged the invented names and separately shifted one threshold
by one in each numeric script. All seven successes survived renaming.
The anonymous inputs remain identical, making this a check of name
binding. In **4/16** numeric scripts the ordered panel succeeded on
both thresholds. All items at equality changed status. For 3, 4
and 7 tokens, raising the minimum from four to five left only item
3. Each threshold was taught in a separate session. Frozen features
also passed four pairs and retrieval passed two. These are variants
of visible scripts. The blind positive sets omitted exact numeric
equality as a predicate. Interpreter tests cover all nine predicates.

The new reader preserved the previous outcome of every turn on 48
old scripts, 64 standalone challenges, eight active interruptions
and four protected turns. This includes the original two false
writes. A broader fallback for definitions introduced 21 wrong
answers and six extra false writes. The replacement gate rejected
it. See [retention code](../experiments/relation_retention.py).

## Training and cost

The [generator](../experiments/relation_examples.py) supplied
32,768 synthetic turns, including 8,192 negatives. Training covers
utterance type, source, target, number and unit pointers. Literal
quantities and invented terms are hidden from the ordered encoder.
Language constructions live in the generator. Chat uses no new
phrase matching to choose a predicate. A bidirectional GRU reads
the ordered words. The transfer arm concatenates frozen features
from the earlier replay model. Ten passes, batch size 192, AdamW
at 0.003 and seeds 11, 23, 47 produced nine independent checkpoints
in about 46 seconds on an RTX 5080 Laptop GPU. Accept an action at
0.70 or higher and require two matching whole proposals.

| Per-seed measure in seed order | Ordered | Pooled | Frozen features |
|---|---|---|---|
| Parameters per reader including frozen weights | 64,177 | 43,537 | 224,089 |
| Both directions /20 | 6, 6, 6 | 0, 0, 0 | 9, 11, 9 |
| Both with fixed noun order /13 | 2, 3, 2 | 0, 0, 0 | 5, 5, 5 |
| Complete /32 | 8, 8, 8 | 0, 0, 0 | 5, 5, 8 |
| Complete with record supplied /32 | 14, 13, 14 | 0, 0, 0 | 12, 8, 13 |
| Unwanted rule writes /32 | 1, 1, 1 | 0, 0, 0 | 2, 0, 2 |

The prediction that frozen English features would improve full
dialogues on two seeds failed. They improved the reversal score,
but also increased model size. The comparison cannot isolate the
effect of grammar training from extra capacity. The two chat
panels in use total 643,059 parameters. With one CPU thread on
this machine the five-turn neldin example including “Why?” and
the changed inventory took 3.1 ms median and 3.2 ms p95 per turn
over 29 warm runs. The old glippet test had a warm p95 of about
6 ms. Startup and imports are excluded.

## Reproduce

This machine has the checkpoints under `experiments/results/`.
Chat uses `concept-readers/replay-{11,23,47}.pt` and
`grammar-relations/ordered-{11,23,47}.pt`. Full evaluation also
uses `bag` and `transfer` in the latter directory. The trial report
contains all 12 SHA-256 values. Weights are outside git. For a
fresh fit, prepare the [replay models](DESIGN-concept-chat.md#reproduce)
first. Then run the following in the repository root with PyTorch.

```powershell
python experiments/train_relations.py --device cuda
```

The trainer refuses to overwrite existing files. CPU is the default.
`--arms ordered bag` fits the two synthetic arms without the replay
weights. Running the full chat still requires the definition reader.
Use the following on the recorded weights. Fresh fits can produce
different bytes, so omit `--check` to measure new results.

```powershell
python chat.py --concepts --compare
python -m unittest tests.test_relations tests.test_concepts tests.test_reader_registry
python experiments/relation_retention.py
python experiments/relation_trial.py --check
python experiments/relation_retrieval.py --check
python experiments/relation_interventions.py --check
```

The [case file](../experiments/results/relation_cases.json) combines
the three original JSON arrays. Each replay uses the same inventory
and scoring implementation. The [retrieval predictions](../experiments/results/relation_retrieval.json)
are separate from the original trial. These are development results.
The targeted pass took 125 seconds here, including 368 tests, a
second run of 64 tests with site packages disabled (13 skipped),
reader replacement checks and replays covering quantities, dialogue
reference, source rates, definitions and conditional rules.
Release work still needs a full verification run and clearance of
redistribution terms for the earlier English vocabulary.
