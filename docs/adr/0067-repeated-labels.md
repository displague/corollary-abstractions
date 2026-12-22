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
