"""CIP priorities and R/S assignment from 3D coordinates.

The DSL already assigns E/Z from ``^``/``_`` markers on double bonds. This
module adds the tetrahedral half: rank the four substituents by the CIP rules,
then read the signed volume of the three highest-priority neighbours relative
to the lowest one. When the lowest substituent is an implicit hydrogen, its
direction is inferred as the opposite of the sum of the three heavy bonds.

    python3 core/stereo.py
"""

from __future__ import annotations

import argparse

try:
    from . import elements
    from .molecule import Molecule
except ImportError:
    import elements
    from molecule import Molecule


class StereoError(ValueError):
    """The stereocentre cannot be assigned."""


_ELEMENTS = None
_MAX_DEPTH = 8


def _atomic_number(symbol: str) -> int:
    global _ELEMENTS
    if _ELEMENTS is None:
        _ELEMENTS = {
            entry['symbol']: int(entry['number'])
            for entry in elements.load()['elements']
        }
    if symbol not in _ELEMENTS:
        raise StereoError(f'unknown element: {symbol}')
    return _ELEMENTS[symbol]


def _neighbours(molecule: Molecule, atom_id: int):
    result = []
    for bond in molecule.bonds:
        if bond.a == atom_id:
            result.append((bond.b, bond.order))
        elif bond.b == atom_id:
            result.append((bond.a, bond.order))
    return result


def _substituent_key(molecule: Molecule, atom_id: int, parent: int | None,
                     visited: frozenset[int], depth: int):
    atom = molecule.atoms[atom_id]
    if depth > _MAX_DEPTH or atom_id in visited:
        return (_atomic_number(atom.element), ())
    seen = visited | {atom_id}
    children = []
    for other, order in _neighbours(molecule, atom_id):
        if other == parent:
            continue
        repeats = max(1, round(order))
        child = _substituent_key(molecule, other, atom_id, seen, depth + 1)
        children.extend([child] * repeats)
    children.sort(reverse=True)
    return (_atomic_number(atom.element), tuple(children))


def cip_priorities(molecule: Molecule, center: int):
    """Return substituent ids in CIP order, highest first (``None`` = implicit H)."""
    if not 0 <= center < len(molecule.atoms):
        raise StereoError(f'atom {center} is out of range')
    atom = molecule.atoms[center]
    substituents = []
    for other, order in _neighbours(molecule, center):
        key = _substituent_key(molecule, other, center, frozenset({center}), 1)
        substituents.append((key, other))
    for _ in range(max(0, atom.hydrogens)):
        substituents.append(((1, ()), None))
    if len(substituents) != 4:
        raise StereoError(f'atom {center} does not have four substituents')
    substituents.sort(key=lambda item: item[0], reverse=True)
    ordered = [item[1] for item in substituents]
    keys = [item[0] for item in substituents]
    if len(set(map(repr, keys))) != 4:
        raise StereoError(f'atom {center} has duplicate CIP priorities')
    return ordered


def _vector(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(vector):
    length = (_dot(vector, vector)) ** 0.5
    if length == 0:
        raise StereoError('zero-length stereo vector')
    return (vector[0] / length, vector[1] / length, vector[2] / length)


def assign_rs(molecule: Molecule, center: int, positions: dict[int, tuple[float, float, float]]):
    """Return ``'R'``/``'S'`` for a tetrahedral centre with 3D positions."""
    ordered = cip_priorities(molecule, center)
    if center not in positions:
        raise StereoError(f'centre {center} has no position')
    origin = positions[center]

    def point(identifier: int):
        if identifier not in positions:
            raise StereoError(f'atom {identifier} has no position')
        return _vector(positions[identifier], origin)

    first, second, third = (point(ordered[index]) for index in range(3))
    lowest = ordered[3]
    if lowest is None:
        units = [_unit(vector) for vector in (first, second, third)]
        # The four tetrahedral directions sum to zero; the implicit H points
        # opposite the three heavy bonds.
        lowest_vector = tuple(-sum(unit[index] for unit in units) for index in range(3))
    else:
        lowest_vector = point(lowest)

    determinant = _dot(
        tuple(first[index] - lowest_vector[index] for index in range(3)),
        _cross(
            tuple(second[index] - lowest_vector[index] for index in range(3)),
            tuple(third[index] - lowest_vector[index] for index in range(3)),
        ),
    )
    return 'S' if determinant > 0 else 'R'

def stereocenters(molecule: Molecule, positions=None):
    """Map centre id to R/S (or None when priorities/positions are insufficient)."""
    result = {}
    for atom in molecule.atoms:
        if atom.element == 'H':
            continue
        try:
            ordered = cip_priorities(molecule, atom.id)
        except StereoError:
            continue
        if positions is None:
            result[atom.id] = None
            continue
        try:
            result[atom.id] = assign_rs(molecule, atom.id, positions)
        except StereoError:
            result[atom.id] = None
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('Use cip_priorities(molecule, center) and assign_rs(molecule, center, positions).')
    print('E/Z labels are already written to Bond.stereo by molecule.parse().')


if __name__ == '__main__':
    main()
