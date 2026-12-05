# Molecular graph syntax

A small, readable notation for chemlab. It is graph-first, not a
replacement for SMILES: hydrogens are omitted, rings can be named templates,
and stereochemistry is a simple up/down marker.

```text
c - c - n - [^oh] - p - [_oh]
(0)
(0) - c
c{1} - c - c - c - c - c{1}
```

## Atoms

| Token | Meaning |
| --- | --- |
| `c`, `n`, `o`, `p`, `s` | carbon, nitrogen, oxygen, phosphorus, sulfur |
| `f`, `cl`, `br`, `i` | halogens |
| `b`, `si`, `se`, `as` | other common elements |
| `oh`, `nh2`, `ch3`, `sh` | element aliases: the suffix is a hint, hydrogens stay implicit |

All element tokens are lower-case. A two-letter token is first matched against
the element table, so `cl` is chlorine, not carbon + something. For a carbonyl
write `c = o`; `co` is cobalt.

## Bonds

| Token | Order |
| --- | --- |
| `-` | 1, single |
| `=` | 2, double |
| `#` | 3, triple |
| `:` | 1.5, aromatic |
| `~` | 1, unspecified |
| `.` | no bond; disconnect |

A missing bond means single. Spaces and line breaks are ignored.

## Chains, branches, groups

```text
c - c - n          linear chain
c(-oh) - n         OH is a branch; the main chain continues from the first c
c - [oh] - p       OH is a group and continues the chain: c-O-P
```

- `( ... )` is a **branch**. The main chain continues from the atom before it.
- `[ ... ]` is a **group/chain fragment**. The first atom attaches to the
  current atom and the last atom becomes the new current atom.
- Groups are useful for stereochemistry and for fragments such as `[^oh]`.

## Stereochemistry

`^` means up, `_` means down. It applies to the next atom or group:

```text
c - [^oh]      OH points up
c - [_oh]      OH points down
c - ^oh        same, without brackets
```

The marker is stored on the atom and on the bond that attaches it.

A double bond can carry E/Z stereo. Put `^`/`_` on the alkene carbons or on
their substituents; equal markers on the two sides mean Z, opposite markers
mean E:

```text
c - ^c = c - _c      E-but-2-ene
c - ^c = c - ^c      Z-but-2-ene
```

## Formal charges and radicals

A charge suffix on an atom inside brackets changes its valence:

```text
[na+1]      Na+
[cl-1]      Cl-
[mg+2]      Mg2+
[n+1]       NH4+
[o-]        OH- (one implicit hydrogen)
[c.]        CH3 radical
[c.1]       same, one unpaired electron
```

The suffix is `+`/`-` with an optional integer, and `.` with an optional
unpaired-electron count. Charges are stored as `charge_formal` and radicals as
`unpaired_e` in the JSON payload; `net_charge` sums the formal charges.

Compact polyatomic ions expand to the same charged atom graph:

```text
[nh4+1]
[so4-2]
[no3-1]
[po4-3]
[co3-2]
[hco3-1]
```

For an ion outside this table, write the atom-level charges directly, e.g.
`s(=o)(=o)(- [o-1])(- [o-1])`.

## Repeats

An upper-case element symbol followed by `{n}` is a linear chain of `n` atoms:

```text
C{20}            twenty carbons, C20H42
C{17} - c(=o) - [oh]      stearic acid, C18H36O2
C{8} - c = c - C{7} - c(=o) - [oh]   oleic acid, C18H34O2
```

Lower-case `c{0}` remains a ring label. The case distinction is deliberate:
upper-case `C{...}` is a repeat, lower-case `c{...}` is a ring.

## Rings

### Templates

A parenthesised number is a ring template:

| Template | Ring | Notes |
| --- | --- | --- |
| `(0)` | benzene | six aromatic carbons, C6H6 |
| `(1)` | pyridine | one aromatic nitrogen |
| `(2)` | cyclohexane | six saturated carbons, C6H12 |

The template attaches through its first atom. A template is a chain unit, so
`(0) - c` is toluene (C7H8).

### Named templates

`@name` expands a template from `templates.yml`; `@name:port` selects a port:

```text
@benzene                 benzene
@benzene - c             toluene
@pyridine                pyridine
@pyridine:2 - c          a substituent at pyridine position 2
@furanose:1'             a furanose skeleton
@proline                 proline residue
```

YAML records can use the same strings; `@benzene - [oh]` is a valid `syntax`
value. A template is a pragma: it expands to atoms and bonds, then ring
perception runs on the resulting graph.

### Explicit rings

`{n}` opens a ring at the current atom and closes it at a later atom with the
same label:

```text
c{1} - c - c - c - c - c{1}          cyclohexane, C6H12
c{0}([oh]) : c : c([oh]) : c : c : c : {0}   resorcinol, C6H6O2
```

The closure bond is single unless a bond token precedes the closing label.
`c{0}` opens ring 0; the final `: {0}` closes it with an aromatic bond. A branch
on any ring atom is that position's substituent, so explicit labels cover
ortho/meta/para patterns without a second template port.

## Polymer descriptors

`glc{1000}`, `glcnac{1000}` are repeat-unit descriptors, not atom graphs. They
are read by [`polysaccharides.py`](polysaccharides.py), which stores the residue
formula, linkage and DP. `molecule.py` deliberately does not parse them: the
sugar ring and glycosidic stereo are not represented yet.

## Implicit hydrogens

Hydrogens are never written. After the graph is built, each atom receives
`valence - sum(bond orders)` hydrogens:

| Element | Valence |
| --- | --- |
| H | 1 |
| B | 3 |
| C | 4 |
| N, P | 3 |
| O, S | 2 |
| F, Cl, Br, I | 1 |

Aromatic bonds count as 1.5. Examples:

```text
c            CH4
c - c        C2H6
c - o - c    C2H6O, an ether (the oxygen has no H)
c - [oh]     CH4O, methanol (the oxygen has one H)
(0)          C6H6
```

## Graph payload

`python3 core/molecule.py "c - c - n" --json` returns:

```json
{
  "source": "c - c - n",
  "formula": "C2H7N",
  "atoms": [
    {"id": 0, "element": "C", "aromatic": false, "stereo": null, "ring": null, "hydrogens": 3},
    {"id": 1, "element": "C", "aromatic": false, "stereo": null, "ring": null, "hydrogens": 2},
    {"id": 2, "element": "N", "aromatic": false, "stereo": null, "ring": null, "hydrogens": 2}
  ],
  "bonds": [
    {"a": 0, "b": 1, "order": 1.0, "aromatic": false, "stereo": null},
    {"a": 1, "b": 2, "order": 1.0, "aromatic": false, "stereo": null}
  ],
  "rings": [],
  "warnings": []
}
```

The JSON is deliberately renderer-independent. A planned Rust/WASM simulation
kernel can consume it directly; the browser can draw it without knowing the syntax.

## Current limits

- no automatic polyatomic-ion templates or isotopes yet; isotope labels are
  planned, while formal charges and radicals are supported atom by atom;
- no aromatic lower-case rule: aromaticity comes from `:` or a template;
- no ring-template substituent ports; `(0)` attaches through one atom;
- no coordinates, conformers or 3D geometry;
- tetrahedral stereochemistry is only `^`/`_`; double-bond E/Z is derived from
  those markers; full CIP R/S labels are assigned by `stereo.py` when 3D
  coordinates are available;
- hydrogens are implicit and not materialised as graph nodes.

Those are deliberate: the syntax should stay small enough to type by hand and
to review in a diff.
