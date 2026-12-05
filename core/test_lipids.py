import unittest

import lipids


class PhospholipidTest(unittest.TestCase):
    def test_phospholipid_data(self):
        pc = lipids.phospholipid('pc')
        self.assertEqual(pc['formula'], 'C40H80NO8P')
        self.assertEqual(pc['charge'], 0)
        self.assertEqual(lipids.tail_summary('pc')['carbons'], 32)
        ps = lipids.phospholipid('ps')
        self.assertEqual(ps['charge'], -1)
        self.assertEqual(lipids.tail_summary('ps')['double_bonds'], 1)
        self.assertEqual(lipids.tail_summary('cardiolipin')['chains'], 4)
        self.assertTrue(lipids.is_amphipathic('pc'))
        with self.assertRaises(lipids.LipidError):
            lipids.phospholipid('missing')

    def test_cofactors(self):
        self.assertEqual(lipids.cofactor('cholesterol')['rings'], 4)
        self.assertEqual(lipids.heme_metal(), 'Fe')
        self.assertEqual(lipids.cofactor('chlorophyll_a')['metal'], 'Mg')
        self.assertEqual(lipids.chlorophyll_peaks(), (430, 662))
        self.assertTrue(lipids.coa_has_thiol())
        self.assertEqual(lipids.cofactor('nad_plus')['formula'], 'C21H27N7O14P2')
        self.assertEqual(lipids.cofactor('nadh')['formula'], 'C21H29N7O14P2')

    def test_redox(self):
        self.assertAlmostEqual(lipids.nad_redox_potential(1.0), -0.320)
        self.assertLess(lipids.nad_redox_potential(10.0), -0.320)
        self.assertAlmostEqual(lipids.nad_ratio(10, 2), 5.0)
        with self.assertRaises(lipids.LipidError):
            lipids.nad_redox_potential(0)
        with self.assertRaises(lipids.LipidError):
            lipids.nad_ratio(1, 0)


if __name__ == '__main__':
    unittest.main()
