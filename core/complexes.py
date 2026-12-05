"""Coordination complexes: d-count, spin state and spin-only moment.

The module is a compact representation of the common teaching complexes. It
does not yet extend the DSL parser with dative bonds; the graph contract stays
in `molecule.py`, while a complex is described by a metal centre, its oxidation
state, the ligands and the ligand-field geometry.

    python3 core/complexes.py
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass

try:
    from . import elements
except ImportError:
    import elements


class ComplexError(ValueError):
    """The coordination complex is malformed."""


@dataclass(frozen=True)
class Ligand:
    name: str
    count: int
    charge: int = 0


@dataclass(frozen=True)
class Complex:
    id: str
    formula: str
    center: str
    oxidation: int
    ligands: tuple[Ligand, ...]
    charge: int
    geometry: str = 'octahedral'
    field: str = 'weak'  # weak / strong


COMPLEXES = (
    Complex('ferrocyanide', '[Fe(CN)6]4-', 'Fe', 2, (Ligand('CN', 6, -1),), -4, 'octahedral', 'strong'),
    Complex('ferricyanide', '[Fe(CN)6]3-', 'Fe', 3, (Ligand('CN', 6, -1),), -3, 'octahedral', 'strong'),
    Complex('hexaaquairon2', '[Fe(H2O)6]2+', 'Fe', 2, (Ligand('H2O', 6, 0),), 2, 'octahedral', 'weak'),
    Complex('cobalt_hexammine', '[Co(NH3)6]3+', 'Co', 3, (Ligand('NH3', 6, 0),), 3, 'octahedral', 'strong'),
    Complex('cu_tetrammine', '[Cu(NH3)4]2+', 'Cu', 2, (Ligand('NH3', 4, 0),), 2, 'square_planar', 'strong'),
    Complex('nickel_tetracarbonyl', '[Ni(CO)4]', 'Ni', 0, (Ligand('CO', 4, 0),), 0, 'tetrahedral', 'strong'),
    Complex('cisplatin', '[Pt(NH3)2Cl2]', 'Pt', 2,
            (Ligand('NH3', 2, 0), Ligand('Cl', 2, -1)), 0, 'square_planar', 'strong'),
)


_ELEMENTS = None


def _element(symbol: str) -> dict:
    global _ELEMENTS
    if _ELEMENTS is None:
        _ELEMENTS = {entry['symbol']: entry for entry in elements.load()['elements']}
    if symbol not in _ELEMENTS:
        raise ComplexError(f'unknown element: {symbol}')
    return _ELEMENTS[symbol]


def d_electrons(center: str, oxidation: int) -> int:
    """Number of d electrons for a transition-metal centre."""
    entry = _element(center)
    if entry.get('block') != 'd':
        raise ComplexError(f'{center} is not a d-block metal')
    if not 0 <= oxidation <= 8:
        raise ComplexError('oxidation state is outside 0..8')
    count = int(entry['group']) - oxidation
    if not 0 <= count <= 10:
        raise ComplexError(f'd-count {count} is outside 0..10')
    return count


def unpaired_electrons(d_count: int, geometry: str, field: str) -> int:
    """Crystal-field filling for octahedral/square-planar/tetrahedral sets."""
    if not 0 <= d_count <= 10:
        raise ComplexError('d-count is outside 0..10')
    if geometry not in {'octahedral', 'square_planar', 'tetrahedral'}:
        raise ComplexError(f'unsupported geometry: {geometry}')
    if field not in {'weak', 'strong'}:
        raise ComplexError(f'unsupported field: {field}')
    if geometry == 'tetrahedral':
        # Tetrahedral splitting is small: essentially always high spin.
        return d_count if d_count <= 5 else 10 - d_count
    if geometry == 'square_planar':
        # A large dx2-y2 gap makes d8 diamagnetic; d9 has one hole.
        if d_count == 8:
            return 0
        if d_count == 9:
            return 1
    if field == 'strong' or geometry == 'square_planar':
        # Fill the low-lying set first, then the upper set.
        lower = min(d_count, 6)
        upper = max(0, d_count - 6)
        if lower <= 3:
            low_unpaired = lower
        else:
            low_unpaired = 6 - lower  # 4 -> 2, 5 -> 1, 6 -> 0
        high_unpaired = upper if upper <= 3 else 4 - (upper - 3)
        return low_unpaired + high_unpaired
    return d_count if d_count <= 5 else 10 - d_count


def spin_only_moment(unpaired: int) -> float:
    if unpaired < 0:
        raise ComplexError('unpaired electrons must be non-negative')
    return math.sqrt(unpaired * (unpaired + 2))


def complex_report(complex_: Complex) -> dict:
    d_count = d_electrons(complex_.center, complex_.oxidation)
    unpaired = unpaired_electrons(d_count, complex_.geometry, complex_.field)
    ligand_charge = sum(ligand.count * ligand.charge for ligand in complex_.ligands)
    predicted_charge = complex_.oxidation + ligand_charge
    if predicted_charge != complex_.charge:
        raise ComplexError(
            f'{complex_.id}: charge balance {predicted_charge} != {complex_.charge}'
        )
    coordination = sum(ligand.count for ligand in complex_.ligands)
    return {
        'id': complex_.id,
        'formula': complex_.formula,
        'center': complex_.center,
        'oxidation': complex_.oxidation,
        'd_count': d_count,
        'geometry': complex_.geometry,
        'field': complex_.field,
        'coordination': coordination,
        'charge': complex_.charge,
        'unpaired': unpaired,
        'moment_bm': spin_only_moment(unpaired),
        'magnetic': 'diamagnetic' if unpaired == 0 else 'paramagnetic',
    }


def complex_by_id(identifier: str) -> Complex:
    for entry in COMPLEXES:
        if entry.id == identifier:
            return entry
    raise KeyError(identifier)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(f"{'complex':22s} {'d':>2s} {'unpaired':>8s} {'mu,BM':>6s}  geometry")
    for entry in COMPLEXES:
        report = complex_report(entry)
        print(
            f"{report['formula']:22s} {report['d_count']:2d} "
            f"{report['unpaired']:8d} {report['moment_bm']:6.2f}  {report['geometry']}"
        )


if __name__ == '__main__':
    main()
