import math
import unittest

import orbits
import orbits_page


class OrbitModelTest(unittest.TestCase):
    def test_surface_velocities(self):
        self.assertAlmostEqual(orbits.circular_velocity(orbits.R_EARTH), 7909.9, delta=1.0)
        self.assertAlmostEqual(orbits.escape_velocity(orbits.R_EARTH), 11186.6, delta=1.5)
        values = orbits.orbit(orbits.R_EARTH, orbits.circular_velocity(orbits.R_EARTH))
        self.assertAlmostEqual(values['energy'], -orbits.MU_EARTH / (2 * orbits.R_EARTH), delta=1.0)

    def test_vis_viva_and_period(self):
        radius = 42164.0e3
        speed = orbits.circular_velocity(radius)
        self.assertAlmostEqual(orbits.vis_viva(radius, radius), speed, delta=1e-6)
        period = orbits.orbital_period(radius)
        self.assertAlmostEqual(period, 86164.0, delta=60.0)

    def test_circular_orbit(self):
        radius = 6771.0e3
        values = orbits.orbit(radius, orbits.circular_velocity(radius))
        self.assertEqual(values['kind'], 'circular')
        self.assertAlmostEqual(values['eccentricity'], 0.0, places=6)
        self.assertAlmostEqual(values['semimajor_axis'], radius, delta=1e-3)
        self.assertAlmostEqual(values['periapsis'], radius, delta=0.2)
        self.assertAlmostEqual(values['apoapsis'], radius, delta=0.2)
        self.assertAlmostEqual(values['angular_momentum'], radius * values['speed'], delta=1.0)

    def test_slow_orbit_has_radius_as_apoapsis(self):
        radius = 6771.0e3
        values = orbits.orbit(radius, 0.5 * orbits.circular_velocity(radius))
        self.assertEqual(values['kind'], 'ellipse_apoapsis')
        self.assertAlmostEqual(values['eccentricity'], 0.75, delta=0.01)
        self.assertAlmostEqual(values['apoapsis'], radius, delta=1.0)
        self.assertLess(values['periapsis'], radius)

    def test_escape_and_hyperbola(self):
        radius = 6771.0e3
        escape = orbits.orbit(radius, orbits.escape_velocity(radius))
        self.assertEqual(escape['kind'], 'parabolic')
        self.assertEqual(escape['semimajor_axis'], math.inf)
        self.assertAlmostEqual(escape['eccentricity'], 1.0, places=6)
        self.assertIsNone(escape['period'])

        fast = orbits.orbit(radius, 1.2 * orbits.escape_velocity(radius))
        self.assertEqual(fast['kind'], 'hyperbolic')
        self.assertGreater(fast['eccentricity'], 1.0)
        self.assertLess(fast['semimajor_axis'], 0.0)
        self.assertIsNone(fast['period'])

    def test_presets(self):
        self.assertEqual(len(orbits.PRESETS), 5)
        leo = orbits.preset('leo')
        self.assertAlmostEqual(leo['radius_km'], 6771.0)
        with self.assertRaises(KeyError):
            orbits.preset('missing')
        for entry in orbits.PRESETS:
            values = orbits.orbit(entry['radius_km'] * 1000, entry['speed_km_s'] * 1000)
            self.assertIn(values['kind'], orbits.KIND_RU)

    def test_validation(self):
        with self.assertRaises(ValueError):
            orbits.circular_velocity(0)
        with self.assertRaises(ValueError):
            orbits.escape_velocity(-1)
        with self.assertRaises(ValueError):
            orbits.specific_energy(-1, orbits.R_EARTH)
        with self.assertRaises(ValueError):
            orbits.orbital_period(0)
        with self.assertRaises(ValueError):
            orbits.vis_viva(orbits.R_EARTH, -1)
        with self.assertRaises(ValueError):
            orbits.semimajor_axis(1.0, 0)


class CosmologyBridgeTest(unittest.TestCase):
    def test_critical_density(self):
        hubble = orbits.hubble_si(67.4)
        self.assertAlmostEqual(hubble, 2.184e-18, delta=0.001e-18)
        rho_c = orbits.critical_density(hubble)
        self.assertGreater(rho_c, 8.3e-27)
        self.assertLess(rho_c, 8.8e-27)
        self.assertAlmostEqual(orbits.density_parameter(hubble, rho_c), 1.0, places=12)

    def test_shell_energy_sign(self):
        hubble = orbits.hubble_si(70.0)
        rho_c = orbits.critical_density(hubble)
        radius = 1.0e26
        self.assertAlmostEqual(orbits.hubble_energy(radius, hubble, rho_c), 0.0, delta=100.0)
        self.assertLess(orbits.hubble_energy(radius, hubble, 1.5 * rho_c), 0.0)
        self.assertGreater(orbits.hubble_energy(radius, hubble, 0.5 * rho_c), 0.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            orbits.hubble_si(0)
        with self.assertRaises(ValueError):
            orbits.critical_density(-1)
        with self.assertRaises(ValueError):
            orbits.density_parameter(1, -1)
        with self.assertRaises(ValueError):
            orbits.hubble_energy(0, 1, 1)


class OrbitsPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = orbits_page.render()

    def test_page(self):
        self.assertIn('<title>Орбиты: энергия, vis-viva и убегание — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/orbits/', self.page)
        self.assertIn('class="domain-nav"', self.page)
        self.assertIn('href="../orbits/"', self.page)
        for identifier in (
            'velocity-chart',
            'orbit-marker',
            'preset',
            'r',
            'v',
            'h0',
            'omega',
            'cosmo-rhoc',
            'cosmo-fate',
        ):
            self.assertIn(f'id="{identifier}"', self.page)
        self.assertEqual(self.page.count('<option'), 5)
        self.assertIn('H² = 8πGρ/3', self.page)
        self.assertIn('ρ_c = 3H²/(8πG)', self.page)
        self.assertIn('Факт-чек', self.page)
        self.assertIn('R²', self.page)
        self.assertNotIn('%%', self.page)


if __name__ == '__main__':
    unittest.main()
