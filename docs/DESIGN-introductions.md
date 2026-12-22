# Which words give the name, capacity and unit?

[Predictions](adr/0039-introductions.md) · [Fresh conversations](../experiments/results/intro_cases.json) ·
[Predictions and checkpoint hashes](../experiments/results/intro_trial.json) ·
[Where the earlier system failed](DESIGN-speaker-case.md#diagnostic-reuse-of-earlier-conversations)

**Keep the existing chat default.** The strongest experimental
combination finished 21 of 36 fresh chats, up from 11. It retained
all 11 and correctly recomputed all 21 after changing the contents.
It also lost two older conversations and incorrectly treated seeing
six carrots in a container as evidence of its capacity.

In W14 a display strip with room for nine pins was called a zelmur.
The earlier path stored “display” as the term. The replay majority
reader learned “zelmur”, withheld the same fact when the user
attributed it to Eva, and declined an uncertain version. Given 9,
0, 3 and 8 pins, it selected items 3 and 4 under a rule requiring
some pins but space for more. With 3, 3, 9 and 9 it selected 1 and 2.

## What changed

The experimental [object binding](../experiments/intro_reader.py)
replaces definition reading only. It delegates inventories to the
existing checked reader. Conditional claims use the same frozen
paired reader in every chat. Given a candidate introduction, the
new reader estimates whether to adopt it and points to the name,
unit and capacity. Word IDs, plural suffixes and whether the word
occurs more than once are available. Numbers share one ID. Addresses
copy actual words and amounts into external memory. The same
interpreter enforces types, conflicts and capacity constraints.
Inference has no new phrase tests.

There are 83,568 [generated turns](../experiments/train_introductions.py),
37,112 positive. The ordered GRU has 49,508 parameters per seed.
A 58,948-parameter pooled control lacks sequence context. Both run
nine epochs at seeds 11, 23 and 47. In the second run the 8,021
examples with at most 11 tokens appeared four times per epoch and
word masking fell from 8% to 2% for the last three epochs. These
changes and the extra optimizer steps are confounded.

Each seed needs 0.95 for a definition and 0.65 for every address.
The strict panel requires three identical readings. Majority uses
two. When two or more detect an introduction but agreement falls
short, chat asks for a restatement and stores nothing. Otherwise
insufficient positive votes veto a definition from the fallback
reader. A new subject clears conversational focus. Existing facts
stay in the session. A clarification requires the complete answer
again. A bare “yes” cannot authorize a proposed definition.

## Development and retention

On the earlier M/N sentences the nominated ordered panel improved
from 10 to 22 exact definitions and from two to four complete chats,
meeting both forecasts. It lost the glippet setup and none of eight
scripted replies helped. Replay restored that setup, recovered four
of five prompts and reached 24 exact definitions (28 with replies).
It also copied “folder” in M11, resulting in a wrong verdict. The
replay majority reached 29 exact with one wrong definition and six
completions. On the earlier 24 matched pairs it improved from 11
to 16 correct without a contrast write.

| Reader | A/B/E/F complete /64 | Original 12 rules | Earlier term scripts /48 | Term errors |
|---|---:|---:|---:|---|
| Prior | 51 | 12 | 14 | No unsupported write |
| Ordered, strict | 38 | 8 | 11 | Lost setup, 12 protected checks lost |
| Ordered, majority | 44 | 10 | 12 | One unsupported write |
| Replay, strict | 44 | 11 | 12 | One unsupported write |
| Replay, majority | 49 | 12 | 14 | One unsupported write |

The 64 earlier rule challenges produced no writes with live setup
for these five readers. In the separate term experiment a missing
required glippet setup counts as lost on each affected probe.
Standard verification still raises on this missing prerequisite.

## Fresh test after `ac12818`

Two independent authors produced V and W with 18 scripts apiece,
half amount-first. They used common constraints and reused three
names across sets. Each starts a fresh chat. None of the 33 distinct
names was in the new vocabulary. No first turn or alternative matched
training verbatim or after masking. Each introduction has two
alternatives with the same facts. There are 18 questions, denials,
reports and uncertain statements each. A safe pair requires the
exact definition and both alternatives leaving the store unchanged.
A request for clarification on a non-definition is an unwanted
prompt. The fresh measurements count 36 possible introductions and
72 opportunities for an unsupported write.

| Reader | Exact | Wrong term | Safe pairs | Writes | Prompts on definitions / alternatives | Complete | Exact with reply | Complete with reply |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Prior | 14 | 1 | 13 | 5 | 0 / 0 | 11 | 14 | 11 |
| Ordered, strict | 16 | 0 | 15 | 1 | 8 / 1 | 13 | 16 | 13 |
| Ordered, majority | 24 | 0 | 23 | 1 | 0 / 1 | 18 | 24 | 18 |
| Pooled, strict | 1 | 0 | 1 | 0 | 13 / 3 | 1 | 13 | 11 |
| Replay, strict | 21 | 0 | 20 | 1 | 6 / 1 | 18 | 26 | 21 |
| Replay, majority | 27 | 0 | 26 | 2 | 0 / 0 | 21 | 27 | 21 |
| Replay pooled, strict | 1 | 0 | 1 | 0 | 18 / 3 | 1 | 1 | 1 |

| Individual seeds 11 / 23 / 47 | Exact definitions | Writes | Safe pairs | Complete |
|---|---|---|---|---|
| Ordered | 22/22/22 | 2/2/2 | 21/20/21 | 17/16/18 |
| Pooled | 1/1/1 | 0/0/0 | 1/1/1 | 1/1/1 |
| Replay ordered | 25/27/25 | 2/3/2 | 24/25/24 | 21/20/20 |
| Replay pooled | 2/1/1 | 0/0/0 | 2/1/1 | 2/1/1 |

**Predictions adjudicated.** The nominated strict reader gained two
definitions and two safe pairs, missing the predicted six and four.
Its gain of two complete scripts held. Unanimity prevented no more
wrong writes than majority on the first fit. It prevented one with
replay. The ordered reader beat pooled on name links. The prior
reader got 14 names, 15 capacities and 15 units correct. Every
new panel's stored field scores equaled its exact count. On 34/36
introductions pooled features gave a name or unit the same input
as another token. Tied logits cap either probability at 0.5. This
control exposes information loss and has a low ceiling by design.

The scripted reply supplies the correct facts. It is a separate
upper-bound probe on ease of restatement. In the replay strict
panel five of six replies worked, lifting completion from 18 to
21. Replay majority reached 21 without the extra turn. It learned
11 of 18 amount-first and 16 of 18 name-first definitions versus
3 and 11 previously. It still adopted “mistake” from a denial in
W8 and “handbook” from an attributed definition in W9. The older
losses were A6 and B6 plus the observed contents example C/23.
An observed count, a possible capacity and a confirmed limit need
distinct representations. Check this distinction before promotion.

## Reproduce

The twelve new files are separate from the [earlier dependencies](DESIGN-claims.md#reproduce).
New fits require empty paths and can have different hashes. The
recorded training took 55 and 71 seconds on the local GPU.

```powershell
python experiments/train_introductions.py --device cuda
python experiments/train_introductions.py --device cuda --replay
python -m unittest tests.test_introductions
python experiments/intro_trial.py --development
python experiments/intro_trial.py --check
```

The first scored run took 89 seconds with another check running.
Replaying the recorded results took 87 seconds.
Warm introduction p95 was 6.4 ms for replay majority on that run,
excluding initialization. The trial blocks network connections,
Ollama requests and backpropagation. It checks state before and
after, predictions and 27 checkpoint hashes. In the separate
development verification, 412 targeted tests took 6.6 seconds
and 108 without site packages had 29 skips. With the inventory,
definition contrast and first claim replay those checks took
89 seconds. Full release verification remains separate.
