"""Quantum mechanics: box, tunnelling, oscillator, hydrogen, spin and Bell.

Energies are joules unless a function says eV; angles are radians. The
one-dimensional references use the standard closed forms.

    python3 core/quantum.py
"""

from __future__ import annotations

import argparse
import math

HBAR = 1.054571817e-34
M_E = 9.1093837015e-31
E_CHARGE = 1.602176634e-19
RYDBERG = 1.0973731568160e7
A0 = 5.29177210903e-11
RYDBERG_EV = 13.605693122994


class QuantumError(ValueError):
    """Invalid quantum input."""


def box_energy(n: int, length_m: float, mass_kg: float = M_E) -> float:
    if n < 1 or length_m <= 0 or mass_kg <= 0:
        raise QuantumError('n must be positive and L, m positive')
    return n * n * math.pi ** 2 * HBAR ** 2 / (2 * mass_kg * length_m ** 2)


def box_wavefunction(x: float, n: int, length_m: float) -> float:
    if n < 1 or length_m <= 0 or not 0 <= x <= length_m:
        raise QuantumError('invalid box wavefunction input')
    return math.sqrt(2 / length_m) * math.sin(n * math.pi * x / length_m)


def tunnelling_probability(energy_j: float, barrier_j: float, width_m: float,
                           mass_kg: float = M_E) -> float:
    if energy_j <= 0 or barrier_j <= 0 or width_m < 0 or mass_kg <= 0:
        raise QuantumError('invalid tunnelling parameters')
    if math.isclose(energy_j, barrier_j, rel_tol=1e-12):
        return 1 / (1 + mass_kg * barrier_j * width_m ** 2 / (2 * HBAR ** 2))
    if energy_j < barrier_j:
        kappa = math.sqrt(2 * mass_kg * (barrier_j - energy_j)) / HBAR
        sinh = math.sinh(kappa * width_m) if kappa * width_m < 700 else math.inf
        if math.isinf(sinh):
            return 0.0
        return 1 / (1 + barrier_j ** 2 * sinh ** 2 / (4 * energy_j * (barrier_j - energy_j)))
    wave = math.sqrt(2 * mass_kg * (energy_j - barrier_j)) / HBAR
    return 1 / (1 + barrier_j ** 2 * math.sin(wave * width_m) ** 2 /
                (4 * energy_j * (energy_j - barrier_j)))


def oscillator_energy(n: int, omega: float) -> float:
    if n < 0 or omega <= 0:
        raise QuantumError('n must be non-negative and omega positive')
    return (n + 0.5) * HBAR * omega


def hydrogen_energy_ev(n: int) -> float:
    if n < 1:
        raise QuantumError('principal quantum number must be positive')
    return -RYDBERG_EV / (n * n)


def hydrogen_radial_1s(radius_m: float) -> float:
    if radius_m < 0:
        raise QuantumError('radius must be non-negative')
    return 2 / A0 ** 1.5 * math.exp(-radius_m / A0)


def transition_wavelength_nm(n_lower: int, n_upper: int) -> float:
    if n_lower < 1 or n_upper <= n_lower:
        raise QuantumError('need 1 <= n_lower < n_upper')
    inverse = RYDBERG * (1 / n_lower ** 2 - 1 / n_upper ** 2)
    return 1e9 / inverse


def spectral_series(n_lower: int) -> str:
    names = {1: 'Lyman', 2: 'Balmer', 3: 'Paschen', 4: 'Brackett', 5: 'Pfund'}
    if n_lower not in names:
        raise QuantumError(f'no named series for n={n_lower}')
    return names[n_lower]


def bloch_vector(theta: float, phi: float) -> tuple[float, float, float]:
    return (math.sin(theta) * math.cos(phi), math.sin(theta) * math.sin(phi), math.cos(theta))


def spin_probabilities(theta: float) -> tuple[float, float]:
    return math.cos(theta / 2) ** 2, math.sin(theta / 2) ** 2


def singlet_correlation(angle_a: float, angle_b: float) -> float:
    return -math.cos(angle_a - angle_b)


def bell_chsh(a: float, a_prime: float, b: float, b_prime: float) -> float:
    return (
        singlet_correlation(a, b) - singlet_correlation(a, b_prime) +
        singlet_correlation(a_prime, b) + singlet_correlation(a_prime, b_prime)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('box E1..E3:', [box_energy(n, 1e-9) for n in (1, 2, 3)])
    print('tunnelling 1 eV through 2 eV, 1 nm:',
          tunnelling_probability(1 * E_CHARGE, 2 * E_CHARGE, 1e-9))
    print('oscillator E0, E1:', oscillator_energy(0, 1e15), oscillator_energy(1, 1e15))
    print('Lyman alpha, Balmer alpha:',
          transition_wavelength_nm(1, 2), transition_wavelength_nm(2, 3))
    print('Bloch pi/2,0:', bloch_vector(math.pi / 2, 0))
    print('CHSH:', bell_chsh(0, math.pi / 2, math.pi / 4, 3 * math.pi / 4))


if __name__ == '__main__':
    main()
