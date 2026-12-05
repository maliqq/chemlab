"""Reference force field for the simulation layer.

The module is deliberately small and explicit: one soft-Coulomb term, harmonic
bonds and angles, periodic dihedrals and a distance/angle hydrogen-bond term.
Forces are obtained by central finite differences so the energy expression is
the single source of truth; this is a reference implementation, not the planned
WASM hot loop.

    python3 core/forcefield.py
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, field

COULOMB = 8.9875517923e9  # N m^2 C^-2
DEFAULT_SOFTNESS = 1.0e-12  # m, the soft-core length epsilon
DEFAULT_STEP = 1.0e-12  # m, finite-difference displacement


class ForceFieldError(ValueError):
    """The force-field system is malformed."""


Vec3 = tuple[float, float, float]


@dataclass
class Atom:
    id: int
    element: str
    charge: float = 0.0
    mass: float = 0.0


@dataclass
class Bond:
    a: int
    b: int
    length: float  # m
    k: float  # N/m


@dataclass
class Angle:
    a: int
    b: int
    c: int
    degrees: float
    k: float  # N m/rad^2


@dataclass
class Dihedral:
    a: int
    b: int
    c: int
    d: int
    barrier: float  # J
    periodicity: int = 3
    phase: float = 0.0  # rad


@dataclass
class HydrogenBond:
    donor: int
    acceptor: int
    length: float  # m, donor-acceptor equilibrium
    depth: float  # J, positive well depth
    donor_h: int | None = None


@dataclass
class System:
    atoms: list[Atom]
    positions: dict[int, Vec3]
    bonds: list[Bond] = field(default_factory=list)
    angles: list[Angle] = field(default_factory=list)
    dihedrals: list[Dihedral] = field(default_factory=list)
    hbonds: list[HydrogenBond] = field(default_factory=list)
    softness: float = DEFAULT_SOFTNESS

    def __post_init__(self):
        ids = [atom.id for atom in self.atoms]
        if not ids:
            raise ForceFieldError('system has no atoms')
        if len(ids) != len(set(ids)):
            raise ForceFieldError('duplicate atom id')
        missing = [identifier for identifier in ids if identifier not in self.positions]
        if missing:
            raise ForceFieldError(f'missing positions for atoms: {missing}')
        if self.softness <= 0:
            raise ForceFieldError('softness must be positive')


def vector(a: Vec3, b: Vec3) -> Vec3:
    return (b[0] - a[0], b[1] - a[1], b[2] - a[2])


def norm(v: Vec3) -> float:
    return math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])


def dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def distance(a: Vec3, b: Vec3) -> float:
    return norm(vector(a, b))


def angle_degrees(a: Vec3, b: Vec3, c: Vec3) -> float:
    first = vector(b, a)
    second = vector(b, c)
    denominator = norm(first) * norm(second)
    if denominator == 0:
        raise ForceFieldError('zero-length angle vector')
    cosine = max(-1.0, min(1.0, dot(first, second) / denominator))
    return math.degrees(math.acos(cosine))


def dihedral_degrees(a: Vec3, b: Vec3, c: Vec3, d: Vec3) -> float:
    b0 = vector(b, a)
    b1 = vector(c, b)
    b2 = vector(d, c)
    b1_norm = norm(b1)
    if b1_norm == 0:
        raise ForceFieldError('zero-length dihedral axis')
    b1 = (b1[0] / b1_norm, b1[1] / b1_norm, b1[2] / b1_norm)
    v = (b0[0] - dot(b0, b1) * b1[0], b0[1] - dot(b0, b1) * b1[1], b0[2] - dot(b0, b1) * b1[2])
    w = (b2[0] - dot(b2, b1) * b1[0], b2[1] - dot(b2, b1) * b1[1], b2[2] - dot(b2, b1) * b1[2])
    x = dot(v, w)
    y = dot(cross(b1, v), w)
    return math.degrees(math.atan2(y, x))


def coulomb_pair(q1: float, q2: float, radius: float, softness: float) -> float:
    if radius < 0 or softness <= 0:
        raise ForceFieldError('invalid Coulomb parameters')
    return COULOMB * q1 * q2 / math.sqrt(radius * radius + softness * softness)


def _position(system: System, identifier: int) -> Vec3:
    if identifier not in system.positions:
        raise ForceFieldError(f'atom {identifier} has no position')
    return system.positions[identifier]


def bond_energy(system: System, positions: dict[int, Vec3] | None = None) -> float:
    points = positions if positions is not None else system.positions
    total = 0.0
    for bond in system.bonds:
        radius = distance(points[bond.a], points[bond.b])
        total += 0.5 * bond.k * (radius - bond.length) ** 2
    return total


def angle_energy(system: System, positions: dict[int, Vec3] | None = None) -> float:
    points = positions if positions is not None else system.positions
    total = 0.0
    for term in system.angles:
        current = math.radians(angle_degrees(points[term.a], points[term.b], points[term.c]))
        target = math.radians(term.degrees)
        total += 0.5 * term.k * (current - target) ** 2
    return total


def dihedral_energy(system: System, positions: dict[int, Vec3] | None = None) -> float:
    points = positions if positions is not None else system.positions
    total = 0.0
    for term in system.dihedrals:
        current = math.radians(dihedral_degrees(
            points[term.a], points[term.b], points[term.c], points[term.d]
        ))
        total += term.barrier * (1 + math.cos(term.periodicity * current - term.phase))
    return total


def hydrogen_bond_energy(system: System, positions: dict[int, Vec3] | None = None) -> float:
    points = positions if positions is not None else system.positions
    total = 0.0
    for term in system.hbonds:
        radius = distance(points[term.donor], points[term.acceptor])
        if radius == 0:
            raise ForceFieldError('zero donor-acceptor distance')
        ratio = term.length / radius
        term_energy = term.depth * (ratio ** 12 - 2 * ratio ** 6)
        if term.donor_h is not None:
            # Directional factor: D-H...A prefers a straight angle.
            theta = math.radians(angle_degrees(
                points[term.donor], points[term.donor_h], points[term.acceptor]
            ))
            term_energy *= max(0.0, math.cos(theta)) ** 2
        total += term_energy
    return total


def energy(system: System, positions: dict[int, Vec3] | None = None) -> float:
    points = positions if positions is not None else system.positions
    total = 0.0
    atoms = system.atoms
    for index, first in enumerate(atoms):
        for second in atoms[index + 1:]:
            radius = distance(points[first.id], points[second.id])
            total += coulomb_pair(first.charge, second.charge, radius, system.softness)
    total += bond_energy(system, points)
    total += angle_energy(system, points)
    total += dihedral_energy(system, points)
    total += hydrogen_bond_energy(system, points)
    return total


def forces(system: System, step: float = DEFAULT_STEP) -> dict[int, Vec3]:
    """Central-difference forces ``F = -dE/dr`` in N."""
    if step <= 0:
        raise ForceFieldError('step must be positive')
    result: dict[int, Vec3] = {}
    for atom in system.atoms:
        base = system.positions[atom.id]
        components = []
        for axis in range(3):
            plus = list(base)
            minus = list(base)
            plus[axis] += step
            minus[axis] -= step
            moved_plus = dict(system.positions)
            moved_minus = dict(system.positions)
            moved_plus[atom.id] = tuple(plus)
            moved_minus[atom.id] = tuple(minus)
            derivative = (energy(system, moved_plus) - energy(system, moved_minus)) / (2 * step)
            components.append(-derivative)
        result[atom.id] = tuple(components)
    return result


def _example() -> System:
    # Two unit charges and one harmonic bond; useful as a CLI smoke test.
    return System(
        atoms=[Atom(0, 'Na', 1.602176634e-19, 23.0), Atom(1, 'Cl', -1.602176634e-19, 35.0)],
        positions={0: (0.0, 0.0, 0.0), 1: (2.4e-10, 0.0, 0.0)},
        bonds=[Bond(0, 1, 2.4e-10, 100.0)],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    system = _example()
    payload = {
        'energy_j': energy(system),
        'forces_n': forces(system),
        'bond_length_m': distance(system.positions[0], system.positions[1]),
    }
    if args.json:
        import json
        print(json.dumps(payload))
    else:
        print(f"energy = {payload['energy_j']:.6e} J")
        for identifier, force in payload['forces_n'].items():
            print(f"  atom {identifier}: ({force[0]:.3e}, {force[1]:.3e}, {force[2]:.3e}) N")


if __name__ == '__main__':
    main()
