import Std

namespace PrefixV4

structure Case where
  family : Nat
  pair : Nat
  mapping : Nat
  direction : Nat
  base : Int
  matched : Int
  crossPair : Int
  sham : Int
  random : Int
  noOp : Int
  prefixError : Int
  finalLetter : Int
  deriving DecidableEq, Repr

def Case.key (r : Case) : Nat × Nat × Nat × Nat :=
  (r.family, r.pair, r.mapping, r.direction)

def keys : List (Nat × Nat × Nat × Nat) :=
  (List.range 8).flatMap fun family => (List.range 2).flatMap fun pair =>
  (List.range 2).flatMap fun mapping => (List.range 2).map fun direction =>
    (family, pair, mapping, direction)

def Case.edge (r : Case) : Int :=
  r.crossPair - max r.base (max r.sham r.random)

def flips (rows : List Case) (arm : Case → Int) : Nat :=
  rows.countP fun r => r.base < 0 && arm r > 0

structure Report where
  cleanLocal : Nat
  cleanEscalate : Nat
  matchedFlips : Nat
  crossPairFlips : Nat
  shamFlips : Nat
  randomFlips : Nat
  finalLetterFlips : Nat
  edgeSum : Int
  edgeSumA : Int
  edgeSumB : Int
  positiveFamilies : Nat
  prefixError : Nat
  noOpError : Nat
  gate : Bool
  deriving DecidableEq, Repr

def analyze (rows : List Case) (scale : Nat) : Option Report := do
  guard (scale > 0 && rows.map Case.key == keys && rows.all (·.prefixError ≥ 0))
  let clean (direction : Nat) := rows.countP fun r => r.direction == direction && r.base < 0
  let sumEdges (rs : List Case) := (rs.map Case.edge).sum
  let edge := sumEdges rows
  let a := sumEdges (rows.filter (·.mapping == 0))
  let b := sumEdges (rows.filter (·.mapping == 1))
  let positives := (List.range 8).countP fun f => sumEdges (rows.filter (·.family == f)) > 0
  let prefixDelta := (rows.map (·.prefixError.natAbs)).foldl max 0
  let identity := (rows.map fun r => (r.base - r.noOp).natAbs).foldl max 0
  let cross := flips rows Case.crossPair
  let gate := min (clean 0) (clean 1) ≥ 29 && max prefixDelta identity * 10000 ≤ scale &&
    cross ≥ 16 && 2 * edge ≥ 64 * (scale : Int) && a > 0 && b > 0 && positives ≥ 6
  pure ⟨clean 0, clean 1, flips rows Case.matched, cross, flips rows Case.sham,
        flips rows Case.random, flips rows Case.finalLetter, edge, a, b, positives,
        prefixDelta, identity, gate⟩

-- A deterministic count-only classifier cannot solve both members
-- of a fixed-mapping pair with equal counts and opposite answers.
theorem countOnly_cannot_match_both {Input Answer : Type}
    (count : Input → Nat) (label : Input → Answer) (predict : Nat → Answer)
    (a b : Input) (equalCount : count a = count b) (opposite : label a ≠ label b) :
    ¬ (predict (count a) = label a ∧ predict (count b) = label b) := by
  rintro ⟨ha, hb⟩
  exact opposite (ha.symm.trans ((congrArg predict equalCount).trans hb))

end PrefixV4
