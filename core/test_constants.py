import copy
import unittest

import constants


class ConstantsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = constants.load()
        cls.values = constants.index(cls.entries)
        cls.computed = constants.compute(cls.values)

    def test_constants_are_valid(self):
        self.assertEqual(len(self.entries), 17)
        self.assertEqual(constants.validate(self.entries), [])
        self.assertEqual(len(self.values), 17)

    def test_fine_structure(self):
        self.assertAlmostEqual(self.values['alpha']['value'], 7.2973525693e-3)
        self.assertAlmostEqual(self.computed['computed_alpha'], 7.2973525693e-3, places=10)
        self.assertAlmostEqual(self.computed['inverse_alpha'], 137.035999084, places=5)

    def test_derived_combinations(self):
        self.assertAlmostEqual(self.computed['c2'], 8.987551787368176e16, places=0)
        self.assertAlmostEqual(self.computed['eight_pi_g_over_c4'], 2.0766474428449717e-43, places=55)
        self.assertAlmostEqual(self.computed['rho_c'], 8.598814256622896e-27, places=38)
        self.assertAlmostEqual(self.computed['lambda_si'], 1.1056022912824224e-52, places=63)
        self.assertAlmostEqual(self.computed['lambda_c2'], 9.936657849133687e-36, places=47)
        self.assertAlmostEqual(self.computed['age_gyr'], 13.786, places=2)
        self.assertAlmostEqual(self.computed['omega_sum'], 1.0, places=3)
        self.assertAlmostEqual(self.computed['planck_length_m'] / 1.616255e-35, 1, places=5)
        self.assertAlmostEqual(self.computed['planck_time_s'] / 5.391247e-44, 1, places=5)
        self.assertAlmostEqual(self.computed['planck_mass_kg'] / 2.176434e-8, 1, places=5)
        self.assertAlmostEqual(self.computed['planck_temperature_k'] / 1.416784e32, 1, places=5)

    def test_invalid_constant_data(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['value'] = 'fast'
        self.assertTrue(constants.validate(broken))

        broken = copy.deepcopy(self.entries)
        broken[1]['id'] = broken[0]['id']
        self.assertTrue(constants.validate(broken))

        broken = copy.deepcopy(self.entries)
        broken[5]['value'] = 0.1
        self.assertTrue(constants.validate(broken))

    def test_report_shape(self):
        payload = constants.report(self.entries)
        self.assertEqual(len(payload['constants']), 17)
        self.assertEqual(len(payload['meta']), 16)
        self.assertIn('inverse_alpha', payload['derived'])


if __name__ == '__main__':
    unittest.main()
