import unittest

import charges
import molecules
from molecule import Molecule, parse


class ChargeModelTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = {entry['id']: entry for entry in molecules.load_all()}

    def molecule(self, identifier):
        return parse(self.entries[identifier]['syntax'])

    def total(self, report):
        return sum(site['partial'] for site in report['atoms']) + sum(
            hydrogen['count'] * hydrogen['charge'] for hydrogen in report['hydrogens']
        )

    def test_water_polarises_and_conserves_charge(self):
        report = charges.charge_report(self.molecule('water'))
        self.assertTrue(report['supported'])
        self.assertEqual(len(report['atoms']), 1)
        oxygen = report['atoms'][0]
        self.assertLess(oxygen['partial'], -0.02)
        hydrogen = report['hydrogens'][0]
        self.assertEqual(hydrogen['count'], 2)
        self.assertGreater(hydrogen['charge'], 0.0)
        self.assertAlmostEqual(self.total(report), 0.0, places=9)

    def test_methane_and_ammonia_signs(self):
        methane = charges.charge_report(self.molecule('methane'))
        self.assertAlmostEqual(self.total(methane), 0.0, places=9)
        self.assertTrue(all(hydrogen['charge'] > 0 for hydrogen in methane['hydrogens']))

        ammonia = charges.charge_report(self.molecule('ammonia'))
        self.assertLess(ammonia['atoms'][0]['partial'], 0.0)
        self.assertTrue(all(hydrogen['charge'] > 0 for hydrogen in ammonia['hydrogens']))
        self.assertAlmostEqual(self.total(ammonia), 0.0, places=9)

    def test_benzene_is_almost_neutral_on_each_atom(self):
        report = charges.charge_report(self.molecule('benzene'))
        self.assertAlmostEqual(self.total(report), 0.0, places=9)
        for site in report['atoms']:
            self.assertLess(abs(site['partial']), 0.1)
        self.assertEqual(len(report['atoms']), 6)

    def test_formal_charges_are_preserved(self):
        sulfate = charges.charge_report(parse('[so4-2]'))
        self.assertTrue(sulfate['supported'])
        self.assertAlmostEqual(sulfate['net_charge'], -2.0, places=9)
        self.assertAlmostEqual(self.total(sulfate), -2.0, places=9)
        ammonium = charges.charge_report(parse('[nh4+1]'))
        self.assertAlmostEqual(ammonium['net_charge'], 1.0, places=9)

    def test_metals_fall_back_to_formal_charges(self):
        report = charges.charge_report(self.molecule('sodium_chloride'))
        self.assertFalse(report['supported'])
        self.assertEqual(
            [site['partial'] for site in report['atoms']],
            [float(site['formal']) for site in report['atoms']],
        )
        self.assertEqual(report['net_charge'], 0)

    def test_accessors_and_validation(self):
        molecule = self.molecule('water')
        values = charges.partial_charges(molecule)
        self.assertEqual(len(values), len(molecule.atoms))
        self.assertAlmostEqual(
            charges.charge_of(molecule, molecule.atoms[0].id), values[0]
        )
        with self.assertRaises(charges.ChargeError):
            charges.charge_of(molecule, 999)
        with self.assertRaises(charges.ChargeError):
            charges.charge_report(Molecule())

    def test_library_invariants(self):
        import math

        for entry in self.entries.values():
            molecule = parse(entry['syntax'])
            report = charges.charge_report(molecule)
            formal = sum(atom.charge for atom in molecule.atoms)
            self.assertAlmostEqual(report['net_charge'], formal, places=6, msg=entry['id'])
            for site in report['atoms']:
                self.assertTrue(math.isfinite(site['partial']), entry['id'])
            for hydrogen in report['hydrogens']:
                self.assertTrue(math.isfinite(hydrogen['charge']), entry['id'])


if __name__ == '__main__':
    unittest.main()
