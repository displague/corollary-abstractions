# 0139 • Which operation did the question request?

**Status** Accepted for experiments only. Follows [0138](0138-inquiry.md).

## Problem

An earlier arithmetic reader guessed the sentence boundary. Even
after finding and admitting a correct message, it lost eight of
19 calculations. A missing request, a missing operand and a
different operation can all change what Chat should say.

## Decision

At the same optional Chat fallback, hold the overlap selector,
ordered evidence vote and exact executor fixed. Compare arithmetic
on the actual turn boundary, the earlier inferred boundary, hidden
requests and a constant operation. Train a small convolutional
reader on screened word problems and paired requests referring to
the same quantities. Test whether the request and cross-turn
identity matter on independent questions. Keep eligibility and
the program distinct. Neither the operation nor the task name is
supplied to the reader. Learn from text, retain literal addresses
and use exact execution outside the weights.

Evaluate an optional Rust implementation against typed CPU Torch
including conversions and rejected calls. Preserve every fit,
all prior studies, ordinary chat behavior and the release gate.
See the [registered protocol](../../experiments/TURN-PROGRAMS.md).

## Risks

The source alone can predict every operation in some corpora.
Synthetic wording, program frequency, quantity magnitude and
template repetition can provide shortcuts. Earlier tools can
preempt the fallback. Even a correct number can come from the
wrong turn. Judge full sessions, changed replies, wrong numbers
and the number of explicit refusals with every system.

## Outcome

On [48 blind sessions](../../experiments/TURN-PROGRAMS.md#the-fifth-writer),
full gave 14/40 supported answers, down from 21 for the earlier
actual boundary. Unsupported numbers fell from six to five and
premature ones from 14 to two. Only one pair succeeded when just
the operation changed on a common source. Retain the old behavior.
Keep the [qualified Rust kernel](../../experiments/TURN-NATIVE.md)
available to research readers. It saved 21.9% over 288 sessions
with identical decisions, evidence and replies. The fallback
guard remains necessary on the public split. Next vary operation
and requested amounts independently with executable distractors.
