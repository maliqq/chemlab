"""Compensated sums, impulse accumulators and outlier smoothing.

The smoothing recurrence is the one from ``core/math.md`` §8:

    y_k = w_k * delta_k
    yt_k = yt_{k-1} + clamp(y_k + R_{k-1} - yt_{k-1}, -delta_max*w_k, +delta_max*w_k)
    R_k = y_k + R_{k-1} - yt_k

With ``R_0 = 0`` it telescopes: ``sum(yt) + R_N = sum(y)``.

    python3 core/accumulators.py
"""

from __future__ import annotations

import argparse


class AccumulatorError(ValueError):
    """Invalid accumulator parameters."""


def naive_sum(values) -> float:
    total = 0.0
    for value in values:
        total += value
    return total


def neumaier_sum(values) -> float:
    """Compensated sum; returns ``S + c`` as described in math.md §8."""
    total = 0.0
    compensation = 0.0
    for value in values:
        updated = total + value
        if abs(total) >= abs(value):
            compensation += (total - updated) + value
        else:
            compensation += (value - updated) + total
        total = updated
    return total + compensation


def kahan_sum(values) -> float:
    total = 0.0
    compensation = 0.0
    for value in values:
        updated = total + value
        compensation += (total - updated) + value
        total = updated
    return total


def clamp(value: float, low: float, high: float) -> float:
    if low > high:
        raise AccumulatorError('clamp bounds are inverted')
    return max(low, min(high, value))


def uniform_weights(count: int) -> list[float]:
    """Topological weights for a uniform subtree: each is ``1/|T|``."""
    if count <= 0:
        raise AccumulatorError('count must be positive')
    weight = 1.0 / count
    return [weight] * count


def impulse(weights, deltas) -> float:
    if len(weights) != len(deltas):
        raise AccumulatorError('weights and deltas must have equal length')
    return neumaier_sum(weight * delta for weight, delta in zip(weights, deltas))


def smooth_outliers(deltas, weights, delta_max: float):
    """Return ``(smoothed, debt)`` preserving the weighted total.

    ``smoothed[i]`` approximates ``weights[i] * deltas[i]``; ``debt`` is the
    final ``R_N``. ``sum(smoothed) + debt`` equals the raw weighted sum.
    """
    if len(deltas) != len(weights):
        raise AccumulatorError('deltas and weights must have equal length')
    if delta_max <= 0:
        raise AccumulatorError('delta_max must be positive')
    smoothed: list[float] = []
    debt = 0.0
    previous = 0.0
    for delta, weight in zip(deltas, weights):
        if weight < 0:
            raise AccumulatorError('weights must be non-negative')
        raw = weight * delta
        step_limit = delta_max * weight
        value = previous + clamp(raw + debt - previous, -step_limit, step_limit)
        debt = raw + debt - value
        smoothed.append(value)
        previous = value
    return smoothed, debt


def preserved_total(deltas, weights, smoothed, debt) -> float:
    """Residual of ``sum(smoothed) + debt - sum(weight*delta)``."""
    raw = neumaier_sum(weight * delta for weight, delta in zip(weights, deltas))
    return neumaier_sum(smoothed) + debt - raw


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    deltas = [1.0, 20.0, 1.0, -15.0, 2.0]
    weights = uniform_weights(len(deltas))
    smoothed, debt = smooth_outliers(deltas, weights, delta_max=3.0)
    print('raw weighted sum:', impulse(weights, deltas))
    print('smoothed + debt:', neumaier_sum(smoothed) + debt)
    print('residual:', preserved_total(deltas, weights, smoothed, debt))


if __name__ == '__main__':
    main()
