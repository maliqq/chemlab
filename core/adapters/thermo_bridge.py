"""Cantera bridge for reactions: standard enthalpy of reaction from GRI 3.0.

The bridge reads the canonical ``primary`` block only. It never changes the
source DSL or the stdlib parser. Cantera is optional and imported lazily, so
``import core.adapters.thermo_bridge`` works on a plain Python install.

For every reaction term the formula is matched against the composition of a
species in Cantera's built-in ``gri30.yaml`` mechanism.  When every term maps
to exactly one species, the standard enthalpy of reaction at 298.15 K is
computed from the species enthalpies:

    Delta_r H = sum(nu_i * h_i(298.15 K))     [J/mol of the equation as written]

The value is compared with the rounded ``primary.energy_j`` from the site.  The
site values use liquid water for combustion energies while GRI 3.0 only has
gas-phase water, so a documented tolerance of 20 % *or* 100 kJ/mol is used;
water electrolysis is the largest phase-related gap at about 15.4 %.  Reactions
with a species outside the mechanism, an ambiguous formula or no ``energy_j``
are skipped instead of failing.

    python3 core/adapters/thermo_bridge.py --ir core/ir-dist/all.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

# Running this file directly puts ``core/adapters`` on sys.path; ``ir`` lives
# one level up. Keep the import working both as a package and as a CLI.
CORE_ROOT = Path(__file__).resolve().parents[1]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

try:
    from .. import ir
except ImportError:  # running with ``cd core``
    import ir

try:
    from . import AdapterUnavailable
except ImportError:
    class AdapterUnavailable(RuntimeError):
        """The optional scientific library behind an adapter is not installed."""


NAME = 'cantera'
DOMAIN = 'reaction'
MECHANISM = 'gri30.yaml'
TEMPERATURE_K = 298.15
# Site values are rounded and often use liquid water; GRI 3.0 is gas phase.
RELATIVE_TOLERANCE = 0.20
ABSOLUTE_TOLERANCE_J = 100_000.0

_FORMULA_RE = re.compile(r'([A-Z][a-z]?)(\d*)')


class BridgeError(ValueError):
    """The primary reaction cannot be processed by the Cantera bridge."""


class FormulaError(ValueError):
    """A formula cannot be split into element counts."""


def _load():
    try:
        import cantera as ct
    except ImportError as error:
        raise AdapterUnavailable(
            "Cantera is not installed; install the optional sci extra, e.g. "
            "python3 -m pip install cantera"
        ) from error
    return ct


@lru_cache(maxsize=1)
def _solution():
    ct = _load()
    try:
        return ct.Solution(MECHANISM)
    except Exception as error:  # missing data files, broken mechanism, ...
        raise AdapterUnavailable(
            f'Cantera mechanism {MECHANISM!r} could not be loaded: {error}'
        ) from error


def available() -> bool:
    try:
        _solution()
    except AdapterUnavailable:
        return False
    return True


def _formula_counts(formula: str) -> dict[str, int]:
    """Split a plain molecular formula such as ``C2H6O`` into atom counts."""
    text = ''.join(str(formula).split())
    if not text:
        raise FormulaError('formula is empty')
    counts: dict[str, int] = {}
    position = 0
    for match in _FORMULA_RE.finditer(text):
        if match.start() != position:
            raise FormulaError(f'formula {formula!r} is not a plain molecular formula')
        element, number = match.group(1), match.group(2)
        counts[element] = counts.get(element, 0) + (int(number) if number else 1)
        position = match.end()
    if position != len(text):
        raise FormulaError(f'formula {formula!r} is not a plain molecular formula')
    return counts


@lru_cache(maxsize=1)
def _species_index() -> dict[tuple[tuple[str, int], ...], tuple[str, ...]]:
    """Map a composition key to the species names Cantera knows for it."""
    solution = _solution()
    index: dict[tuple[tuple[str, int], ...], list[str]] = {}
    for species in solution.species():
        key = tuple(sorted(
            (str(element), int(round(count)))
            for element, count in species.composition.items()
        ))
        index.setdefault(key, []).append(species.name)
    return {key: tuple(names) for key, names in index.items()}


def _lookup(formula: str, index) -> tuple[str | None, str | None]:
    """Return ``(cantera_name, reason)`` for one reaction formula."""
    try:
        counts = _formula_counts(formula)
    except FormulaError as error:
        return None, str(error)
    names = index.get(tuple(sorted(counts.items())), ())
    if not names:
        return None, f'{formula!r} is not a species in {MECHANISM}'
    if len(names) > 1:
        return None, (
            f'{formula!r} matches several species in {MECHANISM}: '
            + ', '.join(names)
        )
    return names[0], None


def _reaction_terms(primary: dict, index) -> tuple[list | None, str | None, dict]:
    """Return stoichiometric terms, a skip reason and the formula mapping."""
    terms: list[tuple[str, int]] = []
    mapping: dict[str, str] = {}
    for side, sign in (('inputs', -1), ('outputs', 1)):
        entries = primary.get(side)
        if not isinstance(entries, list) or not entries:
            raise BridgeError(f'reaction has no {side} terms')
        for entry in entries:
            if not isinstance(entry, dict):
                raise BridgeError(f'reaction {side} term is not an object')
            coefficient = entry.get('coefficient')
            if (
                isinstance(coefficient, bool)
                or not isinstance(coefficient, int)
                or coefficient < 1
            ):
                raise BridgeError(f'reaction {side} has an invalid coefficient')
            formula = str(entry.get('formula') or '')
            name, reason = _lookup(formula, index)
            if reason is not None:
                return None, reason, {}
            mapping[formula] = name
            terms.append((name, sign * coefficient))
    return terms, None, mapping


def _delta_h(terms: list[tuple[str, int]], solution) -> float:
    """Standard enthalpy of reaction at 298.15 K in J/mol of the equation."""
    total = 0.0
    for name, coefficient in terms:
        # Cantera reports species enthalpies in J/kmol.
        total += coefficient * float(solution.species(name).thermo.h(TEMPERATURE_K))
    return round(total / 1000.0, 3)


def _adapter_label() -> str:
    ct = _load()
    return f'cantera@{getattr(ct, "__version__", "unknown")}'


def enrich(document: dict) -> dict:
    """Return the ``enriched`` block for one reaction document.

    Unsupported reactions and reactions without ``energy_j`` return a block
    containing a ``skipped`` reason instead of raising.
    """
    if document.get('domain') != DOMAIN:
        raise BridgeError(f'expected a {DOMAIN} document')
    primary = document.get('primary')
    if not isinstance(primary, dict):
        raise BridgeError('document has no primary block')

    adapter = _adapter_label()
    energy = primary.get('energy_j')
    base = {
        'adapter': adapter,
        'mechanism': MECHANISM,
        'temperature_k': TEMPERATURE_K,
    }
    if isinstance(energy, bool) or not isinstance(energy, (int, float)):
        return {**base, 'skipped': 'primary has no numeric energy_j'}

    solution = _solution()
    index = _species_index()
    terms, reason, mapping = _reaction_terms(primary, index)
    if reason is not None:
        return {**base, 'skipped': reason}

    delta_h = _delta_h(terms, solution)
    relative = (delta_h - float(energy)) / max(abs(float(energy)), 1.0)
    return {
        **base,
        'delta_h_j_mol': delta_h,
        'delta_h_kj_mol': round(delta_h / 1000.0, 3),
        'relative_difference': round(relative, 6),
        'species_map': mapping,
    }


def verify(primary: dict, enriched: dict) -> list[str]:
    """Compare enriched Delta_r H with the rounded primary reaction energy."""
    if not isinstance(enriched, dict):
        return ['enriched block is not an object']
    if enriched.get('skipped'):
        return []

    delta_h = enriched.get('delta_h_j_mol')
    if isinstance(delta_h, bool) or not isinstance(delta_h, (int, float)):
        return ['enriched delta_h_j_mol is missing']

    errors = []
    mapping = enriched.get('species_map')
    if not isinstance(mapping, dict) or not mapping:
        errors.append('enriched species_map is missing')

    energy = primary.get('energy_j')
    if isinstance(energy, bool) or not isinstance(energy, (int, float)):
        return errors

    difference = float(delta_h) - float(energy)
    relative = abs(difference) / max(abs(float(energy)), 1.0)
    if (
        relative > RELATIVE_TOLERANCE
        and abs(difference) > ABSOLUTE_TOLERANCE_J
    ):
        errors.append(
            'delta_H differs from primary energy_j by '
            f'{difference:.1f} J/mol ({relative:.2%}); tolerance is '
            f'{RELATIVE_TOLERANCE:.0%} or {ABSOLUTE_TOLERANCE_J:.0f} J/mol'
        )

    if (delta_h < -1.0 and energy > 1.0) or (delta_h > 1.0 and energy < -1.0):
        errors.append(
            f'delta_H sign differs from primary energy: '
            f'{delta_h:.1f} J/mol vs {energy:.1f} J'
        )

    kind = 'exothermic' if delta_h < 0 else 'endothermic'
    declared = primary.get('energy_kind')
    if declared in {'exothermic', 'endothermic'} and declared != kind:
        errors.append(
            f'energy_kind differs: primary {declared}, Cantera {kind}'
        )
    return errors


def check_ir(document: dict) -> list[str]:
    """Non-invasive structural check; does not modify the document."""
    if document.get('domain') != DOMAIN:
        return [f'Cantera bridge only handles {DOMAIN} documents']
    primary = document.get('primary')
    if not isinstance(primary, dict):
        return ['document has no primary block']
    try:
        computed = enrich(document)
    except BridgeError as error:
        return [str(error)]
    if computed.get('skipped'):
        return []
    errors = verify(primary, computed)
    existing = document.get('enriched') or {}
    if existing:
        errors.extend(verify(primary, existing))
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ir', type=Path, default=Path('core/ir-dist/all.json'))
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    payload = json.loads(args.ir.read_text(encoding='utf-8'))
    documents = [
        document
        for document in payload.get('documents', [])
        if document.get('domain') == DOMAIN
    ]
    failures = []
    skipped = []
    enriched_count = 0
    for document in documents:
        try:
            enriched = enrich(document)
        except BridgeError as error:
            failures.append((document['id'], str(error)))
            continue
        if enriched.get('skipped'):
            skipped.append((document['id'], enriched['skipped']))
            continue
        errors = verify(document['primary'], enriched)
        if errors:
            failures.append((document['id'], '; '.join(errors)))
        else:
            enriched_count += 1
    if args.json:
        print(json.dumps(
            {
                'checked': len(documents),
                'enriched': enriched_count,
                'skipped': skipped,
                'failures': failures,
            },
            ensure_ascii=False,
            indent=2,
        ))
    else:
        print(
            f'{len(documents)} reactions, {enriched_count} enriched, '
            f'{len(skipped)} skipped, {len(failures)} failures'
        )
        for identifier, reason in skipped:
            print(f'  skipped {identifier}: {reason}')
        for identifier, error in failures:
            print(f'  {identifier}: {error}')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
