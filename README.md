# chem/lab

[![CI](https://github.com/maliqq/chemlab/actions/workflows/ci.yml/badge.svg)](https://github.com/maliqq/chemlab/actions/workflows/ci.yml)

An open-source molecular systems lab: 118 elements, a graph-first molecule DSL,
a small molecule and medicine library, DNA/RNA/protein literals, a periodic
table, a reaction catalog and a Three.js molecule viewer.

- Site: **https://chemlab.korgoo.kg/**
- Periodic table: **https://chemlab.korgoo.kg/table/**
- 3D catalog: **https://chemlab.korgoo.kg/catalog/**
- Reactions: **https://chemlab.korgoo.kg/reactions/**
- Source: **https://github.com/maliqq/chemlab**

An LLM-friendly map of the project is at **https://chemlab.korgoo.kg/llms.txt**.

## Quick start

```sh
bun install
bun run test        # Python data layers + TypeScript 3D layout
bun run typecheck
bun run build       # deployable tree in public/
```

`just test`, `just typecheck` and `just build` wrap the same commands.

## Structure

```text
chemlab.html                 landing
chemlab3d.html               3D catalog entry
src/chemlab3d/               Three.js layout, viewer and catalog
core/
  elements.yml               118 elements, isotopes, shells, Coulomb inputs
  molecule.py                molecular-graph parser and formula
  molecules.py               small-molecule library loader
  reactions.py               balanced reactions, joules, catalysts
  table.py / table_page.py   periodic-table layout and static page
  reactions_page.py          reaction catalog page
  geometry.py                atom-centric angles and bond lengths
  biopolymers.py, codons.py  DNA/RNA/protein MVP
  test_*.py                  Python reference tests
```

The detailed contract lives in
[`core/README.md`](core/README.md).

## Data and attribution

Element facts come from the Periodic-Table-JSON dataset; isotope masses,
abundances, half-lives and decay modes come from the `mendeleev`
CIAAW/NUBASE-derived table. Russian names were added locally. The upstream
projects do not declare standard SPDX licenses, so review their terms before
redistributing the data outside this project.

## License

Code is MIT licensed; see [LICENSE](LICENSE). Data files retain the attribution
and source notes in [`core/README.md`](core/README.md).
