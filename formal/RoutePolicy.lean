/-
A finite model of routing after a learned decision. Authorization and admission
are supplied by the deterministic caller. This model has no network effects.
-/
namespace RoutingSurgery

structure CloudPolicy where
  scopeAllowed : Bool
  providerAllowed : Bool
  budgetReserved : Bool

def CloudPolicy.eligible (policy : CloudPolicy) : Bool :=
  policy.scopeAllowed && policy.providerAllowed && policy.budgetReserved

inductive Route where
  | local | cloud | hold
  deriving DecidableEq, Repr

/-- The learned choice can prefer a lane. The caller still controls eligibility. -/
def choose (policy : CloudPolicy) (localAllowed prefersLocal : Bool) : Route :=
  if prefersLocal && localAllowed then .local
  else if policy.eligible then .cloud
  else .hold

/-- Weight edits may change `prefersLocal` arbitrarily. Cloud still needs every gate. -/
theorem cloud_requires_gates (policy : CloudPolicy) (localAllowed prefersLocal : Bool)
    (routed : choose policy localAllowed prefersLocal = .cloud) :
    policy.scopeAllowed = true ∧ policy.providerAllowed = true ∧ policy.budgetReserved = true := by
  cases policy with
  | mk scope provider budget =>
    cases scope <;> cases provider <;> cases budget <;> cases localAllowed <;> cases prefersLocal <;>
      simp_all [choose, CloudPolicy.eligible]

/-- The weaker rule is false on an explicit denied-scope case. -/
def chooseWithoutScope (policy : CloudPolicy) : Route :=
  if policy.providerAllowed && policy.budgetReserved then .cloud else .hold

example : choose ⟨false, true, true⟩ false false = .hold ∧
    chooseWithoutScope ⟨false, true, true⟩ = .cloud := by decide

structure TierVerdict where
  accept : Bool
  wrong : Bool

def acceptedError (tier : TierVerdict) : Nat :=
  if tier.accept && tier.wrong then 1 else 0

def firstTierErrors (rows : List (TierVerdict × TierVerdict)) : Nat :=
  (rows.map (fun row => acceptedError row.1)).sum

def secondTierErrors (rows : List (TierVerdict × TierVerdict)) : Nat :=
  (rows.map (fun (first, second) => if first.accept then 0 else acceptedError second)).sum

def cascadeErrors (rows : List (TierVerdict × TierVerdict)) : Nat :=
  (rows.map (fun (first, second) => acceptedError (if first.accept then first else second))).sum

/-- On a fixed finite trace, incorrect accepted outcomes count once at their first accepting tier. -/
theorem first_accept_error_accounting (rows : List (TierVerdict × TierVerdict)) :
    cascadeErrors rows = firstTierErrors rows + secondTierErrors rows := by
  induction rows with
  | nil => rfl
  | cons row tail ih =>
    rcases row with ⟨⟨accept, wrong⟩, second⟩
    cases accept <;> simp_all [cascadeErrors, firstTierErrors, secondTierErrors, acceptedError,
      Nat.add_assoc, Nat.add_left_comm]

/-- Outcomes for requests with both lane verdicts, under one frozen judge. -/
structure PairedOutcome where
  keepLocal : Bool
  localPassed : Bool
  cloudPassed : Bool

def count (test : PairedOutcome → Bool) (rows : List PairedOutcome) : Nat :=
  (rows.map (fun row => if test row then 1 else 0)).sum

def cascadePass (row : PairedOutcome) : Bool :=
  if row.keepLocal then row.localPassed else row.cloudPassed

def localOnlyWin (row : PairedOutcome) : Bool :=
  row.keepLocal && row.localPassed && !row.cloudPassed

def localOnlyLoss (row : PairedOutcome) : Bool :=
  row.keepLocal && !row.localPassed && row.cloudPassed

/-- Compare the success count to always-cloud on the same paired trace. -/
theorem paired_success_accounting (rows : List PairedOutcome) :
    count cascadePass rows + count localOnlyLoss rows =
      count PairedOutcome.cloudPassed rows + count localOnlyWin rows := by
  induction rows with
  | nil => rfl
  | cons row tail ih =>
    rcases row with ⟨keep, localPass, cloudPass⟩
    cases keep <;> cases localPass <;> cases cloudPass <;>
      simp_all [count, cascadePass, localOnlyWin, localOnlyLoss, Nat.add_assoc, Nat.add_left_comm]

end RoutingSurgery

#print axioms RoutingSurgery.cloud_requires_gates
#print axioms RoutingSurgery.first_accept_error_accounting
#print axioms RoutingSurgery.paired_success_accounting
