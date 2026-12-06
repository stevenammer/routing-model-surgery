import Std

namespace SlotInvariant

-- A classifier can retain its slot logic when an edit shifts all slot logits equally.
theorem compare_survives_common_shift (before after : Nat → Int) (offset : Int)
    (h : ∀ i, after i = before i + offset) (i j : Nat) :
    after i ≤ after j ↔ before i ≤ before j := by
  rw [h i, h j]
  omega

theorem contrast_preservation_keeps_maximizers
    (before after : Nat → Int) (anchor : Nat)
    (h : ∀ i, after i - after anchor = before i - before anchor)
    (k : Nat) :
    (∀ i, after i ≤ after k) ↔ (∀ i, before i ≤ before k) := by
  have constantShift (i : Nat) : after i = before i + (after anchor - before anchor) := by
    have hi := h i
    omega
  constructor
  · intro works i
    exact (compare_survives_common_shift before after _ constantShift i k).mp (works i)
  · intro works i
    exact (compare_survives_common_shift before after _ constantShift i k).mpr (works i)

end SlotInvariant
