# 0181. Expose the decision kernel independently of chat

## Before implementation

Both historical and lesson workers compile a private copy of
[adjudication](../../experiments/rust_executor/src/adjudication.rs).
Use one versioned library path for their actual decisions and
for conditional arithmetic and fact transitions. Keep the workers'
transport, historical proposals and user-visible selection unchanged.
Preserve all existing tests, but count identical executions once.
An external Rust caller should exercise the same operations with
no chat process, model or corpus. Recheck the lesson transport,
archived controls, proof correspondence and the prior C interface.

The prior independent audit of the [six frozen proposal streams](0169-historical-agreement.md)
is open evidence. Reproduce it before interpreting a reduction.
Among all 63 nonempty subsets we expect the unique smallest one
preserving all response-hash and typed-value fields per question
to retain v0.28, composed, Words and Open quorum. Expect both
agreement controls unchanged, but multiplicity of nonmissing
proposals changed on 1,358 of 1,750 questions. Check the LF pin
and all rows. Compare keeping six identities while sharing equal
entries with dropping two sources. Keep answer keys outside this
audit. This cannot establish a live speedup or eligibility. Keep
Open isolated. No reader is retired by this experiment.

The next client will use [competing source reports](0180-source-pairs.md).
Require distinct source addresses even on equal totals. A missing
premise or exhausted budget must never refute a queued alternative.
Require explicit evidence of elimination and verify the surviving
assignment and next turn. Separate structured input from any claim
to recognize which wording asserts a correction.
