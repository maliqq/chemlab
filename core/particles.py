"""Load and validate the particle and exchange catalog.

`particles.yml` lists the Standard Model particles used by the diagrams.
`exchanges.yml` lists the Feynman topologies and their labels. The page
renderer only reads these records; it does not re-derive particle data.

    python3 core/particles.py
"""

from __future__ import annotations

import argparse
import json
import math
import re
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARTICLES_FILE = ROOT / 'particles.yml'
EXCHANGES_FILE = ROOT / 'exchanges.yml'
PARTICLE_TYPES = {
    'quark', 'lepton', 'meson', 'gauge boson', 'scalar', 'baryon', 'exotic hadron'
}
INTERACTIONS = {'strong', 'electromagnetic', 'weak'}
SPINS = {'0', '1/2', '1', '3/2', '2', '3'}
EXOTIC_KINDS = {'tetraquark', 'pentaquark', 'hexaquark', 'glueball', 'hybrid'}
TOPOLOGIES = {'t-channel', 's-channel', 'pair', 'decay', 'emission', 'compton'}
TOPOLOGY_FIELDS = {
    't-channel': ('left_in', 'right_in', 'left_out', 'right_out', 'boson'),
    's-channel': ('left_in', 'right_in', 'left_out', 'right_out', 'boson'),
    'pair': ('boson', 'left_out', 'right_out'),
    'decay': ('incoming', 'outgoing', 'boson', 'product_left', 'product_right'),
    'emission': ('incoming', 'outgoing', 'boson'),
    'compton': ('fermion_in', 'photon_in', 'fermion_out', 'photon_out'),
}
PARTICLE_REQUIRED = (
    'id', 'name', 'name_ru', 'symbol', 'type', 'mass_mev', 'charge', 'spin',
    'color', 'antiparticle', 'interactions',
)
EXCHANGE_REQUIRED = ('id', 'name', 'name_ru', 'process', 'topology', 'interaction')
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')


class ParticleError(ValueError):
    """A particle or exchange record is invalid."""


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


def _load_section(path: Path, section: str) -> list[dict]:
    entries: list[dict] = []
    current: dict | None = None
    inside = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == f'{section}:':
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


def load_particles(path: Path | None = None) -> list[dict]:
    return _load_section(Path(path) if path else PARTICLES_FILE, 'particles')


def load_exchanges(path: Path | None = None) -> list[dict]:
    return _load_section(Path(path) if path else EXCHANGES_FILE, 'exchanges')


def charge_fraction(value) -> Fraction:
    if isinstance(value, bool):
        raise ParticleError('charge must be a number or fraction')
    try:
        fraction = Fraction(str(value))
    except (ValueError, ZeroDivisionError) as error:
        raise ParticleError(f'invalid charge {value!r}') from error
    if not -1 <= fraction <= 1:
        raise ParticleError(f'charge {value!r} is outside -1..1')
    return fraction


def charge_label(value) -> str:
    fraction = charge_fraction(value)
    if fraction == 0:
        return '0'
    sign = '+' if fraction > 0 else '-'
    if fraction.denominator == 1:
        return f'{sign}{abs(fraction.numerator)}'
    return f'{sign}{abs(fraction.numerator)}/{fraction.denominator}'


def interaction_list(value) -> list[str]:
    if not isinstance(value, str):
        raise ParticleError('interactions must be a comma-separated string')
    items = [item.strip() for item in value.split(',') if item.strip()]
    if not items:
        raise ParticleError('interactions must not be empty')
    unknown = [item for item in items if item not in INTERACTIONS]
    if unknown:
        raise ParticleError(f'unknown interaction(s): {", ".join(unknown)}')
    return items


def validate_particles(entries: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        label = entry.get('id') or f'particle #{index + 1}'
        missing = [
            field for field in PARTICLE_REQUIRED
            if field not in entry or entry[field] is None
        ]
        for field in missing:
            errors.append(f'{label}: missing {field}')
        if entry.get('id') in seen:
            errors.append(f'{label}: duplicate id')
        seen.add(entry.get('id'))
        if entry.get('type') not in PARTICLE_TYPES:
            errors.append(f'{label}: unknown type {entry.get("type")!r}')
        if entry.get('spin') not in SPINS:
            errors.append(f'{label}: spin must be 0, 1/2 or 1')
        if not isinstance(entry.get('color'), bool):
            errors.append(f'{label}: color must be a boolean')
        if not isinstance(entry.get('mass_mev'), (int, float)) or isinstance(
            entry.get('mass_mev'), bool
        ):
            errors.append(f'{label}: mass_mev must be a number')
        elif entry['mass_mev'] < 0:
            errors.append(f'{label}: mass_mev must be non-negative')
        try:
            charge_fraction(entry.get('charge'))
        except ParticleError as error:
            errors.append(f'{label}: {error}')
        try:
            interaction_list(entry.get('interactions'))
        except ParticleError as error:
            errors.append(f'{label}: {error}')
        if entry.get('generation') is not None and entry.get('generation') not in {1, 2, 3}:
            errors.append(f'{label}: generation must be 1, 2 or 3')
        if entry.get('type') == 'exotic hadron':
            if entry.get('exotic_kind') not in EXOTIC_KINDS:
                errors.append(f'{label}: unknown exotic_kind {entry.get("exotic_kind")!r}')
            if entry.get('composition') is not None and (
                not isinstance(entry['composition'], str) or not entry['composition'].strip()
            ):
                errors.append(f'{label}: composition must be a non-empty label')
            if entry.get('status') not in {'observed', 'candidate'}:
                errors.append(f'{label}: exotic status must be observed or candidate')
        if not isinstance(entry.get('antiparticle'), str) or not entry['antiparticle'].strip():
            errors.append(f'{label}: antiparticle must be a non-empty label')
    return errors


def validate_exchanges(entries: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        label = entry.get('id') or f'exchange #{index + 1}'
        topology = entry.get('topology')
        missing = [
            field for field in EXCHANGE_REQUIRED
            if field not in entry or entry[field] is None
        ]
        for field in missing:
            errors.append(f'{label}: missing {field}')
        if entry.get('id') in seen:
            errors.append(f'{label}: duplicate id')
        seen.add(entry.get('id'))
        if topology not in TOPOLOGIES:
            errors.append(f'{label}: unknown topology {topology!r}')
            continue
        for field in TOPOLOGY_FIELDS[topology]:
            if field not in entry or entry[field] is None:
                errors.append(f'{label}: missing {field} for {topology}')
        if entry.get('interaction') not in INTERACTIONS:
            errors.append(f'{label}: unknown interaction {entry.get("interaction")!r}')
    return errors



def exchange_dsl(exchange: dict) -> str:
    """Return the canonical one-line DSL for a Feynman exchange."""
    topology = exchange['topology']
    if topology in {'t-channel', 's-channel'}:
        return (
            f"{topology} {exchange['left_in']} {exchange['right_in']} -> "
            f"{exchange['left_out']} {exchange['right_out']} | {exchange['boson']}"
        )
    if topology == 'pair':
        return (
            f"pair {exchange['boson']} -> "
            f"{exchange['left_out']} + {exchange['right_out']}"
        )
    if topology == 'decay':
        return (
            f"decay {exchange['incoming']} -> {exchange['outgoing']} + "
            f"{exchange['boson']} -> {exchange['product_left']} + "
            f"{exchange['product_right']}"
        )
    if topology == 'emission':
        return (
            f"emission {exchange['incoming']} -> "
            f"{exchange['outgoing']} + {exchange['boson']}"
        )
    return (
        f"compton {exchange['fermion_in']} + {exchange['photon_in']} -> "
        f"{exchange['fermion_out']} + {exchange['photon_out']}"
    )

def validate(particles: list[dict], exchanges: list[dict]) -> list[str]:
    return validate_particles(particles) + validate_exchanges(exchanges)


def particle_report(entries: list[dict]) -> list[dict]:
    return [
        {
            **entry,
            'charge_value': str(charge_fraction(entry['charge'])),
            'charge_label': charge_label(entry['charge']),
            'interactions_list': interaction_list(entry['interactions']),
        }
        for entry in entries
    ]


# Wolfenstein parameterisation, truncated at O(lambda^3). It is unitary to
# better than 1e-2 and good enough for a teaching CKM table.
CKM_LAMBDA = 0.22650
CKM_A = 0.790
CKM_RHO = 0.141
CKM_ETA = 0.357


def ckm_matrix() -> list[list[complex]]:
    lam, a, rho, eta = CKM_LAMBDA, CKM_A, CKM_RHO, CKM_ETA
    return [
        [1 - lam * lam / 2, lam, a * lam ** 3 * (rho - 1j * eta)],
        [-lam, 1 - lam * lam / 2, a * lam * lam],
        [a * lam ** 3 * (1 - rho - 1j * eta), -a * lam * lam, 1],
    ]


def ckm_unitarity_error() -> float:
    matrix = ckm_matrix()
    error = 0.0
    for row in range(3):
        for column in range(3):
            value = sum(matrix[index][row].conjugate() * matrix[index][column]
                        for index in range(3))
            target = 1.0 if row == column else 0.0
            error = max(error, abs(value - target))
    return error


def jarlskog() -> float:
    return CKM_A ** 2 * CKM_LAMBDA ** 6 * CKM_ETA


def higgs_potential(phi: float, mu2: float, lam: float) -> float:
    """SM Higgs potential V = −μ²φ²/2 + λφ⁴/4 for the physical real field."""
    if mu2 <= 0 or lam <= 0:
        raise ParticleError('mu2 and lambda must be positive')
    return -0.5 * mu2 * phi * phi + 0.25 * lam * phi ** 4


def higgs_vev(mu2: float, lam: float) -> float:
    if mu2 <= 0 or lam <= 0:
        raise ParticleError('mu2 and lambda must be positive')
    return math.sqrt(mu2 / lam)


def higgs_mass(mu2: float, lam: float) -> float:
    if mu2 <= 0 or lam <= 0:
        raise ParticleError('mu2 and lambda must be positive')
    return math.sqrt(2 * mu2)


def higgs_lambda_from_mass(mass_gev: float, vev_gev: float = 246.22) -> float:
    if mass_gev <= 0 or vev_gev <= 0:
        raise ParticleError('mass and vev must be positive')
    return mass_gev * mass_gev / (2 * vev_gev * vev_gev)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--particles', type=Path, default=PARTICLES_FILE)
    parser.add_argument('--exchanges', type=Path, default=EXCHANGES_FILE)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--dsl', action='store_true')
    args = parser.parse_args()

    particles = load_particles(args.particles)
    exchanges = load_exchanges(args.exchanges)
    errors = validate(particles, exchanges)
    if errors:
        for error in errors:
            print(f'ERROR {error}')
        raise SystemExit(1)

    rows = particle_report(particles)
    if args.dsl:
        for exchange in exchanges:
            print(f"{exchange['id']}: {exchange_dsl(exchange)}")
        return
    if args.json:
        print(json.dumps(
            {'particles': rows, 'exchanges': exchanges},
            ensure_ascii=False,
            indent=2,
        ))
        return

    print(f'{len(rows)} particles, {len(exchanges)} exchanges')
    for row in rows:
        generation = f"g{row['generation']}" if row.get('generation') else '—'
        print(
            f"{row['id']:<20} {row['type']:<12} {row['symbol']:<4} "
            f"q={row['charge_label']:<5} {row['mass_mev']:>10g} MeV  {generation}"
        )
    for exchange in exchanges:
        print(
            f"  {exchange['id']:<30} {exchange['topology']:<10} "
            f"{exchange['interaction']:<15} {exchange['process']}"
        )


if __name__ == '__main__':
    main()
