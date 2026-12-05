import unittest

import rna_folding as rna


class FoldTest(unittest.TestCase):
    def test_hairpin(self):
        result = rna.fold('GGGAAACCC')
        self.assertEqual(result['structure'], '(((...)))')
        self.assertEqual(result['pairs'], [(0, 8), (1, 7), (2, 6)])
        self.assertEqual(result['pair_count'], 3)
        self.assertLess(result['energy_kcal'], 0)
        with self.assertRaises(rna.RNAError):
            rna.fold('GGGX')

    def test_no_pairs(self):
        result = rna.fold('AAAA')
        self.assertEqual(result['structure'], '....')
        self.assertEqual(result['pairs'], [])
        self.assertEqual(result['energy_kcal'], 0)

    def test_dot_bracket_roundtrip(self):
        pairs = rna.from_dot_bracket('((...))')
        self.assertEqual(pairs, [(0, 6), (1, 5)])
        self.assertEqual(rna.dot_bracket(pairs, 7), '((...))')
        with self.assertRaises(rna.RNAError):
            rna.from_dot_bracket('(()')
        with self.assertRaises(rna.RNAError):
            rna.dot_bracket([(0, 5), (1, 6)], 7)

    def test_energy_and_canonical_pairs(self):
        self.assertAlmostEqual(rna.energy_of_structure('GGGAAACCC', [(0, 8), (1, 7), (2, 6)]), -1.4)
        with self.assertRaises(rna.RNAError):
            rna.energy_of_structure('AAAA', [(0, 3)])
        with self.assertRaises(rna.RNAError):
            rna.energy_of_structure('GGGAAACCC', [(0, 1)])


if __name__ == '__main__':
    unittest.main()
