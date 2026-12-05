import copy
import unittest

import elements as element_table
import molecule


class ElementTableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = element_table.load()
        cls.elements = cls.document['elements']
        cls.by_number = {element['number']: element for element in cls.elements}
        cls.by_symbol = {element['symbol']: element for element in cls.elements}
        cls.physics = cls.document['physics']

    def test_table_is_valid(self):
        self.assertEqual(element_table.validate(self.document), [])
        self.assertEqual(len(self.elements), 118)
        self.assertEqual(self.document['meta']['count'], 118)

    def test_numbers_and_symbols_are_unique_and_contiguous(self):
        self.assertEqual([element['number'] for element in self.elements], list(range(1, 119)))
        self.assertEqual(len(self.by_symbol), 118)
        self.assertEqual(len({element['number'] for element in self.elements}), 118)

    def test_every_element_has_the_documented_fields(self):
        for element in self.elements:
            for field in element_table.REQUIRED:
                self.assertIn(field, element)
                self.assertIsNotNone(element[field], f"{element['symbol']}: {field}")
            for field in element_table.OPTIONAL:
                self.assertIn(field, element)

    def test_physics_constants(self):
        self.assertAlmostEqual(self.physics['coulomb_constant'], 8.9875517923e9)
        self.assertAlmostEqual(self.physics['elementary_charge_c'], 1.602176634e-19)
        self.assertAlmostEqual(self.physics['bohr_radius_m'], 5.29177210903e-11)

    def test_shells_match_particles(self):
        for element in self.elements:
            self.assertEqual(sum(element['shells']), element['electrons'], element['symbol'])
            self.assertEqual(element['electrons'], element['protons'], element['symbol'])
            self.assertEqual(element['protons'], element['number'], element['symbol'])

    def test_exactly_one_reference_isotope_per_element(self):
        for element in self.elements:
            references = [iso for iso in element['isotopes'] if iso['reference']]
            self.assertEqual(len(references), 1, element['symbol'])
            self.assertEqual(references[0]['mass_number'], element['reference_isotope'])
            self.assertEqual(references[0]['neutrons'], element['neutrons'])
            for isotope in element['isotopes']:
                self.assertEqual(
                    isotope['mass_number'] - element['protons'],
                    isotope['neutrons'],
                    f"{element['symbol']}-{isotope['mass_number']}",
                )

    def test_grid_is_one_18_column_layout(self):
        occupied = set()
        for element in self.elements:
            position = (element['xpos'], element['ypos'])
            self.assertNotIn(position, occupied, element['symbol'])
            occupied.add(position)
            if element['category'] == 'lanthanide':
                self.assertEqual(element['ypos'], 9)
            elif element['category'] == 'actinide':
                self.assertEqual(element['ypos'], 10)
            else:
                self.assertEqual(element['ypos'], element['period'], element['symbol'])
            if element['block'] in {'s', 'p'}:
                self.assertEqual(element['group'], element['xpos'], element['symbol'])

    def test_symbols_match_the_molecule_parser(self):
        table_symbols = {symbol.lower() for symbol in self.by_symbol}
        self.assertEqual(table_symbols, molecule.ELEMENTS)

    def test_every_valence_symbol_is_in_the_table(self):
        self.assertTrue(set(molecule.VALENCE) <= set(self.by_symbol))

    def test_spot_checks(self):
        hydrogen = self.by_number[1]
        self.assertEqual(hydrogen['symbol'], 'H')
        self.assertEqual(hydrogen['shells'], [1])
        self.assertEqual(hydrogen['reference_isotope'], 1)

        carbon = self.by_number[6]
        self.assertEqual(carbon['symbol'], 'C')
        self.assertEqual(carbon['shells'], [2, 4])
        self.assertEqual(carbon['category'], 'nonmetal')

        iron = self.by_number[26]
        self.assertEqual(iron['symbol'], 'Fe')
        self.assertEqual(iron['block'], 'd')
        self.assertEqual(iron['period'], 4)
        self.assertEqual(iron['group'], 8)

        oganesson = self.by_number[118]
        self.assertEqual(oganesson['symbol'], 'Og')
        self.assertEqual(oganesson['period'], 7)
        self.assertEqual(oganesson['group'], 18)

    def test_report_derives_one_row_per_element(self):
        rows = element_table.report(self.document)
        self.assertEqual(len(rows), 118)
        self.assertEqual(rows[0]['symbol'], 'H')
        self.assertEqual(rows[-1]['symbol'], 'Og')
        for row in rows:
            self.assertEqual(row['isotopes'], len(self.by_number[row['number']]['isotopes']))

    def test_validation_catches_duplicate_symbol(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][1]['symbol'] = broken['elements'][0]['symbol']
        self.assertTrue(element_table.validate(broken))

    def test_validation_catches_missing_field(self):
        broken = copy.deepcopy(self.document)
        del broken['elements'][0]['atomic_mass']
        self.assertTrue(element_table.validate(broken))

    def test_validation_catches_wrong_shell_count(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][0]['shells'] = [2]
        self.assertTrue(element_table.validate(broken))

    def test_validation_catches_bad_abundance(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][0]['isotopes'][0]['abundance_percent'] = 50.0
        self.assertTrue(element_table.validate(broken))

    def test_validation_survives_malformed_shells(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][0]['shells'] = 5
        self.assertTrue(element_table.validate(broken))


class ElementPropertiesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = element_table.load()
        cls.by_symbol = {element['symbol']: element for element in cls.document['elements']}

    def test_iron_radii_ionization_and_oxidation(self):
        iron = self.by_symbol['Fe']
        self.assertAlmostEqual(iron['atomic_radius_pm'], 140.0)
        self.assertAlmostEqual(iron['covalent_radius_pm'], 116.0)
        self.assertEqual(iron['oxidation_states'], [2, 3])
        self.assertGreaterEqual(len(iron['ionization_energies_ev']), 3)
        self.assertAlmostEqual(iron['ionization_energies_ev'][1], 16.19921, delta=1e-4)
        self.assertTrue(iron['ionic_radii'])
        self.assertEqual(iron['ionic_radii'][0]['charge'], 2)

    def test_isotope_masses_and_mass_defect(self):
        hydrogen = self.by_symbol['H']
        protium = hydrogen['isotopes'][0]
        self.assertAlmostEqual(protium['mass_u'], 1.007825031898, delta=1e-9)
        self.assertLess(protium['mass_defect_u'], 0)
        iron56 = next(iso for iso in self.by_symbol['Fe']['isotopes'] if iso['mass_number'] == 56)
        self.assertAlmostEqual(iron56['mass_u'], 55.934935537, delta=1e-6)
        self.assertLess(iron56['mass_defect_u'], -0.5)
        for element in self.document['elements']:
            for isotope in element['isotopes']:
                self.assertIsNotNone(isotope.get('mass_u'), f"{element['symbol']}-{isotope['mass_number']}")

    def test_group_one_radius_trend(self):
        radii = [self.by_symbol[symbol]['atomic_radius_pm'] for symbol in ('Li', 'Na', 'K', 'Rb', 'Cs')]
        self.assertEqual(radii, sorted(radii))
        self.assertGreater(radii[-1], radii[0])

    def test_ionization_lists_are_sorted(self):
        for element in self.document['elements']:
            energies = element.get('ionization_energies_ev') or []
            self.assertEqual(energies, sorted(energies), element['symbol'])
            if energies and element['first_ionization_ev'] is not None:
                self.assertAlmostEqual(energies[0], element['first_ionization_ev'], delta=max(0.1, 0.05 * element['first_ionization_ev']))


if __name__ == '__main__':
    unittest.main()
