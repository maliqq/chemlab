"""Astropy bridge for physical constants: SI values and CODATA cross-checks.

The bridge reads the canonical ``primary`` block of ``constant`` documents. It
never changes the source DSL, ``constants.py`` or the stdlib exporter. Astropy
is optional and imported lazily, so ``import core.adapters.astropy_bridge``
works on a plain Python install.

Only constants with a direct Astropy analogue are compared. Cosmological
parameters and scheme-dependent QCD scales have no single Astropy value, so
they are reported as skipped instead of failing the run.

    python3 core/adapters/astropy_bridge.py --ir core/ir-dist/all.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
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


NAME = 'astropy'
DOMAIN = 'constant'

# CODATA 2018 exact/derived combinations agree with the truncated IR values to
# better than 1e-9. Measured inputs are only meaningful at ~1e-6.
EXACT_TOLERANCE = 1e-9
MEASURED_TOLERANCE = 1e-6


class BridgeError(ValueError):
    """The primary constant document cannot be represented by Astropy."""


def _load():
    try:
        from astropy import __version__
        from astropy import constants, units
    except ImportError as error:
        raise AdapterUnavailable(
            "Astropy is not installed; install the optional sci extra, e.g. "
            "python3 -m pip install astropy"
        ) from error
    return constants, units, __version__


def available() -> bool:
    try:
        _load()
    except AdapterUnavailable:
        return False
    return True


def _references(constants, units) -> dict[str, tuple[object, float]]:
    """Map IR constant ids to an Astropy quantity and a relative tolerance."""
    planck_length = (constants.hbar * constants.G / constants.c ** 3) ** 0.5
    planck_mass = (constants.hbar * constants.c / constants.G) ** 0.5
    planck_energy = planck_mass * constants.c ** 2
    return {
        'c': (constants.c, EXACT_TOLERANCE),
        'G': (constants.G, MEASURED_TOLERANCE),
        'hbar': (constants.hbar, EXACT_TOLERANCE),
        'e': (constants.e, EXACT_TOLERANCE),
        'epsilon0': (constants.eps0, MEASURED_TOLERANCE),
        'mu_0': (constants.mu0, MEASURED_TOLERANCE),
        'k_B': (constants.k_B, EXACT_TOLERANCE),
        'alpha': (constants.alpha, MEASURED_TOLERANCE),
        'c2': (constants.c ** 2, EXACT_TOLERANCE),
        'eight_pi_g': (8 * math.pi * constants.G, MEASURED_TOLERANCE),
        'eight_pi_g_over_c4': (
            8 * math.pi * constants.G / constants.c ** 4,
            MEASURED_TOLERANCE,
        ),
        'inverse_alpha': (1 / constants.alpha, MEASURED_TOLERANCE),
        'planck_length_m': (planck_length, MEASURED_TOLERANCE),
        'planck_time_s': (planck_length / constants.c, MEASURED_TOLERANCE),
        'planck_mass_kg': (planck_mass, MEASURED_TOLERANCE),
        'planck_energy_j': (planck_energy, MEASURED_TOLERANCE),
        'planck_temperature_k': (
            planck_energy / constants.k_B,
            MEASURED_TOLERANCE,
        ),
        'planck_density_kg_m3': (
            planck_mass / planck_length ** 3,
            MEASURED_TOLERANCE,
        ),
    }


def _relative(actual: float, expected: float) -> float:
    if expected == 0:
        return abs(actual - expected)
    return abs(actual - expected) / abs(expected)


def _numeric(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def enrich(document: dict) -> dict:
    """Return the ``enriched`` block for one constant document.

    The IR stores numeric values already in SI (the display unit only names the
    dimension), so the comparison is a plain SI value comparison. Constants
    without an Astropy analogue are marked ``skipped`` rather than raising.
    """
    if document.get('domain') != DOMAIN:
        raise BridgeError(f'expected a {DOMAIN} document')
    primary = document.get('primary')
    if not isinstance(primary, dict):
        raise BridgeError('document has no primary block')
    constants, units, version = _load()
    identifier = document.get('id')
    adapter = f'{NAME}@{version}'
    reference = _references(constants, units).get(identifier)
    if reference is None:
        return {'adapter': adapter, 'id': identifier, 'skipped': True}
    expected, tolerance = reference
    expected_si = float(expected.si.value)
    actual = _numeric(primary.get('value'))
    difference = _relative(actual, expected_si) if actual is not None else None
    return {
        'adapter': adapter,
        'id': identifier,
        'value_si': expected_si,
        'unit_si': str(expected.si.unit),
        'relative_difference': difference,
        'tolerance': tolerance,
    }


def verify(primary: dict, enriched: dict) -> list[str]:
    """Compare the IR primary value with the Astropy reference in SI."""
    errors = []
    if enriched.get('skipped'):
        return errors
    identifier = enriched.get('id')
    constants, units, _ = _load()
    reference = _references(constants, units).get(identifier)
    if reference is None:
        # Unknown ids are skipped, never treated as failures.
        return errors
    expected, tolerance = reference
    expected_si = float(expected.si.value)

    enriched_value = _numeric(enriched.get('value_si'))
    if enriched_value is None:
        errors.append('enriched value_si is missing or not numeric')
    elif _relative(enriched_value, expected_si) > EXACT_TOLERANCE:
        errors.append(
            f'enriched value_si {enriched_value!r} differs from Astropy '
            f'{expected_si!r}'
        )
    if enriched.get('unit_si') != str(expected.si.unit):
        errors.append(
            f"enriched unit_si {enriched.get('unit_si')!r} differs from "
            f"Astropy {str(expected.si.unit)!r}"
        )

    actual = _numeric(primary.get('value'))
    if actual is None:
        errors.append('primary value is missing or not numeric')
        return errors
    difference = _relative(actual, expected_si)
    if difference > tolerance:
        errors.append(
            f'{identifier}: {actual!r} differs from Astropy {expected_si!r} '
            f'by {difference:.3e} (tolerance {tolerance:g})'
        )
    return errors


def check_ir(document: dict) -> list[str]:
    """Non-invasive structural check; does not modify the document."""
    if document.get('domain') != DOMAIN:
        return [f'Astropy bridge only handles {DOMAIN} documents']
    primary = document.get('primary')
    if not isinstance(primary, dict):
        return ['document has no primary block']
    if not isinstance(primary.get('unit'), str) or not primary['unit'].strip():
        return ['primary has no unit']
    try:
        enriched = enrich(document)
    except BridgeError as error:
        return [str(error)]
    errors = verify(primary, enriched)
    stored = document.get('enriched') or {}
    if stored:
        errors.extend(verify(primary, stored))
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
    compared = 0
    skipped = 0
    for document in documents:
        try:
            enriched = enrich(document)
        except BridgeError as error:
            failures.append((document['id'], str(error)))
            continue
        if enriched.get('skipped'):
            skipped += 1
            continue
        compared += 1
        errors = verify(document['primary'], enriched)
        if errors:
            failures.append((document['id'], '; '.join(errors)))
    if args.json:
        print(json.dumps(
            {
                'checked': len(documents),
                'compared': compared,
                'skipped': skipped,
                'failures': failures,
            },
            ensure_ascii=False,
            indent=2,
        ))
    else:
        print(
            f'{len(documents)} constants, {compared} compared, '
            f'{skipped} skipped, {len(failures)} failures'
        )
        for identifier, error in failures:
            print(f'  {identifier}: {error}')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
