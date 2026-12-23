/- Two source-addressed measurements for two supplied owner bindings.
   The direct/converted choice belongs to the measurement, independent of
   the assignment. Positive common rate r converts one source unit to r targets. -/
namespace Corollary.GeneralizedMixed

structure Address where
  turn : Nat
  start : Nat
  finish : Nat

structure Measurement where
  source : Address
  amount : Nat
  usesRate : Bool

structure Claim where
  person : Address
  source : Address
  amount : Nat
  usesRate : Bool

def factor (r : Nat) (usesRate : Bool) : Nat :=
  if usesRate then r else 1

def calculate (r : Nat) (person : Address) (m : Measurement) : Claim :=
  ⟨person, m.source, m.amount * factor r m.usesRate, m.usesRate⟩

def assign (r : Nat) (p q : Address) (a b : Measurement) (reverse : Bool) : Claim × Claim :=
  if reverse then (calculate r p b, calculate r q a)
  else (calculate r p a, calculate r q b)

def payload (c : Claim) : Address × Nat × Bool :=
  (c.source, c.amount, c.usesRate)

theorem fixedOwners (r : Nat) (p q : Address) (a b : Measurement) (reverse : Bool) :
    (assign r p q a b reverse).1.person = p ∧
    (assign r p q a b reverse).2.person = q := by
  cases reverse <;> exact ⟨rfl, rfl⟩

theorem permutation (r : Nat) (p q : Address) (a b : Measurement) (reverse : Bool) :
    payload (assign r p q a b (!reverse)).1 = payload (assign r p q a b reverse).2 ∧
    payload (assign r p q a b (!reverse)).2 = payload (assign r p q a b reverse).1 := by
  cases reverse <;> exact ⟨rfl, rfl⟩

theorem sameTotal (r : Nat) (p q : Address) (a b : Measurement) (reverse : Bool) :
    (assign r p q a b (!reverse)).1.amount + (assign r p q a b (!reverse)).2.amount =
    (assign r p q a b reverse).1.amount + (assign r p q a b reverse).2.amount := by
  cases reverse <;> exact Nat.add_comm _ _

theorem distinctBindings (r : Nat) (p q : Address) (a b : Measurement) (reverse : Bool)
    (hsource : a.source ≠ b.source) (eq :
      assign r p q a b reverse = assign r p q a b (!reverse)) : False := by
  have h := congrArg (fun pair : Claim × Claim => pair.1.source) eq
  cases reverse
  · exact hsource h
  · exact hsource h.symm

-- Equal numerical values cannot erase the distinguishing provenance.
theorem distinctAtEqualValue (r : Nat) (p q : Address) (a b : Measurement)
    (reverse : Bool) (hsource : a.source ≠ b.source)
    (_ : a.amount * factor r a.usesRate = b.amount * factor r b.usesRate) :
    assign r p q a b reverse ≠ assign r p q a b (!reverse) :=
  distinctBindings r p q a b reverse hsource

theorem ownerDistinction (r : Nat) (p q : Address) (a b : Measurement)
    (reverse : Bool) (howner : p ≠ q) :
    (assign r p q a b reverse).1 ≠ (assign r p q a b reverse).2 := by
  intro eq
  have h := congrArg Claim.person eq
  cases reverse <;> exact howner h

theorem firstSourceLocal (r : Nat) (p q : Address) (a b a' : Measurement) (reverse : Bool) :
    if reverse then (assign r p q a b reverse).1 = (assign r p q a' b reverse).1
    else (assign r p q a b reverse).2 = (assign r p q a' b reverse).2 := by
  cases reverse <;> rfl

theorem secondSourceLocal (r : Nat) (p q : Address) (a b b' : Measurement) (reverse : Bool) :
    if reverse then (assign r p q a b reverse).2 = (assign r p q a b' reverse).2
    else (assign r p q a b reverse).1 = (assign r p q a b' reverse).1 := by
  cases reverse <;> rfl

theorem directRateLocal (r r' : Nat) (p : Address) (m : Measurement)
    (h : m.usesRate = false) : calculate r p m = calculate r' p m := by
  cases m with
  | mk source amount usesRate =>
    change usesRate = false at h
    cases usesRate
    · rfl
    · cases h
theorem factorPositive (r : Nat) (usesRate : Bool) (hr : 0 < r) :
    0 < factor r usesRate := by
  cases usesRate
  · exact Nat.zero_lt_one
  · exact hr

-- Exact inverse in relational form avoids rounding. The proposed input
-- is valid iff multiplication by the supplied factor gives the output.
theorem inverseUnique (r : Nat) (p : Address) (m : Measurement) (z : Nat)
    (hr : 0 < r)
    (h : z * factor r m.usesRate = (calculate r p m).amount) :
    z = m.amount :=
  Nat.eq_of_mul_eq_mul_right (factorPositive r m.usesRate hr) h

-- Valid divisibility supplies an exact quotient. No rounding is involved.
theorem divisibleOutput (r : Nat) (p : Address) (m : Measurement) :
    factor r m.usesRate ∣ (calculate r p m).amount :=
  ⟨m.amount, Nat.mul_comm _ _⟩

theorem inverseExistence (r : Nat) (p : Address) (m : Measurement) (hr : 0 < r) :
    ∃ z : Nat, z * factor r m.usesRate = (calculate r p m).amount ∧
      (∀ w : Nat, w * factor r m.usesRate = (calculate r p m).amount → w = z) := by
  exact ⟨m.amount, rfl, fun w h => inverseUnique r p m w hr h⟩

theorem inverseAssignments (r : Nat) (p q : Address) (a b : Measurement)
    (reverse : Bool) (hr : 0 < r) (z w : Nat)
    (hz : z * factor r (assign r p q a b reverse).1.usesRate =
      (assign r p q a b reverse).1.amount)
    (hw : w * factor r (assign r p q a b reverse).2.usesRate =
      (assign r p q a b reverse).2.amount) :
    z = (if reverse then b else a).amount ∧
      w = (if reverse then a else b).amount := by
  cases reverse
  · exact ⟨inverseUnique r p a z hr hz, inverseUnique r q b w hr hw⟩
  · exact ⟨inverseUnique r p b z hr hz, inverseUnique r q a w hr hw⟩
#print axioms fixedOwners
#print axioms permutation
#print axioms sameTotal
#print axioms distinctBindings
#print axioms distinctAtEqualValue
#print axioms ownerDistinction
#print axioms firstSourceLocal
#print axioms secondSourceLocal
#print axioms directRateLocal
#print axioms factorPositive
#print axioms inverseUnique
#print axioms inverseExistence
#print axioms divisibleOutput
#print axioms inverseAssignments
end Corollary.GeneralizedMixed
