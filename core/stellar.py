"""Stellar astrophysics: HR data, fusion stages, supernovae and compact objects.

Luminosities are in solar units, masses in solar masses, temperatures in K and
radii in solar radii. Compact-object radii use the standard teaching relations.

    python3 core/stellar.py
"""

from __future__ import annotations

import argparse
import math

G = 6.67430e-11
C = 299792458.0
M_SUN = 1.98847e30
R_SUN = 6.957e8
L_SUN = 3.828e26
CHANDRASEKHAR = 1.44
SUPERNOVA_ENERGY_J = 1.0e44


class StellarError(ValueError):
    """Invalid stellar mass, radius or temperature."""


STARS = (
    {'id': 'sun', 'name_ru': 'Солнце', 'spectral': 'G2V', 'temperature_k': 5772, 'luminosity_lsun': 1.0, 'mass_msun': 1.0, 'radius_rsun': 1.0, 'class': 'main sequence'},
    {'id': 'sirius_a', 'name_ru': 'Сириус A', 'spectral': 'A1V', 'temperature_k': 9940, 'luminosity_lsun': 25.4, 'mass_msun': 2.06, 'radius_rsun': 1.71, 'class': 'main sequence'},
    {'id': 'vega', 'name_ru': 'Вега', 'spectral': 'A0V', 'temperature_k': 9602, 'luminosity_lsun': 40.1, 'mass_msun': 2.14, 'radius_rsun': 2.36, 'class': 'main sequence'},
    {'id': 'proxima', 'name_ru': 'Проксима Центавра', 'spectral': 'M5.5V', 'temperature_k': 3042, 'luminosity_lsun': 0.0017, 'mass_msun': 0.122, 'radius_rsun': 0.154, 'class': 'main sequence'},
    {'id': 'rigel', 'name_ru': 'Ригель', 'spectral': 'B8Ia', 'temperature_k': 12100, 'luminosity_lsun': 1.2e5, 'mass_msun': 21.0, 'radius_rsun': 78.9, 'class': 'supergiant'},
    {'id': 'betelgeuse', 'name_ru': 'Бетельгейзе', 'spectral': 'M1Ia', 'temperature_k': 3600, 'luminosity_lsun': 1.0e5, 'mass_msun': 16.5, 'radius_rsun': 764.0, 'class': 'supergiant'},
    {'id': 'sirius_b', 'name_ru': 'Сириус B', 'spectral': 'DA2', 'temperature_k': 25200, 'luminosity_lsun': 0.056, 'mass_msun': 1.018, 'radius_rsun': 0.0084, 'class': 'white dwarf'},
)

FUSION_STAGES = (
    ('hydrogen', 1.5e7, 1.5e5, 'H -> He (pp/CNO)', 0.7),
    ('helium', 1.0e8, 1.0e7, 'He -> C/O (triple-alpha)', 0.6),
    ('carbon', 6.0e8, 2.0e8, 'C -> Ne/Mg', 0.5),
    ('neon', 1.2e9, 4.0e9, 'Ne -> O/Mg', 0.3),
    ('oxygen', 2.0e9, 1.0e10, 'O -> Si/S', 0.3),
    ('silicon', 3.0e9, 1.0e11, 'Si -> Fe peak', 0.2),
)


def luminosity_from_mass(mass_msun: float, exponent: float = 3.5) -> float:
    if mass_msun <= 0 or exponent <= 0:
        raise StellarError('mass and exponent must be positive')
    return mass_msun ** exponent


def main_sequence_lifetime_gyr(mass_msun: float, exponent: float = 2.5) -> float:
    if mass_msun <= 0 or exponent <= 0:
        raise StellarError('mass and exponent must be positive')
    return 10.0 * mass_msun ** -exponent


def fusion_stage(temperature_k: float) -> str:
    if temperature_k <= 0:
        raise StellarError('temperature must be positive')
    stage = 'none'
    for name, threshold, _density, _reaction, _energy in FUSION_STAGES:
        if temperature_k >= threshold:
            stage = name
    return stage


def supernova_progenitor(mass_msun: float) -> bool:
    if mass_msun <= 0:
        raise StellarError('mass must be positive')
    return mass_msun >= 8.0


def white_dwarf_radius_km(mass_msun: float) -> float:
    if mass_msun <= 0 or mass_msun >= CHANDRASEKHAR:
        raise StellarError('white-dwarf mass must be between 0 and 1.44 Msun')
    return 8400.0 * (mass_msun / 1.0) ** (-1 / 3)


def neutron_star_radius_km(mass_msun: float) -> float:
    if not 1.0 <= mass_msun <= 3.0:
        raise StellarError('neutron-star mass must be 1–3 Msun')
    return 12.0 * (1.4 / mass_msun) ** 0.2


def schwarzschild_radius_km(mass_msun: float) -> float:
    if mass_msun <= 0:
        raise StellarError('mass must be positive')
    return 2 * G * mass_msun * M_SUN / (C * C) / 1000


def compact_object(mass_msun: float, kind: str) -> dict:
    if kind == 'white_dwarf':
        radius = white_dwarf_radius_km(mass_msun)
    elif kind == 'neutron_star':
        radius = neutron_star_radius_km(mass_msun)
    elif kind == 'black_hole':
        radius = schwarzschild_radius_km(mass_msun)
    else:
        raise StellarError(f'unknown compact object: {kind}')
    volume = 4 / 3 * math.pi * (radius * 1000) ** 3
    density = mass_msun * M_SUN / volume
    escape = math.sqrt(2 * G * mass_msun * M_SUN / (radius * 1000))
    return {
        'kind': kind,
        'mass_msun': mass_msun,
        'radius_km': radius,
        'density_kg_m3': density,
        'escape_velocity_km_s': escape / 1000,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('Sun luminosity from mass:', luminosity_from_mass(1.0))
    print('Sun lifetime, Gyr:', main_sequence_lifetime_gyr(1.0))
    print('fusion stage at 2e9 K:', fusion_stage(2e9))
    print('WD 1 Msun radius, km:', white_dwarf_radius_km(1.0))
    print('NS 1.4 Msun:', compact_object(1.4, 'neutron_star'))
    print('BH 10 Msun r_s, km:', schwarzschild_radius_km(10))


if __name__ == '__main__':
    main()
