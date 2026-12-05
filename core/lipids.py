"""Lipids and cofactors: phospholipids, cholesterol, heme, NAD, CoA, chlorophyll.

Formulas are teaching-level molecular formulas; tail data use the usual
``carbons:double_bonds`` notation. The module also provides small redox,
absorption and amphipathicity helpers.

    python3 core/lipids.py
"""

from __future__ import annotations

import argparse
import math

GAS_R = 8.314462618
FARADAY = 96485.33212


class LipidError(ValueError):
    """Invalid lipid/cofactor record or redox input."""


PHOSPHOLIPIDS = {
    'pc': {
        'name_ru': 'Фосфатидилхолин', 'abbr': 'PC', 'formula': 'C40H80NO8P',
        'headgroup': 'холин', 'charge': 0, 'tails': [(16, 0), (16, 0)],
        'note_ru': 'Основной липид внешнего слоя мембраны; цвиттер-ион.',
    },
    'pe': {
        'name_ru': 'Фосфатидилэтаноламин', 'abbr': 'PE', 'formula': 'C37H75NO8P',
        'headgroup': 'этаноламин', 'charge': 0, 'tails': [(16, 0), (16, 0)],
        'note_ru': 'Коническая форма; способствует кривизне мембраны.',
    },
    'ps': {
        'name_ru': 'Фосфатидилсерин', 'abbr': 'PS', 'formula': 'C38H75NO10P',
        'headgroup': 'серин', 'charge': -1, 'tails': [(16, 0), (18, 1)],
        'note_ru': 'Отрицательный заряд; маркер апоптоза на внутреннем слое.',
    },
    'cardiolipin': {
        'name_ru': 'Кардиолипин', 'abbr': 'CL', 'formula': 'C81H156O17P2',
        'headgroup': 'два глицерофосфата', 'charge': -2, 'tails': [(18, 1)] * 4,
        'note_ru': 'Четыре хвоста; обогащён внутренней мембраной митохондрий.',
    },
}

COFACTORS = {
    'cholesterol': {
        'name_ru': 'Холестерин', 'formula': 'C27H46O', 'class': 'sterol',
        'rings': 4, 'note_ru': 'Модулятор текучести мембраны; предшественник стероидов.',
    },
    'heme_b': {
        'name_ru': 'Гем B', 'formula': 'C34H32FeN4O4', 'class': 'porphyrin',
        'metal': 'Fe', 'note_ru': 'Простетическая группа гемоглобина и цитохромов.',
    },
    'chlorophyll_a': {
        'name_ru': 'Хлорофилл a', 'formula': 'C55H72MgN4O5', 'class': 'porphyrin',
        'metal': 'Mg', 'absorption_nm': (430, 662), 'note_ru': 'Антенна и реакционный центр фотосистем.',
    },
    'nad_plus': {
        'name_ru': 'NAD⁺', 'formula': 'C21H27N7O14P2', 'class': 'nucleotide cofactor',
        'redox': 'oxidized', 'note_ru': 'Переносчик гидрида в окислительном метаболизме.',
    },
    'nadh': {
        'name_ru': 'NADH', 'formula': 'C21H29N7O14P2', 'class': 'nucleotide cofactor',
        'redox': 'reduced', 'note_ru': 'Восстановленная форма; отдаёт гидрид в дыхательной цепи.',
    },
    'coa': {
        'name_ru': 'Кофермент A', 'formula': 'C21H36N7O16P3S', 'class': 'thiol cofactor',
        'thiol': True, 'note_ru': 'Тиоэфир с ацетатом образует ацетил-CoA.',
    },
}


def phospholipid(identifier: str) -> dict:
    if identifier not in PHOSPHOLIPIDS:
        raise LipidError(f'unknown phospholipid: {identifier}')
    return PHOSPHOLIPIDS[identifier]


def cofactor(identifier: str) -> dict:
    if identifier not in COFACTORS:
        raise LipidError(f'unknown cofactor: {identifier}')
    return COFACTORS[identifier]


def tail_summary(identifier: str) -> dict:
    entry = phospholipid(identifier)
    carbons = sum(length for length, _ in entry['tails'])
    double_bonds = sum(bonds for _, bonds in entry['tails'])
    return {
        'chains': len(entry['tails']),
        'carbons': carbons,
        'double_bonds': double_bonds,
        'average_length': carbons / len(entry['tails']),
    }


def is_amphipathic(identifier: str) -> bool:
    entry = phospholipid(identifier)
    return bool(entry['headgroup'] and entry['tails'])


def nad_ratio(nad_plus: float, nadh: float) -> float:
    if nad_plus < 0 or nadh <= 0:
        raise LipidError('NAD+ must be non-negative and NADH positive')
    return nad_plus / nadh


def nad_redox_potential(ratio: float, e0_v: float = -0.320,
                        temperature_k: float = 298.15) -> float:
    """NAD+/NADH couple, n=2, E = E0 − (RT/2F) ln([NAD+]/[NADH])."""
    if ratio <= 0 or temperature_k <= 0:
        raise LipidError('ratio and temperature must be positive')
    return e0_v - (GAS_R * temperature_k / (2 * FARADAY)) * math.log(ratio)


def chlorophyll_peaks() -> tuple[int, int]:
    peaks = COFACTORS['chlorophyll_a']['absorption_nm']
    return tuple(int(value) for value in peaks)


def heme_metal() -> str:
    return COFACTORS['heme_b']['metal']


def coa_has_thiol() -> bool:
    return bool(COFACTORS['coa'].get('thiol'))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    for key, entry in PHOSPHOLIPIDS.items():
        print(f"{entry['abbr']:<3} {entry['formula']:<16} charge {entry['charge']:+d} tails {entry['tails']}")
    for key, entry in COFACTORS.items():
        print(f"{key:<14} {entry['formula']:<18} {entry['class']}")
    print('NAD+/NADH E at ratio 1:', nad_redox_potential(1.0), 'V')


if __name__ == '__main__':
    main()
