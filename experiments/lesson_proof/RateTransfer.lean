/- Exact ratios in natural numbers, conditional on a supplied role binding. -/
namespace Corollary.Lesson

def Ratio (n m d y : Nat) : Prop := y * d = n * m

theorem exactQuotient (n m d : Nat) (hdiv : d ∣ n * m) :
    Ratio n m d (n * m / d) :=
  Nat.div_mul_cancel hdiv

theorem inverseAmount (n m d y : Nat) (hm : 0 < m)
    (h : Ratio n m d y) : y * d / m = n := by
  change y * d = n * m at h
  rw [h, Nat.mul_div_cancel n hm]

theorem computedInverse (n m d : Nat) (hm : 0 < m)
    (hdiv : d ∣ n * m) : (n * m / d) * d / m = n :=
  inverseAmount n m d (n * m / d) hm (exactQuotient n m d hdiv)

theorem uniqueAnswer (n m d y z : Nat) (hd : 0 < d)
    (hy : Ratio n m d y) (hz : Ratio n m d z) : y = z :=
  Nat.eq_of_mul_eq_mul_right hd (hy.trans hz.symm)

theorem uniqueQuotient (n m d y : Nat) (hd : 0 < d)
    (hdiv : d ∣ n * m) (hy : Ratio n m d y) : y = n * m / d :=
  uniqueAnswer n m d y (n * m / d) hd hy (exactQuotient n m d hdiv)

theorem positiveQuotient (n m d : Nat) (hn : 0 < n) (hm : 0 < m)
    (hdiv : d ∣ n * m) : 0 < n * m / d := by
  apply Nat.pos_of_ne_zero
  intro hzero
  have heq := exactQuotient n m d hdiv
  change n * m / d * d = n * m at heq
  rw [hzero, Nat.zero_mul] at heq
  exact (Nat.ne_of_gt (Nat.mul_pos hn hm)) heq.symm

-- A binding from a second vocabulary must preserve each semantic role.
-- This transfers only the conditional identity, not the choice of a binding.
theorem transfer (n m d y amount rate divisor answer : Nat)
    (ha : amount = n) (hr : rate = m) (hv : divisor = d)
    (hy : answer = y) (h : Ratio n m d y) :
    answer * divisor = amount * rate := by
  simpa [ha, hr, hv, hy, Ratio] using h

theorem positiveExample : Ratio 6 4 3 8 := by
  change 8 * 3 = 6 * 4
  decide
theorem rejectWrongTransfer : ¬ (8 * 3 = 3 * 4) := by decide

#print axioms exactQuotient
#print axioms inverseAmount
#print axioms computedInverse
#print axioms uniqueAnswer
#print axioms uniqueQuotient
#print axioms positiveQuotient
#print axioms transfer
#print axioms positiveExample
#print axioms rejectWrongTransfer
end Corollary.Lesson
