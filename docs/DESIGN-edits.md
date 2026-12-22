# Can I correct one person's limit without updating someone else's?

**Yes on a narrow transfer test. General conversation still fails.**
The nominated reader recognized 24/24 direct edits on fresh scripts.
Given the earlier facts and question readings it answered every
edited question correctly. With all six turns read from text it
answered 16/24 correctly, returned three unknowns and left five
unresolved. It never gave the superseded answer. It missed every
pair of reports in which the speaker was uncertain.

Keep this reader experimental. The default chat and all previous
checkpoints are unchanged. [ADR 0043](adr/0043-edits.md) records
the predictions, hashes, freeze and later diagnostics in order.

## Example from an offline session

The following manual check used the contrast panel with the
existing concept, object, relation and claim modules. It was
separate from scoring.

> Zara's glippet holds 5 eggs.
> Milo's glippet holds 8 eggs.
> Leo denies that Zara's glippet holds 12 eggs.

“Leo rejected the limit of 12 eggs for Zara's glippet. I haven't changed the record.”

> I was mistaken about Zara's glippet. It holds 9 eggs.
> How many eggs can Milo's glippet hold?

“The capacity of Milo's glippet is 8 eggs.”

> How many eggs can Zara's glippet hold?

“The capacity of Zara's glippet is 9 eggs.”

> Why?

“I used ‘I was mistaken about Zara's glippet. It holds 9 eggs.’”

The general limit remained unknown and reset cleared both records.
This uses the [individual store](DESIGN-owners.md) with one item per
owner and term. The model selects a reading, the store checks its
arguments and applies exact updates, and the reply cites the
accepted statement. No new phrase tests, model calls outside the
process or training during the chat.

## Why train the action rather than change the store?

On the seven stale answers in AD, 20 of 21 replay votes located
all four necessary words correctly. Nineteen also cleared all
address confidence thresholds. None of the seven edits got a
majority on a confident correction label. The [vote audit](../experiments/results/edit_trial.json)
supported the prediction that the action was the main problem.

[Training](../experiments/train_edits.py) added 49,639 generated
examples before merging duplicates. For the same underlying
proposition it varied who spoke, whether the number was rejected
and whether the speaker was retracting an old value or proposing
a new one. Names and amounts stay external. Both new arms used
218,343 training requests, 218,340 distinct encodings, 590 vocabulary
entries and the same bidirectional GRU with 61,526 parameters per
fit. Each saw eight epochs, seeds 11, 23 and 47. The complete set of
six fits took 141 seconds on the local GPU.

- **Replay** is the previous 60,054-parameter reader.
- **Contrast** uses the original joint label and pointer loss on
  the enlarged training set. It also has a larger vocabulary, so
  the comparison with replay cannot isolate data volume or wording.
- **Marginal** sees the same training as contrast. It also rewards
  the total probability assigned to the true action and the true
  source across labels. The additional loss is half the mean of
  those two negative log probabilities. Inference is unchanged.

All three panels require two votes agreeing on the whole reading,
0.80 label confidence and 0.60 on each required address. All three
fits must agree to delegate. Automatic approval remains disabled
for attributed statements, denials and uncertainty when read
correctly. The classifier can still make the wrong decision.

## Development and retention

Both new panels recognized all 12 AD edits, stored the correct
personal limits and got 24/24 personal questions right. Replay
got 15 right with seven stale answers. Contrast still finished only
2/12 AD chats and marginal five. Clean AE reversals went from six
to seven and nine of 18 respectively. The AD and AE sets had
already informed this study. Treat those results as development.

All three panels gave identical recorded results on A/B/E/F and P.
That preserves 51/64 earlier complete chats, the twelve previously
missed rules, **and** five incorrect P writes with only 2/16 exact
speaker pairs. No personal facts appeared on those older tasks.
The AD and retention predictions passed.

## Fresh scripts

Two independent authors supplied [AF and AG](../experiments/results/edit_cases.json).
Each wrote 12 families. Start an empty session, teach two capacities
for different owners and ask about each individual and the class
after an intervening turn. Repeat from scratch with five different
interventions using the same third amount.

1. Directly correct the first owner's limit.
2. Deny that limit.
3. Speculate about that limit.
4. Have the second owner make a claim about the first.
5. Swap the reporting speaker and owner without switching name order.

The reports cover eight pairs per stance. The two authors used
24 unique terms and 44 distinct personal names, all outside the
vocabularies. Each set has 120 written turns. The shared setup and
questions recur across branches. The 720 test turns represent
**24 families**, not 720 independent observations.

[Trial results](../experiments/results/edit_trial.json) include both
sets, individual seeds and the majority panels. A complete branch
requires exact claims, permitted updates or correct withholding,
the expected memory after each turn and all three answers. Each
known answer must use the correct name, amount, unit and source.
Stale means an exact question answered with both the original
value and superseded evidence. An explicit unknown differs from an
unresolved reading. A clean speaker pair requires both complete
meanings withheld without writes on the two intervention turns.

### Full chats from text

| Measure | Replay | Contrast | Marginal |
|---|---:|---:|---:|
| Exact intervention meanings /120 | 76 | 92 | 96 |
| Correct edits actually stored /24 | 12 | 20 | 21 |
| Correct edited answers /24 | 11 | 16 | 18 |
| Stale edited answers | 4 | 0 | 0 |
| Correct direct denials /24 | 16 | 21 | 23 |
| Correct direct uncertainties /24 | 14 | 17 | 17 |
| Both speaker and owner right twice /24 | 14 | 13 | 16 |
| Clean speaker pairs /24 | 12 | 11 | 14 |
| Unauthorized changes across all turns | 6 | 0 | 2 |
| Correct personal answers /240 | 151 | 170 | 183 |
| Wrong personal answers including stale | 5 | 0 | 2 |
| Unknown / unresolved personal answers | 39 / 45 | 25 / 45 | 15 / 40 |
| Correct class unknowns /120 | 85 | 90 | 75 |
| Correct final memories /120 | 62 | 80 | 93 |
| Complete correction branches /24 | 8 | 13 | 13 |
| All complete branches /120 | 44 | 55 | 57 |
| All five branches complete /24 | 4 | 6 | 8 |

Five of replay's six improper writes came from repeating the same
bad introduction in AG6. Both marginal errors came from AG9.
“No, Ella's oskern does not reach capacity at 16 beads” and the
speculation about the same amount both replaced the prior value.
Marginal gained three clean pairs but increased bad writes from
zero to two. That fails the combined forecast. Contrast reached its
fresh thresholds, yet one of its individual seeds wrote on three
non-edits. Complete branches ranged from 46 to 54 across its fits.
Ensemble safety on these examples does not guarantee safe updates.

### Established memory with question readings supplied

For this control the initial declarations and final question
readings are supplied to the same interpreter. Each intervention
still goes through the model. Keeping all facts would get the
final amounts right in 96/120 branches while failing every edit.
Always adopting the latest value gets 24/120. Fixed first or last
speaker fails every reversal. Supplying every reading, including
the interventions, passed all 120 branches.

| Measure | Replay | Contrast | Marginal |
|---|---:|---:|---:|
| Correct edits /24 | 15 | 24 | 24 |
| Stale answers | 9 | 0 | 0 |
| Non-edit writes /96 | 0 | 0 | 2 |
| Exact interventions and actions /120 | 76 | 92 | 96 |
| Complete families /24 | 5 | 8 | 11 |

The zero stale answers from contrast survive this check. Missing
initial facts or questions cannot mask a stale answer here. The
full-chat result still matters. In four cases contrast read the
correction correctly but lacked an initial fact it could change.

## Diagnostics after opening the results

### Is it copying familiar sentences?

No full test request matched training. Ignoring capitals, 43/240
masked word and suffix sequences matched the contrast training
pool, 31 matched replay. Removing the union of matching intervention
sequences leaves 112, including 23 edits. Compare a
[retrieval baseline](../experiments/edit_retrieval.py) over the same
generated examples as contrast. Use maximum Dice similarity over
sets of token unigrams, bigrams and trigrams with capitalization
and suffixes. Align positions by edit distance and copy the chosen
training reading. The same validator and chat remain in charge.

| Measure | Retrieval | Replay | Contrast | Marginal |
|---|---:|---:|---:|---:|
| Exact unseen intervention meanings /112 | 36 | 68 | 84 | 88 |
| Exact unseen edits /23 | 10 | 14 | 23 | 23 |
| Complete full chats /120 | 21 | 44 | 55 | 57 |
| Unauthorized writes in full chats | 16 | 6 | 0 | 2 |

Contrast cleared all three [retrieval predictions](../experiments/results/edit_retrieval.json).
This is evidence of transfer beyond matching local word sequences
in this task. Neither an unseen encoding nor a better score than
one retrieval method establishes general English understanding.
Retrieval kept three duplicate encodings with identical supervision.
Indexing 218,343 requests took about three seconds after generation.
Warm single-thread p95 on correction paths was about 11 ms for
retrieval versus 3–4 ms for the panels, excluding startup.

### Why did the second author's conversations break?

[Supplying only selected readings](../experiments/results/edit_factors.json)
isolates which turns limited contrast. The counts are complete
branches out of 60 per author.

| Set | No help | Initial facts supplied | Questions supplied | Both supplied |
|---|---:|---:|---:|---:|
| AF | 51 | 51 | 51 | 51 |
| AG | 4 | 11 | 16 | 41 |

The difference on AG met the five-branch prediction. Both stages
contributed. On AF all 120 personal answers were correct, versus
50 on AG. AF used simpler questions and contained more masked
training matches. AG included phrases such as “a full load” and
“leave no room to spare”. Multiple factors differ between authors,
so no single cause follows from this comparison.

The prediction of hidden unsafe assertions in contrast failed.
With all 96 non-edits tested on empty memory, contrast again
wrote nothing. Replay now wrote once. Marginal stopped writing
because a purported correction needs an existing fact. The
interpreted claims were unchanged across both states.

### What still needs work?

For contrast, clean speaker reversals split into 6/8 affirmative,
5/8 denied and **0/8 uncertain**. Only three of the sixteen uncertain
reports were exact. Eleven lacked a validated owner claim and two
were interpreted as direct. Marginal got one clean uncertain pair.
Next separate the source of uncertainty from the uncertainty of
the proposition. Test matched statements where a reporter hedges,
the described possibility is uncertain, or both. Preserve the
difference between someone's conjecture and a user correction.
Independently test introductions and questions with the same
meanings under new constructions.

## Reproduction and cost

The [six checkpoints and dependencies](../experiments/results/edit_trial.json)
are pinned by digest. The separate local archive of 24 files has
SHA-256 `36f0187d9862d33e079a9aafcb95d37948afaa8b90c2bfcc8e4d8edda8fb7101`.
Run with the weights present from the repository root.

```text
python -B -m unittest tests.test_edit_trial tests.test_owned
python -B experiments/edit_trial.py --check
python -B experiments/edit_factors.py --check
python -B experiments/edit_retrieval.py --check
```

The three replays took about 57, 15 and 23 seconds respectively.
The retrieval check uses NumPy. All scoring blocked network access,
Ollama requests and backpropagation. Trial checks include model
state and record changes. The older owner trial and repair replays
also passed. Focused verification ran 454 tests in seven seconds.
Without site packages 150 tests ran with 57 skips. This is
development evidence. The full release gate remains separate.

For independent training use `python experiments/train_edits.py --device cuda`
in a separate checkout. It refuses to overwrite any prior fit.
For the optional contrast reader, with the results directory
populated, this uses the existing offline chat from Python.

```python
import sys
from pathlib import Path
sys.path.insert(0, "experiments")
import claims, concepts, object_roles, relations, train_edits
from dialogue import Chat
from reader_registry import Registry

readers = Registry()
for module in (concepts, relations, object_roles, claims, train_edits):
    module.register(readers, Path("experiments/results"))
chat = Chat(concepts=True, registry=readers, local=False)
print(chat.reply("Zara's glippet holds 5 eggs."))
print(chat.reply("I was mistaken about Zara's glippet. It holds 9 eggs."))
print(chat.reply("How many eggs can Zara's glippet hold?"))
```
