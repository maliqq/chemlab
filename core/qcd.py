"""Small QCD reference layer: colour, the gluon octet and one-loop running."""

from __future__ import annotations

import math

try:
    from . import constants
except ImportError:
    import constants

COLORS = [
    {'id': 'red', 'label': 'r', 'name': 'красный', 'anti': 'r̄', 'hex': '#ff5a5f'},
    {'id': 'green', 'label': 'g', 'name': 'зелёный', 'anti': 'ḡ', 'hex': '#7fae9b'},
    {'id': 'blue', 'label': 'b', 'name': 'синий', 'anti': 'b̄', 'hex': '#1f4fff'},
]
GLUONS = [
    'r b̄', 'r ḡ', 'g b̄', 'g r̄', 'b r̄', 'b ḡ',
    '(r r̄ − g ḡ)/√2', '(r r̄ + g ḡ − 2 b b̄)/√6',
]
N_FLAVOURS = 5
BETA0 = 11 - 2 * N_FLAVOURS / 3


def alpha_s_at(q_gev: float) -> float:
    if q_gev <= 0:
        raise ValueError('energy scale must be positive')
    values = constants.index()
    alpha_mz = constants.value(values, 'alpha_s_mz')
    mz = constants.value(values, 'm_z_gev')
    if q_gev == mz:
        return alpha_mz
    denominator = 1 + alpha_mz * BETA0 / (2 * math.pi) * math.log(q_gev / mz)
    if denominator <= 0:
        raise ValueError('scale is outside the one-loop perturbative regime')
    return alpha_mz / denominator


def running_curve(start: float = 1.0, stop: float = 1000.0, points: int = 80) -> list[tuple[float, float]]:
    if start <= 0 or stop <= start or points < 2:
        raise ValueError('invalid running-coupling range')
    ratio = (stop / start) ** (1 / (points - 1))
    curve = []
    q = start
    for _ in range(points):
        curve.append((q, alpha_s_at(q)))
        q *= ratio
    return curve


def lambda_qcd_mev() -> float:
    return constants.value(constants.index(), 'lambda_qcd_mev')
