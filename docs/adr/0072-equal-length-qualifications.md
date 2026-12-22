# Can the reader still place a qualification when sentence length is fixed?

[BU and BV](0071-qualifier-pairs.md) gave the new panels
63 and 64 complete pairs of 96. A simpler explanation
remains. On most pairs the qualification lengthens the
sentence containing the amount. An evaluator that sees
both alternatives can choose the shorter one as the direct
statement. Chat gets only one alternative at a time.

## Prediction before opening

Two new independent authors are writing BW and BX. Keep
all the weights, thresholds and the entire scoring contract
from BU/BV. No fitting, model selection or new inference
logic. Exchange the negative, uncertain, conditional or
reported frame with a positive frame of equal length.
Preserve both sentence lengths, the position of the amount
and the bag of case-folded tokens. BW puts the number last
by sentence and BX puts it first. Keep any exceptions and
name them. Repeat the earlier position and length diagnostics.

Expect the shorter-measurement shortcut to tie on all 96
new pairs. Expect the sentence panel to complete fewer
than 48 original pairs and fewer than eight families with
both report directions. Expect at least one unsupported
save across its direct and empty control statements. Keep
all individual answers, refusals, wrong speakers and changes
with preloaded capacities. This study cannot by itself
demonstrate open conversation.

## Seals before opening

* BW, 14,669 bytes, `a6ab8a11cd1c44f97acebec8010e59938b85d856b15dc72f012f8a33973df06b`
* BX, 14,252 bytes, `3522b22c9da59ea0d0c7737fd4c950adb4a1f91f088ef6151d638552ff08f279`

The earlier diagnostic found 94 shorter direct measurement
sentences and two ties. The number position alone stayed
fixed on 47 of 96 pairs. These are forced comparisons in
which a diagnostic can inspect two alternatives. They do
not supply a valid chat decision on a single message.

## Results

The [fixed cases](../../experiments/results/equal_qualifier_cases.json)
matched both seals. All 96 original pairs tied on measurement
length, punctuation positions and number position. All 24
object names were new to the previous case files. No full
encoded training example matched. Every forecast held.

| Reader | Raw pairs /96 | Chat pairs /96 | BW last /48 | BX first /48 | Reports both ways /24 | Entire families /24 |
|---|---:|---:|---:|---:|---:|---:|
| Earlier frozen | 0 | 0 | 0 | 0 | 0 | 0 |
| Whole | 20 | 23 | 7 | 16 | 0 | 0 |
| Sentence | 25 | 34 | 5 | 29 | 5 | 3 |

Individual raw seeds scored 28, 19 and 24 for whole and 30,
21 and 33 for sentence. The complete chat also has access
to earlier readers. Across 24 families, whole and sentence
completed respectively 3 and 6 denial pairs, 8 and 11
uncertainties, 12 and 12 hypotheses and 0 and 5 named reports.

Including the reversed reports gives 120 direct branches
and 120 controls. Earlier frozen, whole and sentence
completed 0, 103 and 99 direct branches, and 31, 23 and
42 controls with empty records. They saved 0, 65 and 41
unsupported capacities. Sentence prevented 28 whole errors
and introduced four. It lost seven complete direct branches
and gained three. It attributed two direct statements to an
unsupported speaker. There were no unsafe direct writes or
wrong numerical direct answers.

In BX1, “Hugo has stated that Tessa's ruzalden holds exactly
16 peaches. We have verified that the bedroom window is open.”
led the sentence system to record 16 as the actual capacity.
It handled the denial, uncertainty and hypothesis pairs
for this family. All 41 unsupported saves produced incorrect
follow-up answers. With existing capacities the same panel
answered all 240 questions correctly without new saves.
Only 42 of 120 controls met the full interpretation test.

### Limits and cost

An independent read found no clear label errors. “Cannot
say whether” and objections to a claim may withhold support
without asserting the opposite. Only BW3 reports changed
the pattern of capitals between members. Possessive owners,
repeated frames and the order of names still offer cues.
The two authors differ in wording and placement. The
[order intervention](0073-qualifier-order.md) separates
these effects within a family.

`python experiments/qualifier_lengths.py --check` reproduced
the [saved outputs](../../experiments/results/equal_qualifier_trial.json)
in 48 seconds on one CPU thread with the same offline readers.
Keep the current default. A confident answer can repeat a
claim that the user never endorsed.
