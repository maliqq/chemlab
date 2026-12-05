"""Sugar ring graphs and glycosidic linkages.

The molecule DSL describes a graph, not a polymer. This module builds the
missing pyranose/furanose rings atom by atom and connects them with
alpha/beta-1,4 or alpha-1,6 glycosidic bonds. Hydrogens stay implicit; ring
stereochemistry is stored on the ring atoms as ``up``/``down``.

    python3 core/sugars.py
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

try:
    from .molecule import Atom, Bond, Molecule, compute_hydrogens
except ImportError:
    from molecule import Atom, Bond, Molecule, compute_hydrogens


class SugarError(ValueError):
    """The sugar or linkage is not supported."""


@dataclass(frozen=True)
class Sugar:
    id: str
    name: str
    ring: str  # pyranose / furanose
    carbons: int
    stereo: dict[int, str]
    c6: bool = True
    c2: str = 'oh'  # oh / nac


SUGARS = {
    'glc': Sugar('glc', 'glucose', 'pyranose', 6, {1: 'down', 2: 'down', 3: 'up', 4: 'down', 5: 'up'}),
    'gal': Sugar('gal', 'galactose', 'pyranose', 6, {1: 'down', 2: 'down', 3: 'up', 4: 'up', 5: 'up'}),
    'man': Sugar('man', 'mannose', 'pyranose', 6, {1: 'down', 2: 'up', 3: 'up', 4: 'down', 5: 'up'}),
    'xyl': Sugar('xyl', 'xylose', 'pyranose', 5, {1: 'down', 2: 'down', 3: 'up', 4: 'down'}, c6=False),
    'glcnac': Sugar('glcnac', 'N-acetylglucosamine', 'pyranose', 6,
                    {1: 'down', 2: 'down', 3: 'up', 4: 'down', 5: 'up'}, c2='nac'),
}

# Ring atom ids inside one residue; substituents are numbered dynamically so
# every residue is a contiguous block of atom ids.
RING_O = 0
C1, C2, C3, C4, C5 = 1, 2, 3, 4, 5

def sugar(identifier: str) -> Sugar:
    if identifier not in SUGARS:
        raise SugarError(f'unknown sugar: {identifier}')
    return SUGARS[identifier]


def _residue(sugar_: Sugar, offset: int, anomer: str, anomeric_oh: bool):
    if anomer not in {'alpha', 'beta'}:
        raise SugarError("anomer must be 'alpha' or 'beta'")
    atoms: list[Atom] = []
    bonds: list[Bond] = []
    next_id = 6 if sugar_.c6 else 6
    if sugar_.c6:
        next_id = 7

    def atom(local: int, element: str, stereo: str | None = None):
        atoms.append(Atom(offset + local, element, stereo=stereo))
        return offset + local

    def bond(a: int, b: int, order: float = 1.0):
        bonds.append(Bond(offset + a, offset + b, order))

    ring_size = 6 if sugar_.ring == 'pyranose' else 5
    atom(RING_O, 'O')
    for local in range(C1, C1 + ring_size - 1):
        atom(local, 'C', sugar_.stereo.get(local - C1 + 1))
    bond(RING_O, C1)
    for local in range(C1, C1 + ring_size - 2):
        bond(local, local + 1)
    bond(C1 + ring_size - 2, RING_O)
    if sugar_.c6:
        atom(6, 'C')
        bond(C5, 6)

    ports = {'c1': offset + C1}

    ports['o1'] = None
    if anomeric_oh:
        o1 = next_id
        next_id += 1
        atom(o1, 'O')
        bond(C1, o1)
        ports['o1'] = offset + o1

    x2 = next_id
    next_id += 1
    atom(x2, 'N' if sugar_.c2 == 'nac' else 'O')
    bond(C2, x2)
    if sugar_.c2 == 'nac':
        carbonyl = next_id
        next_id += 1
        oxygen = next_id
        next_id += 1
        methyl = next_id
        next_id += 1
        atom(carbonyl, 'C')
        atom(oxygen, 'O')
        atom(methyl, 'C')
        bond(x2, carbonyl)
        bond(carbonyl, oxygen, 2.0)
        bond(carbonyl, methyl)

    o3 = next_id
    next_id += 1
    atom(o3, 'O')
    bond(C3, o3)
    o4 = next_id
    next_id += 1
    atom(o4, 'O')
    bond(C4, o4)
    ports['o4'] = offset + o4
    ports['o6'] = None
    if sugar_.c6:
        o6 = next_id
        next_id += 1
        atom(o6, 'O')
        bond(6, o6)
        ports['o6'] = offset + o6

    atoms[C1].stereo = 'down' if anomer == 'alpha' else 'up'
    return atoms, bonds, ports

def _merge(molecule: Molecule, atoms, bonds):
    molecule.atoms.extend(atoms)
    molecule.bonds.extend(bonds)


def monomer(identifier: str, anomer: str = 'beta') -> Molecule:
    sugar_ = sugar(identifier)
    atoms, bonds, _ = _residue(sugar_, 0, anomer, True)
    molecule = Molecule(source=f'{identifier}-{anomer}')
    _merge(molecule, atoms, bonds)
    compute_hydrogens(molecule)
    return molecule


def polymer(identifier: str, count: int, linkage: str = 'alpha-1,4',
            branches=()) -> Molecule:
    """Build a linear or branched sugar graph.

    ``linkage`` is ``alpha-1,4``/``beta-1,4``/``alpha-1,6``.
    ``branches`` is an iterable of ``(main_residue_index, branch_length)``.
    """
    if count < 1:
        raise SugarError('count must be positive')
    if linkage not in {'alpha-1,4', 'beta-1,4', 'alpha-1,6', 'beta-1,6'}:
        raise SugarError(f'unsupported linkage: {linkage}')
    anomer = 'alpha' if linkage.startswith('alpha') else 'beta'
    branch_link = 'alpha-1,4'
    molecule = Molecule(source=f'{identifier}-{linkage}')
    residues = []

    for index in range(count):
        offset = len(molecule.atoms)
        residues.append((offset, _residue(sugar(identifier), offset, anomer, index == count - 1)))
        atoms, bonds, ports = residues[-1][1]
        _merge(molecule, atoms, bonds)
        if index:
            previous = residues[index - 1][1][2]
            molecule.bonds.append(Bond(previous['c1'], ports['o4']))
            molecule.atoms[previous['c1'] - 0].stereo = 'down' if anomer == 'alpha' else 'up'

    for main_index, length in branches:
        if not 0 <= main_index < count:
            raise SugarError(f'branch anchor {main_index} is outside the chain')
        anchor = residues[main_index][1][2]
        if anchor['o6'] is None:
            raise SugarError('branch linkage needs a C6 hydroxyl')
        branch_residues = []
        for index in range(length):
            offset = len(molecule.atoms)
            branch_residues.append((offset, _residue(sugar(identifier), offset, 'alpha', False)))
            atoms, bonds, ports = branch_residues[-1][1]
            _merge(molecule, atoms, bonds)
            if index:
                previous = branch_residues[index - 1][1][2]
                molecule.bonds.append(Bond(previous['c1'], ports['o4']))
        molecule.bonds.append(Bond(branch_residues[-1][1][2]['c1'], anchor['o6']))
        molecule.atoms[branch_residues[-1][1][2]['c1']].stereo = 'down'
    compute_hydrogens(molecule)
    return molecule


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    for identifier in SUGARS:
        free = monomer(identifier, 'beta')
        chain = polymer(identifier, 3, 'alpha-1,4')
        print(f"{identifier:7s} monomer {free.formula():12s} trimer {chain.formula()}")


if __name__ == '__main__':
    main()
