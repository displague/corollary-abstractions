# Proof and semantic contract experiment

Predictions registered before invoking either proof checker:

- Lean 4.32.2 accepts a ratio relation on natural numbers, computes an exact
  answer when the numerator is divisible by the divisor, recovers the amount
  by division by the positive rate, and proves uniqueness for a positive
  divisor. The transfer theorem under a role-preserving relabelling checks.
- Replacing the amount in the transferred identity with the divisor, keeping
  the same premises and proof, fails the type check. A concrete positive
  example of the altered identity is false.
- AnTT checks transitions for a single fact slot with an externally supplied
  authorization type. Tentative proposal, dispute, clarification and
  conditional answer preserve the old fact. Explicit authorized assertion
  installs its payload.
- Changing the tentative branch or the conditional answer branch to write its
  payload fails the corresponding proof in a fresh cache. The proved AnTT
  kernel rechecks each valid theorem with no axioms or native extension.

The proof check tests an isolated model, with no lesson inputs or expected
answers. Role assignment, evidence, authority, clarification wording,
practical bounds (including integer overflow), and the correspondence between
Rust operations and these definitions require separate executable tests.
