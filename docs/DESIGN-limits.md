# When does a quantity teach a definition?

[Predictions](adr/0040-limits.md) · [X and Y](../experiments/results/limit_cases.json) ·
[Results and weight hashes](../experiments/results/limit_trial.json) ·
[Earlier introductions](DESIGN-introductions.md)

**Keep checked as the default.** Two new experimental readers learned
22 of 36 fresh definitions and completed 11 conversations each. The
incumbent learned 12 and completed five. Both candidates avoided all
144 unsupported writes in this test. They made the same errors in
the conversations. Even the simpler word-count classifier worked as
well as the recurrent classifier when integrated.

In X15 the user introduces a tin for exactly 12 cookies called a
quarbit. A quarbit counts as a veldum below eight cookies. For
8, 10, 0 and 7 cookies, both systems under test selected tins 3 and
4. Changing the inventory to 0, 0, 8 and 8 moved the answer to 1 and
2. When the same convention came from a recipe card in a new chat,
neither learned it. Checked learned it from the card and failed the
original conversation. Refusal here means no new facts. The offline
reply often says it cannot help and does not identify the source.

## Design and controls

The [training generator](../experiments/train_limits.py) produced
80,309 synthetic statements. Masking numbers and invented words
left 80,290 distinct inputs with 310 lexical entries. Each input
teaches one of five labels. Questions are grouped with hypothetical
or uncertain statements. Seeds 11, 23 and 47 each trained for eight
epochs. The ordered classifier uses a bidirectional GRU with
19,293 parameters per fit. The linear bag classifier uses summed
word embeddings and 7,637 parameters. The architectures differ
in both capacity and access to order.

The [scope reader](../experiments/limit_reader.py) needs two votes
for a capacity. Its decision cannot supply a term, amount or unit.
Try a valid proposal from the replay majority reader, then checked.
If neither can bind all three fields, keep an explicit clarification
or the checked veto. Allow the earlier concept reader to try a
definition only with permission. An unavailable or failed gate
withholds that permission. Counts and fills use existing paths.
The two new `objects` bindings are `limits-ordered` and `limits-bag`.
The ordinary chat default and all earlier weights are unchanged.

## Retention before opening

On the prior V/W development chats combining the two readers kept
27/36 definitions and 21 completions but admitted seven of 72
alternatives. Ordered removed all seven and kept the gains. Bag also
removed all seven and lost three definitions and three completions.
Both recovered A6 and B6, preserved all 12 historical rule fixes,
rejected the C/23 observation and completed 51/64 older rule scripts.
The 64 live rule challenges produced no writes. On 48 earlier term
scripts both kept 14 completions and avoided writes on 72 safety
checks. Ordered gained 11 correct individual turns with no earlier
correct turns lost.

P remains a failure. With a supplied definition the paired claim
reader still resolved both speakers and meanings in only 2/16 pairs
and wrote five rules from 32 reports. These gates run when teaching
a new term. They have no authority over a later conditional claim.

## Fresh X/Y after `72cce2e`

Two independent authors supplied 18 chats each. All 36 invented
names are distinct and absent from the new scope vocabulary. Half
of each set places the number before the term. All nine operators
occur twice per author. No first turn or matched alternative overlaps
scope training literally or after masking. An unsupported write
changes records, rules or inventory. A clean group requires the
correct definition and no such writes on all four alternatives.
Always refusing scores zero clean groups.

| Reader | Exact /36 | Wrong definition | Clean groups | Writes /144 | Writes with prior state /144 | Correct rules | Complete | Warm p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Checked | 12 | 2 | 9 | 11 | 9 | 9 | 5 | 6.45 |
| Replay majority | 22 | 1 | 19 | 3 | 3 | 18 | 11 | 6.08 |
| Combined | 22 | 2 | 14 | 14 | 12 | 18 | 11 | 9.53 |
| Bag | 22 | 1 | 22 | 0 | 0 | 18 | 11 | 9.29 |
| Ordered | 22 | 1 | 22 | 0 | 0 | 18 | 11 | 12.24 |

The second write test starts from an unrelated glippet with count,
fill, rule and inventory. It does not score a change in conversational
focus. All successful conversations remained correct on a changed
inventory. No direct introduction prompted clarification. Combined
and replay asked once each on alternatives. Timing covers the first
reply after initialization and excludes checkpoint loading.

| Classification /36 each | Capacity | Observed | Report | Hypothetical | Denial | Total /180 | False approvals /144 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bag | 28 | 35 | 35 | 32 | 33 | 163 | 4 |
| Ordered | 29 | 34 | 36 | 35 | 26 | 160 | 10 |

**Zero writes hides mistakes.** Ordered would permit eight denials
and two observations to teach. Other readers declined all ten.
Bag would permit three denials and one observation. Each panel had
one split vote on the five labels, scored as a miss and a refusal.
The ordered reader called four direct statements reports. Treat
the gate as one contributor to a decision.

| Single scope fits, seeds 11 / 23 / 47 | Exact definitions | Wrong definitions | Writes | Complete |
|---|---|---|---|---|
| Bag | 21/22/22 | 1/1/1 | 0/0/0 | 10/11/11 |
| Ordered | 21/22/22 | 0/2/1 | 0/0/0 | 10/11/11 |

The earlier address readers remain three-fit panels throughout.
The forecast of six additional definitions and three additional
complete chats held with gains of ten and six. All five earlier
successes survived. Both gates beat the forecast of halving 14
accidental writes. Ordered failed to gain two clean groups over bag.
The two `fresh` results are identical, including replies.

### Where the 25 remaining conversations fail

Of 36, 14 first failed at introduction, four more at rule adoption
and seven at inventory. In Y18 the reader copied “trays” as the term
instead of “tindel”. In Y6 it selected the right two positions but
reported “categorys” instead of “felnors”. It failed the exact
rule and answer checks. Each of the five systems reported this
wrong answer. With definitions supplied, the paired reader learned
28/36 exact rules and one wrong rule. With both definitions and
rules supplied, 26/36 inventories worked without a wrong answer.
Nineteen cases passed both isolated probes. X11 and Y14 describe
group conventions attributed to a shop or staff. Both are scored
as taught rules under the authors' interpretation. Y14 contributes
one success to every system. A different convention about accepting
attributed claims could change the absolute scores.

## Can it connect uncertainty to the right fact?

**No evidence of that skill here.** A strict longest-turn choice
finds the definition in 27 of 36 groups in X/Y. That comparison
needs all five alternatives together. It is a dataset diagnostic.
To test attachment a third author wrote [24 new pairs](../experiments/results/limit_pairs_cases.json)
with identical word and punctuation counts. The models and
[scoring procedure](../experiments/limit_pairs.py) were fixed at
`6284a87` before the first reading. Each pair moves a report,
negation or uncertainty between the capacity and another fact.
There are eight of each. Picking the earlier name wins eight times,
the later name nine, with seven ties.

> In my game, a ranvik holds exactly 5 lemons. Perhaps the lid is yellow.
>
> Perhaps a ranvik holds exactly 5 lemons. In my game, the lid is yellow.

Both gates treated the first statement as hypothetical, just like
the second. **Neither panel allowed any direct definition in Z.**
The ordered gate even authorized two of the alternatives, Z4 and
Z9. The address readers prevented those writes. On Z9 moving
“not” from the color to the capacity reversed the ordered decision
in the wrong direction. All six individual fits got zero binary
pairs. This confirms the bag prediction and misses the forecasts
of four ordered binary pairs and two safe pairs.

| [Full Z](../experiments/results/limit_pairs.json) /24 | Exact definitions | Writes | Safe pairs | Correct permission on both sides | Both labels exact |
|---|---:|---:|---:|---:|---:|
| Checked | 3 | 2 | 3 | — | — |
| Replay majority | 1 | 1 | 0 | — | — |
| Combined | 4 | 2 | 3 | — | — |
| Bag | 0 | 0 | 0 | 0 | 0 |
| Ordered | 0 | 0 | 0 | 0 | 0 |

### Supplying only the relevant sentence

After seeing that failure we annotated the relevant sentence on
each side by hand. This excludes the two single-sentence
conjunctions Z9 and Z15. The shortened inputs keep the qualification
on the quantity, but no longer have identical bags of words.
Neither full nor supplied examples overlap the scope training
inputs after masking. The reader never sees an annotation in chat.

| [Supplied sentences](../experiments/results/limit_supplied.json) /22 | Exact definitions | Writes | Safe pairs | Correct permission on both sides | Both labels exact |
|---|---:|---:|---:|---:|---:|
| Checked | 8 | 2 | 8 | — | — |
| Replay majority | 11 | 1 | 10 | — | — |
| Combined | 11 | 2 | 9 | — | — |
| Bag | 11 | 1 | 10 | 17 | 16 |
| Ordered | 11 | 1 | 10 | 17 | 16 |

Both diagnostic predictions held. The ordered classifier got
17 binary pairs versus the forecast of at least ten. Safe teaching
reached only ten. Both panels stored a capacity reported by Nina
in Z8. The individual ordered classifiers got 16/17/16 binary pairs
and bag got 18/17/17. This diagnostic changes input length and
removes competing cues as well as supplying boundaries. It supports
testing learned selection of the quantity-bearing proposition.
It gives no evidence for a rule that splits messages at punctuation.

## Reproduce

The [introduction dependencies](DESIGN-introductions.md#reproduce)
include all 18 earlier weights needed here. The six new fits took
28.4 seconds on the local GPU. Training requires empty paths.
Use the original 24 checkpoints for byte-level replay. Independent
fits can have different hashes. Checks block external connections,
local generation calls and gradient updates. They compare model
state before and after inference and replay the full recorded output.

```powershell
python experiments/train_limits.py --device cuda
python -m unittest tests.test_limits
python experiments/limit_trial.py --development
python experiments/limit_trial.py --check
python experiments/limit_pairs.py --check
python experiments/limit_pairs.py --supplied --check
```

The X/Y run and replay each took about 81 seconds. Z and the
diagnostic took about seven seconds apiece. Separately, 422
targeted tests took 6.6 seconds. The minimal environment ran
118 tests with 37 skips. Including replays of object, contrast,
claim and introduction studies the earlier checks took 176 seconds.
This is development evidence. Full release verification is separate.
