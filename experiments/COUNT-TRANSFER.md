# Can the item reader learn which words are outside the list?

The [loss audit](COUNT-COVERAGE.md) found zero unanimous decodes on
the twenty opened positive questions, even with usability bypassed.
A seed labeled the setting and words after the requested category
as part of the list or target. Keep category evidence outside the
model. Test a change in what surrounding language the reader sees.

Before fitting, train three CNNs per treatment with the original
three seeds, optimizer, masked convolutions and eight epochs. Keep
all original 2,400 lessons. Copy their lists and query nouns into
a further 2,400 sentences with new invented nouns. Preserve all
lists, roles, decisions and counts across the new treatments.

1. Repeat the original context. This controls for extra steps.
2. Use 120 independently authored settings, questions, unsupported
   observations and unrelated requests. Reuse the original mixture
   of labels. Vary words both before and after the list.
3. **Select masked before fitting.** Repeat the diverse condition
   replacing a quarter of alphabetic, nonnumeric background tokens
   in new examples with fresh invented words. Context can now be
   unknown too. Keep the original decoder, verification and noun
   paths. Require all three fits to agree in ordinary Chat. No
   benchmark text, answers, special vocabulary or phrase rules.

Predict the selected reader gains at least two complete pairs
out of ten on the earlier writer over the original and repeated
models. Expect a loss against at least one earlier public result.
Compare strict numbers, unscored, new wrong numbers, first and warm
cost, script losses, full public tasks, sums and missing paths.
Keep comparisons of individual models separate from full Chat.

After freezing all fits, commission an independent writer to
produce 16 lists with two distinct category questions each, plus
eight refusal cases. Both positive questions share the exact same
list. Use new settings, two to four groups per category, familiar
nouns and at least eight lists with explicit trailing context.
Include a separate self-contained arithmetic problem among the
controls. Independently check the key only after capture. Report
overlap and keep unfamiliar or ambiguous readings. Predict at
least four supported pairs with both correct and supported by
the intended counts and source categories, and at least one lost
answer or false number. Include a second, two-turn presentation
as a test of memory, without changing any reader. Compare a shared
prompt Qwen on the ordinary one-message versions. This is an
independent component test, not sufficient for promotion.

Retain all checkpoints whether successful or not. The stronger
requirement is better coverage on like-for-like language problems
and complete independent histories without new false numbers.

After the first capture, the public system instruction elicited
Boolean endings on many counting questions. Keep that outcome.
As a separate sensitivity check, use the project's pre-existing
numeric word-problem prompt on all 40 cases. Predict more correct
answers and fewer Boolean endings. Keep both references and review
visible answers without model names or keys. Neither score changes
the selection or constitutes a replacement result.

Clarification on scoring. The requested arithmetic control has
a valid standalone answer, so the eight controls comprise seven
refusals and one positive. See [the results](../docs/adr/0132-inventory-context.md)
for the training conflict, failed predictions and review.
