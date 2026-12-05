"""Render the static periodic-table page.

The page is self-contained HTML: the 18-column grid is built from `table.py`,
and the property panel is plain inline JavaScript over the same element data.

    python3 core/table_page.py
"""

from __future__ import annotations

import argparse
import json
from html import escape
from pathlib import Path

try:
    from . import composition
    from . import elements as element_table
    from . import table
except ImportError:
    import composition
    import elements as element_table
    import table

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'table-dist' / 'index.html'

CATEGORY_LABELS_RU = {
    'alkali metal': 'щелочные металлы',
    'alkaline earth metal': 'щёлочноземельные металлы',
    'transition metal': 'переходные металлы',
    'post-transition metal': 'постпереходные металлы',
    'metalloid': 'металлоиды',
    'nonmetal': 'неметаллы',
    'halogen': 'галогены',
    'noble gas': 'благородные газы',
    'lanthanide': 'лантаноиды',
    'actinide': 'актиноиды',
}

PHASE_LABELS_RU = {'solid': 'твёрдое', 'liquid': 'жидкость', 'gas': 'газ'}


def _compact_number(value) -> str:
    if value is None:
        return ''
    if isinstance(value, int):
        return str(value)
    return f'{value:.6g}'


def _payload(document: dict) -> list[dict]:
    payload = []
    for element in document['elements']:
        payload.append({
            'number': element['number'],
            'symbol': element['symbol'],
            'name': element['name'],
            'nameRu': element['name_ru'],
            'mass': element['atomic_mass'],
            'category': element['category'],
            'categoryRu': CATEGORY_LABELS_RU[element['category']],
            'color': table.color(element['category']),
            'group': element['group'],
            'period': element['period'],
            'block': element['block'],
            'phase': element['phase'],
            'protons': element['protons'],
            'neutrons': element['neutrons'],
            'electrons': element['electrons'],
            'shells': element['shells'],
            'referenceIsotope': element['reference_isotope'],
            'ionization': element['first_ionization_ev'],
            'ionizationEnergies': element.get('ionization_energies_ev') or [],
            'atomicRadius': element.get('atomic_radius_pm'),
            'covalentRadius': element.get('covalent_radius_pm'),
            'vdwRadius': element.get('van_der_waals_radius_pm'),
            'ionicRadii': element.get('ionic_radii') or [],
            'oxidationStates': element.get('oxidation_states') or [],
            'affinity': element['electron_affinity_ev'],
            'electronegativity': element['electronegativity'],
            'density': element['density_g_cm3'],
            'melt': element['melt_k'],
            'boil': element['boil_k'],
            'configuration': element['electron_configuration'],
            'coulombRadiusPm': composition.coulomb_radius_pm(
                element['nuclear_charge'], element['first_ionization_ev']
            ),
            'coulombConstantEvPm': composition.COULOMB_EV_PM,
            'isotopes': [
                {
                    'massNumber': isotope['mass_number'],
                    'mass': isotope.get('mass_u'),
                    'massDefect': isotope.get('mass_defect_u'),
                    'abundance': isotope['abundance_percent'],
                    'neutrons': isotope['neutrons'],
                    'stable': isotope['stable'],
                    'halfLife': isotope['half_life'],
                    'halfLifeUnit': isotope['half_life_unit'],
                    'decayModes': isotope['decay_modes'],
                    'reference': isotope['reference'],
                }
                for isotope in element['isotopes']
            ],
        })
    return payload


GROUP_LABELS_RU = {'lanthanide': 'лантаноиды', 'actinide': 'актиноиды'}


def _cell_html(cell: dict | None) -> str:
    if cell is None:
        return ''
    column = cell['column'] + 1
    row = cell['row'] + 1
    position = f'grid-column:{column};grid-row:{row};--cat:{cell["color"]}'
    if cell['kind'] == 'placeholder':
        group = cell['category']
        label = f'{GROUP_LABELS_RU[group]} {cell["label"]}'
        return (
            f'<button type="button" class="cell placeholder" style="{position}" '
            f'data-group="{group}" aria-haspopup="dialog" '
            f'aria-label="Открыть {escape(label, quote=True)}">'
            f'<span>{escape(cell["label"])}</span></button>'
        )
    label = f"{cell['name']} · {cell['symbol']} · {cell['number']}"
    return (
        f'<button type="button" class="cell element" style="{position}" '
        f'data-number="{cell["number"]}" '
        f'aria-label="{escape(label, quote=True)}" '
        f'title="{escape(cell["name_ru"], quote=True)} — {escape(cell["name"], quote=True)}">'
        f'<span class="cell-number">{cell["number"]}</span>'
        f'<strong class="cell-symbol">{escape(cell["symbol"])}</strong>'
        f'<span class="cell-mass">{escape(_compact_number(cell["mass"]))}</span>'
        f'</button>'
    )


def _axis_html() -> str:
    groups = ''.join(
        f'<span class="axis-label group-label" style="grid-column:{group + 1};grid-row:1" '
        f'title="Группа {group}">{group}</span>'
        for group in range(1, 19)
    )
    periods = ''.join(
        f'<span class="axis-label period-label" style="grid-column:1;grid-row:{period + 1}" '
        f'title="Период {period}">{period}</span>'
        for period in range(1, 8)
    )
    f_block = (
        '<span class="axis-label period-label" style="grid-column:1;grid-row:10" '
        'title="Период 6, лантаноиды">6*</span>'
        '<span class="axis-label period-label" style="grid-column:1;grid-row:11" '
        'title="Период 7, актиноиды">7*</span>'
    )
    return groups + periods + f_block


def _grid_html(document: dict) -> str:
    return _axis_html() + ''.join(
        _cell_html(cell)
        for row in table.layout(document)
        for cell in row
    )


def _legend_html() -> str:
    return ''.join(
        f'<li style="--cat:{color}"><span class="swatch" aria-hidden="true"></span>'
        f'{escape(CATEGORY_LABELS_RU[category])}</li>'
        for category, color in table.CATEGORY_COLORS.items()
    )


def render(document: dict | None = None) -> str:
    """Return a complete HTML document for the periodic table."""
    document = document if document is not None else element_table.load()
    errors = element_table.validate(document)
    if errors:
        raise ValueError('invalid element table:\n' + '\n'.join(errors))

    payload = json.dumps(
        _payload(document), ensure_ascii=False, separators=(',', ':')
    ).replace('</', r'<\/')

    return (
        HTML_TEMPLATE
        .replace('%%TABLE%%', _grid_html(document))
        .replace('%%LEGEND%%', _legend_html())
        .replace('%%PAYLOAD%%', payload)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=element_table.DEFAULT_FILE)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    document = element_table.load(args.file)
    try:
        page = render(document)
    except ValueError as error:
        raise SystemExit(str(error)) from error

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding='utf-8')
    print(args.out)


HTML_TEMPLATE = """<!doctype html>
<html lang="ru">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="theme-color" content="#eef2f4" />
    <meta
      name="description"
      content="Периодическая таблица chem/lab: 118 элементов, 18 столбцов, масса, плотность, температуры, электроотрицательность и изотопы."
    />
    <link rel="canonical" href="https://chemlab.korgoo.kg/table/" />
    <link
      rel="icon"
      href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E"
    />
    <title>Периодическая таблица — chem/lab</title>
    <style>
      :root {
        --paper: #eef2f4;
        --paper-2: #f7f9fa;
        --ink: #0f1c2e;
        --muted: #5c6b7a;
        --line: #c6d0d8;
        --cobalt: #1f4fff;
        --sulfur: #ffd23f;
        --coral: #ff5a5f;
        --sage: #7fae9b;
        --display: 'Avenir Next Condensed', 'Arial Narrow', 'Helvetica Neue', sans-serif;
        --body: 'Avenir Next', 'Segoe UI', 'Helvetica Neue', sans-serif;
        --mono: 'SFMono-Regular', 'Roboto Mono', Consolas, monospace;
      }
      * { box-sizing: border-box; }
      html { scroll-behavior: smooth; }
      body {
        margin: 0;
        color: var(--ink);
        background:
          linear-gradient(90deg, #dbe4e9 1px, transparent 1px) 0 0 / 72px 72px,
          linear-gradient(#dbe4e9 1px, transparent 1px) 0 0 / 72px 72px,
          var(--paper);
        font-family: var(--body);
        -webkit-font-smoothing: antialiased;
      }
      a { color: inherit; }
      a:focus-visible, button:focus-visible {
        outline: 2px dashed var(--cobalt);
        outline-offset: 3px;
      }
      .top {
        position: sticky;
        top: 0;
        z-index: 20;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
        max-width: 1500px;
        margin: 0 auto;
        padding: 20px 28px;
        background: color-mix(in srgb, var(--paper) 92%, transparent);
        backdrop-filter: blur(8px);
        border-bottom: 1px solid var(--line);
      }
      .brand {
        font-family: var(--display);
        font-weight: 800;
        font-size: 30px;
        letter-spacing: -0.055em;
        text-decoration: none;
        line-height: 1;
      }
      .brand span { color: var(--cobalt); font-weight: 500; }
      .top nav {
        display: flex;
        align-items: center;
        gap: 20px;
        font-family: var(--mono);
        font-size: 11px;
        letter-spacing: 0.12em;
        text-transform: uppercase;
      }
      .top nav a {
        text-decoration: none;
        border-bottom: 1px solid transparent;
        padding-bottom: 3px;
      }
      .top nav a:hover { border-color: var(--ink); }
      .top nav .nav-cta {
        color: var(--cobalt);
        border-color: color-mix(in srgb, var(--cobalt) 35%, transparent);
      }
      .github-link {
        display: inline-flex;
        align-items: center;
        gap: 7px;
      }
      .github-mark {
        width: 14px;
        height: 14px;
        flex: 0 0 auto;
        fill: currentColor;
      }
      .top nav .nav-domain { position:relative; display:inline-block; }
      .top nav .nav-domain summary { list-style:none; cursor:pointer; padding-bottom:3px; border-bottom:1px solid transparent; color:inherit; }
      .top nav .nav-domain summary::-webkit-details-marker { display:none; }
      .top nav .nav-domain summary::after { content:'▾'; display:inline-block; margin-left:5px; font-size:8px; opacity:.55; }
      .top nav .nav-domain summary:hover, .top nav .nav-domain[open] summary { border-color:var(--ink); }
      .top nav .nav-menu { position:absolute; top:calc(100% + 9px); left:0; z-index:30; display:grid; min-width:190px; padding:7px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); box-shadow:0 12px 28px rgba(15,28,46,.14); }
      .top nav .nav-menu a { padding:7px 9px; border-bottom:0; white-space:nowrap; }
      .top nav .nav-menu a:hover { background:var(--paper); }
      @media (max-width:760px) { .top{flex-direction:column;align-items:flex-start}.top nav{width:100%;flex-direction:column;align-items:flex-start;gap:8px}.top nav .nav-domain{position:static;display:block;width:100%}.top nav .nav-menu{position:static;margin-top:4px;min-width:0;width:100%;box-shadow:none} }

      .wrap {
        max-width: 1500px;
        margin: 0 auto;
        padding: 44px 28px 64px;
      }
      .intro { max-width: 900px; }
      .eyebrow {
        margin: 0 0 14px;
        font-family: var(--mono);
        font-size: 11px;
        letter-spacing: 0.18em;
        text-transform: uppercase;
        color: var(--cobalt);
      }
      h1 {
        margin: 0;
        font-family: var(--display);
        font-size: clamp(42px, 5.4vw, 76px);
        line-height: 0.92;
        letter-spacing: -0.055em;
        font-weight: 800;
      }
      h1 em {
        font-style: normal;
        color: var(--cobalt);
        background: linear-gradient(transparent 66%, var(--sulfur) 0);
        padding: 0 0.03em;
      }
      .lede {
        max-width: 68ch;
        margin: 18px 0 0;
        font-size: 17px;
        line-height: 1.6;
        color: var(--muted);
      }
      .lede code {
        font-family: var(--mono);
        font-size: 0.85em;
      }
      .legend {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 18px;
        margin: 26px 0 18px;
        padding: 0;
        list-style: none;
        font-family: var(--mono);
        font-size: 10px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .legend li { display: inline-flex; align-items: center; }
      .swatch {
        width: 10px;
        height: 10px;
        margin-right: 7px;
        background: var(--cat);
        border-radius: 2px;
      }
      .table-scroll {
        overflow-x: auto;
        padding: 4px 4px 14px;
      }
      .periodic {
        display: grid;
        grid-template-columns: 30px repeat(18, minmax(0, 1fr));
        grid-template-rows: 22px repeat(7, minmax(58px, auto)) 18px repeat(2, minmax(58px, auto));
        gap: 5px;
        min-width: 960px;
      }
      .axis-label {
        font-family: var(--mono);
        font-size: 9px;
        font-weight: 500;
        letter-spacing: 0.04em;
        color: var(--muted);
        user-select: none;
      }
      .group-label {
        align-self: end;
        justify-self: center;
        padding-bottom: 3px;
      }
      .period-label {
        align-self: center;
        justify-self: center;
      }
      .cell {
        position: relative;
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        min-height: 58px;
        margin: 0;
        padding: 4px 5px;
        border: 1px solid color-mix(in srgb, var(--cat) 38%, var(--line));
        border-top: 3px solid var(--cat);
        border-radius: 3px;
        background: color-mix(in srgb, var(--cat) 9%, var(--paper-2));
        color: var(--ink);
        font: inherit;
        text-align: left;
        transition: transform 120ms ease, background 120ms ease, box-shadow 120ms ease;
      }
      button.cell { cursor: pointer; }
      button.cell:hover, button.cell:focus-visible {
        z-index: 2;
        background: color-mix(in srgb, var(--cat) 20%, var(--paper-2));
        transform: translateY(-2px);
        box-shadow: 3px 3px 0 color-mix(in srgb, var(--cat) 32%, transparent);
      }
      .cell-number {
        font-family: var(--mono);
        font-size: 9px;
        line-height: 1;
        color: var(--muted);
      }
      .cell-symbol {
        align-self: center;
        margin-top: 3px;
        font-family: var(--display);
        font-size: clamp(17px, 1.55vw, 25px);
        font-weight: 800;
        line-height: 1;
      }
      .cell-mass {
        align-self: center;
        margin-top: auto;
        font-family: var(--mono);
        font-size: 8px;
        line-height: 1.2;
        color: var(--muted);
      }
      .placeholder {
        justify-content: center;
        align-items: center;
        border-style: dashed;
        border-top-width: 1px;
        background: color-mix(in srgb, var(--cat) 5%, transparent);
        font-family: var(--mono);
        font-size: 9px;
        white-space: nowrap;
        color: var(--muted);
        cursor: pointer;
      }
      .placeholder:hover,
      .placeholder:focus-visible {
        background: color-mix(in srgb, var(--cat) 18%, var(--paper-2));
        border-color: var(--cat);
        color: var(--ink);
        box-shadow: 3px 3px 0 color-mix(in srgb, var(--cat) 26%, transparent);
      }
      .note {
        margin: 10px 0 0;
        font-family: var(--mono);
        font-size: 10px;
        letter-spacing: 0.06em;
        color: var(--muted);
      }
      footer {
        max-width: 1500px;
        margin: 0 auto;
        padding: 22px 28px 40px;
        border-top: 1px solid var(--line);
        display: flex;
        justify-content: space-between;
        gap: 18px;
        font-family: var(--mono);
        font-size: 10px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--muted);
      }
      footer nav { display: flex; gap: 18px; }
      footer a { text-decoration: none; border-bottom: 1px solid var(--line); }
      .panel {
        width: min(760px, calc(100vw - 28px));
        max-height: min(86vh, 900px);
        margin: auto;
        padding: 0;
        border: 1px solid var(--ink);
        border-radius: 4px;
        background: var(--paper-2);
        color: var(--ink);
        box-shadow: 16px 16px 0 color-mix(in srgb, var(--cobalt) 18%, transparent);
      }
      .panel::backdrop {
        background: color-mix(in srgb, var(--ink) 58%, transparent);
        backdrop-filter: blur(3px);
      }
      .panel-shell { position: relative; }
      .panel-close {
        position: absolute;
        top: 10px;
        right: 12px;
        z-index: 2;
        width: 34px;
        height: 34px;
        padding: 0;
        border: 1px solid var(--line);
        border-radius: 2px;
        background: var(--paper);
        color: var(--ink);
        font-size: 20px;
        line-height: 1;
        cursor: pointer;
      }
      .panel-close:hover { background: var(--ink); color: var(--paper); }
      .panel-body {
        max-height: min(86vh, 900px);
        overflow-y: auto;
        padding: 28px 30px 34px;
      }
      .panel-head {
        display: flex;
        align-items: center;
        gap: 18px;
        padding-bottom: 20px;
        border-bottom: 3px solid var(--cat);
      }
      .panel-number {
        font-family: var(--mono);
        font-size: 11px;
        color: var(--muted);
      }
      .panel-symbol {
        font-family: var(--display);
        font-size: 66px;
        font-weight: 800;
        line-height: 1;
        letter-spacing: -0.04em;
        color: var(--cat);
      }
      .panel-names h2 {
        margin: 0;
        font-family: var(--display);
        font-size: 36px;
        line-height: 1;
        letter-spacing: -0.03em;
      }
      .panel-names p {
        margin: 8px 0 0;
        font-family: var(--mono);
        font-size: 10px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .facts {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 1px;
        margin: 22px 0 26px;
        padding: 0;
        border: 1px solid var(--line);
        background: var(--line);
      }
      .facts div { background: var(--paper-2); padding: 10px 12px; }
      .facts dt {
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .facts dd {
        margin: 5px 0 0;
        font-size: 15px;
        line-height: 1.3;
      }
      .panel-body h3 {
        margin: 0 0 10px;
        font-family: var(--mono);
        font-size: 10px;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .panel-body h3 span { color: var(--cobalt); }
      .isotopes {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 7px 20px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .isotopes li {
        padding-bottom: 6px;
        border-bottom: 1px dotted var(--line);
        font-family: var(--mono);
        font-size: 10px;
        line-height: 1.5;
        color: var(--muted);
      }
      .isotopes strong { color: var(--ink); }
      .isotopes em {
        font-style: normal;
        color: var(--cobalt);
        text-transform: uppercase;
        letter-spacing: 0.06em;
      }
      .isotopes .decay { color: var(--ink); }
      .group-panel { width: min(880px, calc(100vw - 28px)); }
      .group-head {
        padding-bottom: 16px;
        margin-bottom: 18px;
        border-bottom: 3px solid var(--cat);
      }
      .group-head h2 {
        margin: 0;
        font-family: var(--display);
        font-size: 42px;
        line-height: 1;
        letter-spacing: -0.04em;
      }
      .group-head p {
        margin: 9px 0 0;
        font-family: var(--mono);
        font-size: 10px;
        line-height: 1.6;
        letter-spacing: 0.04em;
        color: var(--muted);
      }
      .group-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
        gap: 7px;
      }
      .group-item {
        display: grid;
        grid-template-columns: 58px minmax(0, 1fr);
        grid-template-areas:
          'symbol number'
          'symbol name'
          'symbol mass';
        align-items: center;
        gap: 1px 8px;
        padding: 7px 10px;
        border: 1px solid color-mix(in srgb, var(--cat) 38%, var(--line));
        border-top: 3px solid var(--cat);
        border-radius: 3px;
        background: color-mix(in srgb, var(--cat) 8%, var(--paper-2));
        color: var(--ink);
        text-align: left;
        cursor: pointer;
      }
      .group-item:hover,
      .group-item:focus-visible {
        background: color-mix(in srgb, var(--cat) 20%, var(--paper-2));
        transform: translateY(-1px);
        box-shadow: 3px 3px 0 color-mix(in srgb, var(--cat) 30%, transparent);
      }
      .group-number {
        grid-area: number;
        font-family: var(--mono);
        font-size: 9px;
        color: var(--muted);
      }
      .group-symbol {
        grid-area: symbol;
        font-family: var(--display);
        font-size: 32px;
        font-weight: 800;
        line-height: 1;
        letter-spacing: -0.03em;
      }
      .group-name {
        grid-area: name;
        overflow: hidden;
        font-size: 12px;
        line-height: 1.2;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .group-mass {
        grid-area: mass;
        font-family: var(--mono);
        font-size: 8px;
        color: var(--muted);
      }
      .coulomb { margin: 26px 0 0; }
      .coulomb .caption {
        margin: 7px 0 0;
        font-family: var(--mono);
        font-size: 9px;
        line-height: 1.6;
        color: var(--muted);
      }
      .well {
        display: block;
        width: 100%;
        height: auto;
        border: 1px solid var(--line);
        background: color-mix(in srgb, var(--cat) 4%, var(--paper));
      }
      .well .axis { stroke: var(--line); stroke-width: 1; }
      .well .level { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 4 4; }
      .well .radius { stroke: var(--cobalt); stroke-width: 1; }
      .well .curve { fill: none; stroke: var(--cat); stroke-width: 2; }
      .well text {
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.04em;
        fill: var(--muted);
      }
      .trends { margin-top: 18px; }
      .trend-controls {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin: 8px 0;
      }
      .trend-controls select {
        padding: 5px 7px;
        border: 1px solid var(--line);
        border-radius: 2px;
        background: var(--paper);
        color: var(--ink);
        font-family: var(--mono);
        font-size: 9px;
      }
      .trend-chart {
        display: block;
        width: 100%;
        height: auto;
        border: 1px solid var(--line);
        background: color-mix(in srgb, var(--cat) 4%, var(--paper));
      }
      .trend-chart .grid { stroke: var(--line); stroke-width: 0.8; }
      .trend-chart .line { fill: none; stroke: var(--cat); stroke-width: 2; }
      .trend-chart .dot { fill: var(--paper); stroke: var(--cat); stroke-width: 1.4; }
      .trend-chart .current { fill: var(--sulfur); stroke: var(--ink); stroke-width: 1.6; }
      .trend-chart text {
        font-family: var(--mono);
        font-size: 8px;
        fill: var(--muted);
      }
      @media (max-width: 760px) {
        .top { padding: 16px 18px; align-items: flex-start; flex-direction: column; }
        .wrap { padding: 30px 18px 48px; }
        .panel-body { padding: 22px 18px 26px; }
        .panel-symbol { font-size: 52px; }
        .panel-names h2 { font-size: 28px; }
        footer { padding: 18px; flex-direction: column; }
      }
      @media (prefers-reduced-motion: reduce) {
        html { scroll-behavior: auto; }
        * { transition: none !important; }
      }
    </style>
  </head>
  <body>
    <header class="top">
      <a class="brand" href="../">chem<span>/lab</span></a>
      <nav class="domain-nav" aria-label="Домены">
        <details class="nav-domain">
          <summary>Химия</summary>
          <div class="nav-menu">
            <a href="../table/">Таблица</a>
            <a href="../catalog/">3D-каталог</a>
            <a href="../reactions/">Реакции</a>
            <a href="../pharma/">Фарма</a>
          </div>
        </details>
        <details class="nav-domain">
          <summary>Биология</summary>
          <div class="nav-menu">
            <a href="../proteins/">Белки</a>
            <a href="../proton-channels/">Протоны</a>
            <a href="../peptides/">Пептиды</a>
            <a href="../biopolymers/">Биополимеры</a>
            <a href="../polysaccharides/">Полисахариды</a>
            <a href="../geometry/">Геометрия</a>
          </div>
        </details>
        <details class="nav-domain">
          <summary>Физика</summary>
          <div class="nav-menu">
            <a href="../particles/">Частицы</a>
            <a href="../standard-model/">Стандартная модель</a>
            <a href="../constants/">Константы</a>
            <a href="../qcd/">КХД</a>
            <a href="../maxwell/">Максвелл</a>
            <a href="../neutrinos/">Нейтрино</a>
            <a href="../orbits/">Орбиты</a>
            <a href="../semiconductors/">Полупроводники</a>
          </div>
        </details>
        <details class="nav-domain">
          <summary>Космология</summary>
          <div class="nav-menu">
            <a href="../cosmology/">Космология</a>
          </div>
        </details>
        <a class="nav-cta github-link" href="https://github.com/maliqq/chemlab"><svg class="github-mark" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>GitHub</a>
      </nav>
    </header>

    <main class="wrap">
      <section class="intro">
        <p class="eyebrow">ELEMENTS / 118</p>
        <h1>Периодическая <em>таблица</em>.</h1>
        <p class="lede">
          18 столбцов, 10 строк, 118 элементов. Нажмите на ячейку, чтобы увидеть
          массу, плотность, температуры, электроотрицательность, оболочки и
          изотопы. Данные — <code>elements.yml</code>; позиции — <code>xpos</code>
          и <code>ypos</code>.
        </p>
        <noscript>
          <p class="note">Свойства элемента открываются при включённом JavaScript.</p>
        </noscript>
      </section>

      <ul class="legend" aria-label="Категории элементов">%%LEGEND%%</ul>

      <section id="table">
        <div class="table-scroll">
          <div class="periodic" aria-label="Периодическая таблица элементов">
            %%TABLE%%
          </div>
        </div>
        <p class="note">
          Сверху — группы 1–18, слева — периоды 1–7. Лантаноиды и актиноиды
          (6* и 7*) вынесены в строки 9–10, столбцы 3–17.
        </p>
      </section>
    </main>

    <footer>
      <div><strong>chem/lab</strong> · 118 элементов · 18 × 10</div>
      <nav aria-label="Ссылки">
        <a href="../">chem/lab</a>
        <a href="../catalog/">3D-каталог</a>
        <a class="github-link" href="https://github.com/maliqq/chemlab">
          <svg class="github-mark" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>
          GitHub
        </a>
      </nav>
    </footer>

    <dialog id="element-panel" class="panel" aria-labelledby="panel-title">
      <div class="panel-shell">
        <button id="panel-close" class="panel-close" type="button" aria-label="Закрыть">×</button>
        <div class="panel-body"></div>
      </div>
    </dialog>

    <dialog id="group-panel" class="panel group-panel" aria-labelledby="group-title">
      <div class="panel-shell">
        <button id="group-close" class="panel-close" type="button" aria-label="Закрыть">×</button>
        <div class="panel-body group-body"></div>
      </div>
    </dialog>

    <script>
      const ELEMENTS = %%PAYLOAD%%;
      const byNumber = new Map(ELEMENTS.map((element) => [String(element.number), element]));
      const dialog = document.querySelector('#element-panel');
      const body = dialog.querySelector('.panel-body');
      const groupDialog = document.querySelector('#group-panel');
      const groupBody = groupDialog.querySelector('.group-body');
      const GROUPS = {
        lanthanide: {
          title: 'Лантаноиды',
          range: '57–71',
          from: 57,
          to: 71,
          note: '15 элементов, вынесенных в строку 9. Нажмите на элемент, чтобы открыть его свойства.'
        },
        actinide: {
          title: 'Актиноиды',
          range: '89–103',
          from: 89,
          to: 103,
          note: '15 элементов, вынесенных в строку 10. Нажмите на элемент, чтобы открыть его свойства.'
        }
      };
      const PHASES = { solid: 'твёрдое', liquid: 'жидкость', gas: 'газ' };
      const UNITS = {
        sec: 'с', msec: 'мс', minute: 'мин', hour: 'ч', day: 'сут',
        year: 'лет', kyear: 'тыс. лет', Myear: 'млн лет', Gyear: 'млрд лет',
        Tyear: 'трлн лет', Pyear: '10¹⁵ лет', Eyear: '10¹⁸ лет',
        Zyear: '10²¹ лет', Yyear: '10²⁴ лет'
      };
      const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
      })[character]);
      const fmt = (value, digits = 6) => {
        if (value === null || value === undefined) return '—';
        if (typeof value === 'number') {
          if (Number.isInteger(value)) return String(value);
          return String(Number(value.toPrecision(digits)));
        }
        return String(value);
      };
      const fact = (label, value) =>
        '<div><dt>' + escapeHtml(label) + '</dt><dd>' + value + '</dd></div>';
      const chartSvg = (element) => {
        if (element.ionization === null || element.coulombRadiusPm === null) {
          return '<p class="caption">Нет измеренной первой энергии ионизации, ' +
            'поэтому кулоновская яма не сравнивается.</p>';
        }
        const K = element.coulombConstantEvPm;
        const z = element.protons;
        const energy = element.ionization;
        const radius = element.coulombRadiusPm;
        const xMax = radius * 1.8;
        const yMax = energy * 1.6;
        const width = 640;
        const height = 240;
        const left = 46;
        const right = 18;
        const top = 14;
        const bottom = 30;
        const plotWidth = width - left - right;
        const plotHeight = height - top - bottom;
        const sx = (r) => left + (r / xMax) * plotWidth;
        const sy = (v) => top + ((0 - Math.max(-yMax, Math.min(0, v))) / yMax) * plotHeight;
        let path = '';
        const steps = 160;
        for (let index = 1; index <= steps; index += 1) {
          const r = (xMax * index) / steps;
          const v = -(K * z) / r;
          path += (index === 1 ? 'M' : 'L') + sx(r).toFixed(1) + ',' + sy(v).toFixed(1);
        }
        const levelY = sy(-energy).toFixed(1);
        const radiusX = sx(radius).toFixed(1);
        return '<svg class="well" viewBox="0 0 ' + width + ' ' + height + '" ' +
          'role="img" aria-label="Кулоновская яма и первая ионизация">' +
          '<line class="axis" x1="' + left + '" y1="' + sy(0).toFixed(1) +
            '" x2="' + (width - right) + '" y2="' + sy(0).toFixed(1) + '"/>' +
          '<line class="level" x1="' + left + '" y1="' + levelY +
            '" x2="' + (width - right) + '" y2="' + levelY + '"/>' +
          '<line class="radius" x1="' + radiusX + '" y1="' + top +
            '" x2="' + radiusX + '" y2="' + (height - bottom) + '"/>' +
          '<path class="curve" d="' + path + '"/>' +
          '<text x="' + left + '" y="' + (height - 8) + '">0</text>' +
          '<text x="' + (width - right) + '" y="' + (height - 8) +
            '" text-anchor="end">r, пм</text>' +
          '<text x="' + left + '" y="' + (Number(levelY) - 5) +
            '">−Eион = −' + fmt(energy, 4) + ' эВ</text>' +
          '<text x="' + (Number(radiusX) + 6) + '" y="' + (top + 12) +
            '">r_c = ' + fmt(radius, 4) + ' пм</text>' +
          '</svg>' +
          '<p class="caption">V(r) = −kZe²/r без экранирования; Z = ' + z +
          '. Горизонталь — измеренная первая ионизация, вертикаль — радиус, ' +
          'где |V(r)| равна ей.</p>';
      };
      const TREND_PROPERTIES = {
        atomicRadius: ['Атомный радиус', 'пм'],
        covalentRadius: ['Ковалентный радиус', 'пм'],
        ionization: ['Первая ионизация', 'эВ'],
        electronegativity: ['Электроотрицательность', ''],
        mass: ['Атомная масса', 'а.е.м.']
      };
      const trendSvg = (element) => {
        const property = body.querySelector('#trend-property')?.value || 'atomicRadius';
        const axis = body.querySelector('#trend-axis')?.value || 'group';
        let members = ELEMENTS.filter((candidate) => axis === 'group'
          ? candidate.group === element.group && candidate.group > 0
          : candidate.period === element.period);
        members = members
          .filter((candidate) => typeof candidate[property] === 'number' &&
            Number.isFinite(candidate[property]))
          .sort((a, b) => axis === 'group' ? a.period - b.period : a.group - b.group);
        const [title, unit] = TREND_PROPERTIES[property] || TREND_PROPERTIES.atomicRadius;
        if (members.length < 2) {
          return '<p class="caption">Для этого элемента нет ряда из двух значений.</p>';
        }
        const W = 360, H = 190, L = 48, R = 16, T = 20, B = 34;
        const values = members.map((candidate) => candidate[property]);
        const low = Math.min(...values);
        const high = Math.max(...values);
        const span = high - low || 1;
        const x = (index) => L + (index / (members.length - 1)) * (W - L - R);
        const y = (value) => T + (1 - (value - low) / span) * (H - T - B);
        const points = members.map((candidate, index) =>
          x(index).toFixed(1) + ',' + y(candidate[property]).toFixed(1)).join(' ');
        const grids = [0, 0.5, 1].map((share) => {
          const gy = T + share * (H - T - B);
          return '<line class="grid" x1="' + L + '" y1="' + gy +
            '" x2="' + (W - R) + '" y2="' + gy + '"/>';
        }).join('');
        const dots = members.map((candidate, index) =>
          '<circle class="' + (candidate.number === element.number ? 'current' : 'dot') +
            '" cx="' + x(index).toFixed(1) + '" cy="' + y(candidate[property]).toFixed(1) +
            '" r="' + (candidate.number === element.number ? 4 : 2.5) + '"/>').join('');
        const labels = members.map((candidate, index) =>
          '<text x="' + x(index).toFixed(1) + '" y="' + (H - 18) +
            '" text-anchor="middle">' + (axis === 'group' ? candidate.period : candidate.group) +
          '</text>').join('');
        return '<text x="' + L + '" y="14">' + title + (unit ? ', ' + unit : '') +
          '</text>' +
          '<text x="' + (W - R) + '" y="14" text-anchor="end">' +
            (axis === 'group' ? 'период' : 'группа') + '</text>' +
          grids +
          '<polyline class="line" points="' + points + '"/>' + dots + labels +
          '<text x="8" y="' + (T + 4) + '">' + fmt(high, 5) + '</text>' +
          '<text x="8" y="' + (H - B) + '">' + fmt(low, 5) + '</text>';
      };
      const isotopeItems = (element) => element.isotopes.map((isotope) => {
        const bits = ['<strong>' + isotope.massNumber + '</strong>'];
        if (isotope.mass !== null && isotope.mass !== undefined) {
          bits.push('m = ' + fmt(isotope.mass, 8) + ' u');
        }
        if (isotope.massDefect !== null && isotope.massDefect !== undefined) {
          bits.push('Δm = ' + fmt(isotope.massDefect, 5) + ' u');
        }
        if (isotope.abundance !== null && isotope.abundance !== undefined) {
          bits.push(fmt(isotope.abundance, 4) + ' %');
        }
        if (isotope.stable) {
          bits.push('стабилен');
        } else if (isotope.halfLife !== null) {
          bits.push('T½ ' + fmt(isotope.halfLife, 4) + ' ' + (UNITS[isotope.halfLifeUnit] || isotope.halfLifeUnit));
        }
        if (isotope.reference) bits.push('<em>опорный</em>');
        if (isotope.decayModes.length) {
          bits.push('<span class="decay">' + isotope.decayModes.map(escapeHtml).join(' · ') + '</span>');
        }
        return '<li>' + bits.join(' ') + '</li>';
      }).join('');
      const render = (element) => {
        body.innerHTML =
          '<header class="panel-head" style="--cat:' + escapeHtml(element.color) + '">' +
            '<span class="panel-number">№ ' + element.number + '</span>' +
            '<span class="panel-symbol">' + escapeHtml(element.symbol) + '</span>' +
            '<div class="panel-names"><h2 id="panel-title">' + escapeHtml(element.nameRu) + '</h2>' +
            '<p>' + escapeHtml(element.name) + ' · ' + escapeHtml(element.categoryRu) + '</p></div>' +
          '</header>' +
          '<dl class="facts">' +
            fact('Атомная масса, а. е. м.', fmt(element.mass)) +
            fact('Плотность, г/см³', fmt(element.density)) +
            fact('Плавление, K', fmt(element.melt)) +
            fact('Кипение, K', fmt(element.boil)) +
            fact('Электроотрицательность', fmt(element.electronegativity)) +
            fact('Первая ионизация, эВ', fmt(element.ionization)) +
            fact('Ионизация 1 / 2 / 3, эВ',
              (element.ionizationEnergies || []).slice(0, 3).map((value) => fmt(value, 5)).join(' / ') || '—') +
            fact('Атомный / ковалентный радиус, пм',
              fmt(element.atomicRadius) + ' / ' + fmt(element.covalentRadius)) +
            fact('Ионные радиусы',
              (element.ionicRadii || []).slice(0, 3).map((ion) =>
                (ion.charge > 0 ? '+' : '') + ion.charge + ' ' +
                (ion.coordination || '—') + ': ' + fmt(ion.radius_pm, 4) + ' пм').join(' · ') || '—') +
            fact('Степени окисления',
              (element.oxidationStates || []).join(' · ') || '—') +
            fact('Сродство к электрону, эВ', fmt(element.affinity)) +
            fact('Оболочки', element.shells.join(' · ')) +
            fact('Конфигурация', escapeHtml(element.configuration)) +
            fact('Фаза', escapeHtml(PHASES[element.phase] || element.phase)) +
            fact('Группа / период / блок', element.group + ' · ' + element.period + ' · ' + escapeHtml(element.block)) +
            fact('Протоны / нейтроны / электроны', element.protons + ' · ' + element.neutrons + ' · ' + element.electrons) +
          '</dl>' +
          '<section class="coulomb" style="--cat:' + escapeHtml(element.color) + '">' +
            '<h3>Кулоновская яма</h3>' +
            chartSvg(element) +
          '</section>' +
          '<section class="trends" style="--cat:' + escapeHtml(element.color) + '">' +
            '<h3>Периодический тренд</h3>' +
            '<div class="trend-controls">' +
              '<select id="trend-property">' +
                '<option value="atomicRadius">атомный радиус</option>' +
                '<option value="covalentRadius">ковалентный радиус</option>' +
                '<option value="ionization">первая ионизация</option>' +
                '<option value="electronegativity">электроотрицательность</option>' +
                '<option value="mass">атомная масса</option>' +
              '</select>' +
              '<select id="trend-axis">' +
                '<option value="group">по группе</option>' +
                '<option value="period">по периоду</option>' +
              '</select>' +
            '</div>' +
            '<svg id="trend-chart" class="trend-chart" viewBox="0 0 360 190"></svg>' +
          '</section>' +
          '<h3>Изотопы <span>' + element.isotopes.length + '</span></h3>' +
          '<ul class="isotopes">' + isotopeItems(element) + '</ul>';
        dialog.showModal();
        const trendProperty = body.querySelector('#trend-property');
        const trendAxis = body.querySelector('#trend-axis');
        const drawTrend = () => {
          body.querySelector('#trend-chart').innerHTML = trendSvg(element);
        };
        if (trendProperty && trendAxis) {
          trendProperty.onchange = drawTrend;
          trendAxis.onchange = drawTrend;
          drawTrend();
        }
      };
      const openGroup = (key) => {
        const group = GROUPS[key];
        if (!group) return;
        const members = ELEMENTS.filter(
          (element) => element.number >= group.from && element.number <= group.to
        );
        const color = members.length ? members[0].color : '#8c6d46';
        const items = members.map((element) =>
          '<button type="button" class="group-item" data-number="' + element.number + '" ' +
            'style="--cat:' + escapeHtml(element.color) + '">' +
            '<span class="group-symbol">' + escapeHtml(element.symbol) + '</span>' +
            '<span class="group-number">№ ' + element.number + '</span>' +
            '<span class="group-name">' + escapeHtml(element.nameRu) + '</span>' +
            '<span class="group-mass">' + fmt(element.mass) + '</span>' +
          '</button>'
        ).join('');
        groupBody.innerHTML =
          '<header class="group-head" style="--cat:' + escapeHtml(color) + '">' +
            '<p class="eyebrow">f-БЛОК · ' + group.range + '</p>' +
            '<h2 id="group-title">' + group.title + '</h2>' +
            '<p>' + group.note + '</p>' +
          '</header>' +
          '<div class="group-grid">' + items + '</div>';
        groupDialog.showModal();
      };
      document.querySelectorAll('.cell.element').forEach((button) => {
        button.addEventListener('click', () => {
          const element = byNumber.get(button.dataset.number);
          if (element) render(element);
        });
      });
      document.querySelectorAll('.cell.placeholder').forEach((button) => {
        button.addEventListener('click', () => openGroup(button.dataset.group));
      });
      groupBody.addEventListener('click', (event) => {
        const button = event.target.closest('.group-item');
        if (!button) return;
        const element = byNumber.get(button.dataset.number);
        if (!element) return;
        groupDialog.close();
        render(element);
      });
      document.querySelector('#panel-close').addEventListener('click', () => dialog.close());
      document.querySelector('#group-close').addEventListener('click', () => groupDialog.close());
      dialog.addEventListener('click', (event) => {
        if (event.target === dialog) dialog.close();
      });
      groupDialog.addEventListener('click', (event) => {
        if (event.target === groupDialog) groupDialog.close();
      });
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
