"""p-n junction layer: materials, depletion width, barrier and I-V.

    python3 core/semiconductors.py

Standard-library only. Carrier densities in cm^-3 on input, metres
internally, SI on the way out.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'semiconductors.yml'
REQUIRED = (
    'id', 'name', 'name_ru', 'symbol', 'eg_ev', 'eps_r',
    'ni_300_cm3', 'mu_n_cm2', 'mu_p_cm2',
)

Q = 1.602176634e-19          # C
K_B = 8.617333262e-5         # eV/K
EPS0 = 8.8541878128e-12      # F/m
CM3 = 1e6                    # cm^-3 -> m^-3
T_REF = 300.0

# Teaching examples for the band-gap classification. Metals are shown with
# E_g = 0: the conduction and valence bands overlap instead of leaving a gap.
BAND_EXAMPLES = (
    {'symbol': 'Cu', 'name_ru': 'Медь', 'eg_ev': 0.0,
     'note_ru': 'металл: зоны перекрываются, носители есть при любой T'},
    {'symbol': 'Si', 'name_ru': 'Кремний', 'eg_ev': 1.12,
     'note_ru': 'полупроводник: 1.1 эВ, проводимость управляется легированием'},
    {'symbol': 'GaAs', 'name_ru': 'Арсенид галлия', 'eg_ev': 1.42,
     'note_ru': 'прямая зона: светодиоды и лазеры'},
    {'symbol': 'C', 'name_ru': 'Алмаз', 'eg_ev': 5.47,
     'note_ru': 'изолятор: широкая зона, тепловых носителей почти нет'},
    {'symbol': 'SiO₂', 'name_ru': 'Диоксид кремния', 'eg_ev': 9.0,
     'note_ru': 'изолятор: используется как затворный диэлектрик'},
)

# Critical temperatures of representative superconductors (K).
SUPERCONDUCTORS = (
    {'id': 'al', 'symbol': 'Al', 'name_ru': 'Алюминий', 'tc_k': 1.20},
    {'id': 'nb', 'symbol': 'Nb', 'name_ru': 'Ниобий', 'tc_k': 9.26},
    {'id': 'mgb2', 'symbol': 'MgB₂', 'name_ru': 'Диборид магния', 'tc_k': 39.0},
    {'id': 'ybco', 'symbol': 'YBCO', 'name_ru': 'YBCO (ВТСП)', 'tc_k': 92.0},
)

ITEM_RE = re.compile(r'^\s*-\s+([a-z0-9_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z0-9_]+):\s*(.*)$')


class SemiconductorError(ValueError):
    """A material record or junction calculation is invalid."""


def _value(text: str):
    text = text.strip()
    if not text:
        return None
    if text.startswith('"') and text.endswith('"'):
        return json.loads(text)
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


def load(path: Path | None = None) -> list[dict]:
    path = Path(path) if path is not None else DEFAULT_FILE
    entries: list[dict] = []
    current: dict | None = None
    inside = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == 'materials:':
            inside = True
            continue
        if not inside:
            continue
        match = ITEM_RE.match(line)
        if match:
            if current is not None:
                entries.append(current)
            current = {match.group(1): _value(match.group(2))}
            continue
        match = FIELD_RE.match(line)
        if match and current is not None:
            current[match.group(1)] = _value(match.group(2))
    if current is not None:
        entries.append(current)
    return entries


def validate(entries: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        where = entry.get('id', f'#{index}')
        for key in REQUIRED:
            if entry.get(key) in (None, ''):
                errors.append(f'{where}: missing {key}')
        if entry.get('id') in seen:
            errors.append(f'{where}: duplicate id')
        seen.add(entry.get('id'))
        for key in ('eg_ev', 'eps_r', 'ni_300_cm3', 'mu_n_cm2', 'mu_p_cm2'):
            value = entry.get(key)
            if value is None:
                continue
            if not isinstance(value, (int, float)) or value <= 0:
                errors.append(f'{where}: {key} must be positive')
        if isinstance(entry.get('eps_r'), (int, float)) and entry['eps_r'] < 1:
            errors.append(f'{where}: eps_r must be >= 1')
    if not entries:
        errors.append('no materials')
    return errors


def intrinsic_density(entry: dict, temperature_k: float = T_REF) -> float:
    """Intrinsic carrier density in cm^-3, scaled from the 300 K value."""
    if temperature_k <= 0:
        raise SemiconductorError('temperature must be positive')
    ni_ref = float(entry['ni_300_cm3'])
    ratio = temperature_k / T_REF
    # n_i ~ T^(3/2) exp(-E_g / 2kT); anchor at the tabulated 300 K value.
    exponent = float(entry['eg_ev']) / (2 * K_B) * (1 / T_REF - 1 / temperature_k)
    return ni_ref * ratio ** 1.5 * math.exp(exponent)


def thermal_voltage(temperature_k: float = T_REF) -> float:
    return K_B * temperature_k


def built_in_potential(entry: dict, na_cm3: float, nd_cm3: float,
                       temperature_k: float = T_REF) -> float:
    """Contact potential V_bi in volts."""
    if na_cm3 <= 0 or nd_cm3 <= 0:
        raise SemiconductorError('doping must be positive')
    ni = intrinsic_density(entry, temperature_k)
    ratio = na_cm3 * nd_cm3 / ni ** 2
    if ratio <= 1:
        # Heavily doped / hot: the junction degenerates, clamp at zero.
        return 0.0
    return thermal_voltage(temperature_k) * math.log(ratio)


def depletion_width(entry: dict, na_cm3: float, nd_cm3: float,
                    bias_v: float = 0.0, temperature_k: float = T_REF) -> float:
    """Total depletion width in metres for a bias (forward positive)."""
    v_bi = built_in_potential(entry, na_cm3, nd_cm3, temperature_k)
    v = v_bi - bias_v
    if v <= 0:
        return 0.0
    eps = float(entry['eps_r']) * EPS0
    na, nd = na_cm3 * CM3, nd_cm3 * CM3
    return math.sqrt(2 * eps * v / Q * (1 / na + 1 / nd))


def depletion_sides(entry: dict, na_cm3: float, nd_cm3: float,
                    bias_v: float = 0.0, temperature_k: float = T_REF) -> tuple[float, float]:
    """(width on p side, width on n side) in metres."""
    width = depletion_width(entry, na_cm3, nd_cm3, bias_v, temperature_k)
    na, nd = na_cm3, nd_cm3
    return width * nd / (na + nd), width * na / (na + nd)


def junction_capacitance(entry: dict, na_cm3: float, nd_cm3: float,
                         bias_v: float = 0.0, temperature_k: float = T_REF) -> float:
    """Areal capacitance C/A in F/m^2 (reverse bias only)."""
    width = depletion_width(entry, na_cm3, nd_cm3, bias_v, temperature_k)
    if width <= 0:
        return 0.0
    return float(entry['eps_r']) * EPS0 / width


def max_field(entry: dict, na_cm3: float, nd_cm3: float,
              bias_v: float = 0.0, temperature_k: float = T_REF) -> float:
    """Peak electric field at the metallurgical junction, V/m."""
    width = depletion_width(entry, na_cm3, nd_cm3, bias_v, temperature_k)
    if width <= 0:
        return 0.0
    v_bi = built_in_potential(entry, na_cm3, nd_cm3, temperature_k)
    return 2 * (v_bi - bias_v) / width


def shockley(bias_v: float, temperature_k: float = T_REF, ideality: float = 1.0) -> float:
    """I/I_s, forward positive."""
    if ideality <= 0:
        raise SemiconductorError('ideality must be positive')
    return math.expm1(bias_v / (ideality * thermal_voltage(temperature_k)))


def saturation_scale(entry: dict, na_cm3: float, nd_cm3: float,
                     temperature_k: float = T_REF) -> float:
    """Relative I_s: n_i^2 (1/N_A + 1/N_D), normalised at 300 K defaults."""
    ni = intrinsic_density(entry, temperature_k)
    ni_ref = intrinsic_density(entry, T_REF)
    rel = (ni / ni_ref) ** 2 * (1 / na_cm3 + 1 / nd_cm3) / (2 / 1e16)
    return rel


def current(entry: dict, na_cm3: float, nd_cm3: float,
            bias_v: float, temperature_k: float = T_REF) -> float:
    """I/I_s,ref — comparable across materials at the same bias."""
    return saturation_scale(entry, na_cm3, nd_cm3, temperature_k) * shockley(
        bias_v, temperature_k)


def report(entry: dict, na_cm3: float = 1e16, nd_cm3: float = 1e16,
           bias_v: float = 0.0, temperature_k: float = T_REF) -> dict:
    v_bi = built_in_potential(entry, na_cm3, nd_cm3, temperature_k)
    width = depletion_width(entry, na_cm3, nd_cm3, bias_v, temperature_k)
    return {
        'id': entry['id'],
        'name': entry['name'],
        'name_ru': entry['name_ru'],
        'symbol': entry['symbol'],
        'eg_ev': float(entry['eg_ev']),
        'eps_r': float(entry['eps_r']),
        'ni_300_cm3': float(entry['ni_300_cm3']),
        'ni_cm3': intrinsic_density(entry, temperature_k),
        'mu_n_cm2': float(entry['mu_n_cm2']),
        'mu_p_cm2': float(entry['mu_p_cm2']),
        'v_bi': v_bi,
        'barrier_v': v_bi - bias_v,
        'width_um': width * 1e6,
        'cap_nf_cm2': junction_capacitance(entry, na_cm3, nd_cm3, bias_v, temperature_k) * 1e5,
        'field_mv_m': max_field(entry, na_cm3, nd_cm3, bias_v, temperature_k) / 1e6,
        'i_rel': current(entry, na_cm3, nd_cm3, bias_v, temperature_k),
    }


def classify_gap(eg_ev: float) -> str:
    """Classify a solid by its band gap: metal, semiconductor or insulator.

    The 3 eV cut-off is a teaching convention; real devices also depend on
    doping, temperature and the density of states.
    """
    if eg_ev < 0:
        raise SemiconductorError('band gap must be non-negative')
    if eg_ev <= 0.05:
        return 'metal'
    if eg_ev < 3.0:
        return 'semiconductor'
    return 'insulator'


def fermi_dirac(energy_ev: float, fermi_ev: float, temperature_k: float = T_REF) -> float:
    """Occupation probability f(E) = 1 / (1 + exp((E - E_F) / kT))."""
    if temperature_k <= 0:
        raise SemiconductorError('temperature must be positive')
    x = (energy_ev - fermi_ev) / (K_B * temperature_k)
    if x > 700:
        return 0.0
    if x < -700:
        return 1.0
    return 1 / (1 + math.exp(x))


def fermi_offset(carrier_cm3: float, ni_cm3: float, temperature_k: float = T_REF,
                 kind: str = 'n') -> float:
    """E_F - E_i in eV for a non-degenerate doped semiconductor.

    n-type: kT ln(n / n_i); p-type: -kT ln(p / n_i).
    """
    if carrier_cm3 <= 0 or ni_cm3 <= 0 or temperature_k <= 0:
        raise SemiconductorError('carrier density, n_i and temperature must be positive')
    if kind not in ('n', 'p'):
        raise SemiconductorError("kind must be 'n' or 'p'")
    offset = K_B * temperature_k * math.log(carrier_cm3 / ni_cm3)
    return offset if kind == 'n' else -offset


def bcs_gap_ev(tc_k: float) -> float:
    """Zero-temperature BCS gap Delta(0) = 1.764 k_B Tc, in eV."""
    if tc_k <= 0:
        raise SemiconductorError('Tc must be positive')
    return 1.764 * K_B * tc_k


def bcs_gap_at(tc_k: float, temperature_k: float) -> float:
    """Approximate Delta(T) in eV (two-fluid interpolation, zero above Tc)."""
    if tc_k <= 0 or temperature_k < 0:
        raise SemiconductorError('Tc must be positive and T non-negative')
    if temperature_k >= tc_k:
        return 0.0
    if temperature_k == 0:
        return bcs_gap_ev(tc_k)
    return bcs_gap_ev(tc_k) * math.tanh(1.74 * math.sqrt(tc_k / temperature_k - 1))


def critical_field_ratio(temperature_k: float, tc_k: float) -> float:
    """B_c(T) / B_c(0) = 1 - (T/Tc)^2 below Tc, zero above."""
    if tc_k <= 0 or temperature_k < 0:
        raise SemiconductorError('Tc must be positive and T non-negative')
    if temperature_k >= tc_k:
        return 0.0
    return 1 - (temperature_k / tc_k) ** 2


def superconductor(identifier: str) -> dict:
    for entry in SUPERCONDUCTORS:
        if entry['id'] == identifier:
            return entry
    raise KeyError(identifier)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=DEFAULT_FILE)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    entries = load(args.file)
    errors = validate(entries)
    if errors:
        raise SystemExit('invalid materials:\n' + '\n'.join(errors))
    rows = [report(entry) for entry in entries]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    print(f"{'material':6s} {'Eg,eV':>6s} {'Vbi,V':>7s} {'W,um':>7s} "
          f"{'Cj,nF/cm2':>10s} {'Emax,MV/m':>10s}")
    for row in rows:
        print(f"{row['symbol']:6s} {row['eg_ev']:6.2f} {row['v_bi']:7.3f} "
              f"{row['width_um']:7.3f} {row['cap_nf_cm2']:10.1f} "
              f"{row['field_mv_m']:10.2f}")


if __name__ == '__main__':
    main()
