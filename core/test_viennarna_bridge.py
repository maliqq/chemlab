import copy
import unittest

import export_ir
from adapters import viennarna_bridge


def _document(sequence, kind='rna', pairs=None, pseudoknot=False):
    return {
        'domain': 'biopolymer',
        'primary': {
            'kind': kind,
            'sequence': sequence,
            'length': len(sequence),
            'pairs': pairs or [],
            'pseudoknot': pseudoknot,
        },
    }


def _is_balanced(structure):
    depth = 0
    for character in structure:
        if character == '(':
            depth += 1
        elif character == ')':
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


@unittest.skipUnless(viennarna_bridge.available(), 'ViennaRNA is not installed')
class ViennaRNABridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = export_ir.build()
        cls.documents = [
            document
            for document in cls.bundle['documents']
            if document['domain'] == 'biopolymer'
        ]
        cls.nucleic = [
            document
            for document in cls.documents
            if document['primary'].get('kind') in {'rna', 'dna'}
        ]
        cls.by_id = {document['id']: document for document in cls.documents}

    def test_folds_known_hairpin(self):
        document = _document('GGGAAACCC')
        enriched = viennarna_bridge.enrich(document)
        self.assertEqual(viennarna_bridge.verify(document['primary'], enriched), [])
        self.assertLess(enriched['mfe'], 0)
        self.assertEqual(enriched['structure'], '(((...)))')
        self.assertTrue(_is_balanced(enriched['structure']))
        self.assertEqual(len(enriched['structure']), 9)
        self.assertEqual(enriched['pairs'], [[0, 8], [1, 7], [2, 6]])
        for i, j in enriched['pairs']:
            self.assertLess(i, j)
            self.assertGreaterEqual(i, 0)
            self.assertLess(j, 9)

    def test_dna_is_folded_as_rna(self):
        enriched = viennarna_bridge.enrich(self.by_id['dna_hairpin'])
        self.assertTrue(enriched['adapter'].startswith('viennarna@'))
        self.assertEqual(enriched['structure'], '(((...)))')
        self.assertEqual(enriched['pairs'], [[0, 8], [1, 7], [2, 6]])
        self.assertLess(enriched['mfe'], 0)

    def test_all_nucleic_documents_cross_check(self):
        self.assertEqual(len(self.nucleic), 4)
        failures = []
        for document in self.nucleic:
            enriched = viennarna_bridge.enrich(document)
            errors = viennarna_bridge.verify(document['primary'], enriched)
            errors.extend(viennarna_bridge.check_ir(document))
            if errors:
                failures.append((document['id'], errors))
        self.assertEqual(failures, [])

    def test_out_of_range_enriched_pair_is_caught(self):
        document = _document('GGGAAACCC')
        enriched = viennarna_bridge.enrich(document)
        enriched['pairs'] = enriched['pairs'] + [[0, 99]]
        errors = viennarna_bridge.verify(document['primary'], enriched)
        self.assertTrue(any('out of range' in error for error in errors), errors)

    def test_unbalanced_dot_bracket_is_caught(self):
        document = _document('GGGAAACCC')
        enriched = viennarna_bridge.enrich(document)
        enriched['structure'] = '(((...)).'
        errors = viennarna_bridge.verify(document['primary'], enriched)
        self.assertTrue(any('dot-bracket' in error for error in errors), errors)

    def test_check_ir_skips_protein_and_unknown_kinds(self):
        self.assertEqual(
            viennarna_bridge.check_ir(self.by_id['peptide_literal']), []
        )
        self.assertEqual(
            viennarna_bridge.check_ir(_document('MKW', kind='protein')), []
        )
        self.assertEqual(
            viennarna_bridge.check_ir(_document('MKW', kind='mystery')), []
        )

    def test_check_ir_rejects_crossing_primary_pairs_without_flag(self):
        crossing = _document('GGGAAACCC', pairs=[[0, 7], [1, 8]])
        self.assertTrue(viennarna_bridge.check_ir(crossing))
        flagged = _document(
            'GGGAAACCC', pairs=[[0, 7], [1, 8]], pseudoknot=True
        )
        self.assertEqual(viennarna_bridge.check_ir(flagged), [])

    def test_check_ir_rejects_out_of_range_primary_pair(self):
        document = _document('GGGAAACCC', pairs=[[0, 9]])
        self.assertTrue(viennarna_bridge.check_ir(document))

    def test_check_ir_does_not_require_primary_pairs_to_equal_mfe(self):
        document = _document('GGGAAACCC', pairs=[])
        self.assertEqual(viennarna_bridge.check_ir(document), [])
        self.assertNotEqual(
            viennarna_bridge.enrich(document)['pairs'], []
        )

    def test_check_ir_compares_enriched_block(self):
        document = copy.deepcopy(self.by_id['rna_hairpin'])
        document['enriched'] = viennarna_bridge.enrich(document)
        self.assertEqual(viennarna_bridge.check_ir(document), [])
        document['enriched']['pairs'] = [[0, 99]]
        self.assertTrue(viennarna_bridge.check_ir(document))


if __name__ == '__main__':
    unittest.main()
