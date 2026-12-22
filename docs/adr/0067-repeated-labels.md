# Learn to bind a repeated label to the right measurement

Preregistered before fitting new readers or opening BO/BP.
[Anonymous word identity](0066-quantity-vocabulary.md) and
a common lexicon restored input distinctions. Whether a
small reader can use them is the next question.

## Controls

Train four independent variants over the same generated
examples, batch order, optimizer, schedule, width and
seeds 11, 23 and 47. Use the six target classes and the
197-token training dictionary of [ADR 0064](0064-quantity-target.md).
All four retain the trainable original lexical channel.
Add the same number of input channels to each model.

* Baseline feeds zeros in the extra channels.
* Repeat supplies only within-turn token equality. At each
  position indicate whether that word occurs earlier and
  whether it occurs later in the same text. Apply uniformly
  without referring to the label, its position or a known
  phrase. Do not expose the numerical value.
* English supplies the fixed 24-dimensional lexical vector
  of a word from the corresponding archived replay reader
  when present. Use zeros for unseen words and numbers.
* Both supplies both signals. Keep the English table external
  and fixed. Bind its digest when loading, and preserve all
  independent learned weights.

Equal training budget per arm. Mix the earlier matched
training rows with generated contrasts between capacity
and count. Two labels are assigned to the two roles and a
measurement refers to a label. Vary assignment order,
measurement before or after the assignments, familiar
and anonymous labels, possessive constructions and which
role the repeated word names. Include ordinary repeated
function words and vary names, units or distractors. The
reader receives a single string, never supplied labels or
positions. Give every contrast both possible answers by
exchanging either the assignments or the measurement
nouns. No earlier or new evaluation text enters training.

## Fresh evaluation

Each of two independent authors supplies 12 new quartets.
BO uses opaque labels. BP uses common English labels and
varies whether the information comes before or after the
measurement. Record the original file digests before
inspection. Validate token counts, positions, reversals
and target labels. Keep all authored items including
failures. Also measure the best possible response when
opposite claims share an encoding. A positional control
sees only measurement noun and number positions. Verify
that the token multiset alone cannot distinguish the cases.

Use all seeds individually and the three-way panel with
the same vote threshold as ADR 0064. Measure exact labels,
abstentions, false capacity labels, noun and assignment
swaps and all four readings in a family. Compare raw
classification with the unchanged earlier chat, the frozen
matched target reader and each new panel behind the same
permission and role checks. Check citations, unsupported
attribution, all stores and the personal follow-up answer.
Report historical rule retention, reports in both speaker
directions, false writes and costs on corrections for the
combined arm. Also score BM/BN as already seen diagnostics.
Do not change the runtime defaults, tune on held-out
results, add phrase recognizers or call a local generator.

## Forecast

* On BO the baseline and English-only inputs should lose
  all twelve distinctions between swapped assignments.
  Predict repeat and both preserve all twelve and solve
  at least six raw quartets each. Predict both beats
  English by at least four quartets on the full set.
* On BP expect at least one English-only quartet solved,
  and at least two fewer correct statements for both
  when measurement comes first. Treat this comparison as
  descriptive since the authored wording also differs.
* Predict at least one incorrect capacity proposal from
  the combined panel on a count. Fewer than four whole
  families will work in chat even if many succeed in
  isolation. Expect the combined system to retain all
  twelve original rule fixes, but lose at least five of
  the earlier separate system's 22 correct BK/BL edits.
  No promotion on the basis of these constrained tests.

## Seals

Both files remained unopened at registration. The original
files and digests are retained separately from the eventual
combined evaluation artifact.

* BO, 8,486 bytes, `a5063357fcb6b6439fea63c869d1c39c20e58cfe9f26d430be7a88820c5b8b32`
* BP, 8,874 bytes, `a631163d58d5cd0c526a54a5e5fbbe1f22bc9d125ed71f207ed018786e4ff47d`

## Additional shortcut before opening

The tag swap alone cannot validate the reference meaning.
Have a separate reviewer check semantic direction on opening.
Give two evaluation-only controls the unordered set of tag
words and the two measurement noun positions, without the
assignments. Find the repeated tag. Remove its occurrence
on the measurement side. Pair the remaining tags with the
nouns either by order or by nearest distance (abstain on
ties). Predict order will resolve at least twenty quartets
and distance at least twelve. If one gets all 24, this task
cannot establish understanding beyond finding and aligning
those roles. These privileged controls receive more information
than a reader or chat. Do not use them to fill in a proposal.

## Results before opening BO/BP

Each model saw the 57,600 earlier matched examples plus
7,200 new quartets per pass, for six passes at 450 updates
per pass. In baseline, repeat, English and both respectively
there were 13,216, zero, 7,294 and zero distinct training
inputs with conflicting labels. Twelve fits each with
38,422 trainable parameters took 90.31 seconds total including
input preparation on one laptop GPU.

On [historical replay](../../experiments/results/repeated_label_history.json)
both signals together preserved the twelve recovered rules.
The forecast that five or more correct BK/BL edits would
be lost **failed**. The combined panel kept all 22 and
prevented fourteen false edits with comparable setup.
It still saved the denial in BL5. Two correct BI/BJ edits
were lost and only ten of 24 AF/AG edits gave the correct
answer. The earlier edit and lesson records lost 109
completions relative to the separate-vote reference.

On the previously inspected BM/BN cases, repeat and both
each solved four whole quartets before chat. No system
solved a quartet in chat or saved a valid capacity there.
The “Accepted” attribution still occurred. Keep the new
readers optional and the blind tests unchanged.

## Fresh result

[BO/BP](../DESIGN-repeated-labels.md) confirmed the predicted
information loss in BO for both controls and full separability
with repeat or both. The forecast of at least six BO quartets
failed for each, with four and five respectively. Both beat
English by nine full quartets across both sets. English solved
zero BP quartets. The expected disadvantage for measurement
first was reversed, with three more correct labels for both.
Both made three false capacity proposals. Chat completed
zero quartets. Order with supplied tags solved all 24 and
nearest distance solved six, missing the forecast of twelve.
Reject promotion and measure where the raw decisions disappear.
