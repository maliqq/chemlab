"""Ring perception for the molecule graph.

The DSL stores bonds; rings are a computed layer. This module builds a cycle
basis with a DFS, then classifies the cycles as isolated, fused, spiro or
bridged. For the small graphs in this project a cycle basis is enough; a true
SSSR minimisation can replace `cycle_basis` later without changing the payload.
"""

from __future__ import annotations


def minimum_cycle_basis(atoms, bonds) -> list[dict]:
    """Minimum cycle basis for a small graph.

    All simple cycles are enumerated, sorted by size, then a greedy GF(2)
    independence test selects a basis. For molecular graphs this is the
    minimum SSSR (two fused six-rings for naphthalene, not one ten-ring).
    Bond references are indices into ``bonds``.
    """
    ids = sorted(atom.id for atom in atoms)
    adjacency: dict[int, list[tuple[int, int]]] = {atom_id: [] for atom_id in ids}
    for index, bond in enumerate(bonds):
        adjacency.setdefault(bond.a, []).append((bond.b, index))
        adjacency.setdefault(bond.b, []).append((bond.a, index))

    found: dict[frozenset[int], tuple[int, ...]] = {}
    for start in ids:
        def walk(node: int, path: list[int], edges: list[int], visited: set[int]) -> None:
            for neighbour, edge in adjacency[node]:
                if neighbour == start and len(path) >= 3:
                    key = frozenset(edges + [edge])
                    found.setdefault(key, tuple(path))
                elif neighbour > start and neighbour not in visited:
                    walk(neighbour, path + [neighbour], edges + [edge], visited | {neighbour})
        walk(start, [start], [], {start})

    def components() -> int:
        seen: set[int] = set()
        count = 0
        for atom_id in ids:
            if atom_id in seen:
                continue
            count += 1
            stack = [atom_id]
            seen.add(atom_id)
            while stack:
                node = stack.pop()
                for neighbour, _ in adjacency[node]:
                    if neighbour not in seen:
                        seen.add(neighbour)
                        stack.append(neighbour)
        return count

    rank = len(bonds) - len(ids) + components()
    if rank <= 0:
        return []
    ordered = sorted(found.items(), key=lambda item: (len(item[0]), sorted(item[0])))
    basis: dict[int, int] = {}
    selected: list[dict] = []
    for edge_set, path in ordered:
        mask = 0
        for edge in edge_set:
            mask ^= 1 << edge
        reduced = mask
        while reduced:
            pivot = reduced.bit_length() - 1
            if pivot in basis:
                reduced ^= basis[pivot]
            else:
                basis[pivot] = reduced
                selected.append({
                    'atoms': sorted(path),
                    'bonds': sorted(edge_set),
                })
                break
        if len(selected) == rank:
            break
    return selected


def cycle_basis(atoms, bonds) -> list[dict]:
    """Backward-compatible alias for :func:`minimum_cycle_basis`."""
    return minimum_cycle_basis(atoms, bonds)

def analyze(atoms, bonds) -> list[dict]:
    """Return classified cycles: size, aromaticity and inter-ring relations."""
    cycles = cycle_basis(atoms, bonds)
    records = []
    for index, cycle in enumerate(cycles):
        cycle_atoms = set(cycle['atoms'])
        cycle_bonds = [bonds[index] for index in cycle['bonds'] if 0 <= index < len(bonds)]
        records.append({
            'id': index,
            'size': len(cycle_atoms),
            'atoms': sorted(cycle_atoms),
            'bonds': sorted(cycle['bonds']),
            'aromatic': bool(cycle_bonds) and all(bond.aromatic for bond in cycle_bonds),
            'type': 'isolated',
            'relations': [],
        })

    for first_index, first in enumerate(records):
        first_atoms = set(first['atoms'])
        first_bonds = set(first['bonds'])
        for second in records[first_index + 1:]:
            second_atoms = set(second['atoms'])
            second_bonds = set(second['bonds'])
            shared_atoms = first_atoms & second_atoms
            shared_bonds = first_bonds & second_bonds
            relation = None
            if len(shared_atoms) == 1:
                relation = 'spiro'
            elif shared_bonds:
                relation = 'fused'
            elif len(shared_atoms) >= 2:
                relation = 'bridged'
            if relation:
                first['relations'].append({'ring': second['id'], 'type': relation})
                second['relations'].append({'ring': first['id'], 'type': relation})
                first['type'] = relation
                second['type'] = relation

    for record in records:
        if record['type'] == 'isolated' and record['relations']:
            record['type'] = record['relations'][0]['type']
    return records
