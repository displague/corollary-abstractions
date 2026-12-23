# 0141 • Does the speaker want a calculation now?

**Status** Accepted for offline comparison only. Follows [0140](0140-binding-quantities.md).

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

## Outcome

The classifier removed 415 of 416 early answers on the public
split. It lost four correct standalone answers. In [independent
conversations](../../experiments/ASKING.md#independent-conversations)
it got 73/96 request decisions and two of 28 solvable answers
right. Supplying the true decisions yielded only three. Preserve
the controls and the released reader. Diagnose calculation choices
before retraining.
