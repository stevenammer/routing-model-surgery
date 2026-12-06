import Std

namespace VerifiedNow

inductive Decision where
  | unsure
  | hold
  | committed (action : String)
  deriving DecidableEq, Repr

inductive Origin where
  | owner
  | assistant
  deriving DecidableEq, Repr

structure Note where
  original : String
  decision : Decision
  deriving DecidableEq, Repr

structure Proposal where
  thread : String
  revision : Nat
  quote : String
  action : String
  deriving DecidableEq, Repr

structure State where
  thread : String
  fort : List Note
  now : Option Proposal := none
  deriving DecidableEq, Repr

def capture (s : State) (note : Note) : State :=
  { s with fort := s.fort ++ [note] }

def approvedEvidence (s : State) (p : Proposal) : Bool :=
  match s.fort.getLast? with
  | none => false
  | some note => p.thread == s.thread && p.revision == s.fort.length &&
                 p.quote == note.original &&
                 note.decision == .committed p.action

def promote (origin : Origin) (s : State) (p : Proposal) : State :=
  if origin == .owner && approvedEvidence s p then { s with now := some p } else s

theorem capture_adds_exact_original (s : State) (note : Note) :
    (capture s note).fort = s.fort ++ [note] := rfl

theorem capture_preserves_chosen_now (s : State) (note : Note) :
    (capture s note).now = s.now := rfl

theorem promotion_preserves_originals (origin : Origin) (s : State) (p : Proposal) :
    (promote origin s p).fort = s.fort := by
  unfold promote
  split <;> rfl

theorem assistant_cannot_promote (s : State) (p : Proposal) :
    promote .assistant s p = s := by
  simp [promote]

theorem stale_cannot_promote (origin : Origin) (s : State) (p : Proposal)
    (stale : p.revision ≠ s.fort.length) : promote origin s p = s := by
  simp [promote, approvedEvidence]
  split <;> simp [stale]

theorem other_thread_cannot_promote (origin : Origin) (s : State) (p : Proposal)
    (wrong : p.thread ≠ s.thread) : promote origin s p = s := by
  simp [promote, approvedEvidence]
  split <;> simp [wrong]

theorem hold_cannot_promote (origin : Origin) (s : State) (p : Proposal) (text : String) :
    promote origin (capture s ⟨text, .hold⟩) p = capture s ⟨text, .hold⟩ := by
  simp [promote, approvedEvidence, capture]

theorem refusal_preserves_now (origin : Origin) (s : State) (p : Proposal) (text : String) :
    (promote origin (capture s ⟨text, .hold⟩) p).now = s.now := by
  rw [hold_cannot_promote]
  rfl

def original : State := ⟨"folder-thread", [⟨"I decided to put the folder by the door.", .committed "Put the folder by the door."⟩], none⟩
def earlier : Proposal := ⟨"folder-thread", 1, "I decided to put the folder by the door.", "Put the folder by the door."⟩
def corrected : State := capture original ⟨"Actually, leave the folder where it is.", .hold⟩

example : (promote .owner original earlier).now = some earlier := by decide
example : (promote .assistant original earlier).now = none := by decide
example : (promote .owner corrected earlier).now = none := by decide
example : (promote .owner corrected { earlier with revision := 2, quote := "Actually, leave the folder where it is." }).now = none := by decide
example : (promote .owner original { earlier with action := "Buy more folders." }).now = none := by decide
example : (promote .owner original { earlier with quote := "I might move it." }).now = none := by decide
example : (promote .owner original { earlier with thread := "other-thread" }).now = none := by decide

#print axioms stale_cannot_promote
#print axioms hold_cannot_promote

end VerifiedNow
