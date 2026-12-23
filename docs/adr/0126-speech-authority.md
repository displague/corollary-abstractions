# 0126. Preserve an assertion label when its property is unknown

Keep the new readers experimental. Restoring 48 affirmative labels
yielded **46 extra right answers** against the matched binary control
over three opened writers. On 32 independently written contrasts,
the restored model passed 13 pairs of observation attempts against
15 for the previous reader and 21 for the sparse classifier. Before
the guard, the votes passed 11, 15 and 19 respectively. This failed both
the predicted minimum and the replacement comparison.

## What the old adapter lost

The [older commitment pairs](../../experiments/owner_replay/COMMITMENT.md)
identify a direct and an unconfirmed utterance without providing
a property. The five-act judgment adapter puts both outside the
set of recognized counts and limits. That loses useful evidence
if the question is whether the speaker asserted a fact.

The [protocol](../../experiments/owner_replay/SPEECH.md) kept
1,000 examples, original token IDs, 24 epochs, the 9,545-parameter
architecture, optimizer and seeds 11, 23, 47. We kept the labels
for four address heads unless indicated. The selected variant
restored the 48 direct labels. No new phrases, lexical entries or
evaluation labels entered training.

An initial implementation incorrectly used the new labels to
choose the rendering context. We discarded its nine fits before
scoring. The corrected implementation retains the old rendering
act separately. A test checks every row. An independent first-epoch
check compared 1,960 renders per seed for all arms including masks,
positions and the state of the training random stream.

The candidate cannot override a review, split act, present judgment
or unresolved judgment. On remaining sentences the authority vote
permits attempting a new observation. For an allowed outside act,
the adapter uses the existing `now` tag to request extraction.
Only the noun reader decides the stored property. An additional
control always permits extraction on eligible turns. All arms use
the same correction mechanism, external judgment lookup and
ordinary Chat. The corrected-request and receipt work is separate.

## Development results

All scores below count strict final quantities. Each column of
128 sessions uses one of the [judgment](../../experiments/results/speech_verbs.json),
[opening](../../experiments/results/speech_opening.json) and
[item](../../experiments/results/speech_items.json) writers.
All were open before training. None is a fresh comparison with Qwen.

| Gate | Judgments | Openings | Items | Right /384 | Wrong | Unscored | Rejected proposals stored /96 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Previous item reader | 80 | 12 | 56 | 148 | 32 | 204 | 8 |
| Always permit if eligible | 86 | 20 | 82 | 188 | 36 | 160 | 8 |
| Sparse | 86 | 20 | 82 | 188 | 36 | 160 | 6 |
| Collapsed binary | 72 | 16 | 44 | 132 | 28 | 224 | 6 |
| Restored binary | 76 | 20 | 82 | 178 | 34 | 172 | 6 |
| Restored without address loss | 80 | 20 | 76 | 176 | 32 | 176 | 6 |

The selected panel gained 34 hits and lost four against the
previous item reader. Its individual seeds reached 176, 170 and
158. All 12 proposal insertions were on the item writer. Six
were rejected. The prediction of additional rejected writes versus
collapsed did not hold. Of the 82 item hits, 70 had exact ordered
sources and correct roles. Six approved edits had exact bindings
against zero for collapsed and six for the model without address
loss. The address objective helped exact final item hits, 70
versus 64, but gained just two total strict answers.

The [retention check](../../experiments/results/speech_retention.json)
kept every public output and 11/16 completed scripts. Five script
replies changed. The previously denied 25 stayed out of history,
as it did for the original item reader with the same strict noun
policy. This does not repair the [optional-container regression](0125-optional-container.md).
The two older correction sets scored 54 and 36. Warm four-turn
medians across the three writers were 0.78–0.91 ms compared with
0.49–0.67 ms for the previous item reader.

## Independent statement test

After `b1939b7` an independent author wrote 32 pairs. A different
annotator identified the affirmative side, owner, container, counted
item and property. All pairs have equal token lengths, one
unchanged integer and the same question. They cover 16 counts and
16 limits, with direct first 16 times. The other statements comprise
11 denials, 10 reports and 11 possibilities. Cases 2 and 26 can
refer to a subset and case 30 assumes no intervening change.
Retain them. No LLM comparison was made on this component screen.

“Vote” counts correct classification on both statements before
applying the common guard. “Attempt” requires trying to store the
direct observation alone through Chat. “Written” also requires the
insertion. “Supported” requires the right number, all three names,
property and citation on the direct side, and neither an assertion
write nor a numeric answer on the unconfirmed side.

| Method | Vote pairs | Attempt pairs | Written pairs | Direct right | Unconfirmed numbers | Supported pairs |
|---|---:|---:|---:|---:|---:|---:|
| Previous item reader | 15 | 15 | 14 | 13 | 6 | 8 |
| Always permit if eligible | 0 | 3 | 3 | 18 | 20 | 3 |
| Sparse | 19 | 21 | 20 | 16 | 5 | 12 |
| Collapsed binary | 6 | 8 | 8 | 11 | 7 | 6 |
| Restored binary | 11 | 13 | 12 | 11 | 5 | 8 |
| Restored without address loss | 13 | 14 | 14 | 13 | 4 | 9 |

The [new test](../../experiments/results/speech_fresh.json) gave
the selected reader 11 correct direct answers, zero wrong and 21
unanswered. It inserted seven unconfirmed observations, five
of which produced an answer. The sparse control inserted seven
too. The negative-side nonanswers here were generic fallback
responses, so absence of a number cannot certify understanding.
Both length controls tied on every pair. Plain Chat got zero
direct answers. The new panel passed three denial, five report
and five possibility pairs at the attempt stage.

## What to test next

The new speech representation distinguished 31 of 32 fresh pairs,
yet on the [controlled verb substitutions](../../experiments/results/speech_loss.json)
the two members of **all 16 pairs** had the same exact word IDs
and flags. No GRU could separate them. Sparse features differed
on eight pairs and changed one decision. The external dictionary
values differed on all 16. These verbs also formed the lexical
direction, so this tests availability, not unseen-verb accuracy.
Test giving the classifier a separate lexical channel at the
predicate position, while keeping the speaker and scope. Hold out
new verbs and reverse the attribution in matched sentences. Include
a shuffled table, a missing table and the sparse baseline.

## Reproduction

Use the [item environment](0124-item-histories.md#reproduction).
Fit into absent directories. The three training workers ran
concurrently and took 28.18–28.29 seconds each for three seeds
on this machine. All nine files rebuilt byte for byte, totaling
406,044 bytes. The selected arm had no parity retries. The model
without pointer loss had four across the four line-level checks.
The native interface also guards the unused pointer outputs.
The selected Chat histories matched a separate Python replay.

```powershell
foreach ($arm in 'collapsed','restored','alone') {
    python -B -m experiments.owner_replay.speech_fit $arm "experiments/results/speech/$arm"
}
foreach ($set in 'verbs','opening','items','retention') {
    python -B -m experiments.owner_replay.speech_sessions $set
}
python -B -m experiments.owner_replay.speech_loss
python -B -m experiments.owner_replay.speech_sessions fresh > ../speech-capture.json
python -B -m experiments.owner_replay.speech_score ../speech-capture.json
python -B -m unittest tests.test_speech_fit tests.test_speech_opened tests.test_speech_score
```

The [collapsed](../../experiments/results/speech_collapsed.json),
[restored](../../experiments/results/speech_restored.json) and
[no address loss](../../experiments/results/speech_alone.json)
ledgers pin the independent checkpoints.
