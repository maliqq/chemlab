import unittest

import qcd
import qcd_page


class QCDTest(unittest.TestCase):
    def test_colour_and_gluon_content(self):
        self.assertEqual(len(qcd.COLORS), 3)
        self.assertEqual(len(qcd.GLUONS), 8)
        self.assertEqual(len(set(qcd.GLUONS)), 8)
        self.assertAlmostEqual(qcd.alpha_s_at(91.1876), 0.1179, places=6)

    def test_running_coupling(self):
        self.assertGreater(qcd.alpha_s_at(1), qcd.alpha_s_at(91.1876))
        self.assertGreater(qcd.alpha_s_at(91.1876), qcd.alpha_s_at(1000))
        curve = qcd.running_curve(points=10)
        self.assertEqual(len(curve), 10)
        self.assertEqual(curve[0][0], 1.0)
        self.assertAlmostEqual(curve[-1][0], 1000.0, places=6)
        with self.assertRaises(ValueError):
            qcd.alpha_s_at(0)

    def test_page(self):
        page = qcd_page.render()
        self.assertIn('<title>КХД — chem/lab</title>', page)
        self.assertIn('Октет глюонов', page)
        self.assertIn('G<sup>a</sup>', page)
        self.assertIn('class="chart"', page)
        self.assertEqual(page.count('class="diagram"'), 3)
        self.assertIn('Конфайнмент', page)
        self.assertIn('0.9 ГэВ/фм', page)
        self.assertIn('V(r) = −4α', page)
        self.assertIn('class="conf-figure"', page)
        self.assertIn('class="color"', page)
        self.assertNotIn('%%', page)
        self.assertIn('0.1179', page.replace('<', ' <'))


if __name__ == '__main__':
    unittest.main()
