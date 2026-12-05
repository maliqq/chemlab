import unittest

import pharma
import pharma_page


class PharmaModelTest(unittest.TestCase):
    def test_ionization(self):
        self.assertAlmostEqual(pharma.fraction_ionized(3.5, 3.5, 'acid'), 0.5)
        self.assertGreater(pharma.fraction_ionized(7.4, 12.4, 'base'), 0.9999)
        self.assertLess(pharma.fraction_ionized(1.5, 3.5, 'acid'), 0.05)
        self.assertGreater(pharma.fraction_ionized(7.4, 3.5, 'acid'), 0.99)
        with self.assertRaises(ValueError):
            pharma.fraction_ionized(15, 3.5, 'acid')
        self.assertEqual(pharma.fraction_ionized(7, 3.5, 'neutral'), 0.0)
        with self.assertRaises(ValueError):
            pharma.fraction_ionized(7, 3.5, 'unknown')

    def test_hill_response(self):
        self.assertAlmostEqual(pharma.hill_response(1, 1, 1.5), 0.5)
        self.assertLess(pharma.hill_response(0.01, 1, 1.5), 0.01)
        self.assertGreater(pharma.hill_response(100, 1, 1.5), 0.99)
        self.assertAlmostEqual(pharma.hill_response(2, 2, 1, emax=2), 1.0)
        with self.assertRaises(ValueError):
            pharma.hill_response(-1, 1, 1)

    def test_curve_and_partition(self):
        curve = pharma.dose_curve(points=21)
        self.assertEqual(len(curve), 21)
        self.assertAlmostEqual(curve[-1][1], pharma.hill_response(1000, 1, 1.5))
        aspirin = pharma.drug('aspirin')
        values = pharma.partition(aspirin)
        self.assertAlmostEqual(values['stomach'], pharma.fraction_ionized(1.5, 3.5, 'acid'))
        self.assertAlmostEqual(values['blood'], pharma.fraction_ionized(7.4, 3.5, 'acid'))
        with self.assertRaises(KeyError):
            pharma.drug('missing')

    def test_chirality_data(self):
        self.assertEqual(len(pharma.DRUGS), 17)
        self.assertEqual(len(pharma.CHIRAL_DRUGS), 3)
        self.assertIn('Ibuprofen', [entry['name'] for entry in pharma.CHIRAL_DRUGS])
        self.assertEqual(len([entry for entry in pharma.DRUGS if entry['kind'] == 'neutral']), 2)


class PharmaPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = pharma_page.render()

    def test_page(self):
        self.assertIn('<title>Фарма: pKa, эффект и хиральность — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/pharma/', self.page)
        self.assertIn('class="domain-nav"', self.page)
        self.assertIn('href="../pharma/"', self.page)
        self.assertIn('id="drug"', self.page)
        self.assertIn('id="ph"', self.page)
        self.assertIn('id="dose-chart"', self.page)
        self.assertIn('id="dose-curve"', self.page)
        self.assertIn('id="mirror-svg"', self.page)
        self.assertEqual(self.page.count('<option'), 29)
        self.assertIn('Henderson–Hasselbalch', self.page)
        self.assertIn('Дофамин', self.page)
        self.assertIn('Пенициллин G', self.page)
        self.assertIn('Морфин', self.page)
        self.assertIn('R / S', self.page)
        self.assertNotIn('%%', self.page)

    def test_solution_calculators(self):
        for control in ('sol-kind', 'sol-conc', 'buf-ratio', 'salt'):
            self.assertIn(f'id="{control}"', self.page)
        for readout in ('sol-ph', 'sol-poh', 'buf-ph', 'salt-ksp', 'salt-s'):
            self.assertIn(f'id="{readout}"', self.page)
        self.assertIn('const SOLUTIONS =', self.page)
        self.assertIn('const updateSolutions =', self.page)
        self.assertIn('"pka":4.76', self.page)
        self.assertIn('"formula":"Mg(OH)2"', self.page)


if __name__ == '__main__':
    unittest.main()
