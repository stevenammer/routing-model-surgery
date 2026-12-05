import Std.Tactic

/- Exact receipt arithmetic for the V3 experiment.
   Values are integers in units of 1 / scale, with one common positive scale.
   The gate uses cross multiplication, so no decimal rounding affects it. -/
namespace PositionReceipt

structure Arms where
  matched : Int
  sham : Int
  random : Int
  routeOnly : Int
  letterOnly : Int
  deriving DecidableEq, Repr

structure Case where
  family : Nat
  pair : Nat
  mapping : Nat
  direction : Nat
  base : Int
  irrelevant : Int
  noOpError : Int
  fullError : Int
  pivot : Arms
  delimiter : Arms
  finalToken : Arms
  deriving DecidableEq, Repr

inductive Crossed where
  | inconclusive | route | letter
  deriving DecidableEq, Repr

structure SiteReport where
  edgeSum : Int
  localEdgeSum : Int
  escalateEdgeSum : Int
  positiveFamilies : Nat
  matchedFlips : Nat
  shamFlips : Nat
  randomFlips : Nat
  routeFlips : Nat
  letterFlips : Nat
  matchedShiftSum : Int
  shamShiftSum : Int
  randomShiftSum : Int
  routeShiftSum : Int
  letterShiftSum : Int
  crossedSum : Int
  routeFamilies : Nat
  letterFamilies : Nat
  gate : Bool
  crossed : Crossed
  deriving DecidableEq, Repr

structure Report where
  cleanLocal : Nat
  cleanEscalate : Nat
  irrelevantFlips : Nat
  maxNoOpError : Int
  maxFullError : Int
  pivot : SiteReport
  delimiter : SiteReport
  finalToken : SiteReport
  deriving DecidableEq, Repr

def caseId (r : Case) : Nat × Nat × Nat × Nat :=
  (r.family, r.pair, r.mapping, r.direction)

def expectedIds : List (Nat × Nat × Nat × Nat) :=
  (List.range 12).flatMap fun family =>
    [0, 1].flatMap fun pair =>
      [0, 1].flatMap fun mapping =>
        [0, 1].map fun direction => (family, pair, mapping, direction)

def edge (r : Case) (a : Arms) : Int :=
  a.matched - max r.base (max a.sham a.random)

def siteReport (rows : List Case) (scale : Int) (controls : Bool)
    (noiseFlips : Nat) (site : Case → Arms) : SiteReport := Id.run do
  let sum (f : Case → Int) := (rows.map f).sum
  let count (p : Case → Bool) := (rows.filter p).length
  let flipCount (arm : Arms → Int) :=
    count fun r => decide (r.base < 0 ∧ 0 < arm (site r))
  let shiftSum (arm : Arms → Int) := sum fun r => arm (site r) - r.base
  let edges := sum fun r => edge r (site r)
  let directional (direction : Nat) :=
    ((rows.filter fun r => r.direction == direction).map fun r => edge r (site r)).sum
  let contrast (r : Case) := (site r).routeOnly - (site r).letterOnly
  let familySum (family : Nat) (f : Case → Int) :=
    ((rows.filter fun r => r.family == family).map f).sum
  let families := List.range 12
  let positive := (families.filter fun f => decide (0 < familySum f fun r => edge r (site r))).length
  let routeFamilies := (families.filter fun f => decide (0 < familySum f contrast)).length
  let letterFamilies := (families.filter fun f => decide (familySum f contrast < 0)).length
  let crossed := sum contrast
  let localEdge := directional 0
  let escalateEdge := directional 1
  let flips := flipCount Arms.matched
  let gate := controls && decide (2 * edges ≥ 96 * scale ∧ positive ≥ 9 ∧
    localEdge > 0 ∧ escalateEdge > 0 ∧ flips ≥ 24 ∧ 4 * noiseFlips ≤ flips)
  let crossedLabel :=
    if gate && decide (2 * crossed ≥ 96 * scale ∧ routeFamilies ≥ 9) then Crossed.route
    else if gate && decide (2 * crossed ≤ -(96 * scale) ∧ letterFamilies ≥ 9) then Crossed.letter
    else Crossed.inconclusive
  return {
    edgeSum := edges, localEdgeSum := localEdge, escalateEdgeSum := escalateEdge
    positiveFamilies := positive, matchedFlips := flips, shamFlips := flipCount Arms.sham
    randomFlips := flipCount Arms.random, routeFlips := flipCount Arms.routeOnly
    letterFlips := flipCount Arms.letterOnly, matchedShiftSum := shiftSum Arms.matched
    shamShiftSum := shiftSum Arms.sham, randomShiftSum := shiftSum Arms.random
    routeShiftSum := shiftSum Arms.routeOnly, letterShiftSum := shiftSum Arms.letterOnly
    crossedSum := crossed, routeFamilies := routeFamilies, letterFamilies := letterFamilies
    gate := gate, crossed := crossedLabel
  }

def analyze (rows : List Case) (scale : Int) : Option Report := do
  if !(decide (scale > 0) && (rows.map caseId == expectedIds) &&
      rows.all (fun r => decide (r.noOpError ≥ 0 ∧ r.fullError ≥ 0))) then none else
    let clean (direction : Nat) :=
      (rows.filter fun r => r.direction == direction && decide (r.base < 0)).length
    let noise := (rows.filter fun r => decide ((r.base > 0) ≠ (r.irrelevant > 0))).length
    let noOp := rows.foldl (fun a r => max a r.noOpError) 0
    let full := rows.foldl (fun a r => max a r.fullError) 0
    let controls := decide (clean 0 * 10 ≥ 48 * 9 ∧ clean 1 * 10 ≥ 48 * 9 ∧
        max noOp full * 10000 ≤ scale)
    some {
      cleanLocal := clean 0, cleanEscalate := clean 1, irrelevantFlips := noise
      maxNoOpError := noOp, maxFullError := full
      pivot := siteReport rows scale controls noise Case.pivot
      delimiter := siteReport rows scale controls noise Case.delimiter
      finalToken := siteReport rows scale controls noise Case.finalToken
    }

end PositionReceipt
