import unittest

import electrophysiology as ep


class NernstTest(unittest.TestCase):
    def test_ion_reversal_potentials(self):
        self.assertAlmostEqual(ep.ion_nernst_mv('Na'), 64.0, delta=0.2)
        self.assertAlmostEqual(ep.ion_nernst_mv('K'), -91.3, delta=0.2)
        self.assertAlmostEqual(ep.ion_nernst_mv('Cl'), -61.6, delta=0.2)
        self.assertGreater(ep.ion_nernst_mv('Ca'), 100)
        with self.assertRaises(ep.ElectrophysiologyError):
            ep.nernst_mv(0, 1, 1)

    def test_ghk(self):
        self.assertAlmostEqual(ep.ghk_voltage({'K': 1.0}), ep.ion_nernst_mv('K'), delta=0.1)
        mixed = ep.ghk_voltage({'K': 1, 'Na': 0.05, 'Cl': 0.45})
        self.assertGreater(mixed, ep.ion_nernst_mv('K'))
        self.assertLess(mixed, ep.ion_nernst_mv('Na'))
        with self.assertRaises(ep.ElectrophysiologyError):
            ep.ghk_voltage({})
        with self.assertRaises(ep.ElectrophysiologyError):
            ep.ghk_voltage({'K': -1})


class PumpTest(unittest.TestCase):
    def test_cycle_stoichiometry(self):
        cycle = ep.pump_cycle(1)
        self.assertEqual((cycle['na_out'], cycle['k_in'], cycle['atp']), (3, 2, 1))
        self.assertAlmostEqual(ep.pump_current(1.0), 96485.33212)
        with self.assertRaises(ep.ElectrophysiologyError):
            ep.pump_cycle(-1)


class HodgkinHuxleyTest(unittest.TestCase):
    def test_resting_and_spike(self):
        resting = ep.simulate_hh(stimulus_ua_cm2=0)
        self.assertAlmostEqual(resting['resting_mv'], -65.0, delta=2.0)
        self.assertEqual(resting['spikes'], 0)
        stimulated = ep.simulate_hh(stimulus_ua_cm2=10)
        self.assertGreater(stimulated['peak_mv'], 0)
        self.assertGreaterEqual(stimulated['spikes'], 1)
        self.assertGreater(len(stimulated['trace']), 1000)

    def test_validation(self):
        with self.assertRaises(ep.ElectrophysiologyError):
            ep.simulate_hh(duration_ms=0)
        with self.assertRaises(ep.ElectrophysiologyError):
            ep.simulate_hh(dt_ms=0)


if __name__ == '__main__':
    unittest.main()
