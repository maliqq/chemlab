import math
import unittest

import neutrinos
import neutrinos_page


class NeutrinoTest(unittest.TestCase):
    def test_pmns_matrix_is_unitary_in_magnitude(self):
        matrix = neutrinos.pmns_matrix()
        for row in matrix:
            self.assertAlmostEqual(sum(abs(value) ** 2 for value in row), 1, places=10)
        for column in range(3):
            self.assertAlmostEqual(
                sum(abs(matrix[row][column]) ** 2 for row in range(3)), 1, places=10
            )

    def test_oscillation_probability(self):
        m = neutrinos.MIXING
        self.assertAlmostEqual(
            neutrinos.oscillation_probability(m['dm31_eV2'], m['theta23_deg'], 0, 1),
            0,
            places=10,
        )
        phase = math.pi / 2
        l = phase / (1.267 * m['dm31_eV2'])
        probability = neutrinos.oscillation_probability(
            m['dm31_eV2'], m['theta23_deg'], l, 1
        )
        self.assertAlmostEqual(
            probability, math.sin(2 * math.radians(m['theta23_deg'])) ** 2, places=10
        )
        with self.assertRaises(ValueError):
            neutrinos.oscillation_probability(m['dm31_eV2'], m['theta23_deg'], -1, 1)


class NeutrinoPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = neutrinos_page.render()

    def test_page(self):
        self.assertIn('<title>Нейтринные осцилляции — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/neutrinos/', self.page)
        self.assertEqual(self.page.count('class="matrix-row"'), 3)
        self.assertIn('P(νμ → ντ)', self.page)
        self.assertIn('id="osc-chart"', self.page)
        self.assertIn('id="L"', self.page)
        self.assertIn('id="E"', self.page)
        self.assertIn('id="P"', self.page)
        self.assertNotIn('%%', self.page)


if __name__ == '__main__':
    unittest.main()
