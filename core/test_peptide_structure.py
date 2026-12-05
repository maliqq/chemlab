import unittest

import peptide_structure as ps


class AssemblyTest(unittest.TestCase):
    def test_backbone_assembly(self):
        built = ps.assemble('ACDE')
        self.assertEqual(built['sequence'], 'ACDE')
        self.assertEqual(built['atoms'], 22)
        self.assertEqual(built['bonds'], 21)
        self.assertEqual(built['formula'], 'C12H22N4O5S')
        self.assertEqual(len(built['residue_atoms']), 4)
        self.assertEqual(built['residue_atoms'][1]['atoms']['SG'], 10)
        with self.assertRaises(ps.PeptideError):
            ps.assemble('AX')

    def test_glycine_has_no_cb(self):
        built = ps.assemble('GG')
        self.assertIsNone(built['residue_atoms'][0]['atoms']['CB'])
        self.assertLess(built['atoms'], ps.assemble('AA')['atoms'])

    def test_disulfide_bridge(self):
        built = ps.assemble('CC')
        before = built['formula']
        bridges = ps.disulfide_bridges(built, [(0, 1)])
        self.assertEqual(len(bridges), 1)
        self.assertNotEqual(built['formula'], before)
        with self.assertRaises(ps.PeptideError):
            ps.disulfide_bridges(built, [(0, 0)])
        with self.assertRaises(ps.PeptideError):
            ps.disulfide_bridges(ps.assemble('AC'), [(0, 1)])


class ChargeAndStructureTest(unittest.TestCase):
    def test_pi(self):
        self.assertAlmostEqual(ps.isoelectric_point('ACDE'), 2.928, delta=0.01)
        self.assertGreater(ps.isoelectric_point('KKK'), 9.0)
        self.assertLess(ps.isoelectric_point('DDD'), 4.0)
        self.assertAlmostEqual(ps.charge_at_ph('ACDE', ps.isoelectric_point('ACDE')), 0.0, delta=1e-6)
        with self.assertRaises(ps.PeptideError):
            ps.charge_at_ph('A', 15)

    def test_secondary_structure(self):
        self.assertEqual(ps.ramachandran_region(-60, -45), 'alpha')
        self.assertEqual(ps.ramachandran_region(-120, 130), 'beta')
        self.assertEqual(ps.ramachandran_region(-75, 150), 'ppII')
        self.assertEqual(ps.ramachandran_region(60, 45), 'left_alpha')
        self.assertEqual(ps.ramachandran_region(0, 0), 'coil')
        self.assertEqual(
            ps.assign_secondary_structure([(-60, -45), (-120, 130)]),
            ['alpha', 'beta'],
        )
        with self.assertRaises(ps.PeptideError):
            ps.ramachandran_region(200, 0)


if __name__ == '__main__':
    unittest.main()
