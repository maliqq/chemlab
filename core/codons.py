"""The standard genetic code and small sequence helpers.

Machine-readable first: sequences are literal strings, pairs are explicit
lists, and codons are a table. No dot-bracket parsing in the MVP.
"""

from __future__ import annotations

DNA_CODONS = {
    'TTT': 'F', 'TTC': 'F', 'TTA': 'L', 'TTG': 'L',
    'CTT': 'L', 'CTC': 'L', 'CTA': 'L', 'CTG': 'L',
    'ATT': 'I', 'ATC': 'I', 'ATA': 'I', 'ATG': 'M',
    'GTT': 'V', 'GTC': 'V', 'GTA': 'V', 'GTG': 'V',
    'TCT': 'S', 'TCC': 'S', 'TCA': 'S', 'TCG': 'S',
    'CCT': 'P', 'CCC': 'P', 'CCA': 'P', 'CCG': 'P',
    'ACT': 'T', 'ACC': 'T', 'ACA': 'T', 'ACG': 'T',
    'GCT': 'A', 'GCC': 'A', 'GCA': 'A', 'GCG': 'A',
    'TAT': 'Y', 'TAC': 'Y', 'TAA': '*', 'TAG': '*',
    'CAT': 'H', 'CAC': 'H', 'CAA': 'Q', 'CAG': 'Q',
    'AAT': 'N', 'AAC': 'N', 'AAA': 'K', 'AAG': 'K',
    'GAT': 'D', 'GAC': 'D', 'GAA': 'E', 'GAG': 'E',
    'TGT': 'C', 'TGC': 'C', 'TGA': '*', 'TGG': 'W',
    'CGT': 'R', 'CGC': 'R', 'CGA': 'R', 'CGG': 'R',
    'AGT': 'S', 'AGC': 'S', 'AGA': 'R', 'AGG': 'R',
    'GGT': 'G', 'GGC': 'G', 'GGA': 'G', 'GGG': 'G',
}
RNA_CODONS = {codon.replace('T', 'U'): amino for codon, amino in DNA_CODONS.items()}
DNA_COMPLEMENT = str.maketrans('ACGT', 'TGCA')
RNA_COMPLEMENT = str.maketrans('ACGU', 'UGCA')
DNA_ALPHABET = set('ACGT')
RNA_ALPHABET = set('ACGU')
PROTEIN_ALPHABET = set('ACDEFGHIKLMNPQRSTVWY')


def normalize(sequence: str, kind: str) -> str:
    kind = kind.lower()
    if kind not in {'dna', 'rna'}:
        raise ValueError(f'unsupported nucleic acid type {kind!r}')
    sequence = str(sequence).strip().upper().replace(' ', '')
    alphabet = DNA_ALPHABET if kind == 'dna' else RNA_ALPHABET
    bad = sorted(set(sequence) - alphabet)
    if bad:
        raise ValueError(f'invalid {kind.upper()} characters: {", ".join(bad)}')
    return sequence


def codons(sequence: str, kind: str = 'dna') -> tuple[list[str], str]:
    """Split into complete codons plus an incomplete trailing fragment."""
    sequence = normalize(sequence, kind)
    complete = len(sequence) // 3 * 3
    return [sequence[index:index + 3] for index in range(0, complete, 3)], sequence[complete:]


def translate(sequence: str, kind: str = 'dna', stop_at_stop: bool = False) -> str:
    table = DNA_CODONS if kind.lower() == 'dna' else RNA_CODONS
    complete, _ = codons(sequence, kind)
    amino = []
    for codon in complete:
        residue = table[codon]
        if residue == '*' and stop_at_stop:
            break
        amino.append(residue)
    return ''.join(amino)


def reverse_complement(sequence: str, kind: str = 'dna') -> str:
    sequence = normalize(sequence, kind)
    table = DNA_COMPLEMENT if kind.lower() == 'dna' else RNA_COMPLEMENT
    return sequence.translate(table)[::-1]


def gc_content(sequence: str, kind: str = 'dna') -> float:
    sequence = normalize(sequence, kind)
    if not sequence:
        return 0.0
    return (sequence.count('G') + sequence.count('C')) / len(sequence)
