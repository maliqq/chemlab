"""Resolve atom-centric geometry records against parsed molecules.

Sit on the central atom, look at the peers, and read the angles. Implicit
hydrogens are represented as slots; heavy peers use atom indices. A `shape`
provides the default angle set, and explicit `angles` override it.

    python3 projects/chemlab/geometry.py
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'geometry.yml'
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')

SHAPE_ANGLES = {
    'linear': 180.0,
    'trigonal_planar': 120.0,
    'tetrahedral': 109.471,
    'trigonal_pyramidal': 107.0,
    'bent': 104.5,
    'octahedral': 90.0,
}


def _value(text: str):
    text = text.strip()
    if not text:
        return None
    if text.startswith('"') and text.endswith('"'):
        return json.loads(text)
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    if text.startswith('[') or text.startswith('{'):
        return json.loads(text)
    if text in {'true', 'false'}:
        return text == 'true'
    try:
        return int(text)
    except ValueError:
        return text


def load(path: Path = DEFAULT_FILE) -> list[dict]:
    entries: list[dict] = []
    current: dict | None = None
    in_geometries = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == 'geometries:':
            in_geometries = True
            continue
        if not in_geometries:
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


def _center_atom(center: dict, molecule):
    if 'index' in center:
        index = int(center['index'])
        if not (0 <= index < len(molecule.atoms)):
            raise ValueError(f'center index out of range: {index}')
        atom = molecule.atoms[index]
    else:
        element = str(center['atom'])
        matches = [atom for atom in molecule.atoms if atom.element == element]
        if len(matches) != 1:
            raise ValueError(f'center {element} is ambiguous: {len(matches)} atoms')
        atom = matches[0]
    if 'atom' in center and atom.element != str(center['atom']):
        raise ValueError(f"center index {atom.id} is {atom.element}, expected {center['atom']}")
    return atom


def _has_bond(molecule, first: int, second: int) -> bool:
    return any(
        (bond.a == first and bond.b == second) or (bond.a == second and bond.b == first)
        for bond in molecule.bonds
    )


def resolve(record: dict, molecule) -> dict:
    centers = []
    for center in record['centers']:
        atom = _center_atom(center, molecule)
        context = dict(center.get('context') or {})
        implicit_h = context.get('implicit_h')
        if implicit_h is not None and int(implicit_h) != atom.hydrogens:
            raise ValueError(
                f'implicit_h {implicit_h} != atom {atom.id} hydrogens {atom.hydrogens}'
            )
        peers = []
        slot_count = 0
        for peer in center.get('peers') or []:
            name = str(peer.get('name') or peer.get('index') or peer.get('slot'))
            if 'index' in peer:
                target = int(peer['index'])
                if not (0 <= target < len(molecule.atoms)):
                    raise ValueError(f'peer index out of range: {target}')
                if not _has_bond(molecule, atom.id, target):
                    raise ValueError(f'no bond between center {atom.id} and peer {target}')
                if 'element' in peer and molecule.atoms[target].element != str(peer['element']):
                    raise ValueError(
                        f'peer {target} is {molecule.atoms[target].element}, '
                        f"expected {peer['element']}"
                    )
            elif 'slot' in peer:
                slot_count += 1
                if slot_count > atom.hydrogens:
                    raise ValueError(
                        f'center {atom.id} has {atom.hydrogens} H, '
                        f'but geometry defines at least {slot_count} slots'
                    )
                target = None
            else:
                raise ValueError(f'peer needs index or slot: {peer!r}')
            if peer.get('length_a') is not None and float(peer['length_a']) <= 0:
                raise ValueError(f'non-positive bond length: {peer!r}')
            peers.append({
                'name': name,
                'kind': 'atom' if target is not None else 'slot',
                'target': target,
                'element': peer.get('element'),
                'length_a': peer.get('length_a'),
            })

        if len(peers) < 2:
            angles = []
        else:
            shape = context.get('shape')
            explicit = center.get('angles')
            if isinstance(explicit, str):
                shape = explicit
                explicit = None
            default = SHAPE_ANGLES.get(shape)
            if explicit is None:
                if default is None:
                    raise ValueError(f'unknown shape {shape!r}')
                angles = [
                    {'between': [peers[first]['name'], peers[second]['name']],
                     'degrees': default, 'source': f'shape:{shape}'}
                    for first in range(len(peers))
                    for second in range(first + 1, len(peers))
                ]
            else:
                names = {peer['name'] for peer in peers}
                angles = []
                for item in explicit:
                    left, right = item['between']
                    if left not in names or right not in names:
                        raise ValueError(f'unknown angle peers {left!r}, {right!r}')
                    if left == right:
                        raise ValueError('angle needs two distinct peers')
                    angles.append({
                        'between': [left, right],
                        'degrees': float(item['degrees']),
                        'source': item.get('source', 'explicit'),
                    })

        centers.append({
            'atom': atom.id,
            'element': atom.element,
            'context': context,
            'peers': peers,
            'angles': angles,
        })
    return {'id': record['id'], 'molecule': record['molecule'], 'centers': centers}


def main() -> None:
    import molecules as molecule_library
    from molecule import parse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--geometry', type=Path, default=DEFAULT_FILE)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()

    records = load(args.geometry)
    by_id = {entry['id']: entry for entry in molecule_library.load_all()}
    rows = []
    for record in records:
        molecule_id = record['molecule']
        if molecule_id not in by_id:
            raise SystemExit(f'geometry {record["id"]}: no molecule {molecule_id!r}')
        molecule = parse(by_id[molecule_id]['syntax'])
        resolved = resolve(record, molecule)
        angle_count = sum(len(center['angles']) for center in resolved['centers'])
        rows.append({
            'id': record['id'],
            'molecule': molecule_id,
            'centers': len(resolved['centers']),
            'angles': angle_count,
            'first_angle': next(
                (angle['degrees'] for center in resolved['centers'] for angle in center['angles']),
                None,
            ),
        })
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    print(f'{len(rows)} geometries, resolved against parsed molecules')
    for row in rows:
        print(
            f"{row['id']:<16} {row['molecule']:<16} "
            f"centers={row['centers']:<2} angles={row['angles']:<2} first={row['first_angle']}"
        )


if __name__ == '__main__':
    main()
