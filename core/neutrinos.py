"""Neutrino mixing, vacuum three-flavour oscillations and a constant-density MSW model.

Values follow the NuFIT normal-ordering global fit (approximate educational
values): θ12, θ13, θ23, Δm21², Δm31² and δCP. The PMNS matrix is shown as
magnitudes on the page; the oscillation plot uses νμ → ντ.

The matter model is a constant-density, constant-electron-fraction
Hamiltonian. It is a teaching approximation, not an experiment fit.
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

FLAVORS = ('e', 'mu', 'tau')
FLAVOR_LABELS = {'e': 'νe', 'mu': 'νμ', 'tau': 'ντ'}
MATTER_COEFFICIENT = 7.56e-5  # eV² per (g/cm³ · GeV)


def _rad(degrees: float) -> float:
    return math.radians(degrees)


def pmns_matrix(antineutrino: bool = False) -> list[list[complex]]:
    t12 = _rad(MIXING['theta12_deg'])
    t13 = _rad(MIXING['theta13_deg'])
    t23 = _rad(MIXING['theta23_deg'])
    delta = _rad(MIXING['delta_cp_deg'])
    c12, s12 = math.cos(t12), math.sin(t12)
    c13, s13 = math.cos(t13), math.sin(t13)
    c23, s23 = math.cos(t23), math.sin(t23)
    e = cmath.exp(1j * delta)
    matrix = [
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
    if antineutrino:
        return [[value.conjugate() for value in row] for row in matrix]
    return matrix


def matrix_magnitudes(antineutrino: bool = False) -> list[list[float]]:
    return [[abs(value) for value in row] for row in pmns_matrix(antineutrino)]


def mass_splittings(hierarchy: str = 'normal') -> tuple[float, float, float]:
    """Return (m1², m2², m3²) relative to m1² in eV²."""
    if hierarchy not in {'normal', 'inverted'}:
        raise ValueError("hierarchy must be 'normal' or 'inverted'")
    dm21 = MIXING['dm21_eV2']
    dm31 = MIXING['dm31_eV2'] * (1 if hierarchy == 'normal' else -1)
    return 0.0, dm21, dm31


def _phase(dm2_eV2: float, length_km: float, energy_gev: float) -> float:
    return 1.267 * dm2_eV2 * length_km / energy_gev


def _vacuum_amplitude(
    alpha: str,
    beta: str,
    length_km: float,
    energy_gev: float,
    hierarchy: str,
    antineutrino: bool,
) -> complex:
    matrix = pmns_matrix(antineutrino)
    masses = mass_splittings(hierarchy)
    amplitude = 0j
    for index, mass in enumerate(masses):
        amplitude += (
            matrix[FLAVORS.index(beta)][index]
            * matrix[FLAVORS.index(alpha)][index].conjugate()
            * cmath.exp(-1j * _phase(mass, length_km, energy_gev))
        )
    return amplitude


def _matmul(left, right):
    return [
        [
            sum(left[row][k] * right[k][column] for k in range(3))
            for column in range(3)
        ]
        for row in range(3)
    ]


def _matadd(left, right):
    return [[left[row][col] + right[row][col] for col in range(3)] for row in range(3)]


def _matscale(matrix, factor):
    return [[value * factor for value in row] for row in matrix]


def _identity():
    return [[1.0 if row == col else 0.0 for col in range(3)] for row in range(3)]


def _expm(matrix):
    """Scaling-and-squaring Taylor exponential for a 3×3 complex matrix."""
    norm = max(sum(abs(value) for value in row) for row in matrix)
    if norm == 0:
        return _identity()
    squarings = max(0, int(math.ceil(math.log(norm, 2))))
    scaled = _matscale(matrix, 1 / 2 ** squarings)
    result = _identity()
    term = _identity()
    for order in range(1, 15):
        term = _matscale(_matmul(term, scaled), 1 / order)
        result = _matadd(result, term)
    for _ in range(squarings):
        result = _matmul(result, result)
    return result


def _matter_hamiltonian(
    hierarchy: str,
    energy_gev: float,
    density_g_cm3: float,
    electron_fraction: float,
    antineutrino: bool,
):
    matrix = pmns_matrix(antineutrino)
    masses = mass_splittings(hierarchy)
    hamiltonian = [[0j for _ in range(3)] for _ in range(3)]
    for index, mass in enumerate(masses):
        for row in range(3):
            for column in range(3):
                hamiltonian[row][column] += (
                    matrix[row][index]
                    * mass
                    * matrix[column][index].conjugate()
                )
    potential = MATTER_COEFFICIENT * density_g_cm3 * electron_fraction * energy_gev
    hamiltonian[0][0] += -potential if antineutrino else potential
    return hamiltonian


def three_flavour_probability(
    alpha: str,
    beta: str,
    length_km: float,
    energy_gev: float,
    *,
    hierarchy: str = 'normal',
    matter: bool = False,
    density_g_cm3: float = 3.0,
    electron_fraction: float = 0.5,
    antineutrino: bool = False,
) -> float:
    """Vacuum or constant-density MSW probability P(να → νβ)."""
    if alpha not in FLAVORS or beta not in FLAVORS:
        raise ValueError(f"flavours must be in {FLAVORS}")
    if energy_gev <= 0 or length_km < 0:
        raise ValueError('L must be non-negative and E must be positive')
    if matter and (density_g_cm3 < 0 or not 0 <= electron_fraction <= 1):
        raise ValueError('density must be non-negative and electron fraction 0..1')
    if not matter:
        amplitude = _vacuum_amplitude(
            alpha, beta, length_km, energy_gev, hierarchy, antineutrino
        )
        return abs(amplitude) ** 2
    hamiltonian = _matter_hamiltonian(
        hierarchy, energy_gev, density_g_cm3, electron_fraction, antineutrino
    )
    evolution = _expm(_matscale(hamiltonian, -1j * 1.267 * length_km / energy_gev))
    return abs(evolution[FLAVORS.index(beta)][FLAVORS.index(alpha)]) ** 2


def oscillation_probability(
    dm2_eV2: float,
    theta_deg: float,
    length_km: float,
    energy_gev: float,
) -> float:
    """Two-flavour appearance probability, vacuum (kept for reference)."""
    if energy_gev <= 0 or length_km < 0:
        raise ValueError('L must be non-negative and E must be positive')
    phase = 1.267 * dm2_eV2 * length_km / energy_gev
    return math.sin(2 * _rad(theta_deg)) ** 2 * math.sin(phase) ** 2


def curve(
    length_max_km: float = 1200.0,
    energy_gev: float = 1.0,
    points: int = 120,
    *,
    hierarchy: str = 'normal',
    matter: bool = False,
    density_g_cm3: float = 3.0,
    antineutrino: bool = False,
):
    if length_max_km <= 0 or points < 2:
        raise ValueError('invalid curve range')
    lengths = [length_max_km * index / (points - 1) for index in range(points)]
    return [
        (
            length,
            three_flavour_probability(
                'mu', 'tau', length, energy_gev,
                hierarchy=hierarchy, matter=matter,
                density_g_cm3=density_g_cm3, antineutrino=antineutrino,
            ),
        )
        for length in lengths
    ]
