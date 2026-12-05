import math
import unittest

import integrator as integ


class IntegratorTest(unittest.TestCase):
    def test_harmonic_verlet_energy_drift(self):
        k, mass = 1.0, 1.0
        force = lambda positions: [integ._scale(positions[0], -k)]
        positions = [(1.0, 0.0, 0.0)]
        velocities = [(0.0, 0.0, 0.0)]
        initial = integ.harmonic_energy(positions[0], velocities[0], k, mass)
        positions, velocities = integ.velocity_verlet(
            positions, velocities, [mass], force, 0.01, 100_000
        )
        final = integ.harmonic_energy(positions[0], velocities[0], k, mass)
        self.assertLess(abs(final - initial), 1e-5)

    def test_verlet_drifts_less_than_euler(self):
        k, mass = 1.0, 1.0
        force = lambda positions: [integ._scale(positions[0], -k)]
        start = [(1.0, 0.0, 0.0)]
        zero = [(0.0, 0.0, 0.0)]
        initial = integ.harmonic_energy(start[0], zero[0], k, mass)

        verlet_pos, verlet_vel = integ.velocity_verlet(
            start, zero, [mass], force, 0.01, 2_000
        )
        euler_pos, euler_vel = integ.semi_implicit_euler(
            start, zero, [mass], force, 0.01, 2_000
        )
        verlet_error = abs(integ.harmonic_energy(verlet_pos[0], verlet_vel[0], k, mass) - initial)
        euler_error = abs(integ.harmonic_energy(euler_pos[0], euler_vel[0], k, mass) - initial)
        self.assertLess(verlet_error, euler_error)

    def test_adaptive_substeps(self):
        self.assertEqual(integ.substep_count(1e-3, 0.0, 1e-3), 4)
        self.assertEqual(integ.substep_count(1e-3, 1e12, 1e-3), 8)
        self.assertGreaterEqual(integ.substep_count(1e-3, 1e3, 1e-3), 4)
        self.assertLessEqual(integ.substep_count(1e-3, 1e3, 1e-3), 8)
        self.assertEqual(integ.substep_count(1e-3, 1e6, 1e-3, minimum=2, maximum=5), 5)

    def test_validation_and_observation(self):
        force = lambda positions: [(0.0, 0.0, 0.0)]
        with self.assertRaises(integ.IntegratorError):
            integ.velocity_verlet([(0.0, 0.0, 0.0)], [], [1.0], force, 0.1, 1)
        with self.assertRaises(integ.IntegratorError):
            integ.velocity_verlet([(0.0, 0.0, 0.0)], [(0.0, 0.0, 0.0)], [0.0], force, 0.1, 1)
        with self.assertRaises(integ.IntegratorError):
            integ.velocity_verlet([(0.0, 0.0, 0.0)], [(0.0, 0.0, 0.0)], [1.0], force, 0.0, 1)
        with self.assertRaises(integ.IntegratorError):
            integ.substep_count(1.0, 1.0, 0.0)
        seen = []
        integ.velocity_verlet(
            [(0.0, 0.0, 0.0)], [(1.0, 0.0, 0.0)], [1.0], force, 0.1, 3,
            observe=lambda positions, velocities: seen.append(positions[0]),
        )
        self.assertEqual(len(seen), 3)
        self.assertAlmostEqual(seen[-1][0], 0.3, delta=1e-12)

    def test_zero_steps(self):
        positions = [(0.2, 0.3, 0.4)]
        velocities = [(1.0, 2.0, 3.0)]
        force = lambda p: [(0.0, 0.0, 0.0)]
        out = integ.velocity_verlet(positions, velocities, [2.0], force, 0.1, 0)
        self.assertEqual(out, (positions, velocities))


if __name__ == '__main__':
    unittest.main()
