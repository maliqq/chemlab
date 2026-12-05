import unittest

import early_universe as eu


class CMBTest(unittest.TestCase):
    def test_planck_peak(self):
        self.assertAlmostEqual(eu.cmb_peak_wavelength(2.7255) * 1000, 1.063, delta=0.01)
        self.assertAlmostEqual(eu.cmb_peak_frequency(2.7255) / 1e9, 160.23, delta=0.1)
        self.assertGreater(
            eu.planck_spectrum(160e9, 2.7255),
            eu.planck_spectrum(80e9, 2.7255),
        )
        with self.assertRaises(eu.UniverseError):
            eu.planck_spectrum(0, 2.7255)

    def test_redshift_temperature(self):
        self.assertAlmostEqual(eu.temperature_at_z(1100) * eu.KB / eu.E_CHARGE, 0.2586, delta=0.001)
        self.assertAlmostEqual(eu.redshift_at_temperature(eu.temperature_at_z(1100)), 1100, delta=1e-6)
        with self.assertRaises(eu.UniverseError):
            eu.temperature_at_z(-1)


class ThermalHistoryTest(unittest.TestCase):
    def test_epoch_table(self):
        ids = {epoch['id'] for epoch in eu.EPOCHS}
        self.assertIn('recombination', ids)
        self.assertIn('bbn', ids)
        self.assertIn('qcd', ids)
        self.assertEqual(eu.EPOCHS[-1]['z'], 0)
        for first, second in zip(eu.EPOCHS, eu.EPOCHS[1:]):
            self.assertGreater(first['z'], second['z'])

    def test_saha(self):
        hot = eu.saha_ionization_fraction(10.0, 1e9)
        cold = eu.saha_ionization_fraction(0.1, 1e9)
        self.assertGreater(hot, 0.99)
        self.assertLess(cold, 1e-6)
        with self.assertRaises(eu.UniverseError):
            eu.saha_ionization_fraction(0, 1e9)


class AcousticTest(unittest.TestCase):
    def test_sound_horizon_and_peaks(self):
        horizon = eu.sound_horizon_mpc()
        self.assertGreater(horizon, 140)
        self.assertLess(horizon, 180)
        peaks = eu.acoustic_peak_multipoles(14000, horizon)
        self.assertGreater(peaks[0], 180)
        self.assertLess(peaks[0], 240)
        self.assertEqual(peaks, sorted(peaks))
        self.assertAlmostEqual(eu.bao_scale_mpc(horizon), horizon)
        with self.assertRaises(eu.UniverseError):
            eu.acoustic_peak_multipoles(0, horizon)


if __name__ == '__main__':
    unittest.main()
