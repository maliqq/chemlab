import math
import unittest

import quantum


class BoxAndTunnelTest(unittest.TestCase):
    def test_box_energies_scale_as_n_squared(self):
        first = quantum.box_energy(1, 1e-9)
        self.assertAlmostEqual(quantum.box_energy(2, 1e-9) / first, 4.0)
        self.assertAlmostEqual(quantum.box_energy(3, 1e-9) / first, 9.0)
        self.assertAlmostEqual(
            quantum.box_wavefunction(0.5e-9, 1, 1e-9),
            math.sqrt(2e9),
        )
        with self.assertRaises(quantum.QuantumError):
            quantum.box_energy(0, 1e-9)

    def test_tunnelling(self):
        probability = quantum.tunnelling_probability(
            1 * quantum.E_CHARGE, 2 * quantum.E_CHARGE, 1e-9
        )
        self.assertAlmostEqual(probability, 1.419e-4, delta=1e-7)
        thinner = quantum.tunnelling_probability(
            1 * quantum.E_CHARGE, 2 * quantum.E_CHARGE, 0.5e-9
        )
        self.assertGreater(thinner, probability)
        with self.assertRaises(quantum.QuantumError):
            quantum.tunnelling_probability(0, 1, 1)


class OscillatorHydrogenTest(unittest.TestCase):
    def test_oscillator(self):
        self.assertAlmostEqual(quantum.oscillator_energy(0, 1e15), 0.5 * quantum.HBAR * 1e15)
        self.assertAlmostEqual(
            quantum.oscillator_energy(1, 1e15) - quantum.oscillator_energy(0, 1e15),
            quantum.HBAR * 1e15,
        )

    def test_hydrogen(self):
        self.assertAlmostEqual(quantum.hydrogen_energy_ev(1), -13.6057, delta=1e-4)
        self.assertAlmostEqual(quantum.hydrogen_energy_ev(2), -3.4014, delta=1e-4)
        self.assertAlmostEqual(quantum.transition_wavelength_nm(1, 2), 121.5, delta=0.1)
        self.assertAlmostEqual(quantum.transition_wavelength_nm(2, 3), 656.1, delta=0.2)
        self.assertEqual(quantum.spectral_series(1), 'Lyman')
        self.assertEqual(quantum.spectral_series(2), 'Balmer')
        with self.assertRaises(quantum.QuantumError):
            quantum.transition_wavelength_nm(3, 2)


class SpinBellTest(unittest.TestCase):
    def test_bloch(self):
        vector = quantum.bloch_vector(math.pi / 2, 0.0)
        self.assertAlmostEqual(vector[0], 1.0)
        self.assertAlmostEqual(vector[1], 0.0, places=12)
        self.assertAlmostEqual(vector[2], 0.0, places=12)
        self.assertAlmostEqual(sum(quantum.spin_probabilities(math.pi / 2)), 1.0)

    def test_bell_chsh(self):
        value = abs(quantum.bell_chsh(0, math.pi / 2, math.pi / 4, 3 * math.pi / 4))
        self.assertAlmostEqual(value, 2 * math.sqrt(2), delta=1e-12)
        local = abs(quantum.bell_chsh(0, math.pi / 2, math.pi / 4, math.pi / 4))
        self.assertLessEqual(local, 2.0)


if __name__ == '__main__':
    unittest.main()
