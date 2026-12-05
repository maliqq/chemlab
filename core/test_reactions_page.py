import copy
import unittest

import reactions
import reactions_page


class ReactionPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = reactions.load()
        cls.page = reactions_page.render(cls.entries)

    def test_page_shell_and_cards(self):
        self.assertTrue(self.page.startswith('<!doctype html>'))
        self.assertIn('<title>Реакции — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/reactions/', self.page)
        self.assertEqual(self.page.count('class="reaction"'), 13)
        self.assertEqual(self.page.count('data-kind="exothermic"'), 11)
        self.assertEqual(self.page.count('data-kind="endothermic"'), 2)
        self.assertEqual(self.page.count('data-catalyst="1"'), 9)
        for token in ('%%CARDS%%', '%%COUNT%%', '%%EXO%%', '%%ENDO%%', '%%CATALYZED%%'):
            self.assertNotIn(token, self.page)

    def test_stats_and_filters(self):
        self.assertIn('<dt>13</dt><dd>реакций</dd>', self.page)
        self.assertIn('<dt>11</dt><dd>экзотермических</dd>', self.page)
        self.assertIn('<dt>2</dt><dd>эндотермических</dd>', self.page)
        self.assertIn('<dt>9</dt><dd>с катализатором</dd>', self.page)
        self.assertIn('data-filter="exothermic"', self.page)
        self.assertIn('data-filter="endothermic"', self.page)
        self.assertIn('data-filter="catalyst"', self.page)
        self.assertIn("search.addEventListener('input'", self.page)

    def test_reaction_content(self):
        self.assertIn('Горение водорода', self.page)
        self.assertIn('Реакция Сабатье: метанирование CO2', self.page)
        self.assertIn('2H2 + O2 -&gt; 2H2O', self.page)
        self.assertIn('Катализатор: Pt', self.page)
        self.assertIn('-483 600 Дж', self.page)
        self.assertIn('2802', self.page)
        self.assertIn('хлорофилл', self.page)
        self.assertIn('Гидрирование этилена', self.page)
        self.assertIn('2H2O -&gt; 2H2 + O2', self.page)

    def test_search_payload_and_escaping(self):
        self.assertIn('data-search="', self.page)
        broken = copy.deepcopy(self.entries)
        broken[0]['note'] = '<script>alert(1)</script>'
        page = reactions_page.render(broken)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page)
        self.assertNotIn('<script>alert(1)</script>', page)

    def test_unbalanced_library_is_rejected(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['equation'] = 'hydrogen + oxygen -> water'
        with self.assertRaises(ValueError):
            reactions_page.render(broken)

    def test_kinetics_section(self):
        self.assertIn('id="kinetics-title"', self.page)
        self.assertIn('id="kin-reaction"', self.page)
        self.assertIn('id="kin-temp"', self.page)
        self.assertIn('id="kin-catalyst"', self.page)
        self.assertIn('id="kin-chart"', self.page)
        self.assertIn('id="kin-ratio"', self.page)
        self.assertEqual(self.page.count('<option value='), 61)
        self.assertIn('const KINETICS = [', self.page)
        self.assertIn('const drawKinetics', self.page)
        self.assertIn('GAS_R = 8.31446261815324', self.page)
        for token in ('%%KIN_OPTIONS%%', '%%KINETICS%%'):
            self.assertNotIn(token, self.page)

    def test_kinetics_payload_contains_activation_energies(self):
        self.assertIn('"id":"hydrogen_combustion"', self.page)
        self.assertIn('"activation_energy_kj":164', self.page)
        self.assertIn('"catalyzed_activation_energy_kj":70', self.page)
        self.assertIn('"orders":{"hydrogen":1.0,"oxygen":0.5}', self.page)

    def test_thermodynamics_section(self):
        self.assertIn('id="thermo-title"', self.page)
        self.assertIn('id="thermo-reaction"', self.page)
        self.assertIn('id="thermo-temp"', self.page)
        self.assertIn('id="thermo-chart"', self.page)
        self.assertIn('id="thermo-dg"', self.page)
        self.assertIn('id="thermo-k"', self.page)
        self.assertIn('id="thermo-temp-shift"', self.page)
        self.assertEqual(self.page.count('<option value='), 61)
        self.assertIn('const THERMO = [', self.page)
        self.assertIn('const drawThermo', self.page)
        for token in ('%%THERMO_OPTIONS%%', '%%THERMO%%'):
            self.assertNotIn(token, self.page)

    def test_thermodynamics_payload(self):
        self.assertIn('"entropy_j_k":-88.9', self.page)
        self.assertIn('"delta_n_gas":-1', self.page)

    def test_electrochemistry_section(self):
        self.assertIn('id="electro-title"', self.page)
        for control in ('cell-cathode', 'cell-anode', 'cell-q', 'faraday-charge', 'faraday-metal'):
            self.assertIn(f'id="{control}"', self.page)
        for readout in ('cell-e0', 'cell-e', 'cell-n', 'faraday-mass', 'faraday-moles'):
            self.assertIn(f'id="{readout}"', self.page)
        self.assertIn('class="potential-table"', self.page)
        self.assertIn('const POTENTIALS = [', self.page)
        self.assertIn('"id":"Cu2"', self.page)
        self.assertIn('>Zn<', self.page)


if __name__ == '__main__':
    unittest.main()
