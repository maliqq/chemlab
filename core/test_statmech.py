import math
import unittest

import statmech


class ThermodynamicsTest(unittest.TestCase):
    def test_carnot(self):
        self.assertAlmostEqual(statmech.carnot_efficiency(500, 300), 0.4)
        self.assertAlmostEqual(statmech.carnot_work(1000, 500, 300), 400)
        with self.assertRaises(statmech.StatMechError):
            statmech.carnot_efficiency(300, 500)

    def test_entropy(self):
        self.assertAlmostEqual(statmech.entropy_microstates(2), statmech.KB * math.log(2))
        self.assertAlmostEqual(
            statmech.boltzmann_entropy([0.5, 0.5]), statmech.KB * math.log(2)
        )
        self.assertAlmostEqual(statmech.boltzmann_entropy([1.0]), 0.0)
        with self.assertRaises(statmech.StatMechError):
            statmech.boltzmann_entropy([0, 0])

    def test_partition_and_occupations(self):
        self.assertAlmostEqual(
            statmech.partition_function([0, 1], 1.0, [1, 3]),
            1 + 3 * math.exp(-1 / statmech.KB),
        )
        self.assertAlmostEqual(statmech.fermi_dirac(1.0, 1.0, 300), 0.5)
        self.assertGreater(statmech.bose_einstein(0.5 * statmech.KB * 300, 0.0, 300), 1.0)
        with self.assertRaises(statmech.StatMechError):
            statmech.bose_einstein(0.5, 1.0, 300)


class DistributionTest(unittest.TestCase):
    def test_maxwell_boltzmann(self):
        mass, temperature = 4.65e-26, 300
        vmp = statmech.mb_most_probable(temperature, mass)
        mean = statmech.mb_mean_speed(temperature, mass)
        rms = statmech.mb_rms_speed(temperature, mass)
        self.assertLess(vmp, mean)
        self.assertLess(mean, rms)
        self.assertGreater(statmech.maxwell_boltzmann_speed(vmp, temperature, mass), 0)
        self.assertLess(
            statmech.maxwell_boltzmann_speed(vmp + 1000, temperature, mass), 1e-4
        )

    def test_radiation(self):
        self.assertAlmostEqual(statmech.wien_peak(5000) * 1e9, 579.55, delta=0.1)
        self.assertAlmostEqual(statmech.stefan_boltzmann_power(1, 300), 459.3, delta=0.5)
        peak = statmech.wien_peak(5000)
        self.assertGreater(
            statmech.planck_radiance(peak, 5000),
            statmech.planck_radiance(peak * 0.5, 5000),
        )
        with self.assertRaises(statmech.StatMechError):
            statmech.planck_radiance(-1, 5000)


class IsingTest(unittest.TestCase):
    def test_low_temperature_orders(self):
        cold = statmech.metropolis_ising(size=8, temperature=1.0, steps=20000, seed=7)
        hot = statmech.metropolis_ising(size=8, temperature=3.0, steps=20000, seed=7)
        self.assertGreater(cold['magnetization'], 0.8)
        self.assertLess(hot['magnetization'], 0.6)
        with self.assertRaises(statmech.StatMechError):
            statmech.metropolis_ising(size=1)


if __name__ == '__main__':
    unittest.main()
