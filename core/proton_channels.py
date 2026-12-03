"""Proton-channel MVP: one Hv1 record, Nernst potential and driving force.

    python3 core/proton_channels.py
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'proton_channels.yml'
REQUIRED = (
    'id', 'name', 'name_ru', 'family', 'selectivity', 'gating',
    'pore_radius_a', 'barrier_mev', 'conductance_ps', 'ph_out', 'ph_in',
    'voltage_mv',
)
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')
F = 96485.33212
R = 8.314462618
DEFAULT_TEMPERATURE_K = 298.15


class ProtonChannelError(ValueError):
    """A proton-channel record or calculation is invalid."""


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
        if line.strip() == 'channels:':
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
    for position, entry in enumerate(entries):
        label = entry.get('id') or f'channel #{position + 1}'
        for field in REQUIRED:
            if field not in entry or entry[field] is None:
                errors.append(f'{label}: missing {field}')
        if entry.get('id') in seen:
            errors.append(f'{label}: duplicate id')
        seen.add(entry.get('id'))
        for field in ('pore_radius_a', 'barrier_mev', 'conductance_ps'):
            value = entry.get(field)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
                errors.append(f'{label}: {field} must be positive')
        for field in ('ph_out', 'ph_in'):
            value = entry.get(field)
            if not isinstance(value, (int, float)) or not 0 <= value <= 14:
                errors.append(f'{label}: {field} must be 0-14')
        voltage = entry.get('voltage_mv')
        if not isinstance(voltage, (int, float)) or not -300 <= voltage <= 300:
            errors.append(f'{label}: voltage_mv must be -300..300')
    return errors


def thermal_mv(temperature_k: float = DEFAULT_TEMPERATURE_K) -> float:
    return 2.303 * R * temperature_k / F * 1000


def equilibrium_mv(ph_in: float, ph_out: float, temperature_k: float = DEFAULT_TEMPERATURE_K) -> float:
    """Inside-minus-outside equilibrium voltage for H+."""
    return thermal_mv(temperature_k) * (ph_in - ph_out)


def driving_force_mv(
    voltage_mv: float,
    ph_in: float,
    ph_out: float,
    temperature_k: float = DEFAULT_TEMPERATURE_K,
) -> float:
    """Electrochemical driving force inside-out: Δψ - 59.16·ΔpH."""
    return voltage_mv - equilibrium_mv(ph_in, ph_out, temperature_k)


def flux_relative(open_state: bool, driving_mv: float) -> float:
    return abs(driving_mv) if open_state else 0.0


def direction(open_state: bool, driving_mv: float) -> str:
    if not open_state or abs(driving_mv) < 0.5:
        return 'none'
    return 'outward' if driving_mv > 0 else 'inward'


def report(entry: dict, open_state: bool = True) -> dict:
    pmf = driving_force_mv(
        float(entry['voltage_mv']),
        float(entry['ph_in']),
        float(entry['ph_out']),
    )
    return {
        **entry,
        'temperature_k': DEFAULT_TEMPERATURE_K,
        'thermal_mv': thermal_mv(),
        'equilibrium_mv': equilibrium_mv(float(entry['ph_in']), float(entry['ph_out'])),
        'pmf_mv': pmf,
        'energy_kj_mol': pmf * F / 1000,
        'open': open_state,
        'direction': direction(open_state, pmf),
        'flux_relative': round(flux_relative(open_state, pmf), 3),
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
    rows = [report(entry) for entry in entries]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    for row in rows:
        print(
            f"{row['id']:<10} pmf={row['pmf_mv']:+.1f} mV  "
            f"E={row['equilibrium_mv']:+.1f} mV  {row['direction']}"
        )


if __name__ == '__main__':
    main()
