/-!
# SI dimension algebra

`Dim` is a vector of integer exponents over the seven SI base dimensions
`[L, M, T, I, Θ, N, J]`. Multiplication of quantities adds exponents, division
subtracts them, and the zero vector is dimensionless.
-/

namespace Chemlab

abbrev Dim := Fin 7 → Int

instance : OfNat Dim 0 := ⟨fun _ => 0⟩

/-- Build a dimension vector in SI order. -/
def dim (L M T I Th N J : Int) : Dim :=
  Fin.cases L (fun i1 =>
    Fin.cases M (fun i2 =>
      Fin.cases T (fun i3 =>
        Fin.cases I (fun i4 =>
          Fin.cases Th (fun i5 =>
            Fin.cases N (fun i6 =>
              Fin.cases J (fun i7 => Fin.elim0 i7) i6) i5) i4) i3) i2) i1)

/-- Add dimension exponents (multiply quantities). -/
def dadd (a b : Dim) : Dim := fun i => a i + b i

/-- Subtract dimension exponents (divide quantities). -/
def dsub (a b : Dim) : Dim := fun i => a i - b i

/-- Raise a dimension to an integer power. -/
def dpow (a : Dim) (n : Int) : Dim := fun i => n * a i

@[simp] theorem dadd_apply (a b : Dim) (i : Fin 7) : dadd a b i = a i + b i := rfl
@[simp] theorem dsub_apply (a b : Dim) (i : Fin 7) : dsub a b i = a i - b i := rfl
@[simp] theorem dpow_apply (a : Dim) (n : Int) (i : Fin 7) : dpow a n i = n * a i := rfl

theorem dadd_comm (a b : Dim) : dadd a b = dadd b a := by
  funext i
  exact Int.add_comm _ _

theorem dadd_assoc (a b c : Dim) : dadd (dadd a b) c = dadd a (dadd b c) := by
  funext i
  exact Int.add_assoc _ _ _

theorem dadd_zero (a : Dim) : dadd a 0 = a := by
  funext i
  exact Int.add_zero _

theorem dzero_add (a : Dim) : dadd 0 a = a := by
  funext i
  exact Int.zero_add _

theorem dsub_self (a : Dim) : dsub a a = 0 := by
  funext i
  exact Int.sub_self _

theorem dpow_add (a : Dim) (m n : Int) : dpow a (m + n) = dadd (dpow a m) (dpow a n) := by
  funext i
  exact Int.add_mul _ _ _

theorem dpow_mul (a : Dim) (m n : Int) : dpow (dpow a m) n = dpow a (m * n) := by
  funext i
  simp only [dpow_apply]
  rw [Int.mul_comm m n, Int.mul_assoc]

/-- Extensionality for a 7-vector, with one concrete goal per SI dimension. -/
theorem fun7_ext {α : Type} {a b : Fin 7 → α}
    (h0 : a 0 = b 0) (h1 : a 1 = b 1) (h2 : a 2 = b 2)
    (h3 : a 3 = b 3) (h4 : a 4 = b 4) (h5 : a 5 = b 5)
    (h6 : a 6 = b 6) : a = b := by
  funext i
  refine Fin.cases h0 (fun i1 => ?_) i
  refine Fin.cases h1 (fun i2 => ?_) i1
  refine Fin.cases h2 (fun i3 => ?_) i2
  refine Fin.cases h3 (fun i4 => ?_) i3
  refine Fin.cases h4 (fun i5 => ?_) i4
  refine Fin.cases h5 (fun i6 => ?_) i5
  exact Fin.cases h6 (fun i7 => Fin.elim0 i7) i6

/-- A quantity is dimensionless when every exponent is zero. -/
abbrev IsDimensionless (a : Dim) : Prop := a = 0

theorem dimensionless_zero : IsDimensionless (0 : Dim) := rfl

-- SI base dimensions.
def L : Dim := dim 1 0 0 0 0 0 0
def M : Dim := dim 0 1 0 0 0 0 0
def T : Dim := dim 0 0 1 0 0 0 0
def I : Dim := dim 0 0 0 1 0 0 0
def Theta : Dim := dim 0 0 0 0 1 0 0
def N : Dim := dim 0 0 0 0 0 1 0
def J : Dim := dim 0 0 0 0 0 0 1

-- Derived dimensions used by `core/constants.py`.
def velocity : Dim := dsub L T
def acceleration : Dim := dsub L (dpow T 2)
def force : Dim := dsub (dadd M L) (dpow T 2)
def energy : Dim := dsub (dadd M (dpow L 2)) (dpow T 2)
def charge : Dim := dadd I T
def permittivity : Dim := dadd (dadd (dpow M (-1)) (dpow L (-3))) (dadd (dpow T 4) (dpow I 2))
def permeability : Dim := dadd (dadd M L) (dadd (dpow T (-2)) (dpow I (-2)))
def frequency : Dim := dpow T (-1)
def density : Dim := dsub M (dpow L 3)
def hbar : Dim := dsub (dadd M (dpow L 2)) T
def speedOfLight : Dim := velocity
def gravitationalConstant : Dim := dsub (dadd (dpow L 3) (dpow T (-2))) M
def boltzmann : Dim := dsub energy Theta

/-- μ₀ε₀ has dimension `velocity⁻²`, i.e. `c = 1/√(μ₀ε₀)`. -/
theorem permittivity_permeability :
    dadd permittivity permeability = dpow velocity (-2) := by
  apply fun7_ext <;> native_decide

/-- The fine-structure constant `e² / (4π ε₀ ħ c)` is dimensionless. -/
theorem fine_structure_dimensionless :
    IsDimensionless (dsub (dpow charge 2) (dadd (dadd permittivity hbar) speedOfLight)) := by
  change dsub (dpow charge 2) (dadd (dadd permittivity hbar) speedOfLight) = 0
  apply fun7_ext <;> native_decide

/-- Planck length: `l_P² = ħG/c³` has dimension `L²`. -/
theorem planck_length_squared :
    dpow L 2 = dadd (dadd hbar gravitationalConstant) (dpow (dpow speedOfLight 3) (-1)) := by
  apply fun7_ext <;> native_decide

/-- Planck time: `t_P² = ħG/c⁵` has dimension `T²`. -/
theorem planck_time_squared :
    dpow T 2 = dadd (dadd hbar gravitationalConstant) (dpow (dpow speedOfLight 5) (-1)) := by
  apply fun7_ext <;> native_decide

/-- Planck mass: `m_P² = ħc/G` has dimension `M²`. -/
theorem planck_mass_squared :
    dpow M 2 = dsub (dadd hbar speedOfLight) gravitationalConstant := by
  apply fun7_ext <;> native_decide

/-- Planck energy: `E_P = m_P c²` has dimension `M L² T⁻²`. -/
theorem planck_energy_dimension :
    dadd M (dpow speedOfLight 2) = energy := by
  apply fun7_ext <;> native_decide

/-- Planck temperature: `T_P = E_P / k_B` has dimension `Θ`. -/
theorem planck_temperature_dimension :
    dsub (dadd M (dpow speedOfLight 2)) boltzmann = Theta := by
  apply fun7_ext <;> native_decide

/-- Planck density: `ρ_P = m_P / l_P³` has dimension `M L⁻³`. -/
theorem planck_density_dimension :
    dsub M (dpow L 3) = density := by
  apply fun7_ext <;> native_decide

end Chemlab
