"""Amino acid residue registry (`residues.yml`).

A residue is a template reference plus a side-chain DSL fragment. The formula is
derived by parsing the template expansion; it is not stored.

    python3 projects/chemlab/residues.py
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

try:
    from .molecule import MoleculeError, parse
except ImportError:
    from molecule import MoleculeError, parse

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'residues.yml'
REQUIRED = ('code', 'three', 'name', 'name_ru', 'template', 'side_chain', 'charge_ph7')
ITEM_RE = re.compile(r'^\s*-\s+([a-z0-9_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z0-9_]+):\s*(.*)$')
FORMULA_RE = re.compile(r'([A-Z][a-z]?)(\d*)')
FORMULA_ORDER = [
    'C', 'H', 'N', 'O', 'S', 'P', 'F', 'Cl', 'Br', 'I',
]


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
    try:
        return int(text)
    except ValueError:
        return text


def load(path: Path = DEFAULT_FILE) -> list[dict]:
    entries: list[dict] = []
    current: dict | None = None
    in_residues = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == 'residues:':
            in_residues = True
            continue
        if not in_residues:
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


def syntax(entry: dict) -> str:
    template = str(entry['template'])
    side_chain = str(entry.get('side_chain') or '').strip()
    if side_chain:
        return f'@{template}:side_chain - {side_chain}'
    return f'@{template}'


def formula(entry: dict) -> str:
    return parse(syntax(entry)).formula()


def composition(formula_text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    position = 0
    for match in FORMULA_RE.finditer(formula_text):
        if match.start() != position:
            raise ValueError(f'invalid formula {formula_text!r}')
        element, number = match.group(1), match.group(2)
        counts[element] = counts.get(element, 0) + (int(number) if number else 1)
        position = match.end()
    if position != len(formula_text) or not counts:
        raise ValueError(f'invalid formula {formula_text!r}')
    return counts


def format_composition(counts: dict[str, int]) -> str:
    if 'C' in counts:
        order = ['C', 'H'] + sorted(key for key in counts if key not in {'C', 'H'})
    else:
        order = sorted(counts, key=lambda key: (FORMULA_ORDER.index(key) if key in FORMULA_ORDER else 99, key))
    return ''.join(
        key + (str(counts[key]) if counts[key] > 1 else '')
        for key in order
        if counts.get(key)
    )


def validate(entries: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        label = entry.get('code') or f'entry #{index + 1}'
        for field in REQUIRED:
            if field not in entry:
                errors.append(f'{label}: missing {field}')
        if entry.get('code') in seen:
            errors.append(f'{label}: duplicate code')
        seen.add(entry.get('code'))
        try:
            parse(syntax(entry))
        except (MoleculeError, KeyError, ValueError) as error:
            errors.append(f'{label}: {error}')
    return errors


def report(entries: list[dict]) -> list[dict]:
    rows = []
    for entry in entries:
        molecule = parse(syntax(entry))
        rows.append({
            'code': entry['code'],
            'three': entry['three'],
            'name': entry['name'],
            'name_ru': entry['name_ru'],
            'formula': molecule.formula(),
            'charge_ph7': entry['charge_ph7'],
            'syntax': syntax(entry),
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
    print(f'{len(rows)} amino acid residues, formulas derived from templates + side chains')
    for row in rows:
        print(f"{row['code']} {row['three']:<3} {row['formula']:<12} charge {row['charge_ph7']:+d}  {row['name']}")


if __name__ == '__main__':
    main()
