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

    def test_flavour_thresholds_and_two_loop(self):
        self.assertEqual(qcd.n_f_at(1.0), 3)
        self.assertEqual(qcd.n_f_at(2.0), 4)
        self.assertEqual(qcd.n_f_at(10.0), 5)
        self.assertEqual(qcd.n_f_at(200.0), 6)
        self.assertEqual(qcd.n_f_at(91.1876), 5)
        self.assertGreater(qcd.alpha_s_at(10.0), 0.16)
        self.assertLess(qcd.alpha_s_at(10.0), 0.19)
        self.assertGreater(qcd.alpha_s_at(1000.0), 0.08)
        self.assertLess(qcd.alpha_s_at(1000.0), 0.10)
        self.assertNotAlmostEqual(
            qcd.alpha_s_at(10.0, loops=2),
            qcd.alpha_s_at(10.0, loops=1),
            places=4,
        )
        with self.assertRaises(ValueError):
            qcd.n_f_at(0)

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
        self.assertIn('2-loop, n_f(Q)', page)
        self.assertIn('class="threshold"', page)
        self.assertIn('n_f(Q)', page)


if __name__ == '__main__':
    unittest.main()
