"""RNA secondary structure: simplified Nussinov fold, Turner stacks, dot-bracket.

The fold maximises canonical base pairs with a stacking preference, then scores
the resulting structure with a small Turner-style nearest-neighbour table
(stacks + hairpin loops + terminal AU/GU penalties). Dot-bracket import/export
is strict about balance, canonical pairs and crossing.

    python3 core/rna_folding.py GGGAAACCC
"""

from __future__ import annotations

import argparse
import math
from functools import lru_cache

PAIRS = {('A', 'U'), ('U', 'A'), ('G', 'C'), ('C', 'G'), ('G', 'U'), ('U', 'G')}
GC_PAIRS = {('G', 'C'), ('C', 'G')}
AU_GU_PAIRS = {('A', 'U'), ('U', 'A'), ('G', 'U'), ('U', 'G')}

# 5'-XY-3' / 3'-X'Y'-5' stacks in kcal/mol (teaching subset).
STACKS = {
    ('G', 'C', 'G', 'C'): -3.4,
    ('C', 'G', 'C', 'G'): -2.4,
    ('G', 'G', 'C', 'C'): -3.3,
    ('C', 'C', 'G', 'G'): -3.3,
    ('A', 'U', 'U', 'A'): -1.2,
    ('U', 'A', 'A', 'U'): -1.3,
    ('G', 'U', 'U', 'G'): -0.5,
    ('U', 'G', 'G', 'U'): -0.5,
    ('G', 'A', 'C', 'U'): -2.1,
    ('C', 'U', 'G', 'A'): -2.1,
    ('A', 'G', 'C', 'U'): -2.1,
    ('C', 'U', 'G', 'A'): -2.1,
}
HAIRPIN = {3: 5.4, 4: 5.6, 5: 5.7, 6: 5.9, 7: 6.1, 8: 6.3, 9: 6.5}
TERMINAL_PENALTY = 0.45


class RNAError(ValueError):
    """Invalid RNA sequence or dot-bracket structure."""


def normalize(sequence: str) -> str:
    sequence = str(sequence).strip().upper().replace('T', 'U').replace(' ', '')
    if not sequence:
        raise RNAError('empty RNA sequence')
    bad = sorted(set(sequence) - set('AUGC'))
    if bad:
        raise RNAError(f'invalid RNA characters: {", ".join(bad)}')
    return sequence


def _pair_score(first: str, second: str) -> int:
    if (first, second) in GC_PAIRS:
        return 3
    if (first, second) in {('A', 'U'), ('U', 'A')}:
        return 2
    if (first, second) in {('G', 'U'), ('U', 'G')}:
        return 1
    return -1


def _fold_pairs(sequence: str) -> list[tuple[int, int]]:
    n = len(sequence)

    @lru_cache(maxsize=None)
    def best(i: int, j: int) -> tuple[int, tuple[tuple[int, int], ...]]:
        if j - i < 4:
            return (0, ())
        options = [best(i + 1, j), best(i, j - 1)]
        if (sequence[i], sequence[j]) in PAIRS:
            inner_score, inner_pairs = best(i + 1, j - 1)
            options.append((100 + _pair_score(sequence[i], sequence[j]) + inner_score,
                            ((i, j),) + inner_pairs))
        for k in range(i + 1, j):
            left, right = best(i, k), best(k + 1, j)
            options.append((left[0] + right[0], left[1] + right[1]))
        return max(options, key=lambda item: (item[0], -len(item[1])))

    return sorted(best(0, n - 1)[1])


def dot_bracket(pairs: list[tuple[int, int]], length: int) -> str:
    if any(not (0 <= i < j < length) for i, j in pairs):
        raise RNAError('base pair out of range')
    ordered = sorted(pairs)
    for index, (i, j) in enumerate(ordered):
        for k, l in ordered[index + 1:]:
            if i < k < j < l or k < i < l < j:
                raise RNAError('crossing base pairs are not representable')
    structure = ['.'] * length
    for i, j in ordered:
        if structure[i] != '.' or structure[j] != '.':
            raise RNAError('duplicate base pair')
        structure[i] = '('
        structure[j] = ')'
    return ''.join(structure)


def from_dot_bracket(structure: str) -> list[tuple[int, int]]:
    stack = []
    pairs = []
    for index, character in enumerate(str(structure).strip()):
        if character == '(':
            stack.append(index)
        elif character == ')':
            if not stack:
                raise RNAError(f'unmatched ) at {index}')
            pairs.append((stack.pop(), index))
        elif character != '.':
            raise RNAError(f'invalid dot-bracket character {character!r}')
    if stack:
        raise RNAError('unmatched (')
    return sorted(pairs)


def energy_of_structure(sequence: str, pairs: list[tuple[int, int]]) -> float:
    sequence = normalize(sequence)
    pair_map = dict(pairs)
    if len(pair_map) != len(pairs):
        raise RNAError('duplicate base pair')
    energy = 0.0
    for i, j in sorted(pairs):
        if (sequence[i], sequence[j]) not in PAIRS:
            raise RNAError(f'non-canonical pair {sequence[i]}{sequence[j]} at {i},{j}')
        if pair_map.get(i + 1) == j - 1:
            key = (sequence[i], sequence[j], sequence[i + 1], sequence[j - 1])
            energy += STACKS.get(key, -1.0)
        else:
            loop = j - i - 1
            if loop < 3:
                raise RNAError('hairpin loop shorter than three bases')
            energy += HAIRPIN.get(loop, 4.0 + 1.75 * math.log(loop))
        if (sequence[i], sequence[j]) in AU_GU_PAIRS:
            energy += TERMINAL_PENALTY
    return energy


def fold(sequence: str) -> dict:
    sequence = normalize(sequence)
    pairs = _fold_pairs(sequence)
    structure = dot_bracket(pairs, len(sequence))
    energy = energy_of_structure(sequence, pairs)
    return {
        'sequence': sequence,
        'structure': structure,
        'pairs': pairs,
        'energy_kcal': energy,
        'pair_count': len(pairs),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sequence', nargs='?', default='GGGAAACCC')
    args = parser.parse_args()
    result = fold(args.sequence)
    print(f"{result['sequence']}\n{result['structure']}")
    print('pairs:', result['pairs'])
    print('energy, kcal/mol:', result['energy_kcal'])


if __name__ == '__main__':
    main()
