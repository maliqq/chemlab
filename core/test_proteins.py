import unittest

import proteins
import proteins_page


class ProteinModelTest(unittest.TestCase):
    def test_hill_saturation(self):
        self.assertAlmostEqual(proteins.hill_saturation(26, 26, 2.8), 0.5, places=12)
        self.assertAlmostEqual(proteins.hill_saturation(0, 26, 2.8), 0.0, places=12)
        self.assertGreater(proteins.hill_saturation(60, 26, 2.8), 0.9)
        self.assertLess(proteins.hill_saturation(5, 26, 2.8), 0.1)
        with self.assertRaises(ValueError):
            proteins.hill_saturation(-1)

    def test_bohr_shift(self):
        self.assertAlmostEqual(proteins.bohr_p50(7.4), 26.0, places=12)
        self.assertGreater(proteins.bohr_p50(7.2), proteins.bohr_p50(7.4))
        self.assertGreater(proteins.bohr_p50(7.0), proteins.bohr_p50(7.2))
        with self.assertRaises(ValueError):
            proteins.bohr_p50(5.0)

    def test_oxygen_curve(self):
        curve = proteins.oxygen_curve(7.4, points=11)
        self.assertEqual(len(curve), 11)
        self.assertEqual(curve[0][1], 0.0)
        self.assertAlmostEqual(curve[-1][0], 100.0)
        self.assertAlmostEqual(curve[-1][1], proteins.hill_saturation(100, 26, 2.8))

    def test_curated_proteins(self):
        ids = [entry['id'] for entry in proteins.PROTEINS]
        self.assertEqual(len(ids), len(set(ids)))
        hemoglobin = proteins.protein('hemoglobin')
        self.assertEqual(hemoglobin['chains'], 4)
        self.assertEqual(hemoglobin['length'], 287)
        self.assertEqual(hemoglobin['cofactor'], '4 гема, Fe²⁺')
        self.assertEqual(proteins.protein('prion')['length'], 253)
        self.assertEqual(proteins.CHLOROPHYLL['metal'], 'Mg²⁺')

    def test_prion_dihedrals(self):
        regions = {entry['id']: entry for entry in proteins.PRION_DIHEDRALS}
        self.assertEqual(regions['alpha']['phi'], (-70, -45))
        self.assertEqual(regions['beta']['psi'], (110, 170))
        self.assertEqual(regions['alpha']['omega'], 180)
        self.assertIn('PrP^C', regions['alpha']['where_ru'])
        self.assertIn('PrP^Sc', regions['beta']['where_ru'])
        self.assertEqual(len(proteins.PRION_DIHEDRAL_POINTS), 6)

    def test_prion_states(self):
        states = {state['id']: state for state in proteins.PRION_STATES}
        self.assertFalse(states['cellular']['infectious'])
        self.assertTrue(states['scrapie']['infectious'])
        self.assertIn('β-слои', states['scrapie']['structure_ru'])
        codes = [row[0] for row in proteins.PRION_DISEASES]
        self.assertIn('CJD', codes)
        self.assertIn('BSE', codes)


class ProteinPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = proteins_page.render()

    def test_shell_and_content(self):
        self.assertIn('<title>Простые белки и прионы — chem/lab</title>', self.page)
        self.assertIn('https://chemlab.korgoo.kg/proteins/', self.page)
        self.assertIn('class="domain-nav"', self.page)
        self.assertIn('href="../proteins/"', self.page)
        self.assertIn('class="protein-table"', self.page)
        self.assertIn('Гемоглобин', self.page)
        self.assertIn('Fe²⁺', self.page)
        self.assertIn('Хлорофилл a', self.page)
        self.assertIn('Mg²⁺', self.page)
        self.assertIn('430 нм', self.page)
        self.assertIn('662 нм', self.page)
        self.assertIn('фотосистема II', self.page)
        self.assertIn('PrP^C', self.page)
        self.assertIn('PrP^Sc', self.page)
        self.assertIn('CJD', self.page)
        self.assertIn('Диэдры прионов', self.page)
        self.assertIn('Рамачандрана', self.page)
        self.assertIn('φ', self.page)
        self.assertIn('ψ', self.page)
        self.assertIn('ω', self.page)
        self.assertIn('PrP^C', self.page)
        self.assertIn('PrP^Sc', self.page)
        self.assertNotIn('%%', self.page)

    def test_interactive_hooks(self):
        for identifier in ('oxygen-chart', 'po2', 'ph', 'hb-out', 'mb-out', 'po2-marker', 'prion-figure'):
            self.assertIn(f'id="{identifier}"', self.page)
        self.assertIn('const DATA =', self.page)
        self.assertIn('hbP50', self.page)

    def test_enzyme_kinetics_panel(self):
        for identifier in ('enzyme-chart', 'enzyme', 'substrate', 'inhibitor', 'inhibit-mode', 'enzyme-out'):
            self.assertIn(f'id="{identifier}"', self.page)
        self.assertIn('const ENZYMES =', self.page)
        self.assertIn('const drawEnzyme =', self.page)
        self.assertIn('Michaelis–Menten', self.page)


if __name__ == '__main__':
    unittest.main()
