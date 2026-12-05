import unittest

import genetics


class TranscriptionTest(unittest.TestCase):
    def test_transcription_and_replication(self):
        self.assertEqual(genetics.transcribe('ATGAAACCC'), 'AUGAAACCC')
        self.assertEqual(genetics.transcribe('ATGAAACCC', template=True), 'UACUUUGGG')
        parent, daughter = genetics.replicate('ACGT')
        self.assertEqual(parent, 'ACGT')
        self.assertEqual(daughter, 'TGCA')
        with self.assertRaises(ValueError):
            genetics.transcribe('ATGX')

    def test_splicing(self):
        result = genetics.splice('ATGAAACCC', [(0, 3), (6, 9)])
        self.assertEqual(result['dna'], 'ATGCCC')
        self.assertEqual(result['mrna'], 'AUGCCC')
        self.assertEqual(result['introns'], ['AAA'])
        with self.assertRaises(genetics.GeneticsError):
            genetics.splice('ATGAAA', [(0, 3), (2, 6)])
        with self.assertRaises(genetics.GeneticsError):
            genetics.splice('ATGAAA', [(0, 10)])


class MutationTest(unittest.TestCase):
    def test_substitution_classes(self):
        self.assertEqual(genetics.classify_mutation('ATGAAA', 'ATGAAG')['type'], 'synonymous')
        self.assertEqual(genetics.classify_mutation('ATGAAA', 'ATGACA')['type'], 'missense')
        self.assertEqual(genetics.classify_mutation('ATGAAA', 'ATGTAA')['type'], 'nonsense')
        self.assertEqual(genetics.classify_mutation('ATGAAA', 'ATGAAAA')['type'], 'frameshift')
        self.assertEqual(genetics.classify_mutation('ATGAAA', 'ATGAAAAAA')['type'], 'inframe_indel')
        self.assertEqual(genetics.classify_mutation('ATGAAA', 'ATGAAA')['type'], 'none')

    def test_mutation_details(self):
        result = genetics.classify_mutation('ATGAAA', 'ATGTAA')
        self.assertEqual(result['reference_codon'], 'AAA')
        self.assertEqual(result['alternate_codon'], 'TAA')
        self.assertEqual(result['reference_aa'], 'K')
        self.assertEqual(result['alternate_aa'], '*')


class AlignmentTest(unittest.TestCase):
    def test_global_alignment(self):
        result = genetics.needleman_wunsch('ACGT', 'AGT')
        self.assertEqual(result['score'], 4)
        self.assertEqual(result['identity'], 0.75)
        self.assertEqual(result['reference'], 'ACGT')
        self.assertEqual(result['query'], 'A-GT')
        identical = genetics.needleman_wunsch('ACGTT', 'ACGTT')
        self.assertEqual(identical['score'], 10)
        self.assertEqual(identical['identity'], 1.0)


class HardyWeinbergTest(unittest.TestCase):
    def test_genotype_frequencies(self):
        result = genetics.hardy_weinberg(0.5)
        self.assertAlmostEqual(result['homozygous_dominant'], 0.25)
        self.assertAlmostEqual(result['heterozygous'], 0.5)
        self.assertAlmostEqual(result['homozygous_recessive'], 0.25)
        carrier = genetics.hardy_weinberg(0.1)
        self.assertAlmostEqual(carrier['carrier_frequency'], 0.18)
        with self.assertRaises(genetics.GeneticsError):
            genetics.hardy_weinberg(1.2)

    def test_chi_square(self):
        result = genetics.hw_chi_square([1, 2, 1], 0.5)
        self.assertAlmostEqual(result['chi_square'], 0.0)
        self.assertEqual(result['expected'], [1.0, 2.0, 1.0])
        with self.assertRaises(genetics.GeneticsError):
            genetics.hw_chi_square([0, 0, 0], 0.5)


if __name__ == '__main__':
    unittest.main()
