import unittest

import alkaloids
from molecule import Atom, Bond
from rings import minimum_cycle_basis


class AlkaloidGraphTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = {record['id']: record for record in alkaloids.load()}

    def test_formulas_and_ring_counts(self):
        expected = {
            'naphthalene': ('C10H8', [6, 6]),
            'purine': ('C5H4N4', [5, 6]),
            'caffeine': ('C8H10N4O2', [5, 6]),
            'nicotine': ('C10H14N2', [5, 6]),
            'penicillin_g': ('C16H18N2O4S', [4, 5, 6]),
            'morphine': ('C17H19NO3', [5, 6, 6, 6, 6]),
        }
        for identifier, (formula, sizes) in expected.items():
            row = alkaloids.report(self.records[identifier])
            self.assertEqual(row['formula'], formula)
            self.assertEqual(row['ring_sizes'], sizes, identifier)

    def test_naphthalene_uses_two_fused_six_rings(self):
        row = alkaloids.report(self.records['naphthalene'])
        self.assertEqual([cycle['size'] for cycle in row['rings']], [6, 6])
        self.assertTrue(all(cycle['type'] == 'fused' for cycle in row['rings']))
        self.assertTrue(all(cycle['aromatic'] for cycle in row['rings']))
        # The minimum basis does not contain a ten-membered perimeter.
        self.assertNotIn(10, row['ring_sizes'])

    def test_caffeine_and_nicotine(self):
        caffeine = alkaloids.report(self.records['caffeine'])
        elements = [atom['element'] for atom in self.records['caffeine']['atoms']]
        self.assertEqual(elements.count('N'), 4)
        self.assertEqual(elements.count('O'), 2)
        nicotine = alkaloids.report(self.records['nicotine'])
        by_size = {cycle['size']: cycle for cycle in nicotine['rings']}
        self.assertFalse(by_size[5]['aromatic'])
        self.assertTrue(by_size[6]['aromatic'])

    def test_penicillin_and_morphine(self):
        penicillin = alkaloids.report(self.records['penicillin_g'])
        sizes = {cycle['size']: cycle for cycle in penicillin['rings']}
        self.assertEqual(set(sizes), {4, 5, 6})
        self.assertTrue(sizes[6]['aromatic'])
        self.assertFalse(sizes[4]['aromatic'])
        morphine = alkaloids.report(self.records['morphine'])
        self.assertEqual(len(morphine['rings']), 5)
        self.assertEqual(sum(1 for cycle in morphine['rings'] if cycle['aromatic']), 1)

    def test_minimum_basis_for_naphthalene(self):
        record = self.records['naphthalene']
        mol = alkaloids.molecule(record)
        basis = minimum_cycle_basis(mol.atoms, mol.bonds)
        self.assertEqual(len(basis), 2)
        self.assertEqual(sorted(len(cycle['bonds']) for cycle in basis), [6, 6])

    def test_validation(self):
        with self.assertRaises(KeyError):
            alkaloids.by_id('missing', list(self.records.values()))
        with self.assertRaises(alkaloids.AlkaloidError):
            alkaloids.molecule({'id': 'bad', 'atoms': [], 'bonds': []})


if __name__ == '__main__':
    unittest.main()
