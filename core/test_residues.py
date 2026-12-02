import unittest

from molecule import MoleculeError, parse
from residues import DEFAULT_FILE, formula, load, validate
from peptides import build


class ResidueTest(unittest.TestCase):
    def setUp(self):
        self.entries = load(DEFAULT_FILE)

    def test_registry_is_complete(self):
        self.assertEqual(len(self.entries), 20)
        self.assertEqual(validate(self.entries), [])
        self.assertEqual(len({entry['code'] for entry in self.entries}), 20)

    def test_standard_formulas(self):
        expected = {
            'A': 'C3H7NO2', 'R': 'C6H14N4O2', 'N': 'C4H8N2O3', 'D': 'C4H7NO4',
            'C': 'C3H7NO2S', 'E': 'C5H9NO4', 'Q': 'C5H10N2O3', 'G': 'C2H5NO2',
            'H': 'C6H9N3O2', 'I': 'C6H13NO2', 'L': 'C6H13NO2', 'K': 'C6H14N2O2',
            'M': 'C5H11NO2S', 'F': 'C9H11NO2', 'P': 'C5H9NO2', 'S': 'C3H7NO3',
            'T': 'C4H9NO3', 'W': 'C11H12N2O2', 'Y': 'C9H11NO3', 'V': 'C5H11NO2',
        }
        by_code = {entry['code']: entry for entry in self.entries}
        for code, value in expected.items():
            self.assertEqual(formula(by_code[code]), value)

    def test_charged_side_chains(self):
        by_code = {entry['code']: entry for entry in self.entries}
        self.assertEqual(by_code['K']['charge_ph7'], 1)
        self.assertEqual(by_code['R']['charge_ph7'], 1)
        self.assertEqual(by_code['D']['charge_ph7'], -1)
        self.assertEqual(by_code['E']['charge_ph7'], -1)

    def test_peptide_water_loss_and_charge(self):
        ala_gly = build('AG', self.entries)
        self.assertEqual(ala_gly['formula'], 'C5H10N2O3')
        self.assertEqual(ala_gly['water_losses'], 1)
        self.assertEqual(ala_gly['bonds'], [[0, 1]])
        self.assertEqual(build('K', self.entries)['charge_ph7'], 1)
        self.assertEqual(build('DK', self.entries)['charge_ph7'], 0)
        self.assertEqual(build('KK', self.entries)['charge_ph7'], 2)

    def test_unknown_code_is_an_error(self):
        with self.assertRaises(ValueError):
            build('AZ', self.entries)


class TemplateTest(unittest.TestCase):
    def test_named_templates(self):
        self.assertEqual(parse('@benzene').formula(), 'C6H6')
        self.assertEqual(parse('@pyridine:2').formula(), 'C5H5N')
        self.assertEqual(parse('@cyclohexane').formula(), 'C6H12')
        self.assertEqual(parse('@furanose').formula(), 'C4H8O')
        self.assertEqual(parse('@amino_acid').formula(), 'C2H5NO2')
        self.assertEqual(parse('@proline').formula(), 'C5H9NO2')

    def test_template_chain(self):
        self.assertEqual(parse('c - @benzene').formula(), 'C7H8')

    def test_unknown_template_is_an_error(self):
        with self.assertRaises((KeyError, ValueError, MoleculeError)):
            parse('@unknown')


if __name__ == '__main__':
    unittest.main()
