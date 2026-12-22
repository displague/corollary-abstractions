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
