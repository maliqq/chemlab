"""Load the polysaccharide table and build residue graphs.

The YAML data keeps the repeat unit, linkage and degree of polymerization. The
sugar ring itself is built by [`sugars.py`](sugars.py): pyranose/furanose
substituent stereochemistry, alpha/beta-1,4 chains and alpha-1,6 branches.

    python3 core/polysaccharides.py
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

try:
    from . import sugars
except ImportError:
    import sugars

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'polysaccharides.yml'
REQUIRED = ('id', 'name', 'name_ru', 'syntax', 'linkage', 'structure', 'dp')
SYNTAX_RE = re.compile(r'^(?P<unit>[a-z]+)\{(?P<count>[0-9]+)\}$')
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')

# Residue formulas after the glycosidic water loss.
UNIT_FORMULAS = {
    'glc': 'C6H10O5',      # anhydroglucose
    'fru': 'C6H10O5',      # anhydrofructose
    'gal': 'C6H10O5',      # anhydrogalactose
    'man': 'C6H10O5',      # anhydromannose
    'xyl': 'C5H8O4',       # anhydoxylose
    'glcnac': 'C8H13NO5',  # N-acetylglucosamine residue
}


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
        return text


def load(path: Path = DEFAULT_FILE) -> list[dict]:
    entries: list[dict] = []
    current: dict | None = None
    in_polymers = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == 'polymers:':
            in_polymers = True
            continue
        if not in_polymers:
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


def parse_syntax(syntax: str) -> tuple[str, int]:
    match = SYNTAX_RE.match(str(syntax).strip())
    if not match:
        raise ValueError(f'invalid polymer syntax {syntax!r}; expected unit{{count}}')
    unit = match.group('unit')
    if unit not in UNIT_FORMULAS:
        raise ValueError(f'unknown repeat unit {unit!r}')
    count = int(match.group('count'))
    if count < 1:
        raise ValueError('repeat count must be positive')
    return unit, count


def validate(entries: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        label = entry.get('id') or f'entry #{index + 1}'
        for field in REQUIRED:
            if not entry.get(field):
                errors.append(f'{label}: missing {field}')
        if entry.get('id') in seen:
            errors.append(f'{label}: duplicate id')
        seen.add(entry.get('id'))
        if not entry.get('syntax'):
            continue
        try:
            unit, count = parse_syntax(str(entry['syntax']))
        except ValueError as error:
            errors.append(f'{label}: {error}')
            continue
        if entry.get('dp') != count:
            errors.append(f"{label}: dp {entry.get('dp')} != syntax count {count}")
        if not entry.get('linkage'):
            errors.append(f'{label}: missing linkage')
        if entry.get('structure') not in {'linear', 'branched', 'highly branched'}:
            errors.append(f"{label}: unsupported structure {entry.get('structure')!r}")
        if not UNIT_FORMULAS.get(unit):
            errors.append(f'{label}: no residue formula for {unit}')
    return errors


def build_graph(entry: dict, residues: int = 3):
    """Build a small residue graph for one polymer entry.

    ``residues`` is the model size used for tests and display; the YAML DP can
    be much larger. Branched entries get one alpha-1,6 branch of two residues.
    """
    if residues < 1:
        raise ValueError('residues must be positive')
    unit, _ = parse_syntax(str(entry['syntax']))
    linkage = str(entry.get('linkage', ''))
    if 'beta-1,4' in linkage:
        base = 'beta-1,4'
    elif 'alpha-1,4' in linkage:
        base = 'alpha-1,4'
    else:
        raise ValueError(f"unsupported linkage {linkage!r}")
    branches = ()
    if 'alpha-1,6' in linkage and entry.get('structure') != 'linear':
        branches = ((max(0, residues // 2), 2),)
    return sugars.polymer(unit, residues, base, branches)


def report(entries: list[dict]) -> list[dict]:
    rows = []
    for entry in entries:
        unit, count = parse_syntax(str(entry['syntax']))
        formula = f'({UNIT_FORMULAS[unit]})n'
        graph = build_graph(entry, 3)
        rows.append({
            'id': entry['id'],
            'formula': formula,
            'unit': unit,
            'count': count,
            'linkage': entry['linkage'],
            'structure': entry['structure'],
            'syntax': entry['syntax'],
            'graph_formula': graph.formula(),
            'graph_atoms': len(graph.atoms),
            'graph_bonds': len(graph.bonds),
        })
    return rows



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
    print(f'{len(rows)} polysaccharides, residue formulas derived from the unit table')
    for row in rows:
        print(
            f"{row['id']:<14} {row['formula']:<12} "
            f"dp {row['count']:>7}  {row['linkage']:<28} {row['structure']}"
        )


if __name__ == '__main__':
    main()
