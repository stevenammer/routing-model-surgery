import Std.Tactic

/-
Exact arithmetic for one candidate weight edit. If u is a unit output-space
vector, the update is W' = W - u (uᵀW). For a particular input x and readout v,
write s = uᵀ W x and overlap = vᵀu. Linearity gives vᵀW'x = vᵀWx - s * overlap.
This model treats these dot products as rational scalars. It assumes exact
arithmetic and leaves floating-point behavior and task quality to measurement.
-/
namespace RoutingProjection

def editedReadout (original activation overlap : Rat) : Rat :=
  original - activation * overlap

/-- The component parallel to the unit direction is removed. -/
theorem removes_component (activation : Rat) :
    editedReadout activation activation 1 = 0 := by
  grind [editedReadout]

/-- An orthogonal linear readout is unchanged for every possible activation. -/
theorem preserves_orthogonal_readout (original activation : Rat) :
    editedReadout original activation 0 = original := by
  grind [editedReadout]

/-- After an edit, its projection coefficient is zero, so a second edit is inert. -/
theorem projection_is_idempotent (original activation overlap : Rat) :
    editedReadout (editedReadout original activation overlap)
      (editedReadout activation activation 1) overlap = editedReadout original activation overlap := by
  rw [removes_component]
  grind [editedReadout]

end RoutingProjection

#print axioms RoutingProjection.removes_component
#print axioms RoutingProjection.preserves_orthogonal_readout
#print axioms RoutingProjection.projection_is_idempotent
