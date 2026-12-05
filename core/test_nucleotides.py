import unittest

import nucleotides as nt


class BaseTest(unittest.TestCase):
    def test_base_formulas_and_complements(self):
        self.assertEqual(nt.base('A')['formula'], 'C5H5N5')
        self.assertEqual(nt.base('T')['complement'], 'A')
        self.assertEqual(nt.base('G')['kind'], 'purine')
        self.assertEqual(nt.base('U')['formula'], 'C4H4N2O2')
        with self.assertRaises(nt.NucleotideError):
            nt.base('X')

    def test_nucleotide_formulas(self):
        self.assertEqual(nt.NUCLEOTIDES['ATP']['formula'], 'C10H16N5O13P3')
        self.assertEqual(nt.NUCLEOTIDES['ATP']['phosphates'], 3)
        self.assertEqual(nt.NUCLEOTIDES['dTMP']['base'], 'T')

    def test_duplex_rules(self):
        self.assertEqual(nt.complement('ATGC'), 'TACG')
        self.assertEqual(nt.reverse_complement('ATGC'), 'GCAT')
        self.assertEqual(nt.complement('AUGC', 'rna'), 'UACG')
        self.assertEqual(nt.gc_content('GGCCAT'), 4 / 6)
        with self.assertRaises(nt.NucleotideError):
            nt.complement('ATX')


class ThermodynamicsAndHelixTest(unittest.TestCase):
    def test_melting_temperature(self):
        self.assertEqual(nt.melting_temperature('ATGCATGC'), 24.0)
        long = nt.melting_temperature('ATGC' * 10)
        self.assertGreater(long, 40)
        self.assertLess(long, 110)
        with self.assertRaises(nt.NucleotideError):
            nt.melting_temperature('A')

    def test_atp_and_helix(self):
        self.assertEqual(nt.atp_hydrolysis(2), -61.0)
        self.assertEqual(nt.helix_length_a(10), 34.0)
        self.assertAlmostEqual(nt.helix_turns(10), 1.0)
        duplex = nt.duplex('ATGCATGC')
        self.assertEqual(duplex['bottom'], 'GCATGCAT')
        self.assertEqual(duplex['length'], 8)
        self.assertEqual(duplex['tm_c'], 24.0)
        with self.assertRaises(nt.NucleotideError):
            nt.helix_length_a(-1)


if __name__ == '__main__':
    unittest.main()
