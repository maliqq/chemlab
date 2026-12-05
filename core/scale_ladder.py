"""Educational ladder from the Planck length to the cosmic horizon.

One ordered table of characteristic lengths (metres), with logarithmic helpers
for finding the nearest scale and the span of a range.

    python3 core/scale_ladder.py
"""

from __future__ import annotations

import argparse
import math

SCALES = (
    {'id': 'planck', 'name_ru': 'Планковская длина', 'meters': 1.616255e-35, 'domain': 'quantum gravity'},
    {'id': 'proton', 'name_ru': 'Протон', 'meters': 0.84e-15, 'domain': 'nuclear'},
    {'id': 'confinement', 'name_ru': 'Конфайнмент КХД', 'meters': 1.0e-15, 'domain': 'QCD'},
    {'id': 'atom', 'name_ru': 'Атом водорода', 'meters': 5.29177210903e-11, 'domain': 'atomic'},
    {'id': 'molecule', 'name_ru': 'Молекула лекарства', 'meters': 1.0e-9, 'domain': 'chemistry'},
    {'id': 'virus', 'name_ru': 'Вирус', 'meters': 1.0e-7, 'domain': 'biology'},
    {'id': 'cell', 'name_ru': 'Клетка', 'meters': 1.0e-5, 'domain': 'biology'},
    {'id': 'human', 'name_ru': 'Человек', 'meters': 1.7, 'domain': 'human'},
    {'id': 'earth', 'name_ru': 'Земля', 'meters': 6.371e6, 'domain': 'planet'},
    {'id': 'moon_orbit', 'name_ru': 'Орбита Луны', 'meters': 3.844e8, 'domain': 'planet'},
    {'id': 'sun', 'name_ru': 'Солнце', 'meters': 6.957e8, 'domain': 'star'},
    {'id': 'au', 'name_ru': 'Астрономическая единица', 'meters': 1.495978707e11, 'domain': 'solar system'},
    {'id': 'heliopause', 'name_ru': 'Гелиопауза', 'meters': 1.8e13, 'domain': 'solar system'},
    {'id': 'light_year', 'name_ru': 'Световой год', 'meters': 9.4607304725808e15, 'domain': 'interstellar'},
    {'id': 'galaxy', 'name_ru': 'Млечный Путь', 'meters': 1.0e21, 'domain': 'galaxy'},
    {'id': 'local_group', 'name_ru': 'Местная группа', 'meters': 3.0e22, 'domain': 'cosmology'},
    {'id': 'horizon', 'name_ru': 'Горизонт Вселенной', 'meters': 4.4e26, 'domain': 'cosmology'},
)


class ScaleError(ValueError):
    """Invalid scale lookup."""


def ladder() -> list[dict]:
    return sorted(SCALES, key=lambda item: item['meters'])


def log10_scale(item: dict) -> float:
    if item.get('meters', 0) <= 0:
        raise ScaleError('length must be positive')
    return math.log10(item['meters'])


def span_orders(first: dict, second: dict) -> float:
    return abs(log10_scale(first) - log10_scale(second))


def nearest_scale(meters: float) -> dict:
    if meters <= 0:
        raise ScaleError('length must be positive')
    return min(SCALES, key=lambda item: abs(math.log10(item['meters']) - math.log10(meters)))


def between(first_id: str, second_id: str) -> list[dict]:
    lower = next((item for item in SCALES if item['id'] == first_id), None)
    upper = next((item for item in SCALES if item['id'] == second_id), None)
    if lower is None or upper is None:
        raise ScaleError('unknown scale id')
    low, high = sorted((lower['meters'], upper['meters']))
    return [item for item in ladder() if low <= item['meters'] <= high]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    for item in ladder():
        print(f"{item['name_ru']:<28} {item['meters']:.3e} м  [{item['domain']}]")
    print('nearest to 1 µm:', nearest_scale(1e-6)['name_ru'])
    print('span Planck→horizon, orders:', span_orders(SCALES[0], SCALES[-1]))


if __name__ == '__main__':
    main()
