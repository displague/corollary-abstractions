# 0138 • Does a message license a calculation?

**Status** Proposed for offline experiments. Follows [user observations](0137-observations.md).

## Context

Exact overlap retrieved every relevant source on the last writer
but also answered nine of ten unsupported questions. A question
about a sale is insufficient evidence for its proceeds. A report
can support a question about what was reported. Treating every
mention as a statement of fact collapses that distinction.

## Decision

Keep the frozen source selector, arithmetic and ordinary Chat
fallback. Give a small, independently replaceable classifier a
single choice on the selected source and current message. It can
permit a memory calculation or decline. A refusal can still leave
a current-message response to another reader. Score actual replies
and record which step made each decision. Test identity, order and
auxiliary question supervision against cheaper controls. Use the
same systems on changed and unchanged evidence. No writer label
or task metadata is supplied at runtime.

See [predictions, controls and protocol](../../experiments/INQUIRY.md)
and [native comparisons](../../experiments/INQUIRY-NATIVE.md).
Preserve independent fits. Exact ranking, arithmetic and addresses
remain external. Separate echo projection from the main comparison.
Do not replace an established reader, add a chat mode or modify
earlier releases on the strength of this small experiment.

## Risks

One binary judgment can mix up the scope of a report and the
identity of the actor. A different source might be preferable.
Another tool can already have produced a number. Word order and
speaker links are possible features, never proofs of support.
Record changes to script replies even at the same score.
