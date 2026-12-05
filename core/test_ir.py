import json
import tempfile
import unittest
from pathlib import Path

import export_ir
import ir


class DimensionTest(unittest.TestCase):
    def test_vectors(self):
        self.assertEqual(ir.dimension_vector(L=1, T=-1), [1, 0, -1, 0, 0, 0, 0])
        self.assertEqual(ir.dimension_vector(), [0, 0, 0, 0, 0, 0, 0])
        self.assertEqual(
            ir.dimension_vector(L=-1, M=-1, T=2), [-1, -1, 2, 0, 0, 0, 0]
        )

    def test_unknown_or_non_integer_dimension(self):
        with self.assertRaises(ir.IRError):
            ir.dimension_vector(Q=1)
        with self.assertRaises(ir.IRError):
            ir.dimension_vector(L=1.5)


class EnvelopeTest(unittest.TestCase):
    def test_document_and_bundle(self):
        document = ir.document(
            'molecule',
            'water',
            source={'dsl': 'o', 'file': 'core/inorganic.yml'},
            primary={
                'formula': 'H2O',
                'mass_g_mol': 18.015,
                'atoms': [{'id': 0, 'element': 'O', 'Z': 8}],
                'bonds': [],
            },
            parser='core/molecule.py',
        )
        self.assertEqual(document['schema'], ir.SCHEMA)
        self.assertEqual(document['enriched'], {})
        self.assertEqual(ir.validate_document(document), [])
        payload = ir.bundle([document])
        self.assertEqual(payload['count'], 1)
        self.assertEqual(payload['domains'], {'molecule': 1})
        self.assertEqual(ir.validate_bundle(payload), [])

    def test_duplicate_atom_and_bundle_id(self):
        document = ir.document(
            'molecule',
            'bad',
            source={'dsl': 'c', 'file': 'core/inorganic.yml'},
            primary={
                'formula': 'C',
                'mass_g_mol': 12.011,
                'atoms': [
                    {'id': 0, 'element': 'C', 'Z': 6},
                    {'id': 0, 'element': 'C', 'Z': 6},
                ],
                'bonds': [],
            },
            parser='core/molecule.py',
            adapters=['rdkit@test'],
            verified_by='chemlab-verify@v1',
        )
        errors = ir.validate_document(document)
        self.assertTrue(any('duplicated' in error for error in errors))
        self.assertEqual(document['provenance']['adapters'], ['rdkit@test'])
        bundle_errors = ir.validate_bundle(ir.bundle([document, document]))
        self.assertIn('documents[1]: duplicate molecule:bad', bundle_errors)

    def test_crossing_pairs_need_pseudoknot(self):
        primary = {
            'kind': 'rna',
            'sequence': 'ACGUACGU',
            'length': 8,
            'pairs': [[0, 4], [1, 5]],
            'pseudoknot': False,
        }
        document = ir.document(
            'biopolymer',
            'cross',
            source={'dsl': 'ACGUACGU', 'file': 'core/biopolymers.yml'},
            primary=primary,
            parser='core/biopolymers.py',
        )
        self.assertTrue(any('cross' in error for error in ir.validate_document(document)))
        primary['pseudoknot'] = True
        self.assertEqual(ir.validate_document(document), [])


class ExportIRTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = export_ir.build()
        cls.documents = {
            (document['domain'], document['id']): document
            for document in cls.payload['documents']
        }

    def test_bundle_shape_and_domains(self):
        self.assertEqual(self.payload['schema'], ir.SCHEMA)
        self.assertEqual(self.payload['count'], 205)
        self.assertEqual(self.payload['domains'], {
            'biopolymer': 5,
            'constant': 33,
            'exchange': 8,
            'molecule': 101,
            'particle': 45,
            'reaction': 13,
        })
        self.assertEqual(ir.validate_bundle(self.payload), [])

    def test_every_document_is_unique_and_empty_enriched(self):
        keys = [
            (document['domain'], document['id'])
            for document in self.payload['documents']
        ]
        self.assertEqual(len(keys), len(set(keys)))
        for document in self.payload['documents']:
            self.assertEqual(document['enriched'], {})
            self.assertTrue(document['provenance']['parser'])
            self.assertEqual(document['schema'], ir.SCHEMA)

    def test_molecule_matches_stdlib_payload(self):
        aspirin = self.documents[('molecule', 'aspirin')]
        self.assertEqual(aspirin['source']['file'], 'core/farm.yml')
        self.assertEqual(aspirin['primary']['formula'], 'C9H8O4')
        self.assertEqual(len(aspirin['primary']['atoms']), 13)
        self.assertTrue(all(atom['charge_formal'] == 0 for atom in aspirin['primary']['atoms']))
        self.assertTrue(any(bond['rotatable'] for bond in aspirin['primary']['bonds']))

    def test_ion_primary_keeps_charge(self):
        from molecule import parse

        primary = export_ir._molecule_primary(
            parse('[so4-2]'), {'name': 'Sulfate', 'name_ru': 'Сульфат'}, 'ion'
        )
        self.assertEqual(primary['net_charge'], -2)
        self.assertEqual(sum(atom['charge_formal'] for atom in primary['atoms']), -2)
        document = ir.document(
            'molecule',
            'sulfate',
            source={'dsl': '[so4-2]', 'file': 'core/test'},
            primary=primary,
            parser='core/molecule.py',
        )
        self.assertEqual(ir.validate_document(document), [])

    def test_reaction_and_biopolymer(self):
        combustion = self.documents[('reaction', 'hydrogen_combustion')]
        self.assertEqual(combustion['primary']['energy_j'], -483600.0)
        self.assertEqual(
            [term['molecule_id'] for term in combustion['primary']['inputs']],
            ['hydrogen', 'oxygen'],
        )
        peptide = self.documents[('biopolymer', 'peptide_literal')]
        self.assertEqual(peptide['primary']['kind'], 'protein')
        self.assertEqual(peptide['primary']['charge_ph7'], 1)
        self.assertEqual(len(peptide['primary']['residues']), 10)

    def test_constants_have_dimensions(self):
        light = self.documents[('constant', 'c')]
        self.assertEqual(light['primary']['dimensions'], [1, 0, -1, 0, 0, 0, 0])
        planck = self.documents[('constant', 'planck_length_m')]
        self.assertEqual(planck['primary']['kind'], 'derived')
        self.assertEqual(planck['primary']['dimensions'], [1, 0, 0, 0, 0, 0, 0])
        self.assertEqual(
            self.documents[('constant', 'alpha')]['primary']['dimensions'],
            [0, 0, 0, 0, 0, 0, 0],
        )

    def test_particles_and_exchanges(self):
        up = self.documents[('particle', 'up')]
        self.assertEqual(up['primary']['charge'], '2/3')
        self.assertEqual(up['primary']['type'], 'quark')
        exchange = self.documents[('exchange', 'electron_repulsion')]
        self.assertTrue(exchange['primary']['process'])

    def test_write_bundle_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'ir-dist' / 'all.json'
            export_ir.write_bundle(path, self.payload)
            loaded = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(loaded['count'], self.payload['count'])
            self.assertEqual(ir.validate_bundle(loaded), [])


if __name__ == '__main__':
    unittest.main()
