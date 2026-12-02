import unittest

import composition
import elements as element_table
import farm
import molecule
import molecules


class CompositionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        composition.element_index.cache_clear()
        cls.index = composition.element_index()

    def test_index_covers_the_parser_symbols(self):
        self.assertEqual(len(self.index), 118)
        symbols = {element['symbol'] for element in element_table.load()['elements']}
        self.assertEqual(set(self.index), symbols)
        for symbol in molecule.ELEMENTS:
            self.assertIn(symbol.capitalize(), self.index)

    def test_hydrogen_resolves_to_reference_isotope_and_shell(self):
        hydrogen = composition.resolve_element('H')
        self.assertEqual(hydrogen['atomic_mass'], 1.008)
        self.assertEqual(hydrogen['reference_isotope'], 1)
        self.assertEqual(hydrogen['neutrons'], 0)
        self.assertEqual(hydrogen['shells'], [1])
        self.assertEqual(hydrogen['shell_count'], 1)
        self.assertEqual(hydrogen['nuclear_charge'], 1)

    def test_oxygen_atom_gets_mass_shells_and_coulomb_charge(self):
        water = molecule.parse('o')
        payload = composition.resolve(water)
        self.assertEqual(payload['formula'], 'H2O')
        self.assertEqual(payload['implicit_hydrogens'], 2)
        self.assertEqual(payload['mass'], 18.015)
        self.assertEqual(len(payload['atoms']), 1)
        oxygen = payload['atoms'][0]
        self.assertEqual(oxygen['element'], 'O')
        self.assertEqual(oxygen['atomic_mass'], 15.999)
        self.assertEqual(oxygen['reference_isotope'], 16)
        self.assertEqual(oxygen['neutrons'], 8)
        self.assertEqual(oxygen['shells'], [2, 6])
        self.assertEqual(oxygen['shell_count'], 2)
        self.assertEqual(oxygen['nuclear_charge'], 8)
        self.assertEqual(oxygen['hydrogens'], 2)

    def test_molecular_mass_includes_implicit_hydrogens(self):
        self.assertEqual(composition.molecular_mass(molecule.parse('c')), 16.043)
        self.assertAlmostEqual(composition.molecular_mass(molecule.parse('(0)')), 78.114)
        self.assertAlmostEqual(composition.molecular_mass(molecule.parse('C{20}')), 282.556)

    def test_to_dict_exposes_mass_and_resolved_atoms(self):
        payload = molecule.parse('c - c - [oh]').to_dict()
        self.assertEqual(payload['formula'], 'C2H6O')
        self.assertEqual(payload['mass'], 46.069)
        self.assertEqual(payload['implicit_hydrogens'], 6)
        for atom in payload['atoms']:
            self.assertIn('atomic_mass', atom)
            self.assertIn('reference_isotope', atom)
            self.assertIn('shells', atom)
            self.assertIn('shell_count', atom)
            self.assertIn('nuclear_charge', atom)
        self.assertEqual(payload['atoms'][2]['atomic_mass'], 15.999)

    def test_library_report_adds_molar_mass(self):
        entries = molecules.load_all(molecules.DEFAULT_FILES)
        rows = {row['id']: row for row in molecules.report(entries)}
        self.assertEqual(rows['water']['mass'], 18.015)
        self.assertEqual(rows['benzene']['mass'], 78.114)
        self.assertEqual(rows['ethanol']['mass'], 46.069)

    def test_farm_report_adds_molar_mass(self):
        rows = {row['id']: row for row in farm.report(farm.load(farm.DEFAULT_FILE))}
        self.assertEqual(rows['aspirin']['mass'], 180.159)
        self.assertEqual(rows['metformin']['mass'], 129.167)

    def test_coulomb_radius_matches_the_measured_ionization_energy(self):
        self.assertAlmostEqual(composition.COULOMB_EV_PM, 1439.9645478487878)
        hydrogen = composition.coulomb_radius_pm(1, 13.598)
        self.assertAlmostEqual(hydrogen, 105.895, places=3)
        self.assertAlmostEqual(
            composition.coulomb_potential_ev(1, hydrogen), -13.598, places=3
        )
        self.assertAlmostEqual(composition.coulomb_radius_pm(6, 11.261), 767.231, places=3)
        self.assertIsNone(composition.coulomb_radius_pm(118, None))
        self.assertIsNone(composition.coulomb_radius_pm(118, 0))
        with self.assertRaises(composition.CompositionError):
            composition.coulomb_potential_ev(1, 0)

    def test_unknown_symbol_is_rejected(self):
        with self.assertRaises(composition.CompositionError):
            composition.resolve_element('Xx')
        with self.assertRaises(composition.CompositionError):
            composition.element_mass('Xx')


if __name__ == '__main__':
    unittest.main()
