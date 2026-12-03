import math
import unittest

import constants
import cosmology


class CosmologyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        values = constants.index()
        cls.h0 = constants.value(values, 'h0_km_s_mpc')
        cls.om = constants.value(values, 'omega_m')
        cls.ol = constants.value(values, 'omega_lambda')
        cls.orr = constants.value(values, 'omega_r')
        cls.ok = constants.value(values, 'omega_k')
        cls.args = (cls.h0, cls.om, cls.ol, cls.orr, cls.ok)

    def test_hubble_z(self):
        self.assertAlmostEqual(cosmology.hubble_z(0, *self.args), self.h0, places=10)
        self.assertGreater(cosmology.hubble_z(1, *self.args), self.h0)
        self.assertGreater(cosmology.hubble_z(3, *self.args), cosmology.hubble_z(1, *self.args))
        with self.assertRaises(ValueError):
            cosmology.hubble_z(-1, *self.args)

    def test_distances_and_duality(self):
        for z in (0.0, 0.1, 1.0, 3.0):
            comoving = cosmology.comoving_distance_mpc(z, *self.args)
            luminosity = cosmology.luminosity_distance_mpc(z, *self.args)
            angular = cosmology.angular_diameter_distance_mpc(z, *self.args)
            if z == 0:
                self.assertEqual(comoving, 0.0)
                self.assertEqual(luminosity, 0.0)
                self.assertEqual(angular, 0.0)
            else:
                self.assertGreater(luminosity, angular)
                self.assertAlmostEqual(
                    luminosity, (1 + z) ** 2 * angular, places=4
                )
        self.assertTrue(math.isinf(cosmology.distance_modulus(0, *self.args)))
        self.assertGreater(cosmology.distance_modulus(1, *self.args), 40)

    def test_age_lookback_and_horizon(self):
        age = cosmology.age_gyr(*self.args)
        lookback = cosmology.lookback_time_gyr(1.0, *self.args)
        self.assertAlmostEqual(age, 13.786, delta=0.05)
        self.assertGreater(lookback, 0)
        self.assertLess(lookback, age)
        self.assertAlmostEqual(
            age - lookback,
            cosmology.age_gyr(*self.args) - lookback,
            places=10,
        )
        horizon = cosmology.comoving_horizon_mpc(*self.args)
        self.assertGreater(horizon, 13000)
        self.assertLess(horizon, 15000)

    def test_observables_and_grid(self):
        row = cosmology.observables(1.0, *self.args)
        self.assertEqual(set(row), {
            'z', 'h_z', 'comoving_mpc', 'transverse_mpc',
            'luminosity_mpc', 'angular_mpc', 'distance_modulus', 'lookback_gyr',
        })
        self.assertAlmostEqual(row['luminosity_mpc'], (1 + 1.0) * row['transverse_mpc'])
        rows = cosmology.grid(points=11, z_max=5, **{
            'h0': self.h0, 'omega_m': self.om, 'omega_lambda': self.ol,
            'omega_r': self.orr, 'omega_k': self.ok,
        })
        self.assertEqual(len(rows), 11)
        self.assertEqual(rows[0]['z'], 0.0)
        self.assertAlmostEqual(rows[-1]['z'], 5.0)
        with self.assertRaises(ValueError):
            cosmology.observables(-0.1, *self.args)


if __name__ == '__main__':
    unittest.main()
