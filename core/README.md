# chemlab

chemlab starts with several layers:

- [`elements.yml`](elements.yml) — all 118 elements, isotopes, shells and the
  Coulomb inputs.
- [`syntax.md`](syntax.md) — a small molecular-graph syntax.
- [`math.md`](math.md) — the mathematical foundation for the graph, forces,
  integration, accumulators and smoothing.
- [`biopolymers.yml`](biopolymers.yml) — DNA/RNA/protein literals, explicit
  base pairs and computed loops.

`elements.yml` is the data; `molecule.py` parses the graph syntax into plain
JSON; `math.md` is the contract the Python reference implementation and the
planned Rust/WASM kernel follow.

## Stack

Current: static HTML + Python 3. The landing and data pages are HTML; the
parsers, YAML validators and tests are Python 3.

Planned: a Rust/WASM kernel for simulation, and later a Lean 4 proof machine
for CI. Neither is required to run the current data, parsers or tests.

## Landing

The separate landing is [`../chemlab.html`](../chemlab.html), served at
**https://chemlab.korgoo.kg/** together with the table, 3D catalog and reactions
pages.

```sh
bun run build:landing   # core/landing-dist/index.html
bun run build           # all pages, assembled into public/
```

## Canonical IR (RFC-0001)

[`ir.py`](ir.py) defines the `chemlab.ir/v1` envelope and structural checks;
[`export_ir.py`](export_ir.py) wraps every stdlib-backed record in it. The
`primary` block is deterministic and built only from the DSL/YAML sources;
`enriched` stays empty until an optional scientific adapter fills it.

```sh
python3 core/export_ir.py      # core/ir-dist/all.json
python3 core/ir.py             # validate the generated bundle
```

The current bundle has 205 documents: 101 molecules, 13 reactions, 5
biopolymers, 33 constants (17 base + 16 derived), 45 particles and 8 exchange
topologies. Constants carry units and a seven-integer SI dimension vector
`[L, M, T, I, Theta, N, J]`.

### Optional scientific bridges

[`adapters/`](adapters/) holds lazy, independently runnable oracles for the IR.
Each bridge reads only the deterministic `primary` block, returns a small
`enriched` object and never teaches the stdlib parser a new dependency.

| Bridge | IR domain | What it cross-checks |
| --- | --- | --- |
| `rdkit_bridge.py` | molecule | 3D coordinates, Gasteiger charges, SSSR, SMILES/InChIKey, ADME/Lipinski |
| `astropy_bridge.py` | constant | CODATA base values and Planck/α identities |
| `scipy_bridge.py` | constant | independent CODATA values, derived cosmology constants, PMNS unitarity |
| `biopython_bridge.py` | biopolymer | length, GC content, reverse complement and translation |
| `viennarna_bridge.py` | biopolymer | MFE fold, dot-bracket and base-pair consistency |
| `particle_bridge.py` | particle | PDG id, mass, charge and spin for the Standard Model rows |
| `thermo_bridge.py` | reaction | standard enthalpy of reaction from Cantera GRI 3.0 |

```sh
python3 -m pip install -e '.[sci]'
python3 core/export_ir.py
for bridge in rdkit astropy scipy biopython viennarna particle thermo; do
  python3 core/adapters/${bridge}_bridge.py --ir core/ir-dist/all.json
done
```

RDKit covers all 101 molecules, Astropy 18 constants, SciPy 22, Biopython all
5 biopolymers, ViennaRNA 4 nucleic acids, Particle 20 Standard Model rows and
Cantera 8 of 13 reactions; unsupported rows are reported as skipped. The
standard `bun run build` and the base test job never import these packages.

## Molecule graph

```sh
python3 core/molecule.py "c - c - n - [^oh] - p - [_oh]"
python3 core/molecule.py "(0)" --json
```

The notation is graph-first and hydrogens stay implicit:

```text
c - c - n - [^oh] - p - [_oh]
(0)                 benzene, C6H6
(0) - c             toluene, C7H8
c{1} - c - c - c - c - c{1}   cyclohexane, C6H12
```

See [`syntax.md`](syntax.md) for atoms, bonds, groups, branches, ring templates,
explicit ring labels, `^`/`_` stereochemistry, formal charges, radicals and
compact polyatomic ions such as `[so4-2]`.

## Partial charges (simulation layer)

[`charges.py`](charges.py) turns formal charges into effective `q_i` values.
It uses a deterministic electronegativity equalisation: Pauling `chi` and
Parr-Pearson `eta` per element, a coordination-dependent shielding term and a
shift that keeps `sum(delta_i) = 0`. Formal charges are the base, so ions keep
their net charge. Implicit hydrogens are virtual sites and are reported
separately; metals and uncalibrated elements fall back to pure formal charges
with `supported = False`.

```sh
python3 core/charges.py --id water
python3 core/charges.py --id benzene --json
```

```python
from charges import charge_report
from molecule import parse

report = charge_report(parse('o'))
report['atoms'][0]['partial']       # O, negative
report['hydrogens'][0]['charge']    # per implicit H, positive
```

The model is the reference `q_i` source for the planned force field in
[`math.md`](math.md); it does not change `nuclear_charge` or the IR schema.

## Stereochemistry

E/Z is derived by the DSL from `^`/`_` markers on the alkene sides.
[`stereo.py`](stereo.py) adds the tetrahedral half: it ranks substituents with
CIP recursive rules and assigns R/S from 3D coordinates by the signed volume of
the three highest-priority neighbours relative to the lowest. When the lowest
substituent is an implicit hydrogen, its direction is inferred from the three
heavy bonds.

```python
from stereo import assign_rs, cip_priorities

cip_priorities(molecule, center)       # [Br, Cl, F, H]
assign_rs(molecule, center, positions) # 'R' or 'S'
```

## Fused rings and alkaloids

[`rings.py`](rings.py) now computes a **minimum cycle basis** (SSSR): it
enumerates simple cycles, sorts by size and greedily keeps a GF(2)-independent
set. Naphthalene therefore reports two fused six-rings, not one ten-membered
perimeter. [`alkaloids.py`](alkaloids.py) loads explicit atom/bond graphs from
[`alkaloids.json`](alkaloids.json) (generated from canonical SMILES):
naphthalene, purine, caffeine, nicotine, penicillin G and morphine. Ring
classification reuses the same `fused`/`spiro`/`bridged` relations.

```sh
python3 core/alkaloids.py --id morphine
python3 core/alkaloids.py --json
```

## Oxidation states and coordination complexes

[`oxidation.py`](oxidation.py) assigns each bond's electrons to the more
electronegative partner (equal elements split), counts implicit hydrogens
explicitly and starts from the formal charge; the resulting oxidation states
sum to the net charge. [`complexes.py`](complexes.py) represents the common
teaching complexes by a metal centre, oxidation state, ligands, geometry and
field strength, then reports the d-count, high/low-spin unpaired electrons and
spin-only moment.

```sh
python3 core/oxidation.py --id water
python3 core/complexes.py
```

```text
[Fe(CN)6]4-   d6  low spin   0 unpaired  μ = 0.00
[Fe(H2O)6]2+  d6  high spin  4 unpaired  μ = 4.90
[Cu(NH3)4]2+  d9  square     1 unpaired  μ = 1.73
```

## Simulation kernel: force field, integrator, accumulators

- [`forcefield.py`](forcefield.py) implements the §4 potential: soft Coulomb,
  harmonic bonds and angles, periodic dihedrals and a distance/direction
  hydrogen-bond term. Forces are central finite differences of the energy.
- [`integrator.py`](integrator.py) implements velocity Verlet, semi-implicit
  Euler for comparison and the adaptive substep count
  `M = clamp(ceil(dt / dt_max), 4, 8)`, `dt_max = eta sqrt(epsilon / |a|)`.
- [`accumulators.py`](accumulators.py) provides Neumaier/Kahan sums, uniform
  topological weights, impulse `sum(w_k delta_k)` and the outlier smoothing
  recurrence from §8, including its telescoping preservation test.

```sh
python3 core/forcefield.py
python3 core/integrator.py
python3 core/accumulators.py
```

The reference kernel is pure Python; the Rust/WASM hot loop will mirror the
same JSON-facing contracts.

## Element resolution

[`composition.py`](composition.py) joins the graph to the table. Every graph
atom gets `atomic_mass`, `reference_isotope`, `neutrons`, `shells`,
`shell_count` and `nuclear_charge`; every molecule gets `mass` (standard atomic
weights plus implicit hydrogens) and `implicit_hydrogens`. The same fields are
added to `molecule.py --json`, and the molecule and medicine reports print
g/mol.

```sh
python3 core/composition.py "c - c - [oh]"
python3 core/molecule.py "o" --json
```

```text
C2H6O  46.069 g/mol  atoms=3  implicit H=6
  #0  C   mass=12.011     isotope=12  shells=2 Z=6
  #1  C   mass=12.011     isotope=12  shells=2 Z=6
  #2  O   mass=15.999     isotope=16  shells=2 Z=8
```

## Small molecule library

The data is split across four YAML files:

- [`inorganic.yml`](inorganic.yml) — water, halogens, N2, oxides and hydrides.
- [`organic.yml`](organic.yml) — chains, benzene derivatives, fats and
  carbohydrates.
- [`polysaccharides.yml`](polysaccharides.yml) — repeat-unit data; `sugars.py`
  builds pyranose/furanose graphs and `build_graph()` links them into starch,
  cellulose, glycogen and chitin models.
- [`farm.yml`](farm.yml) — basic medicines with class and indication.
- [`biopolymers.yml`](biopolymers.yml) — DNA/RNA/protein literals and base
  pairs.

The examples:

```text
o                              water, H2O
f - f                          fluorine, F2
n # n                          nitrogen, N2
c - c - [oh]                   ethanol, C2H6O
(0)                            benzene, C6H6
C{20}                          twenty carbons, C20H42
C{17} - c(=o) - [oh]           stearic acid, C18H36O2
```

Every molecule is defined **only by its DSL syntax**; there is no separate
`formula` field. The display formula is computed from the parsed graph.

```sh
python3 core/molecules.py
python3 core/molecules.py --json
```

The molecule library currently has 96 entries, grouped in six layers:

- simple inorganic: water, hydrogen peroxide, ammonia, nitrogen, oxygen, ozone,
  halogens, hydrogen halides, CO2, SO2, SO3, H2S, PH3;
- alkalis and bases: NaOH, KOH, Ca(OH)2, Mg(OH)2, Ba(OH)2, Al(OH)3, Fe(OH)3;
- salts: NaCl, KCl, CaCl2, MgCl2, FeCl3, Na2CO3, CaCO3, NaHCO3, Na2SO4,
  CaSO4, CuSO4, KNO3, NaNO3, AgNO3, NH4Cl, Na3PO4;
- carbon chains: C5–C10 alkanes, branched C4/C5 isomers, cyclopropane,
  cyclopentane, butenes and butadiene;
- benzene family: benzene, toluene, phenol, aniline, chlorobenzene, benzoic
  acid, benzaldehyde, styrene, anisole, catechol, resorcinol, hydroquinone and
  1,4-dichlorobenzene;
- lipids: glycerol, butyric/caproic/palmitic/stearic/oleic acids, triacetin and
  tributyrin;
- carbohydrates: glyceraldehyde, open-chain ribose, glucose and fructose.

Long chains use the repeat shortcut: `C{20}` is twenty carbons with implicit
hydrogens, `C{17} - c(=o) - [oh]` is stearic acid. The polysaccharides are a
separate repeat-unit table (`glc{1000}`, `glcnac{1000}`) because their ring form
and glycosidic stereo are not atom graphs yet.

`test_molecules.py` validates every molecule syntax; `test_polysaccharides.py` validates the repeat units.

### Explicit ring positions

`(0)` has one attachment port, so a second benzene substituent is written as an
explicit aromatic ring with labels:

```text
c{0}([oh]) : c : c([oh]) : c : c : c : {0}      resorcinol, C6H6O2
c{0}(cl) : c : c : c(cl) : c : c : {0}          1,4-dichlorobenzene, C6H4Cl2
```

`c{0}` opens ring 0, the final `: {0}` closes it with an aromatic bond, and a
branch on any ring atom is that position's substituent.

### Where the DSL stops

- **fused aromatics in the DSL**: explicit ring labels still produce separate
  rings; fused systems are available as explicit graphs in `alkaloids.json`
  and are perceived correctly by the SSSR layer.
- **general polymers**: only `C{n}` carbon chains, named sugar residues and
  the `sugars.polymer()` builder have a repeat model; there is no general
  `[...]n` group syntax yet.
- **glycosidic branch layout**: `sugars.polymer()` supports alpha-1,6 branch
  topology, but the YAML DP stays illustrative rather than an atom-level
  structure of the full polymer.

Cyclic sugars are now built atom by atom (pyranose/furanose, substituent
stereochemistry, alpha/beta-1,4 and alpha-1,6 links); the remaining graph work
is fused aromatic perception and a general repeat-group syntax.

## Basic medicines

[`farm.yml`](farm.yml) is the small "pharmacy shelf": five common medicines,
each defined by the same DSL and checked for its formula.

```sh
python3 core/farm.py
```

```text
aspirin          C9H8O4    NSAID
paracetamol      C8H9NO2   analgesic / antipyretic
ibuprofen        C13H18O2  NSAID
metformin        C4H11N5   biguanide antidiabetic
salicylic acid   C7H6O3    keratolytic
```

Aspirin, paracetamol, ibuprofen and salicylic acid use the explicit ring
notation, so their ortho/para substitution is part of the graph rather than a
note. Metformin is acyclic and shows a biguanide chain.

Caffeine, nicotine, penicillin and morphine are deliberately absent: they need
fused rings, stereocentres or graphs too large for the current DSL. They belong
to the same "not yet" list as the sugar ring forms.

## Simple reactions

[`electrochemistry.py`](electrochemistry.py) holds 16 standard reduction potentials, balances two half reactions by the LCM of electrons, and implements cell EMF/Nernst plus Faraday mass/charge conversions. The `/reactions/` page exposes the potential table and a cell calculator.

The records also carry `entropy_j_k` and `water_state`; `reactions.gibbs_j`, `equilibrium_constant`, `le_chatelier` and `thermodynamics` power the ΔG/K calculator. `thermochemistry.py` holds standard formation enthalpies and checks every reaction by Hess’s law.

Each record now also carries `activation_energy_kj`, `catalyzed_activation_energy_kj`, `prefactor_per_s` and `orders`. `reactions.arrhenius`, `rate_constant`, `rate` and `energy_profile` provide the kinetics layer, and `/reactions/` renders a temperature/catalyst calculator with an energy-level diagram.

[`reactions.yml`](reactions.yml) is the reaction basement. Inputs and outputs
are derived from an equation of molecule ids, `energy_j` is the enthalpy change
in joules for the equation as written, and `catalyst` is an optional label:

```yaml
- id: 'hydrogen_combustion'
  name: 'Hydrogen combustion'
  name_ru: 'Горение водорода'
  equation: '2 hydrogen + oxygen -> 2 water'
  energy_j: -483600
  catalyst: 'Pt'
```

A coefficient is written before the id (`2 hydrogen`); the arrow is `->` or
`→`. [`reactions.py`](reactions.py) checks the required fields, known molecule
ids, atom and mass balance, numeric joules, and a non-empty catalyst when one is
present. It does not model kinetics or activation energy yet.

```sh
python3 core/reactions.py
python3 core/reactions.py --json
```

```text
13 reactions, atom-balanced; energy in joules per equation
hydrogen_combustion               -483.6 kJ  exothermic   Pt       2H2 + O2 -> 2H2O
sabatier_methanation              -165.0 kJ  exothermic   Ni       CO2 + 4H2 -> CH4 + 2H2O
ammonia_synthesis                  -92.4 kJ  exothermic   Fe       N2 + 3H2 -> 2NH3
water_electrolysis                 571.6 kJ  endothermic  —        2H2O -> 2H2 + O2
photosynthesis                    2802.0 kJ  endothermic  хлорофилл 6CO2 + 6H2O -> C6H12O6 + 6O2
```

The JSON payload exposes `inputs`, `outputs`, atom counts, `mass_in`/`mass_out`,
`energy_j`, `energy_kj`, `energy_kind`, `energy_per_gram_j` and the catalyst.
`test_reactions.py` checks the balanced library plus malformed, unknown and
unbalanced cases.

### Reaction catalog

[`reactions_page.py`](reactions_page.py) renders the records into a static
catalog at `core/reactions-dist/index.html`, published at
**https://chemlab.korgoo.kg/reactions/**. Each card shows the derived
equation, inputs, outputs, masses, both kJ and raw joules, the energy sign and
the catalyst. Search and filters cover exothermic/endothermic/catalyzed sets.

```sh
python3 core/reactions_page.py
bun run build:reactions
bun run build         # landing + table + catalog + reactions
```

## Particles and Feynman exchanges

[`particles.yml`](particles.yml) lists 45 records: six quarks, six leptons,
four gauge bosons (W⁺ and W⁻ are separate records), the Higgs scalar, two
baryons and nine exotic-hadron candidates (tetraquarks, pentaquarks, a
hexaquark, a glueball and a hybrid meson).
[`exchanges.yml`](exchanges.yml) defines eight basic diagrams by topology:
t-channel, s-channel, pair production, decay, emission and Compton scattering.

```sh
python3 core/particles.py
python3 core/particles_page.py
bun run build:particles
```

The page is **https://chemlab.korgoo.kg/particles/**. Diagrams are inline SVG
drawn at build time by `particles_page.py`; the particle records carry mass,
charge, spin, generation, antiparticle and interactions. The canonical DSL for
every exchange is written to `core/particles-dist/exchanges.dsl`, copied to
`/particles/exchanges.dsl`, and shown under each diagram.

## Standard Model table

[`standard_model_page.py`](standard_model_page.py) arranges the 17 fundamental
fields into three generations plus the gauge-boson column, and gives the Higgs
its own highlighted scalar card.

```sh
python3 core/standard_model_page.py
bun run build:standard-model
```

The page is **https://chemlab.korgoo.kg/standard-model/**.

## Constants, QCD and cosmology

[`scale_ladder.py`](scale_ladder.py) orders 17 characteristic lengths from the Planck length through QCD confinement, atoms, medicines, cells, planets, the galaxy and the cosmic horizon, with log10 span/nearest/between helpers.

[`stellar.py`](stellar.py) adds HR star data, mass–luminosity and lifetimes, fusion stages, supernova progenitors, white-dwarf/Chandrasekhar, neutron-star and black-hole compact objects.

[`dark_sector.py`](dark_sector.py) splits Ωm into Ωb/Ωc, implements w0wa dark energy and E(a)/comoving distance, Burkert/NFW rotation curves and H0/S8 tension helpers.

[`early_universe.py`](early_universe.py) adds the CMB Planck peak, T(z), the thermal epoch table, Saha recombination, the sound horizon, acoustic peak multipoles and the BAO scale.

[`nuclear.py`](nuclear.py) adds the Weizsäcker mass/binding curve, isotope masses, α/β/γ Q-values, half-life decay, U-235 fission and D–T/D–D/pp/CNO energies.

[`quantum.py`](quantum.py) adds particle-in-a-box energies/wavefunctions, rectangular tunnelling, oscillator levels, hydrogen energies and 1s radial density, Lyman/Balmer wavelengths, Bloch vectors and the CHSH inequality.

[`gravity.py`](gravity.py) adds Schwarzschild radius/photon sphere/ISCO, metric coefficients and redshift, lensing/Einstein radius, Hawking temperature/luminosity/evaporation, chirp mass, GW frequency and strain.

[`relativity.py`](relativity.py) adds Lorentz γ/rapidity, boosts and the invariant interval, time dilation/length contraction, velocity addition, relativistic momentum/energy with E²=(pc)²+(mc²)², and the Doppler shift.

[`statmech.py`](statmech.py) adds Carnot efficiency, Boltzmann/Shannon entropy, partition functions, Maxwell–Boltzmann speeds, Fermi–Dirac/Bose–Einstein occupations, Planck/Wien/Stefan–Boltzmann radiation and a 2D Metropolis Ising model.

[`matter.py`](matter.py) collects the matter-side references: ideal and van der Waals gases, Clausius–Clapeyron water/CO₂ phase diagrams, IR/NMR/UV-Vis tables with Beer–Lambert, and SC/BCC/FCC/HCP/diamond/NaCl lattice densities.

[`constants.yml`](constants.yml) holds CODATA 2018 and Planck 2018 inputs.
[`constants.py`](constants.py) derives c², 8πG/c⁴, the inverse fine-structure
constant, ρ_c, Λ, Λc² and the flat-ΛCDM age. The reference page is
**https://chemlab.korgoo.kg/constants/**.

[`qcd.py`](qcd.py) and [`qcd_page.py`](qcd_page.py) cover the three colour
charges, the gluon octet, two-loop α_s running with c/b/t thresholds, the QCD Lagrangian and
the basic quark/gluon vertices. Page: **https://chemlab.korgoo.kg/qcd/**.

[`cosmology.py`](cosmology.py) implements H(z), comoving/luminosity/angular
distances, lookback time, distance modulus and the comoving horizon;
[`cosmology_page.py`](cosmology_page.py) renders the Einstein and Friedmann
equations, the Planck density budget, curvature, the Friedmann a(t) chart and a
redshift-observables calculator. Page: **https://chemlab.korgoo.kg/cosmology/**.

```sh
python3 core/constants.py
python3 core/constants_page.py
python3 core/qcd_page.py
python3 core/cosmology_page.py
bun run build
```

## Maxwell and neutrinos

[`electromagnetism.py`](electromagnetism.py) adds Coulomb/dipole fields, Lorentz force, Faraday/motional EMF, series RLC impedance/resonance/Q, double/single-slit optics, Snell/Brewster and Malus. The Maxwell page exposes RLC and optics calculators.

[`maxwell_page.py`](maxwell_page.py) renders the four Maxwell equations, the
electromagnetic wave and \(c = 1/\sqrt{\mu_0\varepsilon_0}\). Page:
**https://chemlab.korgoo.kg/maxwell/**.

[`neutrinos.py`](neutrinos.py) holds the NuFIT mixing parameters, the PMNS
matrix, the full three-flavour vacuum probability and a constant-density MSW
Hamiltonian; [`neutrinos_page.py`](neutrinos_page.py) renders the mixing matrix,
normal/inverted/MSW \(\nu_\mu \to \nu_\tau\) curves and an \(L/E\) calculator.
Page: **https://chemlab.korgoo.kg/neutrinos/**.

## Pharmacology basics

The pharma table now covers 17 records across NSAIDs, neurotransmitters, a β-lactam, alkaloids, steroids and vitamins; `fraction_ionized` also accepts the `neutral` kind.

[`bio_pages.py`](bio_pages.py) renders four more biology routes from the existing layers: `/peptides/` (residue formulas and charge), `/biopolymers/` (pairs, dot-bracket and loops), `/polysaccharides/` (repeat-unit graphs) and `/geometry/` (VSEPR angles and bond lengths).

[`solutions.py`](solutions.py) covers pH of strong/weak acids and bases, pKa/pKb conversion, Henderson–Hasselbalch buffers and Ksp molar solubility for A_pB_q salts. The pharma page exposes the same calculators.

[`pharma.py`](pharma.py) holds approximate pKa values, acid/base
partitioning, the Hill dose-response and chiral-drug examples.
[`pharma_page.py`](pharma_page.py) renders the pKa table and calculator, the
dose-effect chart and the R/S chirality panel. Page:
**https://chemlab.korgoo.kg/pharma/**.

```sh
python3 core/pharma.py
python3 core/pharma_page.py
```

## Orbital mechanics and the Friedmann bridge

[`orbits.py`](orbits.py) implements the two-body specific energy
\(\varepsilon = v^2/2 - \mu/r\), the vis-viva equation, circular and escape
speeds, semi-major axis, eccentricity and the Kepler period.
[`orbits_page.py`](orbits_page.py) renders an interactive \(r, v\) calculator,
the \(v_c(r)\)/\(v_{esc}(r)\) chart and a Newtonian-cosmology panel
\(H^2 = 8\pi G\rho/3\) with \(\rho_c = 3H^2/(8\pi G)\). Page:
**https://chemlab.korgoo.kg/orbits/**.

```sh
python3 core/orbits.py
python3 core/orbits_page.py
```

## Solid state: bands, Fermi level and p-n junction

[`semiconductors.yml`](semiconductors.yml) holds the room-temperature inputs
for Si, Ge and GaAs: band gap, relative permittivity, intrinsic density and
mobilities. [`semiconductors.py`](semiconductors.py) scales \(n_i\) with
temperature, then computes the contact potential, the depletion width and its
split between the two sides, the areal junction capacitance, the peak field and
the Shockley \(I\)-\(V\) curve. It also classifies solids by band gap,
evaluates the Fermi–Dirac distribution and Fermi-level offset, and models the
BCS gap \(\Delta(T)\) and critical field \(B_c(T)\).
[`semiconductors_page.py`](semiconductors_page.py) renders the p/n schematic
with live doping, temperature and bias controls, plus band diagrams, the
Fermi–Dirac chart and a superconductor panel. Page:
**https://chemlab.korgoo.kg/semiconductors/**.

```sh
python3 core/semiconductors.py
python3 core/semiconductors.py --json
python3 core/semiconductors_page.py
bun run build:semiconductors
```

The model is the one-dimensional abrupt-junction approximation: no
generation-recombination current, no breakdown and no doping profile.

## Proteins and prions

[`enzymes.py`](enzymes.py) adds Michaelis–Menten, kcat/Km, competitive/noncompetitive/uncompetitive inhibition, apparent constants, Hill cooperativity and Lineweaver–Burk. The proteins page exposes an interactive v(S) simulator.

[`proteins.py`](proteins.py) curates simple proteins, the hemoglobin Hill
parameters, the Fe/chlorophyll comparison and the PrP^C/PrP^Sc states.
[`proteins_page.py`](proteins_page.py) renders the protein table, the
hemoglobin tetramer and heme schematics, an oxygen-saturation calculator, the
prion conversion diagram and a Ramachandran/dihedral panel. Page:
**https://chemlab.korgoo.kg/proteins/**.

```sh
python3 core/proteins.py --json
python3 core/proteins_page.py
```

## Proton channels (MVP)

[`electrophysiology.py`](electrophysiology.py) adds Na⁺/K⁺/Ca²⁺/Cl⁻ reversal potentials, the GHK voltage, a classic Hodgkin–Huxley RK4 action potential and the 3Na⁺/2K⁺/1ATP pump with its net current.

[`proton_channels.yml`](proton_channels.yml) starts the membrane layer with an
Hv1 record and a generic pore. [`proton_channels.py`](proton_channels.py)
calculates the thermal voltage, H⁺ equilibrium potential, driving force and
qualitative flux. [`proton_channels_page.py`](proton_channels_page.py) renders
the schematic membrane, gate, water wire and animated proton path with live
voltage/pH controls.

```sh
python3 core/proton_channels.py
python3 core/proton_channels_page.py
bun run build:proton-channels
```

Page: **https://chemlab.korgoo.kg/proton-channels/**. This is deliberately a
schematic MVP: the lipid bilayer is simplified and internal machines (ATP
synthase, bacteriorhodopsin, cytochrome c oxidase) are a later layer.

## Rings

Rings are a computed layer, not only a syntax feature. `molecule.py` adds a
`cycles` array to every `--json` payload:

- DFS cycle basis;
- ring size, atom ids and bond ids;
- aromaticity;
- relation to other rings: `fused`, `spiro` or `bridged`.

Templates such as `(0)` and explicit labels such as `c{0} ... {0}` remain
shortcuts; the graph is the source of truth. The current basis is not a
minimised SSSR, so a fused system can include the outer cycle until the
minimisation step lands.

```json
"cycles": [
  {"id": 0, "size": 6, "aromatic": true, "type": "isolated", "atoms": [0, 1, 2, 3, 4, 5]}
]
```

## Geometry and angles

[`geometry.yml`](geometry.yml) is atom-centric: sit on a center, look at its
peers, and read the angles. Implicit hydrogens are slots (`H1`, `H2`), not atoms
in the graph.

`export_catalog.py` attaches the `centers` block to each catalog item, and
[`src/chemlab3d/layout.ts`](../src/chemlab3d/layout.ts) uses the peer lengths as
bond rest lengths, adds VSEPR angle springs and places implicit hydrogens with
the recorded lengths and H-X-H angles. `BOND = 1.55` is only the fallback for
molecules without a geometry record.

```yaml
- id: 'water'
  molecule: 'water'
  centers:
    [
      {
        'atom': 'O',
        'index': 0,
        'context':
          {
            'shape': 'bent',
            'hybridization': 'sp3',
            'lone_pairs': 2,
            'implicit_h': 2,
          },
        'peers':
          [
            { 'name': 'H1', 'slot': 'H1', 'element': 'H', 'length_a': 0.958 },
            { 'name': 'H2', 'slot': 'H2', 'element': 'H', 'length_a': 0.958 },
          ],
        'angles': [{ 'between': ['H1', 'H2'], 'degrees': 104.5 }],
      },
    ]
```

`shape` provides the default angle set, and explicit `angles` override it:

The classic VSEPR trio is the first test set:

| molecule     | shape              | angle         |
| ------------ | ------------------ | ------------- |
| water, H2O   | bent               | H–O–H 104.5°  |
| ammonia, NH3 | trigonal pyramidal | H–N–H 107.0°  |
| methane, CH4 | tetrahedral        | H–C–H 109.47° |
| CO2          | linear             | O=C=O 180°    |
| ethane       | tetrahedral        | 109.47°       |
| ethylene     | trigonal planar    | 120°          |
| acetylene    | linear             | 180°          |
| benzene      | trigonal planar    | 120°          |

```sh
python3 core/geometry.py
```

```text
8 geometries, resolved against parsed molecules
water            water            centers=1  angles=1  first=104.5
methane          methane          centers=1  angles=6  first=109.471
benzene          benzene          centers=6  angles=18 first=120.0
```

`geometry.py` validates that the center is bonded to every heavy peer and that
the number of H slots does not exceed the atom's implicit hydrogens. Bond
lengths are stored with the peer. Dihedrals (peptide `phi`/`psi`/`omega`, sugar
pucker) are a separate layer, not a single angle field.

## Templates and residues

[`templates.yml`](templates.yml) is the named pragma layer. `molecule.py`
expands `@name` or `@name:port` into atoms and bonds, then ring perception runs
as usual. YAML records can refer to the same names:

```yaml
- id: 'toluene'
  syntax: '@benzene - c'
```

The registry currently contains benzene, pyridine, cyclohexane, furanose,
pyranose, amino acid backbone, proline, imidazole and indole.

[`residues.yml`](residues.yml) has the 20 standard amino acids. A residue is a
template reference plus a side-chain DSL fragment:

```yaml
- code: 'K'
  name: 'Lysine'
  template: 'amino_acid'
  side_chain: 'c - c - c - c - n'
  charge_ph7: 1
```

```sh
python3 core/residues.py
```

Peptide chains are residue-level for now:

```sh
python3 core/peptides.py "MKWVTF"
```

`peptides.py` builds a residue graph, sums the residue formulas, removes one
water per peptide bond and adds the side-chain charges. Example:

```text
AG: formula C5H10N2O3, charge +0, water losses 1
K:  formula C6H14N2O2, charge +1
DK: formula C10H19N3O5, charge +0
```

Atom-level peptide assembly is the next step: take the `amino_acid` template,
attach the side chain at `Calpha`, connect `C` of residue i to `N` of residue
i+1, and drop the `OH` oxygen. The residue graph already carries the order and
the formulas, so that assembly is mechanical.

Furanose and pyranose are present as **generic ring templates** with ports
(`1'`, `2'`, `3'`, `5'`). They are not yet a stereochemically complete sugar:
substituents, `^`/`_` and pucker still need to be filled in. Polysaccharides
remain repeat-unit data until that template is finished.

## DNA, RNA and proteins (MVP)

[`rna_folding.py`](rna_folding.py) adds a Nussinov maximum-pair fold with canonical pairs, a small Turner stack/hairpin energy model and strict dot-bracket import/export.

[`lipids.py`](lipids.py) adds PC/PE/PS/cardiolipin tails and charges, cholesterol, heme B, chlorophyll a (430/662 nm), NAD⁺/NADH redox and CoA.

[`nucleotides.py`](nucleotides.py) adds base/nucleotide formulas, complement/reverse-complement, GC/Tm, ATP hydrolysis and B-DNA rise/twist parameters.

[`peptide_structure.py`](peptide_structure.py) assembles an atom-level N/CA/C/O + CB/SG backbone, peptide bonds and terminal OXT, supports disulfide SG–SG links, computes pI/charge(pH) from residue pKa values and assigns Ramachandran α/β/PPII regions.

[`metabolism.py`](metabolism.py) summarises glycolysis (10 steps), the Krebs cycle (8 steps), pyruvate dehydrogenase, oxidative phosphorylation with P/O 2.5/1.5, the 32/30 ATP yield, bacteriorhodopsin/PMF and the Calvin cycle.

[`genetics.py`](genetics.py) covers coding/template transcription, exon splicing, replication, mutation classes (synonymous/missense/nonsense/stop-loss/frameshift/inframe), global Needleman–Wunsch alignment and Hardy–Weinberg with a χ² helper.

`biopolymers.yml` is machine-readable on purpose: `sequence` is a literal and
`pairs` is an explicit zero-based list. There is no dot-bracket string.

```yaml
- id: 'dna_hairpin'
  type: 'dna'
  sequence: 'GGGAAACCC'
  pairs: [[0, 8], [1, 7], [2, 6]]
```

```sh
python3 core/biopolymers.py
python3 core/biopolymers.py --json
```

The MVP provides:

- alphabet validation for DNA (`ACGT`), RNA (`ACGU`) and proteins;
- the standard genetic code in [`codons.py`](codons.py), translation and
  reverse complement;
- GC content;
- loop classification in [`loops.py`](loops.py): `hairpin`, `internal`,
  `bulge`, `multiloop`, `exterior`;
- crossing pairs are reported as `pseudoknot: true` instead of being forced
  into a nested loop.

```text
dna_hairpin          dna     n=9   loops=hairpin       GKP
dna_internal_loop    dna     n=12  loops=internal, hairpin
dna_codon_literal    dna     n=39  loops=-             MAIVMGR
peptide_literal      protein n=10  loops=-             MKWVTFISLL
```

The biopolymer layer is residue-level. It does not assemble atoms, sugars or
phosphates yet; that waits for the furanose/purine templates and a charge model.

## Element data

Each element now also carries `atomic_radius_pm`, `covalent_radius_pm`, `van_der_waals_radius_pm`, `ionic_radii`, `oxidation_states` and the full `ionization_energies_ev` list; every isotope carries `mass_u` and `mass_defect_u` (the latter computed against Z·mₚ + N·mₙ + Z·mₑ). The table card exposes these values and draws a periodic trend by group or period.

- Russian names are included as `name_ru`; the English `name` stays as the
  stable lookup key.

## Fields

| Key                                | Meaning                                                                                                                                                               |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `number`                           | atomic number, 1–118                                                                                                                                                  |
| `symbol`                           | IUPAC symbol                                                                                                                                                          |
| `name`                             | English name                                                                                                                                                          |
| `name_ru`                          | Russian name                                                                                                                                                          |
| `atomic_mass`                      | standard atomic weight; synthetic elements use the tabulated mass number                                                                                              |
| `category`                         | one of `alkali metal`, `alkaline earth metal`, `transition metal`, `post-transition metal`, `metalloid`, `nonmetal`, `halogen`, `noble gas`, `lanthanide`, `actinide` |
| `group`                            | 1–18; lanthanides and actinides use 3                                                                                                                                 |
| `period`                           | 1–7                                                                                                                                                                   |
| `block`                            | `s`, `p`, `d`, `f`                                                                                                                                                    |
| `phase`                            | `solid`, `liquid`, `gas` at standard conditions                                                                                                                       |
| `protons`, `neutrons`, `electrons` | counts for the reference isotope; a neutral atom has as many electrons as protons                                                                                     |
| `shells`                           | electrons per shell, innermost first                                                                                                                                  |
| `reference_isotope`                | mass number that supplies `neutrons`                                                                                                                                  |
| `nuclear_charge`                   | Z, the charge in the Coulomb term                                                                                                                                     |
| `first_ionization_ev`              | measured first ionization energy in eV, may be `null`                                                                                                                 |
| `electron_affinity_ev`             | electron affinity in eV, may be `null`                                                                                                                                |
| `electron_configuration`           | noble-gas shorthand; a leading `*` marks a predicted configuration                                                                                                    |
| `electronegativity`                | Pauling scale, may be `null`                                                                                                                                          |
| `density_g_cm3`                    | density at standard conditions, may be `null`                                                                                                                         |
| `melt_k`, `boil_k`                 | melting/boiling point in kelvin, may be `null`                                                                                                                        |
| `xpos`, `ypos`                     | grid position for the standard 18-column table; lanthanides and actinides sit on rows 9–10                                                                            |
| `isotopes`                         | natural isotopes, or the reference isotope for elements with none                                                                                                     |

### Isotopes

Each isotope record has `mass_number`, `abundance_percent` (null when not
natural), `neutrons`, `stable`, `half_life`, `half_life_unit`, `decay_modes`
and `reference`. Natural isotopes are all listed. For technetium, promethium
and the synthetic elements, the list contains the isotope whose mass number is
closest to the tabulated atomic mass; that isotope is marked `reference: true`.

### Coulomb attraction of the nucleus

The top-level `physics` block holds the constants. Per element,
`nuclear_charge` is Z and `first_ionization_ev` is the measured binding of the
loosest electron, so a visualization can compute the Coulomb well

```text
V(r) = -k * Z * e^2 / r
```

and compare it with the measured ionization energy. `first_ionization_ev` is
converted from the source's kJ/mol (1 eV = 96.4853321233 kJ/mol). The last 14
elements have no measured first ionization energy and carry `null`.

### Validation

[`elements.py`](elements.py) reads the table without a PyYAML dependency and
checks its invariants: 118 contiguous atomic numbers, unique numbers and
symbols, the documented fields, shell counts against protons/electrons,
reference-isotope consistency, isotope mass/neutron arithmetic, abundance sums,
unique 18-column grid positions, and the s/p-block group/column alignment.
[`test_elements.py`](test_elements.py) also cross-checks the symbol set against
the hardcoded `ELEMENTS` set in [`molecule.py`](molecule.py), so the two cannot
drift.

```sh
python3 core/elements.py          # 118 elements, 322 isotopes
bun run test                                  # Python + 3D layout
```

## Table layout and colors

[`table.py`](table.py) turns `xpos`/`ypos` into the standard 18-column,
10-row grid: rows 1–7 are the main table, row 8 is the gap, and rows 9–10 hold
the lanthanides and actinides in columns 3–17. The two f-block placeholders sit
at (3, 6) and (3, 7). Every category has one stable color, so the static page
reuses the same palette. On the page, group numbers 1–18 run across the top and
period numbers 1–7 down the left; the f-block rows are marked `6*` and `7*`.

```sh
python3 core/table.py
python3 core/table.py --json
```

```text
18 columns x 10 rows, 118 elements, 2 f-block placeholders
 1       H                                                                                             He
 2      Li     Be                                                          B      C      N      O      F     Ne
...
 6      Cs     Ba  57-71     Hf     Ta ...
 7      Fr     Ra 89-103     Rf     Db ...
```

| category              | color     |
| --------------------- | --------- |
| alkali metal          | `#d34d40` |
| alkaline earth metal  | `#d9812f` |
| transition metal      | `#b8860b` |
| post-transition metal | `#7fae9b` |
| metalloid             | `#159575` |
| nonmetal              | `#1f4fff` |
| halogen               | `#8259b5` |
| noble gas             | `#b6478c` |
| lanthanide            | `#8c6d46` |
| actinide              | `#607d8b` |

## Static table page

[`table_page.py`](table_page.py) renders the grid and the palette into
`core/table-dist/index.html`: one self-contained page with an
element button per cell and an inline property panel (mass, density, melting and
boiling points, electronegativity, ionization energy, electron affinity,
shells, configuration, phase, group/period/block and every isotope). The panel
also draws the unscreened Coulomb well `V(r) = -kZe²/r` and marks the radius
where it equals the measured first ionization energy. The page is published at
**https://chemlab.korgoo.kg/table/** and linked from the landing.

```sh
python3 core/table_page.py   # core/table-dist/index.html
bun run build:table                       # same, via bun
bun run build                     # all pages, assembled into public/
```

`test_table_page.py` checks the shell, all 118 buttons, grid placement, the
f-block placeholders, the legend, the Russian names, HTML escaping and that the
embedded JSON payload matches `elements.yml`.

## 3D catalog

[`adme-data.json`](adme-data.json) stores precomputed RDKit ADME/Lipinski descriptors for all 101 catalog molecules; `export_catalog.py` merges them by id and the catalog stage shows cLogP, HBD/HBA, TPSA and rotatable bonds.

[`chemlab3d.html`](../chemlab3d.html) is a Three.js catalog over the same
molecule graphs. [`export_catalog.py`](export_catalog.py) flattens the molecule
and medicine tables into `catalog-data.json`; `src/chemlab3d/layout.ts` turns
each graph into deterministic 3D coordinates with springs, repulsion, planar
rings and implicit hydrogens; `src/chemlab3d/viewer.ts` draws ball-and-stick
spheres and cylinders; `src/chemlab3d/main.ts` builds the searchable catalog and
the yaw/pitch/roll controls.

```sh
python3 core/export_catalog.py   # catalog-data.json
bun run build:catalog              # catalog-dist/index.html + app.js
bun run build                          # landing + table + catalog + reactions
```

The page is published at **https://chemlab.korgoo.kg/catalog/** and
linked from the landing and the table page.

Controls: drag changes **yaw** and **pitch**, the wheel zooms, and the three
sliders or their buttons set **yaw**, **pitch** and **roll**. `Кувырок`
runs a free rigid-body rotation about the intermediate principal axis, so the
model periodically flips — the Dzhanibekov / tennis-racket effect. `Сброс`
returns the orientation and camera to zero. Every heavy atom carries an element sign; clicking an atom opens
a card with its mass, reference isotope, shells, Coulomb charge and attached
hydrogens. `Подписи` hides the signs. Every molecule card is a projected 2D
thumbnail of its 3D layout; the URL hash (`#benzene`) selects a molecule, and
query parameters such as `?yaw=25&pitch=30&roll=15` preset an orientation and
pause the automatic tumble.

`test_export_catalog.py` checks the 101-item export; `catalog.test.ts` checks
that every layout has finite coordinates, stays near the bond rest length,
keeps rings planar and never puts two atoms on the same point.

## Source

Factual fields come from the
[Periodic-Table-JSON](https://github.com/Bowserinator/Periodic-Table-JSON)
dataset (retrieved 2026-12-01). Isotope masses, abundances, half-lives and
decay modes come from the `mendeleev` package's CIAAW/NUBASE-derived isotope
table. Russian names were added locally. Only factual fields and names are
used; the upstream prose, images and summaries are not copied. The upstream
repositories do not declare standard SPDX licenses, so check them before
redistributing the file outside this project.

## Deliberately missing

- oxidation states,
- atomic/ionic radii and higher ionization energies,
- discovery year and discoverer,
- an element-level radioactive flag (per-isotope `stable` is present).

Those can be a second, optional layer once the table renders.

## Next

The validator, the layout, the static page (with the property panel and the
Coulomb well), the graph-to-table join, the reaction basement and its catalog
landed with [`elements.py`](elements.py), [`table.py`](table.py),
[`table_page.py`](table_page.py), [`composition.py`](composition.py),
[`reactions.py`](reactions.py), [`reactions_page.py`](reactions_page.py) and
`bun run test`.

The remaining data gap is exact isotope masses: `elements.yml` carries standard
atomic weights and isotope mass numbers, not each isotope's measured mass.
Adding that needs a new isotope-mass source, so the next step is blocked until
one is chosen.

1. Give `composition.py` exact isotope masses once a source is added.
2. Add an energy-level diagram to the reaction catalog.
3. Add a group/period comparison view (density, melting point,
   electronegativity) on top of the same payload.
