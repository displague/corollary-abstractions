/-
BooleanLaws.lean — phase-1 extraction corpus for corollary-abstractions/prover.

Each theorem mirrors a statement node in `data/logic/nodes.json`
(corpus `logic.boolean_foundations.v1`). Proofs are deliberately written with
explicit, diverse tactics (intro / constructor / apply / cases / exact /
refine / left / right / by_cases / have / simp / trivial / absurd /
Classical.byContradiction) so that the LeanDojo tracer records many distinct
(stateBefore, tactic, stateAfter) transitions rather than a handful of
one-liners.

Core Lean 4 only — no mathlib dependency.
-/

namespace BooleanLaws

variable (P Q R : Prop)

/-- `logic.boolean_laws.de_morgan_laws` — dual form (constructive). -/
theorem de_morgan_not_or : ¬(P ∨ Q) ↔ ¬P ∧ ¬Q := by
  constructor
  · intro h
    constructor
    · intro hp
      exact h (Or.inl hp)
    · intro hq
      exact h (Or.inr hq)
  · intro h hpq
    cases h with
    | intro hnp hnq =>
      cases hpq with
      | inl hp => exact hnp hp
      | inr hq => exact hnq hq

/-- `logic.boolean_laws.de_morgan_laws` — principal form (classical). -/
theorem de_morgan_not_and : ¬(P ∧ Q) ↔ ¬P ∨ ¬Q := by
  constructor
  · intro h
    by_cases hp : P
    · right
      intro hq
      exact h ⟨hp, hq⟩
    · left
      exact hp
  · intro h hpq
    cases h with
    | inl hnp => exact hnp hpq.left
    | inr hnq => exact hnq hpq.right

/-- `logic.boolean_laws.de_morgan_laws` — first-order / quantifier form. -/
theorem not_forall_iff_exists_not (α : Type) (F : α → Prop) :
    (¬ ∀ x, F x) ↔ ∃ x, ¬ F x := by
  constructor
  · intro h
    apply Classical.byContradiction
    intro hc
    apply h
    intro x
    apply Classical.byContradiction
    intro hx
    exact hc ⟨x, hx⟩
  · intro h hall
    cases h with
    | intro x hx => exact hx (hall x)

/-- `logic.boolean_laws.double_negation` — double negation elimination. -/
theorem double_negation : ¬¬P ↔ P := by
  constructor
  · intro h
    by_cases hp : P
    · exact hp
    · exact absurd hp h
  · intro hp hnp
    exact hnp hp

/-- `logic.boolean_laws.absorption` — conjunction over disjunction. -/
theorem absorption_and_or : P ∧ (P ∨ Q) ↔ P := by
  constructor
  · intro h
    exact h.left
  · intro hp
    refine ⟨hp, ?_⟩
    left
    exact hp

/-- `logic.boolean_laws.absorption` — dual (disjunction over conjunction). -/
theorem absorption_or_and : P ∨ (P ∧ Q) ↔ P := by
  apply Iff.intro
  · intro h
    cases h with
    | inl hp => exact hp
    | inr hpq => exact hpq.left
  · intro hp
    left
    exact hp

/-- `logic.boolean_laws.identity_laws` — conjunction with truth. -/
theorem identity_and_true : P ∧ True ↔ P := by
  constructor
  · intro h
    exact h.1
  · intro hp
    constructor
    · exact hp
    · trivial

/-- `logic.boolean_laws.identity_laws` — disjunction with falsity. -/
theorem identity_or_false : P ∨ False ↔ P := by
  constructor
  · intro h
    cases h with
    | inl hp => exact hp
    | inr hf => exact False.elim hf
  · intro hp
    exact Or.inl hp

/-- `logic.boolean_laws.complement_laws` — non-contradiction. -/
theorem non_contradiction : ¬(P ∧ ¬P) := by
  intro h
  have hp : P := h.left
  have hnp : ¬P := h.right
  exact hnp hp

/-- `logic.boolean_laws.complement_laws` — excluded middle. -/
theorem excluded_middle : P ∨ ¬P := by
  by_cases hp : P
  · exact Or.inl hp
  · exact Or.inr hp

/-- `logic.boolean_laws.idempotence` — conjunction. -/
theorem idempotence_and : P ∧ P ↔ P := by
  constructor
  · intro h
    exact h.left
  · intro hp
    exact And.intro hp hp

/-- `logic.boolean_laws.idempotence` — disjunction (closed by `simp`). -/
theorem idempotence_or : P ∨ P ↔ P := by
  simp

/-- `logic.boolean_laws.distributivity_meet_over_join` — meet over join. -/
theorem distrib_and_or : P ∧ (Q ∨ R) ↔ (P ∧ Q) ∨ (P ∧ R) := by
  constructor
  · intro h
    cases h with
    | intro hp hqr =>
      cases hqr with
      | inl hq => exact Or.inl ⟨hp, hq⟩
      | inr hr => exact Or.inr ⟨hp, hr⟩
  · intro h
    cases h with
    | inl hpq => exact ⟨hpq.left, Or.inl hpq.right⟩
    | inr hpr => exact ⟨hpr.left, Or.inr hpr.right⟩

/-- `logic.boolean_laws.distributivity_meet_over_join` — dual, join over meet. -/
theorem distrib_or_and : P ∨ (Q ∧ R) ↔ (P ∨ Q) ∧ (P ∨ R) := by
  constructor
  · intro h
    cases h with
    | inl hp => exact ⟨Or.inl hp, Or.inl hp⟩
    | inr hqr => exact ⟨Or.inr hqr.left, Or.inr hqr.right⟩
  · intro h
    cases h.left with
    | inl hp => exact Or.inl hp
    | inr hq =>
      cases h.right with
      | inl hp => exact Or.inl hp
      | inr hr => exact Or.inr ⟨hq, hr⟩

/-- `logic.inference.contraposition` — transposition (classical). -/
theorem contraposition : (P → Q) ↔ (¬Q → ¬P) := by
  constructor
  · intro hpq hnq hp
    apply hnq
    apply hpq
    exact hp
  · intro h hp
    by_cases hq : Q
    · exact hq
    · exact absurd hp (h hq)

/-- `logic.inference.modus_ponens` — rule of detachment, as a lemma. -/
theorem modus_ponens : ((P → Q) ∧ P) → Q := by
  intro h
  cases h with
  | intro hpq hp =>
    apply hpq
    exact hp

end BooleanLaws
