# Mathematical foundation

This is the math layer for chemlab. It is deliberately
separate from the foreign folding draft: same subject, but with one set of
symbols, explicit units, and claims that can be tested.

The document fixes the model that the syntax, the YAML, the Python reference
implementation and the planned Rust/WASM kernel will share. It does not
prescribe a renderer.

## 1. Graph and state

A molecule is a finite graph

```text
G = (V, E),  N = |V|,  i ∈ V
```

with a chosen root `r` (the anchor atom of the drawing). The depth of a node is

```text
d_i = graph distance from r to i,  D = max_i d_i
```

For a simple graph `D ≤ N − 1`. There is no separate magic `D_max`; if a
scenario needs a bound, it is a property of that graph, not a constant of the
model.

For each atom `i`:

| Symbol | Meaning | Source |
| --- | --- | --- |
| `z_i` | protons | `elements.yml: protons` |
| `x_i` | neutrons in the reference isotope | `elements.yml: neutrons` |
| `e_i` | electrons, `e_i = z_i` for a neutral atom | `elements.yml: electrons` |
| `s_i` | electrons per shell | `elements.yml: shells` |
| `A_i` | reference mass number | `elements.yml: reference_isotope` |
| `m_i` | mass | atomic/isotope mass, see below |
| `q_i` | effective charge | model choice, see below |
| `r_i, v_i` | position and velocity | simulation state |

The subtree rooted at `i` is `T_i`. Topological weights `Δμ_j` are defined in
§7.

## 2. Units

SI internally; Å, u and eV only at the display boundary.

| Quantity | Symbol | Unit |
| --- | --- | --- |
| position | `r` | m |
| velocity | `v` | m s⁻¹ |
| acceleration | `a` | m s⁻² |
| force | `F` | N = kg m s⁻² |
| potential energy | `U` | J = kg m² s⁻² |
| charge | `q` | C |
| permittivity | `ε₀` | F m⁻¹ |
| soft-core length | `ε` | m |
| time | `t`, `Δt` | s |
| mass | `m` | kg |
| topological weight | `Δμ` | dimensionless |

`ε` is a length. It is not the same symbol as `ε₀`; do not write `r + ε` with a
dimensionless number.

## 3. Atom model

### Mass

The exact mass of an isotope is

```text
m_i = z_i m_p + x_i m_n + z_i m_e − B_i / c²
```

For the first version use the tabulated atomic mass in unified units:

```text
m_i = atomic_mass_i × 1.66053906660e-27 kg
```

and switch to isotope masses when the isotope is selected in the UI. Mixing
atomic mass and isotope mass in one force calculation is a bug.

### Charge

The proton count is not the net charge. Two separate quantities:

```text
nuclear charge:  Q_i = z_i e
effective charge: q_i = (z_i − σ_i) e
```

`σ_i` is the screening/oxidation model. `σ_i = 0` is a bare nucleus and is only
appropriate for a hydrogen-like test. For molecules, `q_i` should be a partial
charge (Gasteiger, AM1, or a fitted model), not `z_i e`. The YAML exposes
`nuclear_charge` for the Coulomb term and leaves `q_i` to the charge model.
The stdlib reference is [`charges.py`](charges.py): a deterministic
electronegativity equalisation that preserves formal charges, treats
implicit hydrogens as virtual sites and falls back to formal charges for
metals and uncalibrated elements.

### Shells

`shells = [2, 8, 18, ...]` is the electron count per shell. It drives the
drawing and the screening model; it is not a force by itself.

## 4. Interactions

### Coulomb

With `k = 1/(4πε₀) = 8.9875517923e9 N m² C⁻²`, the soft-core potential energy is

```text
U_ij = k q_i q_j / sqrt(r_ij² + ε²)
```

and the force on `i` is

```text
F_ij = k q_i q_j (r_i − r_j) / (r_ij² + ε²)^(3/2)
```

Properties:

- finite at `r_ij = 0`;
- tends to `k q_i q_j / r_ij²` for `r_ij ≫ ε`;
- differentiable, so velocity Verlet can use it directly.

The sum runs over `j ≠ i`. For `N ≈ 140` all pairs are cheap; a cutoff is an
optimisation, not a requirement. If a cutoff `r_c` is added, multiply the force
by a smooth switching function `s(r)` and include its derivative in the energy.

### Bonds

A harmonic bond between atoms `i` and `j`:

```text
U_b = ½ k_b (r_ij − r₀)²
F_i = −k_b (r_ij − r₀) (r_i − r_j)/r_ij
```

`k_b` in N m⁻¹, `r₀` in m.

### Angles and dihedrals

A bond angle is centered on one atom and uses its two outgoing bonds. The
equilibrium value comes from `geometry.yml` (water H–O–H = 104.5°, methane
H–C–H = 109.47°, benzene C–C–C = 120°).

```text
U_angle = ½ k_θ (θ − θ₀)²
```

`k_θ` is in N m rad⁻², `θ` and `θ₀` in radians. The force is the chain rule of
this term on the three atoms; it has no component along the bisector when
`θ = θ₀`.

A dihedral is four atoms and is separate from a bond angle:

```text
U_dihedral = k_φ (1 + cos(n φ − δ))
```

`k_φ` in J. Peptide `φ`, `ψ`, `ω` and sugar pucker are dihedrals, not angle
pairs; they must not be stored as a single `degrees` value.

### Hydrogen bonds

A directional, saturating term:

```text
U_hb = −D w(r_ij)
F_i = D w'(r_ij) (r_i − r_j)/r_ij
```

`D` in J, `w(r)` is a `C¹` window that is zero outside `[r_min, r_max]`.
Clamp the **norm of the total** H-bond force per atom, not each pair, so the
sum does not change direction:

```text
||F_i,hb|| ≤ F_hb,max
```

Clamping is non-conservative; document it and do not expect energy conservation
while it is active.

## 5. Time integration

Use velocity Verlet for the conservative part:

```text
v(t + Δt/2) = v(t) + a(t) Δt/2
r(t + Δt)   = r(t) + v(t + Δt/2) Δt
a(t + Δt)   = F(r(t + Δt)) / m
v(t + Δt)   = v(t + Δt/2) + a(t + Δt) Δt/2
```

It is symplectic and second order, which matters on long chains. Semi-implicit
Euler is acceptable only when damping dominates; it drifts more.

### Adaptive substepping

Substep only when the local dynamics is stiff. A practical criterion is

```text
M = clamp(ceil(Δt / Δt_max), 4, 8)
Δt_max = η sqrt(ε / ||a||)
```

with `η ≈ 0.1…0.3`, or a step-doubling error estimate. A force threshold alone
is not enough: it ignores mass and curvature.

Substepping changes the trajectory. It improves accuracy; it does **not**
preserve the original integral exactly. That is a separate bookkeeping
property (§6).

## 6. Accumulators

Choose one physical quantity and keep it. We use impulse:

```text
Δp_i^(k) = F_i^(k) Δt_k
```

### Single sum

```text
I₁(i, N) = Σ_{k=1..N} ||Δp_i^(k)||
```

Units: N s = kg m s⁻¹. If a vector sum is needed, drop the norm and sum
components.

### Double sum

```text
I₂(T_i, N) = Σ_{k=1..N} ( Σ_{j∈T_i} Δp_j^(k) · Δμ_j )
```

`Δμ_j` is dimensionless and normalized in §7, so `I₂` has the same units as
`I₁`.

If the dashboard wants energy rather than impulse, use `U` and call the result
action (`J s`), not impulse. Do not mix `U` and `F` in one accumulator.

## 7. Topological weights

Raw depth is a bad weight: a deep chain dominates a compact core. Normalize per
subtree:

```text
Δμ_j = exp(−λ (d_j − d_i)) / Z_i
Z_i  = Σ_{k∈T_i} exp(−λ (d_k − d_i))
```

Then `Σ_{j∈T_i} Δμ_j = 1`. A simple uniform alternative is `Δμ_j = 1/|T_i|`.

`λ = ln 2 / 10` halves the weight every ten levels. The choice of `λ` is a
product decision, not a physical constant; record it in the scenario.

If a hub weight `h_j` is added, use a normalized degree or betweenness:
`h_j ∈ [0, 1]`. Combining mass, charge and hub terms requires explicit units:

```text
W_i = Σ_j (m_j + (α_q/α_m)|q_j| + (α_hub/α_m) h_j) α_m
```

or make the whole bracket dimensionless. Never add kilograms, coulombs and
counts without coefficients that carry units.

## 8. Outlier smoothing without losing the weighted sum

The goal is a dashboard that does not show a single spike multiplied by a
144-node subtree, while the accumulated value stays exact.

Let `w_k` be the weight of step `k` (for `I₂`, `w_k = Δt_k · Δμ_j`). Smooth in
the weighted domain:

```text
y_k  = w_k Δ_k
ỹ_k  = ỹ_{k−1} + clamp(y_k + R_{k−1} − ỹ_{k−1}, −δ_max w_k, +δ_max w_k)
R_k  = y_k + R_{k−1} − ỹ_k
```

With `R_0 = 0` this telescopes:

```text
Σ ỹ_k + R_N = Σ y_k
```

so the weighted sum is preserved exactly. If `w_k` is constant, the simpler
unweighted form is equivalent.

Important:

- the debt `R_k` can grow during a sustained ramp; bound it and reset it on a
  topology change or a scenario restart;
- if smoothing is applied to forces before integration, it changes the
  physics; keep raw and smoothed series separate;
- `clamp` must be defined component-wise or by vector norm; do not mix them;
- substepping and smoothing solve different problems: accuracy vs display.

### Kahan / Neumaier

For long sums use Neumaier rather than plain Kahan:

```text
t = S + y
if |S| ≥ |y|: c += (S − t) + y
else:         c += (y − t) + S
S = t
```

The compensated result is `S + c`. Kahan can lose the correction when the new
term is larger than the running sum.

## 9. Tests the kernel must pass

1. **Two charges.** Force and potential match the analytic `k q₁q₂/r²` and
   `k q₁q₂/r` for `r ≫ ε`; force is finite at `r = 0`.
2. **Harmonic oscillator.** Velocity Verlet keeps the energy drift below a
   stated tolerance over `10⁵` steps; semi-implicit Euler is measured against
   the same tolerance.
3. **Sum preservation.** For random deltas and varying weights,
   `Σ ỹ_k + R_N = Σ y_k` to machine precision.
4. **Kahan.** On a 144-level chain, Neumaier error is below naive summation by
   a stated factor.
5. **Substepping convergence.** `I₂(M=8)` and `I₂(M=16)` agree within tolerance;
   the spike is bounded and the trajectory does not blow up.
6. **Graph contract.** Benzene `(0)` is `C6H6`, the explicit ring is `C6H12`,
   and every atom's implicit hydrogens match the valence table.

## 10. Open decisions

- partial-charge model for `q_i` (formal charge vs Gasteiger/AM1);
- atomic mass vs selected isotope mass in the force loop;
- cutoff vs all-pairs Coulomb for the first kernel build;
- thermostat/damping model, if any;
- `λ` for the topological weight and whether `Δμ` is recomputed as the graph
  folds;
- whether the kernel exposes impulse (`I₁`, `I₂`) or energy/action first.

These are decisions to make with the first benchmark, not assumptions to bury
in the code.
