"""Thermodynamics and statistical mechanics references.

Carnot efficiency, Boltzmann entropy, Maxwell–Boltzmann speeds, quantum
occupations, Planck/Wien/Stefan–Boltzmann radiation and a small Metropolis Ising
simulation. SI units unless the symbol says otherwise.

    python3 core/statmech.py
"""

from __future__ import annotations

import argparse
import math
import random

KB = 1.380649e-23
H = 6.62607015e-34
C = 299792458.0
SIGMA = 5.670374419e-8
WIEN = 2.897771955e-3


class StatMechError(ValueError):
    """Invalid thermodynamic input."""


def carnot_efficiency(t_hot: float, t_cold: float) -> float:
    if t_hot <= 0 or t_cold <= 0 or t_cold >= t_hot:
        raise StatMechError('need 0 < T_cold < T_hot')
    return 1 - t_cold / t_hot


def carnot_work(heat_hot: float, t_hot: float, t_cold: float) -> float:
    if heat_hot < 0:
        raise StatMechError('heat must be non-negative')
    return heat_hot * carnot_efficiency(t_hot, t_cold)


def entropy_microstates(microstates: float) -> float:
    if microstates <= 0:
        raise StatMechError('microstates must be positive')
    return KB * math.log(microstates)


def boltzmann_entropy(probabilities: list[float]) -> float:
    total = sum(probabilities)
    if total <= 0 or any(value < 0 for value in probabilities):
        raise StatMechError('probabilities must be non-negative and non-zero')
    return -KB * sum((value / total) * math.log(value / total) for value in probabilities if value > 0)


def boltzmann_probability(energy: float, temperature: float, degeneracy: float = 1.0) -> float:
    if temperature <= 0 or degeneracy <= 0:
        raise StatMechError('temperature and degeneracy must be positive')
    return degeneracy * math.exp(-energy / (KB * temperature))


def partition_function(levels: list[float], temperature: float,
                       degeneracies: list[float] | None = None) -> float:
    if temperature <= 0 or not levels:
        raise StatMechError('temperature must be positive and levels non-empty')
    degeneracies = degeneracies or [1.0] * len(levels)
    if len(degeneracies) != len(levels):
        raise StatMechError('levels and degeneracies must have equal length')
    return sum(g * math.exp(-e / (KB * temperature)) for e, g in zip(levels, degeneracies))


def maxwell_boltzmann_speed(speed: float, temperature: float, mass: float) -> float:
    """Probability density f(v) in s/m for an ideal gas."""
    if speed < 0 or temperature <= 0 or mass <= 0:
        raise StatMechError('invalid Maxwell–Boltzmann parameters')
    factor = 4 * math.pi * (mass / (2 * math.pi * KB * temperature)) ** 1.5
    return factor * speed * speed * math.exp(-mass * speed * speed / (2 * KB * temperature))


def mb_most_probable(temperature: float, mass: float) -> float:
    if temperature <= 0 or mass <= 0:
        raise StatMechError('invalid Maxwell–Boltzmann parameters')
    return math.sqrt(2 * KB * temperature / mass)


def mb_mean_speed(temperature: float, mass: float) -> float:
    if temperature <= 0 or mass <= 0:
        raise StatMechError('invalid Maxwell–Boltzmann parameters')
    return math.sqrt(8 * KB * temperature / (math.pi * mass))


def mb_rms_speed(temperature: float, mass: float) -> float:
    if temperature <= 0 or mass <= 0:
        raise StatMechError('invalid Maxwell–Boltzmann parameters')
    return math.sqrt(3 * KB * temperature / mass)


def fermi_dirac(energy: float, chemical_potential: float, temperature: float) -> float:
    if temperature <= 0:
        raise StatMechError('temperature must be positive')
    exponent = (energy - chemical_potential) / (KB * temperature)
    if exponent > 700:
        return 0.0
    if exponent < -700:
        return 1.0
    return 1 / (math.exp(exponent) + 1)


def bose_einstein(energy: float, chemical_potential: float, temperature: float) -> float:
    if temperature <= 0:
        raise StatMechError('temperature must be positive')
    exponent = (energy - chemical_potential) / (KB * temperature)
    if exponent <= 0:
        raise StatMechError('energy must exceed the chemical potential')
    if exponent > 700:
        return 0.0
    return 1 / (math.exp(exponent) - 1)


def planck_radiance(wavelength_m: float, temperature: float) -> float:
    """Spectral radiance B_lambda in W m^-2 sr^-1 m^-1."""
    if wavelength_m <= 0 or temperature <= 0:
        raise StatMechError('wavelength and temperature must be positive')
    exponent = H * C / (wavelength_m * KB * temperature)
    return (2 * H * C * C / wavelength_m ** 5) / (math.exp(exponent) - 1)


def wien_peak(temperature: float) -> float:
    if temperature <= 0:
        raise StatMechError('temperature must be positive')
    return WIEN / temperature


def stefan_boltzmann_power(area: float, temperature: float, emissivity: float = 1.0) -> float:
    if area < 0 or temperature <= 0 or not 0 <= emissivity <= 1:
        raise StatMechError('invalid Stefan–Boltzmann parameters')
    return emissivity * SIGMA * area * temperature ** 4


def metropolis_ising(size: int = 8, temperature: float = 2.0, steps: int = 5000,
                     coupling: float = 1.0, seed: int = 1) -> dict:
    """2D nearest-neighbour Ising Metropolis with periodic boundaries."""
    if size < 2 or temperature <= 0 or steps < 1:
        raise StatMechError('invalid Ising parameters')
    rng = random.Random(seed)
    spins = [[1 if rng.random() < 0.5 else -1 for _ in range(size)] for _ in range(size)]
    beta = 1 / temperature

    def energy() -> float:
        total = 0.0
        for row in range(size):
            for column in range(size):
                spin = spins[row][column]
                total -= coupling * spin * (
                    spins[(row + 1) % size][column] + spins[row][(column + 1) % size]
                )
        return total

    current = energy()
    for _ in range(steps):
        row = rng.randrange(size)
        column = rng.randrange(size)
        spin = spins[row][column]
        neighbours = (
            spins[(row + 1) % size][column] + spins[(row - 1) % size][column] +
            spins[row][(column + 1) % size] + spins[row][(column - 1) % size]
        )
        delta = 2 * coupling * spin * neighbours
        if delta <= 0 or rng.random() < math.exp(-beta * delta):
            spins[row][column] = -spin
            current += delta
    magnetization = abs(sum(sum(row) for row in spins)) / (size * size)
    return {
        'magnetization': magnetization,
        'energy': current,
        'temperature': temperature,
        'size': size,
        'steps': steps,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('Carnot 500/300:', carnot_efficiency(500, 300))
    print('S(2 microstates):', entropy_microstates(2))
    print('MB vmp, mean, rms (N2, 300 K):',
          mb_most_probable(300, 4.65e-26), mb_mean_speed(300, 4.65e-26),
          mb_rms_speed(300, 4.65e-26))
    print('Wien peak 5000 K, nm:', wien_peak(5000) * 1e9)
    print('Ising 8x8 T=1:', metropolis_ising(temperature=1.0, steps=3000)['magnetization'])
    print('Ising 8x8 T=3:', metropolis_ising(temperature=3.0, steps=3000)['magnetization'])


if __name__ == '__main__':
    main()
