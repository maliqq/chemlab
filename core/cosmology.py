"""Flat/curved ΛCDM observables: H(z), distances, ages and distance modulus.

The integrals use a fixed-step Simpson rule on the redshift variable. This is a
teaching implementation, not a precision cosmology library; the page uses it to
make the redshift dependence explicit.

    python3 core/cosmology.py
"""

from __future__ import annotations

import math

try:
    from . import constants
except ImportError:
    import constants

C_KM_S = 299792.458
MPC_KM = 3.0856775814913673e19
YEAR_S = 3.15576e7


def e_z(z: float, omega_m: float, omega_lambda: float, omega_r: float, omega_k: float) -> float:
    if z < 0:
        raise ValueError('redshift must be non-negative')
    one_plus = 1 + z
    value = (
        omega_m * one_plus ** 3
        + omega_r * one_plus ** 4
        + omega_lambda
        + omega_k * one_plus ** 2
    )
    total = omega_m + omega_lambda + omega_r + omega_k
    if value <= 0 or total <= 0:
        raise ValueError('E(z)^2 is non-positive for these parameters')
    return math.sqrt(value / total)


def hubble_z(
    z: float,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
) -> float:
    return h0 * e_z(z, omega_m, omega_lambda, omega_r, omega_k)


def _simpson(function, start: float, stop: float, steps: int = 1000) -> float:
    if stop == start:
        return 0.0
    if steps % 2:
        steps += 1
    step = (stop - start) / steps
    total = function(start) + function(stop)
    for index in range(1, steps):
        total += (4 if index % 2 else 2) * function(start + index * step)
    return total * step / 3


def _params(h0, omega_m, omega_lambda, omega_r, omega_k):
    return h0, omega_m, omega_lambda, omega_r, omega_k


def comoving_distance_mpc(
    z: float,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
) -> float:
    if z < 0:
        raise ValueError('redshift must be non-negative')
    if z == 0:
        return 0.0
    distance_hubble = C_KM_S / h0
    integral = _simpson(
        lambda value: 1 / e_z(value, omega_m, omega_lambda, omega_r, omega_k),
        0.0,
        z,
        steps=2000,
    )
    return distance_hubble * integral


def transverse_comoving_distance_mpc(
    z: float,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
) -> float:
    comoving = comoving_distance_mpc(z, h0, omega_m, omega_lambda, omega_r, omega_k)
    if abs(omega_k) < 1e-9:
        return comoving
    distance_hubble = C_KM_S / h0
    root = math.sqrt(abs(omega_k))
    argument = root * comoving / distance_hubble
    if omega_k > 0:
        return distance_hubble / root * math.sinh(argument)
    return distance_hubble / root * math.sin(argument)


def luminosity_distance_mpc(
    z: float,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
) -> float:
    return (1 + z) * transverse_comoving_distance_mpc(
        z, h0, omega_m, omega_lambda, omega_r, omega_k
    )


def angular_diameter_distance_mpc(
    z: float,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
) -> float:
    return transverse_comoving_distance_mpc(
        z, h0, omega_m, omega_lambda, omega_r, omega_k
    ) / (1 + z)


def hubble_time_gyr(h0: float) -> float:
    return MPC_KM / h0 / YEAR_S / 1e9


def lookback_time_gyr(
    z: float,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
) -> float:
    if z < 0:
        raise ValueError('redshift must be non-negative')
    if z == 0:
        return 0.0
    integral = _simpson(
        lambda value: 1 / ((1 + value) * e_z(value, omega_m, omega_lambda, omega_r, omega_k)),
        0.0,
        z,
        steps=2000,
    )
    return hubble_time_gyr(h0) * integral


def age_gyr(
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
    *,
    z_max: float = 3000.0,
) -> float:
    integral = _simpson(
        lambda value: 1 / ((1 + value) * e_z(value, omega_m, omega_lambda, omega_r, omega_k)),
        0.0,
        z_max,
        steps=6000,
    )
    return hubble_time_gyr(h0) * integral


def comoving_horizon_mpc(
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
    *,
    z_max: float = 3000.0,
) -> float:
    integral = _simpson(
        lambda value: 1 / e_z(value, omega_m, omega_lambda, omega_r, omega_k),
        0.0,
        z_max,
        steps=6000,
    )
    return C_KM_S / h0 * integral


def distance_modulus(
    z: float,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
) -> float:
    luminosity = luminosity_distance_mpc(
        z, h0, omega_m, omega_lambda, omega_r, omega_k
    )
    if luminosity <= 0:
        return -math.inf
    return 5 * math.log10(luminosity) + 25


def observables(
    z: float,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
) -> dict:
    if z < 0:
        raise ValueError('redshift must be non-negative')
    comoving = comoving_distance_mpc(z, h0, omega_m, omega_lambda, omega_r, omega_k)
    transverse = transverse_comoving_distance_mpc(
        z, h0, omega_m, omega_lambda, omega_r, omega_k
    )
    luminosity = (1 + z) * transverse
    angular = transverse / (1 + z)
    return {
        'z': z,
        'h_z': hubble_z(z, h0, omega_m, omega_lambda, omega_r, omega_k),
        'comoving_mpc': comoving,
        'transverse_mpc': transverse,
        'luminosity_mpc': luminosity,
        'angular_mpc': angular,
        'distance_modulus': 5 * math.log10(luminosity) + 25 if luminosity > 0 else -math.inf,
        'lookback_gyr': lookback_time_gyr(z, h0, omega_m, omega_lambda, omega_r, omega_k),
    }


def grid(
    *,
    z_max: float = 5.0,
    points: int = 101,
    h0: float,
    omega_m: float,
    omega_lambda: float,
    omega_r: float,
    omega_k: float,
):
    if z_max <= 0 or points < 2:
        raise ValueError('invalid redshift grid')
    return [
        observables(
            z_max * index / (points - 1),
            h0, omega_m, omega_lambda, omega_r, omega_k,
        )
        for index in range(points)
    ]


def main() -> None:
    values = constants.index()
    h0 = constants.value(values, 'h0_km_s_mpc')
    om = constants.value(values, 'omega_m')
    ol = constants.value(values, 'omega_lambda')
    orr = constants.value(values, 'omega_r')
    ok = constants.value(values, 'omega_k')
    print(f'H0={h0} km/s/Mpc')
    print(f'age={age_gyr(h0, om, ol, orr, ok):.3f} Gyr')
    print(f'horizon={comoving_horizon_mpc(h0, om, ol, orr, ok):.1f} Mpc')
    for z in (0.1, 1.0, 3.0, 5.0):
        row = observables(z, h0, om, ol, orr, ok)
        print(
            f"z={z:>4.1f} H={row['h_z']:>7.2f} "
            f"dL={row['luminosity_mpc']:>9.1f} Mpc "
            f"mu={row['distance_modulus']:>5.2f}"
        )


if __name__ == '__main__':
    main()
