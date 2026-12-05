import math
import unittest

import matter


class GasLawTest(unittest.TestCase):
    def test_ideal_gas(self):
        self.assertAlmostEqual(
            matter.ideal_pressure(1, 273.15, 0.022414), 101324.9, delta=0.5
        )
        self.assertAlmostEqual(
            matter.ideal_volume(1, 273.15, 101325), 0.0224140, delta=1e-6
        )
        self.assertAlmostEqual(
            matter.compressibility(101325, 0.022414, 1, 273.15), 1.0, delta=1e-4
        )

    def test_van_der_waals(self):
        ideal = matter.ideal_pressure(1, 300, 0.0245)
        real = matter.vdw_pressure('CO2', 1, 300, 0.0245)
        self.assertLess(real, ideal)
        self.assertGreater(real, 0)
        with self.assertRaises(matter.MatterError):
            matter.van_der_waals_pressure(1, 300, 1e-5, 0.364, 4.27e-5)
        with self.assertRaises(matter.MatterError):
            matter.vdw_pressure('missing', 1, 300, 0.0245)


class PhaseDiagramTest(unittest.TestCase):
    def test_water_phases(self):
        self.assertEqual(matter.phase_at(matter.WATER, 250, 101325), 'solid')
        self.assertEqual(matter.phase_at(matter.WATER, 298, 101325), 'liquid')
        self.assertEqual(matter.phase_at(matter.WATER, 380, 101325), 'gas')
        self.assertEqual(matter.phase_at(matter.WATER, 700, 30e6), 'supercritical')
        self.assertEqual(matter.phase_at(matter.WATER, 700, 1e5), 'gas')

    def test_co2_and_vapor_pressure(self):
        self.assertEqual(matter.phase_at(matter.CO2, 298, 101325), 'gas')
        self.assertGreater(matter.vapor_pressure(matter.WATER, 373.15), 90000)
        with self.assertRaises(matter.MatterError):
            matter.phase_at(matter.WATER, 0, 101325)


class SpectroscopyTest(unittest.TestCase):
    def test_reference_tables(self):
        self.assertTrue(any('C=O' in row[0] for row in matter.IR_BANDS))
        self.assertTrue(any('Ar-H' in row[0] for row in matter.NMR_SHIFTS))
        self.assertTrue(any('бензол' in row[0] for row in matter.UV_CHROMOPHORES))

    def test_beer_lambert_and_conversions(self):
        absorbance = matter.beer_lambert(1000, 0.001, 1.0)
        self.assertAlmostEqual(absorbance, 1.0)
        self.assertAlmostEqual(matter.transmittance(absorbance), 0.1)
        self.assertAlmostEqual(matter.wavelength_to_energy_ev(300), 4.1328, delta=1e-3)
        self.assertAlmostEqual(matter.wavenumber_to_wavelength_um(1700), 5.882, delta=1e-3)
        with self.assertRaises(matter.MatterError):
            matter.beer_lambert(-1, 1, 1)


class CrystalLatticeTest(unittest.TestCase):
    def test_densities(self):
        self.assertAlmostEqual(matter.cubic_density(2, 55.845, 2.866e-10), 7.88, delta=0.02)
        self.assertAlmostEqual(matter.cubic_density(4, 63.546, 3.615e-10), 8.96, delta=0.03)
        self.assertAlmostEqual(matter.cubic_density(4, 58.44, 5.64e-10), 2.16, delta=0.03)

    def test_packing_and_neighbours(self):
        self.assertAlmostEqual(matter.LATTICES['bcc']['packing'], 0.680, delta=0.001)
        self.assertAlmostEqual(matter.LATTICES['fcc']['packing'], 0.7405, delta=1e-4)
        self.assertAlmostEqual(matter.nearest_neighbor('fcc', 1.0), 1 / math.sqrt(2))
        self.assertAlmostEqual(matter.nearest_neighbor('bcc', 1.0), math.sqrt(3) / 2)
        with self.assertRaises(matter.MatterError):
            matter.cubic_density(0, 1, 1)


if __name__ == '__main__':
    unittest.main()
