import copy
import math
import unittest

import export_ir
from adapters import rdkit_bridge


@unittest.skipUnless(rdkit_bridge.available(), 'RDKit is not installed')
class RDKitBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = export_ir.build()
        cls.molecules = [
            document
            for document in cls.bundle['documents']
            if document['domain'] == 'molecule'
        ]
        cls.by_id = {document['id']: document for document in cls.molecules}

    def test_all_101_molecules_cross_check(self):
        self.assertEqual(len(self.molecules), 101)
        failures = []
        for document in self.molecules:
            enriched = rdkit_bridge.enrich(document, with_3d=False)
            errors = rdkit_bridge.verify(document['primary'], enriched)
            if errors:
                failures.append((document['id'], errors))
        self.assertEqual(failures, [])

    def test_3d_coordinates_match_atom_counts(self):
        for identifier in ('water', 'benzene', 'aspirin', 'ozone', 'ammonium_chloride'):
            document = self.by_id[identifier]
            enriched = rdkit_bridge.enrich(document, with_3d=True)
            self.assertEqual(rdkit_bridge.verify(document['primary'], enriched), [])
            coordinates = enriched['coords_3d']
            self.assertEqual(len(coordinates), len(document['primary']['atoms']))
            self.assertTrue(all(
                len(point) == 3 and all(math.isfinite(value) for value in point)
                for point in coordinates
            ))

    def test_resonance_and_ionic_sketches(self):
        ozone = rdkit_bridge.enrich(self.by_id['ozone'], with_3d=False)
        self.assertEqual(ozone['atom_counts'], {'O': 3})
        self.assertEqual(ozone['net_charge'], 0)
        nitrate = rdkit_bridge.enrich(self.by_id['sodium_nitrate'], with_3d=False)
        self.assertEqual(nitrate['atom_counts'], {'N': 1, 'Na': 1, 'O': 3})
        self.assertEqual(nitrate['net_charge'], 0)
        salt = rdkit_bridge.enrich(self.by_id['ammonium_chloride'], with_3d=False)
        self.assertEqual(salt['atom_counts'], {'Cl': 1, 'H': 4, 'N': 1})
        self.assertEqual(salt['net_charge'], 0)

    def test_charged_atoms_round_trip(self):
        from molecule import parse

        for text, charge, counts in (
            ('[so4-2]', -2, {'O': 4, 'S': 1}),
            ('[no3-1]', -1, {'N': 1, 'O': 3}),
            ('[nh4+1]', 1, {'H': 4, 'N': 1}),
        ):
            primary = export_ir._molecule_primary(
                parse(text), {'name': text, 'name_ru': text}, 'ion'
            )
            enriched = rdkit_bridge.enrich(
                {'domain': 'molecule', 'primary': primary}, with_3d=False
            )
            self.assertEqual(enriched['atom_counts'], counts)
            self.assertEqual(enriched['net_charge'], charge)
            self.assertEqual(rdkit_bridge.verify(primary, enriched), [])

    def test_check_ir_rejects_unknown_bond(self):
        document = copy.deepcopy(self.by_id['water'])
        document['primary']['bonds'].append(
            {'id': 0, 'a': 0, 'b': 99, 'order': 1, 'aromatic': False}
        )
        self.assertTrue(rdkit_bridge.check_ir(document))

    def test_check_ir_compares_enriched_block(self):
        document = copy.deepcopy(self.by_id['aspirin'])
        document['enriched'] = rdkit_bridge.enrich(document, with_3d=False)
        self.assertEqual(rdkit_bridge.check_ir(document), [])
        document['enriched']['atom_counts'] = {'C': 1}
        self.assertTrue(rdkit_bridge.check_ir(document))


if __name__ == '__main__':
    unittest.main()
