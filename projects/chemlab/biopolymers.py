"""Load DNA/RNA/protein literals and compute codons, pairs and loops.

The MVP is machine-readable: `sequence` is a literal string and `pairs` is an
explicit list of zero-based index pairs. Dot-bracket is not read here.

    python3 projects/chemlab/biopolymers.py
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from codons import (
    DNA_ALPHABET,
    PROTEIN_ALPHABET,
    RNA_ALPHABET,
    codons,
    gc_content,
    normalize,
    translate,
)
from loops import analyze as analyze_loops

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'biopolymers.yml'
REQUIRED = ('id', 'type', 'sequence')
ITEM_RE = re.compile(r'^\s*-\s+([a-z_]+):\s*(.*)$')
FIELD_RE = re.compile(r'^\s+([a-z_]+):\s*(.*)$')
COMPLEMENT = {'A': {'T', 'U'}, 'T': {'A'}, 'U': {'A'}, 'G': {'C'}, 'C': {'G'}}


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
    if text.startswith('[') or text.startswith('{'):
        return json.loads(text)
    try:
        return int(text)
    except ValueError:
        return text


def load(path: Path = DEFAULT_FILE) -> list[dict]:
    entries: list[dict] = []
    current: dict | None = None
    in_biopolymers = False
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.strip() == 'biopolymers:':
            in_biopolymers = True
            continue
        if not in_biopolymers:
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
    for entry in entries:
        entry.setdefault('pairs', [])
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
        kind = str(entry.get('type', '')).lower()
        if kind not in {'dna', 'rna', 'protein'}:
            errors.append(f'{label}: type must be dna, rna or protein')
            continue
        try:
            sequence = str(entry['sequence']).strip().upper().replace(' ', '')
            if kind == 'protein':
                bad = sorted(set(sequence) - PROTEIN_ALPHABET - {'*'})
                if bad:
                    raise ValueError(f'invalid protein characters: {", ".join(bad)}')
            else:
                normalize(sequence, kind)
        except ValueError as error:
            errors.append(f'{label}: {error}')
            continue
        pairs = entry.get('pairs') or []
        if kind == 'protein' and pairs:
            errors.append(f'{label}: protein entries must not have base pairs')
            continue
        try:
            analyze_loops(len(sequence), pairs)
        except ValueError as error:
            errors.append(f'{label}: {error}')
    return errors


def _pair_warnings(entry: dict) -> list[str]:
    kind = str(entry['type']).lower()
    if kind == 'protein':
        return []
    sequence = normalize(str(entry['sequence']), kind)
    warnings = []
    for pair in entry.get('pairs') or []:
        i, j = int(pair[0]), int(pair[1])
        left, right = sequence[i], sequence[j]
        if right not in COMPLEMENT.get(left, set()):
            warnings.append(f'noncanonical pair {i}-{j}: {left}-{right}')
    return warnings


def report(entries: list[dict]) -> list[dict]:
    rows = []
    for entry in entries:
        kind = str(entry['type']).lower()
        sequence = str(entry['sequence']).strip().upper().replace(' ', '')
        pairs = entry.get('pairs') or []
        loops = analyze_loops(len(sequence), pairs) if kind != 'protein' else {
            'pair_count': 0, 'pairs': [], 'pseudoknot': False, 'crossings': [],
            'loops': [], 'exterior': [],
        }
        row = {
            'id': entry['id'],
            'type': kind,
            'length': len(sequence),
            'gc_content': round(gc_content(sequence, kind), 4) if kind != 'protein' else None,
            'translation': translate(sequence, kind, stop_at_stop=True) if kind != 'protein' else sequence,
            'loops': loops,
            'warnings': _pair_warnings(entry),
            'syntax': sequence,
        }
        if kind != 'protein':
            codon_list, remainder = codons(sequence, kind)
            row['codons'] = codon_list
            row['incomplete_codon'] = remainder
        rows.append(row)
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
    print(f'{len(rows)} biopolymers, pairs are explicit and loops are computed')
    for row in rows:
        loop_types = ', '.join(loop['type'] for loop in row['loops']['loops']) or '-'
        print(
            f"{row['id']:<20} {row['type']:<7} n={row['length']:<3} "
            f"loops={loop_types:<24} {row['translation']}"
        )


if __name__ == '__main__':
    main()
