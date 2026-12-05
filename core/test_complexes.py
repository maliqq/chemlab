import unittest

import complexes as cx


class CoordinationComplexTest(unittest.TestCase):
    def test_d_electron_counts(self):
        self.assertEqual(cx.d_electrons('Fe', 2), 6)
        self.assertEqual(cx.d_electrons('Fe', 3), 5)
        self.assertEqual(cx.d_electrons('Cu', 2), 9)
        self.assertEqual(cx.d_electrons('Ni', 0), 10)
        self.assertEqual(cx.d_electrons('Pt', 2), 8)
        with self.assertRaises(cx.ComplexError):
            cx.d_electrons('Na', 1)
        with self.assertRaises(cx.ComplexError):
            cx.d_electrons('Fe', 20)

    def test_spin_states(self):
        self.assertEqual(cx.unpaired_electrons(6, 'octahedral', 'strong'), 0)
        self.assertEqual(cx.unpaired_electrons(6, 'octahedral', 'weak'), 4)
        self.assertEqual(cx.unpaired_electrons(5, 'octahedral', 'strong'), 1)
        self.assertEqual(cx.unpaired_electrons(8, 'square_planar', 'strong'), 0)
        self.assertEqual(cx.unpaired_electrons(9, 'square_planar', 'strong'), 1)
        self.assertEqual(cx.unpaired_electrons(10, 'tetrahedral', 'strong'), 0)
        with self.assertRaises(cx.ComplexError):
            cx.unpaired_electrons(11, 'octahedral', 'weak')
        with self.assertRaises(cx.ComplexError):
            cx.unpaired_electrons(6, 'linear', 'weak')

    def test_representative_complexes(self):
        ferro = cx.complex_report(cx.complex_by_id('ferrocyanide'))
        self.assertEqual((ferro['d_count'], ferro['unpaired'], ferro['moment_bm']), (6, 0, 0.0))
        ferri = cx.complex_report(cx.complex_by_id('ferricyanide'))
        self.assertEqual(ferri['unpaired'], 1)
        self.assertAlmostEqual(ferri['moment_bm'], 1.73, delta=0.01)
        aqua = cx.complex_report(cx.complex_by_id('hexaaquairon2'))
        self.assertEqual(aqua['unpaired'], 4)
        self.assertAlmostEqual(aqua['moment_bm'], 4.90, delta=0.01)
        cisplatin = cx.complex_report(cx.complex_by_id('cisplatin'))
        self.assertEqual(cisplatin['unpaired'], 0)
        self.assertEqual(cisplatin['coordination'], 4)

    def test_charge_balance_and_validation(self):
        bad = cx.Complex('bad', '[X]', 'Fe', 2, (cx.Ligand('CN', 6, -1),), -3)
        with self.assertRaises(cx.ComplexError):
            cx.complex_report(bad)
        with self.assertRaises(KeyError):
            cx.complex_by_id('missing')
        with self.assertRaises(cx.ComplexError):
            cx.spin_only_moment(-1)


if __name__ == '__main__':
    unittest.main()
