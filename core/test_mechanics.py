import math
import unittest

import mechanics


class OscillatorTest(unittest.TestCase):
    def test_harmonic(self):
        self.assertAlmostEqual(mechanics.harmonic(0.0, 2.0, math.pi), 2.0)
        self.assertAlmostEqual(mechanics.harmonic(0.5, 2.0, math.pi), 0.0, places=12)
        self.assertAlmostEqual(mechanics.harmonic_energy(2.0, math.pi, 1.0), 2 * math.pi ** 2)

    def test_damping_regimes(self):
        self.assertEqual(mechanics.damping_regime(2.0, 0.5), 'underdamped')
        self.assertEqual(mechanics.damping_regime(2.0, 2.0), 'critical')
        self.assertEqual(mechanics.damping_regime(2.0, 4.0), 'overdamped')
        under = mechanics.damped(0.5, 2.0, 0.2)
        critical = mechanics.damped(0.5, 2.0, 2.0)
        over = mechanics.damped(0.5, 2.0, 4.0)
        self.assertLess(under, 1.0)
        self.assertGreater(critical, 0)
        self.assertGreater(over, 0)
        with self.assertRaises(mechanics.MechanicsError):
            mechanics.damped(1.0, 0.0, 0.1)

    def test_driven_resonance(self):
        omega0, gamma, force = 2.0, 0.2, 1.0
        peak = mechanics.resonance_frequency(omega0, gamma)
        self.assertLess(peak, omega0)
        amplitudes = [mechanics.driven_amplitude(w, omega0, gamma, force)
                      for w in (1.0, peak, 2.0, 4.0)]
        self.assertEqual(max(amplitudes), amplitudes[1])
        self.assertAlmostEqual(mechanics.driven_phase(omega0, omega0, gamma), math.pi / 2)

    def test_coupled_modes_and_beats(self):
        lower, upper = mechanics.coupled_pendulum_modes(9.8, 1.0, 0.5, 1.0)
        self.assertAlmostEqual(lower, math.sqrt(9.8))
        self.assertGreater(upper, lower)
        self.assertAlmostEqual(mechanics.beat_frequency(5.0, 4.0), 1.0)


class GravityAndFluidTest(unittest.TestCase):
    def test_kepler_period(self):
        days = mechanics.orbital_period(1.496e11, 1.32712440018e20) / 86400
        self.assertAlmostEqual(days, 365.26, delta=0.1)

    def test_two_body_acceleration(self):
        masses = [2.0, 3.0]
        positions = [(0.0, 0.0), (2.0, 0.0)]
        accelerations = mechanics.n_body_accelerations(masses, positions, 6.674e-11)
        self.assertAlmostEqual(accelerations[0][0], 6.674e-11 * 3.0 / 4.0)
        self.assertAlmostEqual(accelerations[1][0], -6.674e-11 * 2.0 / 4.0)
        with self.assertRaises(mechanics.MechanicsError):
            mechanics.n_body_accelerations([1, 1], [(0, 0), (0, 0)])

    def test_lagrangian_hamiltonian(self):
        kinetic = 0.5 * 2 * 3 ** 2
        potential = 0.5 * 4 * 1 ** 2
        self.assertAlmostEqual(mechanics.harmonic_lagrangian(1, 3, 2, 4), kinetic - potential)
        self.assertAlmostEqual(mechanics.harmonic_hamiltonian(1, 3, 2, 4), kinetic + potential)
        self.assertEqual(mechanics.hamilton_equations(1, 6, 2, 4), (3.0, -4.0))

    def test_fluids(self):
        pressure = mechanics.bernoulli_pressure(100000, 0.0, 0.0, 2.0, 0.0)
        self.assertLess(pressure, 100000)
        self.assertAlmostEqual(mechanics.reynolds_number(1000, 1, 0.05, 1e-3), 50000)
        self.assertAlmostEqual(mechanics.continuity_velocity(2.0, 1.0, 0.5), 4.0)
        with self.assertRaises(mechanics.MechanicsError):
            mechanics.reynolds_number(1, 1, 1, 0)


if __name__ == '__main__':
    unittest.main()
