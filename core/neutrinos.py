"""Neutrino mixing and a two-flavour oscillation reference.

Values follow the NuFIT normal-ordering global fit (approximate educational
values): θ12, θ13, θ23, Δm21², Δm31² and δCP. The PMNS matrix is shown as
magnitudes on the page; the oscillation plot uses νμ → ντ.
"""

from __future__ import annotations

import cmath
import math

MIXING = {
    'theta12_deg': 33.44,
    'theta13_deg': 8.57,
    'theta23_deg': 49.0,
    'delta_cp_deg': 197.0,
    'dm21_eV2': 7.42e-5,
    'dm31_eV2': 2.517e-3,
}


def _rad(degrees: float) -> float:
    return math.radians(degrees)


def pmns_matrix() -> list[list[complex]]:
    t12 = _rad(MIXING['theta12_deg'])
    t13 = _rad(MIXING['theta13_deg'])
    t23 = _rad(MIXING['theta23_deg'])
    delta = _rad(MIXING['delta_cp_deg'])
    c12, s12 = math.cos(t12), math.sin(t12)
    c13, s13 = math.cos(t13), math.sin(t13)
    c23, s23 = math.cos(t23), math.sin(t23)
    e = cmath.exp(1j * delta)
    return [
        [c12 * c13, s12 * c13, s13 * e.conjugate()],
        [
            -s12 * c23 - c12 * s23 * s13 * e,
            c12 * c23 - s12 * s23 * s13 * e,
            s23 * c13,
        ],
        [
            s12 * s23 - c12 * c23 * s13 * e,
            -c12 * s23 - s12 * c23 * s13 * e,
            c23 * c13,
        ],
    ]


def matrix_magnitudes() -> list[list[float]]:
    return [[abs(value) for value in row] for row in pmns_matrix()]


def oscillation_probability(
    dm2_eV2: float,
    theta_deg: float,
    length_km: float,
    energy_gev: float,
) -> float:
    """Two-flavour appearance probability, vacuum."""
    if energy_gev <= 0 or length_km < 0:
        raise ValueError('L must be non-negative and E must be positive')
    phase = 1.267 * dm2_eV2 * length_km / energy_gev
    return math.sin(2 * _rad(theta_deg)) ** 2 * math.sin(phase) ** 2


def curve(length_max_km: float = 1200.0, energy_gev: float = 1.0, points: int = 120):
    if length_max_km <= 0 or points < 2:
        raise ValueError('invalid curve range')
    return [
        (
            length_max_km * index / (points - 1),
            oscillation_probability(
                MIXING['dm31_eV2'], MIXING['theta23_deg'],
                length_max_km * index / (points - 1), energy_gev,
            ),
        )
        for index in range(points)
    ]
