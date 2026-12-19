# One ratio, two interpretations

Run `python experiments/scale_proof/check.py` from the repository root.
The checker runs the locally installed Elan toolchain
`leanprover/lean4:v4.32.2` directly, using only Lean core. Missing
installations stop the check without a download.

[Ratio.lean](Ratio.lean) proves that for every positive rational amount
`x`, volume `v`, amount multiplier `a` and volume multiplier `b`,
the updated ratio is positive and

```text
(x * a) / (v * b) = (x / v) * (a / b).
```

Interpret `x` as mass for density or as moles of solute for molarity.
For instance, doubling the amount and tripling the volume yields 2/3 of the
starting value. A concrete counterexample checks that swapping the quotient
to 3/2 would give the wrong result.

[check.py](check.py) supplies an independently written Lean type, checks
both named proofs against it and inspects their axiom reports. Lean must
reject two individually valid proofs at that same type. One exchanges the
two multipliers. The other requires the amount multiplier to exceed one,
which would exclude halving. The checker accepts only Lean's standard
`propext`, `Classical.choice` and `Quot.sound` dependencies.

This experiment assumes the formulas, the mapping of physical quantities
and their applicability to the material or solution. It checks rational
algebra only. It does not verify natural language, the Python calculator,
corpus records or any live answer, and it grants no graph status.
