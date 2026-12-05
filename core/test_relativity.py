import math
import unittest

import relativity as rel


class LorentzTest(unittest.TestCase):
    def test_gamma_and_rapidity(self):
        self.assertAlmostEqual(rel.lorentz_factor(0.6), 1.25)
        self.assertAlmostEqual(rel.lorentz_factor(0.0), 1.0)
        self.assertAlmostEqual(math.tanh(rel.rapidity(0.6)), 0.6)
        with self.assertRaises(rel.RelativityError):
            rel.lorentz_factor(1.0)

    def test_dilation_and_contraction(self):
        self.assertAlmostEqual(rel.time_dilation(1.0, 0.6), 1.25)
        self.assertAlmostEqual(rel.length_contraction(1.0, 0.6), 0.8)
        with self.assertRaises(rel.RelativityError):
            rel.time_dilation(-1, 0.6)

    def test_transform_and_interval(self):
        t, x = rel.lorentz_transform(1.0, 0.0, 0.6)
        self.assertAlmostEqual(t, 1.25)
        self.assertAlmostEqual(x, -0.6 * rel.C * 1.25)
        back = rel.inverse_lorentz_transform(t, x, 0.6)
        self.assertAlmostEqual(back[0], 1.0)
        self.assertAlmostEqual(back[1], 0.0)
        interval = rel.spacetime_interval(0, 0, 1.0, 0.6 * rel.C)
        transformed = rel.lorentz_transform(1.0, 0.6 * rel.C, 0.6)
        self.assertAlmostEqual(
            rel.spacetime_interval(0, 0, *transformed), interval, delta=100.0
        )

    def test_velocity_addition(self):
        self.assertAlmostEqual(rel.velocity_addition(0.5, 0.5), 0.8)
        self.assertAlmostEqual(rel.velocity_addition(0.0, 0.9), 0.9)
        with self.assertRaises(rel.RelativityError):
            rel.velocity_addition(1.0, 0.0)


class EnergyTest(unittest.TestCase):
    def test_momentum_energy(self):
        mass = 1.0
        beta = 0.6
        momentum = rel.relativistic_momentum(mass, beta)
        energy = rel.total_energy(mass, beta)
        self.assertAlmostEqual(energy, 1.25 * rel.C ** 2)
        self.assertAlmostEqual(rel.energy_from_momentum(mass, momentum), energy)
        self.assertAlmostEqual(rel.invariant_mass(energy, momentum), mass)
        self.assertAlmostEqual(
            rel.kinetic_energy(mass, beta), energy - mass * rel.C ** 2
        )
        with self.assertRaises(rel.RelativityError):
            rel.invariant_mass(1.0, 1.0e10)

    def test_doppler(self):
        approaching = rel.doppler_wavelength(500e-9, 0.5, approaching=True)
        receding = rel.doppler_wavelength(500e-9, 0.5, approaching=False)
        self.assertLess(approaching, 500e-9)
        self.assertGreater(receding, 500e-9)
        self.assertAlmostEqual(approaching * receding, (500e-9) ** 2, delta=1e-24)


if __name__ == '__main__':
    unittest.main()
