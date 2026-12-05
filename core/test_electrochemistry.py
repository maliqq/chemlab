import unittest

import electrochemistry as ec


class ElectrochemistryTest(unittest.TestCase):
    def test_standard_cell_emf(self):
        self.assertAlmostEqual(ec.cell_emf('Cu2', 'Zn'), 1.102, delta=0.001)
        self.assertAlmostEqual(ec.cell_emf('Ag', 'Zn'), 1.5614, delta=0.001)
        self.assertLess(ec.cell_emf('Zn', 'Cu2'), 0)
        with self.assertRaises(ec.ElectrochemistryError):
            ec.cell_emf('missing', 'Zn')

    def test_nernst(self):
        self.assertAlmostEqual(ec.cell_emf_nernst('Cu2', 'Zn', 1.0), 1.102, delta=0.001)
        self.assertAlmostEqual(ec.cell_emf_nernst('Cu2', 'Zn', 10.0), 1.072, delta=0.001)
        self.assertLess(
            ec.cell_emf_nernst('Cu2', 'Zn', 10.0, temperature_k=320),
            ec.cell_emf_nernst('Cu2', 'Zn', 10.0),
        )
        with self.assertRaises(ec.ElectrochemistryError):
            ec.nernst(1.0, 2, 0)

    def test_faraday_laws(self):
        self.assertAlmostEqual(ec.charge(1.0, 1), 96485.33212, delta=1e-5)
        self.assertAlmostEqual(ec.mass_from_charge(96485.33212, 107.8682, 1), 107.8682, delta=1e-6)
        self.assertAlmostEqual(
            ec.charge_from_mass(107.8682, 107.8682, 1), 96485.33212, delta=1e-5
        )
        with self.assertRaises(ec.ElectrochemistryError):
            ec.mass_from_charge(-1, 1, 1)

    def test_redox_balancing(self):
        zinc_silver = ec.balance_redox(ec.OXIDATION_HALVES['Zn_ox'], ec.REDUCTION_HALVES['Ag_red'])
        self.assertEqual(zinc_silver['electrons'], 2)
        self.assertEqual(zinc_silver['reactants'], {'Zn': 1, 'Ag+': 2})
        self.assertEqual(zinc_silver['products'], {'Zn2+': 1, 'Ag': 2})
        aluminium_copper = ec.balance_redox(ec.OXIDATION_HALVES['Al_ox'], ec.REDUCTION_HALVES['Cu_red'])
        self.assertEqual(aluminium_copper['electrons'], 6)
        self.assertEqual(aluminium_copper['oxidation_factor'], 2)
        self.assertEqual(aluminium_copper['reduction_factor'], 3)
        self.assertEqual(aluminium_copper['reactants'], {'Al': 2, 'Cu2+': 3})
        self.assertEqual(aluminium_copper['products'], {'Al3+': 2, 'Cu': 3})


if __name__ == '__main__':
    unittest.main()
