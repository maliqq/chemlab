import unittest

from codons import codons, gc_content, reverse_complement, translate
from loops import analyze as analyze_loops
from biopolymers import DEFAULT_FILE, load, report, validate


class CodonTest(unittest.TestCase):
    def test_dna_translation(self):
        self.assertEqual(translate('ATGGCC', 'dna'), 'MA')
        self.assertEqual(translate('ATGTAA', 'dna'), 'M*')
        self.assertEqual(translate('ATGTAA', 'dna', stop_at_stop=True), 'M')

    def test_rna_translation(self):
        self.assertEqual(translate('AUGGCC', 'rna'), 'MA')
        self.assertEqual(translate('AUGUAA', 'rna', stop_at_stop=True), 'M')

    def test_codon_split_reports_incomplete_tail(self):
        complete, tail = codons('ATGGCC A', 'dna')
        self.assertEqual(complete, ['ATG', 'GCC'])
        self.assertEqual(tail, 'A')

    def test_reverse_complement_and_gc(self):
        self.assertEqual(reverse_complement('ATGC', 'dna'), 'GCAT')
        self.assertEqual(reverse_complement('AUGC', 'rna'), 'GCAU')
        self.assertAlmostEqual(gc_content('GGCC', 'dna'), 1.0)
        self.assertAlmostEqual(gc_content('ATAT', 'dna'), 0.0)

    def test_invalid_alphabet(self):
        with self.assertRaises(ValueError):
            translate('ATGX', 'dna')


class LoopTest(unittest.TestCase):
    def test_hairpin(self):
        result = analyze_loops(9, [[0, 8], [1, 7], [2, 6]])
        types = [loop['type'] for loop in result['loops']]
        self.assertIn('hairpin', types)
        hairpin = next(loop for loop in result['loops'] if loop['type'] == 'hairpin')
        self.assertEqual(hairpin['positions'], [3, 4, 5])

    def test_internal_loop_and_hairpin(self):
        result = analyze_loops(12, [[0, 11], [2, 9]])
        types = [loop['type'] for loop in result['loops']]
        self.assertIn('internal', types)
        self.assertIn('hairpin', types)
        internal = next(loop for loop in result['loops'] if loop['type'] == 'internal')
        self.assertEqual((internal['left'], internal['right']), (1, 1))

    def test_pseudoknot_is_flagged(self):
        result = analyze_loops(13, [[0, 10], [2, 12]])
        self.assertTrue(result['pseudoknot'])
        self.assertTrue(result['crossings'])
        self.assertEqual(result['loops'], [])


class BiopolymerTest(unittest.TestCase):
    def setUp(self):
        self.entries = load(DEFAULT_FILE)

    def test_library_is_valid(self):
        self.assertEqual(len(self.entries), 5)
        self.assertEqual(validate(self.entries), [])

    def test_dna_hairpin(self):
        row = next(item for item in report(self.entries) if item['id'] == 'dna_hairpin')
        self.assertEqual(row['type'], 'dna')
        self.assertEqual(row['length'], 9)
        self.assertEqual(row['translation'], 'GKP')
        self.assertEqual(row['loops']['loops'][0]['type'], 'hairpin')

    def test_internal_loop_record(self):
        row = next(item for item in report(self.entries) if item['id'] == 'dna_internal_loop')
        types = [loop['type'] for loop in row['loops']['loops']]
        self.assertIn('internal', types)
        self.assertIn('hairpin', types)

    def test_protein_has_no_pairs_or_codons(self):
        row = next(item for item in report(self.entries) if item['id'] == 'peptide_literal')
        self.assertEqual(row['type'], 'protein')
        self.assertEqual(row['translation'], 'MKWVTFISLL')
        self.assertNotIn('codons', row)

    def test_bad_pair_is_reported(self):
        broken = [dict(self.entries[0], pairs=[[0, 99]])]
        self.assertTrue(validate(broken))


if __name__ == '__main__':
    unittest.main()
