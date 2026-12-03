import copy
import unittest

import constants
import cosmology_page


class CosmologyPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = constants.load()
        cls.page = cosmology_page.render(cls.entries)

    def test_page_shell(self):
        self.assertTrue(self.page.startswith('<!doctype html>'))
        self.assertIn('<title>Космология — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/cosmology/', self.page)
        self.assertIn('8πG/c⁴', self.page)
        self.assertIn('Λc²/3', self.page)
        self.assertIn('id="calc"', self.page)
        self.assertIn('id="out-age"', self.page)
        self.assertIn('id="out-ok"', self.page)
        self.assertIn('id="history-chart"', self.page)
        self.assertIn('id="obs-chart"', self.page)
        self.assertIn('id="obs-z"', self.page)
        self.assertIn('id="obs-marker"', self.page)
        self.assertIn('Наблюдаемые от z', self.page)
        self.assertIn('dL', self.page)
        self.assertIn('dA', self.page)
        self.assertIn('drawHistory', self.page)
        self.assertIn('ok * a ** -2', self.page)
        self.assertIn('const DATA =', self.page)
        for token in ('%%DATA%%', '%%H0%%', '%%OM%%', '%%OL%%', '%%OR%%', '%%AGE%%', '%%C2%%', '%%COEFF%%', '%%RHO%%', '%%LAMBDA%%', '%%LAMBDAC2%%', '%%OBS_CHART%%', '%%OBS_TABLE%%', '%%OBS_JS%%'):
            self.assertNotIn(token, self.page)

    def test_values_and_budget(self):
        self.assertIn('67.66', self.page)
        self.assertIn('0.3111', self.page)
        self.assertIn('0.6889', self.page)
        self.assertIn('13.786', self.page)
        self.assertIn('Ω_Λ 68.89%', self.page)
        self.assertIn('Ω_m 31.11%', self.page)
        self.assertIn('Кривизна и судьба', self.page)
        self.assertIn('Big Crunch', self.page)
        self.assertIn('схлопнутая', self.page)
        self.assertIn('Ω_k = 0.000', self.page)
        self.assertIn('a(t) из уравнения Фридмана', self.page)

    def test_invalid_constants_rejected(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['value'] = 'fast'
        with self.assertRaises(ValueError):
            cosmology_page.render(broken)


if __name__ == '__main__':
    unittest.main()
