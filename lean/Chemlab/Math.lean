/-!
# `core/math.md` §8: telescoping outlier smoothing

The smoothing update is written as

`ỹ_k + R_k = y_k + R_{k-1}`.

If `R_0 = 0`, summing the recurrence preserves the total exactly:
`Σ_{k=1}^N ỹ_k + R_N = Σ_{k=1}^N y_k`.
-/

namespace Chemlab

/-- Sum of `f 1 + ... + f n` (zero for `n = 0`). -/
def partialSum (f : Nat → Rat) : Nat → Rat
  | 0 => 0
  | n + 1 => partialSum f n + f (n + 1)

/-- The telescoping identity behind outlier smoothing. -/
theorem telescope (y smoothed debt : Nat → Rat)
    (h : ∀ k, smoothed k + debt k = y k + debt (k - 1)) :
    ∀ n, partialSum smoothed n + debt n = partialSum y n + debt 0 := by
  intro n
  induction n with
  | zero => simp [partialSum]
  | succ n ih =>
      simp only [partialSum]
      rw [Rat.add_assoc (partialSum smoothed n) (smoothed (n + 1)) (debt (n + 1))]
      rw [h (n + 1)]
      simp only [Nat.add_sub_cancel]
      rw [Rat.add_comm (y (n + 1)) (debt n)]
      rw [← Rat.add_assoc (partialSum smoothed n) (debt n) (y (n + 1))]
      rw [ih]
      simp [Rat.add_assoc, Rat.add_comm, Rat.add_left_comm]

end Chemlab
