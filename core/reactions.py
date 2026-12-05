"""Load, balance and report simple reactions.

A reaction is a molecule-level equation plus an enthalpy change and an optional
catalyst. The equation uses molecule ids from the library:

    2 hydrogen + oxygen -> 2 water

This module validates that every id exists, that the equation balances by atom
count, and that the enthalpy is a number in joules. Optional kinetics fields
(activation energy with/without catalyst, orders, prefactor) feed the
Arrhenius/rate/profile helpers, while entropy plus formation enthalpies feed
ΔG, K_eq, Le Chatelier and the Hess check in `thermochemistry.py`.

    python3 core/reactions.py
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

try:
    from . import composition, farm
    from . import molecules as molecule_library
    from .molecule import MoleculeError, parse
except ImportError:
    import composition
    import farm
    import molecules as molecule_library
    from molecule import MoleculeError, parse

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'reactions.yml'
REQUIRED = ('id', 'name', 'name_ru', 'equation', 'energy_j')
OPTIONAL = ('catalyst', 'note')
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')
TERM_RE = re.compile(r'^(?:(\d+)\s+)?([a-z][a-z0-9_]*)$')
ARROW_RE = re.compile(r'\s*(?:->|→)\s*')


class ReactionError(ValueError):
    """A reaction record or its equation is invalid."""


def _value(text: str):
    text = text.strip()
    if not text:
        return None
    if text.startswith('"') and text.endswith('"'):
        return json.loads(text)
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    if text.startswith('{') or text.startswith('['):
        return json.loads(text)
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
    """Parse the flat `reactions:` list."""
    path = Path(path) if path is not None else DEFAULT_FILE
    entries: list[dict] = []
    current: dict | None = None
    in_reactions = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == 'reactions:':
            in_reactions = True
            continue
        if not in_reactions:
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


def parse_equation(text: str) -> dict[str, list[tuple[str, int]]]:
    """Parse ``2 hydrogen + oxygen -> 2 water`` into input/output terms."""
    parts = ARROW_RE.split(text.strip())
    if len(parts) != 2 or not parts[0] or not parts[1]:
        raise ReactionError(f'expected one "->" in equation {text!r}')
    return {
        'inputs': _parse_side(parts[0]),
        'outputs': _parse_side(parts[1]),
    }


def _parse_side(side: str) -> list[tuple[str, int]]:
    terms: list[tuple[str, int]] = []
    seen: set[str] = set()
    for raw in side.split('+'):
        term = raw.strip()
        if not term:
            raise ReactionError(f'empty term in equation side {side!r}')
        match = TERM_RE.fullmatch(term)
        if not match:
            raise ReactionError(f'invalid term {term!r}; use "2 molecule_id"')
        coefficient = int(match.group(1) or 1)
        if coefficient <= 0:
            raise ReactionError(f'coefficient must be positive in {term!r}')
        molecule_id = match.group(2)
        if molecule_id in seen:
            raise ReactionError(f'molecule {molecule_id!r} repeats within one side')
        seen.add(molecule_id)
        terms.append((molecule_id, coefficient))
    if not terms:
        raise ReactionError(f'empty equation side {side!r}')
    return terms


@lru_cache(maxsize=1)
def molecule_index() -> dict[str, dict]:
    """Return every molecule and medicine record by id."""
    entries = molecule_library.load_all() + farm.load(farm.DEFAULT_FILE)
    index: dict[str, dict] = {}
    for entry in entries:
        molecule_id = entry['id']
        if molecule_id in index:
            raise ReactionError(f'duplicate molecule id {molecule_id!r}')
        index[molecule_id] = entry
    return index


def atom_counts(molecule) -> Counter:
    """Count heavy atoms plus implicit hydrogens."""
    counts: Counter = Counter()
    for atom in molecule.atoms:
        counts[atom.element] += 1
        if atom.hydrogens:
            counts['H'] += atom.hydrogens
    return counts


def _resolve_side(
    terms: list[tuple[str, int]], library: dict[str, dict]
) -> tuple[list[dict], Counter, float]:
    items: list[dict] = []
    counts: Counter = Counter()
    total_mass = 0.0
    for molecule_id, coefficient in terms:
        entry = library.get(molecule_id)
        if entry is None:
            raise ReactionError(f'unknown molecule id {molecule_id!r}')
        try:
            molecule = parse(str(entry['syntax']))
        except MoleculeError as error:
            raise ReactionError(f'{molecule_id}: {error}') from error
        mass = composition.molecular_mass(molecule)
        items.append({
            'molecule': molecule_id,
            'name': entry['name'],
            'name_ru': entry['name_ru'],
            'formula': molecule.formula(),
            'coefficient': coefficient,
            'mass': mass,
            'total_mass': round(mass * coefficient, 6),
        })
        for element, amount in atom_counts(molecule).items():
            counts[element] += amount * coefficient
        total_mass += mass * coefficient
    return items, counts, total_mass


def _format_counts(counts: Counter) -> str:
    if not counts:
        return 'none'
    return ', '.join(f'{element}:{count}' for element, count in sorted(counts.items()))


def _display_side(items: list[dict]) -> str:
    parts = []
    for item in items:
        coefficient = item['coefficient']
        parts.append(
            f'{coefficient if coefficient > 1 else ""}{item["formula"]}'
        )
    return ' + '.join(parts)


def energy_kind(energy_j: float) -> str:
    if energy_j < 0:
        return 'exothermic'
    if energy_j > 0:
        return 'endothermic'
    return 'thermoneutral'


GAS_CONSTANT = 8.31446261815324  # J mol^-1 K^-1


def arrhenius(prefactor: float, activation_energy_j: float, temperature_k: float) -> float:
    """Arrhenius rate constant ``k = A exp(-Ea / RT)``."""
    if prefactor <= 0 or activation_energy_j < 0 or temperature_k <= 0:
        raise ReactionError('prefactor and temperature must be positive; Ea non-negative')
    import math
    return prefactor * math.exp(-activation_energy_j / (GAS_CONSTANT * temperature_k))


def activation_energy_j(entry: dict, catalyzed: bool = False) -> float:
    key = 'catalyzed_activation_energy_kj' if catalyzed else 'activation_energy_kj'
    value = entry.get(key, entry.get('activation_energy_kj'))
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
        raise ReactionError(f'{entry.get("id")}: {key} must be a non-negative number')
    return float(value) * 1000.0


def rate_constant(entry: dict, temperature_k: float, catalyzed: bool = False) -> float:
    prefactor = entry.get('prefactor_per_s', 1.0e13)
    if not isinstance(prefactor, (int, float)) or prefactor <= 0:
        raise ReactionError(f'{entry.get("id")}: prefactor_per_s must be positive')
    return arrhenius(float(prefactor), activation_energy_j(entry, catalyzed), temperature_k)


def reaction_orders(entry: dict) -> dict[str, float]:
    orders = entry.get('orders')
    if isinstance(orders, dict) and orders:
        result = {}
        for key, value in orders.items():
            if not isinstance(value, (int, float)) or value < 0:
                raise ReactionError(f'{entry.get("id")}: order {key} must be non-negative')
            result[str(key)] = float(value)
        return result
    return {
        molecule_id: float(coefficient)
        for molecule_id, coefficient in parse_equation(str(entry['equation']))['inputs']
    }


def rate(entry: dict, concentrations: dict[str, float], temperature_k: float,
         catalyzed: bool = False) -> float:
    k = rate_constant(entry, temperature_k, catalyzed)
    for molecule_id, order in reaction_orders(entry).items():
        concentration = concentrations.get(molecule_id, 0.0)
        if concentration < 0:
            raise ReactionError('concentrations must be non-negative')
        k *= concentration ** order
    return k


def entropy_j_k(entry: dict) -> float:
    value = entry.get('entropy_j_k')
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ReactionError(f'{entry.get("id")}: entropy_j_k must be a number')
    return float(value)


def gibbs_j(entry: dict, temperature_k: float) -> float:
    if temperature_k <= 0:
        raise ReactionError('temperature must be positive')
    energy = entry.get('energy_j')
    if not isinstance(energy, (int, float)) or isinstance(energy, bool):
        raise ReactionError('energy_j must be a number')
    return float(energy) - temperature_k * entropy_j_k(entry)


def equilibrium_constant(entry: dict, temperature_k: float) -> float:
    import math
    exponent = -gibbs_j(entry, temperature_k) / (GAS_CONSTANT * temperature_k)
    if exponent > 700:
        return 1.0e300
    if exponent < -700:
        return 0.0
    return math.exp(exponent)


def delta_n_gas(entry: dict) -> int:
    parsed = parse_equation(str(entry['equation']))
    return sum(coefficient for _, coefficient in parsed['outputs']) - sum(
        coefficient for _, coefficient in parsed['inputs']
    )


def le_chatelier(entry: dict, temperature_k: float) -> dict:
    energy = float(entry['energy_j'])
    delta_n = delta_n_gas(entry)
    if energy < 0:
        temperature_shift = 'нагревание → влево (экзотермическая)'
    elif energy > 0:
        temperature_shift = 'нагревание → вправо (эндотермическая)'
    else:
        temperature_shift = 'температура почти не сдвигает равновесие'
    if delta_n < 0:
        pressure_shift = 'сжатие → вправо (меньше молей газа)'
    elif delta_n > 0:
        pressure_shift = 'сжатие → влево (больше молей газа)'
    else:
        pressure_shift = 'давление не сдвигает равновесие (Δn = 0)'
    return {
        'delta_n_gas': delta_n,
        'temperature': temperature_shift,
        'pressure': pressure_shift,
    }


def thermodynamics(entry: dict, temperature_k: float) -> dict:
    gas = gibbs_j(entry, temperature_k)
    k_eq = equilibrium_constant(entry, temperature_k)
    shift = le_chatelier(entry, temperature_k)
    return {
        'id': entry['id'],
        'temperature_k': temperature_k,
        'delta_h_kj': float(entry['energy_j']) / 1000.0,
        'delta_s_j_k': entropy_j_k(entry),
        'delta_g_kj': gas / 1000.0,
        'equilibrium_constant': k_eq,
        'spontaneous': gas < 0,
        'delta_n_gas': shift['delta_n_gas'],
        'temperature_shift': shift['temperature'],
        'pressure_shift': shift['pressure'],
    }


def hess_check(entry: dict) -> dict:
    try:
        from . import thermochemistry
    except ImportError:
        import thermochemistry
    return thermochemistry.hess_report(entry)


def energy_profile(entry: dict, catalyzed: bool = False) -> dict:
    energy = entry.get('energy_j')
    if not isinstance(energy, (int, float)):
        raise ReactionError('energy_j must be a number')
    ea = activation_energy_j(entry, catalyzed)
    return {
        'reactant_kj': 0.0,
        'transition_kj': ea / 1000.0,
        'product_kj': float(energy) / 1000.0,
        'activation_kj': ea / 1000.0,
        'delta_h_kj': float(energy) / 1000.0,
        'catalyzed': bool(catalyzed),
    }


def analyze(entry: dict, library: dict[str, dict] | None = None) -> dict:
    """Resolve one reaction and return its balanced, display-ready record."""
    library = library if library is not None else molecule_index()
    equation = str(entry.get('equation') or '').strip()
    parsed = parse_equation(equation)
    inputs, input_counts, mass_in = _resolve_side(parsed['inputs'], library)
    outputs, output_counts, mass_out = _resolve_side(parsed['outputs'], library)

    if input_counts != output_counts:
        missing = output_counts - input_counts
        extra = input_counts - output_counts
        raise ReactionError(
            f'unbalanced atoms; missing={_format_counts(missing)} extra={_format_counts(extra)}'
        )
    if abs(mass_in - mass_out) > 1e-3:
        raise ReactionError(f'unbalanced mass: {mass_in:.6f} != {mass_out:.6f}')

    energy = entry.get('energy_j')
    if not isinstance(energy, (int, float)) or isinstance(energy, bool):
        raise ReactionError('energy_j must be a number of joules')
    energy = float(energy)
    catalyst = entry.get('catalyst')
    if catalyst is not None and (not isinstance(catalyst, str) or not catalyst.strip()):
        raise ReactionError('catalyst must be a non-empty string when present')
    note = entry.get('note')
    if note is not None and not isinstance(note, str):
        raise ReactionError('note must be a string when present')

    return {
        'id': entry['id'],
        'name': entry['name'],
        'name_ru': entry['name_ru'],
        'equation': equation,
        'display_equation': f'{_display_side(inputs)} -> {_display_side(outputs)}',
        'inputs': inputs,
        'outputs': outputs,
        'atom_counts': dict(sorted(input_counts.items())),
        'mass_in': round(mass_in, 6),
        'mass_out': round(mass_out, 6),
        'energy_j': energy,
        'energy_kj': round(energy / 1000, 3),
        'energy_kind': energy_kind(energy),
        'energy_per_gram_j': round(energy / mass_in, 3) if mass_in else None,
        'activation_energy_kj': entry.get('activation_energy_kj'),
        'catalyzed_activation_energy_kj': entry.get('catalyzed_activation_energy_kj'),
        'prefactor_per_s': entry.get('prefactor_per_s'),
        'orders': reaction_orders(entry) if entry.get('activation_energy_kj') is not None else {},
        'entropy_j_k': entry.get('entropy_j_k'),
        'water_state': entry.get('water_state', 'gas'),
        'catalyst': catalyst,
        'note': note,
    }


def validate(entries: list[dict], library: dict[str, dict] | None = None) -> list[str]:
    """Return every missing field, unknown molecule or unbalanced equation."""
    errors: list[str] = []
    library = library if library is not None else molecule_index()
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        label = entry.get('id') or f'reaction #{index + 1}'
        missing = [
            field for field in REQUIRED
            if field not in entry or entry[field] is None
        ]
        for field in missing:
            errors.append(f'{label}: missing {field}')
        for field in OPTIONAL:
            if field in entry and entry[field] is None:
                errors.append(f'{label}: {field} is null')
        if entry.get('id') in seen:
            errors.append(f'{label}: duplicate id')
        seen.add(entry.get('id'))
        if missing or not entry.get('equation'):
            continue
        entropy = entry.get('entropy_j_k')
        if entropy is not None and (not isinstance(entropy, (int, float)) or isinstance(entropy, bool)):
            errors.append(f'{label}: entropy_j_k must be a number')
        try:
            analyze(entry, library)
        except ReactionError as error:
            errors.append(f'{label}: {error}')
    return errors


def report(entries: list[dict]) -> list[dict]:
    return [analyze(entry) for entry in entries]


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

    rows = report(entries)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return

    print(f'{len(rows)} reactions, atom-balanced; energy in joules per equation')
    for row in rows:
        catalyst = row['catalyst'] or '—'
        print(
            f"{row['id']:<30} {row['energy_kj']:>9.1f} kJ  "
            f"{row['energy_kind']:<12} {catalyst:<8} {row['display_equation']}"
        )


if __name__ == '__main__':
    main()
