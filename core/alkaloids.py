"""Fused aromatic and alkaloid graphs with minimum-SSSR ring perception.

The graphs are stored as explicit atom/bond data derived from canonical SMILES
(``alkaloids.json``). Hydrogens are explicit, so the formula is exact without a
SMILES parser in the stdlib build. Ring perception uses
:func:`rings.minimum_cycle_basis`; naphthalene therefore reports two fused
six-rings, not one ten-membered cycle.

    python3 core/alkaloids.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from . import rings
    from .molecule import Atom, Bond, Molecule
except ImportError:
    import rings
    from molecule import Atom, Bond, Molecule

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'alkaloids.json'


class AlkaloidError(ValueError):
    """The alkaloid record is malformed."""


def load(path: Path = DEFAULT_FILE) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data, list):
        raise AlkaloidError('alkaloid file must be a list')
    return data


def molecule(record: dict) -> Molecule:
    atoms = []
    for index, atom in enumerate(record.get('atoms', [])):
        if 'element' not in atom:
            raise AlkaloidError(f"{record.get('id')}: atom {index} has no element")
        atoms.append(Atom(
            index,
            str(atom['element']),
            aromatic=bool(atom.get('aromatic')),
            charge=int(atom.get('charge', 0)),
        ))
    bonds = []
    for index, bond in enumerate(record.get('bonds', [])):
        bonds.append(Bond(
            int(bond['a']),
            int(bond['b']),
            float(bond.get('order', 1.0)),
            bool(bond.get('aromatic')),
            id=index,
        ))
    if not atoms:
        raise AlkaloidError(f"{record.get('id')}: no atoms")
    return Molecule(source=str(record.get('id', 'alkaloid')), atoms=atoms, bonds=bonds)


def report(record: dict) -> dict:
    mol = molecule(record)
    cycles = rings.analyze(mol.atoms, mol.bonds)
    return {
        'id': record['id'],
        'name': record.get('name', record['id']),
        'name_ru': record.get('name_ru', record.get('name', record['id'])),
        'smiles': record.get('smiles'),
        'formula': mol.formula(),
        'expected_formula': record.get('formula'),
        'atoms': len(mol.atoms),
        'bonds': len(mol.bonds),
        'rings': [
            {
                'size': cycle['size'],
                'aromatic': cycle['aromatic'],
                'type': cycle['type'],
                'atoms': cycle['atoms'],
            }
            for cycle in cycles
        ],
        'ring_sizes': sorted(cycle['size'] for cycle in cycles),
    }


def by_id(identifier: str, records=None) -> dict:
    for record in records if records is not None else load():
        if record['id'] == identifier:
            return record
    raise KeyError(identifier)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', default=None)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    records = load()
    if args.id:
        records = [by_id(args.id, records)]
    rows = [report(record) for record in records]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    for row in rows:
        print(f"{row['id']:<14} {row['formula']:<12} rings {row['ring_sizes']} "
              f"({row['atoms']} atoms, {row['bonds']} bonds)")
        for cycle in row['rings']:
            print(f"  {cycle['size']}-ring  {cycle['type']:<9} "
                  f"aromatic={cycle['aromatic']}")


if __name__ == '__main__':
    main()
