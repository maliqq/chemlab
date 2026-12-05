import copy
import unittest

import molecule
import reactions


class ReactionLibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = reactions.load(reactions.DEFAULT_FILE)
        cls.by_id = {entry['id']: entry for entry in cls.entries}
        cls.rows = {row['id']: row for row in reactions.report(cls.entries)}

    def test_library_is_valid(self):
        self.assertGreaterEqual(len(self.entries), 13)
        self.assertEqual(reactions.validate(self.entries), [])
        self.assertEqual(len({entry['id'] for entry in self.entries}), len(self.entries))

    def test_equation_parser_reads_coefficients(self):
        parsed = reactions.parse_equation('2 hydrogen + oxygen -> 2 water')
        self.assertEqual(parsed['inputs'], [('hydrogen', 2), ('oxygen', 1)])
        self.assertEqual(parsed['outputs'], [('water', 2)])
        parsed = reactions.parse_equation('methane + 2 oxygen → carbon_dioxide + 2 water')
        self.assertEqual(parsed['inputs'], [('methane', 1), ('oxygen', 2)])
        self.assertEqual(parsed['outputs'], [('carbon_dioxide', 1), ('water', 2)])

    def test_every_reaction_is_atom_balanced(self):
        for row in self.rows.values():
            self.assertEqual(row['mass_in'], row['mass_out'], row['id'])
            self.assertGreater(row['mass_in'], 0)
            self.assertTrue(row['atom_counts'])

    def test_energy_is_joules_and_has_a_sign(self):
        hydrogen = self.rows['hydrogen_combustion']
        self.assertEqual(hydrogen['energy_j'], -483600)
        self.assertEqual(hydrogen['energy_kj'], -483.6)
        self.assertEqual(hydrogen['energy_kind'], 'exothermic')
        electrolysis = self.rows['water_electrolysis']
        self.assertEqual(electrolysis['energy_j'], 571600)
        self.assertEqual(electrolysis['energy_kind'], 'endothermic')
        photosynthesis = self.rows['photosynthesis']
        self.assertEqual(photosynthesis['energy_j'], 2802000)
        self.assertEqual(photosynthesis['energy_kind'], 'endothermic')

    def test_catalysts_are_reported(self):
        self.assertEqual(self.rows['hydrogen_combustion']['catalyst'], 'Pt')
        self.assertEqual(self.rows['ammonia_synthesis']['catalyst'], 'Fe')
        self.assertEqual(
            self.rows['hydrogen_peroxide_decomposition']['catalyst'], 'MnO2'
        )
        self.assertEqual(
            self.rows['sulfur_dioxide_oxidation']['catalyst'], 'V2O5'
        )
        self.assertEqual(self.rows['photosynthesis']['catalyst'], 'хлорофилл')
        self.assertEqual(self.rows['sabatier_methanation']['catalyst'], 'Ni')
        self.assertEqual(self.rows['sabatier_methanation']['energy_j'], -165000)
        self.assertIsNone(self.rows['neutralization']['catalyst'])

    def test_display_equation_is_derived_from_the_graphs(self):
        self.assertEqual(
            self.rows['hydrogen_combustion']['display_equation'],
            '2H2 + O2 -> 2H2O',
        )
        self.assertEqual(
            self.rows['neutralization']['display_equation'],
            'HCl + NaOH -> NaCl + H2O',
        )
        self.assertEqual(
            self.rows['ethanol_combustion']['display_equation'],
            'C2H6O + 3O2 -> 2CO2 + 3H2O',
        )

    def test_inputs_and_outputs_carry_molecule_data(self):
        row = self.rows['methane_combustion']
        self.assertEqual(row['inputs'][0]['molecule'], 'methane')
        self.assertEqual(row['inputs'][0]['coefficient'], 1)
        self.assertEqual(row['inputs'][1]['formula'], 'O2')
        self.assertEqual(row['outputs'][0]['formula'], 'CO2')
        self.assertEqual(row['outputs'][1]['coefficient'], 2)
        self.assertTrue(all('total_mass' in item for item in row['inputs']))

    def test_atom_counts_include_implicit_hydrogens(self):
        counts = reactions.atom_counts(molecule.parse('o'))
        self.assertEqual(counts['O'], 1)
        self.assertEqual(counts['H'], 2)

    def test_unbalanced_equation_is_reported(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['equation'] = 'hydrogen + oxygen -> water'
        self.assertTrue(reactions.validate(broken))

    def test_unknown_molecule_is_reported(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['equation'] = 'hydrogen + oxygen -> water + mystery'
        self.assertTrue(reactions.validate(broken))

    def test_malformed_equation_is_reported(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['equation'] = 'hydrogen oxygen -> water'
        self.assertTrue(reactions.validate(broken))
        with self.assertRaises(reactions.ReactionError):
            reactions.parse_equation('2 hydrogen + oxygen')

    def test_duplicate_id_and_missing_field_are_reported(self):
        broken = copy.deepcopy(self.entries)
        broken[1]['id'] = broken[0]['id']
        self.assertTrue(reactions.validate(broken))
        broken = copy.deepcopy(self.entries)
        del broken[0]['energy_j']
        self.assertTrue(reactions.validate(broken))

    def test_non_numeric_energy_and_empty_catalyst_are_reported(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['energy_j'] = 'a lot'
        self.assertTrue(reactions.validate(broken))
        broken = copy.deepcopy(self.entries)
        broken[0]['catalyst'] = ' '
        self.assertTrue(reactions.validate(broken))


class ReactionKineticsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = reactions.load()
        cls.by_id = {entry['id']: entry for entry in cls.entries}
        cls.hydrogen = cls.by_id['hydrogen_combustion']

    def test_arrhenius(self):
        self.assertAlmostEqual(
            reactions.arrhenius(1e13, 50_000, 300), 19696.844, delta=0.01
        )
        with self.assertRaises(reactions.ReactionError):
            reactions.arrhenius(1e13, -1, 300)
        with self.assertRaises(reactions.ReactionError):
            reactions.arrhenius(1e13, 1000, 0)

    def test_catalyst_lowers_activation_energy(self):
        cold = reactions.rate_constant(self.hydrogen, 300)
        hot = reactions.rate_constant(self.hydrogen, 300, catalyzed=True)
        self.assertGreater(hot, cold)
        self.assertAlmostEqual(reactions.activation_energy_j(self.hydrogen), 164_000)
        self.assertAlmostEqual(
            reactions.activation_energy_j(self.hydrogen, catalyzed=True), 70_000
        )

    def test_rate_law_uses_orders(self):
        k = reactions.rate_constant(self.hydrogen, 500)
        value = reactions.rate(
            self.hydrogen, {'hydrogen': 2.0, 'oxygen': 4.0}, 500
        )
        self.assertAlmostEqual(value, k * 2.0 * 4.0 ** 0.5)
        self.assertEqual(reactions.reaction_orders(self.hydrogen), {'hydrogen': 1.0, 'oxygen': 0.5})
        with self.assertRaises(reactions.ReactionError):
            reactions.rate(self.hydrogen, {'hydrogen': -1}, 500)

    def test_energy_profile(self):
        profile = reactions.energy_profile(self.hydrogen)
        self.assertEqual(profile['reactant_kj'], 0.0)
        self.assertEqual(profile['transition_kj'], 164.0)
        self.assertEqual(profile['product_kj'], -483.6)
        catalyzed = reactions.energy_profile(self.hydrogen, catalyzed=True)
        self.assertEqual(catalyzed['transition_kj'], 70.0)
        self.assertEqual(catalyzed['delta_h_kj'], -483.6)

    def test_report_exposes_kinetics(self):
        row = reactions.report([self.hydrogen])[0]
        self.assertEqual(row['activation_energy_kj'], 164)
        self.assertEqual(row['catalyzed_activation_energy_kj'], 70)
        self.assertEqual(row['orders'], {'hydrogen': 1.0, 'oxygen': 0.5})


class ReactionThermodynamicsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = reactions.load()
        cls.by_id = {entry['id']: entry for entry in cls.entries}

    def test_gibbs_and_equilibrium_constant(self):
        hydrogen = self.by_id['hydrogen_combustion']
        self.assertAlmostEqual(reactions.gibbs_j(hydrogen, 298), -457107.8, delta=0.2)
        self.assertGreater(reactions.equilibrium_constant(hydrogen, 298), 1e70)
        self.assertTrue(reactions.thermodynamics(hydrogen, 298)['spontaneous'])
        with self.assertRaises(reactions.ReactionError):
            reactions.gibbs_j(hydrogen, 0)

    def test_endothermic_reaction_flips_with_temperature(self):
        electrolysis = self.by_id['water_electrolysis']
        cold = reactions.gibbs_j(electrolysis, 298)
        hot = reactions.gibbs_j(electrolysis, 2000)
        self.assertGreater(cold, 0)
        self.assertLess(hot, 0)
        self.assertFalse(reactions.thermodynamics(electrolysis, 298)['spontaneous'])
        self.assertTrue(reactions.thermodynamics(electrolysis, 2000)['spontaneous'])

    def test_le_chatelier(self):
        hydrogen = reactions.le_chatelier(self.by_id['hydrogen_combustion'], 298)
        self.assertEqual(hydrogen['delta_n_gas'], -1)
        self.assertIn('влево', hydrogen['temperature'])
        self.assertIn('вправо', hydrogen['pressure'])
        methane = reactions.le_chatelier(self.by_id['methane_combustion'], 298)
        self.assertEqual(methane['delta_n_gas'], 0)
        self.assertIn('не сдвигает', methane['pressure'])

    def test_hess_law_matches_every_reaction(self):
        for entry in self.entries:
            report = reactions.hess_check(entry)
            self.assertTrue(report['consistent'], entry['id'])
            self.assertLessEqual(abs(report['difference_kj']), 2.0, entry['id'])

    def test_entropy_validation(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['entropy_j_k'] = 'hot'
        self.assertTrue(reactions.validate(broken))


if __name__ == '__main__':
    unittest.main()
