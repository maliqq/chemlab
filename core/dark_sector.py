"""Dark sector: density budget, w0wa dark energy, rotation curves and tensions.

The cosmology is flat ΛCDM/w0waCDM with radiation; distances use a numeric
Simpson integral. Rotation-curve helpers are teaching Burkert/NFW profiles.
Tension helpers compare published central values and uncertainties.

    python3 core/dark_sector.py
"""

from __future__ import annotations

import argparse
import math

C = 299792458.0
MPC = 3.0856775814913673e22
G = 6.67430e-11

BUDGET = {
    'omega_b': 0.0493,
    'omega_c': 0.265,
    'omega_lambda': 0.685646,
    'omega_gamma': 5.4e-5,
    'h0_km_s_mpc': 67.4,
}

H0_MEASUREMENTS = {
    'planck': (67.4, 0.5),
    'shoes': (73.0, 1.0),
}
S8_MEASUREMENTS = {
    'planck': (0.832, 0.013),
    'kids': (0.759, 0.024),
}


class DarkSectorError(ValueError):
    """Invalid density, redshift or rotation-curve input."""


def budget() -> dict:
    omega_m = BUDGET['omega_b'] + BUDGET['omega_c']
    total = omega_m + BUDGET['omega_lambda'] + BUDGET['omega_gamma']
    return {
        'omega_b': BUDGET['omega_b'],
        'omega_c': BUDGET['omega_c'],
        'omega_m': omega_m,
        'omega_lambda': BUDGET['omega_lambda'],
        'omega_gamma': BUDGET['omega_gamma'],
        'total': total,
        'dark_fraction': BUDGET['omega_c'] / omega_m,
    }


def w_of_a(a: float, w0: float = -1.0, wa: float = 0.0) -> float:
    if a <= 0:
        raise DarkSectorError('scale factor must be positive')
    return w0 + wa * (1 - a)


def dark_energy_density(a: float, w0: float = -1.0, wa: float = 0.0) -> float:
    if a <= 0:
        raise DarkSectorError('scale factor must be positive')
    return a ** (-3 * (1 + w0 + wa)) * math.exp(-3 * wa * (1 - a))


def hubble_e(a: float, omega_m: float = 0.3143, omega_r: float = 5.4e-5,
              omega_lambda: float = 0.685646, w0: float = -1.0,
              wa: float = 0.0, curvature: float = 0.0) -> float:
    if a <= 0:
        raise DarkSectorError('scale factor must be positive')
    value = (
        omega_m * a ** -3 + omega_r * a ** -4 +
        omega_lambda * dark_energy_density(a, w0, wa) + curvature * a ** -2
    )
    if value <= 0:
        raise DarkSectorError('E(a)^2 is non-positive')
    return math.sqrt(value)


def comoving_distance_mpc(z: float, h0_km_s_mpc: float = 67.4,
                          omega_m: float = 0.3143, omega_r: float = 5.4e-5,
                          omega_lambda: float = 0.685646, w0: float = -1.0,
                          wa: float = 0.0, samples: int = 240) -> float:
    if z < 0 or h0_km_s_mpc <= 0 or samples < 2:
        raise DarkSectorError('invalid distance input')
    h0 = h0_km_s_mpc * 1000 / MPC

    def integrand(a: float) -> float:
        return C / (a * a * h0 * hubble_e(a, omega_m, omega_r, omega_lambda, w0, wa))

    low = 1 / (1 + z)
    step = (1 - low) / samples
    total = integrand(low) + integrand(1.0)
    for index in range(1, samples):
        weight = 4 if index % 2 else 2
        total += weight * integrand(low + index * step)
    return total * step / 3 / MPC


def burkert_velocity(radius_kpc: float, v0_km_s: float = 200.0,
                     core_kpc: float = 5.0) -> float:
    if radius_kpc < 0 or v0_km_s <= 0 or core_kpc <= 0:
        raise DarkSectorError('invalid Burkert parameters')
    x = radius_kpc / core_kpc
    if x == 0:
        return 0.0
    normalization = math.log(2) - 0.5
    return v0_km_s * math.sqrt(max(0.0, (math.log(1 + x) - x / (1 + x)) / normalization))


def nfw_velocity(radius_kpc: float, v200_km_s: float = 200.0,
                 concentration: float = 10.0, virial_kpc: float = 200.0) -> float:
    if radius_kpc < 0 or v200_km_s <= 0 or concentration <= 1 or virial_kpc <= 0:
        raise DarkSectorError('invalid NFW parameters')
    x = radius_kpc / virial_kpc
    if x == 0:
        return 0.0
    factor = (math.log(1 + concentration * x) - concentration * x / (1 + concentration * x))
    factor /= x * (math.log(1 + concentration) - concentration / (1 + concentration))
    return v200_km_s * math.sqrt(max(0.0, factor))


def rotation_curve(radii_kpc: list[float], profile: str = 'burkert', **kwargs) -> list[float]:
    if profile == 'burkert':
        return [burkert_velocity(radius, **kwargs) for radius in radii_kpc]
    if profile == 'nfw':
        return [nfw_velocity(radius, **kwargs) for radius in radii_kpc]
    raise DarkSectorError(f'unknown rotation profile: {profile}')


def tension_sigma(first: tuple[float, float], second: tuple[float, float]) -> float:
    value1, error1 = first
    value2, error2 = second
    if error1 < 0 or error2 < 0:
        raise DarkSectorError('errors must be non-negative')
    denominator = math.hypot(error1, error2)
    if denominator == 0:
        raise DarkSectorError('zero combined uncertainty')
    return abs(value1 - value2) / denominator


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('budget:', budget())
    print('H0 tension:', tension_sigma(H0_MEASUREMENTS['planck'], H0_MEASUREMENTS['shoes']), 'sigma')
    print('S8 tension:', tension_sigma(S8_MEASUREMENTS['planck'], S8_MEASUREMENTS['kids']), 'sigma')
    print('comoving 1100:', comoving_distance_mpc(1100), 'Mpc')
    print('rotation curve:', rotation_curve([1, 5, 10, 20, 50]))


if __name__ == '__main__':
    main()
