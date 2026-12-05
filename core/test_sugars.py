import unittest

import sugars
from molecule import compute_hydrogens


class SugarGraphTest(unittest.TestCase):
    def test_glucose_monomer(self):
        beta = sugars.monomer('glc', 'beta')
        alpha = sugars.monomer('glc', 'alpha')
        self.assertEqual(beta.formula(), 'C6H12O6')
        self.assertEqual(beta.source, 'glc-beta')
        self.assertEqual(beta.atoms[sugars.C1].stereo, 'up')
        self.assertEqual(alpha.atoms[sugars.C1].stereo, 'down')
        self.assertEqual(sum(1 for atom in beta.atoms if atom.element == 'C'), 6)
        self.assertEqual(sum(1 for atom in beta.atoms if atom.element == 'O'), 6)

    def test_hexose_stereochemistry_differs(self):
        glucose = sugars.monomer('glc')
        galactose = sugars.monomer('gal')
        mannose = sugars.monomer('man')
        self.assertEqual(glucose.atoms[sugars.C4].stereo, 'down')
        self.assertEqual(galactose.atoms[sugars.C4].stereo, 'up')
        self.assertEqual(mannose.atoms[sugars.C2].stereo, 'up')

    def test_pentose_has_no_c6(self):
        xylose = sugars.monomer('xyl')
        self.assertEqual(xylose.formula(), 'C5H10O5')
        self.assertEqual(sum(1 for atom in xylose.atoms if atom.element == 'C'), 5)

    def test_glcnac_amide(self):
        monomer = sugars.monomer('glcnac')
        self.assertEqual(monomer.formula(), 'C8H15NO6')
        nitrogen = next(atom for atom in monomer.atoms if atom.element == 'N')
        self.assertEqual(nitrogen.hydrogens, 1)

    def test_alpha_14_trimer(self):
        chain = sugars.polymer('glc', 3, 'alpha-1,4')
        self.assertEqual(chain.formula(), 'C18H32O16')
        self.assertEqual(chain.source, 'glc-alpha-1,4')
        # Two glycosidic bonds link three residues.
        links = sum(
            1 for bond in chain.bonds
            if chain.atoms[bond.a].element in {'C', 'O'}
            and chain.atoms[bond.b].element in {'C', 'O'}
            and bond.order == 1
        )
        self.assertGreater(links, 10)
        self.assertTrue(any(atom.stereo == 'down' for atom in chain.atoms))

    def test_beta_linkage_flips_anomer(self):
        alpha = sugars.polymer('glc', 2, 'alpha-1,4')
        beta = sugars.polymer('glc', 2, 'beta-1,4')
        self.assertEqual(alpha.formula(), beta.formula())
        self.assertNotEqual(
            [atom.stereo for atom in alpha.atoms],
            [atom.stereo for atom in beta.atoms],
        )

    def test_alpha_16_branch(self):
        branched = sugars.polymer('glc', 3, 'alpha-1,4', branches=((1, 2),))
        self.assertEqual(branched.formula(), 'C30H52O26')
        # The branch anchor O6 now has two bonds (C6 and the branch C1).
        o6_atoms = [
            atom.id for atom in branched.atoms
            if atom.element == 'O' and atom.hydrogens == 0
        ]
        self.assertGreaterEqual(len(o6_atoms), 5)

    def test_validation(self):
        with self.assertRaises(sugars.SugarError):
            sugars.monomer('unknown')
        with self.assertRaises(sugars.SugarError):
            sugars.polymer('glc', 0)
        with self.assertRaises(sugars.SugarError):
            sugars.polymer('glc', 2, 'gamma-1,4')
        with self.assertRaises(sugars.SugarError):
            sugars.polymer('xyl', 3, 'alpha-1,4', branches=((1, 2),))


if __name__ == '__main__':
    unittest.main()
