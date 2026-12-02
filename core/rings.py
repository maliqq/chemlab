"""Ring perception for the molecule graph.

The DSL stores bonds; rings are a computed layer. This module builds a cycle
basis with a DFS, then classifies the cycles as isolated, fused, spiro or
bridged. For the small graphs in this project a cycle basis is enough; a true
SSSR minimisation can replace `cycle_basis` later without changing the payload.
"""

from __future__ import annotations


def cycle_basis(atoms, bonds) -> list[dict]:
    """Return a DFS cycle basis: atom ids and bond ids for each cycle."""
    adjacency: dict[int, list[tuple[int, object]]] = {atom.id: [] for atom in atoms}
    for bond in bonds:
        adjacency[bond.a].append((bond.b, bond))
        adjacency[bond.b].append((bond.a, bond))

    visited: set[int] = set()
    parent: dict[int, int] = {}
    parent_edge: dict[int, str] = {}
    depth: dict[int, int] = {}
    cycles: list[dict] = []
    seen: set[frozenset[int]] = set()

    def dfs(node: int) -> None:
        visited.add(node)
        for neighbour, edge in adjacency[node]:
            if edge.id == parent_edge.get(node):
                continue
            if neighbour not in visited:
                parent[neighbour] = node
                parent_edge[neighbour] = edge.id
                depth[neighbour] = depth[node] + 1
                dfs(neighbour)
            elif depth.get(neighbour, -1) < depth[node]:
                path = [node]
                edge_ids = [edge.id]
                current = node
                while current != neighbour:
                    previous = parent[current]
                    for candidate_neighbour, candidate_edge in adjacency[current]:
                        if candidate_neighbour == previous:
                            edge_ids.append(candidate_edge.id)
                            break
                    path.append(previous)
                    current = previous
                atoms_in_cycle = frozenset(path)
                if atoms_in_cycle in seen:
                    continue
                seen.add(atoms_in_cycle)
                cycles.append({
                    'atoms': list(reversed(path)),
                    'bonds': edge_ids,
                })

    for atom in sorted(atoms, key=lambda item: item.id):
        if atom.id not in visited:
            depth[atom.id] = 0
            dfs(atom.id)
    return cycles


def analyze(atoms, bonds) -> list[dict]:
    """Return classified cycles: size, aromaticity and inter-ring relations."""
    bond_by_id = {bond.id: bond for bond in bonds}
    atom_ids = {atom.id for atom in atoms}
    cycles = cycle_basis(atoms, bonds)
    records = []
    for index, cycle in enumerate(cycles):
        cycle_atoms = set(cycle['atoms'])
        cycle_bonds = [bond_by_id[bond_id] for bond_id in cycle['bonds'] if bond_id in bond_by_id]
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
