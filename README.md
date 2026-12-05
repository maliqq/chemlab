# chem/lab

[![CI](https://github.com/maliqq/chemlab/actions/workflows/ci.yml/badge.svg)](https://github.com/maliqq/chemlab/actions/workflows/ci.yml)

An open-source molecular systems lab: 118 elements, a graph-first molecule DSL,
a small molecule and medicine library, DNA/RNA/protein literals, a periodic
table, a reaction catalog, a particle catalog with Feynman diagrams, the
Standard Model table and a Three.js molecule viewer.

- Site: **https://chemlab.korgoo.kg/**
- Periodic table: **https://chemlab.korgoo.kg/table/**
- 3D catalog: **https://chemlab.korgoo.kg/catalog/**
- Reactions: **https://chemlab.korgoo.kg/reactions/**
- Particles: **https://chemlab.korgoo.kg/particles/**
- Standard Model: **https://chemlab.korgoo.kg/standard-model/**
- Constants: **https://chemlab.korgoo.kg/constants/**
- QCD: **https://chemlab.korgoo.kg/qcd/**
- Cosmology: **https://chemlab.korgoo.kg/cosmology/**
- Proton channels: **https://chemlab.korgoo.kg/proton-channels/**
- Proteins and prions: **https://chemlab.korgoo.kg/proteins/**
- Pharma: **https://chemlab.korgoo.kg/pharma/**
- Peptides: **https://chemlab.korgoo.kg/peptides/**
- Biopolymers: **https://chemlab.korgoo.kg/biopolymers/**
- Polysaccharides: **https://chemlab.korgoo.kg/polysaccharides/**
- Geometry: **https://chemlab.korgoo.kg/geometry/**
- Orbits: **https://chemlab.korgoo.kg/orbits/**
- p-n junction: **https://chemlab.korgoo.kg/semiconductors/**
- Maxwell: **https://chemlab.korgoo.kg/maxwell/**
- Neutrino oscillations: **https://chemlab.korgoo.kg/neutrinos/**
- Source: **https://github.com/maliqq/chemlab**

An LLM-friendly map of the project is at **https://chemlab.korgoo.kg/llms.txt**.

## Quick start

```sh
bun install
bun run test        # 526 Python tests (61 optional bridge tests skip) + 13 TypeScript tests
bun run typecheck
bun run build       # deployable tree in public/
python3 -m pip install -e '.[sci]'   # optional adapters
```

`just test`, `just typecheck` and `just build` wrap the same commands.

## Structure

```text
chemlab.html                 landing
chemlab3d.html               3D catalog entry
src/chemlab3d/               Three.js layout, viewer and catalog
wasm/                        Rust scalar kernel (wasm32-unknown-unknown)
core/
  adapters/                  optional scientific bridges (lazy imports)
  elements.yml               118 elements, isotopes, shells, Coulomb inputs
  molecule.py                molecular-graph parser and formula
  charges.py                 partial/formal q_i charge model
  oxidation.py               oxidation states from electronegativity
  complexes.py               coordination complexes, d-count and spin
  stereo.py                  CIP priorities and R/S from 3D coordinates
  sugars.py                  pyranose/furanose graphs and glycosidic links
  alkaloids.py / .json       fused aromatics and alkaloid graphs
  solutions.py               pH, buffers, pKa/pKb and Ksp
  electrochemistry.py        potentials, Nernst cells and Faraday laws
  matter.py                  gas laws, phase diagrams, spectra and lattices
  forcefield.py              soft Coulomb, bonds, angles, dihedrals, H-bonds
  integrator.py              velocity Verlet and adaptive substepping
  accumulators.py            Neumaier sums, impulse and outlier smoothing
  molecules.py               small-molecule library loader
  reactions.py               balanced reactions, joules, catalysts
  particles.py                particle and exchange records
  table.py / table_page.py   periodic-table layout and static page
  reactions_page.py          reaction catalog page
  particles_page.py          particle catalog and Feynman diagrams
  standard_model_page.py     Standard Model table
  constants.py               physical constants and derived combinations
  constants_page.py          constants and equations page
  qcd.py / qcd_page.py       colour, gluon octet, running coupling, QCD
  cosmology_page.py          flat ΛCDM page
  proton_channels.py         Hv1 record, Nernst potential, driving force
  proton_channels_page.py    MVP membrane/proton-channel page
  proteins.py                simple proteins, hemoglobin Hill curve, prion states
  proteins_page.py           proteins, hemoglobin and prion page
  bio_pages.py               peptides, biopolymers, polysaccharides, geometry pages
  genetics.py                transcription, splicing, mutations, alignment, HW
  enzymes.py                 Michaelis-Menten, inhibition and Hill kinetics
  metabolism.py              glycolysis, Krebs, respiration and Calvin cycle
  electrophysiology.py       Nernst, GHK, Hodgkin-Huxley and Na/K pump
  mechanics.py               oscillators, normal modes, Kepler/N-body and fluids
  statmech.py                Carnot, quantum statistics, radiation and Ising
  electromagnetism.py        fields, Lorentz/Faraday, RLC and optics
  relativity.py              Lorentz transforms, dilation, momentum and energy
  gravity.py                 Schwarzschild, lensing, Hawking and GWs
  quantum.py                 box, tunnelling, hydrogen, spin and Bell
  nuclear.py                 Weizsacker masses, Q-values, decay and fusion
  early_universe.py          CMB, thermal history and acoustic peaks
  dark_sector.py             budget, w0wa, rotation curves and tensions
  stellar.py                 HR data, fusion, supernovae and compact objects
  scale_ladder.py            Planck length to cosmic horizon ladder
  peptide_structure.py       atom-level backbone, pI and secondary structure
  nucleotides.py             bases, nucleotides, duplex rules and helix geometry
  lipids.py                  phospholipids, cholesterol, heme, NAD, CoA, chlorophyll
  rna_folding.py             Nussinov fold, Turner stacks and dot-bracket
  adme-data.json             precomputed RDKit ADME/Lipinski descriptors
  pharma.py                  pKa, Hill response and chiral-drug data
  pharma_page.py             pKa, dose–effect and chirality page
  orbits.py                  specific energy, vis-viva and Kepler periods
  orbits_page.py             orbital-energy calculator and cosmology bridge
  semiconductors.yml         Si/Ge/GaAs gaps, permittivities, n_i, mobilities
  semiconductors.py          junction potential, depletion width, I-V
  semiconductors_page.py     bands, Fermi level, p-n junction and BCS
  maxwell_page.py            Maxwell equations and EM wave
  neutrinos.py               PMNS mixing and oscillation probability
  neutrinos_page.py          neutrino-oscillation schematic
  geometry.py                atom-centric angles and bond lengths
  biopolymers.py, codons.py  DNA/RNA/protein MVP
  test_*.py                  Python reference tests
```

The detailed contract lives in
[`core/README.md`](core/README.md).

The strict pre-GPU task split is in
[`docs/plan/pre-gpu.md`](docs/plan/pre-gpu.md).

The Nemotron graph/tree training and local-query playbook lives in
[`docs/ml/nemotron-graphs.md`](docs/ml/nemotron-graphs.md). The NVIDIA box has not arrived yet; this is docs-only until it does.

## Data and attribution

Element facts come from the Periodic-Table-JSON dataset; isotope masses,
abundances, half-lives and decay modes come from the `mendeleev`
CIAAW/NUBASE-derived table. Russian names were added locally. The upstream
projects do not declare standard SPDX licenses, so review their terms before
redistributing the data outside this project.

## License

Code is MIT licensed; see [LICENSE](LICENSE). Data files retain the attribution
and source notes in [`core/README.md`](core/README.md).
