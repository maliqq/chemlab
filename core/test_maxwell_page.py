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

    def test_applications_calculators(self):
        for identifier in ('rlc-r', 'rlc-l', 'rlc-c', 'rlc-f', 'rlc-z', 'rlc-f0', 'opt-n1', 'opt-n2', 'opt-a', 'opt-a2', 'opt-brew', 'opt-malus'):
            self.assertIn(f'id="{identifier}"', self.page)
        self.assertIn('const updateRlc', self.page)
        self.assertIn('const updateOptics', self.page)
        self.assertIn('F = q(E + v × B)', self.page)
        self.assertIn('ε = −N ΔΦ/Δt', self.page)

    def test_computed_speed(self):
        self.assertIn('299792458', self.page)
        self.assertIn('299792458.00', self.page)
        self.assertIn('ε₀', self.page)
        self.assertIn('μ₀', self.page)


if __name__ == '__main__':
    unittest.main()
