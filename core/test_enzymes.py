import unittest

import enzymes


class MichaelisMentenTest(unittest.TestCase):
    def test_half_saturation(self):
        self.assertAlmostEqual(enzymes.michaelis_menten(4.0, 10.0, 4.0), 5.0)
        self.assertAlmostEqual(enzymes.michaelis_menten(0.0, 10.0, 4.0), 0.0)
        self.assertGreater(enzymes.michaelis_menten(1000, 10, 4), 9.9)

    def test_kcat_and_efficiency(self):
        self.assertAlmostEqual(enzymes.kcat(100.0, 2.0), 50.0)
        self.assertAlmostEqual(enzymes.catalytic_efficiency(50.0, 5.0), 10.0)
        with self.assertRaises(enzymes.EnzymeError):
            enzymes.kcat(1, 0)
        with self.assertRaises(enzymes.EnzymeError):
            enzymes.michaelis_menten(-1, 1, 1)


class InhibitionTest(unittest.TestCase):
    def test_apparent_constants(self):
        competitive = enzymes.apparent_constants(0.1, 1.0, 0.1, 0.05, 'competitive')
        self.assertAlmostEqual(competitive['vmax'], 1.0)
        self.assertAlmostEqual(competitive['km'], 0.3)
        noncompetitive = enzymes.apparent_constants(0.1, 1.0, 0.1, 0.05, 'noncompetitive')
        self.assertAlmostEqual(noncompetitive['vmax'], 1 / 3)
        self.assertAlmostEqual(noncompetitive['km'], 0.1)
        uncompetitive = enzymes.apparent_constants(0.1, 1.0, 0.1, 0.05, 'uncompetitive')
        self.assertAlmostEqual(uncompetitive['vmax'], 1 / 3)
        self.assertAlmostEqual(uncompetitive['km'], 0.1 / 3)

    def test_velocity_matches_apparent_constants(self):
        for mode in enzymes.INHIBITION_MODES:
            constants = enzymes.apparent_constants(0.1, 1.0, 0.1, 0.05, mode)
            self.assertAlmostEqual(
                enzymes.inhibited_velocity(0.2, 1.0, 0.1, 0.1, 0.05, mode),
                enzymes.michaelis_menten(0.2, constants['vmax'], constants['km']),
            )
        self.assertAlmostEqual(
            enzymes.inhibited_velocity(0.2, 1.0, 0.1, 0, 0.05),
            enzymes.michaelis_menten(0.2, 1.0, 0.1),
        )
        with self.assertRaises(enzymes.EnzymeError):
            enzymes.inhibited_velocity(0.2, 1, 0.1, 0.1, 0.05, 'mixed')


class HillTest(unittest.TestCase):
    def test_hill_limits_and_cooperativity(self):
        self.assertAlmostEqual(enzymes.hill_velocity(1.0, 1.0, 1.0, 2.0), 0.5)
        self.assertAlmostEqual(
            enzymes.hill_velocity(2.0, 1.0, 2.0, 1.0),
            enzymes.michaelis_menten(2.0, 1.0, 2.0),
        )
        self.assertLess(
            enzymes.hill_velocity(0.5, 1.0, 1.0, 2.0),
            enzymes.hill_velocity(0.5, 1.0, 1.0, 1.0),
        )
        with self.assertRaises(enzymes.EnzymeError):
            enzymes.hill_velocity(1, 1, 1, 0)


class LineweaverBurkTest(unittest.TestCase):
    def test_reciprocals(self):
        self.assertEqual(enzymes.lineweaver_burk(2.0, 4.0), {'x': 0.5, 'y': 0.25})
        with self.assertRaises(enzymes.EnzymeError):
            enzymes.lineweaver_burk(0, 1)
        self.assertEqual(enzymes.enzyme('hexokinase')['km'], 0.15)
        with self.assertRaises(KeyError):
            enzymes.enzyme('missing')


if __name__ == '__main__':
    unittest.main()
