"""Canonical IR envelope and structural checks for ``chemlab.ir/v1``.

The canonical IR is the contract between the stdlib parsers and every optional
consumer (scientific adapters, Lean verifier, Three.js catalog, future WASM
kernel). A document has two very different halves:

* ``primary`` is deterministic and produced only from the DSL/YAML sources;
* ``enriched`` is optional, recomputable output from an external adapter.

Keeping the halves separate makes it possible to check that an adapter did not
silently change the chemical graph, units or stoichiometry.

    python3 core/ir.py            # validate a generated bundle
    python3 core/ir.py --help
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

SCHEMA = 'chemlab.ir/v1'
DIMENSION_SYMBOLS = ('L', 'M', 'T', 'I', 'Theta', 'N', 'J')
DOMAINS = frozenset({
    'molecule',
    'reaction',
    'biopolymer',
    'constant',
    'particle',
    'exchange',
})
DEFAULT_BUNDLE = Path(__file__).resolve().parent / 'ir-dist' / 'all.json'


class IRError(ValueError):
    """An IR document or bundle violates the ``chemlab.ir/v1`` contract."""


def dimension_vector(**components: int) -> list[int]:
    """Return a ``[L, M, T, I, Theta, N, J]`` integer vector.

    ``dimension_vector(L=1, T=-1)`` is a velocity; omitted dimensions are zero.
    The order is the SI base-dimension order used by ``constants.py`` and the
    planned Lean ``Fin 7 -> Int`` model.
    """
    unknown = sorted(set(components) - set(DIMENSION_SYMBOLS))
    if unknown:
        raise IRError(f'unknown dimension(s): {", ".join(unknown)}')
    vector = []
    for symbol in DIMENSION_SYMBOLS:
        value = components.get(symbol, 0)
        if isinstance(value, bool) or not isinstance(value, int):
            raise IRError(f'dimension {symbol} must be an integer')
        vector.append(value)
    return vector


def document(
    domain: str,
    id: str,
    *,
    source: dict,
    primary: dict,
    parser: str,
    enriched: dict | None = None,
    adapters: list[str] | None = None,
    verified_by: str | None = None,
) -> dict:
    """Build one envelope; validation is intentionally a separate step."""
    if domain not in DOMAINS:
        raise IRError(f'unknown domain {domain!r}')
    if not isinstance(primary, dict) or not primary:
        raise IRError(f'{id}: primary must be a non-empty object')
    if not isinstance(source, dict):
        raise IRError(f'{id}: source must be an object')
    return {
        'schema': SCHEMA,
        'domain': domain,
        'id': str(id),
        'source': {
            'dsl': source.get('dsl'),
            'file': source.get('file'),
        },
        'primary': primary,
        'enriched': dict(enriched or {}),
        'provenance': {
            'parser': parser,
            'adapters': list(adapters or []),
            'verified_by': verified_by,
        },
    }


def bundle(documents: list[dict]) -> dict:
    """Wrap documents in the bundle envelope and summarize their domains."""
    documents = list(documents)
    counts: dict[str, int] = {}
    for item in documents:
        domain = item.get('domain')
        counts[domain] = counts.get(domain, 0) + 1
    return {
        'schema': SCHEMA,
        'count': len(documents),
        'domains': dict(sorted(counts.items(), key=lambda pair: str(pair[0]))),
        'documents': documents,
    }


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _validate_source(document: dict) -> list[str]:
    source = document.get('source')
    if not isinstance(source, dict):
        return ['source must be an object']
    errors = []
    if not isinstance(source.get('file'), str) or not source['file'].strip():
        errors.append('source.file must be a non-empty string')
    if source.get('dsl') is not None and not isinstance(source['dsl'], str):
        errors.append('source.dsl must be a string or null')
    return errors


def _validate_molecule(primary: dict) -> list[str]:
    errors = []
    if not isinstance(primary.get('formula'), str) or not primary['formula']:
        errors.append('molecule.formula must be a non-empty string')
    if not _is_number(primary.get('mass_g_mol')) or primary['mass_g_mol'] < 0:
        errors.append('molecule.mass_g_mol must be a non-negative number')

    atoms = primary.get('atoms')
    if not isinstance(atoms, list) or not atoms:
        return errors + ['molecule.atoms must be a non-empty list']
    atom_ids: set[int] = set()
    for index, atom in enumerate(atoms):
        label = f'molecule.atoms[{index}]'
        if not isinstance(atom, dict):
            errors.append(f'{label} must be an object')
            continue
        atom_id = atom.get('id')
        if isinstance(atom_id, bool) or not isinstance(atom_id, int):
            errors.append(f'{label}.id must be an integer')
        elif atom_id in atom_ids:
            errors.append(f'{label}.id {atom_id} is duplicated')
        else:
            atom_ids.add(atom_id)
        if not isinstance(atom.get('element'), str) or not atom['element']:
            errors.append(f'{label}.element must be a non-empty string')
        if isinstance(atom.get('Z'), bool) or not isinstance(atom.get('Z'), int):
            errors.append(f'{label}.Z must be an integer')

    bonds = primary.get('bonds')
    if not isinstance(bonds, list):
        return errors + ['molecule.bonds must be a list']
    edges: set[tuple[int, int]] = set()
    for index, bond in enumerate(bonds):
        label = f'molecule.bonds[{index}]'
        if not isinstance(bond, dict):
            errors.append(f'{label} must be an object')
            continue
        a, b = bond.get('a'), bond.get('b')
        if a not in atom_ids or b not in atom_ids:
            errors.append(f'{label} references an unknown atom')
            continue
        if a == b:
            errors.append(f'{label} is a self-bond')
        edge = (min(a, b), max(a, b))
        if edge in edges:
            errors.append(f'{label} duplicates bond {edge[0]}-{edge[1]}')
        edges.add(edge)
        if not _is_number(bond.get('order')) or bond['order'] <= 0:
            errors.append(f'{label}.order must be a positive number')

    cycles = primary.get('cycles', [])
    if not isinstance(cycles, list):
        errors.append('molecule.cycles must be a list')
    else:
        for index, cycle in enumerate(cycles):
            atoms_in_cycle = cycle.get('atoms') if isinstance(cycle, dict) else None
            if not isinstance(atoms_in_cycle, list) or any(
                atom not in atom_ids for atom in atoms_in_cycle
            ):
                errors.append(f'molecule.cycles[{index}] has invalid atom ids')
    return errors


def _validate_reaction(primary: dict) -> list[str]:
    errors = []
    if not isinstance(primary.get('equation'), str) or not primary['equation']:
        errors.append('reaction.equation must be a non-empty string')
    for side in ('inputs', 'outputs'):
        terms = primary.get(side)
        if not isinstance(terms, list) or not terms:
            errors.append(f'reaction.{side} must be a non-empty list')
            continue
        for index, term in enumerate(terms):
            label = f'reaction.{side}[{index}]'
            if not isinstance(term, dict):
                errors.append(f'{label} must be an object')
                continue
            if not isinstance(term.get('molecule_id'), str):
                errors.append(f'{label}.molecule_id must be a string')
            coefficient = term.get('coefficient')
            if isinstance(coefficient, bool) or not isinstance(coefficient, int) or coefficient < 1:
                errors.append(f'{label}.coefficient must be a positive integer')
            if not isinstance(term.get('formula'), str):
                errors.append(f'{label}.formula must be a string')
            if not _is_number(term.get('mass_g_mol')):
                errors.append(f'{label}.mass_g_mol must be a number')
    if not _is_number(primary.get('energy_j')):
        errors.append('reaction.energy_j must be a number')
    return errors


def _crosses(first: tuple[int, int], second: tuple[int, int]) -> bool:
    i, j = second
    return first[0] < i < first[1] < j or i < first[0] < j < first[1]


def _validate_biopolymer(primary: dict) -> list[str]:
    errors = []
    if primary.get('kind') not in {'dna', 'rna', 'protein'}:
        errors.append('biopolymer.kind must be dna, rna or protein')
    sequence = primary.get('sequence')
    if not isinstance(sequence, str) or not sequence:
        return errors + ['biopolymer.sequence must be a non-empty string']
    length = primary.get('length')
    if length != len(sequence):
        errors.append('biopolymer.length must match sequence length')
    pairs = primary.get('pairs', [])
    if not isinstance(pairs, list):
        return errors + ['biopolymer.pairs must be a list']
    valid: list[tuple[int, int]] = []
    for index, pair in enumerate(pairs):
        if (
            not isinstance(pair, (list, tuple))
            or len(pair) != 2
            or any(isinstance(value, bool) or not isinstance(value, int) for value in pair)
        ):
            errors.append(f'biopolymer.pairs[{index}] must be two integers')
            continue
        i, j = pair
        if not 0 <= i < j < len(sequence):
            errors.append(f'biopolymer.pairs[{index}] is outside the sequence')
            continue
        valid.append((i, j))
    if not primary.get('pseudoknot'):
        for first_index, first in enumerate(valid):
            for second in valid[first_index + 1:]:
                if _crosses(first, second):
                    errors.append(
                        f'biopolymer.pairs {first} and {second} cross without pseudoknot'
                    )
    return errors


def _validate_constant(primary: dict) -> list[str]:
    errors = []
    if primary.get('kind') not in {'base', 'derived'}:
        errors.append('constant.kind must be base or derived')
    if not _is_number(primary.get('value')):
        errors.append('constant.value must be a number')
    if not isinstance(primary.get('unit'), str) or not primary['unit'].strip():
        errors.append('constant.unit must be a non-empty string')
    dimensions = primary.get('dimensions')
    if dimensions is not None:
        if (
            not isinstance(dimensions, list)
            or len(dimensions) != len(DIMENSION_SYMBOLS)
            or any(
                isinstance(value, bool) or not isinstance(value, int)
                for value in dimensions
            )
        ):
            errors.append('constant.dimensions must be seven integers')
    return errors


def _validate_particle(primary: dict) -> list[str]:
    errors = []
    for field in ('symbol', 'type', 'charge'):
        if not isinstance(primary.get(field), str) or not primary[field]:
            errors.append(f'particle.{field} must be a non-empty string')
    if not _is_number(primary.get('mass_mev')):
        errors.append('particle.mass_mev must be a number')
    return errors


def _validate_exchange(primary: dict) -> list[str]:
    errors = []
    for field in ('process', 'topology', 'interaction'):
        if not isinstance(primary.get(field), str) or not primary[field]:
            errors.append(f'exchange.{field} must be a non-empty string')
    return errors


_VALIDATORS = {
    'molecule': _validate_molecule,
    'reaction': _validate_reaction,
    'biopolymer': _validate_biopolymer,
    'constant': _validate_constant,
    'particle': _validate_particle,
    'exchange': _validate_exchange,
}


def validate_document(document: dict) -> list[str]:
    """Return every structural problem in one IR envelope."""
    if not isinstance(document, dict):
        return ['document must be an object']
    errors = []
    if document.get('schema') != SCHEMA:
        errors.append(f'schema must be {SCHEMA!r}')
    domain = document.get('domain')
    if domain not in DOMAINS:
        errors.append(f'domain {domain!r} is not recognised')
    if not isinstance(document.get('id'), str) or not document['id'].strip():
        errors.append('id must be a non-empty string')
    errors.extend(_validate_source(document))
    primary = document.get('primary')
    if not isinstance(primary, dict) or not primary:
        errors.append('primary must be a non-empty object')
    elif domain in _VALIDATORS:
        errors.extend(_VALIDATORS[domain](primary))
    if not isinstance(document.get('enriched'), dict):
        errors.append('enriched must be an object')
    provenance = document.get('provenance')
    if not isinstance(provenance, dict):
        errors.append('provenance must be an object')
    else:
        if not isinstance(provenance.get('parser'), str) or not provenance['parser'].strip():
            errors.append('provenance.parser must be a non-empty string')
        adapters = provenance.get('adapters')
        if not isinstance(adapters, list) or any(
            not isinstance(adapter, str) for adapter in adapters
        ):
            errors.append('provenance.adapters must be a list of strings')
        if provenance.get('verified_by') is not None and not isinstance(
            provenance['verified_by'], str
        ):
            errors.append('provenance.verified_by must be a string or null')
    return errors


def validate_bundle(payload: dict) -> list[str]:
    """Return every structural problem in a bundle and its documents."""
    if not isinstance(payload, dict):
        return ['bundle must be an object']
    errors = []
    if payload.get('schema') != SCHEMA:
        errors.append(f'bundle schema must be {SCHEMA!r}')
    documents = payload.get('documents')
    if not isinstance(documents, list):
        return errors + ['bundle.documents must be a list']

    counts: dict[str, int] = {}
    seen: set[tuple[str, str]] = set()
    for index, document in enumerate(documents):
        errors.extend(
            f'documents[{index}]: {error}'
            for error in validate_document(document)
        )
        if not isinstance(document, dict):
            continue
        domain = document.get('domain')
        document_id = document.get('id')
        counts[domain] = counts.get(domain, 0) + 1
        key = (domain, document_id)
        if key in seen:
            errors.append(f'documents[{index}]: duplicate {domain}:{document_id}')
        seen.add(key)

    if payload.get('count') != len(documents):
        errors.append('bundle.count must match documents length')
    expected_domains = dict(sorted(counts.items(), key=lambda pair: str(pair[0])))
    if payload.get('domains') != expected_domains:
        errors.append('bundle.domains must match the document counts')
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', nargs='?', type=Path, default=DEFAULT_BUNDLE)
    args = parser.parse_args()
    payload = json.loads(args.bundle.read_text(encoding='utf-8'))
    errors = validate_bundle(payload)
    if errors:
        for error in errors:
            print(f'ERROR {error}')
        raise SystemExit(1)
    print(f'{args.bundle}: {payload["count"]} documents, schema {payload["schema"]}')


if __name__ == '__main__':
    main()
