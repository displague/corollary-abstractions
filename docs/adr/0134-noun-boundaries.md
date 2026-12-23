# 0134. Which words should the dictionary see?

Status: diagnostic and experimental. No default change.

The [adjacent-turn test](0133-source-counts.md) admitted only
three of 24 correct answers with complete supporting phrases.
“Plastic cups” could become “plastic” before the reader reached
the category. We separated three questions. Can the right words
recover the relationship? Can a tiny model select them? Does the
complete conversation improve on each writer and on public tasks?

## Supplying every source and target phrase

The [registered grid](../../experiments/NOUN-PROJECTION.md)
crossed five item and five target projections on the same opened
data. A match requires the intended inclusion of **each** group
and a correct sum. Lookups consider possible senses. The labels
supply spans and groups here, so these are diagnostic results.

| Lookup on items and targets | First matches /32 | First pairs /16 | Second matches /24 | Second pairs /12 |
|---|---:|---:|---:|---:|
| Whole phrase | 22 | 10 | 3 | 1 |
| First word | 16 | 5 | 3 | 0 |
| Last word | 27 | 12 | 22 | 10 |
| Longest known suffix | 27 | 12 | 22 | 10 |
| Whole else supplied head | 27 | 12 | 22 | 10 |

The [results](../../experiments/results/noun_projection.json)
met the predictions. Suffix lookup gained nine complete pairs on
the second writer and left four unresolved on the first. Changing
the target alone recovered one additional pair on the second.
The last word tied the supplied annotation on totals despite
calling three different bars of soap counts of soap. Counting
units and category membership need separate verification.

The [32 independent compounds](../../experiments/noun_compounds.json)
show why this shortcut cannot establish meaning. Looking up whole
phrases supported 11 of 16 true relations, falsely supported zero
of 16 counterexamples and abstained on 21. Suffix lookup got the
same 11, wrongly classified a rubber duck as a bird and a dust
bunny as a mammal, and abstained on 19. Last word alone got 11
and endorsed nine false relations. The first word got one and
endorsed three. The prediction of a false endorsement held. No
missing path is evidence against a relation.

## Using the frozen grammar readers

The [separate head probe](../../experiments/owner_replay/HEADS.md)
gave the original counted-noun networks only an integer and the
supplied phrase. The modified majority found 72/81 and 53/63
heads versus 81 and 60 for the last word. It found the three
soap units but missed ten singular heads on the second writer.
The 144 occurrences used only five and nine distinct encoded
inputs within the respective writers. No such input required
two different positions within a writer. The failures are real,
but the nominal sample size overstates the diversity. Native and
Torch predictions matched across the twelve fits.

## Asking Chat to read the spans

The [boundary experiment](../../experiments/BOUNDARY-COUNTS.md)
kept the same three inventory fits, one preceding user message,
Chat fallback and pinned external dictionary as 0133. A majority
must select a tag for every token. Tags supply the actual item
and target phrases. On split turns quantities and items must come
from the source message and the category from the question.
The [implementation](../../experiments/boundary_counts.py)
keeps both the original words and what it looked up. It writes
no facts. The two writers are now open and no new reference run
was made. This measures regression and recovery only.

| Two-turn treatment | First right / wrong / unscored | First supported / pairs | Second right / wrong / unscored | Second supported / pairs |
|---|---:|---:|---:|---:|
| Earlier 0133 | 17 / 2 / 13 | 15 / 5 | 6 / 3 / 15 | 3 / 1 |
| Learned spans, whole | 9 / 2 / 21 | 9 / 1 | 4 / 0 / 20 | 3 / 1 |
| Learned spans, last | 10 / 3 / 19 | 10 / 1 | 13 / 2 / 9 | 8 / 2 |
| Learned spans, suffix | 10 / 3 / 19 | 10 / 1 | 13 / 2 / 9 | 8 / 2 |
| Suffix without history | 0 / 0 / 32 | 0 / 0 | 0 / 0 / 24 | 0 / 0 |

For support we check the source utterance, full phrases, quantities,
inclusions, total and the actual paths for the chosen lookup terms.
The new test permits projection. A supported trace documents what
was used and can still hide a unit or sense error.
The selected suffix reader lost four supported pairs on the first
writer as expected but gained only one on the second, missing
the prediction of two. It read a toy train as a train and counted
three wooden chairs as musical instruments. Joining the messages
gave 11 and 13 correct. Removing the source gave zero. The
reader gave premature numbers on six first-writer sessions but
none on the second. It answered one of seven unsupported
first-writer questions and two of twelve on the second. It still
assigned shirts to the wrong owner and inferred tickets sold
from prices. The older negation control still elicited 18.

## Every public change

The [complete replay](../../experiments/results/boundary_counts.json)
checked all 1,750 prompts and 16 scripts. Selected got 693 right,
122 wrong and 935 unscored. Of the earlier 99 additional public
errors, **three became correct, 72 became unscored and 24 remained
wrong**. It also introduced 17 new errors. It gained six correct
answers and lost 36 versus 0133. Relative to default, it gained
176 correct, meeting the prediction, and introduced 41 wrong
numbers, exceeding the predicted limit of 25. It got 173/250 on
object counting and 20/1,000 on SVAMP, still behind the shared
[Qwen language reference](0124-item-histories.md#retention-and-resources)
at 358/1,250. Plain Chat still handles the 500 formal expressions.
One catalog reply changed, and the same 11 scripts completed.

Across public responses native and Torch medians were 0.891 and
1.217 ms. Across the newer writer's two-turn sessions they were
0.899 and 1.408 ms. All recorded answer and evidence digests
matched. Five native forwards retried in 4,170 during the selected
public, script and two-writer evaluation including older controls.
The second public replay added transition counts with unchanged
outcomes. Keep these measurements separate from cold startup.

## Reproduction

Use the [previous prerequisites](0133-source-counts.md#reproduction)
and [counted-role fits](0121-counted.md). The trials need no new
weights. Compare outputs excluding timing.

```powershell
python -B experiments/noun_projection.py
python -B -m experiments.owner_replay.span_heads
python -B experiments/boundary_replay.py
python -B -m unittest tests.test_boundary_counts tests.test_span_heads
```

Next distinguish a category question from an observation, a price
or a change of ownership. Test unambiguous typed composition
against new minimal contrasts where a modifier reverses a relation.
Retain both old writers and report when a wrong number merely
becomes an abstention.
