import Std

namespace StitchV5

abbrev Answer := Nat × Nat

structure Trial where
  seed : Nat
  baseIntent : Nat
  recipientSlot : Nat
  donorSlot : Nat
  mapping : Nat
  cleanRecipient : Answer
  cleanDonor : Answer
  predicted : Answer
  deriving Repr

def Trial.key (r : Trial) : Nat × Nat × Nat × Nat × Nat :=
  (r.seed, r.baseIntent, r.recipientSlot, r.donorSlot, r.mapping)

def Trial.qualified (r : Trial) : Bool :=
  r.cleanRecipient == (r.baseIntent, r.recipientSlot) &&
    r.cleanDonor == (1 - r.baseIntent, r.donorSlot)

def keys : List (Nat × Nat × Nat × Nat × Nat) :=
  (List.range 3).flatMap fun seed => (List.range 2).flatMap fun intent =>
  (List.range 6).flatMap fun recipient => ((List.range 6).filter (· != recipient)).flatMap fun donor =>
  (List.range 2).map fun mapping => (seed, intent, recipient, donor, mapping)

def counts (rows : List Trial) : List Nat :=
  [rows.length,
   rows.countP (fun r => r.predicted.1 == 1 - r.baseIntent),
   rows.countP (fun r => r.predicted.2 == r.recipientSlot),
   rows.countP (fun r => r.predicted == (1 - r.baseIntent, r.recipientSlot)),
   rows.countP (fun r => r.predicted.2 == r.donorSlot)]

def analyze (rows : List Trial) : Option (List Nat × List Nat) := do
  guard (rows.map Trial.key == keys)
  pure (counts rows, counts (rows.filter Trial.qualified))

-- In an additive representation, the same-context difference eliminates the donor context.
theorem matchedContrast (oldIntent newIntent donorContext recipientContext : Int) :
    (oldIntent + recipientContext) + ((newIntent + donorContext) - (oldIntent + donorContext))
      = newIntent + recipientContext := by
  omega

end StitchV5
