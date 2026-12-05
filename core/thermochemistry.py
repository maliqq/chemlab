"""Standard formation enthalpies and Hess-law checks.

Values are 298 K, kJ/mol. ``water_gas``/``water_liquid`` are selected by the
reaction's ``water_state`` field. The table is deliberately small: it covers
the species used by ``reactions.yml`` and exists to cross-check the reaction
enthalpies via Hess's law, not to replace a thermochemical database.

    python3 core/thermochemistry.py
"""

from __future__ import annotations

import argparse

try:
    from .reactions import parse_equation
except ImportError:
    from reactions import parse_equation

FORMATION_ENTHALPY_KJ = {
    'hydrogen': 0.0,
    'oxygen': 0.0,
    'nitrogen': 0.0,
    'water_gas': -241.8,
    'water_liquid': -285.8,
    'methane': -74.8,
    'carbon_dioxide': -393.5,
    'ammonia': -45.9,
    'hydrogen_peroxide': -187.8,
    'hydrogen_chloride': -167.2,
    'sodium_hydroxide': -469.2,
    'sodium_chloride': -407.3,
    'ethanol': -277.7,
    'sulfur_dioxide': -296.8,
    'sulfur_trioxide': -395.7,
    'ozone': 142.7,
    'ethylene': 52.5,
    'ethane': -84.0,
    'glucose_open': -1273.3,
}


class ThermoError(ValueError):
    """A species or reaction is missing from the thermochemical table."""


def formation_enthalpy(molecule_id: str, water_state: str = 'gas') -> float:
    key = 'water_gas' if molecule_id == 'water' and water_state == 'gas' else (
        'water_liquid' if molecule_id == 'water' else molecule_id
    )
    if key not in FORMATION_ENTHALPY_KJ:
        raise ThermoError(f'no formation enthalpy for {molecule_id!r}')
    return FORMATION_ENTHALPY_KJ[key]


def reaction_enthalpy(equation: str, water_state: str = 'gas') -> float:
    parsed = parse_equation(equation)
    total = 0.0
    for molecule_id, coefficient in parsed['outputs']:
        total += coefficient * formation_enthalpy(molecule_id, water_state)
    for molecule_id, coefficient in parsed['inputs']:
        total -= coefficient * formation_enthalpy(molecule_id, water_state)
    return total


def hess_report(entry: dict) -> dict:
    expected = float(entry['energy_j']) / 1000.0
    calculated = reaction_enthalpy(
        str(entry['equation']), str(entry.get('water_state', 'gas'))
    )
    return {
        'id': entry['id'],
        'calculated_kj': calculated,
        'expected_kj': expected,
        'difference_kj': calculated - expected,
        'consistent': abs(calculated - expected) <= 2.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    from reactions import load
    for entry in load():
        report = hess_report(entry)
        print(
            f"{entry['id']:<32} Hess {report['calculated_kj']:>9.1f}  "
            f"site {report['expected_kj']:>9.1f}  Δ {report['difference_kj']:>6.1f}"
        )


if __name__ == '__main__':
    main()
