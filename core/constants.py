"""Load physical constants and derive the combinations used by the site.

The base values live in `constants.yml`; `c^2`, ``8*pi*G/c^4``, the inverse
fine-structure constant, the critical density, the cosmological constant and
the flat-LCDM age are calculated here and never stored twice.

    python3 core/constants.py
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'constants.yml'
REQUIRED = ('id', 'name', 'name_ru', 'symbol', 'value', 'unit')
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')
MPC_M = 3.0856775814913673e22
YEAR_S = 3.15576e7


class ConstantError(ValueError):
    """A constant record or derived combination is invalid."""


def _value(text: str):
    text = text.strip()
    if not text:
        return None
    if text.startswith('"') and text.endswith('"'):
        return json.loads(text)
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    if text in {'true', 'false'}:
        return text == 'true'
    if text in {'null', '~'}:
        return None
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
        if line.strip() == 'constants:':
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


def index(entries: list[dict] | None = None) -> dict[str, dict]:
    entries = entries if entries is not None else load()
    return {entry['id']: entry for entry in entries}


def value(values: dict[str, dict], key: str) -> float:
    try:
        return float(values[key]['value'])
    except KeyError as error:
        raise ConstantError(f'unknown constant {key!r}') from error


def compute(values: dict[str, dict] | None = None) -> dict:
    values = values if values is not None else index()
    c = value(values, 'c')
    G = value(values, 'G')
    hbar = value(values, 'hbar')
    e = value(values, 'e')
    epsilon0 = value(values, 'epsilon0')
    alpha = value(values, 'alpha')
    kB = value(values, 'k_B')
    h0 = value(values, 'h0_km_s_mpc') * 1000 / MPC_M
    omega_m = value(values, 'omega_m')
    omega_lambda = value(values, 'omega_lambda')
    omega_r = value(values, 'omega_r')
    omega_k = value(values, 'omega_k')
    computed_alpha = e * e / (4 * math.pi * epsilon0 * hbar * c)
    c2 = c * c
    eight_pi_g = 8 * math.pi * G
    rho_c = 3 * h0 * h0 / eight_pi_g
    lambda_si = 3 * omega_lambda * h0 * h0 / c2
    age = _age_gyr(h0, omega_m, omega_lambda, omega_r, omega_k)
    planck_length = math.sqrt(hbar * G / c ** 3)
    planck_time = planck_length / c
    planck_mass = math.sqrt(hbar * c / G)
    planck_energy = planck_mass * c * c
    return {
        'computed_alpha': computed_alpha,
        'inverse_alpha': 1 / computed_alpha,
        'c2': c2,
        'eight_pi_g': eight_pi_g,
        'eight_pi_g_over_c4': eight_pi_g / c2 / c2,
        'h0_si': h0,
        'rho_c': rho_c,
        'lambda_si': lambda_si,
        'lambda_c2': lambda_si * c2,
        'hubble_time_gyr': 1 / h0 / YEAR_S / 1e9,
        'age_gyr': age,
        'planck_length_m': planck_length,
        'planck_time_s': planck_time,
        'planck_mass_kg': planck_mass,
        'planck_energy_j': planck_energy,
        'planck_temperature_k': planck_energy / kB,
        'planck_density_kg_m3': planck_mass / planck_length ** 3,
        'omega_sum': omega_m + omega_lambda + omega_r + omega_k,
        'stored_alpha': alpha,
        'h0_km_s_mpc': value(values, 'h0_km_s_mpc'),
    }


def _age_gyr(h0, omega_m, omega_lambda, omega_r, omega_k) -> float:
    def integrand(a: float) -> float:
        e2 = (
            omega_m * a ** -3
            + omega_r * a ** -4
            + omega_lambda
            + omega_k * a ** -2
        )
        return 1 / (a * math.sqrt(max(e2, 1e-30)))

    steps = 2000
    low, high = 1e-6, 1.0
    step = (high - low) / steps
    total = integrand(low) + integrand(high)
    for index in range(1, steps):
        total += (4 if index % 2 else 2) * integrand(low + index * step)
    return (step / 3) * total / h0 / YEAR_S / 1e9


DERIVED = (
    ('c2', 'Квадрат скорости света', 'c²', 'м²/с²'),
    ('eight_pi_g', 'Гравитационная связь', '8πG', 'м³·кг⁻¹·с⁻²'),
    ('eight_pi_g_over_c4', 'Коэффициент Эйнштейна', '8πG/c⁴', 'м·кг⁻¹·с²'),
    ('inverse_alpha', 'Обратная тонкая структура', '1/α', '1'),
    ('h0_si', 'Постоянная Хаббла', 'H₀', 'с⁻¹'),
    ('rho_c', 'Критическая плотность', 'ρ_c', 'кг/м³'),
    ('lambda_si', 'Космологическая постоянная', 'Λ', 'м⁻²'),
    ('lambda_c2', 'Космологический член', 'Λc²', 'с⁻²'),
    ('hubble_time_gyr', 'Хаббловское время', '1/H₀', 'млрд лет'),
    ('age_gyr', 'Возраст плоской ΛCDM', 't₀', 'млрд лет'),
    ('planck_length_m', 'Планковская длина', 'l_P', 'м'),
    ('planck_time_s', 'Планковское время', 't_P', 'с'),
    ('planck_mass_kg', 'Планковская масса', 'm_P', 'кг'),
    ('planck_energy_j', 'Планковская энергия', 'E_P', 'Дж'),
    ('planck_temperature_k', 'Планковская температура', 'T_P', 'К'),
    ('planck_density_kg_m3', 'Планковская плотность', 'ρ_P', 'кг/м³'),
)


def validate(entries: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for position, entry in enumerate(entries):
        label = entry.get('id') or f'constant #{position + 1}'
        for field in REQUIRED:
            if field not in entry or entry[field] is None:
                errors.append(f'{label}: missing {field}')
        if entry.get('id') in seen:
            errors.append(f'{label}: duplicate id')
        seen.add(entry.get('id'))
        if not isinstance(entry.get('value'), (int, float)) or isinstance(
            entry.get('value'), bool
        ):
            errors.append(f'{label}: value must be numeric')
        if not isinstance(entry.get('unit'), str) or not entry['unit'].strip():
            errors.append(f'{label}: unit must be non-empty')
        for flag in ('exact', 'derived'):
            if flag in entry and not isinstance(entry[flag], bool):
                errors.append(f'{label}: {flag} must be a boolean')
    if not errors:
        values = index(entries)
        try:
            computed = compute(values)
        except (ConstantError, KeyError, ZeroDivisionError) as error:
            return errors + [str(error)]
        if abs(computed['computed_alpha'] - computed['stored_alpha']) > 1e-9:
            errors.append('alpha does not match e, epsilon0, hbar and c')
        if abs(computed['omega_sum'] - 1) > 1e-3:
            errors.append(
                f'Ω_m + Ω_Λ + Ω_r + Ω_k = {computed["omega_sum"]:.6f}, expected 1'
            )
        if computed['rho_c'] <= 0 or computed['lambda_si'] <= 0:
            errors.append('rho_c and Lambda must be positive')
    return errors


def report(entries: list[dict] | None = None) -> dict:
    entries = entries if entries is not None else load()
    values = index(entries)
    return {
        'constants': [
            {**entry, 'value': float(entry['value'])}
            for entry in entries
        ],
        'derived': compute(values),
        'meta': DERIVED,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=DEFAULT_FILE)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()

    entries = load(args.file)
    errors = validate(entries)
    if errors:
        for error in errors:
            print(f'ERROR {error}')
        raise SystemExit(1)
    payload = report(entries)
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    c = payload['derived']
    print(f"{len(entries)} constants")
    print(f"alpha^-1 = {c['inverse_alpha']:.12f}")
    print(f"8*pi*G/c^4 = {c['eight_pi_g_over_c4']:.6e} m kg^-1 s^2")
    print(f"rho_c = {c['rho_c']:.6e} kg/m^3")
    print(f"Lambda = {c['lambda_si']:.6e} m^-2")
    print(f"age = {c['age_gyr']:.3f} Gyr")


if __name__ == '__main__':
    main()
