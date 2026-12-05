import copy
import unittest

import particles
import particles_page


class ParticlePageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.particles = particles.load_particles()
        cls.exchanges = particles.load_exchanges()
        cls.page = particles_page.render(cls.particles, cls.exchanges)

    def test_page_shell_and_counts(self):
        self.assertTrue(self.page.startswith('<!doctype html>'))
        self.assertIn('<title>Частицы и обмены — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/particles/', self.page)
        self.assertEqual(self.page.count('class="particle"'), 45)
        self.assertEqual(self.page.count('class="exchange"'), 8)
        self.assertEqual(self.page.count('class="feynman"'), 8)
        self.assertEqual(self.page.count('class="dsl"'), 8)
        self.assertIn('<dt>45</dt><dd>частиц</dd>', self.page)
        self.assertIn('<dt>8</dt><dd>обменов</dd>', self.page)
        for token in ('%%PARTICLES%%', '%%EXCHANGES%%', '%%PARTICLE_COUNT%%', '%%EXCHANGE_COUNT%%'):
            self.assertNotIn(token, self.page)

    def test_meson_and_flavour_sections(self):
        self.assertIn('id="particle-pion_plus"', self.page)
        self.assertIn('id="particle-omega_minus"', self.page)
        self.assertIn('Мезоны', self.page)
        self.assertIn('class="ckm-table"', self.page)
        self.assertIn('CKM-матрица и Хиггс', self.page)
        self.assertIn('class="card"', self.page)
        self.assertNotIn('%%CKM_TABLE%%', self.page)

    def test_particle_cards_show_data(self):
        self.assertIn('Верхний кварк', self.page)
        self.assertIn('+2/3 e', self.page)
        self.assertIn('172.57 ГэВ', self.page)
        self.assertIn('Бозон Хиггса', self.page)
        self.assertIn('X(3872)', self.page)
        self.assertIn('тетракварк', self.page)
        self.assertIn('глюбол', self.page)
        self.assertIn('composite uud baryon', self.page.lower())
        self.assertIn('электромагнитное', self.page)
        self.assertIn('сильное', self.page)
        self.assertIn('слабое', self.page)

    def test_exchange_cards_show_processes(self):
        self.assertIn('Отталкивание электронов', self.page)
        self.assertIn('e⁻ e⁻ → e⁻ e⁻', self.page)
        self.assertIn('Аннигиляция электрона и позитрона', self.page)
        self.assertIn('Бета-распад', self.page)
        self.assertIn('Комптоновское рассеяние', self.page)
        self.assertIn('Излучение глюона кварком', self.page)
        self.assertIn('Распад бозона Хиггса в b-пару', self.page)
        self.assertIn('t-channel e⁻ e⁻ -&gt; e⁻ e⁻ | γ', self.page)
        self.assertIn('href="exchanges.dsl"', self.page)
        self.assertIn('id="particle-x_3872"', self.page)
        self.assertIn('W⁻', self.page)

    def test_notes_are_escaped(self):
        broken = copy.deepcopy(self.particles)
        broken[0]['note'] = '<script>alert(1)</script>'
        page = particles_page.render(broken, self.exchanges)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page)
        self.assertNotIn('<script>alert(1)</script>', page)

    def test_invalid_data_is_rejected(self):
        broken = copy.deepcopy(self.particles)
        broken[0]['charge'] = 'nope'
        with self.assertRaises(ValueError):
            particles_page.render(broken, self.exchanges)


if __name__ == '__main__':
    unittest.main()
