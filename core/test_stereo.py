import unittest

import stereo
from molecule import Atom, Bond, Molecule, parse

# RDKit ETKDG coordinates for CHFClBr; probe CIP codes: A = S, B = R.
COORDS_A = {
    0: (-0.0476, 0.1120, 0.0663),   # C
    1: (-0.1605, 1.2383, -0.7086),  # F
    2: (-1.3542, -1.0307, -0.3007), # Cl
    3: (1.6975, -0.6868, -0.2044),  # Br
    4: (-0.1352, 0.3672, 1.1474),   # H
}
COORDS_B = {
    0: (-0.0667, 0.1243, -0.1167),
    1: (-0.1190, 1.3140, 0.5725),
    2: (-1.3400, -0.9810, 0.4251),
    3: (1.6264, -0.7152, 0.3322),
    4: (-0.1007, 0.2580, -1.2131),
}


def chiral(explicit_h=True):
    atoms = [Atom(0, 'C'), Atom(1, 'F'), Atom(2, 'Cl'), Atom(3, 'Br')]
    bonds = [Bond(0, 1), Bond(0, 2), Bond(0, 3)]
    if explicit_h:
        atoms.append(Atom(4, 'H'))
        bonds.append(Bond(0, 4))
    else:
        atoms[0].hydrogens = 1
    return Molecule(atoms=atoms, bonds=bonds)


class StereoTests(unittest.TestCase):
    def test_cip_priorities(self):
        self.assertEqual(stereo.cip_priorities(chiral(), 0), [3, 2, 1, 4])
        self.assertEqual(stereo.cip_priorities(chiral(False), 0), [3, 2, 1, None])

    def test_rs_matches_the_rdkit_probe(self):
        self.assertEqual(stereo.assign_rs(chiral(), 0, COORDS_A), 'S')
        self.assertEqual(stereo.assign_rs(chiral(), 0, COORDS_B), 'R')

    def test_implicit_hydrogen_is_inferred(self):
        coords = {key: value for key, value in COORDS_A.items() if key != 4}
        self.assertEqual(stereo.assign_rs(chiral(False), 0, coords), 'S')

    def test_mirror_image_flips_rs(self):
        mirrored = {key: (-value[0], value[1], value[2]) for key, value in COORDS_A.items()}
        self.assertEqual(stereo.assign_rs(chiral(), 0, mirrored), 'R')

    def test_recursive_priority(self):
        atoms = [
            Atom(0, 'C'), Atom(1, 'Br'), Atom(2, 'Cl'),
            Atom(3, 'C'), Atom(4, 'O'), Atom(5, 'C'),
        ]
        bonds = [
            Bond(0, 1), Bond(0, 2), Bond(0, 3), Bond(0, 5),
            Bond(3, 4),
        ]
        molecule = Molecule(atoms=atoms, bonds=bonds)
        self.assertEqual(stereo.cip_priorities(molecule, 0), [1, 2, 3, 5])

    def test_non_stereocentre(self):
        molecule = Molecule(
            atoms=[Atom(0, 'C'), Atom(1, 'Cl'), Atom(2, 'Cl')],
            bonds=[Bond(0, 1), Bond(0, 2)],
        )
        molecule.atoms[0].hydrogens = 2
        with self.assertRaises(stereo.StereoError):
            stereo.cip_priorities(molecule, 0)

    def test_ez_is_already_on_the_bond(self):
        alkene = parse('c - ^c = c - _c')
        double = next(bond for bond in alkene.bonds if bond.order == 2)
        self.assertEqual(double.stereo, 'E')

    def test_stereocenters_map(self):
        centers = stereo.stereocenters(chiral(), COORDS_A)
        self.assertEqual(centers, {0: 'S'})


if __name__ == '__main__':
    unittest.main()
