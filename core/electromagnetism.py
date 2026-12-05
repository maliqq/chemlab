"""Electromagnetism and optics reference calculations.

Point-charge/dipole fields, Lorentz force, Faraday induction, series RLC,
two-slit/grid interference, single-slit diffraction, Snell/Brewster and Malus.
SI units, angles in radians internally.

    python3 core/electromagnetism.py
"""

from __future__ import annotations

import argparse
import math

K = 8.9875517923e9
EPS0 = 8.8541878128e-12
C = 299792458.0


class EMError(ValueError):
    """Invalid electromagnetic/optical input."""


def coulomb_field(charge_c: float, radius_m: float) -> float:
    if radius_m <= 0:
        raise EMError('radius must be positive')
    return K * charge_c / (radius_m * radius_m)


def coulomb_force(q1: float, q2: float, radius_m: float) -> float:
    if radius_m <= 0:
        raise EMError('radius must be positive')
    return K * q1 * q2 / (radius_m * radius_m)


def dipole_potential(dipole_c_m: float, theta: float, radius_m: float) -> float:
    if radius_m <= 0:
        raise EMError('radius must be positive')
    return K * dipole_c_m * math.cos(theta) / (radius_m * radius_m)


def lorentz_force(charge: float, electric: tuple[float, float, float],
                  velocity: tuple[float, float, float],
                  magnetic: tuple[float, float, float]) -> tuple[float, float, float]:
    vx, vy, vz = velocity
    bx, by, bz = magnetic
    cross = (vy * bz - vz * by, vz * bx - vx * bz, vx * by - vy * bx)
    return (
        charge * (electric[0] + cross[0]),
        charge * (electric[1] + cross[1]),
        charge * (electric[2] + cross[2]),
    )


def faraday_emf(turns: int, flux_initial_wb: float, flux_final_wb: float,
                dt_s: float) -> float:
    if turns < 0 or dt_s <= 0:
        raise EMError('turns must be non-negative and dt positive')
    return -turns * (flux_final_wb - flux_initial_wb) / dt_s


def motional_emf(field_t: float, length_m: float, speed_m_s: float) -> float:
    if length_m < 0 or speed_m_s < 0:
        raise EMError('length and speed must be non-negative')
    return field_t * length_m * speed_m_s


def rlc_impedance(resistance: float, inductance_h: float, capacitance_f: float,
                  frequency_hz: float) -> complex:
    if resistance < 0 or inductance_h <= 0 or capacitance_f <= 0 or frequency_hz <= 0:
        raise EMError('invalid RLC parameters')
    omega = 2 * math.pi * frequency_hz
    return complex(resistance, omega * inductance_h - 1 / (omega * capacitance_f))


def rlc_current(voltage_rms: float, resistance: float, inductance_h: float,
                capacitance_f: float, frequency_hz: float) -> float:
    if voltage_rms < 0:
        raise EMError('voltage must be non-negative')
    return voltage_rms / abs(rlc_impedance(resistance, inductance_h, capacitance_f, frequency_hz))


def rlc_resonance(inductance_h: float, capacitance_f: float) -> float:
    if inductance_h <= 0 or capacitance_f <= 0:
        raise EMError('L and C must be positive')
    return 1 / (2 * math.pi * math.sqrt(inductance_h * capacitance_f))


def rlc_q(resistance: float, inductance_h: float, capacitance_f: float) -> float:
    if resistance <= 0 or inductance_h <= 0 or capacitance_f <= 0:
        raise EMError('R must be positive and L, C positive')
    return math.sqrt(inductance_h / capacitance_f) / resistance


def double_slit_spacing(wavelength_m: float, distance_m: float, slit_m: float) -> float:
    if wavelength_m <= 0 or distance_m <= 0 or slit_m <= 0:
        raise EMError('invalid double-slit parameters')
    return wavelength_m * distance_m / slit_m


def double_slit_angle(wavelength_m: float, slit_m: float, order: int) -> float:
    if wavelength_m <= 0 or slit_m <= 0 or order == 0:
        raise EMError('invalid double-slit parameters')
    ratio = order * wavelength_m / slit_m
    if abs(ratio) > 1:
        raise EMError('no diffraction maximum for this order')
    return math.asin(ratio)


def single_slit_minimum(wavelength_m: float, width_m: float, order: int) -> float:
    if wavelength_m <= 0 or width_m <= 0 or order <= 0:
        raise EMError('invalid single-slit parameters')
    ratio = order * wavelength_m / width_m
    if ratio > 1:
        raise EMError('minimum is outside the physical range')
    return math.asin(ratio)


def snell_angle(n1: float, n2: float, theta1: float) -> float | None:
    if n1 <= 0 or n2 <= 0:
        raise EMError('refractive indices must be positive')
    ratio = n1 * math.sin(theta1) / n2
    if ratio > 1:
        return None
    return math.asin(ratio)


def critical_angle(n1: float, n2: float) -> float | None:
    if n1 <= 0 or n2 <= 0:
        raise EMError('refractive indices must be positive')
    if n1 <= n2:
        return None
    return math.asin(n2 / n1)


def brewster_angle(n1: float, n2: float) -> float:
    if n1 <= 0 or n2 <= 0:
        raise EMError('refractive indices must be positive')
    return math.atan(n2 / n1)


def malus_intensity(intensity0: float, angle_rad: float) -> float:
    if intensity0 < 0:
        raise EMError('intensity must be non-negative')
    return intensity0 * math.cos(angle_rad) ** 2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('E at 1 m from 1 C:', coulomb_field(1.0, 1.0), 'V/m')
    print('Lorentz F:', lorentz_force(1.0, (0, 0, 0), (1, 0, 0), (0, 1, 0)))
    print('RLC Z at 50 Hz:', rlc_impedance(10, 0.1, 1e-4, 50))
    print('RLC resonance:', rlc_resonance(0.1, 1e-4), 'Hz')
    print('Snell 1.0->1.5 at 30°:', math.degrees(snell_angle(1.0, 1.5, math.radians(30))))
    print('Brewster 1.0->1.5:', math.degrees(brewster_angle(1.0, 1.5)))
    print('Malus 45°:', malus_intensity(1.0, math.radians(45)))


if __name__ == '__main__':
    main()
