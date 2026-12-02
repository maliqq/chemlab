import copy
import unittest

import particles
import standard_model_page


class StandardModelPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = particles.load_particles()
        cls.page = standard_model_page.render(cls.entries)

    def test_page_shell_and_table(self):
        self.assertTrue(self.page.startswith('<!doctype html>'))
        self.assertIn('<title>Стандартная модель — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/standard-model/', self.page)
        self.assertEqual(self.page.count('class="tile"'), 16)
        self.assertEqual(self.page.count('class="higgs"'), 1)
        self.assertIn('17', self.page)
        self.assertIn('Калибровочные бозоны', self.page)
        self.assertIn('href="../particles/#particle-up"', self.page)
        self.assertIn('href="../particles/#particle-higgs"', self.page)

    def test_generations_and_higgs(self):
        for name in (
            'Верхний кварк',
            'Очарованный кварк',
            'Истинный кварк',
            'Нижний кварк',
            'Странный кварк',
            'Прелестный кварк',
            'Электрон',
            'Мюон',
            'Тау-лептон',
            'Электронное нейтрино',
            'Мюонное нейтрино',
            'Тау-нейтрино',
            'Бозон Хиггса',
        ):
            self.assertIn(name, self.page)
        self.assertIn('W±', self.page)
        self.assertIn('125.25 ГэВ', self.page)
        self.assertIn('спин 0', self.page)

    def test_particle_values(self):
        self.assertIn('172.57 ГэВ', self.page)
        self.assertIn('+2/3 e', self.page)
        self.assertIn('-1/3 e', self.page)
        self.assertIn('80.38 ГэВ', self.page)
        self.assertIn('17', self.page)

    def test_links_to_catalog(self):
        self.assertIn('href="../particles/"', self.page)
        self.assertIn('Каталог частиц и Feynman-диаграммы', self.page)

    def test_names_are_escaped(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['name_ru'] = '<script>alert(1)</script>'
        page = standard_model_page.render(broken)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page)
        self.assertNotIn('<script>alert(1)</script>', page)

    def test_invalid_particle_data_is_rejected(self):
        broken = copy.deepcopy(self.entries)
        broken[0]['charge'] = 'nope'
        with self.assertRaises(ValueError):
            standard_model_page.render(broken)


if __name__ == '__main__':
    unittest.main()
