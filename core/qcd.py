"""Small QCD reference layer: colour, the gluon octet and running coupling.

The running coupling uses the two-loop QCD beta function with explicit flavour
thresholds at the charm, bottom and top masses. The thresholds are
approximate MS-bar masses; this is a teaching curve, not a global fit.

    python3 core/qcd.py
"""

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
# Approximate MS-bar masses in GeV; below the first threshold n_f = 3.
THRESHOLDS_GEV = ((1.27, 4), (4.18, 5), (172.5, 6))
N_FLAVOURS = 5
BETA0 = 11 - 2 * N_FLAVOURS / 3


def n_f_at(q_gev: float) -> int:
    if q_gev <= 0:
        raise ValueError('energy scale must be positive')
    if q_gev < THRESHOLDS_GEV[0][0]:
        return 3
    if q_gev < THRESHOLDS_GEV[1][0]:
        return 4
    if q_gev < THRESHOLDS_GEV[2][0]:
        return 5
    return 6


def beta_coefficients(n_f: int) -> tuple[float, float]:
    if n_f < 3 or n_f > 6:
        raise ValueError('n_f must be between 3 and 6')
    return 11 - 2 * n_f / 3, 102 - 38 * n_f / 3


def _alpha_mz() -> tuple[float, float]:
    values = constants.index()
    return (
        constants.value(values, 'alpha_s_mz'),
        constants.value(values, 'm_z_gev'),
    )


def _derivative(alpha: float, q_gev: float) -> float:
    beta0, beta1 = beta_coefficients(n_f_at(q_gev))
    return (
        -beta0 / (2 * math.pi) * alpha ** 2
        - beta1 / (8 * math.pi ** 2) * alpha ** 3
    )


def alpha_s_at(q_gev: float, loops: int = 2) -> float:
    """Alpha_s at Q, two-loop with thresholds by default."""
    if q_gev <= 0:
        raise ValueError('energy scale must be positive')
    alpha_mz, mz = _alpha_mz()
    if abs(q_gev - mz) < 1e-9:
        return alpha_mz
    if loops not in (1, 2):
        raise ValueError('loops must be 1 or 2')
    if loops == 1:
        beta0, _ = beta_coefficients(n_f_at(q_gev))
        denominator = 1 + alpha_mz * beta0 / (2 * math.pi) * math.log(q_gev / mz)
        if denominator <= 0:
            raise ValueError('scale is outside the one-loop perturbative regime')
        return alpha_mz / denominator

    # RK4 in ln(Q), with small steps so the n_f threshold is crossed cleanly.
    target = math.log(q_gev / mz)
    steps = max(1, int(abs(target) / 0.01))
    step = target / steps
    alpha = alpha_mz
    log_q = math.log(mz)
    for _ in range(steps):
        q0 = math.exp(log_q)
        k1 = _derivative(alpha, q0)
        k2 = _derivative(alpha + 0.5 * step * k1, math.exp(log_q + 0.5 * step))
        k3 = _derivative(alpha + 0.5 * step * k2, math.exp(log_q + 0.5 * step))
        k4 = _derivative(alpha + step * k3, math.exp(log_q + step))
        alpha += step / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        log_q += step
        if alpha <= 0 or alpha >= 1:
            raise ValueError('scale is outside the perturbative regime')
    return alpha


def running_curve(
    start: float = 1.0,
    stop: float = 1000.0,
    points: int = 80,
    loops: int = 2,
) -> list[tuple[float, float]]:
    if start <= 0 or stop <= start or points < 2:
        raise ValueError('invalid running-coupling range')
    ratio = (stop / start) ** (1 / (points - 1))
    curve = []
    q = start
    for _ in range(points):
        curve.append((q, alpha_s_at(q, loops=loops)))
        q *= ratio
    return curve


def lambda_qcd_mev() -> float:
    return constants.value(constants.index(), 'lambda_qcd_mev')


def main() -> None:
    print('Q, GeV   n_f   alpha_s(2-loop)')
    for q in (1.0, 1.27, 1.5, 4.18, 10.0, 91.1876, 172.5, 1000.0):
        print(f'{q:>7.3f}   {n_f_at(q)}    {alpha_s_at(q):.6f}')


if __name__ == '__main__':
    main()
