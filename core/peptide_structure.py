"""Atom-level peptide backbone assembly, pI and secondary structure.

The graph contains the backbone N/CA/C/O plus CB (and SG for cysteine); side
chains beyond CB are intentionally outside this first structural layer. It
supports peptide bonds, terminal OXT, disulfide SG-SG links, pI from residue
pKa values and Ramachandran-region assignment.

    python3 core/peptide_structure.py "ACDE"
"""

from __future__ import annotations

import argparse
import math

try:
    from . import residues
    from .molecule import Atom, Bond, Molecule, compute_hydrogens
except ImportError:
    import residues
    from molecule import Atom, Bond, Molecule, compute_hydrogens

PKA = {
    'N_term': 9.69,
    'C_term': 2.34,
    'D': 3.65,
    'E': 4.25,
    'C': 8.18,
    'Y': 10.07,
    'H': 6.00,
    'K': 10.53,
    'R': 12.50,
}
POSITIVE = {'K', 'R', 'H'}
NEGATIVE = {'D', 'E', 'C', 'Y'}


class PeptideError(ValueError):
    """Invalid peptide sequence, pair or angle."""


def _registry() -> dict[str, dict]:
    return {entry['code'].upper(): entry for entry in residues.load()}


def assemble(sequence: str) -> dict:
    sequence = str(sequence).strip().upper().replace(' ', '')
    if not sequence:
        raise PeptideError('empty peptide sequence')
    registry = _registry()
    bad = sorted(set(sequence) - set(registry))
    if bad:
        raise PeptideError(f'unknown residue code(s): {", ".join(bad)}')

    molecule = Molecule(source=f'peptide:{sequence}')
    atoms: list[Atom] = []
    bonds: list[Bond] = []
    residue_atoms = []

    def add(element: str) -> int:
        identifier = len(atoms)
        atoms.append(Atom(identifier, element))
        return identifier

    def link(first: int, second: int, order: float = 1.0) -> None:
        bonds.append(Bond(first, second, order, id=len(bonds)))

    previous_c = None
    for index, code in enumerate(sequence):
        n = add('N')
        ca = add('C')
        c = add('C')
        o = add('O')
        cb = add('C') if code != 'G' else None
        sg = add('S') if code == 'C' else None
        link(n, ca)
        link(ca, c)
        link(c, o, 2.0)
        if cb is not None:
            link(ca, cb)
        if sg is not None and cb is not None:
            link(cb, sg)
        if previous_c is not None:
            link(previous_c, n)
        residue_atoms.append({'index': index, 'code': code, 'atoms': {
            'N': n, 'CA': ca, 'C': c, 'O': o, 'CB': cb, 'SG': sg}})
        previous_c = c

    last = residue_atoms[-1]
    oxt = add('O')
    link(last['atoms']['C'], oxt)
    molecule.atoms = atoms
    molecule.bonds = bonds
    compute_hydrogens(molecule)
    return {
        'sequence': sequence,
        'molecule': molecule,
        'formula': molecule.formula(),
        'atoms': len(atoms),
        'bonds': len(bonds),
        'residue_atoms': residue_atoms,
        'n_term': residue_atoms[0]['atoms']['N'],
        'c_term': last['atoms']['C'],
        'oxt': oxt,
    }


def disulfide_bridges(assembly: dict, pairs: list[tuple[int, int]]) -> list[dict]:
    sequence = assembly['sequence']
    result = []
    seen = set()
    for first, second in pairs:
        if not (0 <= first < len(sequence) and 0 <= second < len(sequence)):
            raise PeptideError('disulfide index out of range')
        if first == second:
            raise PeptideError('a cysteine cannot bond to itself')
        if sequence[first] != 'C' or sequence[second] != 'C':
            raise PeptideError('disulfide pairs must both be cysteine')
        key = tuple(sorted((first, second)))
        if key in seen:
            raise PeptideError('duplicate disulfide pair')
        seen.add(key)
        sg1 = assembly['residue_atoms'][first]['atoms']['SG']
        sg2 = assembly['residue_atoms'][second]['atoms']['SG']
        assembly['molecule'].bonds.append(Bond(sg1, sg2, 1.0, id=len(assembly['molecule'].bonds)))
        compute_hydrogens(assembly['molecule'])
        result.append({'first': first, 'second': second, 'sg': [sg1, sg2]})
        assembly['formula'] = assembly['molecule'].formula()
    return result


def charge_at_ph(sequence: str, ph: float) -> float:
    if not 0 <= ph <= 14:
        raise PeptideError('pH must be between 0 and 14')
    sequence = str(sequence).strip().upper()
    charge = 1 / (1 + 10 ** (ph - PKA['N_term']))
    charge -= 1 / (1 + 10 ** (PKA['C_term'] - ph))
    for code in sequence:
        if code in POSITIVE:
            charge += 1 / (1 + 10 ** (ph - PKA[code]))
        elif code in NEGATIVE:
            charge -= 1 / (1 + 10 ** (PKA[code] - ph))
    return charge


def isoelectric_point(sequence: str) -> float:
    if not sequence:
        raise PeptideError('empty sequence')
    low, high = 0.0, 14.0
    for _ in range(80):
        middle = (low + high) / 2
        if charge_at_ph(sequence, middle) > 0:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def ramachandran_region(phi_deg: float, psi_deg: float) -> str:
    if not -180 <= phi_deg <= 180 or not -180 <= psi_deg <= 180:
        raise PeptideError('angles must be in [-180, 180]')
    if -100 <= phi_deg <= -30 and -70 <= psi_deg <= -10:
        return 'alpha'
    if -180 <= phi_deg <= -80 and 90 <= psi_deg <= 180:
        return 'beta'
    if -100 <= phi_deg <= -40 and 120 <= psi_deg <= 180:
        return 'ppII'
    if 30 <= phi_deg <= 90 and 0 <= psi_deg <= 90:
        return 'left_alpha'
    return 'coil'


def assign_secondary_structure(angles: list[tuple[float, float]]) -> list[str]:
    return [ramachandran_region(phi, psi) for phi, psi in angles]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sequence', nargs='?', default='ACDE')
    args = parser.parse_args()
    built = assemble(args.sequence)
    print('sequence:', built['sequence'])
    print('formula:', built['formula'], 'atoms:', built['atoms'], 'bonds:', built['bonds'])
    print('pI:', isoelectric_point(args.sequence))
    print('charge at pH 7:', charge_at_ph(args.sequence, 7.0))
    print('secondary:', assign_secondary_structure([(-60, -45), (-120, 130)]))


if __name__ == '__main__':
    main()
