import copy
import unittest

import particles


class ParticleCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.particles = particles.load_particles()
        cls.exchanges = particles.load_exchanges()
        cls.by_id = {entry['id']: entry for entry in cls.particles}

    def test_library_is_valid(self):
        self.assertEqual(len(self.particles), 45)
        self.assertEqual(len(self.exchanges), 8)
        self.assertEqual(particles.validate(self.particles, self.exchanges), [])
        self.assertEqual(len(self.by_id), 45)

    def test_particle_types_and_interactions(self):
        types = {entry['type'] for entry in self.particles}
        self.assertEqual(
            types,
            {'quark', 'lepton', 'meson', 'gauge boson', 'scalar', 'baryon', 'exotic hadron'},
        )
        self.assertEqual(particles.interaction_list('strong, weak'), ['strong', 'weak'])
        self.assertEqual(
            set(particles.interaction_list(self.by_id['up']['interactions'])),
            {'strong', 'electromagnetic', 'weak'},
        )
        self.assertEqual(
            particles.interaction_list(self.by_id['photon']['interactions']),
            ['electromagnetic'],
        )

    def test_exact_charges(self):
        self.assertEqual(particles.charge_label(self.by_id['up']['charge']), '+2/3')
        self.assertEqual(particles.charge_label(self.by_id['down']['charge']), '-1/3')
        self.assertEqual(particles.charge_label(self.by_id['electron']['charge']), '-1')
        self.assertEqual(particles.charge_label(self.by_id['photon']['charge']), '0')

    def test_generations_and_composites(self):
        self.assertEqual(self.by_id['top']['generation'], 3)
        self.assertIsNone(self.by_id['higgs'].get('generation'))
        self.assertEqual(self.by_id['proton']['name_ru'], 'Протон')
        self.assertEqual(self.by_id['neutron']['mass_mev'], 939.565)
        self.assertEqual(self.by_id['x_3872']['exotic_kind'], 'tetraquark')
        self.assertEqual(self.by_id['p_c_4312']['exotic_kind'], 'pentaquark')
        self.assertEqual(self.by_id['f0_1710']['exotic_kind'], 'glueball')
        self.assertEqual(self.by_id['t_cc_plus']['status'], 'candidate')
        self.assertEqual(
            particles.exchange_dsl(self.exchanges[0]),
            't-channel e⁻ e⁻ -> e⁻ e⁻ | γ',
        )

    def test_mesons_baryons_and_flavour(self):
        self.assertEqual(self.by_id['pion_plus']['mass_mev'], 139.57039)
        self.assertEqual(self.by_id['kaon_zero']['charge'], '0')
        self.assertEqual(self.by_id['j_psi']['composition'], 'c c̄')
        self.assertEqual(self.by_id['upsilon']['generation'], 3)
        self.assertEqual(self.by_id['lambda']['composition'], 'uds')
        self.assertEqual(self.by_id['omega_minus']['spin'], '3/2')
        self.assertEqual(self.by_id['delta_plus']['mass_mev'], 1232.0)
        self.assertLess(particles.ckm_unitarity_error(), 1e-2)
        self.assertGreater(particles.jarlskog(), 0)
        lam = particles.higgs_lambda_from_mass(125.25)
        mu2 = lam * 246.22 ** 2
        self.assertAlmostEqual(particles.higgs_vev(mu2, lam), 246.22, delta=1e-6)
        self.assertAlmostEqual(particles.higgs_mass(mu2, lam), 125.25, delta=1e-6)

    def test_every_exchange_has_its_topology_fields(self):
        for exchange in self.exchanges:
            for field in particles.TOPOLOGY_FIELDS[exchange['topology']]:
                self.assertIn(field, exchange, exchange['id'])
            self.assertIn(exchange['interaction'], particles.INTERACTIONS)

    def test_invalid_particle_cases(self):
        broken = copy.deepcopy(self.particles)
        broken[0]['charge'] = '7/3'
        self.assertTrue(particles.validate(broken, self.exchanges))

        broken = copy.deepcopy(self.particles)
        broken[1]['id'] = broken[0]['id']
        self.assertTrue(particles.validate(broken, self.exchanges))

        broken = copy.deepcopy(self.particles)
        broken[0]['interactions'] = 'gravity'
        self.assertTrue(particles.validate(broken, self.exchanges))

        broken = copy.deepcopy(self.particles)
        del broken[0]['spin']
        self.assertTrue(particles.validate(broken, self.exchanges))

    def test_invalid_exchange_cases(self):
        broken = copy.deepcopy(self.exchanges)
        broken[0]['topology'] = 'loop'
        self.assertTrue(particles.validate(self.particles, broken))

        broken = copy.deepcopy(self.exchanges)
        del broken[3]['product_left']
        self.assertTrue(particles.validate(self.particles, broken))

        broken = copy.deepcopy(self.exchanges)
        broken[0]['interaction'] = 'gravity'
        self.assertTrue(particles.validate(self.particles, broken))


if __name__ == '__main__':
    unittest.main()
