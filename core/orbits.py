"""Educational orbital mechanics: specific energy, vis-viva and Kepler periods.

The model is the ideal two-body problem with a tangential launch: radius ``r``
and speed ``v`` describe a point where the velocity is perpendicular to the
radius, so the specific angular momentum is ``h = r v``. All presets orbit the
Earth with ``mu = G M`` in SI units.

    python3 core/orbits.py
"""

from __future__ import annotations

import math

G = 6.67430e-11
M_EARTH = 5.9722e24
R_EARTH = 6.371e6
MU_EARTH = G * M_EARTH
AU = 1.495978707e11
MPC_M = 3.0856775814913673e22

KIND_RU = {
    'circular': 'круговая',
    'ellipse_apoapsis': 'эллипс · r — апоцентр',
    'ellipse_periapsis': 'эллипс · r — перицентр',
    'parabolic': 'парабола · убегание',
    'hyperbolic': 'гипербола · убегание',
}

PRESETS = (
    {'id': 'surface', 'name_ru': 'Поверхность Земли', 'radius_km': 6371.0, 'speed_km_s': 7.91},
    {'id': 'leo', 'name_ru': 'НИЗ · МКС (400 км)', 'radius_km': 6771.0, 'speed_km_s': 7.66},
    {'id': 'gps', 'name_ru': 'GPS (20 200 км)', 'radius_km': 26560.0, 'speed_km_s': 3.87},
    {'id': 'geo', 'name_ru': 'Геостационар (35 786 км)', 'radius_km': 42164.0, 'speed_km_s': 3.0747},
    {'id': 'moon', 'name_ru': 'Орбита Луны', 'radius_km': 384400.0, 'speed_km_s': 1.022},
)


def _check(radius: float, mu: float) -> None:
    if radius <= 0 or mu <= 0:
        raise ValueError('radius and mu must be positive')


def circular_velocity(radius: float, mu: float = MU_EARTH) -> float:
    _check(radius, mu)
    return math.sqrt(mu / radius)


def escape_velocity(radius: float, mu: float = MU_EARTH) -> float:
    _check(radius, mu)
    return math.sqrt(2 * mu / radius)


def specific_energy(speed: float, radius: float, mu: float = MU_EARTH) -> float:
    _check(radius, mu)
    if speed < 0:
        raise ValueError('speed must be non-negative')
    return speed * speed / 2 - mu / radius


def semimajor_axis(energy: float, mu: float = MU_EARTH) -> float:
    if mu <= 0:
        raise ValueError('mu must be positive')
    if energy == 0:
        return math.inf
    return -mu / (2 * energy)


def orbital_period(semimajor_axis: float, mu: float = MU_EARTH) -> float:
    if semimajor_axis <= 0 or mu <= 0:
        raise ValueError('semimajor axis and mu must be positive')
    return 2 * math.pi * math.sqrt(semimajor_axis**3 / mu)


def vis_viva(radius: float, semimajor_axis: float, mu: float = MU_EARTH) -> float:
    _check(radius, mu)
    if semimajor_axis <= 0:
        raise ValueError('semimajor axis must be positive')
    value = mu * (2 / radius - 1 / semimajor_axis)
    if value < 0:
        raise ValueError('negative squared speed')
    return math.sqrt(value)


def eccentricity(energy: float, angular_momentum: float, mu: float = MU_EARTH) -> float:
    if mu <= 0 or angular_momentum < 0:
        raise ValueError('mu must be positive and angular momentum non-negative')
    value = 1 + 2 * energy * angular_momentum**2 / mu**2
    return math.sqrt(max(0.0, value))


def classify(speed: float, radius: float, mu: float = MU_EARTH) -> str:
    circular = circular_velocity(radius, mu)
    ratio = speed / circular
    tolerance = 2e-3
    if abs(ratio - 1) <= tolerance:
        return 'circular'
    if ratio < 1:
        return 'ellipse_apoapsis'
    if ratio < math.sqrt(2) - tolerance:
        return 'ellipse_periapsis'
    if abs(ratio - math.sqrt(2)) <= tolerance:
        return 'parabolic'
    return 'hyperbolic'


def orbit(radius: float, speed: float, mu: float = MU_EARTH) -> dict:
    """Return the osculating orbit for a tangential state ``(r, v)``."""
    energy = specific_energy(speed, radius, mu)
    # Snap numerical round-off at the escape speed to an exact parabola.
    if abs(energy) <= 1e-9 * mu / radius:
        energy = 0.0
    angular_momentum = radius * speed
    axis = semimajor_axis(energy, mu)
    ecc = eccentricity(energy, angular_momentum, mu)
    bound = energy < 0
    if bound:
        ecc = min(1.0, ecc)
        periapsis = axis * (1 - ecc)
        apoapsis = axis * (1 + ecc)
        period = orbital_period(axis, mu)
    elif math.isfinite(axis):
        periapsis = axis * (1 - ecc)
        apoapsis = None
        period = None
    else:
        periapsis = None
        apoapsis = None
        period = None
    return {
        'radius': radius,
        'speed': speed,
        'energy': energy,
        'circular_speed': circular_velocity(radius, mu),
        'escape_speed': escape_velocity(radius, mu),
        'speed_ratio': speed / circular_velocity(radius, mu),
        'semimajor_axis': axis,
        'eccentricity': ecc,
        'periapsis': periapsis,
        'apoapsis': apoapsis,
        'period': period,
        'angular_momentum': angular_momentum,
        'kind': classify(speed, radius, mu),
    }


def hubble_si(h0_km_s_mpc: float) -> float:
    """Convert H0 from km s^-1 Mpc^-1 to s^-1."""
    if h0_km_s_mpc <= 0:
        raise ValueError('H0 must be positive')
    return h0_km_s_mpc * 1000 / MPC_M


def critical_density(hubble: float) -> float:
    """Flat-universe density rho_c = 3 H^2 / (8 pi G) in kg/m^3."""
    if hubble <= 0:
        raise ValueError('H must be positive')
    return 3 * hubble**2 / (8 * math.pi * G)


def density_parameter(hubble: float, density: float) -> float:
    """Omega = rho / rho_c = 8 pi G rho / (3 H^2)."""
    if hubble <= 0 or density < 0:
        raise ValueError('H must be positive and density non-negative')
    return 8 * math.pi * G * density / (3 * hubble**2)


def hubble_energy(radius: float, hubble: float, density: float) -> float:
    """Specific energy of a pressureless shell: eps = H^2 R^2 / 2 - 4 pi G rho R^2 / 3."""
    if radius <= 0 or hubble <= 0 or density < 0:
        raise ValueError('radius and H must be positive; density non-negative')
    kinetic = (hubble * radius) ** 2 / 2
    potential = 4 * math.pi * G * density * radius**2 / 3
    return kinetic - potential


def preset(identifier: str) -> dict:
    for entry in PRESETS:
        if entry['id'] == identifier:
            return entry
    raise KeyError(identifier)


def main() -> None:
    print('preset                     r, km       v, km/s   v_c       v_esc     kind')
    for entry in PRESETS:
        values = orbit(entry['radius_km'] * 1000, entry['speed_km_s'] * 1000)
        print(
            f"{entry['name_ru']:<26} {entry['radius_km']:>9.0f} "
            f"{entry['speed_km_s']:>10.2f} "
            f"{values['circular_speed'] / 1000:>8.2f} "
            f"{values['escape_speed'] / 1000:>9.2f} "
            f"{KIND_RU[values['kind']]:>24}"
        )


if __name__ == '__main__':
    main()
