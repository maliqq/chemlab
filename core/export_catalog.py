"""Export the molecule library for the Three.js catalog.

The catalog page needs graphs, formulas and masses, not the YAML loader. This
script flattens the molecule and medicine tables into one JSON file while
keeping the DSL as the source of truth.

    python3 core/export_catalog.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from .molecule import parse
    from . import composition
    from . import molecules as molecule_library
    from . import farm
    from . import geometry as geometry_library
except ImportError:
    from molecule import parse
    import composition
    import molecules as molecule_library
    import farm
    import geometry as geometry_library

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'catalog-data.json'

ADME = json.loads((ROOT / 'adme-data.json').read_text(encoding='utf-8')) if (ROOT / 'adme-data.json').exists() else {}

GEOMETRY = {
    entry['molecule']: {'centers': entry['centers']}
    for entry in geometry_library.load()
    if entry.get('molecule')
}

CATEGORY_RU = {
    'alkali metal': 'щелочные металлы',
    'alkaline earth metal': 'щёлочноземельные металлы',
    'transition metal': 'переходные металлы',
    'post-transition metal': 'постпереходные металлы',
    'metalloid': 'металлоиды',
    'nonmetal': 'неметаллы',
    'halogen': 'галогены',
    'noble gas': 'благородные газы',
    'lanthanide': 'лантаноиды',
    'actinide': 'актиноиды',
}


def _record(entry: dict, layer: str, source: str, enrich: bool = False) -> dict:
    molecule = parse(str(entry['syntax']))
    payload = molecule.to_dict()
    category = entry.get('category') or entry.get('drug_class') or source
    record = {
        'id': entry['id'],
        'name': entry['name'],
        'name_ru': entry['name_ru'],
        'formula': payload['formula'],
        'mass': payload['mass'],
        'category': category,
        'layer': layer,
        'source': source,
        'syntax': entry['syntax'],
        'atoms': [
            {
                'id': atom['id'],
                'element': atom['element'],
                'aromatic': atom['aromatic'],
                'hydrogens': atom['hydrogens'],
            }
            for atom in payload['atoms']
        ],
        'bonds': [
            {
                'a': bond['a'],
                'b': bond['b'],
                'order': bond['order'],
                'aromatic': bond['aromatic'],
            }
            for bond in payload['bonds']
        ],
        'cycles': [
            {
                'atoms': cycle['atoms'],
                'size': cycle['size'],
                'aromatic': cycle['aromatic'],
            }
            for cycle in payload['cycles']
        ],
    }
    if entry['id'] in GEOMETRY:
        record['geometry'] = GEOMETRY[entry['id']]
    if entry['id'] in ADME:
        record['adme'] = ADME[entry['id']]
    note = entry.get('note') or entry.get('indication')
    if note:
        record['note'] = note
    if enrich:
        record.update(_enrich(record))
    return record


def _enrich(record: dict) -> dict:
    """Attach optional RDKit data without making it a build dependency."""
    try:
        from .adapters import AdapterUnavailable, rdkit_bridge
    except ImportError:
        from adapters import AdapterUnavailable, rdkit_bridge
    primary = {
        'formula': record['formula'],
        'mass_g_mol': record['mass'],
        'net_charge': 0,
        'atoms': [
            {
                'id': atom['id'],
                'element': atom['element'],
                'charge_formal': 0,
                'hydrogens': atom['hydrogens'],
            }
            for atom in record['atoms']
        ],
        'bonds': record['bonds'],
    }
    try:
        enriched = rdkit_bridge.enrich({'domain': 'molecule', 'primary': primary})
    except AdapterUnavailable as error:
        raise SystemExit(str(error)) from error
    return {
        'coords_3d': enriched.get('coords_3d'),
        'adme': enriched.get('adme'),
        'canonical_smiles': enriched.get('canonical_smiles'),
        'inchikey': enriched.get('inchikey'),
        'sssr': enriched.get('sssr'),
    }


def build(enrich: bool = False) -> dict:
    items: list[dict] = []
    for path in molecule_library.DEFAULT_FILES:
        layer = 'inorganic' if path.name.startswith('inorganic') else 'organic'
        for entry in molecule_library.load(path):
            items.append(_record(entry, layer, 'molecule', enrich))

    for entry in farm.load(farm.DEFAULT_FILE):
        items.append(_record(entry, 'medicine', 'medicine', enrich))

    ids = [item['id'] for item in items]
    if len(ids) != len(set(ids)):
        duplicates = sorted({value for value in ids if ids.count(value) > 1})
        raise SystemExit(f'duplicate catalog ids: {duplicates}')

    symbols = sorted({atom['element'] for item in items for atom in item['atoms']})
    element_data = {}
    for symbol in symbols:
        resolved = composition.resolve_element(symbol)
        resolved['category_ru'] = CATEGORY_RU[resolved['category']]
        element_data[symbol] = resolved

    return {
        'count': len(items),
        'elements': element_data,
        'items': items,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    parser.add_argument('--sci', action='store_true', help='enrich with RDKit where available')
    args = parser.parse_args()

    catalog = build(enrich=args.sci)
    errors = []
    for item in catalog['items']:
        if not item['atoms']:
            errors.append(f"{item['id']}: no atoms")
        if not item['formula']:
            errors.append(f"{item['id']}: no formula")
        if not item['mass']:
            errors.append(f"{item['id']}: no mass")
    if errors:
        raise SystemExit('\n'.join(errors))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(catalog, ensure_ascii=False, separators=(',', ':')) + '\n',
        encoding='utf-8',
    )
    print(f"{args.out} ({catalog['count']} molecules)")


if __name__ == '__main__':
    main()
