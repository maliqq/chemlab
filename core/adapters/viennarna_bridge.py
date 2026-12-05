"""ViennaRNA bridge for nucleic acids: MFE, dot-bracket and base pairs.

The bridge reads the canonical ``primary`` block only. It never changes the
source DSL or the stdlib parser. ViennaRNA is optional and imported lazily, so
``import core.adapters.viennarna_bridge`` works on a plain Python install.

DNA is folded as RNA by converting ``T`` to ``U``; the returned indices stay
zero-based and address the original sequence.

    python3 core/adapters/viennarna_bridge.py --ir core/ir-dist/all.json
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
    from . import AdapterUnavailable
except ImportError:
    class AdapterUnavailable(RuntimeError):
        """The optional scientific library behind an adapter is not installed."""


NAME = 'viennarna'
DOMAIN = 'biopolymer'
NUCLEIC_KINDS = frozenset({'rna', 'dna'})


class BridgeError(ValueError):
    """The primary biopolymer cannot be folded by ViennaRNA."""


def _load():
    try:
        import RNA
    except ImportError as error:
        raise AdapterUnavailable(
            "ViennaRNA is not installed; install the optional sci extra, e.g. "
            "python3 -m pip install viennarna"
        ) from error
    return RNA, getattr(RNA, '__version__', 'unknown')


def available() -> bool:
    try:
        _load()
    except AdapterUnavailable:
        return False
    return True


def _sequence(primary: dict) -> tuple[str, str]:
    """Return ``(kind, sequence)`` with DNA normalised to the RNA alphabet."""
    kind = str(primary.get('kind') or '').lower()
    if kind not in NUCLEIC_KINDS:
        raise BridgeError(f'ViennaRNA bridge does not fold {kind or "unknown"} sequences')
    sequence = str(primary.get('sequence') or '').strip().upper().replace(' ', '')
    if not sequence:
        raise BridgeError('biopolymer has no sequence')
    if kind == 'dna':
        sequence = sequence.replace('T', 'U')
    return kind, sequence


def _parse_structure(structure: str) -> list[list[int]]:
    """Convert a dot-bracket string into sorted zero-based pairs."""
    stack: list[int] = []
    pairs: list[list[int]] = []
    for index, character in enumerate(structure):
        if character == '(':
            stack.append(index)
        elif character == ')':
            if not stack:
                raise BridgeError(
                    f'dot-bracket closes before it opens at position {index}'
                )
            pairs.append([stack.pop(), index])
        elif character != '.':
            raise BridgeError(
                f'dot-bracket has an unexpected character {character!r} '
                f'at position {index}'
            )
    if stack:
        raise BridgeError('dot-bracket has unclosed opening brackets')
    pairs.sort()
    return pairs


def _crosses(first: tuple[int, int], second: tuple[int, int]) -> bool:
    a, b = first
    c, d = second
    return (a < c < b < d) or (c < a < d < b)


def _crossings(pairs: list[list[int]]) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    crossings = []
    for index, first in enumerate(pairs):
        for second in pairs[index + 1:]:
            if _crosses(tuple(first), tuple(second)):
                crossings.append((tuple(first), tuple(second)))
    return crossings


def _normalise_pairs(pairs, length: int) -> tuple[list[str], list[list[int]]]:
    """Validate pair bounds and shape; return errors and sorted pairs."""
    errors: list[str] = []
    normalised: list[list[int]] = []
    if pairs is None:
        pairs = []
    if not isinstance(pairs, (list, tuple)):
        return ['base pairs are not a list'], normalised
    for pair in pairs:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            errors.append(f'base pair must have two indices: {pair!r}')
            continue
        try:
            i, j = int(pair[0]), int(pair[1])
        except (TypeError, ValueError):
            errors.append(f'base pair has a non-integer index: {pair!r}')
            continue
        if not (0 <= i < j < length):
            errors.append(f'base pair out of range: {pair!r} for length {length}')
            continue
        normalised.append([i, j])
    normalised.sort()
    if len({tuple(pair) for pair in normalised}) != len(normalised):
        errors.append('duplicate base pair')
    return errors, normalised


def _fold(primary: dict):
    RNA, version = _load()
    _, sequence = _sequence(primary)
    try:
        structure, mfe = RNA.fold(sequence)
    except Exception as error:
        raise BridgeError(f'ViennaRNA could not fold the sequence: {error}') from error
    return version, sequence, str(structure), float(mfe)


def enrich(document: dict) -> dict:
    """Return the ``enriched`` block for one nucleic-acid document."""
    if document.get('domain') != DOMAIN:
        raise BridgeError(f'expected a {DOMAIN} document')
    primary = document.get('primary')
    if not isinstance(primary, dict):
        raise BridgeError('document has no primary block')
    version, _, structure, mfe = _fold(primary)
    return {
        'adapter': f'viennarna@{version}',
        'mfe': round(mfe, 6),
        'structure': structure,
        'pairs': _parse_structure(structure),
    }


def verify(primary: dict, enriched: dict) -> list[str]:
    """Check the enriched folding against the primary sequence."""
    errors = []
    sequence = str(primary.get('sequence') or '')
    length = len(sequence)
    if not length:
        errors.append('primary sequence is empty')

    mfe = enriched.get('mfe')
    if not isinstance(mfe, (int, float)) or isinstance(mfe, bool):
        errors.append('enriched mfe is missing')
    elif not math.isfinite(float(mfe)):
        errors.append('enriched mfe is not finite')

    structure = enriched.get('structure')
    derived: list[list[int]] | None = None
    if not isinstance(structure, str):
        errors.append('enriched structure is missing')
    else:
        if len(structure) != length:
            errors.append(
                f'dot-bracket length {len(structure)} does not match sequence length {length}'
            )
        try:
            derived = _parse_structure(structure)
        except BridgeError as error:
            errors.append(str(error))

    pair_errors, pairs = _normalise_pairs(enriched.get('pairs'), length)
    errors.extend(pair_errors)
    if not pair_errors:
        crossings = _crossings(pairs)
        pseudoknot = bool(enriched.get('pseudoknot') or primary.get('pseudoknot'))
        if crossings and not pseudoknot:
            formatted = ', '.join(f'{first}-{second}' for first, second in crossings)
            errors.append(f'base pairs cross without a pseudoknot: {formatted}')
        elif derived is not None and not crossings and derived != pairs:
            errors.append(
                f'base pairs do not match the dot-bracket: pairs {pairs}, '
                f'dot-bracket {derived}'
            )
    return errors


def check_ir(document: dict) -> list[str]:
    """Non-invasive structural check; does not modify the document."""
    if document.get('domain') != DOMAIN:
        return [f'ViennaRNA bridge only handles {DOMAIN} documents']
    primary = document.get('primary')
    if not isinstance(primary, dict):
        return ['document has no primary block']
    kind = str(primary.get('kind') or '').lower()
    if kind not in NUCLEIC_KINDS:
        return []

    errors = []
    try:
        _, sequence, _, _ = _fold(primary)
    except Exception as error:
        return [str(error)]

    pair_errors, pairs = _normalise_pairs(primary.get('pairs'), len(sequence))
    errors.extend(pair_errors)
    if not pair_errors:
        crossings = _crossings(pairs)
        if crossings and not bool(primary.get('pseudoknot')):
            formatted = ', '.join(f'{first}-{second}' for first, second in crossings)
            errors.append(f'primary base pairs cross without a pseudoknot: {formatted}')

    enriched = document.get('enriched') or {}
    if enriched:
        errors.extend(verify(primary, enriched))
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
        and str((document.get('primary') or {}).get('kind') or '').lower()
        in NUCLEIC_KINDS
    ]
    failures = []
    for document in documents:
        try:
            enriched = enrich(document)
        except BridgeError as error:
            failures.append((document['id'], str(error)))
            continue
        errors = verify(document['primary'], enriched)
        errors.extend(check_ir(document))
        if errors:
            failures.append((document['id'], '; '.join(errors)))
    if args.json:
        print(json.dumps(
            {'checked': len(documents), 'failures': failures},
            ensure_ascii=False,
            indent=2,
        ))
    else:
        print(f'{len(documents)} nucleic acids, {len(failures)} failures')
        for identifier, error in failures:
            print(f'  {identifier}: {error}')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
