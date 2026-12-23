# Lesson adjudicator proof contracts

The predictions are in [PLAN.md](PLAN.md). No lesson cases, labels or expected
answers were read to produce these contracts.

## Mathematical transfer

[RateTransfer.lean](RateTransfer.lean) uses the natural number relation
`Ratio n m d y := y * d = n * m`. Given exact divisibility, `exactQuotient`
establishes the relation for the computed quotient. `computedInverse`
recovers the amount by multiplying the quotient by the divisor and dividing
by the positive rate. `uniqueAnswer` and `uniqueQuotient` prove that the
divisor's positivity ensures a unique satisfying answer.
`positiveQuotient` establishes positivity of the exact computed result
when the amount and rate are positive. These theorems state the required
premises directly.

`transfer` checks the equality under explicitly corresponding amounts,
rates, divisors and answers. The concrete witness `positiveExample` satisfies
the intended relation, and `rejectWrongTransfer` proves the false identity
that would result if the amount were replaced by the divisor in that witness.

Lean 4.32.2 accepted all nine proofs. The arithmetic proofs invoking the
library's division facts depend on propositional extensionality
(`propext`). The checked uniqueness theorem, transfer, and witnesses require
no axioms. The erroneous relabelling mutation failed in `transfer`.

## Semantic contract

[Lib.antt](Lib.antt) defines `Decision Fact Permit` for one fact slot. Its
index `Permit : Fact → Type 0` associates authorization with an exact fact.
`nextFact` takes the previous fact and decision, returning the new fact:

| Decision | Statement | Next fact |
|---|---|---|
| Tentative proposal | `tentativeKeeps` | Previous |
| Dispute between two proposals | `disputeKeeps` | Previous |
| Clarification of a proposal | `clarificationKeeps` | Previous |
| Conditional answer under a premise | `conditionalKeeps` | Previous |
| Explicit assertion with a witness `Permit p` | `assertionWrites` | Payload `p` |

AnTT elaborated all seven declarations from a fresh cache, and
`antt-core --kernel proved` checked 179 items and displayed the five
contract statements with no axioms or native extensions. The mutations
changing the tentative and conditional branches to return their payload
instead were each rejected at the relevant no-write theorem.

The authorization family is external to the policy. The theorem describes
one fact slot. It does not establish how the runtime recognizes assertions
and grants authority or cover multi-fact transactions, provenance, concurrent
state and the binding/adjudication policy. These need executable
correspondence tests.

## Replay and evidence

Run from the repository root with Python and the locally installed Lean
toolchain:

```powershell
python experiments/lesson_proof/check.py lean
wsl sh -lc 'python3 experiments/lesson_proof/check.py antt --antt-root "$HOME/.cache/corollary/antt-3237c149/antt"'
```

The driver runs checks in new temporary directories and verifies the Git pin
and the exact known AnTT binary digests from the earlier
[AnTT pilot](../antt/results.json). It makes no downloads. Source and mutation
digests refer to UTF-8 text with LF line endings. The result files preserve
the statements, exit codes, tool provenance and process timings:
[lean-results.json](lean-results.json) and [antt-results.json](antt-results.json).
An optional `--output` argument writes a new JSON record.

The valid Lean check took 458 ms. The AnTT fresh check and proved kernel
recheck took 49 ms and 15 ms respectively. These are single warm-machine
observations including process startup, separate from inference timing.
Initial checks exposed a missing Lean term unfolding for the witness and
an undetermined AnTT authorization argument. Both were made explicit and
the full fresh checks were rerun. The measured proof checks apply only to
the final sources.

The artifacts are proof-level reference definitions. Applying them to a Rust
adjudicator requires exact checked integer multiplication and division, a
role binding that preserves the predicates, and a review/write operation
mapping whose effects agree with `nextFact` for every modeled decision.
