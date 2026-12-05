# Lean 4 proofs and `chemlab-verify`

Pure Lean 4 (no Mathlib). Two roles:

- `Chemlab/Dimensions.lean` — SI dimension algebra over `Fin 7 → Int`, including
  `μ₀ε₀`, the fine-structure constant and Planck-unit dimensions.
- `Chemlab/Reactions.lean` — atom and charge conservation for balanced reactions.
- `Chemlab/Math.lean` — telescoping identity for outlier smoothing from
  `core/math.md` §8.
- `Chemlab/Verify.lean` + `Main.lean` — `chemlab-verify`, a JSON checker for the
  generated `chemlab.ir/v1` bundle.

```sh
cd lean
lake build                         # proofs, no sorry
lake build chemlab-verify
lake exe chemlab-verify --ir ../core/ir-dist/all.json
```

The checker validates molecule graphs, reaction charge/atom/mass balance,
biopolymer pair bounds and pseudoknots, constant dimension vectors, particle
metadata, exchange processes and the `primary`/`enriched` bridge boundary. It
prints a JSON certificate and exits non-zero on any error. CI runs it in the
`lean-verify` job.
