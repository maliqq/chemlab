import unittest

import bio_pages


class BioPagesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = bio_pages.render_all()

    def test_all_pages_have_titles_nav_and_canonicals(self):
        expected = {
            'peptides': ('https://chemlab.korgoo.kg/peptides/', 'Пептиды из'),
            'biopolymers': ('https://chemlab.korgoo.kg/biopolymers/', 'Биополимеры и'),
            'polysaccharides': ('https://chemlab.korgoo.kg/polysaccharides/', 'Полисахариды как'),
            'geometry': ('https://chemlab.korgoo.kg/geometry/', 'Геометрия'),
        }
        for name, (canonical, heading) in expected.items():
            page = self.pages[name]
            self.assertIn(canonical, page)
            self.assertIn(heading, page)
            self.assertIn('class="domain-nav"', page)
            self.assertIn('href="../peptides/"', page)
            self.assertNotIn('%%', page)

    def test_peptide_page(self):
        page = self.pages['peptides']
        self.assertIn('MKWVTF', page)
        self.assertIn('>6<', page)
        self.assertIn('Триплет', page)
        self.assertIn('Пептидные последовательности', page)

    def test_biopolymer_page(self):
        page = self.pages['biopolymers']
        self.assertIn('dna_hairpin', page)
        self.assertIn('(((...)))', page)
        self.assertIn('dot-bracket', page)
        self.assertIn('Псевдоузел', page)

    def test_polysaccharide_page(self):
        page = self.pages['polysaccharides']
        self.assertIn('C18H32O16', page)
        self.assertIn('C24H41N3O16', page)
        self.assertIn('alpha-1,4', page)
        self.assertIn('Граф (3 остатка)', page)

    def test_geometry_page(self):
        page = self.pages['geometry']
        self.assertIn('H1–H2 104.5°', page)
        self.assertIn('H1–H2 109.5°', page)
        self.assertIn('Атом-центричная геометрия', page)


if __name__ == '__main__':
    unittest.main()
