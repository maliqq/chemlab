"""Enzyme kinetics: Michaelis–Menten, inhibition and Hill cooperativity.

Concentrations are in the same arbitrary unit on input and output; the helpers
are unit-agnostic and validate positivity. Inhibition modes use the standard
apparent-constant expressions.

    python3 core/enzymes.py
"""

from __future__ import annotations

import argparse

ENZYMES = {
    'carbonic_anhydrase': {
        'name_ru': 'Карбоангидраза',
        'vmax': 1.0,
        'km': 8.0,
        'kcat': 1.0e6,
        'ki': 0.5,
    },
    'chymotrypsin': {
        'name_ru': 'Химотрипсин',
        'vmax': 1.0,
        'km': 0.1,
        'kcat': 100.0,
        'ki': 0.05,
    },
    'hexokinase': {
        'name_ru': 'Гексокиназа',
        'vmax': 1.0,
        'km': 0.15,
        'kcat': 200.0,
        'ki': 0.2,
    },
}

INHIBITION_MODES = ('competitive', 'noncompetitive', 'uncompetitive')


class EnzymeError(ValueError):
    """Invalid kinetic parameter or substrate concentration."""


def _check(value: float, name: str, allow_zero: bool = False) -> float:
    if value < 0 or (value == 0 and not allow_zero):
        raise EnzymeError(f'{name} must be {"non-negative" if allow_zero else "positive"}')
    return value


def michaelis_menten(substrate: float, vmax: float, km: float) -> float:
    _check(substrate, 'substrate', allow_zero=True)
    _check(vmax, 'Vmax')
    _check(km, 'Km')
    return vmax * substrate / (km + substrate)


def kcat(vmax: float, enzyme_concentration: float) -> float:
    _check(vmax, 'Vmax')
    _check(enzyme_concentration, 'enzyme concentration')
    return vmax / enzyme_concentration


def catalytic_efficiency(kcat_value: float, km: float) -> float:
    _check(kcat_value, 'kcat')
    _check(km, 'Km')
    return kcat_value / km


def inhibited_velocity(substrate: float, vmax: float, km: float,
                       inhibitor: float, ki: float, mode: str = 'competitive') -> float:
    _check(substrate, 'substrate', allow_zero=True)
    _check(vmax, 'Vmax')
    _check(km, 'Km')
    _check(inhibitor, 'inhibitor', allow_zero=True)
    _check(ki, 'Ki')
    if mode not in INHIBITION_MODES:
        raise EnzymeError(f'unknown inhibition mode: {mode}')
    factor = 1 + inhibitor / ki
    if mode == 'competitive':
        return michaelis_menten(substrate, vmax, km * factor)
    if mode == 'noncompetitive':
        return michaelis_menten(substrate, vmax / factor, km)
    return michaelis_menten(substrate, vmax / factor, km / factor)


def apparent_constants(km: float, vmax: float, inhibitor: float, ki: float,
                       mode: str = 'competitive') -> dict:
    _check(km, 'Km')
    _check(vmax, 'Vmax')
    _check(inhibitor, 'inhibitor', allow_zero=True)
    _check(ki, 'Ki')
    if mode not in INHIBITION_MODES:
        raise EnzymeError(f'unknown inhibition mode: {mode}')
    factor = 1 + inhibitor / ki
    if mode == 'competitive':
        return {'vmax': vmax, 'km': km * factor}
    if mode == 'noncompetitive':
        return {'vmax': vmax / factor, 'km': km}
    return {'vmax': vmax / factor, 'km': km / factor}


def hill_velocity(substrate: float, vmax: float, k_half: float, hill: float) -> float:
    _check(substrate, 'substrate', allow_zero=True)
    _check(vmax, 'Vmax')
    _check(k_half, 'K_half')
    _check(hill, 'Hill coefficient')
    powered = substrate ** hill
    return vmax * powered / (k_half ** hill + powered)


def lineweaver_burk(substrate: float, velocity: float) -> dict:
    _check(substrate, 'substrate')
    _check(velocity, 'velocity')
    return {'x': 1 / substrate, 'y': 1 / velocity}


def enzyme(identifier: str) -> dict:
    if identifier not in ENZYMES:
        raise KeyError(identifier)
    return ENZYMES[identifier]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    for identifier, entry in ENZYMES.items():
        half = michaelis_menten(entry['km'], entry['vmax'], entry['km'])
        print(f"{identifier:<20} V( Km ) = {half:.3f}  kcat/Km = {entry['kcat'] / entry['km']:.3g}")
    for mode in INHIBITION_MODES:
        print(mode, apparent_constants(0.1, 1.0, 0.1, 0.05, mode))
    print('Hill n=2 at K:', hill_velocity(1.0, 1.0, 1.0, 2.0))


if __name__ == '__main__':
    main()
