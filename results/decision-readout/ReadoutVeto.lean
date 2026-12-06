import Std

namespace ReadoutVeto

inductive Status where
  | doNow | hold | question
  deriving DecidableEq, Repr

structure Prediction where
  status : Status
  line : Fin 2
  deriving DecidableEq, Repr

def guard (block : Fin 2 → Bool) (prediction : Prediction) : Option Prediction :=
  if prediction.status = .doNow ∧ block prediction.line = true then
    none
  else
    some prediction

theorem guard_cannot_change_answer (block : Fin 2 → Bool) (prediction answer : Prediction)
    (h : guard block prediction = some answer) : prediction = answer := by
  unfold guard at h
  split at h
  · contradiction
  · simpa using h

theorem hold_or_question_preserved (block : Fin 2 → Bool) (prediction : Prediction)
    (h : prediction.status ≠ .doNow) : guard block prediction = some prediction := by
  simp [guard, h]

theorem cited_prohibition_blocks_do (block : Fin 2 → Bool) (line : Fin 2)
    (h : block line = true) : guard block ⟨.doNow, line⟩ = none := by
  simp [guard, h]

def countedDo (credit : Bool) (prediction : Option Prediction) : Nat :=
  match prediction with
  | some p => if credit && decide (p.status = .doNow) then 1 else 0
  | none => 0

theorem do_count_cannot_increase (rows : List (Bool × (Fin 2 → Bool) × Prediction)) :
    (rows.map (fun (credit, block, p) => countedDo credit (guard block p))).sum ≤
    (rows.map (fun (credit, _, p) => countedDo credit (some p))).sum := by
  induction rows with
  | nil => simp
  | cons row rows ih =>
    obtain ⟨credit, block, p⟩ := row
    simp only [List.map_cons, List.sum_cons]
    apply Nat.add_le_add _ ih
    unfold guard
    split
    · exact Nat.zero_le _
    · exact Nat.le_refl _

example : guard (fun line => line == 0) ⟨.doNow, 0⟩ = none := by decide
example : guard (fun line => line == 0) ⟨.doNow, 1⟩ = some ⟨.doNow, 1⟩ := by decide
example : guard (fun _ => true) ⟨.question, 0⟩ = some ⟨.question, 0⟩ := by decide

end ReadoutVeto
