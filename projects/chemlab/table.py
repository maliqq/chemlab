"""Lay the elements out as the standard 18-column periodic table.

Positions come from `xpos`/`ypos` in `elements.yml`; this module adds the two
f-block placeholders and one stable color per category, so a renderer does not
have to repeat either decision.

    python3 projects/chemlab/table.py
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

try:
    from . import elements as element_table
except ImportError:
    import elements as element_table

ROOT = Path(__file__).resolve().parent
DEFAULT_FILE = element_table.DEFAULT_FILE

COLUMNS = 18
ROWS = 10
SEPARATOR_ROW = 8
HEX_COLOR_RE = re.compile(r'^#[0-9a-f]{6}$')

CATEGORY_COLORS = {
    'alkali metal': '#d34d40',
    'alkaline earth metal': '#d9812f',
    'transition metal': '#b8860b',
    'post-transition metal': '#7fae9b',
    'metalloid': '#159575',
    'nonmetal': '#1f4fff',
    'halogen': '#8259b5',
    'noble gas': '#b6478c',
    'lanthanide': '#8c6d46',
    'actinide': '#607d8b',
}

PLACEHOLDERS = (
    {'row': 6, 'column': 3, 'label': '57-71', 'category': 'lanthanide'},
    {'row': 7, 'column': 3, 'label': '89-103', 'category': 'actinide'},
)


class TableLayoutError(ValueError):
    """An element cannot be placed on the 18-column grid."""


def color(category: str) -> str:
    try:
        return CATEGORY_COLORS[category]
    except KeyError as error:
        raise TableLayoutError(f'no color for category {category!r}') from error


def layout(document: dict | None = None) -> list[list[dict | None]]:
    """Return 10 rows of 18 cells: elements, f-block placeholders, or ``None``."""
    document = document if document is not None else element_table.load()
    rows: list[list[dict | None]] = [[None] * COLUMNS for _ in range(ROWS)]

    for element in document['elements']:
        row = element['ypos']
        column = element['xpos']
        if not isinstance(row, int) or not 1 <= row <= ROWS:
            raise TableLayoutError(f"{element['symbol']}: ypos {row!r} is outside the grid")
        if not isinstance(column, int) or not 1 <= column <= COLUMNS:
            raise TableLayoutError(f"{element['symbol']}: xpos {column!r} is outside the grid")
        if row == SEPARATOR_ROW:
            raise TableLayoutError(
                f"{element['symbol']}: row {SEPARATOR_ROW} is the f-block separator"
            )
        if rows[row - 1][column - 1] is not None:
            raise TableLayoutError(
                f"{element['symbol']}: grid position ({column}, {row}) is already occupied"
            )
        rows[row - 1][column - 1] = {
            'kind': 'element',
            'row': row,
            'column': column,
            'number': element['number'],
            'symbol': element['symbol'],
            'name': element['name'],
            'name_ru': element['name_ru'],
            'mass': element['atomic_mass'],
            'category': element['category'],
            'color': color(element['category']),
        }

    for placeholder in PLACEHOLDERS:
        row = placeholder['row']
        column = placeholder['column']
        if rows[row - 1][column - 1] is not None:
            raise TableLayoutError(
                f"placeholder {placeholder['label']}: grid position ({column}, {row}) is occupied"
            )
        rows[row - 1][column - 1] = {
            'kind': 'placeholder',
            'row': row,
            'column': column,
            'label': placeholder['label'],
            'category': placeholder['category'],
            'color': color(placeholder['category']),
        }

    return rows


def cells(document: dict | None = None) -> list[dict]:
    """Flatten the grid to the non-empty cells, reading order."""
    return [
        cell
        for row in layout(document)
        for cell in row
        if cell is not None
    ]


def summary(document: dict | None = None) -> dict:
    placed = cells(document)
    return {
        'columns': COLUMNS,
        'rows': ROWS,
        'elements': sum(cell['kind'] == 'element' for cell in placed),
        'placeholders': sum(cell['kind'] == 'placeholder' for cell in placed),
    }


def _format_row(row: list[dict | None], width: int = 7) -> str:
    parts = []
    for cell in row:
        if cell is None:
            text = ''
        elif cell['kind'] == 'placeholder':
            text = cell['label']
        else:
            text = cell['symbol']
        parts.append(f'{text:>{width}}')
    return ''.join(parts).rstrip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=DEFAULT_FILE)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()

    document = element_table.load(args.file)
    errors = element_table.validate(document)
    if errors:
        raise SystemExit('\n'.join(errors))

    grid = layout(document)
    if args.json:
        print(json.dumps(grid, ensure_ascii=False, indent=2))
        return

    totals = summary(document)
    print(
        f"{totals['columns']} columns x {totals['rows']} rows, "
        f"{totals['elements']} elements, {totals['placeholders']} f-block placeholders"
    )
    for row_number, row in enumerate(grid, start=1):
        line = _format_row(row)
        print(f'{row_number:>2} {line}' if line else '')

    print()
    for category, value in CATEGORY_COLORS.items():
        print(f'{category:<22} {value}')


if __name__ == '__main__':
    main()
