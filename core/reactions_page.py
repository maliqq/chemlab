"""Render the static reaction catalog for the chemlab site.

Every card is one balanced record from `reactions.yml`: inputs, outputs, the
enthalpy in joules, the catalyst and the derived equation.

    python3 core/reactions_page.py
"""

from __future__ import annotations

import argparse
import json
from html import escape
from pathlib import Path

try:
    from . import electrochemistry, reactions
except ImportError:
    import electrochemistry
    import reactions

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'reactions-dist' / 'index.html'

KIND_RU = {
    'exothermic': 'экзотермическая',
    'endothermic': 'эндотермическая',
    'thermoneutral': 'нейтральная',
}
KIND_COLOR = {
    'exothermic': '#ff5a5f',
    'endothermic': '#1f4fff',
    'thermoneutral': '#7fae9b',
}


def _joules(value: float) -> str:
    return f'{value:,.0f}'.replace(',', ' ')


def _mass(value: float) -> str:
    return f'{value:.3f}'


def _number(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f'{value:.1f}'


def _side_html(items: list[dict]) -> str:
    rows = []
    for item in items:
        rows.append(
            '<li>'
            f'<span class="coef">{item["coefficient"]}×</span>'
            f'<strong>{escape(item["formula"])}</strong>'
            f'<span class="molecule">{escape(item["name_ru"])}</span>'
            f'<span class="amount">{_mass(item["total_mass"])} g</span>'
            '</li>'
        )
    return ''.join(rows)


def _reaction_card(row: dict) -> str:
    kind = row['energy_kind']
    color = KIND_COLOR[kind]
    catalyst = row['catalyst']
    search = ' '.join(
        [
            row['id'],
            row['name'],
            row['name_ru'],
            row['display_equation'],
            kind,
            catalyst or '',
            ' '.join(
                item['formula'] + ' ' + item['name_ru']
                for item in row['inputs'] + row['outputs']
            ),
        ]
    ).lower()
    note = (
        f'<p class="note">{escape(row["note"])}</p>' if row['note'] else ''
    )
    catalyst_text = (
        f'Катализатор: {escape(catalyst)}'
        if catalyst
        else 'Без катализатора'
    )
    return (
        f'<article class="reaction" data-kind="{kind}" '
        f'data-catalyst="{1 if catalyst else 0}" '
        f'data-search="{escape(search, quote=True)}" '
        f'style="--energy:{color}">'
        '<header class="reaction-head">'
        '<div>'
        f'<p class="eyebrow">{escape(row["name"])}</p>'
        f'<h2>{escape(row["name_ru"])}</h2>'
        f'<p class="reaction-id">{escape(row["id"])}</p>'
        '</div>'
        f'<div class="energy"><strong>{_number(row["energy_kj"])}</strong>'
        f'<span>кДж</span><em>{KIND_RU[kind]}</em></div>'
        '</header>'
        f'<p class="equation">{escape(row["display_equation"])}</p>'
        '<div class="sides">'
        f'<section><h3>Входы</h3><ul>{_side_html(row["inputs"])}</ul></section>'
        f'<section><h3>Выходы</h3><ul>{_side_html(row["outputs"])}</ul></section>'
        '</div>'
        '<footer class="reaction-foot">'
        f'<span>масса {_mass(row["mass_in"])} g</span>'
        f'<span>{_joules(row["energy_j"])} Дж</span>'
        f'<span class="catalyst">{catalyst_text}</span>'
        '</footer>'
        f'{note}'
        '</article>'
    )


def render(entries: list[dict] | None = None) -> str:
    """Return a complete HTML document for the reaction catalog."""
    entries = entries if entries is not None else reactions.load()
    errors = reactions.validate(entries)
    if errors:
        raise ValueError('invalid reactions:\n' + '\n'.join(errors))
    rows = reactions.report(entries)

    exothermic = sum(row['energy_kind'] == 'exothermic' for row in rows)
    endothermic = sum(row['energy_kind'] == 'endothermic' for row in rows)
    catalyzed = sum(bool(row['catalyst']) for row in rows)
    cards = ''.join(_reaction_card(row) for row in rows)
    kinetic_rows = [row for row in rows if row.get('activation_energy_kj') is not None]
    half_options = ''.join(
        f'<option value="{key}">{escape(value["label"])}</option>'
        for key, value in electrochemistry.HALF_REACTIONS.items()
    )
    potential_rows = ''.join(
        f'<tr><td>{escape(value["label"])}</td><td>{value["e0"]:+.3f}</td><td>{value["n"]}</td></tr>'
        for value in electrochemistry.HALF_REACTIONS.values()
    )
    potential_payload = json.dumps(
        [
            {'id': key, 'label': value['label'], 'e0': value['e0'], 'n': value['n']}
            for key, value in electrochemistry.HALF_REACTIONS.items()
        ],
        ensure_ascii=False,
        separators=(',', ':'),
    )
    metal_options = ''.join(
        f'<option value="{key}">{name}</option>'
        for key, (name, *_rest) in {
            'Ag': ('Ag', 107.8682, 1),
            'Cu': ('Cu', 63.546, 2),
            'Zn': ('Zn', 65.38, 2),
        }.items()
    )
    kinetic_options = ''.join(
        f'<option value="{index}">{escape(row["name_ru"])}</option>'
        for index, row in enumerate(kinetic_rows)
    )
    thermo_rows = [row for row in rows if row.get('entropy_j_k') is not None]
    thermo_options = ''.join(
        f'<option value="{index}">{escape(row["name_ru"])}</option>'
        for index, row in enumerate(thermo_rows)
    )
    thermo_payload = json.dumps(
        [
            {
                'id': row['id'],
                'name_ru': row['name_ru'],
                'energy_kj': row['energy_kj'],
                'entropy_j_k': row['entropy_j_k'],
                'delta_n_gas': reactions.delta_n_gas(row),
            }
            for row in thermo_rows
        ],
        ensure_ascii=False,
        separators=(',', ':'),
    )
    kinetic_payload = json.dumps(
        [
            {
                'id': row['id'],
                'name_ru': row['name_ru'],
                'activation_energy_kj': row['activation_energy_kj'],
                'catalyzed_activation_energy_kj': row.get('catalyzed_activation_energy_kj'),
                'prefactor_per_s': row.get('prefactor_per_s') or 1.0e13,
                'orders': row.get('orders') or {},
                'energy_kj': row['energy_kj'],
            }
            for row in kinetic_rows
        ],
        ensure_ascii=False,
        separators=(',', ':'),
    )

    return (
        HTML_TEMPLATE
        .replace('%%CARDS%%', cards)
        .replace('%%COUNT%%', str(len(rows)))
        .replace('%%EXO%%', str(exothermic))
        .replace('%%ENDO%%', str(endothermic))
        .replace('%%CATALYZED%%', str(catalyzed))
        .replace('%%KIN_OPTIONS%%', kinetic_options)
        .replace('%%KINETICS%%', kinetic_payload)
        .replace('%%THERMO_OPTIONS%%', thermo_options)
        .replace('%%THERMO%%', thermo_payload)
        .replace('%%CATHODE_OPTIONS%%', half_options)
        .replace('%%ANODE_OPTIONS%%', half_options)
        .replace('%%POTENTIAL_ROWS%%', potential_rows)
        .replace('%%POTENTIALS%%', potential_payload)
        .replace('%%METAL_OPTIONS%%', metal_options)
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, default=reactions.DEFAULT_FILE)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    entries = reactions.load(args.file)
    try:
        page = render(entries)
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
      content="chem/lab · каталог простых реакций: входы, выходы, энергия в джоулях и катализаторы."
    />
    <link rel="canonical" href="https://chemlab.korgoo.kg/reactions/" />
    <link
      rel="icon"
      href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E"
    />
    <title>Реакции — chem/lab</title>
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
        --display: 'Avenir Next Condensed', 'Arial Narrow', 'Helvetica Neue',
          sans-serif;
        --body: 'Avenir Next', 'Segoe UI', 'Helvetica Neue', sans-serif;
        --mono: 'SFMono-Regular', 'Roboto Mono', Consolas, monospace;
      }
      * { box-sizing: border-box; }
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
      button, input { font: inherit; }
      button { color: inherit; }
      a:focus-visible, button:focus-visible, input:focus-visible {
        outline: 2px dashed var(--cobalt);
        outline-offset: 3px;
      }
      .top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 24px;
        max-width: 1360px;
        margin: 0 auto;
        padding: 18px 28px;
        border-bottom: 1px solid var(--line);
        background: color-mix(in srgb, var(--paper) 92%, transparent);
        backdrop-filter: blur(8px);
      }
      .brand {
        font-family: var(--display);
        font-weight: 800;
        font-size: 30px;
        letter-spacing: -0.055em;
        line-height: 1;
        text-decoration: none;
      }
      .brand span { color: var(--cobalt); font-weight: 500; }
      .top nav {
        display: flex;
        flex-wrap: wrap;
        gap: 18px;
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
        max-width: 1360px;
        margin: 0 auto;
        padding: 42px 28px 64px;
      }
      .eyebrow {
        margin: 0 0 10px;
        font-family: var(--mono);
        font-size: 10px;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        color: var(--cobalt);
      }
      h1 {
        margin: 0;
        font-family: var(--display);
        font-size: clamp(44px, 5.6vw, 80px);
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
      .stats {
        display: flex;
        flex-wrap: wrap;
        gap: 28px;
        margin: 30px 0 0;
        padding: 16px 0 0;
        border-top: 1px solid var(--line);
      }
      .stats div { min-width: 96px; }
      .stats dt {
        font-family: var(--display);
        font-size: 34px;
        font-weight: 800;
        line-height: 1;
        letter-spacing: -0.04em;
      }
      .stats dd {
        margin: 5px 0 0;
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .controls {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;
        margin: 30px 0 14px;
      }
      .controls input {
        flex: 1 1 260px;
        height: 40px;
        padding: 0 12px;
        border: 1px solid var(--line);
        border-radius: 3px;
        background: var(--paper-2);
        color: var(--ink);
        font-family: var(--mono);
        font-size: 11px;
      }
      .filters {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
      }
      .filters button {
        min-height: 40px;
        padding: 0 10px;
        border: 1px solid var(--line);
        border-radius: 3px;
        background: var(--paper-2);
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        cursor: pointer;
      }
      .filters button:hover { border-color: var(--ink); }
      .filters button[aria-pressed='true'] {
        background: var(--ink);
        border-color: var(--ink);
        color: var(--paper-2);
      }
      .result-count {
        margin-left: auto;
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.08em;
        color: var(--muted);
      }
      .reaction-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(480px, 1fr));
        gap: 14px;
      }
      .reaction {
        display: flex;
        flex-direction: column;
        padding: 18px 20px 16px;
        border: 1px solid var(--line);
        border-top: 4px solid var(--energy);
        border-radius: 4px;
        background: var(--paper-2);
        box-shadow: 4px 4px 0 color-mix(in srgb, var(--energy) 10%, transparent);
      }
      .reaction[hidden] { display: none; }
      .reaction-head {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 18px;
      }
      .reaction-head .eyebrow {
        margin-bottom: 5px;
        color: var(--muted);
        letter-spacing: 0.1em;
      }
      .reaction-head h2 {
        margin: 0;
        font-family: var(--display);
        font-size: 30px;
        line-height: 0.95;
        letter-spacing: -0.04em;
      }
      .reaction-id {
        margin: 6px 0 0;
        font-family: var(--mono);
        font-size: 8px;
        letter-spacing: 0.06em;
        color: var(--muted);
      }
      .energy {
        flex: 0 0 auto;
        text-align: right;
        font-family: var(--mono);
      }
      .energy strong {
        display: block;
        font-family: var(--display);
        font-size: 34px;
        line-height: 0.9;
        letter-spacing: -0.03em;
        color: var(--energy);
      }
      .energy span {
        font-size: 9px;
        letter-spacing: 0.08em;
        color: var(--muted);
      }
      .energy em {
        display: block;
        margin-top: 4px;
        font-size: 8px;
        font-style: normal;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--energy);
      }
      .equation {
        margin: 16px 0 14px;
        padding: 10px 12px;
        border: 1px solid var(--line);
        border-radius: 3px;
        background: var(--paper);
        font-family: var(--mono);
        font-size: 13px;
        line-height: 1.5;
        overflow-wrap: anywhere;
      }
      .sides {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 12px;
        padding-top: 2px;
      }
      .sides h3 {
        margin: 0 0 6px;
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .sides ul {
        display: grid;
        gap: 5px;
        margin: 0;
        padding: 0;
        list-style: none;
      }
      .sides li {
        display: grid;
        grid-template-columns: 26px auto minmax(0, 1fr) auto;
        align-items: baseline;
        gap: 5px;
        padding-bottom: 4px;
        border-bottom: 1px dotted var(--line);
        font-size: 11px;
      }
      .coef {
        font-family: var(--mono);
        font-size: 9px;
        color: var(--muted);
      }
      .sides strong {
        font-family: var(--mono);
        font-size: 11px;
      }
      .molecule {
        overflow: hidden;
        color: var(--muted);
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .amount {
        font-family: var(--mono);
        font-size: 9px;
        color: var(--muted);
        white-space: nowrap;
      }
      .reaction-foot {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 14px;
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.04em;
        color: var(--muted);
      }
      .reaction-foot span {
        padding: 3px 5px;
        border: 1px solid var(--line);
        border-radius: 2px;
      }
      .reaction-foot .catalyst {
        border-color: color-mix(in srgb, var(--energy) 40%, var(--line));
        color: var(--ink);
      }
      .note {
        margin: 10px 0 0;
        font-size: 11px;
        line-height: 1.45;
        color: var(--muted);
      }
      .empty {
        padding: 24px;
        border: 1px dashed var(--line);
        font-family: var(--mono);
        font-size: 10px;
        color: var(--muted);
      }
      .kinetics { margin-top: 34px; }
      .group-head {
        display: flex;
        align-items: baseline;
        gap: 10px;
        padding-bottom: 9px;
        border-bottom: 1px solid var(--line);
      }
      .group-head h2 { margin: 0; font-family: var(--display); font-size: 28px; letter-spacing: -.03em; }
      .group-head span { font-family: var(--mono); font-size: 9px; color: var(--muted); }
      .kinetics-layout {
        display: grid;
        grid-template-columns: minmax(300px, .8fr) minmax(0, 1.2fr);
        gap: 14px;
        margin-top: 14px;
        align-items: start;
      }
      .kin-panel {
        padding: 16px;
        border: 1px solid var(--line);
        border-radius: 4px;
        background: var(--paper-2);
      }
      .kin-panel label {
        display: block;
        margin-bottom: 13px;
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: .06em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .kin-panel output { float: right; color: var(--ink); }
      .kin-panel select, .kin-panel input[type=range] {
        width: 100%;
        margin-top: 6px;
      }
      .kin-panel select {
        padding: 6px 7px;
        border: 1px solid var(--line);
        border-radius: 2px;
        background: var(--paper);
        color: var(--ink);
        font-family: var(--mono);
        font-size: 10px;
      }
      .kin-panel input[type=number] {
        width: 100%;
        margin-top: 6px;
        padding: 6px 7px;
        border: 1px solid var(--line);
        border-radius: 2px;
        background: var(--paper);
        color: var(--ink);
        font-family: var(--mono);
        font-size: 10px;
      }
      .potential-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 10px;
        background: var(--paper-2);
      }
      .potential-table th, .potential-table td {
        padding: 5px 7px;
        border: 1px solid var(--line);
        text-align: right;
      }
      .potential-table th {
        font-family: var(--mono);
        font-size: 8px;
        text-transform: uppercase;
        letter-spacing: .05em;
        color: var(--muted);
      }
      .potential-table td:first-child, .potential-table th:first-child {
        text-align: left;
      }
      .kin-panel .check {
        display: flex;
        align-items: center;
        gap: 8px;
        text-transform: none;
        letter-spacing: 0;
        font-size: 10px;
      }
      .kin-readout {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 7px;
        margin: 0;
      }
      .kin-readout div { padding: 7px 8px; border: 1px solid var(--line); border-radius: 2px; }
      .kin-readout dt {
        font-family: var(--mono);
        font-size: 8px;
        letter-spacing: .06em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .kin-readout dd { margin: 4px 0 0; font-family: var(--mono); font-size: 12px; }
      .kin-figure {
        margin: 0;
        padding: 12px;
        border: 1px solid var(--line);
        border-radius: 4px;
        background: var(--paper-2);
      }
      .kin-chart { display: block; width: 100%; height: auto; }
      .kin-chart text { font-family: var(--mono); font-size: 10px; fill: var(--muted); }
      .kin-chart .axis { stroke: var(--line); stroke-width: 1; }
      .kin-chart .level { stroke: var(--ink); stroke-width: 2; }
      .kin-chart .curve { fill: none; stroke: var(--cobalt); stroke-width: 2.5; }
      .kin-chart .peak { stroke: var(--coral); stroke-dasharray: 4 4; }
      .kin-chart .label { fill: var(--ink); font-size: 10px; }
      footer.page-foot {
        max-width: 1360px;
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
      footer.page-foot nav { display: flex; gap: 18px; }
      footer.page-foot a { text-decoration: none; border-bottom: 1px solid var(--line); }
      @media (max-width: 760px) {
        .top { padding: 15px 18px; align-items: flex-start; flex-direction: column; gap: 10px; }
        .wrap { padding: 30px 18px 48px; }
        .result-count { margin-left: 0; }
        .reaction-grid { grid-template-columns: 1fr; }
        .kinetics-layout { grid-template-columns: 1fr; }
        .reaction { padding: 15px; }
        .sides { grid-template-columns: 1fr; }
        footer.page-foot { padding: 18px; flex-direction: column; }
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
      <section>
        <p class="eyebrow">REACTIONS / %%COUNT%%</p>
        <h1>Простые <em>реакции</em>.</h1>
        <p class="lede">
          Входы и выходы из molecular DSL, энергия в джоулях и катализаторы.
          Каждая запись сбалансирована по атомам и массе.
        </p>
        <dl class="stats">
          <div><dt>%%COUNT%%</dt><dd>реакций</dd></div>
          <div><dt>%%EXO%%</dt><dd>экзотермических</dd></div>
          <div><dt>%%ENDO%%</dt><dd>эндотермических</dd></div>
          <div><dt>%%CATALYZED%%</dt><dd>с катализатором</dd></div>
        </dl>
      </section>

      <section class="kinetics" aria-labelledby="kinetics-title">
        <div class="group-head">
          <h2 id="kinetics-title">Кинетика</h2>
          <span>Аррениус · энергетический профиль</span>
        </div>
        <div class="kinetics-layout">
          <div class="kin-panel">
            <label for="kin-reaction">Реакция
              <select id="kin-reaction">%%KIN_OPTIONS%%</select>
            </label>
            <label for="kin-temp">Температура <output id="kin-temp-out">298 K</output>
              <input id="kin-temp" type="range" min="250" max="1200" step="1" value="298" />
            </label>
            <label class="check" for="kin-catalyst">
              <input id="kin-catalyst" type="checkbox" /> катализатор
            </label>
            <dl class="kin-readout">
              <div><dt>Ea</dt><dd id="kin-ea">—</dd></div>
              <div><dt>k(T)</dt><dd id="kin-k">—</dd></div>
              <div><dt>k(298)</dt><dd id="kin-k298">—</dd></div>
              <div><dt>k / k<sub>298</sub></dt><dd id="kin-ratio">—</dd></div>
              <div><dt>ΔH</dt><dd id="kin-dh">—</dd></div>
              <div><dt>Порядки</dt><dd id="kin-orders">—</dd></div>
            </dl>
          </div>
          <figure class="kin-figure">
            <svg id="kin-chart" class="kin-chart" viewBox="0 0 720 320" role="img"
              aria-label="Энергетический профиль реакции: реагенты, переходное состояние, продукты"></svg>
            <figcaption class="note">Ea — энергия активации; ΔH — энтальпия реакции. Катализатор снижает Ea, не меняя ΔH.</figcaption>
          </figure>
        </div>
      </section>

      <section class="kinetics" aria-labelledby="thermo-title">
        <div class="group-head">
          <h2 id="thermo-title">Термодинамика</h2>
          <span>ΔG = ΔH − TΔS · K<sub>eq</sub> · Ле Шателье</span>
        </div>
        <div class="kinetics-layout">
          <div class="kin-panel">
            <label for="thermo-reaction">Реакция
              <select id="thermo-reaction">%%THERMO_OPTIONS%%</select>
            </label>
            <label for="thermo-temp">Температура <output id="thermo-temp-out">298 K</output>
              <input id="thermo-temp" type="range" min="250" max="1200" step="1" value="298" />
            </label>
            <dl class="kin-readout">
              <div><dt>ΔH</dt><dd id="thermo-dh">—</dd></div>
              <div><dt>ΔS</dt><dd id="thermo-ds">—</dd></div>
              <div><dt>ΔG</dt><dd id="thermo-dg">—</dd></div>
              <div><dt>K<sub>eq</sub></dt><dd id="thermo-k">—</dd></div>
              <div><dt>Направление</dt><dd id="thermo-spontaneous">—</dd></div>
              <div><dt>Δn газа</dt><dd id="thermo-dn">—</dd></div>
              <div><dt>Температура</dt><dd id="thermo-temp-shift">—</dd></div>
              <div><dt>Давление</dt><dd id="thermo-pressure-shift">—</dd></div>
            </dl>
          </div>
          <figure class="kin-figure">
            <svg id="thermo-chart" class="kin-chart" viewBox="0 0 720 320" role="img"
              aria-label="Зависимость ΔG от температуры и точка равновесия"></svg>
            <figcaption class="note">ΔG &lt; 0 — прямое направление спонтанно; ΔG = 0 — равновесие; ΔG &gt; 0 — обратное. Наклон линии равен −ΔS.</figcaption>
          </figure>
        </div>
      </section>

      <section class="kinetics" aria-labelledby="electro-title">
        <div class="group-head">
          <h2 id="electro-title">Электрохимия</h2>
          <span>E° · Нернст · Фарадей</span>
        </div>
        <div class="kinetics-layout">
          <div class="kin-panel">
            <label for="cell-cathode">Катод (восстановление)
              <select id="cell-cathode">%%CATHODE_OPTIONS%%</select>
            </label>
            <label for="cell-anode">Анод (окисление)
              <select id="cell-anode">%%ANODE_OPTIONS%%</select>
            </label>
            <label for="cell-q">Q <output id="cell-q-out">1</output>
              <input id="cell-q" type="range" min="-3" max="3" step="0.1" value="0" />
            </label>
            <dl class="kin-readout">
              <div><dt>E°</dt><dd id="cell-e0">—</dd></div>
              <div><dt>E (Нернст)</dt><dd id="cell-e">—</dd></div>
              <div><dt>n</dt><dd id="cell-n">—</dd></div>
              <div><dt>Ячейка</dt><dd id="cell-direction">—</dd></div>
            </dl>
            <label for="faraday-charge">Заряд, Кл
              <input id="faraday-charge" type="number" min="0" step="100" value="96485" />
            </label>
            <label for="faraday-metal">Металл
              <select id="faraday-metal">%%METAL_OPTIONS%%</select>
            </label>
            <dl class="kin-readout">
              <div><dt>Осаждено</dt><dd id="faraday-mass">—</dd></div>
              <div><dt>Моль</dt><dd id="faraday-moles">—</dd></div>
            </dl>
          </div>
          <figure class="kin-figure">
            <table class="potential-table">
              <thead><tr><th>Полуреакция</th><th>E°, В</th><th>n</th></tr></thead>
              <tbody>%%POTENTIAL_ROWS%%</tbody>
            </table>
            <figcaption class="note">E° — стандартные восстановительные потенциалы при 298 K. E ячейки = E°(катод) − E°(анод); Q — отношение активностей продуктов к реагентам.</figcaption>
          </figure>
        </div>
      </section>

      <div class="controls">
        <input
          id="reaction-search"
          type="search"
          placeholder="Горение, H2O, Pt, photosynthesis…"
          autocomplete="off"
          spellcheck="false"
          aria-label="Поиск реакций"
        />
        <div class="filters" role="group" aria-label="Фильтр по энергии">
          <button type="button" data-filter="all" aria-pressed="true">Все</button>
          <button type="button" data-filter="exothermic" aria-pressed="false">Экзо</button>
          <button type="button" data-filter="endothermic" aria-pressed="false">Эндо</button>
          <button type="button" data-filter="catalyst" aria-pressed="false">С катализатором</button>
        </div>
        <span id="result-count" class="result-count">%%COUNT%% / %%COUNT%%</span>
      </div>

      <div id="reaction-grid" class="reaction-grid">%%CARDS%%</div>
      <p id="reaction-empty" class="empty" hidden>Ничего не найдено.</p>
    </main>

    <footer class="page-foot">
      <div><strong>chem/lab</strong> · реакции · джоули · катализ</div>
      <nav aria-label="Ссылки">
        <a href="../">chem/lab</a>
        <a href="../table/">таблица</a>
        <a href="../catalog/">3D-каталог</a>
        <a href="../particles/">Частицы</a>
        <a href="../standard-model/">Стандартная модель</a>
        <a href="../constants/">Константы</a>
        <a href="../proton-channels/">Протоны</a>
        <a class="github-link" href="https://github.com/maliqq/chemlab">
          <svg class="github-mark" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg>
          GitHub
        </a>
      </nav>
    </footer>

    <script>
      const search = document.querySelector('#reaction-search');
      const buttons = [...document.querySelectorAll('[data-filter]')];
      const cards = [...document.querySelectorAll('.reaction')];
      const count = document.querySelector('#result-count');
      const empty = document.querySelector('#reaction-empty');
      let filter = 'all';

      const applyFilters = () => {
        const query = search.value.trim().toLowerCase();
        let visible = 0;
        cards.forEach((card) => {
          const matchesFilter =
            filter === 'all' ||
            (filter === 'catalyst'
              ? card.dataset.catalyst === '1'
              : card.dataset.kind === filter);
          const matchesQuery = !query || card.dataset.search.includes(query);
          const show = matchesFilter && matchesQuery;
          card.hidden = !show;
          if (show) visible += 1;
        });
        count.textContent = visible + ' / ' + cards.length;
        empty.hidden = visible !== 0;
      };

      search.addEventListener('input', applyFilters);
      buttons.forEach((button) => {
        button.addEventListener('click', () => {
          filter = button.dataset.filter;
          buttons.forEach((item) => {
            item.setAttribute('aria-pressed', String(item === button));
          });
          applyFilters();
        });
      });

      const KINETICS = %%KINETICS%%;
      const GAS_R = 8.31446261815324;
      const kinSelect = document.querySelector('#kin-reaction');
      const kinTemp = document.querySelector('#kin-temp');
      const kinCatalyst = document.querySelector('#kin-catalyst');
      const kinChart = document.querySelector('#kin-chart');
      const kinFmt = (value) => {
        if (!Number.isFinite(value)) return '—';
        if (value === 0) return '0';
        if (Math.abs(value) >= 0.01 && Math.abs(value) < 1e4) return value.toFixed(3);
        return value.toExponential(2);
      };
      const drawKinetics = () => {
        const entry = KINETICS[Number(kinSelect.value)] || KINETICS[0];
        if (!entry) return;
        const temperature = Number(kinTemp.value);
        const hasCatalyst = entry.catalyzed_activation_energy_kj !== null &&
          entry.catalyzed_activation_energy_kj !== undefined;
        kinCatalyst.disabled = !hasCatalyst;
        if (!hasCatalyst) kinCatalyst.checked = false;
        const catalyzed = hasCatalyst && kinCatalyst.checked;
        const ea = catalyzed ? entry.catalyzed_activation_energy_kj : entry.activation_energy_kj;
        const k = entry.prefactor_per_s * Math.exp((-ea * 1000) / (GAS_R * temperature));
        const k298 = entry.prefactor_per_s * Math.exp((-ea * 1000) / (GAS_R * 298));
        const ratio = k / k298;
        document.querySelector('#kin-temp-out').textContent = temperature + ' K';
        document.querySelector('#kin-ea').textContent = kinFmt(ea) + ' кДж';
        document.querySelector('#kin-k').textContent = kinFmt(k) + ' с⁻¹';
        document.querySelector('#kin-k298').textContent = kinFmt(k298) + ' с⁻¹';
        document.querySelector('#kin-ratio').textContent = kinFmt(ratio);
        document.querySelector('#kin-dh').textContent = kinFmt(entry.energy_kj) + ' кДж';
        document.querySelector('#kin-orders').textContent = Object.entries(entry.orders || {})
          .map(([id, order]) => id + '^' + order).join(' · ') || '—';

        const W = 720, H = 320, L = 58, R = 20, T = 22, B = 36;
        const product = entry.energy_kj;
        const low = Math.min(0, product, ea) - 20;
        const high = Math.max(0, product, ea) + 20;
        const y = (energy) => T + (1 - (energy - low) / (high - low || 1)) * (H - T - B);
        const yR = y(0), yP = y(product), yTS = y(ea);
        const path = 'M' + L + ',' + yR +
          ' L250,' + yR + ' Q290,' + yR + ' 330,' + yTS +
          ' L410,' + yTS + ' Q450,' + yTS + ' 470,' + yP + ' L' + (W - R) + ',' + yP;
        kinChart.innerHTML =
          '<line class="axis" x1="' + L + '" y1="' + (H - B) + '" x2="' + (W - R) +
            '" y2="' + (H - B) + '"/>' +
          '<line class="axis" x1="' + L + '" y1="' + T + '" x2="' + L + '" y2="' + (H - B) + '"/>' +
          '<line class="level" x1="' + L + '" y1="' + yR + '" x2="250" y2="' + yR + '"/>' +
          '<line class="level" x1="470" y1="' + yP + '" x2="' + (W - R) + '" y2="' + yP + '"/>' +
          '<line class="peak" x1="370" y1="' + T + '" x2="370" y2="' + yTS + '"/>' +
          '<path class="curve" d="' + path + '"/>' +
          '<text x="60" y="' + (yR - 8) + '" class="label">реагенты</text>' +
          '<text x="' + (W - R) + '" y="' + (yP + 16) + '" text-anchor="end" class="label">продукты</text>' +
          '<text x="370" y="' + (yTS - 8) + '" text-anchor="middle" class="label">переходное состояние</text>' +
          '<text x="430" y="' + (yTS + 14) + '">Ea = ' + kinFmt(ea) + ' кДж</text>' +
          '<text x="520" y="' + (yP - 8) + '">ΔH = ' + kinFmt(product) + ' кДж</text>' +
          '<text x="8" y="' + (T + 6) + '">E, кДж/моль</text>';
      };
      if (kinSelect && kinTemp && kinCatalyst && kinChart) {
        kinSelect.addEventListener('change', drawKinetics);
        kinTemp.addEventListener('input', drawKinetics);
        kinCatalyst.addEventListener('change', drawKinetics);
        drawKinetics();
      }

      const THERMO = %%THERMO%%;
      const thermoSelect = document.querySelector('#thermo-reaction');
      const thermoTemp = document.querySelector('#thermo-temp');
      const thermoChart = document.querySelector('#thermo-chart');
      const drawThermo = () => {
        const entry = THERMO[Number(thermoSelect.value)] || THERMO[0];
        if (!entry) return;
        const temperature = Number(thermoTemp.value);
        const deltaG = (t) => entry.energy_kj - (t * entry.entropy_j_k) / 1000;
        const g = deltaG(temperature);
        const exponent = (-g * 1000) / (GAS_R * temperature);
        const k = exponent > 700 ? Infinity : Math.exp(exponent);
        document.querySelector('#thermo-temp-out').textContent = temperature + ' K';
        document.querySelector('#thermo-dh').textContent = kinFmt(entry.energy_kj) + ' кДж';
        document.querySelector('#thermo-ds').textContent = kinFmt(entry.entropy_j_k) + ' Дж/К';
        document.querySelector('#thermo-dg').textContent = kinFmt(g) + ' кДж';
        document.querySelector('#thermo-k').textContent = kinFmt(k);
        document.querySelector('#thermo-spontaneous').textContent =
          Math.abs(g) < 0.05 ? 'равновесие' : (g < 0 ? 'прямое, ΔG < 0' : 'обратное, ΔG > 0');
        document.querySelector('#thermo-dn').textContent = String(entry.delta_n_gas);
        document.querySelector('#thermo-temp-shift').textContent =
          entry.energy_kj < 0 ? 'нагрев → влево' :
          (entry.energy_kj > 0 ? 'нагрев → вправо' : 'почти без сдвига');
        document.querySelector('#thermo-pressure-shift').textContent =
          entry.delta_n_gas < 0 ? 'сжатие → вправо' :
          (entry.delta_n_gas > 0 ? 'сжатие → влево' : 'без сдвига');

        const W = 720, H = 320, L = 58, R = 20, T = 22, B = 36;
        const gLowT = deltaG(250), gHighT = deltaG(1200);
        const low = Math.min(0, gLowT, gHighT, g) - 20;
        const high = Math.max(0, gLowT, gHighT, g) + 20;
        const x = (t) => L + ((t - 250) / 950) * (W - L - R);
        const y = (value) => T + (1 - (value - low) / (high - low || 1)) * (H - T - B);
        const points = [];
        for (let index = 0; index <= 96; index += 1) {
          const t = 250 + (950 * index) / 96;
          points.push(x(t).toFixed(1) + ',' + y(deltaG(t)).toFixed(1));
        }
        thermoChart.innerHTML =
          '<line class="axis" x1="' + L + '" y1="' + (H - B) + '" x2="' + (W - R) +
            '" y2="' + (H - B) + '"/>' +
          '<line class="axis" x1="' + L + '" y1="' + T + '" x2="' + L + '" y2="' + (H - B) + '"/>' +
          '<line class="peak" x1="' + L + '" y1="' + y(0) + '" x2="' + (W - R) + '" y2="' + y(0) + '"/>' +
          '<polyline class="curve" points="' + points.join(' ') + '"/>' +
          '<circle class="peak" cx="' + x(temperature).toFixed(1) + '" cy="' + y(g).toFixed(1) +
            '" r="5" fill="var(--sulfur)" stroke="var(--ink)"/>' +
          '<text x="' + L + '" y="14">ΔG, кДж/моль</text>' +
          '<text x="' + (W - R) + '" y="14" text-anchor="end">T, K</text>' +
          '<text x="' + (W - R) + '" y="' + (y(0) - 6) + '" text-anchor="end">ΔG = 0</text>';
      };
      if (thermoSelect && thermoTemp && thermoChart) {
        thermoSelect.addEventListener('change', drawThermo);
        thermoTemp.addEventListener('input', drawThermo);
        drawThermo();
      }

      const POTENTIALS = %%POTENTIALS%%;
      const METALS = {
        Ag: {molar: 107.8682, n: 1},
        Cu: {molar: 63.546, n: 2},
        Zn: {molar: 65.38, n: 2}
      };
      const cellCathode = document.querySelector('#cell-cathode');
      const cellAnode = document.querySelector('#cell-anode');
      const cellQ = document.querySelector('#cell-q');
      const faradayCharge = document.querySelector('#faraday-charge');
      const faradayMetal = document.querySelector('#faraday-metal');
      const potentialById = new Map(POTENTIALS.map((entry) => [entry.id, entry]));
      const gcd = (a, b) => b === 0 ? a : gcd(b, a % b);
      const drawCell = () => {
        const cathode = potentialById.get(cellCathode.value);
        const anode = potentialById.get(cellAnode.value);
        if (!cathode || !anode) return;
        const n = (cathode.n * anode.n) / gcd(cathode.n, anode.n);
        const quotient = 10 ** Number(cellQ.value);
        const e0 = cathode.e0 - anode.e0;
        const e = e0 - (8.314462618 * 298.15 / (n * 96485.33212)) * Math.log(quotient);
        document.querySelector('#cell-q-out').textContent = quotient.toExponential(1);
        document.querySelector('#cell-e0').textContent = e0.toFixed(3) + ' В';
        document.querySelector('#cell-e').textContent = e.toFixed(3) + ' В';
        document.querySelector('#cell-n').textContent = n + ' e-';
        document.querySelector('#cell-direction').textContent = Math.abs(e) < 1e-9
          ? 'равновесие' : (e > 0 ? 'прямая, E > 0' : 'обратная, E < 0');

        const metal = METALS[faradayMetal.value];
        const chargeValue = Math.max(0, Number(faradayCharge.value) || 0);
        const moles = chargeValue / (metal.n * 96485.33212);
        document.querySelector('#faraday-mass').textContent = (moles * metal.molar).toFixed(3) + ' г';
        document.querySelector('#faraday-moles').textContent = moles.toExponential(3) + ' моль';
      };
      if (cellCathode && cellAnode && cellQ && faradayCharge && faradayMetal) {
        cellAnode.value = 'Zn';
        cellCathode.addEventListener('change', drawCell);
        cellAnode.addEventListener('change', drawCell);
        cellQ.addEventListener('input', drawCell);
        faradayCharge.addEventListener('input', drawCell);
        faradayMetal.addEventListener('change', drawCell);
        drawCell();
      }
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
