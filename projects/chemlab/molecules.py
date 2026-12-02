"""Load and validate the small-molecule library.

`molecules.yml` is a flat list on purpose, so this loader does not need a full
YAML dependency. The formula is not stored separately: every entry is defined
by its `syntax`, and the display formula is computed by `molecule.py`.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

try:
    from . import composition
    from .molecule import MoleculeError, parse
except ImportError:
    import composition
    from molecule import MoleculeError, parse

ROOT = Path(__file__).resolve().parent
DEFAULT_FILES = (ROOT / 'inorganic.yml', ROOT / 'organic.yml')
REQUIRED = ('id', 'name', 'name_ru', 'syntax', 'category')
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')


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


def load(path: Path | None = None) -> list[dict]:
    """Parse one flat `molecules:` YAML file."""
    path = Path(path) if path is not None else DEFAULT_FILES[0]
    entries: list[dict] = []
    current: dict | None = None
    in_molecules = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == 'molecules:':
            in_molecules = True
            continue
        if not in_molecules:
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


def load_all(paths=DEFAULT_FILES) -> list[dict]:
    entries: list[dict] = []
    for path in paths:
        entries.extend(load(Path(path)))
    return entries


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
            molecule = parse(str(entry['syntax']))
        except MoleculeError as error:
            errors.append(f'{label}: syntax error: {error}')
            continue
        if not molecule.atoms:
            errors.append(f'{label}: parsed graph has no atoms')
        if not molecule.formula():
            errors.append(f'{label}: parsed graph has no formula')
    return errors


def report(entries: list[dict]) -> list[dict]:
    rows = []
    for entry in entries:
        molecule = parse(str(entry['syntax']))
        rows.append({
            'id': entry['id'],
            'formula': molecule.formula(),
            'mass': composition.molecular_mass(molecule),
            'atoms': len(molecule.atoms),
            'bonds': len(molecule.bonds),
            'rings': len(molecule.rings),
            'syntax': entry['syntax'],
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, action='append', help='YAML file; repeat for more')
    parser.add_argument('--json', action='store_true', help='print the parsed table as JSON')
    args = parser.parse_args()

    entries = load_all(args.file or DEFAULT_FILES)
    errors = validate(entries)
    if errors:
        for error in errors:
            print(f'ERROR {error}')
        raise SystemExit(1)
    rows = report(entries)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    print(f'{len(rows)} molecules, every formula is derived from the DSL')
    for row in rows:
        print(
            f"{row['id']:<22} {row['formula']:<10} "
            f"{row['mass']:>8.3f} g/mol  {row['atoms']:>2} atoms "
            f"{row['bonds']:>2} bonds {row['rings']} rings   {row['syntax']}"
        )


if __name__ == '__main__':
    main()
