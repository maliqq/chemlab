"""Membrane electrophysiology: Nernst, GHK, Hodgkin–Huxley and the Na/K pump.

Concentrations are millimolar, potentials millivolts, conductances mS/cm² and
currents µA/cm². The HH model is the classic squid-axon set with a leak and a
current-clamp stimulus.

    python3 core/electrophysiology.py
"""

from __future__ import annotations

import argparse
import math

F = 96485.33212
R = 8.314462618
T = 298.15

IONS = {
    'Na': {'z': 1, 'out': 145.0, 'in': 12.0},
    'K': {'z': 1, 'out': 4.0, 'in': 140.0},
    'Ca': {'z': 2, 'out': 2.0, 'in': 1.0e-4},
    'Cl': {'z': -1, 'out': 110.0, 'in': 10.0},
}


class ElectrophysiologyError(ValueError):
    """Invalid ion, permeability or clamp input."""


def thermal_mv(temperature_k: float = T) -> float:
    if temperature_k <= 0:
        raise ElectrophysiologyError('temperature must be positive')
    return 1000.0 * R * temperature_k / F


def nernst_mv(z: int, out_mm: float, in_mm: float,
              temperature_k: float = T) -> float:
    if z == 0 or out_mm <= 0 or in_mm <= 0:
        raise ElectrophysiologyError('z must be non-zero and concentrations positive')
    return thermal_mv(temperature_k) / z * math.log(out_mm / in_mm)


def ion_nernst_mv(name: str, temperature_k: float = T) -> float:
    if name not in IONS:
        raise ElectrophysiologyError(f'unknown ion: {name}')
    ion = IONS[name]
    return nernst_mv(ion['z'], ion['out'], ion['in'], temperature_k)


def ghk_voltage(permeabilities: dict[str, float], ions: dict[str, dict] | None = None,
                temperature_k: float = T) -> float:
    """Goldman–Hodgkin–Katz voltage in mV."""
    ions = ions or IONS
    p = {key: float(permeabilities.get(key, 0.0)) for key in ('Na', 'K', 'Cl', 'Ca')}
    if any(value < 0 for value in p.values()):
        raise ElectrophysiologyError('permeabilities must be non-negative')
    if not any(p.values()):
        raise ElectrophysiologyError('at least one permeability must be positive')
    numerator = (
        p['K'] * ions['K']['out'] + p['Na'] * ions['Na']['out'] +
        p['Cl'] * ions['Cl']['in'] + 4 * p['Ca'] * ions['Ca']['out']
    )
    denominator = (
        p['K'] * ions['K']['in'] + p['Na'] * ions['Na']['in'] +
        p['Cl'] * ions['Cl']['out'] + 4 * p['Ca'] * ions['Ca']['in']
    )
    return thermal_mv(temperature_k) * math.log(numerator / denominator)


def pump_cycle(cycles: float) -> dict:
    if cycles < 0:
        raise ElectrophysiologyError('cycle count must be non-negative')
    return {
        'cycles': cycles,
        'na_out': 3 * cycles,
        'k_in': 2 * cycles,
        'atp': cycles,
        'net_charge_out': cycles,
    }


def pump_current(cycles_per_second: float) -> float:
    """Net outward current in amperes (one positive charge per cycle)."""
    if cycles_per_second < 0:
        raise ElectrophysiologyError('pump rate must be non-negative')
    return cycles_per_second * F


def _alpha_m(v: float) -> float:
    delta = v + 40.0
    return 0.1 * delta / (1 - math.exp(-delta / 10)) if abs(delta) > 1e-6 else 1.0


def _beta_m(v: float) -> float:
    return 4.0 * math.exp(-(v + 65.0) / 18.0)


def _alpha_h(v: float) -> float:
    return 0.07 * math.exp(-(v + 65.0) / 20.0)


def _beta_h(v: float) -> float:
    return 1.0 / (1 + math.exp(-(v + 35.0) / 10.0))


def _alpha_n(v: float) -> float:
    delta = v + 55.0
    return 0.01 * delta / (1 - math.exp(-delta / 10)) if abs(delta) > 1e-6 else 0.1


def _beta_n(v: float) -> float:
    return 0.125 * math.exp(-(v + 65.0) / 80.0)


def simulate_hh(duration_ms: float = 50.0, stimulus_ua_cm2: float = 10.0,
                stimulus_start_ms: float = 10.0, stimulus_duration_ms: float = 1.0,
                dt_ms: float = 0.01) -> dict:
    """Classic Hodgkin–Huxley current-clamp trace and spike summary."""
    if duration_ms <= 0 or dt_ms <= 0 or stimulus_duration_ms < 0:
        raise ElectrophysiologyError('duration and dt must be positive')
    cm, g_na, g_k, g_l = 1.0, 120.0, 36.0, 0.3
    e_na, e_k, e_l = 50.0, -77.0, -54.4

    def derivatives(v, m, h, n, current):
        dm = _alpha_m(v) * (1 - m) - _beta_m(v) * m
        dh = _alpha_h(v) * (1 - h) - _beta_h(v) * h
        dn = _alpha_n(v) * (1 - n) - _beta_n(v) * n
        ionic = g_na * m ** 3 * h * (v - e_na) + g_k * n ** 4 * (v - e_k) + g_l * (v - e_l)
        return (current - ionic) / cm, dm, dh, dn

    v, m, h, n = -65.0, 0.05, 0.6, 0.32
    trace = [(0.0, v)]
    steps = int(round(duration_ms / dt_ms))
    for step in range(1, steps + 1):
        time = step * dt_ms
        current = stimulus_ua_cm2 if stimulus_start_ms <= time < stimulus_start_ms + stimulus_duration_ms else 0.0
        k1 = derivatives(v, m, h, n, current)
        k2 = derivatives(v + 0.5 * dt_ms * k1[0], m + 0.5 * dt_ms * k1[1],
                         h + 0.5 * dt_ms * k1[2], n + 0.5 * dt_ms * k1[3], current)
        k3 = derivatives(v + 0.5 * dt_ms * k2[0], m + 0.5 * dt_ms * k2[1],
                         h + 0.5 * dt_ms * k2[2], n + 0.5 * dt_ms * k2[3], current)
        k4 = derivatives(v + dt_ms * k3[0], m + dt_ms * k3[1],
                         h + dt_ms * k3[2], n + dt_ms * k3[3], current)
        v += dt_ms / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        m += dt_ms / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        h += dt_ms / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        n += dt_ms / 6 * (k1[3] + 2 * k2[3] + 2 * k3[3] + k4[3])
        trace.append((time, v))
    peak = max(value for _, value in trace)
    spikes = sum(
        1 for index in range(1, len(trace))
        if trace[index - 1][1] < 0 <= trace[index][1]
    )
    return {
        'trace': trace,
        'peak_mv': peak,
        'spikes': spikes,
        'resting_mv': trace[-1][1],
        'duration_ms': duration_ms,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    for name in IONS:
        print(f'{name} E = {ion_nernst_mv(name):+.1f} mV')
    print('GHK (K only):', ghk_voltage({'K': 1.0}))
    print('GHK (K:Na:Cl = 1:0.05:0.45):', ghk_voltage({'K': 1, 'Na': 0.05, 'Cl': 0.45}))
    print('pump 1 cycle:', pump_cycle(1))
    print('HH:', {key: value for key, value in simulate_hh().items() if key != 'trace'})


if __name__ == '__main__':
    main()
