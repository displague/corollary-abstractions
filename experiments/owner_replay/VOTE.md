# A single guarded call for three frozen readers

[The observer reader](../../docs/adr/0113-observer-roles.md)
still copies 133 scores per voter across the language boundary
and creates tensors for checks and voting. Hold weights, token
addresses, interpretations and every other part of Chat fixed.
Move validation, safe argmax selection and five independent
majority decisions into the existing Rust choice module. Return
the entire call to the frozen Python reference if any head of
any reader is unsafe or nearly tied. A split majority is a valid
abstention. A missing role is index zero.

Before measuring, predict that the new path will reproduce all
published transcript and observation digests for the word and
shape votes on both four-turn cohorts. Compare the native panels
to the three Python voters on synthetic lines and both authors'
messages. Include bad input, mask, nonfinite, small gaps,
missing roles, three-way splits and forced fallback. Reject on
any decision, answer or state mismatch. No change to ordinary
chat. Keep the old API and published results.

Time three alternating paired runs per cohort for the selected
word vote against the earlier path with Rust inference and
Python voting. Include full four-turn user and assistant work,
exclude setup, report reset separately, count calls and fallback.
Require lower warm median and p95 in every cohort and run and
predict at least a 15% median improvement in each. Also report
the time of repeated decisions on prepared tokens so we can
distinguish savings inside the component from user-visible gains.
These are opened histories, exclusively a correctness and cost
comparison. Keep lexical transfer and fresh blinded tests separate.
