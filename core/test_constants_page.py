import copy
import unittest

import constants
import constants_page


class ConstantsPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = constants.load()
        cls.page = constants_page.render(cls.entries)

    def test_page_shell(self):
        self.assertTrue(self.page.startswith('<!doctype html>'))
        self.assertIn('<title>Константы и уравнения — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/constants/', self.page)
        self.assertIn('α = 1/137.036', self.page)
        self.assertIn('1/α = 137.035999', self.page)
        self.assertIn('G<sub>μν</sub>', self.page)
        self.assertIn('Λc²/3', self.page)
        for token in ('%%CARDS%%', '%%DERIVED%%', '%%INV_ALPHA%%', '%%COEFF%%', '%%RHO_C%%', '%%LAMBDA%%', '%%AGE%%'):
            self.assertNotIn(token, self.page)

    def test_derived_values_present(self):
        self.assertIn('2.076647e-43', self.page)
        self.assertIn('8.598814e-27', self.page)
        self.assertIn('1.105602e-52', self.page)
        self.assertIn('13.786', self.page)
        self.assertIn('1/α', self.page)
        self.assertIn('Планковская длина', self.page)
        self.assertIn('Планковское время', self.page)
        self.assertIn('l<sub>P</sub>', self.page)
        self.assertIn('t<sub>P</sub>', self.page)
        self.assertIn('Размерности', self.page)
        self.assertIn('[L]', self.page)
        self.assertIn('M⁻¹ L³ T⁻²', self.page)
        self.assertIn('безразмерная', self.page)

    def test_links(self):
        self.assertIn('href="../qcd/"', self.page)
        self.assertIn('href="../cosmology/"', self.page)
        self.assertIn('href="../particles/"', self.page)

    def test_names_are_escaped(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['name_ru'] = '<script>alert(1)</script>'
        page = constants_page.render(broken)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page)
        self.assertNotIn('<script>alert(1)</script>', page)


if __name__ == '__main__':
    unittest.main()
