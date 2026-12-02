"""Resolve molecular-graph atoms against the periodic-table data.

`molecule.py` knows symbols; `elements.yml` knows what a symbol means. This
module joins the two: every atom gets its reference isotope, standard atomic
mass, electron shells and nuclear charge, and a molecule gets a molar mass that
includes implicit hydrogens.

    python3 projects/chemlab/composition.py "c - c - [oh]"
"""

from __future__ import annotations

import argparse
import json
from functools import lru_cache

try:
    from . import elements as element_table
except ImportError:
    import elements as element_table

class CompositionError(ValueError):
    """A symbol in the graph is missing from the periodic table."""


# k * e in eV * pm: 8.9875517923e9 V*m * 1.602176634e-19 C * 1e12 pm/m.
COULOMB_EV_PM = 1439.9645478487878


@lru_cache(maxsize=1)
def element_index() -> dict[str, dict]:
    """Return ``symbol -> element record`` for the 118 elements."""
    document = element_table.load()
    errors = element_table.validate(document)
    if errors:
        raise CompositionError('invalid element table:\n' + '\n'.join(errors))
    return {element['symbol']: element for element in document['elements']}


def element_mass(symbol: str) -> float:
    try:
        return float(element_index()[symbol]['atomic_mass'])
    except KeyError as error:
        raise CompositionError(f'unknown element symbol {symbol!r}') from error


def coulomb_radius_pm(nuclear_charge: int, ionization_ev: float | None) -> float | None:
    """Radius where ``|V(r)|`` equals the measured first ionization energy."""
    if ionization_ev is None or ionization_ev <= 0:
        return None
    return round(COULOMB_EV_PM * nuclear_charge / ionization_ev, 3)


def coulomb_potential_ev(nuclear_charge: int, radius_pm: float) -> float:
    """Unscreened point-nucleus potential ``V(r) = -kZe^2/r`` in eV."""
    if radius_pm <= 0:
        raise CompositionError('radius must be positive')
    return -COULOMB_EV_PM * nuclear_charge / radius_pm


def reference_isotope(element: dict) -> dict:
    for isotope in element['isotopes']:
        if isotope['reference']:
            return isotope
    raise CompositionError(f"{element['symbol']}: no reference isotope")


def resolve_element(symbol: str) -> dict:
    """Return the element-level facts an atom inherits from the table."""
    try:
        element = element_index()[symbol]
    except KeyError as error:
        raise CompositionError(f'unknown element symbol {symbol!r}') from error
    isotope = reference_isotope(element)
    return {
        'number': element['number'],
        'element_name': element['name'],
        'element_name_ru': element['name_ru'],
        'category': element['category'],
        'atomic_mass': element['atomic_mass'],
        'reference_isotope': isotope['mass_number'],
        'neutrons': isotope['neutrons'],
        'shells': list(element['shells']),
        'shell_count': len(element['shells']),
        'nuclear_charge': element['nuclear_charge'],
        'electron_configuration': element['electron_configuration'],
    }


def resolve_atom(atom) -> dict:
    """Return the atom fields: isotope, mass, shells and Coulomb charge."""
    return {
        'id': atom.id,
        'element': atom.element,
        'hydrogens': atom.hydrogens,
        **resolve_element(atom.element),
    }


def implicit_hydrogens(molecule) -> int:
    return sum(atom.hydrogens for atom in molecule.atoms)


def molecular_mass(molecule) -> float:
    """Standard atomic weights, with implicit hydrogens added."""
    total = sum(element_mass(atom.element) for atom in molecule.atoms)
    total += implicit_hydrogens(molecule) * element_mass('H')
    return round(total, 6)


def resolve(molecule) -> dict:
    """Resolve every atom and summarize the molecule."""
    return {
        'formula': molecule.formula(),
        'mass': molecular_mass(molecule),
        'implicit_hydrogens': implicit_hydrogens(molecule),
        'atoms': [resolve_atom(atom) for atom in molecule.atoms],
    }


def main() -> None:
    from molecule import parse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('molecule', help='molecule text, e.g. "c - c - [oh]"')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()

    molecule = parse(args.molecule)
    payload = resolve(molecule)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f"{payload['formula']}  {payload['mass']} g/mol  "
          f"atoms={len(payload['atoms'])}  implicit H={payload['implicit_hydrogens']}")
    for atom in payload['atoms']:
        print(
            f"  #{atom['id']:<2} {atom['element']:<3} "
            f"mass={atom['atomic_mass']:<10} isotope={atom['reference_isotope']:<3} "
            f"shells={atom['shell_count']} Z={atom['nuclear_charge']}"
        )


if __name__ == '__main__':
    main()
