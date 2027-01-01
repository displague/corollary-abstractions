# 0249. Lean checks claims inside the session

December 31, 2026. Registered before the code and before any new claim was read.

Lean has been used since August, through Python and Pantograph, by experiments. No chat
or API has ever reached it. "Prove that (a+b)^2 = a^2 + 2ab + b^2" gets no answer.

## What is built

A `proofs` skill in the Rust session.

1. Rust reads the claim into a small closed language: statements joined by and, or,
   not, if; whole or real numbers; sums, products and powers; comparisons; even, odd and
   divisible. Anything left over is a refusal.
2. Rust looks for a counterexample. It is exact, and it is shown.
3. Otherwise Rust writes the statement and a proof for Lean to check. Useful facts, such
   as "(a-b)^2 is not negative", are only suggestions. Lean decides.
4. The reply says how the claim was read, for which numbers, and that Lean checked it.

**Nothing a person types is ever given to Lean.** Lean code can run programs. Rust
writes every character from the parsed claim.

The pinned Lean is started directly, never through `elan`, which may download one. No
Mathlib. Claims about real numbers are proved for every ordered field, and the reals are
one. A proof counts only if Lean reports no axioms beyond its three standard ones.
Without Lean, a claim with no counterexample gets no verdict.

## It is installed only if

1. **Two new writers** (G and H, 50 claims each, opened once after the code is frozen):
   a verdict on at least 40%, and **no wrong verdict**. One wrong verdict stops it.
2. The gate and the benchmarks do not change.
3. A claim is answered within 10 seconds, and once answered is not run again in the
   same process.

I expect logic and identities to pass, and wording to cost more than proving.

## Result

The first try gave 1 wrong verdict in 100 and missed. The second gave 70 verdicts in
100 with none wrong, and is installed. See
[0250](0250-a-second-try-at-names-and-proofs.md).
