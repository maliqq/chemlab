import math
import unittest

import stellar


class StellarStructureTest(unittest.TestCase):
    def test_mass_luminosity_and_lifetime(self):
        self.assertAlmostEqual(stellar.luminosity_from_mass(1.0), 1.0)
        self.assertAlmostEqual(stellar.luminosity_from_mass(2.0), 2 ** 3.5)
        self.assertAlmostEqual(stellar.main_sequence_lifetime_gyr(1.0), 10.0)
        self.assertAlmostEqual(stellar.main_sequence_lifetime_gyr(2.0), 10 / 2 ** 2.5)
        with self.assertRaises(stellar.StellarError):
            stellar.luminosity_from_mass(0)

    def test_hr_data(self):
        by_id = {star['id']: star for star in stellar.STARS}
        self.assertEqual(by_id['sun']['spectral'], 'G2V')
        self.assertLess(by_id['proxima']['temperature_k'], by_id['sun']['temperature_k'])
        self.assertGreater(by_id['betelgeuse']['radius_rsun'], 100)
        self.assertLess(by_id['sirius_b']['radius_rsun'], 0.01)
        self.assertEqual(by_id['betelgeuse']['class'], 'supergiant')

    def test_fusion_stages_and_supernova(self):
        self.assertEqual(stellar.fusion_stage(1e6), 'none')
        self.assertEqual(stellar.fusion_stage(2e7), 'hydrogen')
        self.assertEqual(stellar.fusion_stage(2e9), 'oxygen')
        self.assertEqual(stellar.fusion_stage(4e9), 'silicon')
        self.assertTrue(stellar.supernova_progenitor(20))
        self.assertFalse(stellar.supernova_progenitor(1))


class CompactObjectTest(unittest.TestCase):
    def test_white_dwarf_and_chandrasekhar(self):
        self.assertAlmostEqual(stellar.white_dwarf_radius_km(1.0), 8400.0)
        self.assertAlmostEqual(stellar.white_dwarf_radius_km(0.5), 8400 * 2 ** (1 / 3))
        with self.assertRaises(stellar.StellarError):
            stellar.white_dwarf_radius_km(stellar.CHANDRASEKHAR)
        self.assertAlmostEqual(stellar.CHANDRASEKHAR, 1.44)

    def test_neutron_star_and_black_hole(self):
        neutron = stellar.compact_object(1.4, 'neutron_star')
        self.assertAlmostEqual(neutron['radius_km'], 12.0)
        self.assertGreater(neutron['density_kg_m3'], 1e17)
        black_hole = stellar.compact_object(10, 'black_hole')
        self.assertAlmostEqual(black_hole['radius_km'], 29.533, delta=0.01)
        self.assertAlmostEqual(black_hole['escape_velocity_km_s'], 299792.458, delta=1.0)
        with self.assertRaises(stellar.StellarError):
            stellar.compact_object(1.4, 'quark_star')


if __name__ == '__main__':
    unittest.main()
