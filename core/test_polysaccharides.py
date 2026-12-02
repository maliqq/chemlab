import unittest

from polysaccharides import DEFAULT_FILE, load, parse_syntax, report, validate


class PolysaccharideTest(unittest.TestCase):
    def setUp(self):
        self.entries = load(DEFAULT_FILE)

    def test_library_is_valid(self):
        self.assertEqual(len(self.entries), 5)
        self.assertEqual(validate(self.entries), [])

    def test_amylose_and_cellulose_differ_by_linkage(self):
        by_id = {entry['id']: entry for entry in self.entries}
        self.assertEqual(by_id['amylose']['linkage'], 'alpha-1,4')
        self.assertEqual(by_id['cellulose']['linkage'], 'beta-1,4')
        self.assertEqual(by_id['amylose']['structure'], 'linear')
        self.assertEqual(by_id['amylopectin']['structure'], 'branched')
        self.assertEqual(by_id['glycogen']['structure'], 'highly branched')

    def test_syntax_and_dp_match(self):
        for entry in self.entries:
            unit, count = parse_syntax(entry['syntax'])
            self.assertIn(unit, {'glc', 'glcnac'})
            self.assertEqual(count, entry['dp'])

    def test_report_derives_residue_formula(self):
        rows = {row['id']: row for row in report(self.entries)}
        self.assertEqual(rows['amylose']['formula'], '(C6H10O5)n')
        self.assertEqual(rows['chitin']['formula'], '(C8H13NO5)n')
        self.assertEqual(rows['chitin']['unit'], 'glcnac')

    def test_invalid_syntax_is_reported(self):
        broken = [dict(self.entries[0], syntax='glc', dp=1000)]
        self.assertTrue(validate(broken))

    def test_dp_mismatch_is_reported(self):
        broken = [dict(self.entries[0], dp=999)]
        self.assertTrue(validate(broken))


if __name__ == '__main__':
    unittest.main()
