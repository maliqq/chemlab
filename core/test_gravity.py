import math
import unittest

import gravity as gr


class SchwarzschildTest(unittest.TestCase):
    def test_radii(self):
        self.assertAlmostEqual(gr.schwarzschild_radius(gr.M_SUN), 2953.34, delta=0.5)
        self.assertAlmostEqual(gr.schwarzschild_radius(5.9722e24), 0.0088701, delta=1e-6)
        self.assertAlmostEqual(gr.photon_sphere(gr.M_SUN), 1.5 * gr.schwarzschild_radius(gr.M_SUN))
        self.assertAlmostEqual(gr.isco_radius(gr.M_SUN), 3 * gr.schwarzschild_radius(gr.M_SUN))

    def test_metric_and_redshift(self):
        rs = gr.schwarzschild_radius(gr.M_SUN)
        g_tt, g_rr = gr.metric_coefficients(2 * rs, gr.M_SUN)
        self.assertAlmostEqual(g_tt, -0.5)
        self.assertAlmostEqual(g_rr, 2.0)
        self.assertAlmostEqual(gr.time_dilation(2 * rs, gr.M_SUN), math.sqrt(0.5))
        self.assertAlmostEqual(gr.gravitational_redshift(2 * rs, gr.M_SUN), math.sqrt(2) - 1)
        with self.assertRaises(gr.GravityError):
            gr.metric_coefficients(rs, gr.M_SUN)

    def test_lensing(self):
        arcsec = math.degrees(gr.deflection_angle(gr.M_SUN, 6.957e8)) * 3600
        self.assertAlmostEqual(arcsec, 1.751, delta=0.01)
        radius = gr.einstein_radius(1e11 * gr.M_SUN, 1e9 * gr.PARSEC, 2e9 * gr.PARSEC, 1e9 * gr.PARSEC)
        self.assertGreater(radius, 0)
        doubled = gr.einstein_radius(4e11 * gr.M_SUN, 1e9 * gr.PARSEC, 2e9 * gr.PARSEC, 1e9 * gr.PARSEC)
        self.assertAlmostEqual(doubled / radius, 2.0, delta=1e-9)
        with self.assertRaises(gr.GravityError):
            gr.deflection_angle(gr.M_SUN, 0)


class QuantumGravityTest(unittest.TestCase):
    def test_hawking(self):
        solar = gr.hawking_temperature(gr.M_SUN)
        self.assertAlmostEqual(solar, 6.17e-8, delta=1e-9)
        self.assertAlmostEqual(gr.hawking_temperature(2 * gr.M_SUN) * 2, solar, delta=1e-12)
        self.assertGreater(gr.evaporation_time(gr.M_SUN), 1e60)
        with self.assertRaises(gr.GravityError):
            gr.hawking_temperature(0)

    def test_chirp_and_strain(self):
        chirp = gr.chirp_mass(1.4 * gr.M_SUN, 1.4 * gr.M_SUN) / gr.M_SUN
        self.assertAlmostEqual(chirp, 1.2188, delta=0.001)
        close = gr.gw_frequency(1.4 * gr.M_SUN, 1.4 * gr.M_SUN, 2e7)
        far = gr.gw_frequency(1.4 * gr.M_SUN, 1.4 * gr.M_SUN, 2e8)
        self.assertGreater(close, far)
        strain = gr.gw_strain(10 * gr.M_SUN, 10 * gr.M_SUN, 100, 1e9 * gr.PARSEC)
        self.assertGreater(strain, 0)
        with self.assertRaises(gr.GravityError):
            gr.gw_frequency(gr.M_SUN, gr.M_SUN, 0)


if __name__ == '__main__':
    unittest.main()
