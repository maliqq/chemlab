import copy
import math
import unittest

import export_ir
from adapters import astropy_bridge


@unittest.skipUnless(astropy_bridge.available(), 'Astropy is not installed')
class AstropyBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = export_ir.build()
        cls.constants = [
            document
            for document in cls.bundle['documents']
            if document['domain'] == 'constant'
        ]
        cls.by_id = {document['id']: document for document in cls.constants}

    def _value(self, identifier):
        return self.by_id[identifier]['primary']['value']

    def test_all_constants_cross_check(self):
        self.assertEqual(len(self.constants), 33)
        compared = []
        skipped = []
        failures = []
        for document in self.constants:
            enriched = astropy_bridge.enrich(document)
            if enriched.get('skipped'):
                skipped.append(document['id'])
                continue
            compared.append(document['id'])
            errors = astropy_bridge.verify(document['primary'], enriched)
            if errors:
                failures.append((document['id'], errors))
        self.assertEqual(failures, [])
        self.assertEqual(len(compared), 18)
        self.assertEqual(len(skipped), 15)

    def test_alpha_identity(self):
        alpha = self._value('alpha')
        inverse = self._value('inverse_alpha')
        self.assertTrue(math.isclose(alpha * inverse, 1.0, rel_tol=1e-6))
        enriched = astropy_bridge.enrich(self.by_id['alpha'])
        self.assertTrue(math.isclose(
            1.0 / enriched['value_si'], 137.035999, rel_tol=1e-6
        ))

    def test_planck_identities(self):
        c = self._value('c')
        k_b = self._value('k_B')
        length = self._value('planck_length_m')
        time = self._value('planck_time_s')
        mass = self._value('planck_mass_kg')
        energy = self._value('planck_energy_j')
        temperature = self._value('planck_temperature_k')
        density = self._value('planck_density_kg_m3')
        self.assertTrue(math.isclose(time * c, length, rel_tol=1e-6))
        self.assertTrue(math.isclose(mass * c * c, energy, rel_tol=1e-6))
        self.assertTrue(math.isclose(
            energy / k_b, temperature, rel_tol=1e-6
        ))
        self.assertTrue(math.isclose(
            mass / length ** 3, density, rel_tol=1e-6
        ))

    def test_expected_skips(self):
        for identifier in ('alpha_s_mz', 'h0_km_s_mpc', 'age_gyr'):
            enriched = astropy_bridge.enrich(self.by_id[identifier])
            self.assertTrue(enriched['skipped'])
            self.assertEqual(
                astropy_bridge.verify(
                    self.by_id[identifier]['primary'], enriched
                ),
                [],
            )

    def test_deliberate_primary_mismatch_is_caught(self):
        document = copy.deepcopy(self.by_id['c'])
        document['primary']['value'] *= 2
        enriched = astropy_bridge.enrich(document)
        self.assertTrue(
            astropy_bridge.verify(document['primary'], enriched)
        )

    def test_deliberate_enriched_mismatch_is_caught(self):
        document = copy.deepcopy(self.by_id['hbar'])
        enriched = astropy_bridge.enrich(document)
        enriched['value_si'] *= 1.01
        self.assertTrue(
            astropy_bridge.verify(document['primary'], enriched)
        )

    def test_check_ir_compares_enriched_block(self):
        document = copy.deepcopy(self.by_id['planck_length_m'])
        document['enriched'] = astropy_bridge.enrich(document)
        self.assertEqual(astropy_bridge.check_ir(document), [])
        document['enriched']['value_si'] *= 0.99
        self.assertTrue(astropy_bridge.check_ir(document))

    def test_check_ir_skips_unknown_id(self):
        document = {
            'domain': 'constant',
            'id': 'not_in_astropy',
            'primary': {'value': 1.0, 'unit': '1', 'symbol': 'x'},
        }
        self.assertEqual(astropy_bridge.check_ir(document), [])


if __name__ == '__main__':
    unittest.main()
