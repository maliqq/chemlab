import copy
import unittest

import export_ir
from adapters import particle_bridge


SUPPORTED = {
    'up', 'down', 'charm', 'strange', 'top', 'bottom',
    'electron', 'electron_neutrino', 'muon', 'muon_neutrino',
    'tau', 'tau_neutrino', 'photon', 'gluon',
    'w_minus', 'w_plus', 'z_boson', 'higgs', 'proton', 'neutron',
}
EXOTIC = {
    'x_3872', 'z_c_3900', 't_cc_plus', 'p_c_4312', 'p_c_4440',
    'd_star_2380', 'f0_1710', 'pi1_1600', 'x_6900',
}
NEW_HADRONS = {
    'pion_plus', 'pion_minus', 'pion_zero', 'kaon_plus', 'kaon_minus',
    'kaon_zero', 'j_psi', 'upsilon', 'delta_plus', 'lambda',
    'sigma_plus', 'sigma_zero', 'sigma_minus', 'xi_zero', 'xi_minus',
    'omega_minus',
}


@unittest.skipUnless(particle_bridge.available(), 'Particle is not installed')
class ParticleBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = export_ir.build()
        cls.particles = [
            document
            for document in cls.bundle['documents']
            if document['domain'] == 'particle'
        ]
        cls.by_id = {document['id']: document for document in cls.particles}

    def test_bundle_contains_the_expected_rows(self):
        self.assertEqual(len(self.particles), 45)
        self.assertEqual(set(self.by_id), SUPPORTED | EXOTIC | NEW_HADRONS)

    def test_all_supported_particles_cross_check(self):
        failures = []
        for identifier in sorted(SUPPORTED):
            document = self.by_id[identifier]
            enriched = particle_bridge.enrich(document)
            self.assertFalse(
                enriched.get('skipped'), f'{identifier} was unexpectedly skipped'
            )
            errors = particle_bridge.verify(document['primary'], enriched)
            if errors:
                failures.append((identifier, errors))
        self.assertEqual(failures, [])

    def test_exotic_hadrons_are_skipped_not_failed(self):
        for identifier in sorted(EXOTIC):
            document = self.by_id[identifier]
            enriched = particle_bridge.enrich(document)
            self.assertTrue(enriched.get('skipped'), identifier)
            self.assertEqual(
                particle_bridge.verify(document['primary'], enriched), [], identifier
            )
            self.assertEqual(particle_bridge.check_ir(document), [], identifier)

    def test_unknown_particle_id_is_skipped(self):
        document = {
            'domain': 'particle',
            'id': 'not_a_particle',
            'primary': {
                'name': 'Unknown',
                'symbol': '?',
                'mass_mev': 1.0,
                'charge': '0',
                'spin': '0',
            },
        }
        enriched = particle_bridge.enrich(document)
        self.assertTrue(enriched.get('skipped'))
        self.assertEqual(particle_bridge.verify(document['primary'], enriched), [])
        self.assertEqual(particle_bridge.check_ir(document), [])

    def test_known_values(self):
        electron = particle_bridge.enrich(self.by_id['electron'])
        self.assertEqual(electron['pdg_id'], 11)
        self.assertEqual(electron['charge'], -1.0)
        self.assertEqual(electron['spin'], 0.5)
        self.assertAlmostEqual(electron['mass_mev'], 0.51099895, places=8)

        proton = particle_bridge.enrich(self.by_id['proton'])
        self.assertEqual(proton['pdg_id'], 2212)
        self.assertEqual(proton['charge'], 1.0)
        self.assertEqual(proton['spin'], 0.5)
        self.assertLess(abs(proton['mass_mev'] - 938.272), 0.01)

        down = particle_bridge.enrich(self.by_id['down'])
        self.assertAlmostEqual(down['charge'], -1 / 3, places=12)
        self.assertEqual(down['charge_label'], '-1/3')

        photon = particle_bridge.enrich(self.by_id['photon'])
        self.assertEqual(photon['mass_mev'], 0.0)
        self.assertEqual(photon['charge'], 0.0)
        self.assertEqual(photon['spin'], 1.0)

        # The IR stores the PDG approximate masses; compare at the same scale.
        for identifier in ('up', 'down', 'charm', 'strange', 'top', 'bottom'):
            enriched = particle_bridge.enrich(self.by_id[identifier])
            self.assertLess(enriched['relative_difference'], 0.01, identifier)

    def test_deliberate_mass_mismatch_is_caught(self):
        document = copy.deepcopy(self.by_id['proton'])
        enriched = particle_bridge.enrich(document)
        document['primary']['mass_mev'] = 500.0
        errors = particle_bridge.verify(document['primary'], enriched)
        self.assertTrue(any('mass differs from PDG' in error for error in errors))

        document = copy.deepcopy(self.by_id['electron'])
        enriched = particle_bridge.enrich(document)
        enriched['mass_mev'] = 1.0
        errors = particle_bridge.verify(document['primary'], enriched)
        self.assertTrue(any('enriched mass_mev' in error for error in errors))

    def test_deliberate_charge_and_spin_mismatch_are_caught(self):
        document = copy.deepcopy(self.by_id['electron'])
        enriched = particle_bridge.enrich(document)
        document['primary']['charge'] = '1'
        self.assertTrue(
            any('charge differs' in error for error in
                particle_bridge.verify(document['primary'], enriched))
        )

        document = copy.deepcopy(self.by_id['proton'])
        enriched = particle_bridge.enrich(document)
        document['primary']['spin'] = '1'
        self.assertTrue(
            any('spin differs' in error for error in
                particle_bridge.verify(document['primary'], enriched))
        )

    def test_check_ir_compares_the_stored_enriched_block(self):
        document = copy.deepcopy(self.by_id['proton'])
        document['enriched'] = particle_bridge.enrich(document)
        self.assertEqual(particle_bridge.check_ir(document), [])
        document['enriched']['mass_mev'] = 100.0
        self.assertTrue(particle_bridge.check_ir(document))

    def test_check_ir_rejects_wrong_domain(self):
        self.assertEqual(
            particle_bridge.check_ir({'domain': 'molecule', 'primary': {}}),
            ['Particle bridge only handles particle documents'],
        )


if __name__ == '__main__':
    unittest.main()
