import Init.Data.Rat.Lemmas

/-!
For a homogeneous material or solution, take the formula amount / volume
as given. The scaling result is conditional on these mathematical inputs.
The positivity conclusion uses all four hypotheses. In particular, a
totalized rational division by zero cannot masquerade as a positive result.

Predictions before running Lean: the two specializations check against the
independent contracts in check.py. Reversing the factor quotient or requiring
a numerator multiplier above one must each fail the original contract.
-/

namespace Scaling

theorem ratio (x v a b : Rat) (hx : 0 < x) (hv : 0 < v) (ha : 0 < a) (hb : 0 < b) :
    0 < (x * a) / (v * b) ∧ (x * a) / (v * b) = (x / v) * (a / b) := by
  constructor
  · exact Rat.mul_pos (Rat.mul_pos hx ha) (Rat.inv_pos.mpr (Rat.mul_pos hv hb))
  · rw [Rat.div_def, Rat.inv_mul_rev, Rat.div_def, Rat.div_def,
        Rat.mul_assoc x a, ← Rat.mul_assoc a, Rat.mul_comm (a * b⁻¹) v⁻¹,
        Rat.mul_assoc x v⁻¹]

theorem density (mass volume massFactor volumeFactor : Rat)
    (hm : 0 < mass) (hv : 0 < volume) (ha : 0 < massFactor) (hb : 0 < volumeFactor) :
    0 < (mass * massFactor) / (volume * volumeFactor) ∧
    (mass * massFactor) / (volume * volumeFactor) =
      (mass / volume) * (massFactor / volumeFactor) :=
  ratio mass volume massFactor volumeFactor hm hv ha hb

theorem molarity (moles volume moleFactor volumeFactor : Rat)
    (hn : 0 < moles) (hv : 0 < volume) (ha : 0 < moleFactor) (hb : 0 < volumeFactor) :
    0 < (moles * moleFactor) / (volume * volumeFactor) ∧
    (moles * moleFactor) / (volume * volumeFactor) =
      (moles / volume) * (moleFactor / volumeFactor) :=
  ratio moles volume moleFactor volumeFactor hn hv ha hb

-- A reversed multiplier cannot describe even the unit starting state.
example : ((1 : Rat) * 2) / (1 * 3) ≠ (1 / 1) * (3 / 2) := by decide +kernel

end Scaling
