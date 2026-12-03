"""Curated simple proteins, hemoglobin oxygen binding and prion states.

The data is educational rather than a complete structural database. Lengths
are mature-chain lengths unless noted; hemoglobin is represented as the
alpha2-beta2 tetramer, and the prion protein as the normal cellular form
PrP^C and its infectious conformer PrP^Sc.

    python3 core/proteins.py
"""

from __future__ import annotations

import argparse
import json

# Mature-chain lengths and broad roles. ``length`` for hemoglobin is the sum
# of the alpha and beta chains (141 + 146).
PROTEINS = (
    {
        'id': 'glutathione',
        'name': 'Glutathione',
        'name_ru': 'Глутатион',
        'length': 3,
        'chains': 1,
        'kind': 'peptide',
        'cofactor': None,
        'role_ru': 'γ-Glu-Cys-Gly, главный клеточный антиоксидант',
    },
    {
        'id': 'insulin',
        'name': 'Insulin',
        'name_ru': 'Инсулин',
        'length': 51,
        'chains': 2,
        'kind': 'hormone',
        'cofactor': '3 дисульфидных мостика',
        'role_ru': 'A-цепь 21 aa + B-цепь 30 aa; регуляция глюкозы',
    },
    {
        'id': 'ubiquitin',
        'name': 'Ubiquitin',
        'name_ru': 'Убиквитин',
        'length': 76,
        'chains': 1,
        'kind': 'tag',
        'cofactor': None,
        'role_ru': 'метка для протеасомной деградации белков',
    },
    {
        'id': 'lysozyme',
        'name': 'Lysozyme',
        'name_ru': 'Лизоцим',
        'length': 129,
        'chains': 1,
        'kind': 'enzyme',
        'cofactor': None,
        'role_ru': 'гидролиз пептидогликана бактериальной стенки',
    },
    {
        'id': 'myoglobin',
        'name': 'Myoglobin',
        'name_ru': 'Миоглобин',
        'length': 153,
        'chains': 1,
        'kind': 'oxygen storage',
        'cofactor': '1 гем, Fe²⁺',
        'role_ru': 'запас кислорода в мышечной ткани',
    },
    {
        'id': 'hemoglobin',
        'name': 'Hemoglobin',
        'name_ru': 'Гемоглобин',
        'length': 287,
        'chains': 4,
        'kind': 'oxygen transport',
        'cofactor': '4 гема, Fe²⁺',
        'role_ru': 'α₂β₂-тетрамер; кооперативный транспорт O₂',
        'highlight': True,
    },
    {
        'id': 'prion',
        'name': 'Prion protein (PrP)',
        'name_ru': 'Прионный белок (PrP)',
        'length': 253,
        'chains': 1,
        'kind': 'prion',
        'cofactor': 'GPI-якорь',
        'role_ru': 'клеточная форма PrP^C; прионная изоформа PrP^Sc',
    },
)

PRION_STATES = (
    {
        'id': 'cellular',
        'label': 'PrP^C',
        'name_ru': 'Клеточная форма',
        'structure_ru': 'преимущественно α-спирали',
        'solubility_ru': 'растворим',
        'protease_ru': 'чувствителен к протеазам',
        'infectious': False,
        'note_ru': 'нормальный белок на поверхности нейронов, GPI-якорь',
    },
    {
        'id': 'scrapie',
        'label': 'PrP^Sc',
        'name_ru': 'Прионная форма',
        'structure_ru': 'β-слои, амилоидные фибриллы',
        'solubility_ru': 'нерастворим',
        'protease_ru': 'устойчив к протеазам',
        'infectious': True,
        'note_ru': 'агрегирует и служит матрицей для превращения PrP^C',
    },
)

PRION_DISEASES = (
    ('CJD', 'Болезнь Крейтцфельдта–Якоба', 'спорадическая, генетическая или ятрогенная'),
    ('vCJD', 'Вариантная CJD', 'связана с BSE/коровьим бешенством'),
    ('kuru', 'Куру', 'ритуальный каннибализм, Папуа — Новая Гвинея'),
    ('GSS', 'Синдром Герстманна–Штройсслера–Шейнкера', 'наследственная мутация PRNP'),
    ('FFI', 'Фатальная семейная бессонница', 'наследственная мутация PRNP'),
    ('scrapie', 'Скрейпи', 'болезнь овец и коз'),
    ('BSE', 'Губкообразная энцефалопатия КРС', 'коровье бешенство'),
)

PRION_DIHEDRALS = (
    {
        'id': 'alpha',
        'label': 'α-спираль',
        'phi': (-70, -45),
        'psi': (-60, -30),
        'omega': 180,
        'where_ru': 'PrP^C: спирали H1–H3',
        'note_ru': 'правозакрученная α-спираль; водородные связи i → i+4',
    },
    {
        'id': 'beta',
        'label': 'β-слой',
        'phi': (-150, -90),
        'psi': (110, 170),
        'omega': 180,
        'where_ru': 'PrP^Sc: β-богатое ядро',
        'note_ru': 'межцепочечные водородные связи, амилоидная укладка',
    },
    {
        'id': 'ppii',
        'label': 'PPII / гибкая цепь',
        'phi': (-90, -60),
        'psi': (120, 160),
        'omega': 180,
        'where_ru': 'Gly-богатый N-конец PrP',
        'note_ru': 'нерегулярная цепь и октапептидные повторы',
    },
)

# Representative points for the Ramachandran sketch, not a structure fit.
PRION_DIHEDRAL_POINTS = (
    ('PrP^C α1', -57, -47, 'cellular'),
    ('PrP^C α2', -63, -42, 'cellular'),
    ('PrP^C α3', -59, -50, 'cellular'),
    ('PrP^Sc β1', -120, 130, 'scrapie'),
    ('PrP^Sc β2', -135, 145, 'scrapie'),
    ('PrP^Sc β3', -105, 120, 'scrapie'),
)

CHLOROPHYLL = {
    'name': 'Chlorophyll a',
    'name_ru': 'Хлорофилл a',
    'metal': 'Mg²⁺',
    'ring': 'хлориновое кольцо',
    'absorption_nm': (430, 662),
    'role_ru': 'поглощение света и перенос электрона в фотосистеме II',
    'note_ru': 'Mg-порфирин; не является переносчиком O₂, как гем.',
}


HEME_METALS = {
    'Fe': {
        'label': 'Fe²⁺',
        'title': 'Гемоглобин',
        'note_ru': 'Железо в геме обратимо связывает O₂; это физиологический переносчик.',
        'binding': True,
    },
    'Mg': {
        'label': 'Mg²⁺',
        'title': 'Хлорофилл',
        'note_ru': 'Магний стоит в центре хлорофилла, а не гемоглобина. Mg-порфирин не является физиологическим переносчиком O₂.',
        'binding': False,
    },
}


def protein(identifier: str) -> dict:
    for entry in PROTEINS:
        if entry['id'] == identifier:
            return entry
    raise KeyError(identifier)


def hill_saturation(po2_mmhg: float, p50_mmhg: float = 26.0, hill: float = 2.8) -> float:
    """Fractional oxygen saturation from the Hill equation."""
    if po2_mmhg < 0 or p50_mmhg <= 0 or hill <= 0:
        raise ValueError('pO2 must be non-negative; P50 and n must be positive')
    return po2_mmhg ** hill / (p50_mmhg ** hill + po2_mmhg ** hill)


def bohr_p50(ph: float, p50_at_74: float = 26.0) -> float:
    """Approximate Bohr shift: lower pH raises P50 (right shift)."""
    if not 6.5 <= ph <= 8.0:
        raise ValueError('pH must be between 6.5 and 8.0')
    return p50_at_74 * 10 ** (0.6 * (7.4 - ph))


def oxygen_curve(
    ph: float = 7.4,
    *,
    p50_mmhg: float | None = None,
    hill: float = 2.8,
    max_po2: float = 100.0,
    points: int = 121,
):
    if max_po2 <= 0 or points < 2:
        raise ValueError('invalid curve range')
    p50 = bohr_p50(ph) if p50_mmhg is None else p50_mmhg
    return [
        (
            max_po2 * index / (points - 1),
            hill_saturation(max_po2 * index / (points - 1), p50, hill),
        )
        for index in range(points)
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    payload = {
        'proteins': PROTEINS,
        'prion_states': PRION_STATES,
        'prion_diseases': PRION_DISEASES,
        'hemoglobin': {
            'subunits': 'α₂β₂',
            'heme': 4,
            'p50_mmhg': 26.0,
            'hill': 2.8,
            'myoglobin_p50_mmhg': 2.8,
        },
        'chlorophyll': CHLOROPHYLL,
        'prion_dihedrals': PRION_DIHEDRALS,
        'prion_dihedral_points': PRION_DIHEDRAL_POINTS,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f'{len(PROTEINS)} proteins, {len(PRION_STATES)} prion states')
    for entry in PROTEINS:
        print(
            f"{entry['name']:<22} {entry['length']:>4} aa  "
            f"chains={entry['chains']}  {entry['role_ru']}"
        )


if __name__ == '__main__':
    main()
