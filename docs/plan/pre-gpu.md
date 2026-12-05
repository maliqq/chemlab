# Pre-GPU plan

**Status:** active. The NVIDIA/Nemotron box has not arrived; no GPU-dependent
work is allowed in this cycle.

The backlog is split into three strict buckets so that each task has one branch,
one PR and one verification path.

## A. Already done

- Domain navigation, mobile layout and 13-page assembly.
- Proteins/prions page: hemoglobin, chlorophyll, PrP^C/PrP^Sc, dihedrals.
- RFC-0001 Slice 1A (canonical IR), 1B (RDKit bridge), 2A/2B (Lean proofs +
  `chemlab-verify` + CI), 3A (charges/E-Z), 3B (domain sci bridges).
- Cosmology curvature + radiation calculator (#34).
- Nemotron graph/tree playbook and deferred status docs.

## B. Pre-GPU goals for this cycle

These are independent and do not require the NVIDIA box or the Nemotron
checkpoint.

| #   | Goal                                                               | Issue  | Branch                       | Done when                                             |
| --- | ------------------------------------------------------------------ | ------ | ---------------------------- | ----------------------------------------------------- |
| G1  | Proton-channel record switcher + generic pore                      | #25    | `feat/proton-switcher`       | dropdown switches records, values update, tests       |
| G2  | Three-flavour neutrino oscillations with δ_CP, Δm²₂₁ and hierarchy | #57    | `feat/neutrino-3flavour`     | Python + JS probabilities, chart, tests               |
| G3  | QCD running with flavour thresholds and two loops                  | #58    | `feat/qcd-running`           | α_s(Q) matches thresholds and reference values, tests |
| G4  | Cosmological observables vs redshift                               | #35    | `feat/cosmology-observables` | H(z), χ(z), d_L, d_A, μ(z), lookback, tests           |
| G5  | Pharmacology pKa, dose–effect and chirality                        | #71–73 | `feat/pharma-basics`         | calculators/content, tests                            |
| G6  | Pre-GPU milestone verification                                     | —      | `main`                       | tests, typecheck, build, deploy, smoke                |
| G7  | Lean proofs + `chemlab-verify` + domain sci bridges                | #64–65, #67 | `feat/rfc-0001-lean4`, `feat/rfc-0001-sci-bridges` | proofs/verifier + 61 bridge tests, CI green |

Every goal is finished only when:

```sh
bun run test
bun run typecheck
bun run build
```

are green, the page is assembled, the live route returns 200, and the relevant
TODO checkbox is updated.

## Completion log

| Goal                       | Status | Evidence                                                        |
| -------------------------- | ------ | --------------------------------------------------------------- |
| G1 proton switcher         | done   | PR #83, browser switches Hv1 ↔ generic, 7 tests                 |
| G2 three-flavour neutrinos | done   | PR #84, unitarity + hierarchy + MSW, 5 tests                    |
| G3 QCD running             | done   | PR #85, thresholds 1.27/4.18/172.5 GeV, 4 tests                 |
| G4 cosmology observables   | done   | PR #86, H/χ/dL/dA/μ/horizon, 226 tests                          |
| G5 pharma basics           | done   | PR #87, pKa + Hill + chirality, 231 tests                       |
| G6 verification/deploy     | done   | build clean; 14/14 live routes 200; nav and feature grep checks |
| G7 Lean verifier + bridges | done   | PR #90 (Lean) and #91 (sci bridges), CI `lean-verify` + `sci-adapters` |

## C. GPU-blocked

- Nemotron SFT/LoRA/QLoRA.
- Local vLLM serving and graph/tree question answering.
- Any training benchmark or model-weight artifact.

These stay in `TODO.md` Epic 10/11 and `docs/ml/nemotron-*.md`; they start after
the Linux/NVIDIA machine arrives.

## D. Dependency-blocked

- Full atom-level peptide/membrane assembly (needs the structural layer, not a
  GPU).
- Slice 4A protein torsion viewer: needs the atom-level peptide structural
  layer above (no 3D protein coordinates exist in the repo yet).

## E. Rules

- One goal = one branch = one PR.
- No mixing GPU docs/experiments with site features.
- No model weights in git.
- Deploy only after the full test/build chain passes.
