import Std

namespace CommitBoundary

structure Snapshot where
  subject : Nat
  revision : Nat
  authority : Nat
  policy : Nat
  deriving DecidableEq, Repr

structure Permit where
  snapshot : Snapshot
  actor : Nat
  choice : Nat
  nonce : Nat

structure State where
  current : Snapshot
  spent : List Nat

def admissible (state : State) (permit : Permit) (actor : Nat) (allowed : List Nat) : Bool :=
  decide (permit.snapshot = state.current ∧ permit.actor = actor ∧
    permit.choice ∈ allowed ∧ permit.nonce ∉ state.spent)

def release (state : State) (permit : Permit) (actor : Nat) (allowed : List Nat) : Option State :=
  if admissible state permit actor allowed then
    some {state with spent := permit.nonce :: state.spent}
  else
    none

theorem stale_snapshot_refused (state : State) (permit : Permit) (actor : Nat)
    (allowed : List Nat) (h : permit.snapshot ≠ state.current) :
    release state permit actor allowed = none := by
  simp [release, admissible, h]

theorem other_actor_refused (state : State) (permit : Permit) (actor : Nat)
    (allowed : List Nat) (h : permit.actor ≠ actor) :
    release state permit actor allowed = none := by
  simp [release, admissible, h]

theorem ineligible_choice_refused (state : State) (permit : Permit) (actor : Nat)
    (allowed : List Nat) (h : permit.choice ∉ allowed) :
    release state permit actor allowed = none := by
  simp [release, admissible, h]

theorem same_permit_cannot_release_twice (state next : State) (permit : Permit) (actor : Nat)
    (firstAllowed secondAllowed : List Nat) :
    release state permit actor firstAllowed = some next →
    release next permit actor secondAllowed = none := by
  intro first
  unfold release at first
  split at first
  · simp only [Option.some.injEq] at first
    subst next
    simp [release, admissible]
  · contradiction

def version : Snapshot := ⟨1, 12, 8, 3⟩
def sample : Permit := ⟨version, 4, 9, 1⟩
example : (release ⟨version, []⟩ sample 4 [9]).isSome := by decide
example : (release ⟨{version with revision := 13}, []⟩ sample 4 [9]).isNone := by decide
example : (release ⟨{version with authority := 9}, []⟩ sample 4 [9]).isNone := by decide
example : (release ⟨{version with policy := 4}, []⟩ sample 4 [9]).isNone := by decide
example : (release ⟨{version with subject := 2}, []⟩ sample 4 [9]).isNone := by decide
example : (release ⟨version, []⟩ sample 5 [9]).isNone := by decide
example : (release ⟨version, []⟩ sample 4 [8]).isNone := by decide
example : (release ⟨version, [1]⟩ sample 4 [9]).isNone := by decide

end CommitBoundary
