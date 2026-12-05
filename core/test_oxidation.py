import unittest

import molecules
import oxidation
from molecule import Molecule, parse


class OxidationStateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = {entry['id']: entry for entry in molecules.load_all()}

    def report(self, identifier):
        return oxidation.oxidation_report(parse(self.entries[identifier]['syntax']))

    def test_water_methane_ammonia(self):
        water = self.report('water')
        self.assertEqual(water['atoms'][0]['oxidation'], -2)
        self.assertEqual(water['hydrogens'][0]['oxidation'], 1)

        methane = self.report('methane')
        self.assertEqual(methane['atoms'][0]['oxidation'], -4)
        self.assertEqual(methane['hydrogens'][0]['oxidation'], 1)

        ammonia = self.report('ammonia')
        self.assertEqual(ammonia['atoms'][0]['oxidation'], -3)
        self.assertEqual(ammonia['sum'], 0)

    def test_co2_and_sulfate(self):
        co2 = oxidation.oxidation_report(parse('o=c=o'))
        self.assertEqual([atom['oxidation'] for atom in co2['atoms']], [-2, 4, -2])
        sulfate = oxidation.oxidation_report(parse('[so4-2]'))
        self.assertEqual(sulfate['atoms'][0]['oxidation'], 6)
        self.assertEqual(sulfate['sum'], -2)
        nitrate = oxidation.oxidation_report(parse('[no3-1]'))
        self.assertEqual(nitrate['atoms'][0]['oxidation'], 5)
        self.assertEqual(nitrate['sum'], -1)

    def test_ammonium_and_benzene(self):
        ammonium = oxidation.oxidation_report(parse('[nh4+1]'))
        self.assertEqual(ammonium['atoms'][0]['oxidation'], -3)
        self.assertEqual(ammonium['sum'], 1)
        benzene = self.report('benzene')
        self.assertTrue(all(atom['oxidation'] == -1 for atom in benzene['atoms']))
        self.assertTrue(all(hydrogen['oxidation'] == 1 for hydrogen in benzene['hydrogens']))

    def test_library_invariants(self):
        for entry in self.entries.values():
            molecule = parse(entry['syntax'])
            report = oxidation.oxidation_report(molecule)
            formal = sum(atom.charge for atom in molecule.atoms)
            self.assertAlmostEqual(report['sum'], formal, places=6, msg=entry['id'])

    def test_accessors_and_validation(self):
        molecule = parse('o')
        self.assertEqual(oxidation.oxidation_of(molecule, 0), -2)
        self.assertEqual(len(oxidation.oxidation_states(molecule)), 1)
        with self.assertRaises(oxidation.OxidationError):
            oxidation.oxidation_of(molecule, 99)
        with self.assertRaises(oxidation.OxidationError):
            oxidation.oxidation_report(Molecule())


if __name__ == '__main__':
    unittest.main()
