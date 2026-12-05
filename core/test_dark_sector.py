import unittest

import dark_sector as ds


class BudgetAndDarkEnergyTest(unittest.TestCase):
    def test_budget(self):
        values = ds.budget()
        self.assertAlmostEqual(values['omega_m'], 0.3143, delta=1e-9)
        self.assertAlmostEqual(values['dark_fraction'], 0.8431, delta=0.001)
        self.assertAlmostEqual(values['total'], 1.0, delta=1e-6)

    def test_w0wa(self):
        self.assertAlmostEqual(ds.w_of_a(1.0, -1.0, 0.0), -1.0)
        self.assertAlmostEqual(ds.w_of_a(0.5, -1.0, 0.2), -0.9)
        self.assertAlmostEqual(ds.dark_energy_density(1.0, -1.0, 0.0), 1.0)
        self.assertAlmostEqual(ds.dark_energy_density(0.5, 0.0, 0.0), 8.0)
        self.assertAlmostEqual(ds.hubble_e(1.0), 1.0, delta=1e-6)
        with self.assertRaises(ds.DarkSectorError):
            ds.w_of_a(0)


class DistanceAndRotationTest(unittest.TestCase):
    def test_comoving_distance(self):
        self.assertAlmostEqual(ds.comoving_distance_mpc(0.0), 0.0, delta=1e-6)
        distance = ds.comoving_distance_mpc(1100)
        self.assertGreater(distance, 12000)
        self.assertLess(distance, 16000)
        with self.assertRaises(ds.DarkSectorError):
            ds.comoving_distance_mpc(-1)

    def test_rotation_curves(self):
        self.assertAlmostEqual(ds.burkert_velocity(5.0, 200.0, 5.0), 200.0, delta=0.1)
        self.assertEqual(ds.burkert_velocity(0.0), 0.0)
        curve = ds.rotation_curve([1, 5, 10, 20], profile='burkert')
        self.assertEqual(curve, sorted(curve))
        nfw = ds.rotation_curve([1, 5, 20, 100], profile='nfw')
        self.assertTrue(all(value > 0 for value in nfw))
        with self.assertRaises(ds.DarkSectorError):
            ds.rotation_curve([1], profile='missing')


class TensionTest(unittest.TestCase):
    def test_tensions(self):
        h0 = ds.tension_sigma(ds.H0_MEASUREMENTS['planck'], ds.H0_MEASUREMENTS['shoes'])
        self.assertAlmostEqual(h0, 5.01, delta=0.05)
        s8 = ds.tension_sigma(ds.S8_MEASUREMENTS['planck'], ds.S8_MEASUREMENTS['kids'])
        self.assertAlmostEqual(s8, 2.67, delta=0.05)
        with self.assertRaises(ds.DarkSectorError):
            ds.tension_sigma((1, 0), (1, 0))


if __name__ == '__main__':
    unittest.main()
