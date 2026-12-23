# 0141 • Does the speaker want a calculation now?

**Status** Proposed for offline comparison. Follows [0140](0140-binding-quantities.md).

## Problem

[With memory disabled](../../experiments/BINDING.md#open-diagnosis-before-changing-admission)
all 416 early numbers remained. A sentence may give a fact without
requesting an answer. A person may ask a clear question we cannot
answer. A single permission label confounds these two cases.

## Decision

Make one decision from the current message, before opening a new
word problem or using the experimental fallback. Keep the previous
evidence vote, pair ranking and operation selection. Preserve turns
in ordinary history even when there is no request. Leave active
word-problem changes to the existing reader and measure how often
that exception matters. Never suppress rate, expression, concept
or ordinary conversation tools. No change to normal Chat, the CLI,
corrected requests, model selection or release requirements.

## Risks

A question mark or turn position may solve a particular split
without reading the words. A late clarification can disappear if
we refuse to preserve earlier evidence. Some messages are corrections.
Counts on the [opened tasks](../../experiments/ASKING.md)
can identify regressions but cannot establish generalization.
