"""Biopython bridge for biopolymers: length, GC, reverse complement and translation.

The bridge reads the canonical ``primary`` block only. It never changes the
source DSL or the stdlib parser. Biopython is optional and imported lazily, so
``import core.adapters.biopython_bridge`` works on a plain Python install.

Only ``dna``, ``rna`` and ``protein`` documents are handled. Any other kind is
skipped by the CLI and ``check_ir`` instead of being reported as a failure.

    python3 core/adapters/biopython_bridge.py --ir core/ir-dist/all.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Running this file directly puts ``core/adapters`` on sys.path; ``ir`` lives
# one level up. Keep the import working both as a package and as a CLI.
CORE_ROOT = Path(__file__).resolve().parents[1]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

try:
    from .. import ir  # noqa: F401  (parity with the other bridges)
except ImportError:  # running with ``cd core``
    import ir  # noqa: F401

try:
    from . import AdapterUnavailable
except ImportError:
    class AdapterUnavailable(RuntimeError):
        """The optional scientific library behind an adapter is not installed."""


NAME = 'biopython'
DOMAIN = 'biopolymer'
KINDS = frozenset({'dna', 'rna', 'protein'})
NUCLEIC_KINDS = frozenset({'dna', 'rna'})
# The stdlib exporter rounds GC content to four decimals; keep a little slack.
GC_TOLERANCE = 0.001
STANDARD_TABLE = 'Standard'


class BridgeError(ValueError):
    """The primary biopolymer cannot be represented by Biopython."""


def _load():
    try:
        from Bio import __version__
        from Bio.Seq import Seq
    except ImportError as error:
        raise AdapterUnavailable(
            "Biopython is not installed; install the optional sci extra, e.g. "
            "python3 -m pip install biopython"
        ) from error
    return Seq, __version__


def available() -> bool:
    try:
        _load()
    except AdapterUnavailable:
        return False
    return True


def _kind(primary: dict) -> str:
    return str(primary.get('kind') or '').lower()


def _normalise_sequence(primary: dict, kind: str) -> str:
    """Return an upper-case sequence with DNA T / RNA U semantics."""
    raw = primary.get('sequence')
    if not isinstance(raw, str) or not raw.strip():
        raise BridgeError('biopolymer has no sequence')
    sequence = raw.strip().upper().replace(' ', '')
    if kind == 'dna':
        # Tolerate a transcribed literal and compare in DNA space.
        sequence = sequence.replace('U', 'T')
        alphabet = set('ACGT')
    elif kind == 'rna':
        # Tolerate a DNA literal and compare in RNA space.
        sequence = sequence.replace('T', 'U')
        alphabet = set('ACGU')
    else:
        return sequence
    bad = sorted(set(sequence) - alphabet)
    if bad:
        raise BridgeError(f'invalid {kind.upper()} characters: {", ".join(bad)}')
    return sequence


def _gc_content(sequence) -> float:
    length = len(sequence)
    if not length:
        return 0.0
    return (sequence.count('G') + sequence.count('C')) / length


def _analyse(primary: dict, kind: str) -> dict:
    """Recompute the Biopython view of one supported biopolymer."""
    Seq, _ = _load()
    sequence = Seq(_normalise_sequence(primary, kind))
    length = len(sequence)

    if kind == 'protein':
        # A protein literal is already its own translation; GC and a nucleic
        # reverse complement do not apply.
        return {
            'kind': kind,
            'length': length,
            'gc_content': None,
            'reverse_complement': None,
            'translation': str(sequence),
            'codons': [],
            'incomplete_codon': '',
        }

    text = str(sequence)
    complete = length // 3 * 3
    coding = Seq(text[:complete])
    translation = str(coding.translate(table=STANDARD_TABLE, to_stop=True))
    codon_list = [text[index:index + 3] for index in range(0, complete, 3)]
    if kind == 'dna':
        reverse_complement = str(sequence.reverse_complement())
    else:
        reverse_complement = str(sequence.reverse_complement_rna())
    return {
        'kind': kind,
        'length': length,
        'gc_content': round(_gc_content(sequence), 6),
        'reverse_complement': reverse_complement,
        'translation': translation,
        'codons': codon_list,
        'incomplete_codon': text[complete:],
    }


def enrich(document: dict, with_3d: bool = True) -> dict:
    """Return the ``enriched`` block for one biopolymer document.

    ``with_3d`` is accepted for parity with the other bridges but is ignored:
    a sequence has no 3D conformer.
    """
    if document.get('domain') != DOMAIN:
        raise BridgeError(f'expected a {DOMAIN} document')
    primary = document.get('primary')
    if not isinstance(primary, dict):
        raise BridgeError('document has no primary block')
    kind = _kind(primary)
    _, version = _load()
    adapter = f'{NAME}@{version}'
    if kind not in KINDS:
        # Unknown kinds cannot be recomputed; mark them instead of failing.
        return {'adapter': adapter, 'kind': kind, 'skipped': True}
    analysed = _analyse(primary, kind)
    return {'adapter': adapter, **analysed}


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _close(actual, expected, tolerance: float) -> bool:
    return _number(actual) and abs(float(actual) - float(expected)) <= tolerance


def verify(primary: dict, enriched: dict) -> list[str]:
    """Compare the primary and enriched blocks with a fresh Biopython pass."""
    if enriched.get('skipped'):
        return []
    kind = _kind(primary)
    if kind not in KINDS:
        # Unknown/unsupported kinds are skipped rather than treated as errors.
        return []
    try:
        expected = _analyse(primary, kind)
    except (BridgeError, ValueError, TypeError) as error:
        return [str(error)]

    errors = []
    expected_length = expected['length']

    primary_length = primary.get('length')
    if primary_length is not None and primary_length != expected_length:
        errors.append(
            f'length differs: primary {primary_length}, computed {expected_length}'
        )
    enriched_length = enriched.get('length')
    if enriched_length != expected_length:
        errors.append(
            f'length differs: enriched {enriched_length}, computed {expected_length}'
        )

    if kind in NUCLEIC_KINDS:
        expected_gc = expected['gc_content']
        primary_gc = primary.get('gc_content')
        if primary_gc is not None and not _close(
            primary_gc, expected_gc, GC_TOLERANCE
        ):
            errors.append(
                f'GC content differs: primary {primary_gc}, computed {expected_gc}'
            )
        enriched_gc = enriched.get('gc_content')
        if not _close(enriched_gc, expected_gc, GC_TOLERANCE):
            errors.append(
                f'GC content differs: enriched {enriched_gc}, computed {expected_gc}'
            )
        enriched_rc = enriched.get('reverse_complement')
        if enriched_rc != expected['reverse_complement']:
            errors.append(
                f"reverse complement differs: enriched {enriched_rc}, "
                f"computed {expected['reverse_complement']}"
            )
    else:
        if primary.get('gc_content') is not None:
            errors.append('protein gc_content must be null')
        if enriched.get('gc_content') is not None:
            errors.append('protein gc_content must be null')
        if enriched.get('reverse_complement') is not None:
            errors.append('protein reverse_complement must be null')

    expected_translation = expected['translation']
    primary_translation = primary.get('translation')
    if primary_translation is not None and primary_translation != expected_translation:
        errors.append(
            f'translation differs: primary {primary_translation}, '
            f'computed {expected_translation}'
        )
    enriched_translation = enriched.get('translation')
    if enriched_translation != expected_translation:
        errors.append(
            f'translation differs: enriched {enriched_translation}, '
            f'computed {expected_translation}'
        )

    if 'codons' in primary:
        primary_codons = primary.get('codons')
        if primary_codons != expected['codons']:
            errors.append(
                f"codons differ: primary {primary_codons}, computed {expected['codons']}"
            )
        enriched_codons = enriched.get('codons')
        if enriched_codons != expected['codons']:
            errors.append(
                f"codons differ: enriched {enriched_codons}, computed {expected['codons']}"
            )
    if 'incomplete_codon' in primary:
        primary_remainder = primary.get('incomplete_codon')
        if primary_remainder != expected['incomplete_codon']:
            errors.append(
                f'incomplete codon differs: primary {primary_remainder!r}, '
                f"computed {expected['incomplete_codon']!r}"
            )
        enriched_remainder = enriched.get('incomplete_codon')
        if enriched_remainder != expected['incomplete_codon']:
            errors.append(
                f'incomplete codon differs: enriched {enriched_remainder!r}, '
                f"computed {expected['incomplete_codon']!r}"
            )
    return errors


def check_ir(document: dict) -> list[str]:
    """Non-invasive structural check; does not modify the document."""
    if document.get('domain') != DOMAIN:
        return [f'Biopython bridge only handles {DOMAIN} documents']
    primary = document.get('primary')
    if not isinstance(primary, dict):
        return ['document has no primary block']
    kind = _kind(primary)
    if kind not in KINDS:
        # Unknown kinds are skipped, not failed.
        return []
    try:
        _analyse(primary, kind)
    except Exception as error:
        return [str(error)]
    enriched = document.get('enriched') or {}
    if enriched:
        return verify(primary, enriched)
    return []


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
    checked = 0
    skipped = 0
    for document in documents:
        primary = document.get('primary')
        if not isinstance(primary, dict) or _kind(primary) not in KINDS:
            skipped += 1
            continue
        checked += 1
        try:
            enriched = enrich(document)
        except BridgeError as error:
            failures.append((document['id'], str(error)))
            continue
        errors = verify(primary, enriched)
        if errors:
            failures.append((document['id'], '; '.join(errors)))
    if args.json:
        print(json.dumps(
            {
                'checked': checked,
                'skipped': skipped,
                'failures': failures,
            },
            ensure_ascii=False,
            indent=2,
        ))
    else:
        suffix = f', {skipped} skipped' if skipped else ''
        print(f'{checked} biopolymers{suffix}, {len(failures)} failures')
        for identifier, error in failures:
            print(f'  {identifier}: {error}')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
