"""Nucleic-acid bases, nucleotides, duplex rules and helix parameters.

The module is a compact chemical layer: base/nucleotide formulas, complement
and reverse complement, GC content, melting temperature, ATP hydrolysis and
B-DNA helix geometry. It does not draw a full atom graph yet.

    python3 core/nucleotides.py
"""

from __future__ import annotations

import argparse

BASES = {
    'A': {'name_ru': 'аденин', 'formula': 'C5H5N5', 'complement': 'T', 'kind': 'purine'},
    'T': {'name_ru': 'тимин', 'formula': 'C5H6N2O2', 'complement': 'A', 'kind': 'pyrimidine'},
    'G': {'name_ru': 'гуанин', 'formula': 'C5H5N5O', 'complement': 'C', 'kind': 'purine'},
    'C': {'name_ru': 'цитозин', 'formula': 'C4H5N3O', 'complement': 'G', 'kind': 'pyrimidine'},
    'U': {'name_ru': 'урацил', 'formula': 'C4H4N2O2', 'complement': 'A', 'kind': 'pyrimidine'},
}

NUCLEOTIDES = {
    'AMP': {'base': 'A', 'formula': 'C10H14N5O7P', 'phosphates': 1},
    'ADP': {'base': 'A', 'formula': 'C10H15N5O10P2', 'phosphates': 2},
    'ATP': {'base': 'A', 'formula': 'C10H16N5O13P3', 'phosphates': 3},
    'dAMP': {'base': 'A', 'formula': 'C10H14N5O6P', 'phosphates': 1},
    'dTMP': {'base': 'T', 'formula': 'C10H15N2O8P', 'phosphates': 1},
    'GMP': {'base': 'G', 'formula': 'C10H14N5O8P', 'phosphates': 1},
    'CMP': {'base': 'C', 'formula': 'C9H14N3O8P', 'phosphates': 1},
    'UMP': {'base': 'U', 'formula': 'C9H13N2O9P', 'phosphates': 1},
}

DNA_COMPLEMENT = str.maketrans('ATGC', 'TACG')
RNA_COMPLEMENT = str.maketrans('AUGC', 'UACG')
DNA_ALPHABET = set('ATGC')
RNA_ALPHABET = set('AUGC')
ATP_HYDROLYSIS_KJ = -30.5
RISE_A = 3.4
TWIST_DEG = 36.0
BP_PER_TURN = 360.0 / TWIST_DEG


class NucleotideError(ValueError):
    """Invalid base, sequence or phosphate count."""


def base(name: str) -> dict:
    key = str(name).strip().upper()
    if key not in BASES:
        raise NucleotideError(f'unknown base: {name}')
    return BASES[key]


def complement(sequence: str, kind: str = 'dna') -> str:
    sequence = str(sequence).strip().upper()
    alphabet = DNA_ALPHABET if kind == 'dna' else RNA_ALPHABET
    bad = sorted(set(sequence) - alphabet)
    if bad:
        raise NucleotideError(f'invalid {kind} characters: {", ".join(bad)}')
    table = DNA_COMPLEMENT if kind == 'dna' else RNA_COMPLEMENT
    return sequence.translate(table)


def reverse_complement(sequence: str, kind: str = 'dna') -> str:
    return complement(sequence, kind)[::-1]


def base_counts(sequence: str, kind: str = 'dna') -> dict[str, int]:
    sequence = str(sequence).strip().upper()
    complement(sequence, kind)
    return {key: sequence.count(key) for key in sorted(set(sequence))}


def gc_content(sequence: str, kind: str = 'dna') -> float:
    sequence = str(sequence).strip().upper()
    complement(sequence, kind)
    return 0.0 if not sequence else (sequence.count('G') + sequence.count('C')) / len(sequence)


def melting_temperature(sequence: str, kind: str = 'dna') -> float:
    """Wallace rule for <=14 nt, GC formula above."""
    sequence = str(sequence).strip().upper()
    complement(sequence, kind)
    if len(sequence) < 2:
        raise NucleotideError('sequence must have at least two bases')
    if len(sequence) <= 14:
        return 2 * (sequence.count('A') + sequence.count('T')) + 4 * (
            sequence.count('G') + sequence.count('C')
        )
    gc = gc_content(sequence, kind) * 100
    return 64.9 + 41 * (gc - 16.4) / len(sequence)


def atp_hydrolysis(moles_atp: float, delta_g_kj: float = ATP_HYDROLYSIS_KJ) -> float:
    if moles_atp < 0:
        raise NucleotideError('mole count must be non-negative')
    return moles_atp * delta_g_kj


def helix_length_a(base_pairs: int) -> float:
    if base_pairs < 0:
        raise NucleotideError('base pairs must be non-negative')
    return base_pairs * RISE_A


def helix_turns(base_pairs: int) -> float:
    if base_pairs < 0:
        raise NucleotideError('base pairs must be non-negative')
    return base_pairs / BP_PER_TURN


def duplex(sequence: str, kind: str = 'dna') -> dict:
    top = str(sequence).strip().upper()
    bottom = reverse_complement(top, kind)
    return {
        'top': top,
        'bottom': bottom,
        'length': len(top),
        'gc_content': gc_content(top, kind),
        'tm_c': melting_temperature(top, kind),
        'rise_a': helix_length_a(len(top)),
        'turns': helix_turns(len(top)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    for name, data in BASES.items():
        print(f'{name}: {data["name_ru"]:<10} {data["formula"]:<10} complement {data["complement"]}')
    for name, data in NUCLEOTIDES.items():
        print(f'{name}: {data["formula"]}')
    print('duplex ATGCATGC:', duplex('ATGCATGC'))
    print('ATP hydrolysis 1 mol:', atp_hydrolysis(1), 'kJ')


if __name__ == '__main__':
    main()
