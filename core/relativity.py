"""Special relativity: Lorentz transforms, dilation, momentum and energy.

Velocities are fractions of ``c`` unless a function name says otherwise;
spacetime coordinates are (t, x) in seconds/metres with ``c`` explicit.

    python3 core/relativity.py
"""

from __future__ import annotations

import argparse
import math

C = 299792458.0


class RelativityError(ValueError):
    """Invalid relativistic input."""


def lorentz_factor(beta: float) -> float:
    if not -1 < beta < 1:
        raise RelativityError('|beta| must be below 1')
    return 1 / math.sqrt(1 - beta * beta)


def rapidity(beta: float) -> float:
    if not -1 < beta < 1:
        raise RelativityError('|beta| must be below 1')
    return math.atanh(beta)


def gamma_from_speed(speed_m_s: float) -> float:
    if abs(speed_m_s) >= C:
        raise RelativityError('speed must be below c')
    return lorentz_factor(speed_m_s / C)


def time_dilation(proper_time_s: float, beta: float) -> float:
    if proper_time_s < 0:
        raise RelativityError('proper time must be non-negative')
    return proper_time_s * lorentz_factor(beta)


def length_contraction(proper_length_m: float, beta: float) -> float:
    if proper_length_m < 0:
        raise RelativityError('proper length must be non-negative')
    return proper_length_m / lorentz_factor(beta)


def lorentz_transform(t_s: float, x_m: float, beta: float) -> tuple[float, float]:
    gamma = lorentz_factor(beta)
    return gamma * (t_s - beta * x_m / C), gamma * (x_m - beta * C * t_s)


def inverse_lorentz_transform(t_s: float, x_m: float, beta: float) -> tuple[float, float]:
    return lorentz_transform(t_s, x_m, -beta)


def velocity_addition(first: float, second: float) -> float:
    """Add velocities in units of c."""
    if not -1 < first < 1 or not -1 < second < 1:
        raise RelativityError('velocities must be below c')
    return (first + second) / (1 + first * second)


def spacetime_interval(t1_s: float, x1_m: float, t2_s: float, x2_m: float) -> float:
    """Invariant interval squared: c²Δt² − Δx² (m²)."""
    dt = t2_s - t1_s
    dx = x2_m - x1_m
    return C * C * dt * dt - dx * dx


def relativistic_momentum(mass_kg: float, beta: float) -> float:
    if mass_kg < 0:
        raise RelativityError('mass must be non-negative')
    return lorentz_factor(beta) * mass_kg * beta * C


def total_energy(mass_kg: float, beta: float) -> float:
    if mass_kg < 0:
        raise RelativityError('mass must be non-negative')
    return lorentz_factor(beta) * mass_kg * C * C


def kinetic_energy(mass_kg: float, beta: float) -> float:
    return total_energy(mass_kg, beta) - mass_kg * C * C


def energy_from_momentum(mass_kg: float, momentum_kg_m_s: float) -> float:
    if mass_kg < 0:
        raise RelativityError('mass must be non-negative')
    return math.sqrt((momentum_kg_m_s * C) ** 2 + (mass_kg * C * C) ** 2)


def invariant_mass(energy_j: float, momentum_kg_m_s: float) -> float:
    value = energy_j * energy_j - (momentum_kg_m_s * C) ** 2
    if value < 0:
        raise RelativityError('tachyonic invariant mass')
    return math.sqrt(value) / (C * C)


def doppler_wavelength(rest_wavelength_m: float, beta: float,
                       approaching: bool = True) -> float:
    if rest_wavelength_m <= 0:
        raise RelativityError('wavelength must be positive')
    if approaching:
        return rest_wavelength_m * math.sqrt((1 - beta) / (1 + beta))
    return rest_wavelength_m * math.sqrt((1 + beta) / (1 - beta))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    for beta in (0.1, 0.5, 0.9):
        print(f'beta={beta}: gamma={lorentz_factor(beta):.4f}, rapidity={rapidity(beta):.4f}')
    print('time dilation 1 s at 0.6c:', time_dilation(1.0, 0.6))
    print('length 1 m at 0.6c:', length_contraction(1.0, 0.6))
    print('velocity 0.5c + 0.5c:', velocity_addition(0.5, 0.5))
    print('E(1 kg, 0.6c):', total_energy(1.0, 0.6))


if __name__ == '__main__':
    main()
