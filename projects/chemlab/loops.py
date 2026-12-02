"""Secondary-structure loops from an explicit base-pair list.

Pairs are zero-based `[i, j]` with `i < j`. The MVP handles nested structures
(hairpin, internal loop, bulge, multiloop, exterior) and reports crossing pairs
as a pseudoknot instead of pretending they are nested.
"""

from __future__ import annotations


def _crosses(first: tuple[int, int], second: tuple[int, int]) -> bool:
    a, b = first
    c, d = second
    return (a < c < b < d) or (c < a < d < b)


def analyze(length: int, pairs: list[list[int]] | list[tuple[int, int]]) -> dict:
    normalized = []
    for pair in pairs:
        if len(pair) != 2:
            raise ValueError(f'pair must have two indices: {pair!r}')
        i, j = int(pair[0]), int(pair[1])
        if not (0 <= i < j < length):
            raise ValueError(f'pair out of range: {pair!r} for length {length}')
        normalized.append((i, j))
    normalized.sort()
    unique = sorted(set(normalized))
    if len(unique) != len(normalized):
        raise ValueError('duplicate base pair')

    crossings = []
    for index, first in enumerate(unique):
        for second in unique[index + 1:]:
            if _crosses(first, second):
                crossings.append([list(first), list(second)])

    result = {
        'pair_count': len(unique),
        'pairs': [list(pair) for pair in unique],
        'pseudoknot': bool(crossings),
        'crossings': crossings,
        'loops': [],
        'exterior': [],
    }
    if crossings:
        return result

    pair_set = set(unique)
    inner_of: dict[tuple[int, int], list[tuple[int, int]]] = {pair: [] for pair in unique}
    for pair in unique:
        i, j = pair
        candidates = [other for other in unique if i < other[0] < other[1] < j]
        immediate = []
        for candidate in candidates:
            if not any(
                i < other[0] < candidate[0] < candidate[1] < other[1] < j
                for other in candidates
                if other != candidate
            ):
                immediate.append(candidate)
        inner_of[pair] = immediate

    for pair in unique:
        i, j = pair
        inner = inner_of[pair]
        if not inner:
            unpaired = j - i - 1
            if unpaired > 0:
                result['loops'].append({
                    'type': 'hairpin',
                    'pair': [i, j],
                    'unpaired': unpaired,
                    'positions': list(range(i + 1, j)),
                })
            continue
        if len(inner) == 1:
            k, l = inner[0]
            left = k - i - 1
            right = j - l - 1
            if left and right:
                result['loops'].append({
                    'type': 'internal',
                    'pair': [i, j],
                    'inner_pair': [k, l],
                    'left': left,
                    'right': right,
                })
            elif left or right:
                result['loops'].append({
                    'type': 'bulge',
                    'pair': [i, j],
                    'inner_pair': [k, l],
                    'left': left,
                    'right': right,
                })
            continue
        result['loops'].append({
            'type': 'multiloop',
            'pair': [i, j],
            'inner_pairs': [list(item) for item in inner],
        })

    covered = set()
    for i, j in unique:
        covered.update(range(i + 1, j))
    unpaired = [index for index in range(length) if index not in covered and
                not any(index == i or index == j for i, j in unique)]
    segment = []
    for index in unpaired + [None]:
        if index is None or (segment and index != segment[-1] + 1):
            if segment:
                result['exterior'].append({
                    'type': 'exterior',
                    'positions': segment,
                    'length': len(segment),
                })
            segment = []
        if index is not None:
            segment.append(index)
    return result
