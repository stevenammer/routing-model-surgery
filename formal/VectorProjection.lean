import Std.Tactic

/- Finite vectors of exact rationals. The dimensions must match by construction. -/
namespace RoutingVectorProjection

inductive Vec : Nat → Type where
  | nil : Vec 0
  | cons : Rat → Vec n → Vec (n + 1)

def dot : Vec n → Vec n → Rat
  | .nil, .nil => 0
  | .cons a as, .cons b bs => a * b + dot as bs

def removeAlong (k : Rat) : Vec n → Vec n → Vec n
  | .nil, .nil => .nil
  | .cons x xs, .cons u us => .cons (x - k * u) (removeAlong k xs us)

def project (u x : Vec n) : Vec n := removeAlong (dot u x) x u

theorem dot_removeAlong (v x u : Vec n) (k : Rat) :
    dot v (removeAlong k x u) = dot v x - k * dot v u := by
  induction v with
  | nil =>
    cases x; cases u
    grind [dot, removeAlong]
  | cons va vs ih =>
    cases x with
    | cons xa xs =>
      cases u with
      | cons ua us =>
        simp only [dot, removeAlong, ih]
        grind

theorem removeAlong_zero (x u : Vec n) : removeAlong 0 x u = x := by
  induction x with
  | nil => cases u; rfl
  | cons xa xs ih =>
    cases u with
    | cons ua us =>
      have h : xa - 0 * ua = xa := by grind
      simp only [removeAlong, ih, h]

/-- The direction really is removed from any vector of the same dimension. -/
theorem perpendicular (u x : Vec n) (unit : dot u u = 1) :
    dot u (project u x) = 0 := by
  unfold project
  rw [dot_removeAlong, unit]
  grind

/-- Any orthogonal linear readout is preserved. -/
theorem preserves_readout (v u x : Vec n) (orthogonal : dot v u = 0) :
    dot v (project u x) = dot v x := by
  unfold project
  rw [dot_removeAlong, orthogonal]
  grind

/-- Applying a unit projection twice is equivalent to applying it once. -/
theorem idempotent (u x : Vec n) (unit : dot u u = 1) :
    project u (project u x) = project u x := by
  change removeAlong (dot u (project u x)) (project u x) u = project u x
  rw [perpendicular u x unit, removeAlong_zero]

/-- Store a matrix by its columns, with the two dimensions checked by the type. -/
abbrev Matrix (rows cols : Nat) := Fin cols → Vec rows

def scale (k : Rat) : Vec n → Vec n
  | .nil => .nil
  | .cons x xs => .cons (k * x) (scale k xs)

def sub : Vec n → Vec n → Vec n
  | .nil, .nil => .nil
  | .cons a as, .cons b bs => .cons (a - b) (sub as bs)

def editWeights (u : Vec rows) (weights : Matrix rows cols) : Matrix rows cols :=
  fun j => project u (weights j)

theorem diff_removeAlong (k : Rat) (x u : Vec n) :
    sub (removeAlong k x u) x = scale (-k) u := by
  induction x with
  | nil => cases u; rfl
  | cons xa xs ih =>
    cases u with
    | cons ua us =>
      have h : (xa - k * ua) - xa = (-k) * ua := by grind
      simp only [sub, removeAlong, scale, ih, h]

/-- Every column of the weight delta lies in the span of u, hence its rank is at most one. -/
theorem weight_delta_has_one_direction (u : Vec rows) (weights : Matrix rows cols) (j : Fin cols) :
    ∃ k : Rat, sub (editWeights u weights j) (weights j) = scale k u := by
  exact ⟨-(dot u (weights j)), diff_removeAlong (dot u (weights j)) (weights j) u⟩

end RoutingVectorProjection

#print axioms RoutingVectorProjection.perpendicular
#print axioms RoutingVectorProjection.preserves_readout
#print axioms RoutingVectorProjection.idempotent
#print axioms RoutingVectorProjection.weight_delta_has_one_direction
