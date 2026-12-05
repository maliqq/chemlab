"""SciPy bridge for constants: an independent CODATA oracle for ``constant`` IR.

The bridge never changes the canonical ``primary`` block. It reads the base
values shipped in ``constants.yml`` and recomputes the derived combinations
with an independent formula, using :mod:`scipy.constants` for the measured
CODATA base values. Derived values that need cross-document inputs (``H0`` and
``Omega_Lambda``) are checked when a whole bundle is supplied; a single
document still checks everything that is self-contained.

SciPy is optional and imported lazily, so
``import core.adapters.scipy_bridge`` works on a plain Python install.

    python3 core/adapters/scipy_bridge.py --ir core/ir-dist/all.json
    python3 core/adapters/scipy_bridge.py --ir core/ir-dist/all.json --json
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


NAME = 'scipy'
DOMAIN = 'constant'

# CODATA values in the YAML are rounded to their published precision, while
# scipy exposes the full double. Derived values are computed from those doubles,
# so the derived products carry a slightly larger round-off than the inputs.
MEASURED_TOLERANCE = 1e-6
DERIVED_TOLERANCE = 1e-7
EXACT_TOLERANCE = 1e-12


class BridgeError(ValueError):
    """The primary constant cannot be checked by this bridge."""


def _load():
    try:
        import numpy
        import scipy
        from scipy import constants
    except ImportError as error:
        raise AdapterUnavailable(
            "SciPy is not installed; install the optional sci extra, e.g. "
            "python3 -m pip install scipy"
        ) from error
    return constants, numpy, scipy.__version__


def available() -> bool:
    try:
        _load()
    except AdapterUnavailable:
        return False
    return True


# ``id`` / published symbol aliases -> (formula label, scipy.constants getter).
_BASE_ORACLES = {
    'c': ('scipy.constants.c', lambda sc: sc.c),
    'G': ('scipy.constants.G', lambda sc: sc.G),
    'hbar': ('scipy.constants.hbar', lambda sc: sc.hbar),
    'e': ('scipy.constants.e', lambda sc: sc.e),
    'epsilon0': ('scipy.constants.epsilon_0', lambda sc: sc.epsilon_0),
    'epsilon_0': ('scipy.constants.epsilon_0', lambda sc: sc.epsilon_0),
    'mu_0': ('scipy.constants.mu_0', lambda sc: sc.mu_0),
    'mu0': ('scipy.constants.mu_0', lambda sc: sc.mu_0),
    'k': ('scipy.constants.k', lambda sc: sc.k),
    'k_B': ('scipy.constants.k', lambda sc: sc.k),
    'alpha': ('scipy.constants.alpha', lambda sc: sc.alpha),
    'N_A': ('scipy.constants.N_A', lambda sc: sc.N_A),
    'm_e': ('scipy.constants.m_e', lambda sc: sc.m_e),
    'm_p': ('scipy.constants.m_p', lambda sc: sc.m_p),
    'R': ('scipy.constants.R', lambda sc: sc.R),
    'sigma': ('scipy.constants.sigma', lambda sc: sc.sigma),
}


def _hubble_si(sc, values: dict) -> float:
    """Convert ``km/s/Mpc`` to ``1/s`` through scipy's parsec definition."""
    return float(values['h0_km_s_mpc']) * 1000.0 / (1e6 * sc.parsec)


def _lambda_si(sc, values: dict) -> float:
    h0 = _hubble_si(sc, values)
    return 3.0 * float(values['omega_lambda']) * h0 * h0 / (sc.c * sc.c)


# ``id`` -> (formula label, function(scipy.constants, bundle values), inputs).
_DERIVED = {
    'inverse_alpha': (
        '1 / scipy.constants.alpha',
        lambda sc, values: 1.0 / sc.alpha,
        (),
    ),
    'c2': (
        'c ** 2',
        lambda sc, values: sc.c ** 2,
        (),
    ),
    'eight_pi_g': (
        '8 * pi * G',
        lambda sc, values: 8.0 * math.pi * sc.G,
        (),
    ),
    'eight_pi_g_over_c4': (
        '8 * pi * G / c ** 4',
        lambda sc, values: 8.0 * math.pi * sc.G / sc.c ** 4,
        (),
    ),
    'planck_length_m': (
        'sqrt(hbar * G / c ** 3)',
        lambda sc, values: math.sqrt(sc.hbar * sc.G / sc.c ** 3),
        (),
    ),
    'planck_time_s': (
        'planck_length_m / c',
        lambda sc, values: math.sqrt(sc.hbar * sc.G / sc.c ** 3) / sc.c,
        (),
    ),
    'planck_mass_kg': (
        'sqrt(hbar * c / G)',
        lambda sc, values: math.sqrt(sc.hbar * sc.c / sc.G),
        (),
    ),
    'planck_energy_j': (
        'planck_mass_kg * c ** 2',
        lambda sc, values: math.sqrt(sc.hbar * sc.c / sc.G) * sc.c ** 2,
        (),
    ),
    'planck_temperature_k': (
        'planck_energy_j / k',
        lambda sc, values: math.sqrt(sc.hbar * sc.c / sc.G) * sc.c ** 2 / sc.k,
        (),
    ),
    'planck_density_kg_m3': (
        'planck_mass_kg / planck_length_m ** 3',
        lambda sc, values: (
            math.sqrt(sc.hbar * sc.c / sc.G)
            / math.sqrt(sc.hbar * sc.G / sc.c ** 3) ** 3
        ),
        (),
    ),
    'h0_si': (
        'H0 * 1000 / (1e6 * parsec)',
        _hubble_si,
        ('h0_km_s_mpc',),
    ),
    'rho_c': (
        '3 * H0 ** 2 / (8 * pi * G)',
        lambda sc, values: (
            3.0
            * _hubble_si(sc, values) ** 2
            / (8.0 * math.pi * sc.G)
        ),
        ('h0_km_s_mpc',),
    ),
    'lambda_si': (
        '3 * Omega_Lambda * H0 ** 2 / c ** 2',
        _lambda_si,
        ('h0_km_s_mpc', 'omega_lambda'),
    ),
    'lambda_c2': (
        'lambda_si * c ** 2',
        lambda sc, values: _lambda_si(sc, values) * sc.c ** 2,
        ('h0_km_s_mpc', 'omega_lambda'),
    ),
}


def _bundle_values(bundle) -> dict[str, float]:
    """Collect ``constant`` primary values from a bundle or document list."""
    if not bundle:
        return {}
    if isinstance(bundle, dict):
        documents = bundle.get('documents', [])
    else:
        documents = bundle
    values: dict[str, float] = {}
    for document in documents:
        if not isinstance(document, dict) or document.get('domain') != DOMAIN:
            continue
        primary = document.get('primary')
        if not isinstance(primary, dict):
            continue
        value = primary.get('value')
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            values[str(document.get('id'))] = float(value)
    return values


def _tolerance(primary: dict, derived: bool) -> float:
    if derived or primary.get('kind') == 'derived':
        return DERIVED_TOLERANCE
    if primary.get('exact'):
        return EXACT_TOLERANCE
    return MEASURED_TOLERANCE


def _relative_error(actual: float, expected: float) -> float:
    scale = max(abs(actual), abs(expected), 1e-300)
    return abs(actual - expected) / scale


def _spec(document: dict, values: dict[str, float], sc) -> dict:
    """Return the oracle value for one constant document, or a skip reason."""
    identifier = str(document.get('id'))
    primary = document.get('primary')
    if not isinstance(primary, dict):
        raise BridgeError('document has no primary block')

    if identifier in _BASE_ORACLES:
        formula, getter = _BASE_ORACLES[identifier]
        return {
            'value': float(getter(sc)),
            'formula': formula,
            'inputs': {},
            'tolerance': _tolerance(primary, derived=False),
            'derived': False,
        }

    if identifier in _DERIVED:
        formula, compute, required = _DERIVED[identifier]
        missing = [name for name in required if name not in values]
        if missing:
            return {
                'skipped': True,
                'reason': 'missing cross-document inputs',
                'requires': missing,
            }
        inputs = {name: values[name] for name in required}
        return {
            'value': float(compute(sc, values)),
            'formula': formula,
            'inputs': inputs,
            'tolerance': _tolerance(primary, derived=True),
            'derived': True,
        }

    return {
        'skipped': True,
        'reason': 'no independent scipy oracle for this id',
        'requires': [],
    }


def enrich(document: dict, bundle=None) -> dict:
    """Return the ``enriched`` block for one constant document.

    ``bundle`` is optional. Pass the full IR bundle (or a list of constant
    documents) to enable cross-document derivations such as ``rho_c``.
    """
    if document.get('domain') != DOMAIN:
        raise BridgeError(f'expected a {DOMAIN} document')
    primary = document.get('primary')
    if not isinstance(primary, dict):
        raise BridgeError('document has no primary block')
    sc, _, version = _load()
    identifier = str(document.get('id'))
    values = _bundle_values(bundle)
    spec = _spec(document, values, sc)
    adapter = f'{NAME}@{version}'

    if spec.get('skipped'):
        return {
            'adapter': adapter,
            'id': identifier,
            'status': 'skipped',
            'reason': spec['reason'],
            'requires': list(spec.get('requires', [])),
        }

    value = spec['value']
    if not math.isfinite(value):
        raise BridgeError(f'{identifier}: scipy oracle is not finite')
    enriched = {
        'adapter': adapter,
        'id': identifier,
        'kind': primary.get('kind'),
        'status': 'computed',
        'value': value,
        'unit': primary.get('unit'),
        'exact': bool(primary.get('exact', False)),
        'tolerance': spec['tolerance'],
        'formula': spec['formula'],
        'inputs': spec['inputs'],
    }
    primary_value = primary.get('value')
    if isinstance(primary_value, (int, float)) and not isinstance(primary_value, bool):
        enriched['relative_error'] = _relative_error(value, float(primary_value))
    return enriched


def verify(primary: dict, enriched: dict) -> list[str]:
    """Compare an enriched oracle with the deterministic primary value."""
    if not isinstance(enriched, dict):
        return ['enriched block is not an object']
    if enriched.get('status') == 'skipped':
        return []
    errors = []
    value = enriched.get('value')
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return ['enriched value is missing']
    if not math.isfinite(float(value)):
        errors.append('enriched value is not finite')

    primary_value = primary.get('value')
    if not isinstance(primary_value, (int, float)) or isinstance(primary_value, bool):
        errors.append('primary value is missing')
        return errors

    tolerance = enriched.get('tolerance')
    if not isinstance(tolerance, (int, float)) or isinstance(tolerance, bool):
        tolerance = _tolerance(primary, derived=enriched.get('kind') == 'derived')
    relative = _relative_error(float(value), float(primary_value))
    if relative > float(tolerance):
        errors.append(
            f'value differs: primary {primary_value!r}, scipy {value!r} '
            f'(relative {relative:.3e} > {float(tolerance):.0e})'
        )
    return errors


def check_ir(document: dict) -> list[str]:
    """Non-invasive check; does not modify the document."""
    errors = []
    if document.get('domain') != DOMAIN:
        return [f'SciPy bridge only handles {DOMAIN} documents']
    primary = document.get('primary')
    if not isinstance(primary, dict):
        return ['document has no primary block']
    enriched = document.get('enriched')
    if not isinstance(enriched, dict) or not enriched:
        try:
            enriched = enrich(document)
        except BridgeError as error:
            return [str(error)]
    return verify(primary, enriched)


def scan_bundle(payload: dict) -> dict:
    """Check every constant document, including cross-document derivations."""
    documents = [
        document
        for document in payload.get('documents', [])
        if document.get('domain') == DOMAIN
    ]
    report = {
        'checked': len(documents),
        'verified': 0,
        'skipped': [],
        'failures': [],
    }
    for document in documents:
        identifier = str(document.get('id'))
        try:
            enriched = enrich(document, bundle=payload)
        except BridgeError as error:
            report['failures'].append((identifier, str(error)))
            continue
        errors = verify(document['primary'], enriched)
        if errors:
            report['failures'].append((identifier, '; '.join(errors)))
        elif enriched.get('status') == 'skipped':
            report['skipped'].append(identifier)
        else:
            report['verified'] += 1
    return report


def neutrino_selfcheck() -> dict:
    """Numerical PMNS unitarity and oscillation-normalisation self-check.

    This is a diagnostics helper, not part of the constant IR contract. It uses
    :mod:`core.neutrinos`, so a bridge can validate the mixing matrix and the
    ``sum_beta P(nu_alpha -> nu_beta) == 1`` invariant without a browser.
    """
    _, numpy, _ = _load()
    try:
        from .. import neutrinos
    except ImportError:  # running with ``cd core``
        import neutrinos

    matrix = numpy.asarray(neutrinos.pmns_matrix(), dtype=complex)
    identity = numpy.eye(3, dtype=complex)
    columns = float(numpy.max(numpy.abs(matrix.conj().T @ matrix - identity)))
    rows = float(numpy.max(numpy.abs(matrix @ matrix.conj().T - identity)))
    unitarity = max(columns, rows)

    normalization = 0.0
    for length_km in (0.0, 1.0, 295.0, 810.0, 1200.0):
        for energy_gev in (0.5, 1.0, 3.0):
            for hierarchy in ('normal', 'inverted'):
                for matter in (False, True):
                    probabilities = [
                        neutrinos.three_flavour_probability(
                            'mu',
                            beta,
                            length_km,
                            energy_gev,
                            hierarchy=hierarchy,
                            matter=matter,
                        )
                        for beta in neutrinos.FLAVORS
                    ]
                    normalization = max(
                        normalization, abs(sum(probabilities) - 1.0)
                    )
    return {
        'unitarity_max_error': unitarity,
        'normalization_max_error': normalization,
        'ok': unitarity < 1e-9 and normalization < 1e-9,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ir', type=Path, default=Path('core/ir-dist/all.json'))
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    payload = json.loads(args.ir.read_text(encoding='utf-8'))
    report = scan_bundle(payload)
    try:
        neutrinos = neutrino_selfcheck()
    except Exception as error:  # diagnostics must never hide IR failures
        neutrinos = {'error': str(error), 'ok': None}

    if args.json:
        print(json.dumps(
            {
                'checked': report['checked'],
                'verified': report['verified'],
                'skipped': report['skipped'],
                'failures': report['failures'],
                'neutrinos': neutrinos,
            },
            ensure_ascii=False,
            indent=2,
        ))
    else:
        print(
            f"{report['checked']} constants, {report['verified']} verified, "
            f"{len(report['skipped'])} skipped, "
            f"{len(report['failures'])} failures"
        )
        for identifier, error in report['failures']:
            print(f'  {identifier}: {error}')
        if neutrinos.get('ok') is not None:
            print(
                'PMNS unitarity {:.2e}, oscillation normalisation {:.2e}'.format(
                    neutrinos['unitarity_max_error'],
                    neutrinos['normalization_max_error'],
                )
            )
        elif 'error' in neutrinos:
            print(f"PMNS check skipped: {neutrinos['error']}")
    if report['failures']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
