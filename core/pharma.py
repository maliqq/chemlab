"""Educational pharmacology: pKa partitioning, Hill dose-response and chirality.

The numbers are approximate teaching values, not clinical dosing guidance.

    python3 core/pharma.py
"""

from __future__ import annotations

import math

DRUGS = (
    {
        'id': 'aspirin',
        'name': 'Aspirin',
        'name_ru': 'Аспирин',
        'pka': 3.5,
        'kind': 'acid',
        'target_ru': 'COX-1 / COX-2',
        'note_ru': 'ацетилирует COX; кислотная группа ионизуется в кишечнике',
    },
    {
        'id': 'salicylic_acid',
        'name': 'Salicylic acid',
        'name_ru': 'Салициловая кислота',
        'pka': 2.97,
        'kind': 'acid',
        'target_ru': 'кератолитик',
        'note_ru': 'предшественник аспирина; сильная ионизация при pH 7.4',
    },
    {
        'id': 'ibuprofen',
        'name': 'Ibuprofen',
        'name_ru': 'Ибупрофен',
        'pka': 4.9,
        'kind': 'acid',
        'target_ru': 'COX-1 / COX-2',
        'note_ru': 'хиральный центр; S-энантиомер в основном активен',
    },
    {
        'id': 'paracetamol',
        'name': 'Paracetamol',
        'name_ru': 'Парацетамол',
        'pka': 9.5,
        'kind': 'acid',
        'target_ru': 'центральный анальгетик',
        'note_ru': 'слабая кислота; при физиологическом pH почти не ионизуется',
    },
    {
        'id': 'metformin',
        'name': 'Metformin',
        'name_ru': 'Метформин',
        'pka': 12.4,
        'kind': 'base',
        'target_ru': 'AMPK / печёночная глюконеогенез',
        'note_ru': 'сильное основание; при pH 7.4 протонировано',
    },
)

CHIRAL_DRUGS = (
    {
        'name': 'Ibuprofen',
        'pair': 'R- / S-ибупрофен',
        'note_ru': 'S-форма — основной ингибитор COX; R-форма медленно превращается в S in vivo.',
    },
    {
        'name': 'Thalidomide',
        'pair': 'R- / S-талидомид',
        'note_ru': 'R-форма седативна, S-форма тератогенна; in vivo рацемизация стирает различие.',
    },
    {
        'name': 'L-DOPA',
        'pair': 'L- / D-ДОПА',
        'note_ru': 'только L-форма является субстратом DOPA-декарбоксилазы.',
    },
)


def fraction_ionized(ph: float, pka: float, kind: str) -> float:
    if not 0 <= ph <= 14:
        raise ValueError('pH must be between 0 and 14')
    if kind == 'acid':
        return 1 / (1 + 10 ** (pka - ph))
    if kind == 'base':
        return 1 / (1 + 10 ** (ph - pka))
    raise ValueError("kind must be 'acid' or 'base'")


def hill_response(concentration: float, ec50: float, hill: float = 1.0, emax: float = 1.0) -> float:
    if concentration < 0 or ec50 <= 0 or hill <= 0 or emax < 0:
        raise ValueError('invalid Hill parameters')
    return emax * concentration ** hill / (ec50 ** hill + concentration ** hill)


def dose_curve(ec50: float = 1.0, hill: float = 1.5, points: int = 121, log_min: float = -3, log_max: float = 3):
    if points < 2 or log_min >= log_max:
        raise ValueError('invalid dose curve range')
    curve = []
    for index in range(points):
        exponent = log_min + (log_max - log_min) * index / (points - 1)
        concentration = 10 ** exponent
        curve.append((concentration, hill_response(concentration, ec50, hill)))
    return curve


def drug(identifier: str) -> dict:
    for entry in DRUGS:
        if entry['id'] == identifier:
            return entry
    raise KeyError(identifier)


def partition(entry: dict) -> dict:
    return {
        'stomach': fraction_ionized(1.5, entry['pka'], entry['kind']),
        'blood': fraction_ionized(7.4, entry['pka'], entry['kind']),
    }


def main() -> None:
    print('drug                 pKa   kind   ionized@1.5  ionized@7.4')
    for entry in DRUGS:
        values = partition(entry)
        print(
            f"{entry['name']:<20} {entry['pka']:>4.1f}  {entry['kind']:<5} "
            f"{values['stomach']:>10.3f}  {values['blood']:>10.3f}"
        )


if __name__ == '__main__':
    main()
