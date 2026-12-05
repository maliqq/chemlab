import math
import unittest

import accumulators as acc


class AccumulatorTest(unittest.TestCase):
    def test_neumaier_beats_naive(self):
        values = [1e16] + [1.0] * 144 + [-1e16]
        naive = acc.naive_sum(values)
        compensated = acc.neumaier_sum(values)
        self.assertEqual(naive, 0.0)
        self.assertAlmostEqual(compensated, 144.0, delta=1e-9)
        self.assertLess(abs(compensated - 144.0), abs(naive - 144.0))

    def test_kahan_can_lose_the_correction(self):
        values = [1.0, 1e16, 1.0, -1e16, 3.0]
        self.assertAlmostEqual(acc.neumaier_sum(values), 5.0, delta=1e-9)
        self.assertLess(acc.kahan_sum(values), acc.neumaier_sum(values))

    def test_uniform_weights_and_impulse(self):
        weights = acc.uniform_weights(8)
        self.assertEqual(len(weights), 8)
        self.assertAlmostEqual(sum(weights), 1.0, places=15)
        self.assertAlmostEqual(acc.impulse(weights, [1.0] * 8), 1.0, places=15)
        with self.assertRaises(acc.AccumulatorError):
            acc.uniform_weights(0)
        with self.assertRaises(acc.AccumulatorError):
            acc.impulse([1.0], [1.0, 2.0])

    def test_smoothing_preserves_weighted_total(self):
        deltas = [1.0, 20.0, -3.0, 12.0, -15.0, 2.5, 0.0, 7.0]
        weights = [0.05, 0.1, 0.15, 0.2, 0.2, 0.1, 0.1, 0.1]
        smoothed, debt = acc.smooth_outliers(deltas, weights, delta_max=3.0)
        self.assertEqual(len(smoothed), len(deltas))
        self.assertLess(abs(acc.preserved_total(deltas, weights, smoothed, debt)), 1e-12)
        previous = 0.0
        for value, weight in zip(smoothed, weights):
            self.assertLessEqual(abs(value - previous), 3.0 * weight + 1e-12)
            previous = value

    def test_validation(self):
        with self.assertRaises(acc.AccumulatorError):
            acc.smooth_outliers([1.0], [1.0], 0.0)
        with self.assertRaises(acc.AccumulatorError):
            acc.smooth_outliers([1.0], [1.0, 2.0], 1.0)
        with self.assertRaises(acc.AccumulatorError):
            acc.smooth_outliers([1.0], [-1.0], 1.0)
        with self.assertRaises(acc.AccumulatorError):
            acc.clamp(1.0, 2.0, 1.0)


if __name__ == '__main__':
    unittest.main()
