import unittest

from molecule import Atom, Bond, parse
from rings import analyze


def graph(atom_count, edges):
    atoms = [Atom(id=index, element='C') for index in range(atom_count)]
    bonds = [Bond(id=index, a=a, b=b) for index, (a, b) in enumerate(edges)]
    return atoms, bonds


class RingPerceptionTest(unittest.TestCase):
    def test_benzene_template_is_one_aromatic_cycle(self):
        payload = parse('(0)').to_dict()
        self.assertEqual(len(payload['cycles']), 1)
        cycle = payload['cycles'][0]
        self.assertEqual(cycle['size'], 6)
        self.assertTrue(cycle['aromatic'])
        self.assertEqual(cycle['type'], 'isolated')

    def test_explicit_cyclohexane_is_not_aromatic(self):
        payload = parse('c{1} - c - c - c - c - c{1}').to_dict()
        self.assertEqual(len(payload['cycles']), 1)
        self.assertEqual(payload['cycles'][0]['size'], 6)
        self.assertFalse(payload['cycles'][0]['aromatic'])

    def test_fused_squares_are_classified_as_fused(self):
        atoms, bonds = graph(6, [(0, 1), (1, 2), (2, 3), (3, 0), (2, 4), (4, 5), (5, 1)])
        cycles = analyze(atoms, bonds)
        self.assertTrue(any(cycle['type'] == 'fused' for cycle in cycles))

    def test_spiro_squares_share_one_atom(self):
        atoms, bonds = graph(7, [(0, 1), (1, 2), (2, 3), (3, 0), (0, 4), (4, 5), (5, 6), (6, 0)])
        cycles = analyze(atoms, bonds)
        self.assertTrue(any(cycle['type'] == 'spiro' for cycle in cycles))


if __name__ == '__main__':
    unittest.main()
