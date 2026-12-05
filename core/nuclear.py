"""Nuclear masses, binding energy, Q-values, decay and fusion/fission.

The semi-empirical Weizsäcker formula is the teaching reference; isotope
masses in ``ISOTOPES`` are CODATA/AME-style atomic masses in u. Energies are
MeV unless the function name says otherwise.

    python3 core/nuclear.py
"""

from __future__ import annotations

import argparse
import math

U_MEV = 931.49410242
M_H = 1.00782503223
M_N = 1.00866491595
M_E = 0.000548579909

A_V, A_S, A_C, A_A, A_P = 15.56, 17.23, 0.697, 23.285, 12.0

ISOTOPES = {
    'n': 1.00866491595,
    'H-1': 1.00782503223,
    'H-2': 2.01410177812,
    'H-3': 3.01604928199,
    'He-3': 3.0160293201,
    'He-4': 4.00260325413,
    'U-235': 235.0439299,
    'U-238': 238.0507884,
    'Th-234': 234.043601,
    'Ba-141': 140.914411,
    'Kr-92': 91.926156,
    'Fe-56': 55.93493633,
    'C-12': 12.0,
    'N-14': 14.003074004,
    'O-16': 15.994914619,
}


class NuclearError(ValueError):
    """Invalid nucleon count, isotope or decay input."""


def pairing_term(a: int, z: int) -> float:
    if a % 2:
        return 0.0
    return A_P / math.sqrt(a) * (1 if z % 2 == 0 else -1)


def binding_energy_mev(z: int, a: int) -> float:
    if a < 1 or z < 0 or z > a:
        raise NuclearError('need A >= 1 and 0 <= Z <= A')
    neutrons = a - z
    return (
        A_V * a - A_S * a ** (2 / 3) - A_C * z * (z - 1) / a ** (1 / 3)
        - A_A * (a - 2 * z) ** 2 / a + pairing_term(a, z)
    )


def binding_per_nucleon(z: int, a: int) -> float:
    return binding_energy_mev(z, a) / a


def semiempirical_mass_u(z: int, a: int) -> float:
    return z * M_H + (a - z) * M_N - binding_energy_mev(z, a) / U_MEV


def mass_u(name: str) -> float:
    if name not in ISOTOPES:
        raise NuclearError(f'unknown isotope: {name}')
    return ISOTOPES[name]


def q_value_mev(reactants: list[str], products: list[str]) -> float:
    if not reactants or not products:
        raise NuclearError('reaction sides must be non-empty')
    before = sum(mass_u(name) for name in reactants)
    after = sum(mass_u(name) for name in products)
    return (before - after) * U_MEV


def beta_minus_q_mev(parent: str, daughter: str) -> float:
    return (mass_u(parent) - mass_u(daughter)) * U_MEV


def beta_plus_q_mev(parent: str, daughter: str) -> float:
    return (mass_u(parent) - mass_u(daughter) - 2 * M_E) * U_MEV


def alpha_q_mev(parent: str, daughter: str) -> float:
    return (mass_u(parent) - mass_u(daughter) - mass_u('He-4')) * U_MEV


def remaining_after_decay(initial: float, half_life: float, time: float) -> float:
    if initial < 0 or half_life <= 0 or time < 0:
        raise NuclearError('invalid decay parameters')
    return initial * 0.5 ** (time / half_life)


def decay_steps(initial: float, half_life: float, steps: int) -> list[float]:
    if steps < 0:
        raise NuclearError('steps must be non-negative')
    return [remaining_after_decay(initial, half_life, step * half_life) for step in range(steps + 1)]


def binding_curve(max_a: int = 240, step: int = 10) -> list[dict]:
    if max_a < 4 or step < 1:
        raise NuclearError('invalid binding-curve range')
    rows = []
    for a in range(4, max_a + 1, step):
        z = round(a / 2)
        rows.append({'a': a, 'z': z, 'be_per_nucleon': binding_per_nucleon(z, a)})
    return rows


FUSION = {
    'D-T': (['H-2', 'H-3'], ['He-4', 'n']),
    'D-D': (['H-2', 'H-2'], ['He-3', 'n']),
}
FISSION = {
    'U-235 thermal': (['U-235', 'n'], ['Ba-141', 'Kr-92', 'n', 'n', 'n']),
}
NET_ENERGY_MEV = {
    'pp chain': 26.73,
    'CNO cycle': 26.73,
}


def reaction_energy(name: str) -> float:
    if name in FUSION:
        return q_value_mev(*FUSION[name])
    if name in FISSION:
        return q_value_mev(*FISSION[name])
    if name in NET_ENERGY_MEV:
        return NET_ENERGY_MEV[name]
    raise NuclearError(f'unknown reaction: {name}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('Fe-56 BE/A:', binding_per_nucleon(26, 56), 'MeV')
    print('U-238 BE/A:', binding_per_nucleon(92, 238), 'MeV')
    print('U-238 alpha Q:', alpha_q_mev('U-238', 'Th-234'), 'MeV')
    print('U-235 fission Q:', reaction_energy('U-235 thermal'), 'MeV')
    print('D-T Q:', reaction_energy('D-T'), 'MeV')
    print('remaining after 2 half-lives:', remaining_after_decay(1.0, 10, 20))


if __name__ == '__main__':
    main()
