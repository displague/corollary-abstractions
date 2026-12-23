# 0140 • Learn which earlier quantities the question selects

**Status** Proposed for offline comparison. Follows [0139](0139-turn-programs.md).

## Problem

The [opened comparison](../../experiments/TURN-OPERANDS.md) found
109 wrong pairs despite selecting the right operation on stories
with three or four quantities. All 98 relevant screened stories
have distinct masked bodies. Each can be memorized without
reading the question. A different calculation can also yield a
correct number.

## Decision

Keep retrieval, evidence admission, exact execution and ordinary
chat intact. At the existing experimental memory calculation,
score every unordered pair. Each view marks the two proposed
positions. The trained model sees token order and cross-turn
links, never literal magnitudes, keys or task names. Use the
previous arithmetic vote on the requested pair. Compare learning
the operation as well. The [protocol](../../experiments/BINDING.md)
specifies matched controls, held questions, failures and timings.

Use three independently saved seeds. Compare batched Rust with
typed Torch and reproduce the previous wide reader before
interpreting gains. No promotion or changes to the release gate.

## Risks

A correct pair may follow from order, a repeated digit or shared
word alone. Changing the legal alternatives can affect a missing
vote. Unsupported requests can still produce valid calculations.
Keep evidence for rejected plans as well as answers. Test exact
roles, competing speakers, unrelated remarks, questions on the same
facts and missing quantities after freezing all conditions.
