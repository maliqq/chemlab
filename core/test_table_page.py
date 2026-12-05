import copy
import json
import re
import unittest

import elements as element_table
import table
import table_page


class PeriodicTablePageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = element_table.load()
        cls.page = table_page.render(cls.document)
        match = re.search(r'const ELEMENTS = (.*?);\n', cls.page, re.S)
        if match is None:
            raise AssertionError('the element payload is missing')
        cls.payload = json.loads(match.group(1))

    def test_document_shell(self):
        self.assertTrue(self.page.startswith('<!doctype html>'))
        self.assertIn('<html lang="ru">', self.page)
        self.assertIn(
            '<title>Периодическая таблица — chem/lab</title>', self.page
        )
        self.assertIn(
            '<a class="brand" href="../">chem<span>/lab</span></a>', self.page
        )
        self.assertIn('https://chemlab.korgoo.kg/table/', self.page)
        for token in ('%%TABLE%%', '%%LEGEND%%', '%%PAYLOAD%%'):
            self.assertNotIn(token, self.page)

    def test_every_element_is_a_button_in_its_grid_slot(self):
        self.assertEqual(self.page.count('class="cell element"'), 118)
        numbers = [int(number) for number in re.findall(r'data-number="(\d+)"', self.page)]
        self.assertEqual(sorted(numbers), list(range(1, 119)))
        self.assertEqual(len(set(numbers)), 118)
        self.assertIn('style="grid-column:2;grid-row:2;--cat:#1f4fff"', self.page)
        self.assertIn('style="grid-column:19;grid-row:2;--cat:#b6478c"', self.page)
        self.assertIn('style="grid-column:2;grid-row:8;--cat:#d34d40"', self.page)

    def test_group_and_period_signs(self):
        self.assertEqual(self.page.count('class="axis-label group-label"'), 18)
        self.assertEqual(self.page.count('class="axis-label period-label"'), 9)
        for group in range(1, 19):
            self.assertIn(f'title="Группа {group}"', self.page)
        for period in range(1, 8):
            self.assertIn(f'title="Период {period}"', self.page)
        self.assertIn('title="Период 6, лантаноиды">6*', self.page)
        self.assertIn('title="Период 7, актиноиды">7*', self.page)

    def test_f_block_placeholders(self):
        self.assertEqual(self.page.count('class="cell placeholder"'), 2)
        self.assertIn('data-group="lanthanide"', self.page)
        self.assertIn('data-group="actinide"', self.page)
        self.assertIn('aria-haspopup="dialog"', self.page)
        self.assertIn('>57-71<', self.page)
        self.assertIn('>89-103<', self.page)

    def test_group_dialog_lists_both_f_block_subgroups(self):
        self.assertIn('id="group-panel"', self.page)
        self.assertIn("querySelectorAll('.cell.placeholder')", self.page)
        self.assertIn('groupDialog.showModal()', self.page)
        self.assertIn("title: 'Лантаноиды'", self.page)
        self.assertIn("title: 'Актиноиды'", self.page)
        self.assertIn("range: '57–71'", self.page)
        self.assertIn("range: '89–103'", self.page)
        self.assertIn('group-item', self.page)
        self.assertIn('class="group-head"', self.page)

    def test_extended_element_properties_are_in_the_payload(self):
        iron = next(element for element in self.payload if element['number'] == 26)
        self.assertAlmostEqual(iron['atomicRadius'], 140.0)
        self.assertAlmostEqual(iron['covalentRadius'], 116.0)
        self.assertEqual(iron['oxidationStates'], [2, 3])
        self.assertGreaterEqual(len(iron['ionizationEnergies']), 3)
        self.assertTrue(iron['ionicRadii'])
        isotope = next(item for item in iron['isotopes'] if item['massNumber'] == 56)
        self.assertAlmostEqual(isotope['mass'], 55.934935537, delta=1e-6)
        self.assertLess(isotope['massDefect'], -0.5)

    def test_periodic_trend_chart_is_rendered(self):
        self.assertIn('id="trend-chart"', self.page)
        self.assertIn('id="trend-property"', self.page)
        self.assertIn('id="trend-axis"', self.page)
        self.assertIn('const trendSvg =', self.page)

    def test_russian_names_and_masses_are_visible(self):
        self.assertIn('title="Водород — Hydrogen"', self.page)
        self.assertIn('title="Оганесон — Oganesson"', self.page)
        self.assertIn('>12.011<', self.page)
        self.assertIn('>294<', self.page)

    def test_legend_covers_every_category(self):
        for category, color in table.CATEGORY_COLORS.items():
            label = table_page.CATEGORY_LABELS_RU[category]
            self.assertIn(f'-cat:{color}', self.page)
            self.assertIn(label, self.page)

    def test_payload_matches_the_source_table(self):
        self.assertEqual(len(self.payload), 118)
        by_symbol = {element['symbol']: element for element in self.payload}
        source_symbols = {element['symbol'] for element in self.document['elements']}
        self.assertEqual(set(by_symbol), source_symbols)
        hydrogen = by_symbol['H']
        self.assertEqual(hydrogen['nameRu'], 'Водород')
        self.assertEqual(hydrogen['mass'], 1.008)
        self.assertEqual(hydrogen['categoryRu'], 'неметаллы')
        self.assertEqual(hydrogen['color'], '#1f4fff')
        carbon = by_symbol['C']
        self.assertEqual(carbon['mass'], 12.011)
        self.assertEqual(carbon['configuration'], '[He] 2s2 2p2')
        self.assertEqual(carbon['ionization'], 11.261)
        self.assertEqual(carbon['shells'], [2, 4])
        self.assertEqual(carbon['referenceIsotope'], 12)
        self.assertEqual(len(carbon['isotopes']), 2)
        self.assertAlmostEqual(carbon['coulombRadiusPm'], 767.231, places=3)
        self.assertAlmostEqual(carbon['coulombConstantEvPm'], 1439.9645478487878)
        self.assertIsNone(by_symbol['Og']['coulombRadiusPm'])
        self.assertIsNone(by_symbol['Og']['ionization'])
        self.assertTrue(all(element['isotopes'] for element in self.payload))
        self.assertTrue(all(element['categoryRu'] for element in self.payload))

    def test_property_fields_are_all_present(self):
        fields = {
            'mass', 'density', 'melt', 'boil', 'electronegativity', 'ionization',
            'affinity', 'shells', 'configuration', 'phase', 'group', 'period',
            'block', 'protons', 'neutrons', 'electrons', 'isotopes',
        }
        for element in self.payload:
            self.assertTrue(fields <= set(element), element['symbol'])

    def test_names_are_escaped(self):
        broken = copy.deepcopy(self.document)
        broken['elements'][0]['name_ru'] = '<script>alert(1)</script>'
        page = table_page.render(broken)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page)
        match = re.search(r'const ELEMENTS = (.*?);\n', page, re.S)
        self.assertNotIn('</script', match.group(1))

    def test_invalid_table_is_rejected(self):
        broken = copy.deepcopy(self.document)
        broken['meta']['count'] = 117
        with self.assertRaises(ValueError):
            table_page.render(broken)

    def test_script_references_every_interactive_piece(self):
        self.assertIn("document.querySelectorAll('.cell.element')", self.page)
        self.assertIn("document.querySelector('#element-panel')", self.page)
        self.assertIn("document.querySelector('#panel-close')", self.page)
        self.assertIn('dialog.showModal()', self.page)

    def test_coulomb_well_is_rendered_in_the_panel(self):
        self.assertIn('Кулоновская яма', self.page)
        self.assertIn('const chartSvg = (element)', self.page)
        self.assertIn('element.coulombRadiusPm', self.page)
        self.assertIn('V(r) = −kZe²/r', self.page)
        self.assertIn('r_c =', self.page)


if __name__ == '__main__':
    unittest.main()
