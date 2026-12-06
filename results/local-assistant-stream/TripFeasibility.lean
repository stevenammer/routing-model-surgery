import Std

namespace TripFeasibility

/-- Times are whole minutes in the same day and time zone. Closing is exclusive. -/
structure VisitWindow where
  earliestDepart : Nat
  travelMinutes : Nat
  closesAt : Nat

def mayRecommendVisitNow (window : VisitWindow) : Prop :=
  window.earliestDepart + window.travelMinutes < window.closesAt

instance (window : VisitWindow) : Decidable (mayRecommendVisitNow window) :=
  inferInstanceAs (Decidable (_ < _))

theorem closed_by_arrival_blocks_now (window : VisitWindow)
    (h : window.closesAt ≤ window.earliestDepart + window.travelMinutes) :
    ¬mayRecommendVisitNow window := by
  exact Nat.not_lt_of_ge h

theorem later_departure_does_not_reopen (window : VisitWindow) (later : Nat)
    (neverEarlier : window.earliestDepart ≤ later)
    (closed : ¬mayRecommendVisitNow window) :
    ¬mayRecommendVisitNow {window with earliestDepart := later} := by
  intro canGoLater
  apply closed
  exact Nat.lt_of_le_of_lt (Nat.add_le_add_right neverEarlier _) canGoLater

-- Earliest arrival is 16:15. At closing is also too late.
example : ¬mayRecommendVisitNow ⟨15 * 60 + 30, 45, 16 * 60⟩ := by decide
example : ¬mayRecommendVisitNow ⟨15 * 60 + 15, 45, 16 * 60⟩ := by decide
example : mayRecommendVisitNow ⟨15 * 60, 45, 16 * 60⟩ := by decide

end TripFeasibility
