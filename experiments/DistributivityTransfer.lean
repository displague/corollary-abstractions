/- A small independent experiment, no corpus verdicts or translated proof files.
   Predict that substituting membership propositions works pointwise.
   Equality of predicates additionally requires extensional reasoning.
   Changing the second intersection's left operand should have a counterexample.
   Run with lean +leanprover/lean4:v4.32.2 experiments/DistributivityTransfer.lean.
-/
namespace Corollary.Transfer

-- Reprove the logical form to keep this test independent of stored tactic traces.
theorem logicRule (p q r : Prop) : p ∧ (q ∨ r) ↔ (p ∧ q) ∨ (p ∧ r) := by
  constructor
  · rintro ⟨hp, hq | hr⟩
    · exact Or.inl ⟨hp, hq⟩
    · exact Or.inr ⟨hp, hr⟩
  · rintro (⟨hp, hq⟩ | ⟨hp, hr⟩)
    · exact ⟨hp, Or.inl hq⟩
    · exact ⟨hp, Or.inr hr⟩

variable {α : Type} (a b c : α → Prop)

def inter (u v : α → Prop) : α → Prop := fun x => u x ∧ v x
def union (u v : α → Prop) : α → Prop := fun x => u x ∨ v x

theorem pointwise (x : α) :
    inter a (union b c) x ↔ union (inter a b) (inter a c) x :=
  logicRule (a x) (b x) (c x)

theorem equalSets : inter a (union b c) = union (inter a b) (inter a c) :=
  funext fun x => propext (pointwise a b c x)

-- A and C contain the sole element, B is empty.
theorem rejectWrongPair :
    let a : Unit → Prop := fun _ => True
    let b : Unit → Prop := fun _ => False
    let c : Unit → Prop := fun _ => True
    inter a (union b c) ≠ union (inter a b) (inter b c) := by
  intro a b c h
  have impossible : union (inter a b) (inter b c) () :=
    congrFun h () ▸ (show inter a (union b c) () from ⟨True.intro, Or.inr True.intro⟩)
  exact impossible.elim (fun h => h.2) (fun h => h.1)

#print axioms pointwise
#print axioms equalSets
#print axioms rejectWrongPair
end Corollary.Transfer
