import unittest

import nuclear


class BindingTest(unittest.TestCase):
    def test_binding_energy_curve(self):
        self.assertAlmostEqual(nuclear.binding_per_nucleon(26, 56), 8.85, delta=0.02)
        self.assertAlmostEqual(nuclear.binding_per_nucleon(92, 238), 7.63, delta=0.02)
        curve = nuclear.binding_curve(240, 4)
        peak = max(curve, key=lambda row: row['be_per_nucleon'])
        self.assertLessEqual(peak['a'], 80)
        self.assertGreater(peak['be_per_nucleon'], 8.5)
        with self.assertRaises(nuclear.NuclearError):
            nuclear.binding_energy_mev(3, 2)

    def test_semiempirical_mass(self):
        self.assertAlmostEqual(nuclear.semiempirical_mass_u(26, 56), 55.9349, delta=0.15)
        with self.assertRaises(nuclear.NuclearError):
            nuclear.semiempirical_mass_u(30, 20)


class DecayTest(unittest.TestCase):
    def test_q_values(self):
        self.assertAlmostEqual(nuclear.alpha_q_mev('U-238', 'Th-234'), 4.270, delta=0.01)
        self.assertAlmostEqual(nuclear.reaction_energy('D-T'), 17.589, delta=0.01)
        fission = nuclear.reaction_energy('U-235 thermal')
        self.assertGreater(fission, 150)
        self.assertLess(fission, 220)
        self.assertAlmostEqual(nuclear.beta_minus_q_mev('H-3', 'He-3'), 0.0186, delta=0.001)
        self.assertAlmostEqual(nuclear.net_energy('pp chain') if hasattr(nuclear, 'net_energy') else nuclear.reaction_energy('pp chain'), 26.73)

    def test_half_life(self):
        self.assertAlmostEqual(nuclear.remaining_after_decay(100, 10, 10), 50)
        self.assertAlmostEqual(nuclear.remaining_after_decay(100, 10, 20), 25)
        self.assertEqual(nuclear.decay_steps(1.0, 2.0, 3), [1.0, 0.5, 0.25, 0.125])
        with self.assertRaises(nuclear.NuclearError):
            nuclear.remaining_after_decay(1, 0, 1)


if __name__ == '__main__':
    unittest.main()
