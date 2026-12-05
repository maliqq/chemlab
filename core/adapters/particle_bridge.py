"""Particle bridge for the Standard Model: PDG ids, masses, charges and spins.

The bridge reads the canonical ``primary`` block of ``particle`` documents. It
never changes the source YAML, ``particles.py`` or the stdlib exporter.
Scikit-HEP ``particle`` is optional and imported lazily, so
``import core.adapters.particle_bridge`` works on a plain Python install.

Only the known Standard Model rows are compared. Exotic hadrons and unknown ids
are marked ``skipped`` instead of failing the run, because ``particles.yml``
intentionally describes resonances that have no single stable PDG entry.

    python3 core/adapters/particle_bridge.py --ir core/ir-dist/all.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from fractions import Fraction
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


NAME = 'particle'
DOMAIN = 'particle'

# Well-measured particles use the strict cross-oracle tolerance. Quark masses
# are scheme- and edition-dependent; PDG 2024 values differ from the truncated
# IR values by up to ~0.64%, so they get a wider but still bounded tolerance.
MASS_TOLERANCE = 1e-3
QUARK_MASS_TOLERANCE = 8e-3
CHARGE_TOLERANCE = 1e-9


class BridgeError(ValueError):
    """The primary particle document cannot be represented by Particle."""


# IR ids are stable; the PDG lookup names use the spellings accepted by
# ``particle.Particle.from_name``. Symbols are kept as a fallback for callers
# that only have a ``primary`` block at hand.
_PDG_NAMES = {
    'up': 'u',
    'down': 'd',
    'charm': 'c',
    'strange': 's',
    'top': 't',
    'bottom': 'b',
    'electron': 'e-',
    'electron_neutrino': 'nu(e)',
    'muon': 'mu-',
    'muon_neutrino': 'nu(mu)',
    'tau': 'tau-',
    'tau_neutrino': 'nu(tau)',
    'photon': 'gamma',
    'gluon': 'g',
    'w_minus': 'W-',
    'w_plus': 'W+',
    'z_boson': 'Z0',
    'higgs': 'H0',
    'proton': 'p',
    'neutron': 'n',
}

_SYMBOL_PDG_NAMES = {
    'u': 'u',
    'd': 'd',
    'c': 'c',
    's': 's',
    't': 't',
    'b': 'b',
    'e⁻': 'e-',
    'νₑ': 'nu(e)',
    'μ⁻': 'mu-',
    'ν_μ': 'nu(mu)',
    'τ⁻': 'tau-',
    'ν_τ': 'nu(tau)',
    'γ': 'gamma',
    'g': 'g',
    'W⁻': 'W-',
    'W⁺': 'W+',
    'Z': 'Z0',
    'H': 'H0',
    'p': 'p',
    'n': 'n',
}

_NAME_PDG_NAMES = {
    'Up quark': 'u',
    'Down quark': 'd',
    'Charm quark': 'c',
    'Strange quark': 's',
    'Top quark': 't',
    'Bottom quark': 'b',
    'Electron': 'e-',
    'Electron neutrino': 'nu(e)',
    'Muon': 'mu-',
    'Muon neutrino': 'nu(mu)',
    'Tau': 'tau-',
    'Tau neutrino': 'nu(tau)',
    'Photon': 'gamma',
    'Gluon': 'g',
    'W− boson': 'W-',
    'W+ boson': 'W+',
    'Z boson': 'Z0',
    'Higgs boson': 'H0',
    'Proton': 'p',
    'Neutron': 'n',
}


def _load():
    try:
        from particle import Particle, __version__
    except ImportError as error:
        raise AdapterUnavailable(
            "Particle is not installed; install the optional sci extra, e.g. "
            "python3 -m pip install particle"
        ) from error
    return Particle, __version__


def available() -> bool:
    try:
        _load()
    except AdapterUnavailable:
        return False
    return True


def _numeric(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _fraction(value):
    """Return an exact rational for a charge or spin, or ``None``."""
    if value is None or isinstance(value, bool):
        return None
    try:
        if isinstance(value, str):
            return Fraction(value.strip())
        number = float(value)
        if not math.isfinite(number):
            return None
        return Fraction(number).limit_denominator(1000)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _fraction_text(value) -> str | None:
    fraction = _fraction(value)
    if fraction is None:
        return None
    if fraction.denominator == 1:
        return str(fraction.numerator)
    return f'{fraction.numerator}/{fraction.denominator}'


def _relative(actual: float, expected: float) -> float:
    if expected == 0:
        return abs(actual - expected)
    return abs(actual - expected) / abs(expected)


def _pdg_name(identifier, primary: dict) -> str | None:
    if identifier in _PDG_NAMES:
        return _PDG_NAMES[identifier]
    symbol = str(primary.get('symbol') or '').strip()
    if symbol in _SYMBOL_PDG_NAMES:
        return _SYMBOL_PDG_NAMES[symbol]
    name = str(primary.get('name') or '').strip()
    return _NAME_PDG_NAMES.get(name)


def _lookup(Particle, identifier, primary: dict):
    pdg_name = _pdg_name(identifier, primary)
    if pdg_name is None:
        return None
    try:
        return Particle.from_name(pdg_name)
    except Exception:
        # A table without this row is not a bridge failure; treat it as an
        # unsupported particle so the catalogue can still be checked.
        return None


def _reference_mass(reference) -> float:
    """Return the PDG mass in MeV; massless/unknown neutrinos are zero."""
    mass = _numeric(reference.mass)
    return 0.0 if mass is None else mass


def _mass_tolerance(primary: dict, reference) -> float:
    if str(primary.get('type') or '') == 'quark':
        return QUARK_MASS_TOLERANCE
    return MASS_TOLERANCE


def enrich(document: dict) -> dict:
    """Return the ``enriched`` block for one particle document.

    Unsupported ids (exotic hadrons or unknown rows) return a ``skipped`` marker
    instead of raising, matching the Astropy bridge's behaviour.
    """
    if document.get('domain') != DOMAIN:
        raise BridgeError(f'expected a {DOMAIN} document')
    primary = document.get('primary')
    if not isinstance(primary, dict):
        raise BridgeError('document has no primary block')
    Particle, version = _load()
    identifier = document.get('id')
    adapter = f'{NAME}@{version}'
    reference = _lookup(Particle, identifier, primary)
    if reference is None:
        return {'adapter': adapter, 'id': identifier, 'skipped': True}

    mass = _reference_mass(reference)
    primary_mass = _numeric(primary.get('mass_mev'))
    difference = (
        _relative(primary_mass, mass) if primary_mass is not None else None
    )
    charge = float(reference.charge)
    spin = float(reference.J)
    return {
        'adapter': adapter,
        'id': identifier,
        'pdg_id': int(reference.pdgid),
        'pdg_name': reference.name,
        'mass_mev': mass,
        'charge': charge,
        'charge_label': _fraction_text(charge),
        'spin': spin,
        'spin_label': _fraction_text(spin),
        'relative_difference': difference,
        'tolerance': _mass_tolerance(primary, reference),
    }


def verify(primary: dict, enriched: dict) -> list[str]:
    """Compare the IR primary values with the Particle reference."""
    errors = []
    if not isinstance(enriched, dict):
        return ['enriched block is missing or not an object']
    if enriched.get('skipped'):
        return errors
    Particle, _ = _load()
    reference = _lookup(Particle, enriched.get('id'), primary)
    if reference is None:
        # Unknown ids are skipped, never treated as failures.
        return errors

    mass = _reference_mass(reference)
    tolerance = _mass_tolerance(primary, reference)
    actual_mass = _numeric(primary.get('mass_mev'))
    if actual_mass is None:
        errors.append('primary mass_mev is missing or not numeric')
    else:
        difference = _relative(actual_mass, mass)
        if difference > tolerance:
            errors.append(
                f"mass differs from PDG {mass!r}: primary {actual_mass!r}, "
                f"relative difference {difference:.3e} "
                f'(tolerance {tolerance:g})'
            )

    enriched_mass = _numeric(enriched.get('mass_mev'))
    if enriched_mass is None:
        errors.append('enriched mass_mev is missing or not numeric')
    elif _relative(enriched_mass, mass) > MASS_TOLERANCE:
        errors.append(
            f'enriched mass_mev {enriched_mass!r} differs from PDG {mass!r}'
        )

    if enriched.get('pdg_id') != int(reference.pdgid):
        errors.append(
            f"pdg_id differs: enriched {enriched.get('pdg_id')!r}, "
            f'Particle {int(reference.pdgid)}'
        )

    expected_charge = _fraction(reference.charge)
    actual_charge = _fraction(primary.get('charge'))
    if actual_charge is None:
        errors.append('primary charge is missing or not a rational number')
    elif actual_charge != expected_charge:
        errors.append(
            f"charge differs: primary {primary.get('charge')!r}, "
            f'Particle {_fraction_text(reference.charge)}'
        )
    enriched_charge = _numeric(enriched.get('charge'))
    if enriched_charge is None:
        errors.append('enriched charge is missing or not numeric')
    elif abs(enriched_charge - float(expected_charge)) > CHARGE_TOLERANCE:
        errors.append(
            f'enriched charge {enriched_charge!r} differs from Particle '
            f'{float(expected_charge)!r}'
        )

    expected_spin = _fraction(reference.J)
    actual_spin = _fraction(primary.get('spin'))
    if actual_spin is None:
        errors.append('primary spin is missing or not a rational number')
    elif actual_spin != expected_spin:
        errors.append(
            f"spin differs: primary {primary.get('spin')!r}, "
            f'Particle {_fraction_text(reference.J)}'
        )
    enriched_spin = _numeric(enriched.get('spin'))
    if enriched_spin is None:
        errors.append('enriched spin is missing or not numeric')
    elif abs(enriched_spin - float(expected_spin)) > CHARGE_TOLERANCE:
        errors.append(
            f'enriched spin {enriched_spin!r} differs from Particle '
            f'{float(expected_spin)!r}'
        )

    if actual_mass is not None:
        reported = _numeric(enriched.get('relative_difference'))
        if reported is None:
            errors.append('enriched relative_difference is missing or not numeric')
        elif abs(reported - _relative(actual_mass, mass)) > MASS_TOLERANCE:
            errors.append(
                f'enriched relative_difference {reported!r} is inconsistent '
                f'with the primary mass'
            )
    return errors


def check_ir(document: dict) -> list[str]:
    """Non-invasive structural check; does not modify the document."""
    if document.get('domain') != DOMAIN:
        return [f'Particle bridge only handles {DOMAIN} documents']
    primary = document.get('primary')
    if not isinstance(primary, dict):
        return ['document has no primary block']
    try:
        enriched = enrich(document)
    except BridgeError as error:
        return [str(error)]
    if enriched.get('skipped'):
        return []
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
            f'{len(documents)} particles, {compared} compared, '
            f'{skipped} skipped, {len(failures)} failures'
        )
        for identifier, error in failures:
            print(f'  {identifier}: {error}')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
