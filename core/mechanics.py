"""Classical mechanics: oscillators, normal modes, Kepler/N-body and fluids.

The module keeps analytic reference solutions (harmonic, damped, driven), the
two-mode coupled pendulum, a small N-body gravity stepper, Lagrangian/Hamiltonian
helpers and Bernoulli/Reynolds relations. SI units throughout.

    python3 core/mechanics.py
"""

from __future__ import annotations

import argparse
import math

GRAVITY = 9.80665


class MechanicsError(ValueError):
    """Invalid mechanical parameter."""


def harmonic(t: float, amplitude: float, omega: float, phase: float = 0.0) -> float:
    if amplitude < 0 or omega < 0:
        raise MechanicsError('amplitude and omega must be non-negative')
    return amplitude * math.cos(omega * t + phase)


def harmonic_energy(amplitude: float, omega: float, mass: float) -> float:
    if amplitude < 0 or omega < 0 or mass <= 0:
        raise MechanicsError('invalid harmonic energy parameters')
    return 0.5 * mass * omega * omega * amplitude * amplitude


def damping_regime(omega0: float, gamma: float) -> str:
    if omega0 <= 0 or gamma < 0:
        raise MechanicsError('omega0 must be positive and gamma non-negative')
    if gamma < omega0:
        return 'underdamped'
    if math.isclose(gamma, omega0):
        return 'critical'
    return 'overdamped'


def damped(t: float, omega0: float, gamma: float, x0: float = 1.0,
           v0: float = 0.0) -> float:
    if omega0 <= 0 or gamma < 0 or t < 0:
        raise MechanicsError('invalid damped parameters')
    regime = damping_regime(omega0, gamma)
    if regime == 'underdamped':
        omega = math.sqrt(omega0 * omega0 - gamma * gamma)
        return math.exp(-gamma * t) * (
            x0 * math.cos(omega * t) + (v0 + gamma * x0) / omega * math.sin(omega * t)
        )
    if regime == 'critical':
        return (x0 + (v0 + gamma * x0) * t) * math.exp(-gamma * t)
    root = math.sqrt(gamma * gamma - omega0 * omega0)
    first, second = -gamma + root, -gamma - root
    c1 = (v0 - second * x0) / (first - second)
    c2 = (first * x0 - v0) / (first - second)
    return c1 * math.exp(first * t) + c2 * math.exp(second * t)


def driven_amplitude(omega: float, omega0: float, gamma: float, force_per_mass: float) -> float:
    if omega < 0 or omega0 <= 0 or gamma < 0 or force_per_mass < 0:
        raise MechanicsError('invalid driven parameters')
    denominator = math.hypot(omega0 * omega0 - omega * omega, 2 * gamma * omega)
    return force_per_mass / denominator


def driven_phase(omega: float, omega0: float, gamma: float) -> float:
    if omega < 0 or omega0 <= 0 or gamma < 0:
        raise MechanicsError('invalid driven parameters')
    return math.atan2(2 * gamma * omega, omega0 * omega0 - omega * omega)


def resonance_frequency(omega0: float, gamma: float) -> float:
    if omega0 <= 0 or gamma < 0:
        raise MechanicsError('invalid resonance parameters')
    value = omega0 * omega0 - 2 * gamma * gamma
    return math.sqrt(value) if value > 0 else 0.0


def coupled_pendulum_modes(gravity: float, length: float, spring: float,
                           mass: float) -> tuple[float, float]:
    if gravity <= 0 or length <= 0 or spring < 0 or mass <= 0:
        raise MechanicsError('invalid coupled-pendulum parameters')
    base = gravity / length
    return math.sqrt(base), math.sqrt(base + 2 * spring / mass)


def beat_frequency(first: float, second: float) -> float:
    if first < 0 or second < 0:
        raise MechanicsError('frequencies must be non-negative')
    return abs(first - second)


def orbital_period(semimajor_axis: float, mu: float) -> float:
    if semimajor_axis <= 0 or mu <= 0:
        raise MechanicsError('a and mu must be positive')
    return 2 * math.pi * math.sqrt(semimajor_axis ** 3 / mu)


def n_body_accelerations(masses: list[float], positions: list[tuple[float, float]],
                         gravitational_constant: float = 6.67430e-11) -> list[tuple[float, float]]:
    if len(masses) != len(positions) or not masses:
        raise MechanicsError('masses and positions must have equal non-zero length')
    accelerations = []
    for index, (mass, (x, y)) in enumerate(zip(masses, positions)):
        ax = ay = 0.0
        for other, (other_mass, (ox, oy)) in enumerate(zip(masses, positions)):
            if index == other:
                continue
            dx, dy = ox - x, oy - y
            distance_sq = dx * dx + dy * dy
            if distance_sq == 0:
                raise MechanicsError('two bodies occupy the same point')
            factor = gravitational_constant * other_mass / (distance_sq * math.sqrt(distance_sq))
            ax += factor * dx
            ay += factor * dy
        accelerations.append((ax, ay))
    return accelerations


def harmonic_lagrangian(x: float, v: float, mass: float, stiffness: float) -> float:
    if mass <= 0 or stiffness < 0:
        raise MechanicsError('mass must be positive and stiffness non-negative')
    return 0.5 * mass * v * v - 0.5 * stiffness * x * x


def harmonic_hamiltonian(x: float, v: float, mass: float, stiffness: float) -> float:
    if mass <= 0 or stiffness < 0:
        raise MechanicsError('mass must be positive and stiffness non-negative')
    return 0.5 * mass * v * v + 0.5 * stiffness * x * x


def hamilton_equations(x: float, momentum: float, mass: float,
                       stiffness: float) -> tuple[float, float]:
    if mass <= 0 or stiffness < 0:
        raise MechanicsError('mass must be positive and stiffness non-negative')
    return momentum / mass, -stiffness * x


def bernoulli_pressure(p1: float, v1: float, h1: float, v2: float, h2: float,
                       density: float = 1000.0, gravity: float = GRAVITY) -> float:
    if density <= 0:
        raise MechanicsError('density must be positive')
    return p1 + 0.5 * density * (v1 * v1 - v2 * v2) + density * gravity * (h1 - h2)


def reynolds_number(density: float, velocity: float, diameter: float, viscosity: float) -> float:
    if density <= 0 or diameter <= 0 or viscosity <= 0 or velocity < 0:
        raise MechanicsError('invalid Reynolds parameters')
    return density * velocity * diameter / viscosity


def continuity_velocity(area1: float, velocity1: float, area2: float) -> float:
    if area1 <= 0 or area2 <= 0 or velocity1 < 0:
        raise MechanicsError('areas must be positive')
    return area1 * velocity1 / area2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    for gamma in (0.5, 2.0, 4.0):
        print('damping', gamma, damping_regime(2.0, gamma), damped(1.0, 2.0, gamma))
    print('driven resonance:', resonance_frequency(2.0, 0.2))
    print('coupled modes:', coupled_pendulum_modes(GRAVITY, 1.0, 0.5, 1.0))
    print('period at 1 AU:', orbital_period(1.496e11, 1.32712440018e20) / 86400, 'days')
    print('Reynolds:', reynolds_number(1000, 1.0, 0.05, 1e-3))


if __name__ == '__main__':
    main()
