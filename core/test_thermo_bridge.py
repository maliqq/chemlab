import copy
import unittest

import export_ir
from adapters import thermo_bridge


@unittest.skipUnless(thermo_bridge.available(), 'Cantera is not installed')
class CanteraThermoBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = export_ir.build()
        cls.reactions = [
            document
            for document in cls.bundle['documents']
            if document['domain'] == 'reaction'
        ]
        cls.by_id = {document['id']: document for document in cls.reactions}

    def test_contract(self):
        self.assertEqual(thermo_bridge.NAME, 'cantera')
        self.assertEqual(thermo_bridge.DOMAIN, 'reaction')

    def test_hydrogen_combustion(self):
        document = self.by_id['hydrogen_combustion']
        enriched = thermo_bridge.enrich(document)
        self.assertNotIn('skipped', enriched)
        self.assertTrue(enriched['adapter'].startswith('cantera@'))
        self.assertEqual(enriched['temperature_k'], 298.15)
        self.assertEqual(
            enriched['species_map'],
            {'H2': 'H2', 'O2': 'O2', 'H2O': 'H2O'},
        )
        self.assertAlmostEqual(enriched['delta_h_j_mol'], -483649.2, delta=1.0)
        self.assertLess(abs(enriched['relative_difference']), 0.001)
        self.assertEqual(thermo_bridge.verify(document['primary'], enriched), [])

    def test_methane_combustion(self):
        document = self.by_id.get('methane_combustion')
        if document is None:
            self.skipTest('methane combustion is not in the bundle')
        enriched = thermo_bridge.enrich(document)
        self.assertNotIn('skipped', enriched)
        # GRI 3.0 uses gas-phase water; the site value uses liquid water.
        self.assertAlmostEqual(enriched['delta_h_j_mol'], -802557.4, delta=1.0)
        self.assertLess(abs(enriched['relative_difference']), 0.20)
        self.assertEqual(thermo_bridge.verify(document['primary'], enriched), [])

    def test_every_supported_reaction_cross_checks(self):
        supported = {
            'hydrogen_combustion',
            'methane_combustion',
            'sabatier_methanation',
            'ammonia_synthesis',
            'hydrogen_peroxide_decomposition',
            'ammonia_oxidation',
            'ethylene_hydrogenation',
            'water_electrolysis',
        }
        enriched_ids = set()
        for document in self.reactions:
            enriched = thermo_bridge.enrich(document)
            if enriched.get('skipped'):
                continue
            enriched_ids.add(document['id'])
            self.assertEqual(
                thermo_bridge.verify(document['primary'], enriched),
                [],
                document['id'],
            )
        self.assertTrue(supported <= enriched_ids, supported - enriched_ids)

    def test_unsupported_reactions_are_skipped(self):
        for identifier in ('neutralization', 'photosynthesis', 'ozone_decomposition'):
            document = self.by_id[identifier]
            enriched = thermo_bridge.enrich(document)
            self.assertIn('skipped', enriched, identifier)
            self.assertNotIn('delta_h_j_mol', enriched)
            self.assertEqual(thermo_bridge.verify(document['primary'], enriched), [])

    def test_reaction_without_energy_is_skipped(self):
        document = copy.deepcopy(self.by_id['hydrogen_combustion'])
        del document['primary']['energy_j']
        enriched = thermo_bridge.enrich(document)
        self.assertIn('skipped', enriched)
        self.assertIn('energy_j', enriched['skipped'])

    def test_mismatch_is_caught(self):
        document = self.by_id['hydrogen_combustion']
        enriched = thermo_bridge.enrich(document)
        broken = copy.deepcopy(enriched)
        broken['delta_h_j_mol'] = 483649.2
        self.assertTrue(thermo_bridge.verify(document['primary'], broken))

        wrong_energy = copy.deepcopy(document['primary'])
        wrong_energy['energy_j'] = -1000.0
        self.assertTrue(thermo_bridge.verify(wrong_energy, enriched))

    def test_check_ir(self):
        document = copy.deepcopy(self.by_id['hydrogen_combustion'])
        document['enriched'] = thermo_bridge.enrich(document)
        self.assertEqual(thermo_bridge.check_ir(document), [])
        document['enriched']['delta_h_j_mol'] = 1.0
        self.assertTrue(thermo_bridge.check_ir(document))
        unsupported = copy.deepcopy(self.by_id['neutralization'])
        self.assertEqual(thermo_bridge.check_ir(unsupported), [])


if __name__ == '__main__':
    unittest.main()
