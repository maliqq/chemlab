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

    def test_formal_charges(self):
        sodium = parse('[na+1]')
        self.assertEqual(sodium.formula(), 'Na')
        self.assertEqual(sodium.atoms[0].charge, 1)
        self.assertEqual(sodium.atoms[0].hydrogens, 0)
        chloride = parse('[cl-1]')
        self.assertEqual(chloride.formula(), 'Cl')
        self.assertEqual(chloride.atoms[0].charge, -1)
        self.assertEqual(chloride.atoms[0].hydrogens, 0)
        ammonium = parse('[n+1]')
        self.assertEqual(ammonium.formula(), 'NH4')
        self.assertEqual(ammonium.atoms[0].hydrogens, 4)
        hydroxide = parse('[oh-]')
        self.assertEqual(hydroxide.formula(), 'HO')
        self.assertEqual(hydroxide.atoms[0].hydrogens, 1)
        self.assertEqual(hydroxide.to_dict()['net_charge'], -1)

    def test_radicals(self):
        methyl = parse('[c.]')
        self.assertEqual(methyl.formula(), 'CH3')
        self.assertEqual(methyl.atoms[0].unpaired_e, 1)
        self.assertEqual(methyl.atoms[0].hydrogens, 3)
        self.assertEqual(parse('[c.1]').atoms[0].unpaired_e, 1)

    def test_double_bond_e_z(self):
        trans = parse('c - ^c = c - _c')
        self.assertEqual(trans.bonds[1].stereo, 'E')
        cis = parse('c - ^c = c - ^c')
        self.assertEqual(cis.bonds[1].stereo, 'Z')
        plain = parse('c = c')
        self.assertIsNone(plain.bonds[0].stereo)

    def test_polyatomic_ions(self):
        sulfate = parse('[so4-2]')
        self.assertEqual(sulfate.formula(), 'SO4')
        self.assertEqual(sulfate.to_dict()['net_charge'], -2)
        self.assertEqual(len(sulfate.atoms), 5)
        nitrate = parse('[no3-1]')
        self.assertEqual(nitrate.formula(), 'NO3')
        self.assertEqual(nitrate.to_dict()['net_charge'], -1)
        phosphate = parse('[po4-3]')
        self.assertEqual(phosphate.to_dict()['net_charge'], -3)
        ammonium = parse('[nh4+1]')
        self.assertEqual(ammonium.formula(), 'NH4')
        self.assertEqual(ammonium.to_dict()['net_charge'], 1)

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
