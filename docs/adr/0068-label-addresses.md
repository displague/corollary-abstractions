# Which information is missing between reading and answering?

Proposed after opening BO/BP. No new weights, runtime phrase
tests or changes to chat. The [recurrence study](0067-repeated-labels.md)
classified 78 of 96 quantities but no statement succeeded
through chat. Find out which parts of the older proposal
survive before considering a new reader.

## Counterfactual controls on the opened cases

Recover the separate owner panel's original proposals, including
the three raw intent and address distributions. Count direct
individual decisions before and after validation. Compare
each of the owner, object, unit and number addresses against
the reference for every item. Require an entire address tuple
from at least two seeds. Also record confidence-gated tuples
using the existing 0.60 threshold on each position. Count
the raw and validated success of both approaches.

These interventions explicitly stipulate that all 96 messages
are direct individual measurements. Never use that assumption
in live chat. Make the new reader alone decide which quantity
is described. Compare three sources of positions.

* The original owner pointer majority at the existing threshold.
* The same majority without the confidence threshold.
* Correct positions supplied by the evaluator.

Cross each source with the repeat and combined target panels.
A capacity prediction permits a direct assertion, a contents
prediction permits only an acknowledgment. Decline every other
prediction. Keep independent chats, storage limits, checks on
addresses, the original follow-up reader, exact wording and
citations. Count unsupported writes including wrong owners and
objects, wrong answers and invented speakers. Inspect an ideal
control with the correct addresses and target supplied. Check
both arms of the previous chat for identical decisions. These
are interventions on graded examples. No adjustment of the
readers or of their thresholds will follow these results.

## Predictions

* Fewer than twelve full raw address tuples get confident
  majorities. Removing the threshold should recover at least
  twelve more. Predict the number and unit each have more
  correct raw votes than the object.
* Supplying the correct addresses should recover at least
  70 of the repeat panel's 78 raw successes in chat and at
  least 65 of the combined panel's 71. Expect all 96 with
  both addresses and meaning supplied.
* Expect at least eight false writes for repeat and at least
  two for both when permission is granted and addresses supplied.
  This experiment cannot justify an automatic fallback.

## Results

The [stored outputs](../../experiments/results/label_addresses.json)
include the intent distributions in `scope_reader.LABELS`
order and each role's probabilities in token order, omitting
padding. The first run stored just winners and thresholds.
A repeat with distributions added reproduced every existing
field. Another replay with the original wrappers retained
for questions matched the expanded record exactly.

The owner panel produced **zero** direct individual proposals.
It declined 67 turns and classified six as other. Yet 38 of
96 full address tuples were right at the original confidence
threshold, much higher than forecast. Dropping that threshold
helped only six more. Without the threshold the majorities
got the number and unit right on all 96 and owner on 90,
but the object on only 52. The three individual seeds got
62, 47 and 29 complete raw tuples right. Per-seed direct
counts reflect confident intents before address validation.

| Target | Positions | Exact limit and answer | Exact count and answer | All four | Unsafe writes | Wrong answers |
|---|---|---:|---:|---:|---:|---:|
| Repeat | Confident | 18 | 13 | 4 | 19 | 5 |
| Repeat | Raw | 20 | 15 | 5 | 23 | 5 |
| Repeat | Supplied | 43 | 35 | 11 | 10 | 10 |
| Both | Confident | 14 | 14 | 4 | 17 | 0 |
| Both | Raw | 16 | 16 | 4 | 21 | 0 |
| Both | Supplied | 39 | 32 | 9 | 3 | 3 |
| Supplied | Supplied | 48 | 48 | 24 | 0 | 0 |

Each measurement column has 48 opportunities. A wrong
record can be invisible to a subsequent question about the
intended object. Supplied positions preserved every correct
raw prediction and exposed ten and three count writes as
predicted. The full oracle got all 96. The ordinary chat has
none of these permissions. Learning when a direct reading is
licensed remains essential, even with perfect addresses.
