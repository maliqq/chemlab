import unittest

import metabolism


class PathwayTest(unittest.TestCase):
    def test_glycolysis(self):
        result = metabolism.glycolysis()
        self.assertEqual(result['steps'], 10)
        self.assertEqual(result['net_atp'], 2)
        self.assertEqual(result['nadh'], 2)
        self.assertEqual(result['pyruvate'], 2)
        self.assertEqual(metabolism.glycolysis(2)['net_atp'], 4)

    def test_krebs(self):
        result = metabolism.krebs()
        self.assertEqual(result['steps'], 8)
        self.assertEqual((result['nadh'], result['fadh2'], result['gtp'], result['co2']), (3, 1, 1, 2))
        double = metabolism.krebs(2)
        self.assertEqual(double['co2'], 4)

    def test_oxidative_phosphorylation(self):
        result = metabolism.oxidative_phosphorylation(10, 2)
        self.assertAlmostEqual(result['total_atp'], 28.0)
        self.assertAlmostEqual(result['protons_pumped'], 112.0)
        with self.assertRaises(metabolism.MetabolismError):
            metabolism.oxidative_phosphorylation(-1, 0)

    def test_atp_yield(self):
        malate = metabolism.atp_yield()
        self.assertEqual(malate['total_atp'], 32.0)
        self.assertEqual((malate['nadh'], malate['fadh2'], malate['co2']), (10, 2, 6))
        glycerol = metabolism.atp_yield(shuttle='glycerol_phosphate')
        self.assertEqual(glycerol['total_atp'], 30.0)
        self.assertEqual(glycerol['shuttle_cost'], 2)
        with self.assertRaises(metabolism.MetabolismError):
            metabolism.atp_yield(shuttle='unknown')

    def test_calvin(self):
        result = metabolism.calvin()
        self.assertEqual((result['co2'], result['atp'], result['nadph'], result['g3p']), (6, 18, 12, 2))
        self.assertEqual(metabolism.calvin(2)['atp'], 36)

    def test_bacteriorhodopsin_and_pmf(self):
        result = metabolism.bacteriorhodopsin(10)
        self.assertEqual(result['protons_pumped'], 10)
        self.assertAlmostEqual(result['atp_equivalent'], 2.5)
        self.assertAlmostEqual(
            metabolism.proton_motive_force(1.0, -70.0), -0.12917, delta=1e-4
        )
        with self.assertRaises(metabolism.MetabolismError):
            metabolism.bacteriorhodopsin(-1)
        with self.assertRaises(metabolism.MetabolismError):
            metabolism.proton_motive_force(1, 0, 0)


if __name__ == '__main__':
    unittest.main()
