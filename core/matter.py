"""Gas laws, phase diagrams, spectroscopy references and crystal lattices.

The module is a compact reference layer: ideal and van der Waals gases, a
Clausius–Clapeyron water/CO2 phase diagram, IR/NMR/UV-Vis teaching tables and
the common cubic/HCP/ionic lattices with packing fractions and densities.

    python3 core/matter.py
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass

GAS_R = 8.314462618
NA = 6.02214076e23
PLANCK = 6.62607015e-34
LIGHT = 299792458.0

VDW = {
    'He': (0.00346, 2.38e-5),
    'Ne': (0.0215, 1.71e-5),
    'N2': (0.137, 3.87e-5),
    'O2': (0.138, 3.18e-5),
    'CO2': (0.364, 4.27e-5),
    'H2O': (0.553, 3.05e-5),
}

IR_BANDS = (
    ('O-H (спирт)', 3200, 3600, 'широкая'),
    ('N-H', 3300, 3500, 'средняя'),
    ('C-H (sp3)', 2850, 2960, 'узкая'),
    ('C=O', 1680, 1750, 'сильная'),
    ('C=C', 1620, 1680, 'средняя'),
    ('C≡C', 2100, 2260, 'слабая'),
    ('C-O', 1000, 1300, 'сильная'),
    ('C≡N', 2210, 2260, 'средняя'),
)

NMR_SHIFTS = (
    ('TMS', 0.0, 0.0, 'эталон'),
    ('CH3', 0.9, 1.5, 'алкил'),
    ('CH2', 1.2, 1.8, 'алкил'),
    ('O-CH3', 3.3, 3.9, 'простой эфир'),
    ('Ar-H', 6.5, 8.5, 'ароматика'),
    ('CHO', 9.0, 10.5, 'альдегид'),
    ('COOH', 10.0, 13.0, 'карбоновая кислота'),
)

UV_CHROMOPHORES = (
    ('C=C', 170, 1.0e4, 'π→π*'),
    ('C=O', 280, 15.0, 'n→π*'),
    ('бензол', 255, 200.0, 'π→π*'),
    ('NO2', 270, 10.0, 'n→π*'),
    ('хлорофилл a', 430, 1.0e5, 'π→π*'),
)


class MatterError(ValueError):
    """Invalid gas, phase or lattice input."""


def ideal_pressure(moles: float, temperature_k: float, volume_m3: float) -> float:
    if moles < 0 or temperature_k <= 0 or volume_m3 <= 0:
        raise MatterError('moles non-negative; T and V positive')
    return moles * GAS_R * temperature_k / volume_m3


def ideal_volume(moles: float, temperature_k: float, pressure_pa: float) -> float:
    if moles < 0 or temperature_k <= 0 or pressure_pa <= 0:
        raise MatterError('moles non-negative; T and p positive')
    return moles * GAS_R * temperature_k / pressure_pa


def van_der_waals_pressure(moles: float, temperature_k: float, volume_m3: float,
                           a: float, b: float) -> float:
    if moles < 0 or temperature_k <= 0 or volume_m3 <= moles * b:
        raise MatterError('V must be larger than n·b')
    return moles * GAS_R * temperature_k / (volume_m3 - moles * b) - a * moles ** 2 / volume_m3 ** 2


def vdw_pressure(gas: str, moles: float, temperature_k: float, volume_m3: float) -> float:
    if gas not in VDW:
        raise MatterError(f'unknown van der Waals gas: {gas}')
    a, b = VDW[gas]
    return van_der_waals_pressure(moles, temperature_k, volume_m3, a, b)


def compressibility(pressure_pa: float, volume_m3: float, moles: float, temperature_k: float) -> float:
    if moles <= 0 or temperature_k <= 0:
        raise MatterError('moles and T must be positive')
    return pressure_pa * volume_m3 / (moles * GAS_R * temperature_k)


def beer_lambert(epsilon: float, concentration_m: float, path_m: float) -> float:
    if epsilon < 0 or concentration_m < 0 or path_m < 0:
        raise MatterError('epsilon, concentration and path must be non-negative')
    return epsilon * concentration_m * path_m


def transmittance(absorbance: float) -> float:
    return 10.0 ** (-absorbance)


def wavelength_to_energy_ev(wavelength_nm: float) -> float:
    if wavelength_nm <= 0:
        raise MatterError('wavelength must be positive')
    return 1239.841984 / wavelength_nm


def wavenumber_to_wavelength_um(wavenumber_cm: float) -> float:
    if wavenumber_cm <= 0:
        raise MatterError('wavenumber must be positive')
    return 1.0e4 / wavenumber_cm


@dataclass(frozen=True)
class PhaseDiagram:
    id: str
    triple_t: float
    triple_p: float
    critical_t: float
    critical_p: float
    enthalpy_vap: float
    enthalpy_sub: float
    vapor_t: float | None = None
    vapor_p: float | None = None


WATER = PhaseDiagram('water', 273.16, 611.657, 647.096, 22.064e6, 40650.0, 51000.0,
                     373.15, 101325.0)
CO2 = PhaseDiagram('co2', 216.6, 518000.0, 304.13, 7.377e6, 15400.0, 25300.0)
PHASE_DIAGRAMS = {'water': WATER, 'co2': CO2}


def vapor_pressure(diagram: PhaseDiagram, temperature_k: float) -> float:
    """Clausius–Clapeyron pressure anchored at the normal boiling/triple point."""
    if temperature_k <= 0:
        raise MatterError('temperature must be positive')
    reference_t = diagram.vapor_t if diagram.vapor_t is not None else diagram.triple_t
    reference_p = diagram.vapor_p if diagram.vapor_p is not None else diagram.triple_p
    return reference_p * math.exp(
        diagram.enthalpy_vap / GAS_R * (1 / reference_t - 1 / temperature_k)
    )


def phase_at(diagram: PhaseDiagram, temperature_k: float, pressure_pa: float) -> str:
    if pressure_pa <= 0 or temperature_k <= 0:
        raise MatterError('temperature and pressure must be positive')
    if temperature_k >= diagram.critical_t:
        if pressure_pa >= diagram.critical_p:
            return 'supercritical'
        return 'gas'
    if temperature_k < diagram.triple_t:
        p_sub = diagram.triple_p * math.exp(
            diagram.enthalpy_sub / GAS_R * (1 / diagram.triple_t - 1 / temperature_k)
        )
        return 'solid' if pressure_pa >= p_sub else 'gas'
    return 'liquid' if pressure_pa >= vapor_pressure(diagram, temperature_k) else 'gas'


LATTICES = {
    'sc': {'name': 'простая кубическая', 'atoms': 1, 'packing': math.pi / 6, 'coordination': 6, 'example': 'Po'},
    'bcc': {'name': 'ОЦК', 'atoms': 2, 'packing': math.pi * math.sqrt(3) / 8, 'coordination': 8, 'example': 'Fe'},
    'fcc': {'name': 'ГЦК', 'atoms': 4, 'packing': math.pi / (3 * math.sqrt(2)), 'coordination': 12, 'example': 'Cu'},
    'hcp': {'name': 'ГПУ', 'atoms': 6, 'packing': math.pi / (3 * math.sqrt(2)), 'coordination': 12, 'example': 'Mg'},
    'diamond': {'name': 'алмаз', 'atoms': 8, 'packing': math.pi * math.sqrt(3) / 16, 'coordination': 4, 'example': 'C'},
    'nacl': {'name': 'NaCl', 'atoms': 4, 'packing': 0.667, 'coordination': 6, 'example': 'NaCl'},
}


def cubic_density(atoms_per_cell: int, molar_mass_g_mol: float, a_m: float) -> float:
    """Density in g/cm³ for a cubic cell."""
    if atoms_per_cell < 1 or molar_mass_g_mol <= 0 or a_m <= 0:
        raise MatterError('invalid lattice parameters')
    return atoms_per_cell * molar_mass_g_mol / (NA * a_m ** 3) / 1.0e6


def nearest_neighbor(lattice: str, a_m: float) -> float:
    if lattice not in {'sc', 'bcc', 'fcc', 'diamond', 'nacl'}:
        raise MatterError(f'nearest-neighbour distance is not defined for {lattice}')
    if a_m <= 0:
        raise MatterError('a must be positive')
    factor = {'sc': 1.0, 'bcc': math.sqrt(3) / 2, 'fcc': 1 / math.sqrt(2),
              'diamond': math.sqrt(3) / 4, 'nacl': 0.5}[lattice]
    return factor * a_m


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(f"1 mol ideal gas at 273.15 K, 22.414 L: {ideal_pressure(1, 273.15, 0.022414):.1f} Pa")
    print(f"CO2 vdW at 1 mol, 300 K, 24.5 L: {vdw_pressure('CO2', 1, 300, 0.0245):.0f} Pa")
    for temperature in (250, 298, 373, 650):
        print(f"water {temperature} K at 1 atm: {phase_at(WATER, temperature, 101325)}")
    print(f"Fe BCC density: {cubic_density(2, 55.845, 2.866e-10):.2f} g/cm3")
    print(f"AgCl-like band at 300 nm: {wavelength_to_energy_ev(300):.2f} eV")


if __name__ == '__main__':
    main()
