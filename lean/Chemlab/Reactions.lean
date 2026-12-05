/-!
# Reaction conservation

A reaction is a pair of atom-count functions plus the total charge on each
side. Equal compositions preserve every weighted sum (mass, element counts),
and equal charges preserve the net charge.
-/

namespace Chemlab

/-- Number of atoms of each element in a species or reaction side. -/
abbrev Composition := String → Nat

structure Reaction where
  reactants : Composition
  products : Composition
  reactantCharge : Int
  productCharge : Int

/-- A balanced reaction has identical atom multisets and equal net charge. -/
def Balanced (r : Reaction) : Prop :=
  r.reactants = r.products ∧ r.reactantCharge = r.productCharge

theorem balanced_composition {r : Reaction} (h : Balanced r) :
    r.reactants = r.products := h.1

theorem balanced_charge {r : Reaction} (h : Balanced r) :
    r.reactantCharge = r.productCharge := h.2

/-- Total mass of a finite element list, given per-element atomic masses. -/
def totalMass (mass : String → Rat) (elements : List String) (c : Composition) : Rat :=
  (elements.map (fun element => (c element : Rat) * mass element)).foldl (· + ·) 0

/-- Atom balance preserves any weighted atomic sum, including total mass. -/
theorem balanced_totalMass {r : Reaction} (h : Balanced r)
    (mass : String → Rat) (elements : List String) :
    totalMass mass elements r.reactants = totalMass mass elements r.products := by
  rw [balanced_composition h]

/-- Atom balance preserves the count of each individual element. -/
theorem balanced_atom_count {r : Reaction} (h : Balanced r) (element : String) :
    r.reactants element = r.products element := by
  rw [balanced_composition h]

/-- Charge balance is exactly the equality of total charges. -/
theorem balanced_net_charge {r : Reaction} (h : Balanced r) :
    r.reactantCharge - r.productCharge = 0 := by
  rw [balanced_charge h]
  exact Int.sub_self _

end Chemlab
