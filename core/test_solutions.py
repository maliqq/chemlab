import math
import unittest

import solutions


class SolutionEquilibriumTest(unittest.TestCase):
    def test_strong_acid_and_base(self):
        self.assertAlmostEqual(solutions.ph_from_concentration(0.1), 1.0)
        self.assertAlmostEqual(solutions.ph_strong_base(0.01), 12.0)
        with self.assertRaises(solutions.SolutionError):
            solutions.ph_from_concentration(0)

    def test_weak_acid_and_base(self):
        acetic = solutions.ka_from_pka(solutions.WEAK_ACIDS['acetic'][1])
        self.assertAlmostEqual(solutions.ph_weak_acid(0.1, acetic), 2.883, delta=0.001)
        ammonia_kb = 10 ** (-solutions.WEAK_BASES['ammonia'][1])
        self.assertAlmostEqual(solutions.ph_weak_base(0.1, ammonia_kb), 11.122, delta=0.001)

    def test_pka_pkb_conversion(self):
        self.assertAlmostEqual(solutions.pka_from_ka(1.8e-5), 4.745, delta=0.001)
        self.assertAlmostEqual(solutions.kb_from_pka(9.25), 1.78e-5, delta=1e-7)
        with self.assertRaises(solutions.SolutionError):
            solutions.pka_from_ka(-1)

    def test_henderson_hasselbalch(self):
        self.assertAlmostEqual(solutions.buffer_ph(4.76, 0.1, 0.1), 4.76)
        self.assertAlmostEqual(solutions.buffer_ph(4.76, 0.1, 0.01), 3.76)
        self.assertAlmostEqual(solutions.buffer_ratio(4.76, 5.76), 10.0)
        with self.assertRaises(solutions.SolutionError):
            solutions.buffer_ph(4.76, 0, 0.1)

    def test_ksp_and_solubility(self):
        self.assertAlmostEqual(solutions.ksp([1e-5, 1e-5]), 1e-10)
        self.assertAlmostEqual(solutions.solubility_from_ksp(1.8e-10), 1.3416e-5, delta=1e-9)
        magnesium = solutions.salt_row('mgoh2')
        self.assertAlmostEqual(magnesium['solubility_m'], 1.118e-4, delta=1e-6)
        with self.assertRaises(KeyError):
            solutions.salt_row('missing')
        with self.assertRaises(solutions.SolutionError):
            solutions.solubility_from_ksp(1e-10, 0, 1)


if __name__ == '__main__':
    unittest.main()
