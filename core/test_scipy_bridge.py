import copy
import math
import unittest

import export_ir
from adapters import scipy_bridge


@unittest.skipUnless(scipy_bridge.available(), 'SciPy is not installed')
class SciPyBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = export_ir.build()
        cls.constants = [
            document
            for document in cls.bundle['documents']
            if document['domain'] == 'constant'
        ]
        cls.by_id = {document['id']: document for document in cls.constants}

    def test_all_constants_cross_check(self):
        self.assertEqual(len(self.constants), 33)
        report = scipy_bridge.scan_bundle(self.bundle)
        self.assertEqual(report['failures'], [])
        self.assertEqual(report['checked'], len(self.constants))
        self.assertGreaterEqual(report['verified'], 20)
        self.assertIn('h0_km_s_mpc', report['skipped'])
        self.assertIn('age_gyr', report['skipped'])

    def test_base_constant_oracles(self):
        for identifier in (
            'c', 'G', 'hbar', 'e', 'epsilon0', 'mu_0', 'k_B', 'alpha',
        ):
            document = self.by_id[identifier]
            enriched = scipy_bridge.enrich(document, bundle=self.bundle)
            self.assertEqual(enriched['status'], 'computed', identifier)
            self.assertEqual(
                scipy_bridge.verify(document['primary'], enriched), [], identifier
            )
            self.assertLess(enriched['relative_error'], 1e-6, identifier)

    def test_derived_identities(self):
        identifiers = (
            'inverse_alpha', 'c2', 'eight_pi_g', 'eight_pi_g_over_c4',
            'planck_length_m', 'planck_time_s', 'planck_mass_kg',
            'planck_energy_j', 'planck_temperature_k', 'planck_density_kg_m3',
        )
        for identifier in identifiers:
            document = self.by_id[identifier]
            enriched = scipy_bridge.enrich(document, bundle=self.bundle)
            self.assertEqual(enriched['status'], 'computed', identifier)
            self.assertEqual(
                scipy_bridge.verify(document['primary'], enriched), [], identifier
            )
            self.assertLess(enriched['relative_error'], 1e-7, identifier)

        planck_length = self.by_id['planck_length_m']['primary']['value']
        planck_time = self.by_id['planck_time_s']['primary']['value']
        planck_mass = self.by_id['planck_mass_kg']['primary']['value']
        self.assertTrue(math.isclose(
            planck_time, planck_length / 299792458.0, rel_tol=1e-9
        ))
        self.assertTrue(math.isclose(
            self.by_id['planck_energy_j']['primary']['value'],
            planck_mass * 299792458.0 ** 2,
            rel_tol=1e-9,
        ))
        self.assertTrue(math.isclose(
            self.by_id['planck_density_kg_m3']['primary']['value'],
            planck_mass / planck_length ** 3,
            rel_tol=1e-9,
        ))

    def test_cross_document_cosmology_derivations(self):
        for identifier in ('h0_si', 'rho_c', 'lambda_si', 'lambda_c2'):
            document = self.by_id[identifier]
            enriched = scipy_bridge.enrich(document, bundle=self.bundle)
            self.assertEqual(enriched['status'], 'computed', identifier)
            self.assertEqual(
                scipy_bridge.verify(document['primary'], enriched), [], identifier
            )
            self.assertIn('h0_km_s_mpc', enriched['inputs'])
            self.assertLess(enriched['relative_error'], 1e-7, identifier)

    def test_cross_document_inputs_are_required(self):
        enriched = scipy_bridge.enrich(self.by_id['rho_c'])
        self.assertEqual(enriched['status'], 'skipped')
        self.assertEqual(enriched['requires'], ['h0_km_s_mpc'])
        self.assertEqual(
            scipy_bridge.verify(self.by_id['rho_c']['primary'], enriched), []
        )

    def test_deliberate_mismatch_is_caught(self):
        document = copy.deepcopy(self.by_id['c'])
        enriched = scipy_bridge.enrich(document, bundle=self.bundle)
        document['primary']['value'] *= 1.01
        self.assertTrue(
            scipy_bridge.verify(document['primary'], enriched)
        )

        derived = copy.deepcopy(self.by_id['planck_length_m'])
        derived_enriched = scipy_bridge.enrich(derived, bundle=self.bundle)
        derived['primary']['value'] *= 1.0001
        self.assertTrue(
            scipy_bridge.verify(derived['primary'], derived_enriched)
        )

    def test_check_ir_single_document(self):
        self.assertEqual(scipy_bridge.check_ir(self.by_id['c']), [])

        document = copy.deepcopy(self.by_id['G'])
        document['primary']['value'] *= 2.0
        self.assertTrue(scipy_bridge.check_ir(document))

        document = copy.deepcopy(self.by_id['c2'])
        document['enriched'] = scipy_bridge.enrich(document, bundle=self.bundle)
        self.assertEqual(scipy_bridge.check_ir(document), [])
        document['enriched']['value'] *= 1.01
        self.assertTrue(scipy_bridge.check_ir(document))

    def test_pmns_unitarity_and_normalisation(self):
        report = scipy_bridge.neutrino_selfcheck()
        self.assertTrue(report['ok'], report)
        self.assertLess(report['unitarity_max_error'], 1e-9)
        self.assertLess(report['normalization_max_error'], 1e-9)


if __name__ == '__main__':
    unittest.main()
