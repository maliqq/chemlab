import unittest

from molecule import parse
from molecules import DEFAULT_FILES, load_all, report, validate


class MoleculeLibraryTest(unittest.TestCase):
    def setUp(self):
        self.entries = load_all(DEFAULT_FILES)

    def test_library_is_valid(self):
        self.assertGreaterEqual(len(self.entries), 96)
        self.assertEqual(validate(self.entries), [])
        self.assertEqual(len({entry['id'] for entry in self.entries}), len(self.entries))

    def test_formulas_are_defined_only_by_the_dsl(self):
        for entry in self.entries:
            self.assertNotIn('formula', entry)
            self.assertTrue(entry['syntax'])
            self.assertTrue(parse(entry['syntax']).formula())

    def test_water_and_halogens(self):
        by_id = {entry['id']: entry for entry in self.entries}
        expected = {
            'water': 'H2O',
            'hydrogen_peroxide': 'H2O2',
            'fluorine': 'F2',
            'chlorine': 'Cl2',
            'bromine': 'Br2',
            'iodine': 'I2',
            'nitrogen': 'N2',
        }
        for key, formula in expected.items():
            self.assertEqual(parse(by_id[key]['syntax']).formula(), formula)

    def test_ammonia_and_nitrogen_bond_orders(self):
        by_id = {entry['id']: entry for entry in self.entries}
        ammonia = parse(by_id['ammonia']['syntax'])
        nitrogen = parse(by_id['nitrogen']['syntax'])
        self.assertEqual(ammonia.formula(), 'NH3')
        self.assertEqual(nitrogen.formula(), 'N2')
        self.assertEqual(nitrogen.bonds[0].order, 3.0)

    def test_isomers_have_the_same_formula(self):
        by_id = {entry['id']: entry for entry in self.entries}
        ethanol = parse(by_id['ethanol']['syntax'])
        ether = parse(by_id['dimethyl_ether']['syntax'])
        self.assertEqual(ethanol.formula(), 'C2H6O')
        self.assertEqual(ether.formula(), 'C2H6O')
        self.assertNotEqual(
            [atom.element for atom in ethanol.atoms],
            [atom.element for atom in ether.atoms],
        )

    def test_benzene_and_aromatic_family(self):
        by_id = {entry['id']: entry for entry in self.entries}
        benzene = parse(by_id['benzene']['syntax'])
        phenol = parse(by_id['phenol']['syntax'])
        self.assertEqual(benzene.formula(), 'C6H6')
        self.assertEqual(phenol.formula(), 'C6H6O')
        self.assertEqual(len(benzene.rings), 1)
        self.assertTrue(all(atom.aromatic for atom in benzene.atoms))

    def test_alkalis_and_salts(self):
        by_id = {entry['id']: entry for entry in self.entries}
        expected = {
            'sodium_hydroxide': 'NaOH',
            'potassium_hydroxide': 'KOH',
            'calcium_hydroxide': 'Ca(OH)2',
            'aluminium_hydroxide': 'Al(OH)3',
            'sodium_chloride': 'NaCl',
            'calcium_chloride': 'CaCl2',
            'sodium_carbonate': 'Na2CO3',
            'calcium_carbonate': 'CaCO3',
            'sodium_bicarbonate': 'NaHCO3',
            'sodium_sulfate': 'Na2SO4',
            'copper_ii_sulfate': 'CuSO4',
            'potassium_nitrate': 'KNO3',
            'silver_nitrate': 'AgNO3',
            'ammonium_chloride': 'NH4Cl',
            'sodium_phosphate': 'Na3PO4',
        }
        for key, formula in expected.items():
            self.assertEqual(parse(by_id[key]['syntax']).formula(), formula)
        self.assertEqual(by_id['sodium_hydroxide']['category'], 'base')
        self.assertEqual(by_id['sodium_chloride']['category'], 'salt')

    def test_carbon_chains_and_branches(self):
        by_id = {entry['id']: entry for entry in self.entries}
        expected = {
            'pentane': 'C5H12',
            'decane': 'C10H22',
            'isobutane': 'C4H10',
            'isopentane': 'C5H12',
            'neopentane': 'C5H12',
            'cyclopropane': 'C3H6',
            'cyclopentane': 'C5H10',
            'but_1_ene': 'C4H8',
            'but_2_ene': 'C4H8',
            'butadiene': 'C4H6',
        }
        for key, formula in expected.items():
            self.assertEqual(parse(by_id[key]['syntax']).formula(), formula)

    def test_benzene_family(self):
        by_id = {entry['id']: entry for entry in self.entries}
        expected = {
            'benzoic_acid': 'C7H6O2',
            'benzaldehyde': 'C7H6O',
            'styrene': 'C8H8',
            'anisole': 'C7H8O',
        }
        for key, formula in expected.items():
            self.assertEqual(parse(by_id[key]['syntax']).formula(), formula)

    def test_explicit_ring_positions(self):
        by_id = {entry['id']: entry for entry in self.entries}
        expected = {
            'catechol': 'C6H6O2',
            'resorcinol': 'C6H6O2',
            'hydroquinone': 'C6H6O2',
            'para_dichlorobenzene': 'C6H4Cl2',
        }
        for key, formula in expected.items():
            molecule = parse(by_id[key]['syntax'])
            self.assertEqual(molecule.formula(), formula)
            self.assertEqual(len(molecule.rings), 1)
            self.assertEqual(molecule.rings[0]['size'], 6)
            self.assertTrue(all(atom.aromatic for atom in molecule.atoms if atom.element == 'C'))

    def test_fats_and_triglycerides(self):
        by_id = {entry['id']: entry for entry in self.entries}
        expected = {
            'glycerol': 'C3H8O3',
            'butyric_acid': 'C4H8O2',
            'palmitic_acid': 'C16H32O2',
            'stearic_acid': 'C18H36O2',
            'oleic_acid': 'C18H34O2',
            'triacetin': 'C9H14O6',
            'tributyrin': 'C15H26O6',
        }
        for key, formula in expected.items():
            self.assertEqual(parse(by_id[key]['syntax']).formula(), formula)

    def test_carbohydrates(self):
        by_id = {entry['id']: entry for entry in self.entries}
        expected = {
            'glyceraldehyde': 'C3H6O3',
            'ribose_open': 'C5H10O5',
            'glucose_open': 'C6H12O6',
            'fructose_open': 'C6H12O6',
        }
        for key, formula in expected.items():
            self.assertEqual(parse(by_id[key]['syntax']).formula(), formula)
        self.assertIn('ring form', by_id['glucose_open']['note'].lower())

    def test_report_derives_formula_from_dsl(self):
        rows = report(self.entries)
        self.assertGreaterEqual(len(rows), 96)
        self.assertTrue(all(row['formula'] == parse(row['syntax']).formula() for row in rows))


if __name__ == '__main__':
    unittest.main()
