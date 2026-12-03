import unittest

import maxwell_page


class MaxwellPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = maxwell_page.render()

    def test_page_shell_and_equations(self):
        self.assertIn('<title>Уравнения Максвелла — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/maxwell/', self.page)
        self.assertIn('∇·E = ρ/ε₀', self.page)
        self.assertIn('∇·B = 0', self.page)
        self.assertIn('∇×E = −∂B/∂t', self.page)
        self.assertIn('μ₀ε₀ ∂E/∂t', self.page)
        self.assertIn('c = 1/√(μ₀ε₀)', self.page)
        self.assertIn('class="wave"', self.page)
        self.assertNotIn('%%', self.page)

    def test_computed_speed(self):
        self.assertIn('299792458', self.page)
        self.assertIn('299792458.00', self.page)
        self.assertIn('ε₀', self.page)
        self.assertIn('μ₀', self.page)


if __name__ == '__main__':
    unittest.main()
