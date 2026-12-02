"""Residue-level peptide chains from a one-letter sequence.

The chain is a graph of residues, not a hand-written atom graph. Each residue
formula comes from `residues.yml`; the peptide formula loses one water per
peptide bond.

    python3 projects/chemlab/peptides.py "MKWVTF"
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from .residues import composition, format_composition, load, formula
except ImportError:
    from residues import composition, format_composition, load, formula

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'residues.yml'


def registry(entries: list[dict]) -> dict[str, dict]:
    return {str(entry['code']).upper(): entry for entry in entries}


def build(sequence: str, entries: list[dict] | None = None) -> dict:
    entries = entries or load(DEFAULT_FILE)
    by_code = registry(entries)
    sequence = str(sequence).strip().upper().replace(' ', '')
    if not sequence:
        raise ValueError('empty peptide sequence')
    bad = sorted(set(sequence) - set(by_code))
    if bad:
        raise ValueError(f'unknown residue code(s): {", ".join(bad)}')

    counts: dict[str, int] = {}
    residues = []
    for index, code in enumerate(sequence):
        entry = by_code[code]
        residue_formula = formula(entry)
        residues.append({
            'index': index,
            'code': code,
            'three': entry['three'],
            'name': entry['name'],
            'name_ru': entry['name_ru'],
            'formula': residue_formula,
            'charge_ph7': entry['charge_ph7'],
            'terminus': 'N' if index == 0 else 'C' if index == len(sequence) - 1 else None,
        })
        for element, count in composition(residue_formula).items():
            counts[element] = counts.get(element, 0) + count

    waters = max(0, len(sequence) - 1)
    counts['H'] = counts.get('H', 0) - 2 * waters
    counts['O'] = counts.get('O', 0) - waters
    for element in list(counts):
        if counts[element] == 0:
            del counts[element]
    charge = sum(int(entry['charge_ph7']) for entry in residues)
    return {
        'sequence': sequence,
        'length': len(sequence),
        'formula': format_composition(counts),
        'charge_ph7': charge,
        'water_losses': waters,
        'residues': residues,
        'bonds': [[index, index + 1] for index in range(len(sequence) - 1)],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sequence')
    parser.add_argument('--file', type=Path, default=DEFAULT_FILE)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        payload = build(args.sequence, load(args.file))
    except ValueError as error:
        raise SystemExit(str(error)) from error
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f"{payload['sequence']}: {payload['length']} residues")
    print(f"formula {payload['formula']}, charge {payload['charge_ph7']:+d}, "
          f"water losses {payload['water_losses']}")
    for residue in payload['residues']:
        print(f"  {residue['index']:>3} {residue['code']} {residue['three']:<3} {residue['formula']}")


if __name__ == '__main__':
    main()
