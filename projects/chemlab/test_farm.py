import unittest

from farm import DEFAULT_FILE, load, report, validate
from molecule import parse


class MedicineLibraryTest(unittest.TestCase):
    def setUp(self):
        self.entries = load(DEFAULT_FILE)

    def test_library_is_valid(self):
        self.assertEqual(len(self.entries), 5)
        self.assertEqual(validate(self.entries), [])
        self.assertEqual(len({entry['id'] for entry in self.entries}), 5)

    def test_formulas_are_derived_from_the_dsl(self):
        expected = {
            'aspirin': 'C9H8O4',
            'paracetamol': 'C8H9NO2',
            'ibuprofen': 'C13H18O2',
            'metformin': 'C4H11N5',
            'salicylic_acid': 'C7H6O3',
        }
        by_id = {entry['id']: entry for entry in self.entries}
        for key, formula in expected.items():
            self.assertNotIn('formula', by_id[key])
            self.assertEqual(parse(by_id[key]['syntax']).formula(), formula)

    def test_aspirin_has_one_ring_and_two_substituents(self):
        by_id = {entry['id']: entry for entry in self.entries}
        molecule = parse(by_id['aspirin']['syntax'])
        self.assertEqual(len(molecule.rings), 1)
        self.assertEqual(molecule.rings[0]['size'], 6)
        self.assertEqual(len(molecule.atoms), 13)

    def test_metformin_is_acyclic(self):
        by_id = {entry['id']: entry for entry in self.entries}
        molecule = parse(by_id['metformin']['syntax'])
        self.assertEqual(molecule.rings, [])
        self.assertEqual(molecule.formula(), 'C4H11N5')

    def test_report_derives_formula(self):
        rows = report(self.entries)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(row['formula'] == parse(row['syntax']).formula() for row in rows))

    def test_invalid_syntax_is_reported(self):
        broken = [dict(self.entries[0], syntax='c - x')]
        self.assertTrue(validate(broken))


if __name__ == '__main__':
    unittest.main()
