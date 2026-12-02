"""Load and validate the periodic-table data.

`elements.yml` is generated and fixed-shape, so this reader covers only the
constructs that file uses: nested mappings, lists of mappings, scalars and
inline JSON-style lists. That keeps the project free of a PyYAML dependency.

    python3 projects/chemlab/elements.py
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = ROOT / 'elements.yml'

CATEGORIES = {
    'alkali metal',
    'alkaline earth metal',
    'transition metal',
    'post-transition metal',
    'metalloid',
    'nonmetal',
    'halogen',
    'noble gas',
    'lanthanide',
    'actinide',
}

PHASES = {'solid', 'liquid', 'gas'}
BLOCKS = {'s', 'p', 'd', 'f'}
HALF_LIFE_UNITS = {
    'sec', 'msec', 'minute', 'hour', 'day', 'year',
    'kyear', 'Myear', 'Gyear', 'Tyear', 'Pyear', 'Eyear', 'Zyear', 'Yyear',
}
SYMBOL_RE = re.compile(r'^[A-Z][a-z]?$')
KEY_RE = re.compile(r'^[a-z][a-z0-9_]*$')

REQUIRED = (
    'number', 'symbol', 'name', 'name_ru', 'atomic_mass', 'category', 'group',
    'period', 'block', 'phase', 'protons', 'neutrons', 'electrons', 'shells',
    'reference_isotope', 'nuclear_charge', 'electron_configuration', 'xpos',
    'ypos', 'isotopes',
)
OPTIONAL = (
    'first_ionization_ev', 'electron_affinity_ev', 'electronegativity',
    'density_g_cm3', 'melt_k', 'boil_k',
)
ISOTOPE_REQUIRED = (
    'mass_number', 'abundance_percent', 'neutrons', 'stable', 'half_life',
    'half_life_unit', 'decay_modes', 'reference',
)
PHYSICS_REQUIRED = ('coulomb_constant', 'elementary_charge_c', 'bohr_radius_m')


class ElementDataError(ValueError):
    """The YAML-shaped input does not match the table's fixed structure."""


def _scalar(text: str):
    text = text.strip()
    if not text:
        return None
    if text.startswith('[') or text.startswith('{'):
        return json.loads(text)
    if text.startswith('"'):
        return json.loads(text)
    if text.startswith("'"):
        return text[1:-1].replace("''", "'")
    if text in {'null', '~', 'Null', 'NULL'}:
        return None
    if text.lower() in {'true', 'false'}:
        return text.lower() == 'true'
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


def _split_key(content: str, line_number: int) -> tuple[str, str]:
    key, separator, value = content.partition(':')
    key = key.strip()
    if not separator or not KEY_RE.fullmatch(key):
        raise ElementDataError(f'line {line_number}: expected "key: value", got {content!r}')
    return key, value.strip()


def _tokens(path: Path) -> list[tuple[int, str, int]]:
    tokens = []
    for line_number, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), start=1):
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        indent = len(raw) - len(raw.lstrip(' '))
        tokens.append((indent, raw.strip(), line_number))
    return tokens


def _parse_mapping(tokens, index: int, indent: int) -> tuple[dict, int]:
    mapping: dict = {}
    while index < len(tokens):
        current_indent, content, line_number = tokens[index]
        if current_indent != indent or content.startswith('- '):
            break
        key, value_text = _split_key(content, line_number)
        index += 1
        if value_text:
            value = _scalar(value_text)
        elif index < len(tokens) and tokens[index][0] > indent:
            value, index = _parse_block(tokens, index)
        else:
            value = None
        mapping[key] = value
    return mapping, index


def _parse_sequence(tokens, index: int, indent: int) -> tuple[list, int]:
    sequence: list = []
    while index < len(tokens):
        current_indent, content, line_number = tokens[index]
        if current_indent != indent or not content.startswith('- '):
            break
        item_text = content[2:].strip()
        index += 1
        if not item_text:
            if index < len(tokens) and tokens[index][0] > indent:
                item, index = _parse_block(tokens, index)
            else:
                item = None
            sequence.append(item)
            continue
        if ':' in item_text and not item_text.startswith(('"', "'", '[')):
            key, value_text = _split_key(item_text, line_number)
            item: dict = {}
            if value_text:
                item[key] = _scalar(value_text)
            elif index < len(tokens) and tokens[index][0] > indent:
                item[key], index = _parse_block(tokens, index)
            else:
                item[key] = None
            if index < len(tokens) and tokens[index][0] > indent:
                continuation, index = _parse_mapping(tokens, index, tokens[index][0])
                item.update(continuation)
            sequence.append(item)
        else:
            sequence.append(_scalar(item_text))
    return sequence, index


def _parse_block(tokens, index: int) -> tuple[object, int]:
    if index >= len(tokens):
        return None, index
    indent, content, _ = tokens[index]
    if content.startswith('- '):
        return _parse_sequence(tokens, index, indent)
    return _parse_mapping(tokens, index, indent)


def load(path: Path | None = None) -> dict:
    """Read the table into ``{'meta': ..., 'physics': ..., 'elements': [...]}``."""
    path = Path(path) if path is not None else DEFAULT_FILE
    tokens = _tokens(path)
    if not tokens:
        raise ElementDataError(f'{path}: empty file')
    document, index = _parse_mapping(tokens, 0, tokens[0][0])
    if index != len(tokens):
        _, content, line_number = tokens[index]
        raise ElementDataError(f'line {line_number}: unexpected {content!r}')
    return document


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate(document: dict) -> list[str]:
    """Return every structural or physical inconsistency, empty when valid."""
    errors: list[str] = []
    if not isinstance(document, dict):
        return ['document is not a mapping']

    meta = document.get('meta')
    physics = document.get('physics')
    elements = document.get('elements')

    if not isinstance(meta, dict):
        errors.append('missing meta mapping')
        meta = {}
    if not isinstance(elements, list):
        return errors + ['missing elements list']
    if not isinstance(physics, dict):
        errors.append('missing physics mapping')
        physics = {}

    if meta.get('count') != len(elements):
        errors.append(f"meta.count {meta.get('count')!r} does not match {len(elements)} elements")
    if len(elements) != 118:
        errors.append(f'expected 118 elements, found {len(elements)}')
    for key in PHYSICS_REQUIRED:
        if not _is_number(physics.get(key)):
            errors.append(f'physics.{key} is not a number')

    numbers: set[int] = set()
    symbols: set[str] = set()
    grid: dict[tuple[int, int], int] = {}

    for index, element in enumerate(elements):
        if not isinstance(element, dict):
            errors.append(f'entry #{index + 1}: not a mapping')
            continue
        number = element.get('number')
        label = f'element {number}' if _is_int(number) else f'entry #{index + 1}'

        for field in REQUIRED:
            if field not in element or element[field] is None:
                errors.append(f'{label}: missing {field}')
        for field in OPTIONAL:
            if field not in element:
                errors.append(f'{label}: missing {field}')

        if not _is_int(number) or not 1 <= number <= 118:
            errors.append(f'{label}: number must be an integer from 1 to 118')
        elif number in numbers:
            errors.append(f'{label}: duplicate atomic number')
        else:
            numbers.add(number)

        symbol = element.get('symbol')
        if not isinstance(symbol, str) or not SYMBOL_RE.fullmatch(symbol):
            errors.append(f'{label}: invalid symbol {symbol!r}')
        elif symbol in symbols:
            errors.append(f'{label}: duplicate symbol {symbol}')
        else:
            symbols.add(symbol)

        for field in ('name', 'name_ru', 'electron_configuration'):
            if not isinstance(element.get(field), str) or not element.get(field).strip():
                errors.append(f'{label}: {field} must be a non-empty string')

        if element.get('category') not in CATEGORIES:
            errors.append(f'{label}: unknown category {element.get("category")!r}')
        if element.get('phase') not in PHASES:
            errors.append(f'{label}: unknown phase {element.get("phase")!r}')
        if element.get('block') not in BLOCKS:
            errors.append(f'{label}: unknown block {element.get("block")!r}')

        protons = element.get('protons')
        electrons = element.get('electrons')
        if not _is_int(protons) or protons != number:
            errors.append(f'{label}: protons must equal the atomic number')
        if not _is_int(electrons) or electrons != protons:
            errors.append(f'{label}: electrons must equal protons')
        if element.get('nuclear_charge') != number:
            errors.append(f'{label}: nuclear_charge must equal the atomic number')
        if not _is_int(element.get('group')) or not 1 <= element['group'] <= 18:
            errors.append(f'{label}: group must be an integer from 1 to 18')
        if not _is_int(element.get('period')) or not 1 <= element['period'] <= 7:
            errors.append(f'{label}: period must be an integer from 1 to 7')

        xpos, ypos = element.get('xpos'), element.get('ypos')
        if not _is_int(xpos) or not 1 <= xpos <= 18:
            errors.append(f'{label}: xpos must be an integer from 1 to 18')
        if not _is_int(ypos) or not 1 <= ypos <= 10:
            errors.append(f'{label}: ypos must be an integer from 1 to 10')
        if _is_int(xpos) and _is_int(ypos):
            if (xpos, ypos) in grid:
                used_by = grid[(xpos, ypos)]
                errors.append(f'{label}: grid position ({xpos}, {ypos}) already used by {used_by}')
            else:
                grid[(xpos, ypos)] = number
        category = element.get('category')
        period = element.get('period')
        group = element.get('group')
        if category == 'lanthanide':
            if ypos != 9:
                errors.append(f'{label}: lanthanides belong on grid row 9')
            if _is_int(xpos) and not 3 <= xpos <= 17:
                errors.append(f'{label}: lanthanides occupy columns 3-17')
        elif category == 'actinide':
            if ypos != 10:
                errors.append(f'{label}: actinides belong on grid row 10')
            if _is_int(xpos) and not 3 <= xpos <= 17:
                errors.append(f'{label}: actinides occupy columns 3-17')
        elif _is_int(ypos) and _is_int(period) and ypos != period:
            errors.append(f'{label}: ypos must equal the period for non-f-block elements')
        if element.get('block') in {'s', 'p'} and _is_int(group) and _is_int(xpos):
            if group != xpos:
                errors.append(f'{label}: s/p-block group must equal the grid column')

        shells = element.get('shells')
        if not isinstance(shells, list) or not shells or not all(
            _is_int(shell) and shell > 0 for shell in shells
        ):
            errors.append(f'{label}: shells must be a non-empty list of positive integers')
        else:
            if _is_int(electrons) and sum(shells) != electrons:
                errors.append(f'{label}: shells sum to {sum(shells)}, expected {electrons}')
            if len(shells) > 7:
                errors.append(f'{label}: an atom has at most seven shells')

        mass = element.get('atomic_mass')
        if not _is_number(mass) or mass <= 0:
            errors.append(f'{label}: atomic_mass must be positive')
        for field in ('first_ionization_ev', 'density_g_cm3', 'melt_k', 'boil_k'):
            value = element.get(field)
            if value is not None and (not _is_number(value) or value < 0):
                errors.append(f'{label}: {field} must be null or non-negative')
        electronegativity = element.get('electronegativity')
        if electronegativity is not None and (
            not _is_number(electronegativity) or electronegativity < 0
        ):
            errors.append(f'{label}: electronegativity must be null or non-negative')

        isotopes = element.get('isotopes')
        if not isinstance(isotopes, list) or not isotopes:
            errors.append(f'{label}: isotopes must be a non-empty list')
            continue

        references = 0
        mass_numbers: set[int] = set()
        for isotope_index, isotope in enumerate(isotopes):
            isotope_label = f'{label} isotope #{isotope_index + 1}'
            if not isinstance(isotope, dict):
                errors.append(f'{isotope_label}: not a mapping')
                continue
            for field in ISOTOPE_REQUIRED:
                if field not in isotope:
                    errors.append(f'{isotope_label}: missing {field}')
            mass_number = isotope.get('mass_number')
            neutrons = isotope.get('neutrons')
            if not _is_int(mass_number) or mass_number <= 0:
                errors.append(f'{isotope_label}: mass_number must be a positive integer')
            elif mass_number in mass_numbers:
                errors.append(f'{isotope_label}: duplicate mass_number {mass_number}')
            else:
                mass_numbers.add(mass_number)
            if not _is_int(neutrons) or neutrons < 0:
                errors.append(f'{isotope_label}: neutrons must be a non-negative integer')
            if _is_int(mass_number) and _is_int(neutrons) and _is_int(protons):
                if mass_number - protons != neutrons:
                    errors.append(
                        f'{isotope_label}: {mass_number} - {protons} protons != {neutrons} neutrons'
                    )
            abundance = isotope.get('abundance_percent')
            if abundance is not None and (
                not _is_number(abundance) or not 0 <= abundance <= 100
            ):
                errors.append(f'{isotope_label}: abundance_percent must be null or 0-100')
            if not isinstance(isotope.get('stable'), bool):
                errors.append(f'{isotope_label}: stable must be a boolean')
            if not isinstance(isotope.get('reference'), bool):
                errors.append(f'{isotope_label}: reference must be a boolean')
            if isotope.get('reference') is True:
                references += 1
            half_life = isotope.get('half_life')
            if half_life is not None and (not _is_number(half_life) or half_life <= 0):
                errors.append(f'{isotope_label}: half_life must be null or positive')
            unit = isotope.get('half_life_unit')
            if unit is not None and unit not in HALF_LIFE_UNITS:
                errors.append(f'{isotope_label}: unknown half_life_unit {unit!r}')
            if (half_life is None) != (unit is None):
                errors.append(f'{isotope_label}: half_life and half_life_unit must be set together')
            if isotope.get('stable') is False and half_life is None:
                errors.append(f'{isotope_label}: an unstable isotope needs a half_life')
            decay_modes = isotope.get('decay_modes')
            if not isinstance(decay_modes, list) or not all(
                isinstance(mode, str) for mode in decay_modes
            ):
                errors.append(f'{isotope_label}: decay_modes must be a list of strings')

        abundances = [
            isotope['abundance_percent'] for isotope in isotopes
            if isinstance(isotope, dict) and _is_number(isotope.get('abundance_percent'))
        ]
        if abundances and abs(sum(abundances) - 100.0) > 0.1:
            errors.append(f'{label}: isotope abundances sum to {sum(abundances):.3f}, expected 100')

        if references != 1:
            errors.append(
                f'{label}: exactly one isotope must be marked reference, found {references}'
            )
        reference_isotope = element.get('reference_isotope')
        reference_masses = [
            isotope['mass_number'] for isotope in isotopes
            if isinstance(isotope, dict) and isotope.get('reference') is True
        ]
        if references == 1 and reference_isotope != reference_masses[0]:
            errors.append(
                f'{label}: reference_isotope {reference_isotope!r} '
                f'does not match the reference isotope {reference_masses[0]}'
            )

    expected_numbers = set(range(1, 119))
    if numbers != expected_numbers:
        missing = sorted(expected_numbers - numbers)
        extra = sorted(numbers - expected_numbers)
        errors.append(f'atomic numbers mismatch: missing={missing} extra={extra}')
    if len(elements) == 118 and len(symbols) != 118:
        errors.append(f'expected 118 unique symbols, found {len(symbols)}')

    return errors


def report(document: dict | None = None) -> list[dict]:
    document = document if document is not None else load()
    return [
        {
            'number': element['number'],
            'symbol': element['symbol'],
            'name': element['name'],
            'category': element['category'],
            'atomic_mass': element['atomic_mass'],
            'isotopes': len(element['isotopes']),
            'grid': [element['xpos'], element['ypos']],
        }
        for element in document['elements']
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=DEFAULT_FILE)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()

    document = load(args.file)
    errors = validate(document)
    if errors:
        for error in errors:
            print(error)
        raise SystemExit(1)

    rows = report(document)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return

    isotope_count = sum(row['isotopes'] for row in rows)
    category_count = len({row['category'] for row in rows})
    print(f'{len(rows)} elements, {isotope_count} isotopes, {category_count} categories')
    for row in rows:
        print(
            f"{row['symbol']:<3} {row['number']:>3}  {row['category']:<22} "
            f"{row['atomic_mass']:<12} isotopes={row['isotopes']}"
        )


if __name__ == '__main__':
    main()
