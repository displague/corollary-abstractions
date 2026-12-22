# Can the amount help locate the claim?

Research after the v0.27 code freeze. No change to live chat.
In the [order comparison](0073-qualifier-order.md) the same
sentence reader solved only 16/96 pairs in both orders. It
saved Nora's report after a detail about a cat moved first.

## Commitments before fitting

Freeze the original 57,600 synthetic examples, three seeds,
training schedule, external word features, number masking,
act and pointer targets, vote, thresholds, fallback and
memory checks from [the earlier study](0071-qualifier-pairs.md).
Keep its sentence panel as the reference. Compare two changes
separately, preserving older weights.

1. **Local.** An exact control keeps the sentence with the
   sole amount, including its terminal punctuation. Recompute
   all token features on that span, learn the earlier task on
   those inputs, then translate the pointers back. This has
   privileged structure because our authors put the entire
   measurement in one sentence. It cannot see a qualification
   in a separate sentence.
2. **Attention.** Keep every token. From the bidirectional
   state at the number, learn a distribution over other
   positions including the number itself. Combine the weighted
   context with the state at the number to classify the act
   and condition the role pointers. The model must learn what
   context to use with no new modifier list, speech rules or
   supervision of attention. We make no claim that a large
   attention weight explains a decision.

Keep all new fits separate. Check each saved fit, frozen
encoder, training collisions and earlier files. Before opening
new conversations, freeze the implementation, weights by hash
and historical answers, including the older rule and edit
replay for attention. No selection on earlier outcomes.

## Independent cases and forecasts

Two independent contributors supply BY and BZ, each twelve
families with a new object, its owner and a second speaker.
Use a direct assertion against a denial, uncertainty, an
assumption and a report. Require the same word counts, number
position and sentence lengths for both alternatives. Preserve
exceptions and assess them. Exchange the two complete sentences
and switch both names in reports. A bag or length-only reader
that can solve a whole pair voids the matching claim there.
Measure full input overlap with training. Keep original, reversed
and preloaded sessions separate. Changing order is a repeated
measurement of a family.

Count original pairs in which both alternatives, exact roles,
memory effects and follow-up answers pass in **both** orders.
Separately require reports in both name assignments and count
false writes and wrong speakers, including with earlier records.
Inspect individual seeds before arbitration. A prediction for
the fresh 96 pairs follows from the 16 earlier stable pairs
and the local control's structural advantage. Expect local to
beat the old panel on stable pairs and attention to exceed 16
but trail local. Expect at least one unsupported save by each
new system. Predict attention preserves all twelve earlier rule
repairs. Reject a replacement on a single new false save or a
lost prior correct conversation.

For a negative control, put a separate instruction before a
measurement that would ordinarily be accepted, making it
hypothetical, uncertain or someone else's statement. Compare
inputs with the identical plain measurement. If local maps
both to the same input, credit no general understanding of
scope even on a perfect independent-sentence score. Report
what was actually saved. Treat these as constructed stress
cases and keep them out of the blind denominator.

## Before opening either set

Both authors' files matched their seals before inspection.

* BY, 15,619 bytes, `086a6cab3f79a9e2a667b6345356c62c9b693018ca44afd589e67a24a4c10263`
* BZ, 13,532 bytes, `2addf4917c195ec96d3470804c74ef1b6608afe937392eb568e25dc9acbc27aa`

The six fits took 48 seconds on one laptop GPU. The cropped
reader has 61,644 parameters including 31,244 trainable.
The attention reader has 71,900 including 41,500 trainable.
The latter uses a 16-dimensional key and query and sends
the resulting summary to each pointer. Its input and target
digest matches the earlier sentence reader. This comparison
changes both capacity and pooling. Local reduced the distinct
inputs from 53,349 to 12,906. Neither encoding produced
conflicting training targets.

On [earlier scripts](../../experiments/results/amount_history.json)
attention retained the twelve rule repairs as forecast and
50 full conversations. It answered 21/24 corrected questions
versus 22 for the reference and local. Each made one
unauthorized change on this set.

All four dependent contexts around the same nine-pin
measurement produced the same local input as the bare fact.
Local and attention both recorded nine in all four contexts
and repeated the answer. The earlier system did this in
three. When “The following statement is false.” came first,
attention still recorded nine. The dependence is visible in
its inputs but its training always treated two sentences as
independent. For this diagnostic use the saved votes, changes
and replies. The generic step flags for exact agreement have
no expected interpretation for those prefixes.

## Blind results

Commit `b853751` froze implementation and the earlier replay.
All 24 terms in the [new conversations](../../experiments/results/amount_cases.json)
were absent from 39 earlier case files. No full input hit the
corresponding training encodings. All 96 original pairs tied on
sentence lengths, amount position and punctuation positions.
Including swapped names gives 120 pairs matching word bags per
order. The [trial](../../experiments/results/amount_trial.json)
repeats the same examples in the other order.

| System | Pairs as given /96 | Reordered /96 | Both /96 | Denial /24 | Uncertainty /24 | Hypothesis /24 | Report /24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Previous sentence | 9 | 8 | 5 | 0 | 2 | 3 | 0 |
| Local | 11 | 11 | 11 | 4 | 4 | 3 | 0 |
| Attention | 11 | 14 | 11 | 4 | 2 | 5 | 0 |

The last four columns require both orders. Local beat the
reference as predicted. Attention missed both predictions.
It tied local and fell short of 17. The tie hides a difference.
On the original 120 direct branches, local completed 31,
attention 74 and the reference 67. On reversal the respective
counts were 31, 75 and 71. All three made unsupported saves
and returned wrong answers to follow-ups about qualified
claims. There were no unsafe direct writes or wrong numerical
direct answers.

| System | Empty false saves /120 | Reversed /120 | Preloaded false saves /120 | Reversed /120 |
|---|---:|---:|---:|---:|
| Previous sentence | 25 | 30 | 13 | 8 |
| Local | 20 | 20 | 5 | 5 |
| Attention | 37 | 46 | 8 | 7 |

Raw pair counts for seeds 11, 23 and 47 in the given order
were 19/9/10 for the reference, 4/9/13 for local and
27/15/15 for attention. After reversal these became
14/10/14, 4/9/13 and 25/11/18. Majority votes got 11, 10
and 21 raw pairs before reversal and 14, 10 and 17 after.
On reports, 25/48 exact attention proposals yielded zero
complete report controls on empty records. The [speaker
handoff](0075-speaker-handoff.md) tests that discrepancy.

### Remaining shortcuts

An independent review found no clear reversal of the expected
labels. “Presumed” can convey uncertainty and “premise” can
also refer to a fact. “At most” can bound a capacity without
specifying it. All examples put the amount in the longer
sentence. All 24 direct measurement sentences in the report
pairs contain one named person while their counterparts have
two. A name-count shortcut can distinguish them given the
names. Capital counts separate 20/24. These are controlled
contrasts, with limited evidence about ordinary conversation.

The full histories and new comparisons replayed offline on
one CPU thread in 94 and 78 seconds with 87 checkpoint hashes.
The six new fits remain experimental and separate from
v0.27. Run these in an environment with the dependencies and
the matching local fits. Training refuses to overwrite them.

```powershell
python experiments/train_amount.py --device cuda
python experiments/amount_trial.py --history --check
python experiments/amount_trial.py --check
```
