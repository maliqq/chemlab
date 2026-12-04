import unittest

import semiconductors_page


class SemiconductorPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = semiconductors_page.render()

    def test_page_shell(self):
        self.assertIn('<title>p-n переход — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/semiconductors/', self.page)
        self.assertIn('name="description"', self.page)
        self.assertIn('../semiconductors/', self.page)
        self.assertNotIn('%%', self.page)

    def test_schematic(self):
        self.assertIn('role="img"', self.page)
        self.assertIn('clip-p-dep', self.page)
        self.assertIn('clip-n-dep', self.page)
        self.assertIn('class="hole"', self.page)
        self.assertIn('class="electron"', self.page)
        self.assertIn('class="acceptor"', self.page)
        self.assertIn('class="donor"', self.page)
        self.assertIn('обеднённая зона', self.page)

    def test_controls_and_readouts(self):
        for control in ('material-select', 'na', 'nd', 'temp', 'bias'):
            self.assertIn(f'id="{control}"', self.page)
        for readout in ('vbi', 'barrier', 'width', 'cap', 'field', 'current'):
            self.assertIn(f'id="{readout}"', self.page)

    def test_equations(self):
        self.assertIn('V_bi = (kT/q)·ln(N_A·N_D / n_i²)', self.page)
        self.assertIn('W = √(2ε(V_bi−V)/q · (1/N_A + 1/N_D))', self.page)
        self.assertIn('C_j/A = ε / W', self.page)
        self.assertIn('I = I_s·(e^{qV/kT} − 1)', self.page)

    def test_materials_are_embedded(self):
        self.assertIn('"id":"si"', self.page)
        self.assertIn('"id":"gaas"', self.page)
        self.assertIn('Кремний', self.page)
        self.assertIn('Арсенид галлия', self.page)


if __name__ == '__main__':
    unittest.main()
