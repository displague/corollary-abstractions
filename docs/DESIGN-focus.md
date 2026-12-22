# Which claim does “perhaps” modify?

[Predictions](adr/0041-focus.md) · [Earlier scope failure](DESIGN-limits.md) ·
[Fresh conversations](../experiments/results/focus_cases.json) ·
[Measured outcomes](../experiments/results/focus_trial.json)

**The tiny reader can sometimes tell which claim is qualified.**
It got both meanings right on 27/36 new pairs with identical word
counts. The earlier recurrent and bag classifiers got zero pairs.
The assembled system learned 14 exact definitions and completed ten
conversations, including changed quantities. These are different
levels of success. Keep the experimental reader out of the default.
It lost a previously working term conversation and recorded a
different wrong term on the older tests.

## One case where word order matters

AB5 has two versions with the same words and punctuation.

> i limit each nisko to 4 spools, though i might start to sort my needles by length.

> i might start to limit each nisko to 4 spools, though i sort my needles by length.

The nominated combination stored the first limit, kept the full
utterance as its source and declined the second in a fresh session.
The rule said a nisko counts as a quellin when neither empty nor
full. For 0, 2 and 4 spools the system selected item 2. With 2, 0
and 2 it selected items 1 and 3. The rule and inventory used the
same frozen readers as before. This was the only completed AB
conversation for the nominated combination.

## How the candidate works

The [generator](../experiments/train_focus.py) produces two
propositions and moves a denial, uncertainty or attribution between
them. It also samples 30,000 earlier statements. After deduplication
there were 128,502 training turns, 128,001 distinct masked inputs
and 350 vocabulary entries. All numbers have a common ID. A new
bidirectional GRU has 44,615 parameters per seed. It estimates
two boundaries and the status of the claim about the quantity,
using context at the number and a pooled representation. Training
used eight epochs at seeds 11, 23 and 47.

The opt-in [focus reader](../experiments/focus_reader.py) requires
a majority for capacity. A separate majority selects a pair of
boundaries. These majorities can differ. If the proposed span loses
a quantity, has invalid bounds or lacks a majority, the original
turn stays intact. The frozen ordered gate and address readers then
see the selected input. The interpreter validates the arguments
in the selection, maps them back to their original positions and
checks them again. A fragment cannot authorize a fallback on the
whole turn. Inventory passes through unchanged. No new parsing
patterns run in chat.

## Development and retention

On the old Z pairs, paired permission reached 22/24 and exact
classification reached 21. The nominated combination taught 12
safe definitions with no unsupported write, beating the forecast
of eight safe and at most one unsupported. It fixed both the Nina
report in Z8 and the reversal of negation in Z9. Selecting by
punctuation in the evaluator gave ten safe definitions and one
write. Learned spans alone gave 11 and one write. The new permission
check with the entire turn for addresses gave four and no writes.

On X/Y the nominated combination reached 26/36 definitions and
13 complete scripts versus 22 and 11 with the earlier ordered
gate. It made no writes on 144 alternatives but lost X17 and
stored “shorthand” as the name in X6. The earlier ordered reader
had stored “trays” in Y18. Y6 still got the label wrong.
All 51 earlier A/B/E/F completions survived, including A6 and B6,
as did the 12 recovered rules. There were no writes on the 64
rule challenges or the 72 term safety checks including C/23.

In the original 48 term scripts, complete chats fell from 14
to 13. The new classifier took a definition of a pralnock ending
“in case you're wondering” as a report. P speaker attribution
still resolved both directions exactly on only 2/16 pairs, with
five unsupported writes on 32 reports. The focus classifier does
not identify individual speakers or control subsequent rule adoption.

## Fresh conversations after `503f03f`

Two independent authors supplied 18 scripts apiece. AA uses two
sentences. AB uses two clauses in one sentence. Each has six
reports, six denials, six hypotheticals and two of each of nine
conditions. The 36 names are distinct. Seven strings recur as
terms in earlier evaluation files. No name or label is in the
new vocabulary. No matched input overlaps training verbatim or
after masking. The authors picked vocabulary freely. Individual
verbs and clause orders were not systematically held out.

| Comparison | Safe AA /18 | Safe AB /18 | Writes /36 | Complete AA | Complete AB |
|---|---:|---:|---:|---:|---:|
| Checked default | 0 | 0 | 1 | 0 | 0 |
| Earlier whole-turn ordered | 0 | 0 | 0 | 0 | 0 |
| Earlier bag | 0 | 0 | 0 | 0 | 0 |
| Sentence punctuation control | 11 | 0 | 0 | 10 | 0 |
| New permission only, whole text | 0 | 0 | 0 | 0 | 0 |
| Learned span and earlier gate | 10 | 5 | 0 | 9 | 2 |
| Both checks and learned span | 10 | 4 | 0 | 9 | 1 |
| Author-supplied span and earlier gate | 11 | 5 | 0 | 10 | 2 |

A safe pair requires exactly learning the stated term, unit and
capacity and leaving persistent facts unchanged on the alternative.
Always declining gets zero. The relative results for writes were
unchanged with an unrelated populated record, rule and inventory.
Checked adopted a hypothetical in AA10. No system stored a wrong
direct definition or gave an incorrect verdict on these scripts.
Every completed chat recomputed correctly after an inventory edit.
One scripted restatement in AA15 raised the nominated result to
15 definitions and 11 completions. It supplies the correct answer
and costs another turn, so the table excludes it.

**Predictions adjudicated.** Paired permission beat 18, safe teaching
beat 12, and ten completions beat six. The nominated system gained
four safe AB definitions over punctuation, above the predicted two.
Punctuation tied it on total completions. The span-only variant
beat it by one complete AB script. That variant had made a false
write on Z. The two authors also differ in vocabulary and final
question style. The AA versus AB gap cannot be assigned to sentence
length alone.

| Focus result | AA | AB |
|---|---:|---:|
| Both labels correct /18 | 14 | 13 |
| Exact boundaries /36 | 31 | 30 |
| Both labels and both spans /18 | 12 | 11 |
| Rules with correct definition supplied /18 | 16 | 16 |
| Inventories with definition and rule supplied /18 | 18 | 16 |

All 36 alternatives received the right status from the new panel.
The nine incorrect paired decisions came from the direct side.
The earlier bag and recurrent panels each authorized just one
direct statement and one alternative and got no pairs right.
Punctuation selected all 36 annotated AA spans and none in AB.

| Individual focus seed | Paired permission | Exact paired labels | Safe definitions | Complete | Writes |
|---|---:|---:|---:|---:|---:|
| 11 | 26 | 25 | 12 | 9 | 0 |
| 23 | 31 | 31 | 14 | 11 | 0 |
| 47 | 20 | 20 | 10 | 7 | 0 |

Other modules remain frozen panels. The seeds differ by eleven
correct paired labels. We kept the prespecified majority.

## What happens when the user rephrases a capacity?

The [failure trace](../experiments/results/focus_wording.json)
separates the 22 missed AA/AB introductions. The new classifier
declined nine. The old gate on selected words declined four more.
Nine passed both gates but the address readers did not deliver a
valid definition. In AB alone, six of the ten statements approved
by both gates still failed to teach. The new reader also treated
X17 and the older zalfen as reports, the mivlen as a denial and
split on the pevrit.

For [AC](../experiments/results/focus_wording_cases.json), a third
author wrote 18 pairs of capacity paraphrases. Each pair keeps
the same facts, separate detail, order and qualification. Moving
the qualification creates a matched negative for each wording.
The protocol and code were frozen at `1681ffd`. The expressions
vary in syntax and length. Every capacity happens to have an
owner. Each negative is attributed to someone, including cases
of a third party denying or doubting a proposition. These statuses
can overlap. A single five-way classification loses information.

| AC, both checks /18 | Correct permission pairs | Both labels exact | Stored with matching fields and clean contrast |
|---|---:|---:|---:|
| Original, common expression | 16 | 12 | 2 |
| Original, alternative | 11 | 8 | 0 |
| Generic subject, common | 18 | 12 | 16 |
| Generic subject, alternative | 14 | 11 | 13 |

The original prediction missed both ways. Common wording gained
only two stored definitions, below four. The classifier differed
by five pairs, above three. All 14 remaining approved common
expressions and 11 approved alternatives failed in address reading.
No alternatives won where the common expression lost.

**The two original writes are questionable.** “Ingrid's safnel
can hold exactly 4 flutes” became a statement about all safnels.
The same happened with Jade's brenlow. Counting only explicit
class definitions, both are overgeneralizations. The named owner
survives in the source string but has no separate field in the
capacity record. The earlier checked and whole-turn systems made
zero owner-specific writes. Each of the three new single fits made
two, as did the punctuation and span controls. There were no
writes on the matched negatives of either wording.

For a [post-study diagnostic](../experiments/results/focus_generic.json)
we manually replaced each possessive subject with “a [term]”.
This deliberately changes what the user asserts. AC3 now says
“a safnel can hold exactly 4 flutes”. This rewrite exists only
in the evaluator. It is never applied to chat. Generic wording
added 14 correct common definitions and 13 alternative definitions,
preserving both original field matches. The gain exceeded six.
The gap of three fell short of four.

| Generic subject, clean pairs /18 | Common | Alternative |
|---|---:|---:|
| Checked | 2 | 2 |
| Earlier whole-turn gate | 1 | 0 |
| Sentence punctuation | 7 | 5 |
| Learned span with earlier gate | 16 | 14 |
| Both checks | 16 | 13 |
| Both, single fits 11 / 23 / 47 | 17/14/16 | 13/13/13 |

The diagnostics do not imply that ignoring owners is safe. The
next test should separate a class definition, a fact about an
individual instance and a report from its speaker. Test two owners
of the same type with different limits and an explicit correction.
First establish what the symbolic store can represent with the
right addresses supplied.

## Reproduce

Use the [prior limit dependencies](DESIGN-limits.md#reproduce).
Training requires empty output paths. The original three new fits
took 37.5 seconds on the local GPU. Independent fits may change
hashes. The study replays all results with 27 pinned checkpoints.
Checks compare model states and predictions, block network access,
local generation and gradient updates, and keep the generic
counterfactual separate from the original results.

```powershell
python experiments/train_focus.py --device cuda
python -m unittest tests.test_focus
python experiments/focus_trial.py --development
python experiments/focus_trial.py --check
python experiments/focus_wording.py --check
python experiments/focus_wording.py --generic --check
```

The full AA/AB trial took 67 seconds and replay took 67 seconds.
The two AC checks took 11 seconds each. Warm first-reply p95 in
the first run was 15.52 ms for both checks versus 8.11 ms checked
and 6.60 ms for the earlier whole-turn gate, excluding loading.
Separately 431 targeted tests ran in 6.7 seconds. The minimal
environment ran 127 with 45 skips. Including object, definition,
claim and earlier limit replays those checks took 180 seconds.
This evidence covers development only. No release requirements
changed.
