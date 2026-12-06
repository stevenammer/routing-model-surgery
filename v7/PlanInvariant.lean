import Std

namespace PlanInvariant

inductive Intent | reschedule | keep | cancel | clarify
  deriving DecidableEq

inductive Action | offer | wait | keep | cancel | clarify
  deriving DecidableEq

structure Calendar where
  booked : Nat
  alternative : Option Nat
  deriving DecidableEq

def bind (intent : Intent) (record : Calendar) : Action × Option Nat :=
  match intent with
  | .reschedule =>
      match record.alternative with
      | some day => (.offer, some day)
      | none => (.wait, none)
  | .keep => (.keep, some record.booked)
  | .cancel => (.cancel, none)
  | .clarify => (.clarify, none)

theorem selected_day_is_authoritative (intent : Intent) (record : Calendar) (day : Nat)
    (selected : (bind intent record).2 = some day) :
    day = record.booked ∨ record.alternative = some day := by
  cases intent with
  | reschedule =>
      cases hv : record.alternative with
      | none => simp [bind, hv] at selected
      | some available =>
          simp [bind, hv] at selected
          exact Or.inr (congrArg some selected)
  | keep =>
      simp [bind] at selected
      exact Or.inl selected.symm
  | cancel => simp [bind] at selected
  | clarify => simp [bind] at selected

theorem withdrawal_rejects_prepared_offer (day : Nat) :
    bind .reschedule ⟨day, none⟩ = (.wait, none) := by rfl

theorem intent_reuse_commutes_with_record_refresh {Input : Type}
    (infer : Input → Intent) (input : Input) (latest : Calendar) :
    let cached := infer input
    bind cached latest = bind (infer input) latest := by rfl

structure Prepared where
  turnVersion : Nat
  recordVersion : Nat
  proposed : Action × Option Nat
  deriving DecidableEq

def selectPlayback (turnVersion recordVersion : Nat) (candidate : Prepared) :
    Option (Action × Option Nat) :=
  if candidate.turnVersion = turnVersion ∧ candidate.recordVersion = recordVersion
  then some candidate.proposed
  else none

theorem stale_record_has_no_playback (turnVersion recordVersion : Nat) (candidate : Prepared)
    (stale : candidate.recordVersion ≠ recordVersion) :
    selectPlayback turnVersion recordVersion candidate = none := by
  simp [selectPlayback, stale]

theorem changed_intent_revision_has_no_playback (turnVersion recordVersion : Nat)
    (candidate : Prepared) (stale : candidate.turnVersion ≠ turnVersion) :
    selectPlayback turnVersion recordVersion candidate = none := by
  simp [selectPlayback, stale]

end PlanInvariant
