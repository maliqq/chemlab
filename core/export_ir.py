"""Export every stdlib-backed record as a ``chemlab.ir/v1`` bundle.

The exporter never invents chemistry. It parses the same DSL/YAML inputs as the
site and wraps the existing computed payloads in the canonical envelope. The
``enriched`` block stays empty in Slice 1A; scientific adapters fill it later.

    python3 core/export_ir.py
    python3 core/export_ir.py --out core/ir-dist/all.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from . import biopolymers, constants, farm, ir, molecules, particles, peptides, reactions
    from .molecule import parse
except ImportError:
    import biopolymers
    import constants
    import farm
    import ir
    import molecules
    import particles
    import peptides
    import reactions
    from molecule import parse

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'ir-dist' / 'all.json'

# SI dimension vectors in ``[L, M, T, I, Theta, N, J]`` order.
CONSTANT_DIMENSIONS = {
    'c': ir.dimension_vector(L=1, T=-1),
    'G': ir.dimension_vector(L=3, M=-1, T=-2),
    'hbar': ir.dimension_vector(L=2, M=1, T=-1),
    'e': ir.dimension_vector(T=1, I=1),
    'epsilon0': ir.dimension_vector(L=-3, M=-1, T=4, I=2),
    'alpha': ir.dimension_vector(),
    'alpha_s_mz': ir.dimension_vector(),
    'm_z_gev': ir.dimension_vector(L=2, M=1, T=-2),
    'lambda_qcd_mev': ir.dimension_vector(L=2, M=1, T=-2),
    'mu_0': ir.dimension_vector(L=1, M=1, T=-2, I=-2),
    'k_B': ir.dimension_vector(L=2, M=1, T=-2, Theta=-1),
    'h0_km_s_mpc': ir.dimension_vector(T=-1),
    'omega_m': ir.dimension_vector(),
    'omega_lambda': ir.dimension_vector(),
    'omega_r': ir.dimension_vector(),
    'omega_k': ir.dimension_vector(),
    't_cmb_k': ir.dimension_vector(Theta=1),
    'c2': ir.dimension_vector(L=2, T=-2),
    'eight_pi_g': ir.dimension_vector(L=3, M=-1, T=-2),
    'eight_pi_g_over_c4': ir.dimension_vector(L=-1, M=-1, T=2),
    'inverse_alpha': ir.dimension_vector(),
    'h0_si': ir.dimension_vector(T=-1),
    'rho_c': ir.dimension_vector(L=-3, M=1),
    'lambda_si': ir.dimension_vector(L=-2),
    'lambda_c2': ir.dimension_vector(T=-2),
    'hubble_time_gyr': ir.dimension_vector(T=1),
    'age_gyr': ir.dimension_vector(T=1),
    'planck_length_m': ir.dimension_vector(L=1),
    'planck_time_s': ir.dimension_vector(T=1),
    'planck_mass_kg': ir.dimension_vector(M=1),
    'planck_energy_j': ir.dimension_vector(L=2, M=1, T=-2),
    'planck_temperature_k': ir.dimension_vector(Theta=1),
    'planck_density_kg_m3': ir.dimension_vector(L=-3, M=1),
}


def _source(file: str, dsl: str | None = None) -> dict:
    return {'dsl': dsl, 'file': f'core/{file}'}


def _molecule_primary(molecule, entry: dict, layer: str) -> dict:
    payload = molecule.to_dict()
    ring_atoms = [set(cycle.get('atoms', [])) for cycle in payload['cycles']]
    atoms = [
        {
            'id': atom['id'],
            'element': atom['element'],
            'Z': atom['number'],
            'mass_u': atom['atomic_mass'],
            'reference_isotope': atom['reference_isotope'],
            'charge_formal': atom.get('charge_formal', 0),
            'unpaired_e': atom.get('unpaired_e', 0),
            'aromatic': atom['aromatic'],
            'stereo': atom['stereo'],
            'hydrogens': atom['hydrogens'],
        }
        for atom in payload['atoms']
    ]
    bonds = []
    for bond in payload['bonds']:
        in_ring = any(
            bond['a'] in cycle_atoms and bond['b'] in cycle_atoms
            for cycle_atoms in ring_atoms
        )
        bonds.append({
            'id': len(bonds),
            'a': bond['a'],
            'b': bond['b'],
            'order': bond['order'],
            'aromatic': bond['aromatic'],
            'stereo': bond['stereo'],
            'rotatable': bond['order'] == 1 and not bond['aromatic'] and not in_ring,
        })
    primary = {
        'name': entry['name'],
        'name_ru': entry['name_ru'],
        'layer': layer,
        'formula': payload['formula'],
        'mass_g_mol': payload['mass'],
        'net_charge': payload.get('net_charge', 0),
        'implicit_hydrogens': payload['implicit_hydrogens'],
        'atoms': atoms,
        'bonds': bonds,
        'cycles': payload['cycles'],
        'warnings': payload['warnings'],
    }
    for field in ('drug_class', 'indication', 'inn', 'note'):
        if entry.get(field):
            primary[field] = entry[field]
    return primary


def _molecule_documents() -> list[dict]:
    documents = []
    for path in molecules.DEFAULT_FILES:
        layer = 'inorganic' if path.name.startswith('inorganic') else 'organic'
        for entry in molecules.load(path):
            molecule = parse(str(entry['syntax']))
            documents.append(ir.document(
                'molecule',
                entry['id'],
                source=_source(path.name, str(entry['syntax'])),
                primary=_molecule_primary(molecule, entry, layer),
                parser='core/molecule.py',
            ))
    for entry in farm.load():
        molecule = parse(str(entry['syntax']))
        documents.append(ir.document(
            'molecule',
            entry['id'],
            source=_source('farm.yml', str(entry['syntax'])),
            primary=_molecule_primary(molecule, entry, 'medicine'),
            parser='core/molecule.py',
        ))
    return documents


def _reaction_documents() -> list[dict]:
    rows = reactions.report(reactions.load())
    documents = []
    for row in rows:
        terms = []
        for side in ('inputs', 'outputs'):
            for term in row[side]:
                terms.append({
                    'molecule_id': term['molecule'],
                    'coefficient': term['coefficient'],
                    'formula': term['formula'],
                    'mass_g_mol': term['mass'],
                    'charge_formal': 0,
                    'total_mass_g_mol': term['total_mass'],
                })
        primary = {
            'equation': row['equation'],
            'display_equation': row['display_equation'],
            'inputs': terms[:len(row['inputs'])],
            'outputs': terms[len(row['inputs']):],
            'atom_counts': row['atom_counts'],
            'atom_counts_in': row['atom_counts'],
            'atom_counts_out': row['atom_counts'],
            'mass_in_g_mol': row['mass_in'],
            'mass_out_g_mol': row['mass_out'],
            'energy_j': row['energy_j'],
            'energy_kj': row['energy_kj'],
            'energy_kind': row['energy_kind'],
            'catalyst': row['catalyst'],
        }
        if row.get('note'):
            primary['note'] = row['note']
        documents.append(ir.document(
            'reaction',
            row['id'],
            source=_source('reactions.yml', row['equation']),
            primary=primary,
            parser='core/reactions.py',
        ))
    return documents


def _biopolymer_documents() -> list[dict]:
    entries = biopolymers.load()
    rows = biopolymers.report(entries)
    documents = []
    for row in rows:
        loops = row['loops']
        primary = {
            'kind': row['type'],
            'sequence': row['syntax'],
            'length': row['length'],
            'gc_content': row['gc_content'],
            'translation': row['translation'],
            'pairs': loops['pairs'],
            'pseudoknot': loops['pseudoknot'],
            'loops': loops['loops'],
            'exterior': loops['exterior'],
            'warnings': row['warnings'],
            'codons': row.get('codons', []),
            'incomplete_codon': row.get('incomplete_codon', ''),
        }
        if row['type'] == 'protein':
            try:
                peptide = peptides.build(row['syntax'])
            except ValueError:
                peptide = None
            if peptide is not None:
                primary['residues'] = peptide['residues']
                primary['peptide_formula'] = peptide['formula']
                primary['charge_ph7'] = peptide['charge_ph7']
                primary['water_losses'] = peptide['water_losses']
                primary['residue_bonds'] = peptide['bonds']
        documents.append(ir.document(
            'biopolymer',
            row['id'],
            source=_source('biopolymers.yml', row['syntax']),
            primary=primary,
            parser='core/biopolymers.py',
        ))
    return documents


def _constant_documents() -> list[dict]:
    payload = constants.report(constants.load())
    documents = []
    for entry in payload['constants']:
        primary = {
            'kind': 'base',
            'name': entry['name'],
            'name_ru': entry['name_ru'],
            'symbol': entry['symbol'],
            'value': float(entry['value']),
            'unit': entry['unit'],
            'exact': bool(entry.get('exact', False)),
            'dimensions': CONSTANT_DIMENSIONS.get(entry['id']),
        }
        if entry.get('note'):
            primary['note'] = entry['note']
        documents.append(ir.document(
            'constant',
            entry['id'],
            source=_source('constants.yml', f'{entry["symbol"]} = {entry["value"]} {entry["unit"]}'),
            primary=primary,
            parser='core/constants.py',
        ))
    for identifier, name, symbol, unit in payload['meta']:
        value = payload['derived'][identifier]
        documents.append(ir.document(
            'constant',
            identifier,
            source=_source('constants.yml', f'{symbol} = {value} {unit}'),
            primary={
                'kind': 'derived',
                'name': name,
                'symbol': symbol,
                'value': float(value),
                'unit': unit,
                'dimensions': CONSTANT_DIMENSIONS.get(identifier),
            },
            parser='core/constants.py',
        ))
    return documents


def _particle_documents() -> list[dict]:
    rows = particles.particle_report(particles.load_particles())
    documents = []
    for row in rows:
        primary = {
            'name': row['name'],
            'name_ru': row['name_ru'],
            'symbol': row['symbol'],
            'type': row['type'],
            'generation': row.get('generation'),
            'mass_mev': row['mass_mev'],
            'charge': row['charge_value'],
            'charge_label': row['charge_label'],
            'spin': row['spin'],
            'color': row['color'],
            'antiparticle': row['antiparticle'],
            'interactions': row['interactions_list'],
        }
        if row.get('note'):
            primary['note'] = row['note']
        documents.append(ir.document(
            'particle',
            row['id'],
            source=_source('particles.yml'),
            primary=primary,
            parser='core/particles.py',
        ))
    return documents


def _exchange_documents() -> list[dict]:
    documents = []
    for exchange in particles.load_exchanges():
        primary = {
            field: exchange[field]
            for field in exchange
            if field not in {'id', 'name', 'name_ru'}
        }
        documents.append(ir.document(
            'exchange',
            exchange['id'],
            source=_source('exchanges.yml', exchange['process']),
            primary=primary,
            parser='core/particles.py',
        ))
    return documents


def _validate_sources() -> list[str]:
    particle_entries = particles.load_particles()
    exchange_entries = particles.load_exchanges()
    return (
        molecules.validate(molecules.load_all())
        + farm.validate(farm.load())
        + reactions.validate(reactions.load())
        + biopolymers.validate(biopolymers.load())
        + constants.validate(constants.load())
        + particles.validate(particle_entries, exchange_entries)
    )


def build() -> dict:
    """Build and validate the complete IR bundle in memory."""
    errors = _validate_sources()
    if errors:
        raise ir.IRError('\n'.join(errors))
    documents = (
        _molecule_documents()
        + _reaction_documents()
        + _biopolymer_documents()
        + _constant_documents()
        + _particle_documents()
        + _exchange_documents()
    )
    payload = ir.bundle(documents)
    problems = ir.validate_bundle(payload)
    if problems:
        raise ir.IRError('\n'.join(problems))
    return payload


def write_bundle(path: Path, payload: dict | None = None) -> Path:
    payload = payload if payload is not None else build()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + '\n',
        encoding='utf-8',
    )
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    try:
        payload = build()
    except ir.IRError as error:
        for line in str(error).splitlines():
            print(f'ERROR {line}')
        raise SystemExit(1) from error
    path = write_bundle(args.out, payload)
    summary = ', '.join(f'{domain} {count}' for domain, count in payload['domains'].items())
    print(f'{path} ({payload["count"]} documents: {summary})')


if __name__ == '__main__':
    main()
