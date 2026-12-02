/- The V2 panels use two required flags and two irrelevant flags. -/
namespace CapabilityCounts

structure Flags where
  pivotal : Bool
  otherRequired : Bool
  distractor : Bool
  backup : Bool

def asCount (active : Bool) : Nat := if active then 1 else 0

def activeCount (flags : Flags) : Nat :=
  asCount flags.pivotal + asCount flags.otherRequired + asCount flags.distractor + asCount flags.backup

def localEligible (flags : Flags) : Bool := flags.pivotal && flags.otherRequired

/-- A causal pair toggles a required bit, so total active counts cannot match. -/
theorem pivotal_bit_adds_one (flags : Flags) :
    activeCount { flags with pivotal := true } = activeCount { flags with pivotal := false } + 1 := by
  simp [activeCount, asCount, Nat.add_comm, Nat.add_left_comm]

def countMatchedLocal : Flags := ⟨true, true, false, false⟩
def countMatchedEscalate : Flags := ⟨false, true, true, false⟩

/-- Even with the answer-key mapping as an input, total count cannot classify both witnesses. -/
theorem count_only_fails (classifier : Nat → Bool → Bool) (key : Bool) :
    ¬ (classifier (activeCount countMatchedLocal) key = localEligible countMatchedLocal ∧
       classifier (activeCount countMatchedEscalate) key = localEligible countMatchedEscalate) := by
  change ¬ (classifier 2 key = true ∧ classifier 2 key = false)
  simp

end CapabilityCounts

#print axioms CapabilityCounts.pivotal_bit_adds_one
#print axioms CapabilityCounts.count_only_fails
