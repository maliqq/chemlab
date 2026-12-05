"""Oxidation states from the molecular graph.

The rule is the textbook electronegativity assignment: every bond's electrons
go to the more electronegative partner (equal elements split them), and implicit
hydrogens are counted explicitly. The formal charge is the starting point, so
the sum of oxidation states equals the net charge.

    python3 core/oxidation.py --id water
"""

from __future__ import annotations

import argparse

try:
    from . import elements
    from .molecule import Molecule, parse
except ImportError:
    import elements
    from molecule import Molecule, parse


class OxidationError(ValueError):
    """The molecule cannot be assigned oxidation states."""


_ELEMENTS = None


def _electronegativity() -> dict[str, float]:
    global _ELEMENTS
    if _ELEMENTS is None:
        _ELEMENTS = {
            entry['symbol']: float(entry['electronegativity'])
            for entry in elements.load()['elements']
            if entry.get('electronegativity') is not None
        }
    return _ELEMENTS


def oxidation_report(molecule: Molecule) -> dict:
    if not molecule.atoms:
        raise OxidationError('molecule has no atoms')
    electronegativity = _electronegativity()
    values = {atom.id: float(atom.charge) for atom in molecule.atoms}

    for bond in molecule.bonds:
        first = molecule.atoms[bond.a]
        second = molecule.atoms[bond.b]
        first_en = electronegativity.get(first.element)
        second_en = electronegativity.get(second.element)
        if first_en is None or second_en is None or first_en == second_en:
            continue
        if first_en > second_en:
            values[first.id] -= bond.order
            values[second.id] += bond.order
        else:
            values[first.id] += bond.order
            values[second.id] -= bond.order

    hydrogen_values: dict[int, float] = {}
    for atom in molecule.atoms:
        if atom.hydrogens <= 0:
            continue
        atom_en = electronegativity.get(atom.element)
        if atom_en is None or atom_en == 2.20:
            continue
        if atom_en > 2.20:
            values[atom.id] -= atom.hydrogens
            hydrogen_values[atom.id] = 1.0
        else:
            values[atom.id] += atom.hydrogens
            hydrogen_values[atom.id] = -1.0

    total = sum(values.values()) + sum(
        atom.hydrogens * hydrogen_values.get(atom.id, 0.0)
        for atom in molecule.atoms
    )
    return {
        'model': 'electronegativity-assignment/1',
        'net_charge': int(sum(atom.charge for atom in molecule.atoms)),
        'sum': total,
        'atoms': [
            {
                'id': atom.id,
                'element': atom.element,
                'formal': atom.charge,
                'oxidation': values[atom.id],
                'hydrogens': max(0, atom.hydrogens),
            }
            for atom in molecule.atoms
        ],
        'hydrogens': [
            {
                'parent': atom.id,
                'count': atom.hydrogens,
                'oxidation': hydrogen_values.get(atom.id, 0.0),
            }
            for atom in molecule.atoms
            if atom.hydrogens
        ],
    }


def oxidation_states(molecule: Molecule) -> list[float]:
    return [atom['oxidation'] for atom in oxidation_report(molecule)['atoms']]


def oxidation_of(molecule: Molecule, atom_id: int) -> float:
    for atom in oxidation_report(molecule)['atoms']:
        if atom['id'] == atom_id:
            return atom['oxidation']
    raise OxidationError(f'atom {atom_id} is not in the molecule')


def _library():
    try:
        from . import molecules
    except ImportError:
        import molecules
    return {entry['id']: entry for entry in molecules.load_all()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--id', default=None)
    args = parser.parse_args()
    entries = _library()
    if args.id is not None:
        if args.id not in entries:
            raise SystemExit(f'unknown molecule: {args.id}')
        selected = [entries[args.id]]
    else:
        selected = [
            entries[key]
            for key in ('water', 'methane', 'ammonia', 'benzene')
            if key in entries
        ]
    for entry in selected:
        report = oxidation_report(parse(entry['syntax']))
        print(f"{entry['id']} ({entry['name']}): sum {report['sum']:+.0f}")
        for atom in report['atoms']:
            print(
                f"  {atom['id']:>2} {atom['element']:<3} "
                f"formal {atom['formal']:+d}  OS {atom['oxidation']:+.0f}"
            )
        for hydrogen in report['hydrogens']:
            print(
                f"  H on {hydrogen['parent']:>2}: "
                f"{hydrogen['count']} x {hydrogen['oxidation']:+.0f}"
            )


if __name__ == '__main__':
    main()
