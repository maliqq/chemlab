"""Transcription, splicing, mutation classes, alignment and Hardy–Weinberg.

The module works on literal DNA/RNA strings and the standard genetic code from
`codons.py`. Splicing takes explicit exon intervals; mutation classification
compares two coding sequences; alignment is global Needleman–Wunsch.

    python3 core/genetics.py
"""

from __future__ import annotations

import argparse

try:
    from . import codons as genetic_code
except ImportError:
    import codons as genetic_code


class GeneticsError(ValueError):
    """Invalid sequence, exon interval or allele frequency."""


def normalize_dna(sequence: str) -> str:
    return genetic_code.normalize(sequence, 'dna')


def transcribe(dna: str, template: bool = False) -> str:
    """Coding strand DNA → mRNA; ``template=True`` complements first."""
    sequence = normalize_dna(dna)
    if template:
        sequence = sequence.translate(genetic_code.DNA_COMPLEMENT)
    return sequence.replace('T', 'U')


def replicate(dna: str) -> tuple[str, str]:
    """Return the parental strand and its newly synthesised complement."""
    sequence = normalize_dna(dna)
    return sequence, sequence.translate(genetic_code.DNA_COMPLEMENT)


def splice(dna: str, exons: list[tuple[int, int]]) -> dict:
    """Concatenate 0-based half-open exon intervals and report the introns."""
    sequence = normalize_dna(dna)
    if not exons:
        raise GeneticsError('at least one exon is required')
    ordered = sorted((int(start), int(end)) for start, end in exons)
    previous_end = 0
    for start, end in ordered:
        if not (0 <= start < end <= len(sequence)):
            raise GeneticsError(f'exon out of range: {(start, end)}')
        if start < previous_end:
            raise GeneticsError('exons must not overlap')
        previous_end = end
    spliced = ''.join(sequence[start:end] for start, end in ordered)
    introns = []
    cursor = 0
    for start, end in ordered:
        if cursor < start:
            introns.append(sequence[cursor:start])
        cursor = end
    if cursor < len(sequence):
        introns.append(sequence[cursor:])
    return {'mrna': spliced.replace('T', 'U'), 'dna': spliced, 'introns': introns}


def classify_mutation(reference: str, alternate: str) -> dict:
    """Classify a coding-sequence substitution/indel against the reference."""
    reference = normalize_dna(reference)
    alternate = normalize_dna(alternate)
    if reference == alternate:
        return {'type': 'none', 'position': None}
    if len(reference) != len(alternate):
        kind = 'frameshift' if abs(len(reference) - len(alternate)) % 3 else 'inframe_indel'
        return {'type': kind, 'position': None}
    position = next(
        (index for index, (left, right) in enumerate(zip(reference, alternate)) if left != right),
        None,
    )
    codon_index = position // 3
    start = codon_index * 3
    reference_codon = reference[start:start + 3]
    alternate_codon = alternate[start:start + 3]
    if len(reference_codon) < 3:
        return {'type': 'noncoding', 'position': position}
    reference_aa = genetic_code.DNA_CODONS[reference_codon]
    alternate_aa = genetic_code.DNA_CODONS[alternate_codon]
    if reference_aa == alternate_aa:
        kind = 'synonymous'
    elif alternate_aa == '*':
        kind = 'nonsense'
    elif reference_aa == '*':
        kind = 'stop_loss'
    else:
        kind = 'missense'
    return {
        'type': kind,
        'position': position,
        'codon_index': codon_index,
        'reference_codon': reference_codon,
        'alternate_codon': alternate_codon,
        'reference_aa': reference_aa,
        'alternate_aa': alternate_aa,
    }


def needleman_wunsch(reference: str, query: str, match: int = 2,
                     mismatch: int = -1, gap: int = -2) -> dict:
    """Global alignment; returns aligned strings, score and identity."""
    reference = normalize_dna(reference)
    query = normalize_dna(query)
    rows, columns = len(reference), len(query)
    score = [[0] * (columns + 1) for _ in range(rows + 1)]
    trace = [[''] * (columns + 1) for _ in range(rows + 1)]
    for row in range(1, rows + 1):
        score[row][0] = row * gap
        trace[row][0] = 'up'
    for column in range(1, columns + 1):
        score[0][column] = column * gap
        trace[0][column] = 'left'
    for row in range(1, rows + 1):
        for column in range(1, columns + 1):
            diagonal = score[row - 1][column - 1] + (
                match if reference[row - 1] == query[column - 1] else mismatch
            )
            up = score[row - 1][column] + gap
            left = score[row][column - 1] + gap
            best = max(diagonal, up, left)
            score[row][column] = best
            trace[row][column] = 'diag' if best == diagonal else ('up' if best == up else 'left')
    aligned_reference = []
    aligned_query = []
    row, column = rows, columns
    while row or column:
        direction = trace[row][column]
        if direction == 'diag':
            aligned_reference.append(reference[row - 1])
            aligned_query.append(query[column - 1])
            row -= 1
            column -= 1
        elif direction == 'up':
            aligned_reference.append(reference[row - 1])
            aligned_query.append('-')
            row -= 1
        else:
            aligned_reference.append('-')
            aligned_query.append(query[column - 1])
            column -= 1
    aligned_reference = ''.join(reversed(aligned_reference))
    aligned_query = ''.join(reversed(aligned_query))
    matches = sum(1 for left, right in zip(aligned_reference, aligned_query) if left == right and left != '-')
    length = len(aligned_reference) or 1
    return {
        'reference': aligned_reference,
        'query': aligned_query,
        'score': score[rows][columns],
        'identity': matches / length,
    }


def hardy_weinberg(p: float, q: float | None = None) -> dict:
    if q is None:
        q = 1 - p
    if not (0 <= p <= 1 and 0 <= q <= 1) or abs(p + q - 1) > 1e-9:
        raise GeneticsError('allele frequencies must be in [0, 1] and sum to 1')
    return {
        'p': p,
        'q': q,
        'homozygous_dominant': p * p,
        'heterozygous': 2 * p * q,
        'homozygous_recessive': q * q,
        'carrier_frequency': 2 * p * q,
    }


def hw_chi_square(observed: list[int], p: float) -> dict:
    if len(observed) != 3 or any(value < 0 for value in observed):
        raise GeneticsError('observed must be three non-negative counts')
    total = sum(observed)
    if total == 0:
        raise GeneticsError('observed counts must not all be zero')
    expected = hardy_weinberg(p)
    expected_counts = [
        expected['homozygous_dominant'] * total,
        expected['heterozygous'] * total,
        expected['homozygous_recessive'] * total,
    ]
    chi = sum((obs - exp) ** 2 / exp for obs, exp in zip(observed, expected_counts) if exp > 0)
    return {'chi_square': chi, 'expected': expected_counts, 'total': total}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print('coding mRNA:', transcribe('ATGAAACCC'))
    print('template mRNA:', transcribe('ATGAAACCC', template=True))
    print('splice:', splice('ATGAAACCC', [(0, 3), (6, 9)]))
    for alternate in ('ATGAAG', 'ATGACA', 'ATGTAA'):
        print('mutation:', alternate, classify_mutation('ATGAAA', alternate)['type'])
    print('alignment:', needleman_wunsch('ACGT', 'AGT'))
    print('HW p=0.1:', hardy_weinberg(0.1))


if __name__ == '__main__':
    main()
