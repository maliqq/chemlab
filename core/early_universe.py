"""CMB spectrum, thermal history, recombination and acoustic peaks.

The thermal-history table is a teaching chronology. The sound horizon is
computed with a radiation+baryon sound speed in a flat ΛCDM background; the
peak positions use the standard acoustic-scale projection.

    python3 core/early_universe.py
"""

from __future__ import annotations

import argparse
import math

H = 6.62607015e-34
KB = 1.380649e-23
C = 299792458.0
SIGMA = 5.670374419e-8
WIEN = 2.897771955e-3
MPC = 3.0856775814913673e22
G = 6.67430e-11
A_RAD = 7.5657e-16
M_E = 9.1093837015e-31
E_CHARGE = 1.602176634e-19


class UniverseError(ValueError):
    """Invalid CMB or thermal-history input."""


def planck_spectrum(frequency_hz: float, temperature_k: float) -> float:
    """Spectral radiance B_nu in W m^-2 sr^-1 Hz^-1."""
    if frequency_hz <= 0 or temperature_k <= 0:
        raise UniverseError('frequency and temperature must be positive')
    exponent = H * frequency_hz / (KB * temperature_k)
    if exponent > 700:
        return 0.0
    return 2 * H * frequency_hz ** 3 / C ** 2 / (math.exp(exponent) - 1)


def cmb_peak_frequency(temperature_k: float) -> float:
    if temperature_k <= 0:
        raise UniverseError('temperature must be positive')
    return 2.821439372 * KB * temperature_k / H


def cmb_peak_wavelength(temperature_k: float) -> float:
    """Wien peak of B_lambda in metres."""
    if temperature_k <= 0:
        raise UniverseError('temperature must be positive')
    return WIEN / temperature_k


def temperature_at_z(z: float, t_cmb: float = 2.7255) -> float:
    if z < 0 or t_cmb <= 0:
        raise UniverseError('invalid redshift or T_CMB')
    return t_cmb * (1 + z)


def redshift_at_temperature(temperature_k: float, t_cmb: float = 2.7255) -> float:
    if temperature_k <= 0 or t_cmb <= 0 or temperature_k < t_cmb:
        raise UniverseError('temperature must be at least T_CMB')
    return temperature_k / t_cmb - 1


EPOCHS = (
    {'id': 'inflation', 'name_ru': 'Инфляция', 'z': 1e26, 't_s': 1e-34, 'energy_gev': 1e16},
    {'id': 'electroweak', 'name_ru': 'Электрослабый переход', 'z': 1e15, 't_s': 1e-12, 'energy_gev': 100},
    {'id': 'qcd', 'name_ru': 'КХД-переход', 'z': 1e12, 't_s': 1e-6, 'energy_gev': 0.2},
    {'id': 'bbn', 'name_ru': 'Первичный нуклеосинтез', 'z': 1e9, 't_s': 180, 'energy_gev': 1e-4},
    {'id': 'equality', 'name_ru': 'Равенство материи и излучения', 'z': 3400, 't_s': 1.5e12, 'energy_gev': 8e-4},
    {'id': 'recombination', 'name_ru': 'Рекомбинация', 'z': 1100, 't_s': 3.8e13, 'energy_gev': 2.6e-4},
    {'id': 'today', 'name_ru': 'Сегодня', 'z': 0, 't_s': 4.35e17, 'energy_gev': 2.3e-13},
)


def saha_ionization_fraction(temperature_ev: float, density_m3: float,
                             binding_ev: float = 13.6) -> float:
    """Ionization fraction from Saha; returns X_e in [0, 1]."""
    if temperature_ev <= 0 or density_m3 <= 0:
        raise UniverseError('temperature and density must be positive')
    thermal = temperature_ev * E_CHARGE
    quantum = (2 * math.pi * M_E * thermal / (H * H)) ** 1.5
    ratio = quantum / density_m3 * math.exp(-binding_ev / temperature_ev)
    # X^2/(1-X) = ratio  =>  X = (-ratio + sqrt(ratio^2 + 4 ratio))/2
    return 2 * ratio / (math.sqrt(ratio * ratio + 4 * ratio) + ratio)


def sound_horizon_mpc(h0_km_s_mpc: float = 67.4, omega_m: float = 0.315,
                      omega_b: float = 0.049, t_cmb: float = 2.7255,
                      z_rec: float = 1100.0, samples: int = 240) -> float:
    if min(h0_km_s_mpc, omega_m, omega_b, t_cmb) <= 0 or z_rec <= 0:
        raise UniverseError('invalid cosmology for the sound horizon')
    h0 = h0_km_s_mpc * 1000 / MPC
    rho_c = 3 * h0 * h0 / (8 * math.pi * G)
    omega_gamma = A_RAD * t_cmb ** 4 / C ** 2 / rho_c
    omega_lambda = 1 - omega_m - omega_gamma
    a_rec = 1 / (1 + z_rec)
    low, high = 1e-5, a_rec

    def integrand(a: float) -> float:
        ratio = 3 * omega_b * a / (4 * omega_gamma)
        sound = C / math.sqrt(3 * (1 + ratio))
        expansion = h0 * math.sqrt(omega_m / a ** 3 + omega_gamma / a ** 4 + omega_lambda)
        return sound / (a * a * expansion)

    step = (high - low) / samples
    total = integrand(low) + integrand(high)
    for index in range(1, samples):
        weight = 4 if index % 2 else 2
        total += weight * integrand(low + index * step)
    return total * step / 3 / MPC


def acoustic_peak_multipoles(comoving_distance_mpc: float, sound_horizon_mpc: float,
                             count: int = 5) -> list[float]:
    if comoving_distance_mpc <= 0 or sound_horizon_mpc <= 0 or count < 1:
        raise UniverseError('invalid acoustic-scale input')
    scale = math.pi * comoving_distance_mpc / sound_horizon_mpc
    return [round((index - 0.3) * scale, 1) for index in range(1, count + 1)]


def bao_scale_mpc(sound_horizon_mpc: float) -> float:
    if sound_horizon_mpc <= 0:
        raise UniverseError('sound horizon must be positive')
    return sound_horizon_mpc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('CMB peak wavelength, mm:', cmb_peak_wavelength(2.7255) * 1000)
    print('CMB peak frequency, GHz:', cmb_peak_frequency(2.7255) / 1e9)
    print('recombination T, eV:', temperature_at_z(1100) * KB / E_CHARGE)
    print('Saha X_e at 0.3 eV:', saha_ionization_fraction(0.3, 1e9))
    horizon = sound_horizon_mpc()
    print('sound horizon, Mpc:', horizon)
    print('peaks:', acoustic_peak_multipoles(14000, horizon))


if __name__ == '__main__':
    main()
