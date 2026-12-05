import math
import unittest

import electromagnetism as em


class FieldTest(unittest.TestCase):
    def test_coulomb_and_dipole(self):
        self.assertAlmostEqual(em.coulomb_field(1.0, 1.0), em.K, delta=1e5)
        self.assertAlmostEqual(em.coulomb_force(1e-6, 1e-6, 1.0), em.K * 1e-12, delta=1e-3)
        self.assertAlmostEqual(em.dipole_potential(1.0, 0.0, 1.0), em.K)
        self.assertAlmostEqual(em.dipole_potential(1.0, math.pi / 2, 1.0), 0.0, delta=1e-6)
        with self.assertRaises(em.EMError):
            em.coulomb_field(1, 0)

    def test_lorentz_and_faraday(self):
        self.assertEqual(em.lorentz_force(1, (0, 0, 0), (1, 0, 0), (0, 1, 0)), (0.0, 0.0, 1.0))
        self.assertEqual(em.lorentz_force(2, (1, 0, 0), (0, 0, 0), (0, 0, 0)), (2.0, 0.0, 0.0))
        self.assertAlmostEqual(em.faraday_emf(10, 0.0, 0.5, 0.1), -50.0)
        self.assertAlmostEqual(em.motional_emf(0.5, 1.0, 2.0), 1.0)
        with self.assertRaises(em.EMError):
            em.faraday_emf(1, 0, 1, 0)


class CircuitTest(unittest.TestCase):
    def test_rlc(self):
        inductance, capacitance = 0.1, 1e-4
        resonance = em.rlc_resonance(inductance, capacitance)
        self.assertAlmostEqual(resonance, 50.329, delta=0.001)
        self.assertAlmostEqual(em.rlc_impedance(10, inductance, capacitance, resonance).real, 10)
        self.assertAlmostEqual(em.rlc_current(10, 10, inductance, capacitance, resonance), 1.0)
        self.assertAlmostEqual(em.rlc_q(10, inductance, capacitance), 3.162, delta=0.01)
        with self.assertRaises(em.EMError):
            em.rlc_impedance(10, 0, 1e-4, 50)


class OpticsTest(unittest.TestCase):
    def test_interference(self):
        self.assertAlmostEqual(em.double_slit_spacing(500e-9, 2.0, 0.5e-3), 2e-3)
        self.assertAlmostEqual(
            math.degrees(em.double_slit_angle(500e-9, 1e-6, 1)), 30.0, delta=0.01
        )
        self.assertAlmostEqual(
            math.degrees(em.single_slit_minimum(500e-9, 1e-6, 1)), 30.0, delta=0.01
        )
        with self.assertRaises(em.EMError):
            em.double_slit_angle(1e-3, 1e-3, 2)

    def test_snell_brewster_malus(self):
        angle = em.snell_angle(1.0, 1.5, math.radians(30))
        self.assertAlmostEqual(math.degrees(angle), 19.471, delta=0.01)
        self.assertIsNone(em.snell_angle(1.5, 1.0, math.radians(60)))
        self.assertAlmostEqual(
            math.degrees(em.critical_angle(1.5, 1.0)), 41.810, delta=0.01
        )
        self.assertAlmostEqual(math.degrees(em.brewster_angle(1.0, 1.5)), 56.310, delta=0.01)
        self.assertAlmostEqual(em.malus_intensity(1.0, math.radians(45)), 0.5)
        self.assertAlmostEqual(em.malus_intensity(1.0, 0.0), 1.0)


if __name__ == '__main__':
    unittest.main()
