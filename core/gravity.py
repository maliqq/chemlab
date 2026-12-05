"""General relativity: Schwarzschild geometry, lensing, Hawking and GWs.

Geometric quantities use SI; lensing distances are metres, angles radians.
The GW helpers use the leading quadrupole chirp approximation.

    python3 core/gravity.py
"""

from __future__ import annotations

import argparse
import math

G = 6.67430e-11
C = 299792458.0
HBAR = 1.054571817e-34
KB = 1.380649e-23
M_SUN = 1.98847e30
AU = 1.495978707e11
PARSEC = 3.0856775814913673e16


class GravityError(ValueError):
    """Invalid mass, radius or distance."""


def schwarzschild_radius(mass_kg: float) -> float:
    if mass_kg <= 0:
        raise GravityError('mass must be positive')
    return 2 * G * mass_kg / (C * C)


def photon_sphere(mass_kg: float) -> float:
    return 1.5 * schwarzschild_radius(mass_kg)


def isco_radius(mass_kg: float) -> float:
    return 3 * schwarzschild_radius(mass_kg)


def metric_coefficients(radius_m: float, mass_kg: float) -> tuple[float, float]:
    rs = schwarzschild_radius(mass_kg)
    if radius_m <= rs:
        raise GravityError('radius must be outside the horizon')
    return -(1 - rs / radius_m), 1 / (1 - rs / radius_m)


def time_dilation(radius_m: float, mass_kg: float) -> float:
    rs = schwarzschild_radius(mass_kg)
    if radius_m <= rs:
        raise GravityError('radius must be outside the horizon')
    return math.sqrt(1 - rs / radius_m)


def gravitational_redshift(radius_m: float, mass_kg: float) -> float:
    return 1 / time_dilation(radius_m, mass_kg) - 1


def deflection_angle(mass_kg: float, impact_parameter_m: float) -> float:
    if impact_parameter_m <= 0:
        raise GravityError('impact parameter must be positive')
    return 4 * G * mass_kg / (C * C * impact_parameter_m)


def einstein_radius(mass_kg: float, d_lens_m: float, d_source_m: float,
                    d_ls_m: float) -> float:
    if min(d_lens_m, d_source_m, d_ls_m) <= 0:
        raise GravityError('distances must be positive')
    return math.sqrt(4 * G * mass_kg / (C * C) * d_ls_m / (d_lens_m * d_source_m))


def hawking_temperature(mass_kg: float) -> float:
    if mass_kg <= 0:
        raise GravityError('mass must be positive')
    return HBAR * C ** 3 / (8 * math.pi * G * mass_kg * KB)


def hawking_luminosity(mass_kg: float) -> float:
    if mass_kg <= 0:
        raise GravityError('mass must be positive')
    return HBAR * C ** 6 / (15360 * math.pi * G * G * mass_kg * mass_kg)


def evaporation_time(mass_kg: float) -> float:
    if mass_kg <= 0:
        raise GravityError('mass must be positive')
    return 5120 * math.pi * G * G * mass_kg ** 3 / (HBAR * C ** 4)


def chirp_mass(mass1_kg: float, mass2_kg: float) -> float:
    if mass1_kg <= 0 or mass2_kg <= 0:
        raise GravityError('masses must be positive')
    return (mass1_kg * mass2_kg) ** 0.6 / (mass1_kg + mass2_kg) ** 0.2


def gw_frequency(mass1_kg: float, mass2_kg: float, separation_m: float) -> float:
    if separation_m <= 0:
        raise GravityError('separation must be positive')
    total = mass1_kg + mass2_kg
    orbital = math.sqrt(G * total / separation_m ** 3)
    return orbital / math.pi


def gw_strain(mass1_kg: float, mass2_kg: float, frequency_hz: float,
              distance_m: float) -> float:
    if frequency_hz <= 0 or distance_m <= 0:
        raise GravityError('frequency and distance must be positive')
    chirp = chirp_mass(mass1_kg, mass2_kg)
    return 4 / distance_m * (G * chirp / C ** 2) ** (5 / 3) * (math.pi * frequency_hz / C) ** (2 / 3)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('Sun r_s:', schwarzschild_radius(M_SUN), 'm')
    print('Earth r_s:', schwarzschild_radius(5.9722e24), 'm')
    print('Sun photon sphere:', photon_sphere(M_SUN) / 1000, 'km')
    print('redshift at 2 r_s:', gravitational_redshift(2 * schwarzschild_radius(M_SUN), M_SUN))
    print('Sun deflection at R_sun, arcsec:',
          math.degrees(deflection_angle(M_SUN, 6.957e8)) * 3600)
    print('Hawking T, solar mass:', hawking_temperature(M_SUN), 'K')
    print('chirp 1.4+1.4 Msun:', chirp_mass(1.4 * M_SUN, 1.4 * M_SUN) / M_SUN)


if __name__ == '__main__':
    main()
