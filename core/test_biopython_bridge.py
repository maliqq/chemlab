import copy
import unittest

import export_ir
from adapters import biopython_bridge


@unittest.skipUnless(biopython_bridge.available(), 'Biopython is not installed')
class BiopythonBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = export_ir.build()
        cls.biopolymers = [
            document
            for document in cls.bundle['documents']
            if document['domain'] == 'biopolymer'
        ]
        cls.by_id = {document['id']: document for document in cls.biopolymers}

    def test_bundle_has_the_expected_biopolymers(self):
        self.assertEqual(len(self.biopolymers), 5)
        kinds = {document['primary']['kind'] for document in self.biopolymers}
        self.assertEqual(kinds, {'dna', 'rna', 'protein'})

    def test_all_biopolymers_cross_check(self):
        failures = []
        for document in self.biopolymers:
            enriched = biopython_bridge.enrich(document)
            errors = biopython_bridge.verify(document['primary'], enriched)
            if errors:
                failures.append((document['id'], errors))
        self.assertEqual(failures, [])

    def test_enrich_reports_length_gc_translation_and_reverse_complement(self):
        enriched = biopython_bridge.enrich(self.by_id['dna_hairpin'])
        self.assertTrue(enriched['adapter'].startswith('biopython@'))
        self.assertEqual(enriched['length'], 9)
        self.assertAlmostEqual(enriched['gc_content'], 6 / 9, places=4)
        self.assertEqual(enriched['reverse_complement'], 'GGGTTTCCC')
        self.assertEqual(enriched['translation'], 'GKP')
        self.assertEqual(enriched['codons'], ['GGG', 'AAA', 'CCC'])

    def test_rna_uses_u_not_t(self):
        document = copy.deepcopy(self.by_id['rna_hairpin'])
        document['primary']['sequence'] = 'AUGGCU'
        document['primary']['length'] = 6
        document['primary']['gc_content'] = 0.5
        document['primary']['translation'] = 'MA'
        document['primary']['codons'] = ['AUG', 'GCU']
        enriched = biopython_bridge.enrich(document)
        self.assertEqual(enriched['reverse_complement'], 'AGCCAU')
        self.assertEqual(enriched['translation'], 'MA')
        self.assertEqual(biopython_bridge.verify(document['primary'], enriched), [])

    def test_dna_tolerates_u_and_uses_t(self):
        document = copy.deepcopy(self.by_id['dna_hairpin'])
        document['primary']['sequence'] = 'AUGGCU'
        document['primary']['length'] = 6
        document['primary']['gc_content'] = 0.5
        document['primary']['translation'] = 'MA'
        document['primary']['codons'] = ['ATG', 'GCT']
        enriched = biopython_bridge.enrich(document)
        self.assertEqual(enriched['reverse_complement'], 'AGCCAT')
        self.assertEqual(enriched['translation'], 'MA')
        self.assertEqual(biopython_bridge.verify(document['primary'], enriched), [])

    def test_protein_kind_is_not_translated_as_nucleic(self):
        document = self.by_id['peptide_literal']
        enriched = biopython_bridge.enrich(document)
        self.assertEqual(enriched['length'], 10)
        self.assertIsNone(enriched['gc_content'])
        self.assertIsNone(enriched['reverse_complement'])
        self.assertEqual(enriched['translation'], 'MKWVTFISLL')
        self.assertEqual(biopython_bridge.verify(document['primary'], enriched), [])

    def test_deliberate_gc_mismatch_is_caught(self):
        document = copy.deepcopy(self.by_id['dna_hairpin'])
        enriched = biopython_bridge.enrich(document)
        self.assertEqual(biopython_bridge.verify(document['primary'], enriched), [])
        document['primary']['gc_content'] = 0.1
        errors = biopython_bridge.verify(document['primary'], enriched)
        self.assertTrue(any('GC content' in error for error in errors))

    def test_deliberate_translation_mismatch_is_caught(self):
        document = copy.deepcopy(self.by_id['dna_hairpin'])
        enriched = biopython_bridge.enrich(document)
        self.assertEqual(biopython_bridge.verify(document['primary'], enriched), [])
        document['primary']['translation'] = 'XXX'
        errors = biopython_bridge.verify(document['primary'], enriched)
        self.assertTrue(any('translation' in error for error in errors))

    def test_deliberate_enriched_mismatch_is_caught(self):
        document = copy.deepcopy(self.by_id['dna_hairpin'])
        enriched = biopython_bridge.enrich(document)
        enriched['reverse_complement'] = 'AAAA'
        errors = biopython_bridge.verify(document['primary'], enriched)
        self.assertTrue(any('reverse complement' in error for error in errors))

    def test_check_ir_compares_enriched_block(self):
        document = copy.deepcopy(self.by_id['dna_codon_literal'])
        document['enriched'] = biopython_bridge.enrich(document)
        self.assertEqual(biopython_bridge.check_ir(document), [])
        document['enriched']['translation'] = 'BAD'
        self.assertTrue(biopython_bridge.check_ir(document))

    def test_unknown_kind_is_skipped(self):
        document = {
            'domain': 'biopolymer',
            'primary': {'kind': 'lipid', 'sequence': 'XYZ', 'length': 3},
        }
        self.assertEqual(biopython_bridge.check_ir(document), [])
        enriched = biopython_bridge.enrich(document)
        self.assertTrue(enriched['skipped'])
        self.assertEqual(biopython_bridge.verify(document['primary'], enriched), [])

    def test_check_ir_rejects_non_biopolymer_domain(self):
        self.assertTrue(biopython_bridge.check_ir({'domain': 'molecule', 'primary': {}}))


if __name__ == '__main__':
    unittest.main()
