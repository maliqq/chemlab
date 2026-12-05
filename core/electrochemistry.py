"""Standard potentials, galvanic cells, Nernst and Faraday's laws.

Reduction potentials are 298 K standard values in volts. The cell EMF is
``E_cathode - E_anode``; the Nernst correction uses the reaction quotient Q and
the electron count. Faraday helpers convert charge, moles and deposited mass.

    python3 core/electrochemistry.py
"""

from __future__ import annotations

import argparse
import math

FARADAY = 96485.33212  # C/mol
GAS_R = 8.314462618

HALF_REACTIONS = {
    'F2': {'label': 'F2 + 2e- -> 2F-', 'e0': 2.87, 'n': 2},
    'Ag': {'label': 'Ag+ + e- -> Ag', 'e0': 0.7996, 'n': 1},
    'Cu2': {'label': 'Cu2+ + 2e- -> Cu', 'e0': 0.340, 'n': 2},
    'Fe3': {'label': 'Fe3+ + e- -> Fe2+', 'e0': 0.771, 'n': 1},
    'H': {'label': '2H+ + 2e- -> H2', 'e0': 0.000, 'n': 2},
    'Pb': {'label': 'Pb2+ + 2e- -> Pb', 'e0': -0.126, 'n': 2},
    'Ni': {'label': 'Ni2+ + 2e- -> Ni', 'e0': -0.250, 'n': 2},
    'Zn': {'label': 'Zn2+ + 2e- -> Zn', 'e0': -0.7618, 'n': 2},
    'Al': {'label': 'Al3+ + 3e- -> Al', 'e0': -1.662, 'n': 3},
    'Mg': {'label': 'Mg2+ + 2e- -> Mg', 'e0': -2.372, 'n': 2},
    'Na': {'label': 'Na+ + e- -> Na', 'e0': -2.710, 'n': 1},
    'Li': {'label': 'Li+ + e- -> Li', 'e0': -3.040, 'n': 1},
    'Cl2': {'label': 'Cl2 + 2e- -> 2Cl-', 'e0': 1.360, 'n': 2},
    'O2': {'label': 'O2 + 4H+ + 4e- -> 2H2O', 'e0': 1.229, 'n': 4},
    'MnO4': {'label': 'MnO4- + 8H+ + 5e- -> Mn2+ + 4H2O', 'e0': 1.510, 'n': 5},
    'Cr2O7': {'label': 'Cr2O7^2- + 14H+ + 6e- -> 2Cr3+ + 7H2O', 'e0': 1.330, 'n': 6},
}

OXIDATION_HALVES = {
    'Zn_ox': {'label': 'Zn -> Zn2+ + 2e-', 'reactants': {'Zn': 1}, 'products': {'Zn2+': 1}, 'electrons': 2},
    'Al_ox': {'label': 'Al -> Al3+ + 3e-', 'reactants': {'Al': 1}, 'products': {'Al3+': 1}, 'electrons': 3},
    'H2_ox': {'label': 'H2 -> 2H+ + 2e-', 'reactants': {'H2': 1}, 'products': {'H+': 2}, 'electrons': 2},
}

REDUCTION_HALVES = {
    'Cu_red': {'label': 'Cu2+ + 2e- -> Cu', 'reactants': {'Cu2+': 1}, 'products': {'Cu': 1}, 'electrons': 2},
    'Ag_red': {'label': 'Ag+ + e- -> Ag', 'reactants': {'Ag+': 1}, 'products': {'Ag': 1}, 'electrons': 1},
    'H_red': {'label': '2H+ + 2e- -> H2', 'reactants': {'H+': 2}, 'products': {'H2': 1}, 'electrons': 2},
}


class ElectrochemistryError(ValueError):
    """Invalid cell, half-reaction or Faraday input."""


def half_reaction(identifier: str) -> dict:
    if identifier not in HALF_REACTIONS:
        raise ElectrochemistryError(f'unknown half reaction: {identifier}')
    return HALF_REACTIONS[identifier]


def cell_emf(cathode: str, anode: str) -> float:
    """Standard cell EMF in volts: E°(cathode) − E°(anode)."""
    return half_reaction(cathode)['e0'] - half_reaction(anode)['e0']


def nernst(e0: float, electrons: int, quotient: float, temperature_k: float = 298.15) -> float:
    if electrons < 1 or quotient <= 0 or temperature_k <= 0:
        raise ElectrochemistryError('electrons, Q and temperature must be positive')
    return e0 - (GAS_R * temperature_k / (electrons * FARADAY)) * math.log(quotient)


def cell_emf_nernst(cathode: str, anode: str, quotient: float,
                    electrons: int | None = None,
                    temperature_k: float = 298.15) -> float:
    cathode_n = half_reaction(cathode)['n']
    anode_n = half_reaction(anode)['n']
    count = electrons or (cathode_n * anode_n // math.gcd(cathode_n, anode_n))
    return nernst(cell_emf(cathode, anode), count, quotient, temperature_k)


def charge(moles: float, electrons: int) -> float:
    """Charge in coulombs for ``moles`` of electrons per formula unit."""
    if moles < 0 or electrons < 1:
        raise ElectrochemistryError('moles must be non-negative and electrons positive')
    return moles * electrons * FARADAY


def mass_from_charge(charge_c: float, molar_mass_g_mol: float, electrons: int) -> float:
    if charge_c < 0 or molar_mass_g_mol <= 0 or electrons < 1:
        raise ElectrochemistryError('invalid Faraday parameters')
    return charge_c * molar_mass_g_mol / (electrons * FARADAY)


def charge_from_mass(mass_g: float, molar_mass_g_mol: float, electrons: int) -> float:
    if mass_g < 0 or molar_mass_g_mol <= 0 or electrons < 1:
        raise ElectrochemistryError('invalid Faraday parameters')
    return mass_g / molar_mass_g_mol * electrons * FARADAY


def _scale(species: dict[str, int], factor: int) -> dict[str, int]:
    return {key: value * factor for key, value in species.items() if value * factor}


def _combine(left: dict[str, int], right: dict[str, int]) -> dict[str, int]:
    result = dict(left)
    for species, count in right.items():
        result[species] = result.get(species, 0) + count
    return {key: value for key, value in result.items() if value}


def balance_redox(oxidation: dict, reduction: dict) -> dict:
    """Combine two half reactions by the LCM of their electron counts."""
    ox_e = int(oxidation['electrons'])
    red_e = int(reduction['electrons'])
    lcm = ox_e * red_e // math.gcd(ox_e, red_e)
    ox_factor = lcm // ox_e
    red_factor = lcm // red_e
    reactants = _combine(
        _scale(oxidation['reactants'], ox_factor),
        _scale(reduction['reactants'], red_factor),
    )
    products = _combine(
        _scale(oxidation['products'], ox_factor),
        _scale(reduction['products'], red_factor),
    )
    return {
        'electrons': lcm,
        'oxidation_factor': ox_factor,
        'reduction_factor': red_factor,
        'reactants': reactants,
        'products': products,
        'oxidation': oxidation['label'],
        'reduction': reduction['label'],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('half reactions:')
    for key, value in HALF_REACTIONS.items():
        print(f"  {key:7s} {value['e0']:+.3f} V  {value['n']}e-  {value['label']}")
    print(f"Zn-Cu cell: {cell_emf('Cu2', 'Zn'):.3f} V")
    print(f"Nernst Q=10: {cell_emf_nernst('Cu2', 'Zn', 10):.3f} V")
    print(f"1 mol e- = {charge(1, 1):.1f} C")


if __name__ == '__main__':
    main()
