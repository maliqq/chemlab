"""Aqueous acid–base equilibria and solubility.

The module keeps the textbook 1:1 formulas explicit: strong/weak acid and base
pH, pKa/pKb conversion, Henderson–Hasselbalch buffers and K_sp solubility for
A_pB_q salts. Activity coefficients are not modelled; concentrations are
molar and the temperature is implicitly 298 K.

    python3 core/solutions.py
"""

from __future__ import annotations

import argparse
import math

KW = 1.0e-14
WEAK_ACIDS = {
    'acetic': ('Уксусная кислота', 4.76),
    'carbonic': ('Угольная кислота', 6.35),
    'citric': ('Лимонная кислота', 3.13),
    'lactic': ('Молочная кислота', 3.86),
    'phosphoric': ('Фосфорная кислота', 2.15),
}
WEAK_BASES = {
    'ammonia': ('Аммиак', 4.75),
    'methylamine': ('Метиламин', 3.36),
    'pyridine': ('Пиридин', 8.77),
}
SALTS = {
    'agcl': ('AgCl', 1.8e-10, 1, 1),
    'baso4': ('BaSO4', 1.1e-10, 1, 1),
    'caco3': ('CaCO3', 3.3e-9, 1, 1),
    'mgoh2': ('Mg(OH)2', 5.6e-12, 1, 2),
}


class SolutionError(ValueError):
    """Invalid concentration, constant or stoichiometry."""


def _positive(value: float, name: str) -> float:
    if value <= 0:
        raise SolutionError(f'{name} must be positive')
    return value


def ph_from_concentration(concentration_m: float) -> float:
    """pH of a strong monoprotic acid."""
    return -math.log10(_positive(concentration_m, 'concentration'))


def poh_from_concentration(concentration_m: float) -> float:
    return -math.log10(_positive(concentration_m, 'concentration'))


def ph_strong_base(concentration_m: float) -> float:
    return 14.0 - poh_from_concentration(concentration_m)


def pka_from_ka(ka: float) -> float:
    return -math.log10(_positive(ka, 'Ka'))


def ka_from_pka(pka: float) -> float:
    return 10.0 ** (-pka)


def kb_from_pka(pka: float, kw: float = KW) -> float:
    _positive(kw, 'Kw')
    return kw / ka_from_pka(pka)


def ph_weak_acid(concentration_m: float, ka: float) -> float:
    """pH of a weak monoprotic acid from the quadratic equilibrium."""
    concentration_m = _positive(concentration_m, 'concentration')
    ka = _positive(ka, 'Ka')
    hydrogen = (-ka + math.sqrt(ka * ka + 4 * ka * concentration_m)) / 2
    return -math.log10(hydrogen)


def ph_weak_base(concentration_m: float, kb: float) -> float:
    concentration_m = _positive(concentration_m, 'concentration')
    kb = _positive(kb, 'Kb')
    hydroxide = (-kb + math.sqrt(kb * kb + 4 * kb * concentration_m)) / 2
    return 14.0 + math.log10(hydroxide)


def buffer_ph(pka: float, acid_m: float, base_m: float) -> float:
    """Henderson–Hasselbalch ``pH = pKa + log10([A-]/[HA])``."""
    acid_m = _positive(acid_m, 'acid concentration')
    base_m = _positive(base_m, 'base concentration')
    return pka + math.log10(base_m / acid_m)


def buffer_ratio(pka: float, ph: float) -> float:
    """Required ``[A-]/[HA]`` for a target pH."""
    return 10.0 ** (ph - pka)


def ksp(concentrations: list[float]) -> float:
    if not concentrations:
        raise SolutionError('concentrations must not be empty')
    product = 1.0
    for value in concentrations:
        product *= _positive(value, 'ion concentration')
    return product


def solubility_from_ksp(ksp_value: float, cation_count: int = 1,
                        anion_count: int = 1) -> float:
    """Molar solubility of ``A_p B_q`` from ``Ksp``."""
    ksp_value = _positive(ksp_value, 'Ksp')
    if cation_count < 1 or anion_count < 1:
        raise SolutionError('stoichiometric counts must be positive')
    denominator = (cation_count ** cation_count) * (anion_count ** anion_count)
    return (ksp_value / denominator) ** (1.0 / (cation_count + anion_count))


def salt_row(identifier: str) -> dict:
    if identifier not in SALTS:
        raise KeyError(identifier)
    formula, ksp_value, cation, anion = SALTS[identifier]
    return {
        'id': identifier,
        'formula': formula,
        'ksp': ksp_value,
        'solubility_m': solubility_from_ksp(ksp_value, cation, anion),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    rows = {
        'strong_acid_0.1': ph_from_concentration(0.1),
        'strong_base_0.01': ph_strong_base(0.01),
        'acetic_0.1': ph_weak_acid(0.1, ka_from_pka(WEAK_ACIDS['acetic'][1])),
        'ammonia_0.1': ph_weak_base(0.1, 10 ** (-WEAK_BASES['ammonia'][1])),
        'buffer_equal': buffer_ph(4.76, 0.1, 0.1),
        'agcl_solubility': salt_row('agcl')['solubility_m'],
    }
    if args.json:
        import json
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    for name, value in rows.items():
        print(f'{name:<22} {value:.5g}')


if __name__ == '__main__':
    main()
