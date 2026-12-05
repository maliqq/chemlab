"""Velocity Verlet and adaptive substepping for the simulation kernel.

The integrator is deliberately independent from the force field: callers pass a
``force_fn(positions) -> list[Vec3]``. The reference implementation is kept in
Python; the Rust/WASM kernel will mirror this contract.

    python3 core/integrator.py
"""

from __future__ import annotations

import argparse
import math

Vec3 = tuple[float, float, float]


class IntegratorError(ValueError):
    """Invalid integrator input."""


def _add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(a: Vec3, factor: float) -> Vec3:
    return (a[0] * factor, a[1] * factor, a[2] * factor)


def _zero() -> Vec3:
    return (0.0, 0.0, 0.0)


def _norm(a: Vec3) -> float:
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def _accelerations(positions, masses, force_fn):
    forces = force_fn(positions)
    if len(forces) != len(positions) or len(masses) != len(positions):
        raise IntegratorError('positions, masses and forces must have equal length')
    result = []
    for force, mass in zip(forces, masses):
        if mass <= 0:
            raise IntegratorError('mass must be positive')
        result.append(_scale(force, 1.0 / mass))
    return result


def velocity_verlet(positions, velocities, masses, force_fn, dt, steps, observe=None):
    """Integrate with velocity Verlet and return ``(positions, velocities)``."""
    if dt <= 0 or steps < 0:
        raise IntegratorError('dt must be positive and steps non-negative')
    if len(positions) != len(velocities) or len(positions) != len(masses):
        raise IntegratorError('positions, velocities and masses must have equal length')
    positions = [tuple(point) for point in positions]
    velocities = [tuple(point) for point in velocities]
    accelerations = _accelerations(positions, masses, force_fn)
    for _ in range(steps):
        half = [
            _add(velocity, _scale(acceleration, 0.5 * dt))
            for velocity, acceleration in zip(velocities, accelerations)
        ]
        positions = [
            _add(position, _scale(velocity, dt))
            for position, velocity in zip(positions, half)
        ]
        accelerations = _accelerations(positions, masses, force_fn)
        velocities = [
            _add(velocity, _scale(acceleration, 0.5 * dt))
            for velocity, acceleration in zip(half, accelerations)
        ]
        if observe is not None:
            observe(positions, velocities)
    return positions, velocities


def semi_implicit_euler(positions, velocities, masses, force_fn, dt, steps):
    """First-order comparison integrator; useful for drift tests."""
    if dt <= 0 or steps < 0:
        raise IntegratorError('dt must be positive and steps non-negative')
    positions = [tuple(point) for point in positions]
    velocities = [tuple(point) for point in velocities]
    for _ in range(steps):
        accelerations = _accelerations(positions, masses, force_fn)
        velocities = [
            _add(velocity, _scale(acceleration, dt))
            for velocity, acceleration in zip(velocities, accelerations)
        ]
        positions = [
            _add(position, _scale(velocity, dt))
            for position, velocity in zip(positions, velocities)
        ]
    return positions, velocities


def substep_count(dt: float, acceleration: float, epsilon: float, eta: float = 0.2,
                  minimum: int = 4, maximum: int = 8) -> int:
    """``M = clamp(ceil(dt / dt_max), minimum, maximum)`` with ``dt_max = eta sqrt(epsilon / |a|)``."""
    if dt <= 0 or epsilon <= 0 or eta <= 0:
        raise IntegratorError('dt, epsilon and eta must be positive')
    if minimum < 1 or maximum < minimum:
        raise IntegratorError('invalid substep bounds')
    if acceleration <= 0:
        return minimum
    dt_max = eta * math.sqrt(epsilon / acceleration)
    return max(minimum, min(maximum, math.ceil(dt / dt_max)))


def harmonic_energy(position: Vec3, velocity: Vec3, k: float, mass: float) -> float:
    """Energy of a 3D isotropic harmonic oscillator."""
    return 0.5 * mass * _norm(velocity) ** 2 + 0.5 * k * _norm(position) ** 2


def _demo() -> None:
    k, mass = 1.0, 1.0
    force = lambda positions: [_scale(positions[0], -k)]
    positions = [(1.0, 0.0, 0.0)]
    velocities = [(0.0, 0.0, 0.0)]
    initial = harmonic_energy(positions[0], velocities[0], k, mass)
    positions, velocities = velocity_verlet(
        positions, velocities, [mass], force, 0.01, 10_000
    )
    final = harmonic_energy(positions[0], velocities[0], k, mass)
    print(f'harmonic drift over 1e4 steps: {abs(final - initial):.3e} J')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    _demo()


if __name__ == '__main__':
    main()
