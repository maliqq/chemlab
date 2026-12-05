import math
import unittest

import scale_ladder as sl


class ScaleLadderTest(unittest.TestCase):
    def test_ladder_is_ordered(self):
        items = sl.ladder()
        self.assertEqual(len(items), 17)
        self.assertEqual(
            [item['meters'] for item in items],
            sorted(item['meters'] for item in items),
        )
        self.assertEqual(items[0]['id'], 'planck')
        self.assertEqual(items[-1]['id'], 'horizon')
        self.assertGreater(items[-1]['meters'], 4e26)

    def test_log_span(self):
        span = sl.span_orders(items_first(), items_last())
        self.assertAlmostEqual(span, math.log10(4.4e26 / 1.616255e-35), delta=1e-9)
        self.assertGreater(span, 60)
        with self.assertRaises(sl.ScaleError):
            sl.log10_scale({'meters': 0})

    def test_nearest_scale(self):
        self.assertEqual(sl.nearest_scale(10e-6)['id'], 'cell')
        self.assertEqual(sl.nearest_scale(1e-10)['id'], 'atom')
        self.assertEqual(sl.nearest_scale(1e22)['id'], 'local_group')
        with self.assertRaises(sl.ScaleError):
            sl.nearest_scale(0)

    def test_between(self):
        ids = [item['id'] for item in sl.between('atom', 'human')]
        self.assertIn('atom', ids)
        self.assertIn('cell', ids)
        self.assertIn('human', ids)
        self.assertNotIn('galaxy', ids)
        with self.assertRaises(sl.ScaleError):
            sl.between('missing', 'atom')


def items_first():
    return sl.ladder()[0]


def items_last():
    return sl.ladder()[-1]


if __name__ == '__main__':
    unittest.main()
