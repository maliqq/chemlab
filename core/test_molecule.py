import unittest

from molecule import MoleculeError, parse


class MoleculeSyntaxTest(unittest.TestCase):
    def test_benzene_template(self):
        molecule = parse('(0)')
        self.assertEqual(molecule.formula(), 'C6H6')
        self.assertEqual(len(molecule.atoms), 6)
        self.assertEqual(len(molecule.bonds), 6)
        self.assertEqual(molecule.rings[0]['name'], 'benzene')
        self.assertTrue(all(atom.element == 'C' and atom.aromatic for atom in molecule.atoms))
        self.assertTrue(all(atom.hydrogens == 1 for atom in molecule.atoms))
        self.assertTrue(all(bond.aromatic and bond.order == 1.5 for bond in molecule.bonds))

    def test_simple_chain_and_implicit_hydrogens(self):
        molecule = parse('c - c - n')
        self.assertEqual(molecule.formula(), 'C2H7N')
        self.assertEqual([atom.element for atom in molecule.atoms], ['C', 'C', 'N'])
        self.assertEqual([atom.hydrogens for atom in molecule.atoms], [3, 2, 2])
        self.assertEqual(len(molecule.bonds), 2)

    def test_explicit_ring_label(self):
        molecule = parse('c{1} - c - c - c - c - c{1}')
        self.assertEqual(molecule.formula(), 'C6H12')
        self.assertEqual(len(molecule.bonds), 6)
        self.assertEqual(molecule.rings[0]['size'], 6)
        self.assertEqual(molecule.rings[0]['atoms'], [0, 1, 2, 3, 4, 5])

    def test_group_continues_chain_and_stereo(self):
        molecule = parse('c - [^oh] - p')
        self.assertEqual([atom.element for atom in molecule.atoms], ['C', 'O', 'P'])
        self.assertEqual(molecule.atoms[1].stereo, 'up')
        self.assertEqual(molecule.atoms[1].hydrogens, 0)
        self.assertEqual(molecule.atoms[2].hydrogens, 2)
        self.assertEqual(molecule.bonds[0].stereo, 'up')

    def test_branch_does_not_change_main_chain(self):
        molecule = parse('c(-oh) - n')
        self.assertEqual(molecule.formula(), 'CH5NO')
        self.assertEqual([atom.element for atom in molecule.atoms], ['C', 'O', 'N'])
        self.assertEqual(molecule.bonds[0].b, 1)  # c -> O branch
        self.assertEqual(molecule.bonds[1].a, 0)  # main chain still from c
        self.assertEqual(molecule.bonds[1].b, 2)

    def test_template_as_substituent(self):
        molecule = parse('(0) - c')
        self.assertEqual(molecule.formula(), 'C7H8')
        self.assertEqual(len(molecule.atoms), 7)
        self.assertEqual(molecule.atoms[-1].element, 'C')
        self.assertEqual(molecule.atoms[-1].hydrogens, 3)
        self.assertEqual(molecule.atoms[0].hydrogens, 0)

    def test_down_stereo(self):
        molecule = parse('c - [_oh]')
        self.assertEqual(molecule.atoms[1].stereo, 'down')
        self.assertEqual(molecule.bonds[0].stereo, 'down')

    def test_unclosed_ring_is_an_error(self):
        with self.assertRaises(MoleculeError):
            parse('c{1} - c')

    def test_unknown_element_is_an_error(self):
        with self.assertRaises(MoleculeError):
            parse('c - x')

    def test_graph_payload_is_plain_json(self):
        payload = parse('(0)').to_dict()
        self.assertEqual(payload['formula'], 'C6H6')
        self.assertEqual(payload['atoms'][0]['element'], 'C')
        self.assertEqual(payload['bonds'][0]['order'], 1.5)


if __name__ == '__main__':
    unittest.main()
