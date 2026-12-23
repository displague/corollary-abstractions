/- Conditional cross-products for two positive unit ratios.
   A fractional intermediate is represented by its numerator p and
   positive denominator q. No rounding or divisibility of p by q is assumed. -/
namespace Corollary.ChainTransfer

def FractionHop (x a b p q : Nat) : Prop :=
  p * a = x * b * q

def FinalHop (p q c d y : Nat) : Prop :=
  y * q * c = p * d

def Chain (x a b c d y : Nat) : Prop :=
  y * (a * c) = x * (b * d)

theorem composition (x a b c d p q y : Nat) (hq : 0 < q)
    (h₁ : FractionHop x a b p q) (h₂ : FinalHop p q c d y) :
    Chain x a b c d y := by
  change p * a = x * b * q at h₁
  change y * q * c = p * d at h₂
  change y * (a * c) = x * (b * d)
  apply Nat.eq_of_mul_eq_mul_right hq
  calc
    y * (a * c) * q = (y * q * c) * a := by ac_rfl
    _ = (p * d) * a := by rw [h₂]
    _ = (p * a) * d := by ac_rfl
    _ = (x * b * q) * d := by rw [h₁]
    _ = x * (b * d) * q := by ac_rfl

theorem inverse (x a b c d y : Nat) (h : Chain x a b c d y) :
    Chain y d c b a x := by
  change y * (a * c) = x * (b * d) at h
  change x * (d * b) = y * (c * a)
  calc
    x * (d * b) = x * (b * d) := by ac_rfl
    _ = y * (a * c) := h.symm
    _ = y * (c * a) := by ac_rfl

theorem inverseFractionHop (x a b p q : Nat)
    (h : FractionHop x a b p q) : FinalHop p q b a x := by
  change p * a = x * b * q at h
  change x * q * b = p * a
  calc
    x * q * b = x * b * q := by ac_rfl
    _ = p * a := h.symm

theorem uniqueAnswer (x a b c d y z : Nat) (ha : 0 < a)
    (hc : 0 < c) (hy : Chain x a b c d y) (hz : Chain x a b c d z) :
    y = z :=
  Nat.eq_of_mul_eq_mul_right (Nat.mul_pos ha hc) (hy.trans hz.symm)

theorem exactQuotient (x a b c d : Nat) (hdiv : a * c ∣ x * (b * d)) :
    Chain x a b c d (x * (b * d) / (a * c)) :=
  Nat.div_mul_cancel hdiv

-- Conversely, the composed cross-product implies that there exists an
-- exact intermediate fraction, with a positive denominator.
theorem existence (x a b c d y : Nat) (ha : 0 < a)
    (h : Chain x a b c d y) :
    ∃ p q : Nat, 0 < q ∧ FractionHop x a b p q ∧ FinalHop p q c d y := by
  refine ⟨x * b, a, ha, rfl, ?_⟩
  change y * (a * c) = x * (b * d) at h
  change y * a * c = x * b * d
  simpa [Nat.mul_assoc] using h

-- 1 -> 3/2 -> 1, with the second ratio traversed inversely.
theorem fractionExample : Chain 1 2 3 3 2 1 :=
  composition 1 2 3 3 2 3 2 1 (by decide) (by unfold FractionHop; decide) (by unfold FinalHop; decide)

-- 1 -> 3/2 -> 5/2 has no natural-number final answer.
theorem rejectNonIntegral : ¬ ∃ y : Nat, Chain 1 2 3 3 5 y := by
  intro ⟨y, h⟩
  change y * 6 = 15 at h
  omega

theorem rejectWrongTransfer : ¬ Chain 1 2 3 3 2 2 := by
  unfold Chain
  decide

#print axioms composition
#print axioms inverse
#print axioms inverseFractionHop
#print axioms uniqueAnswer
#print axioms exactQuotient
#print axioms existence
#print axioms fractionExample
#print axioms rejectNonIntegral
#print axioms rejectWrongTransfer
end Corollary.ChainTransfer
