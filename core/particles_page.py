"""Render the particle catalog and basic Feynman exchanges.

The page is static: particle cards come from `particles.yml`, diagrams from
`exchanges.yml`. The diagrams are inline SVG drawn by topology.

    python3 core/particles_page.py
"""

from __future__ import annotations

import argparse
import math
from html import escape
from pathlib import Path

try:
    from . import particles
except ImportError:
    import particles

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'particles-dist' / 'index.html'

TYPE_ORDER = ['quark', 'lepton', 'meson', 'gauge boson', 'scalar', 'baryon', 'exotic hadron']
TYPE_TITLES = {
    'quark': 'Кварки',
    'lepton': 'Лептоны',
    'meson': 'Мезоны',
    'gauge boson': 'Калибровочные бозоны',
    'scalar': 'Скаляр',
    'baryon': 'Барионы',
    'exotic hadron': 'Экзотические адроны',
}
TYPE_SINGULAR = {
    'quark': 'кварк',
    'lepton': 'лептон',
    'meson': 'мезон',
    'gauge boson': 'калибровочный бозон',
    'scalar': 'скаляр',
    'baryon': 'барион',
    'exotic hadron': 'экзотический адрон',
}
TYPE_COLORS = {
    'quark': '#ff5a5f',
    'lepton': '#1f4fff',
    'meson': '#d97706',
    'gauge boson': '#7fae9b',
    'scalar': '#d9a441',
    'baryon': '#607d8b',
    'exotic hadron': '#a855f7',
}
INTERACTION_TITLES = {
    'strong': 'сильное',
    'electromagnetic': 'электромагнитное',
    'weak': 'слабое',
}
INTERACTION_COLORS = {
    'strong': '#7fae9b',
    'electromagnetic': '#ff5a5f',
    'weak': '#1f4fff',
}
EXOTIC_TITLES = {
    'tetraquark': 'тетракварк',
    'pentaquark': 'пентакварк',
    'hexaquark': 'гексакварк',
    'glueball': 'глюбол',
    'hybrid': 'гибридный мезон',
}
STATUS_TITLES = {'observed': 'наблюдаемый', 'candidate': 'кандидат'}
TOPOLOGY_TITLES = {
    't-channel': 't-канал',
    's-channel': 's-канал',
    'pair': 'рождение пары',
    'decay': 'распад',
    'emission': 'излучение',
    'compton': 'комптоновское',
}


def _mass(value: float) -> str:
    if value >= 1000:
        return f'{value / 1000:.2f} ГэВ'
    if value == 0:
        return '0'
    text = f'{value:.3f}'.rstrip('0').rstrip('.')
    return f'{text} МэВ'


def _particle_card(row: dict) -> str:
    color = TYPE_COLORS[row['type']]
    details = [row['name']]
    if row.get('generation'):
        details.append(f'поколение {row["generation"]}')
    if row.get('exotic_kind'):
        details.append(EXOTIC_TITLES[row['exotic_kind']])
    if row.get('composition'):
        details.append(row['composition'])
    if row.get('status'):
        details.append(STATUS_TITLES[row['status']])
    details.append(TYPE_SINGULAR[row['type']])
    chips = ''.join(
        f'<span>{escape(INTERACTION_TITLES[item])}</span>'
        for item in row['interactions_list']
    )
    note = f'<p class="note">{escape(row["note"])}</p>' if row.get('note') else ''
    long_symbol = len(row['symbol']) > 4
    head_class = 'particle-head is-long' if long_symbol else 'particle-head'
    return (
        f'<article class="particle" id="particle-{row["id"]}" style="--type:{color}">'
        f'<header class="{head_class}">'
        f'<span class="particle-symbol">{escape(row["symbol"])}</span>'
        '<div>'
        f'<h3>{escape(row["name_ru"])}</h3>'
        f'<p>{escape(" · ".join(details))}</p>'
        '</div>'
        '</header>'
        '<dl class="particle-facts">'
        f'<div><dt>Масса</dt><dd>{_mass(row["mass_mev"])}</dd></div>'
        f'<div><dt>Заряд</dt><dd>{escape(row["charge_label"])} e</dd></div>'
        f'<div><dt>Спин</dt><dd>{escape(row["spin"])}</dd></div>'
        f'<div><dt>Античастица</dt><dd>{escape(row["antiparticle"])}</dd></div>'
        '</dl>'
        f'<div class="chips">{chips}</div>'
        f'{note}'
        '</article>'
    )


def _particle_sections(rows: list[dict]) -> str:
    sections = []
    for particle_type in TYPE_ORDER:
        group = [row for row in rows if row['type'] == particle_type]
        if not group:
            continue
        title = TYPE_TITLES[particle_type]
        cards = ''.join(_particle_card(row) for row in group)
        sections.append(
            '<section class="particle-group">'
            f'<div class="group-head"><h2>{escape(title)}</h2>'
            f'<span>{len(group)}</span></div>'
            f'<div class="particle-grid">{cards}</div>'
            '</section>'
        )
    return ''.join(sections)


def _marker(marker_id: str, color: str) -> str:
    return (
        f'<defs><marker id="{marker_id}" viewBox="0 0 8 8" refX="7" refY="4" '
        'markerWidth="7" markerHeight="7" orient="auto">'
        f'<path d="M0,0 L8,4 L0,8 z" fill="{color}"/></marker></defs>'
    )


def _fermion(
    path: str,
    marker_id: str,
    color: str = '#0f1c2e',
    marker: bool = True,
) -> str:
    ending = f' marker-end="url(#{marker_id})"' if marker else ''
    return (
        f'<path d="{path}" fill="none" stroke="{color}" stroke-width="1.8" '
        f'stroke-linecap="round"{ending}/>'
    )


def _wavy(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str,
    amplitude: float = 5.0,
    wavelength: float = 15.0,
) -> str:
    length = math.hypot(x2 - x1, y2 - y1)
    steps = max(12, int(length / 2))
    points = []
    for index in range(steps + 1):
        t = index / steps
        x = x1 + (x2 - x1) * t
        y = y1 + (y2 - y1) * t
        nx = -(y2 - y1) / (length or 1)
        ny = (x2 - x1) / (length or 1)
        offset = amplitude * math.sin(math.pi * t) * math.sin(
            2 * math.pi * length * t / wavelength
        )
        points.append(f'{x + nx * offset:.1f},{y + ny * offset:.1f}')
    return (
        f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" '
        'stroke-width="1.6" stroke-linecap="round"/>'
    )


def _label(x: float, y: float, text: str, anchor: str = 'middle') -> str:
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}">{escape(text)}</text>'
    )


def _diagram(exchange: dict) -> str:
    topology = exchange['topology']
    marker_id = f'arrow-{exchange["id"]}'
    color = INTERACTION_COLORS[exchange['interaction']]
    ink = '#0f1c2e'
    parts = [_marker(marker_id, ink)]

    if topology == 't-channel':
        parts += [
            _fermion('M25,55 L125,55', marker_id),
            _fermion('M125,55 L335,55', marker_id),
            _fermion('M25,135 L235,135', marker_id),
            _fermion('M235,135 L335,135', marker_id),
            _wavy(125, 55, 235, 135, color),
            _label(20, 43, exchange['left_in'], 'start'),
            _label(340, 43, exchange['left_out'], 'end'),
            _label(20, 153, exchange['right_in'], 'start'),
            _label(340, 153, exchange['right_out'], 'end'),
            _label(180, 101, exchange['boson']),
        ]
    elif topology == 's-channel':
        parts += [
            _fermion('M25,45 L120,95', marker_id),
            _fermion('M25,145 L120,95', marker_id),
            _wavy(120, 95, 240, 95, color),
            _fermion('M240,95 L335,45', marker_id),
            _fermion('M240,95 L335,145', marker_id),
            _label(20, 33, exchange['left_in'], 'start'),
            _label(20, 165, exchange['right_in'], 'start'),
            _label(340, 33, exchange['left_out'], 'end'),
            _label(340, 165, exchange['right_out'], 'end'),
            _label(180, 85, exchange['boson']),
        ]
    elif topology == 'pair':
        parts += [
            _wavy(25, 95, 140, 95, color),
            _fermion('M140,95 L335,45', marker_id),
            _fermion('M140,95 L335,145', marker_id),
            _label(25, 83, exchange['boson'], 'start'),
            _label(340, 33, exchange['left_out'], 'end'),
            _label(340, 163, exchange['right_out'], 'end'),
        ]
    elif topology == 'decay':
        parts += [
            _fermion('M25,95 L115,95', marker_id),
            _fermion('M115,95 L335,45', marker_id),
            _wavy(115, 95, 230, 135, color),
            _fermion('M230,135 L335,105', marker_id),
            _fermion('M230,135 L335,165', marker_id),
            _label(20, 83, exchange['incoming'], 'start'),
            _label(155, 35, exchange['outgoing'], 'middle'),
            _label(175, 125, exchange['boson'], 'middle'),
            _label(340, 93, exchange['product_left'], 'end'),
            _label(340, 177, exchange['product_right'], 'end'),
        ]
    elif topology == 'emission':
        parts += [
            _fermion('M25,95 L140,95', marker_id),
            _fermion('M140,95 L335,55', marker_id),
            _wavy(140, 95, 335, 135, color),
            _label(20, 83, exchange['incoming'], 'start'),
            _label(340, 43, exchange['outgoing'], 'end'),
            _label(300, 125, exchange['boson'], 'middle'),
        ]
    else:  # compton
        parts += [
            _wavy(25, 35, 130, 95, color),
            _fermion('M25,155 L130,95', marker_id),
            _fermion('M130,95 L240,95', marker_id),
            _wavy(240, 95, 335, 35, color),
            _fermion('M240,95 L335,155', marker_id),
            _label(20, 23, exchange['photon_in'], 'start'),
            _label(20, 175, exchange['fermion_in'], 'start'),
            _label(340, 23, exchange['photon_out'], 'end'),
            _label(340, 175, exchange['fermion_out'], 'end'),
            _label(185, 85, 'e⁻', 'middle'),
        ]

    return (
        f'<svg class="feynman" viewBox="0 0 360 190" role="img" '
        f'aria-label="{escape(exchange["name"], quote=True)}">'
        + ''.join(parts)
        + '</svg>'
    )


def _exchange_card(exchange: dict) -> str:
    color = INTERACTION_COLORS[exchange['interaction']]
    notes = f'<p class="note">{escape(exchange["note"])}</p>' if exchange.get('note') else ''
    return (
        f'<article class="exchange" style="--interaction:{color}">'
        '<header class="exchange-head">'
        f'<p class="eyebrow">{escape(INTERACTION_TITLES[exchange["interaction"]])}</p>'
        f'<h3>{escape(exchange["name_ru"])}</h3>'
        f'<p class="process">{escape(exchange["process"])}</p>'
        '</header>'
        f'{_diagram(exchange)}'
        f'<pre class="dsl"><code>{escape(particles.exchange_dsl(exchange))}</code></pre>'
        '<footer class="exchange-foot">'
        f'<span>{escape(TOPOLOGY_TITLES[exchange["topology"]])}</span>'
        f'<span>{escape(exchange.get("boson") or exchange.get("photon_in") or "—")}</span>'
        '</footer>'
        f'{notes}'
        '</article>'
    )



def _ckm_table() -> str:
    matrix = particles.ckm_matrix()
    labels = ('d', 's', 'b')
    columns = ('u', 'c', 't')
    header = ''.join(f'<th>{column}</th>' for column in columns)
    rows = ''.join(
        f'<tr><th>{labels[index]}</th>' +
        ''.join(f'<td>{abs(value):.4f}</td>' for value in row) +
        '</tr>'
        for index, row in enumerate(matrix)
    )
    return f'<table class="ckm-table"><thead><tr><th>↓ / →</th>{header}</tr></thead><tbody>{rows}</tbody></table>'


def _higgs_cards() -> str:
    mass = 125.25
    vev = 246.22
    lam = particles.higgs_lambda_from_mass(mass, vev)
    mu2 = lam * vev * vev
    return ''.join([
        f'<dl class="card"><dt>v</dt><dd>{vev:.2f} ГэВ</dd></dl>',
        f'<dl class="card"><dt>m<sub>H</sub></dt><dd>{mass:.2f} ГэВ</dd></dl>',
        f'<dl class="card"><dt>λ</dt><dd>{lam:.4f}</dd></dl>',
        f'<dl class="card"><dt>μ²</dt><dd>{mu2:.1f} ГэВ²</dd></dl>',
        f'<dl class="card"><dt>J (CP)</dt><dd>{particles.jarlskog():.2e}</dd></dl>',
    ])

def render(
    particle_entries: list[dict] | None = None,
    exchange_entries: list[dict] | None = None,
) -> str:
    particle_entries = (
        particle_entries
        if particle_entries is not None
        else particles.load_particles()
    )
    exchange_entries = (
        exchange_entries
        if exchange_entries is not None
        else particles.load_exchanges()
    )
    errors = particles.validate(particle_entries, exchange_entries)
    if errors:
        raise ValueError('invalid particle data:\n' + '\n'.join(errors))

    rows = particles.particle_report(particle_entries)
    exchange_cards = ''.join(_exchange_card(item) for item in exchange_entries)
    particle_sections = _particle_sections(rows)
    return (
        HTML_TEMPLATE
        .replace('%%PARTICLES%%', particle_sections)
        .replace('%%EXCHANGES%%', exchange_cards)
        .replace('%%CKM_TABLE%%', _ckm_table())
        .replace('%%HIGGS_CARDS%%', _higgs_cards())
        .replace('%%PARTICLE_COUNT%%', str(len(rows)))
        .replace('%%EXCHANGE_COUNT%%', str(len(exchange_entries)))
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--particles', type=Path, default=particles.PARTICLES_FILE)
    parser.add_argument('--exchanges', type=Path, default=particles.EXCHANGES_FILE)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    particle_entries = particles.load_particles(args.particles)
    exchange_entries = particles.load_exchanges(args.exchanges)
    try:
        page = render(particle_entries, exchange_entries)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding='utf-8')
    dsl = '# chem/lab Feynman exchange DSL\n\n' + ''.join(
        f"{item['id']}: {particles.exchange_dsl(item)}\n"
        for item in exchange_entries
    )
    (args.out.parent / 'exchanges.dsl').write_text(dsl, encoding='utf-8')
    print(args.out)
    print(args.out.parent / 'exchanges.dsl')


HTML_TEMPLATE = """<!doctype html>
<html lang="ru">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="theme-color" content="#eef2f4" />
    <meta
      name="description"
      content="chem/lab · каталог частиц и базовые обмены: Feynman-диаграммы сильного, электромагнитного и слабого взаимодействий."
    />
    <link rel="canonical" href="https://chemlab.korgoo.kg/particles/" />
    <link
      rel="icon"
      href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E"
    />
    <title>Частицы и обмены — chem/lab</title>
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
      .github-link { display: inline-flex; align-items: center; gap: 7px; }
      .github-mark { width: 14px; height: 14px; flex: 0 0 auto; fill: currentColor; }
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
      .particle-group { margin-top: 38px; }
      .ckm-table { width:100%; margin-top:10px; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
      .ckm-table th, .ckm-table td { padding:7px 9px; border:1px solid var(--line); text-align:right; }
      .ckm-table th { font-family:var(--mono); font-size:9px; text-transform:uppercase; color:var(--muted); }
      .ckm-table th:first-child { text-align:left; }
      .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:8px; margin-top:12px; }
      .card { padding:11px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .card dt { font-family:var(--mono); font-size:8px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .card dd { margin:5px 0 0; font-family:var(--mono); font-size:13px; }
      .group-head {
        display: flex;
        align-items: baseline;
        gap: 10px;
        padding-bottom: 10px;
        border-bottom: 1px solid var(--line);
      }
      .group-head h2 {
        margin: 0;
        font-family: var(--display);
        font-size: 30px;
        line-height: 1;
        letter-spacing: -0.035em;
      }
      .group-head span {
        font-family: var(--mono);
        font-size: 9px;
        color: var(--muted);
      }
      .particle-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
        gap: 10px;
        margin-top: 14px;
      }
      .particle {
        scroll-margin-top: 20px;
        padding: 13px 14px 14px;
        border: 1px solid var(--line);
        border-top: 3px solid var(--type);
        border-radius: 3px;
        background: var(--paper-2);
      }
      .particle-head {
        display: flex;
        align-items: center;
        gap: 10px;
        padding-bottom: 10px;
        border-bottom: 1px solid var(--line);
      }
      .particle-symbol {
        flex: 0 0 38px;
        font-family: var(--display);
        font-size: 32px;
        font-weight: 800;
        line-height: 1;
        text-align: center;
        color: var(--type);
      }
      .particle-head h3 {
        margin: 0;
        font-family: var(--display);
        font-size: 19px;
        line-height: 1;
        letter-spacing: -0.02em;
      }
      .particle-head p {
        margin: 5px 0 0;
        font-family: var(--mono);
        font-size: 8px;
        letter-spacing: 0.04em;
        color: var(--muted);
      }
      .particle-head.is-long {
        display: block;
      }
      .particle-head.is-long .particle-symbol {
        display: block;
        margin-bottom: 7px;
        font-size: 24px;
        text-align: left;
      }
      .particle-facts {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 7px 10px;
        margin: 11px 0 10px;
      }
      .particle-facts div { min-width: 0; }
      dt {
        font-family: var(--mono);
        font-size: 8px;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: var(--muted);
      }
      dd {
        margin: 3px 0 0;
        font-size: 12px;
        line-height: 1.3;
      }
      .chips {
        display: flex;
        flex-wrap: wrap;
        gap: 4px;
      }
      .chips span {
        padding: 2px 4px;
        border: 1px solid var(--line);
        border-radius: 2px;
        font-family: var(--mono);
        font-size: 8px;
        color: var(--muted);
      }
      .note {
        margin: 9px 0 0;
        font-size: 11px;
        line-height: 1.45;
        color: var(--muted);
      }
      .exchange-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
        gap: 14px;
        margin-top: 14px;
      }
      .exchange {
        padding: 15px 16px 14px;
        border: 1px solid var(--line);
        border-top: 4px solid var(--interaction);
        border-radius: 4px;
        background: var(--paper-2);
        box-shadow: 4px 4px 0 color-mix(in srgb, var(--interaction) 9%, transparent);
      }
      .exchange-head .eyebrow { margin-bottom: 4px; color: var(--interaction); }
      .exchange-head h3 {
        margin: 0;
        font-family: var(--display);
        font-size: 24px;
        line-height: 0.98;
        letter-spacing: -0.03em;
      }
      .process {
        margin: 7px 0 0;
        font-family: var(--mono);
        font-size: 10px;
        color: var(--muted);
      }
      .feynman {
        display: block;
        width: 100%;
        height: auto;
        margin: 8px 0 3px;
        border: 1px solid var(--line);
        background: var(--paper);
      }
      .feynman text {
        font-family: var(--mono);
        font-size: 10px;
        fill: var(--ink);
      }
      .dsl {
        margin: 0 0 5px;
        padding: 6px 8px;
        border: 1px dashed var(--line);
        background: var(--paper);
        overflow-x: auto;
        font-family: var(--mono);
        font-size: 8px;
        line-height: 1.4;
        color: var(--muted);
      }
      .dsl code { font: inherit; }
      .particle:target {
        border-color: var(--cobalt);
        box-shadow: 4px 4px 0 color-mix(in srgb, var(--cobalt) 18%, transparent);
      }
      .exchange-foot {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin-top: 6px;
        font-family: var(--mono);
        font-size: 8px;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: var(--muted);
      }
      .exchange-foot span {
        padding: 3px 5px;
        border: 1px solid var(--line);
        border-radius: 2px;
      }
      .links {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin-top: 26px;
      }
      .links a {
        padding: 9px 12px;
        border: 1px solid var(--line);
        border-radius: 3px;
        background: var(--paper-2);
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        text-decoration: none;
      }
      .links a:hover { border-color: var(--ink); }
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
        .particle-grid, .exchange-grid { grid-template-columns: 1fr; }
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
        <p class="eyebrow">PARTICLES / STANDARD MODEL</p>
        <h1>Частицы и <em>обмены</em>.</h1>
        <p class="lede">
          Каталог кварков, лептонов, калибровочных бозонов, бозона Хиггса и двух
          барионов. Ниже — базовые Feynman-диаграммы: электромагнитные, слабые
          и сильные обмены.
        </p>
        <dl class="stats">
          <div><dt>%%PARTICLE_COUNT%%</dt><dd>частиц</dd></div>
          <div><dt>%%EXCHANGE_COUNT%%</dt><dd>обменов</dd></div>
          <div><dt>3</dt><dd>взаимодействия</dd></div>
          <div><dt>6</dt><dd>топологий</dd></div>
        </dl>
      </section>

      <div id="particles">%%PARTICLES%%</div>

      <section class="particle-group" id="flavour">
        <div class="group-head"><h2>CKM-матрица и Хиггс</h2><span>смешивание поколений · вакуум</span></div>
        <div class="group-head"><h3>|V<sub>ij</sub>|</h3><span>Wolfenstein O(λ³)</span></div>
        %%CKM_TABLE%%
        <p class="note">CKM связывает массовые и слабые собственные состояния кварков; J ≈ 3×10⁻⁵ — единственный CP-нарушающий инвариант в трёх поколениях. Хиггс: V = −μ²φ²/2 + λφ⁴/4, v = μ/√λ = 246.22 ГэВ, m_H = √(2λ)v.</p>
        <div class="cards">%%HIGGS_CARDS%%</div>
      </section>

      <section class="particle-group" id="exchanges">
        <div class="group-head"><h2>Базовые обмены</h2><span>%%EXCHANGE_COUNT%%</span></div>
        <div class="exchange-grid">%%EXCHANGES%%</div>
      </section>
      <div class="links">
        <a href="exchanges.dsl">DSL всех обменов ↓</a>
        <a href="../standard-model/">Таблица Стандартной модели →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>

    <footer class="page-foot">
      <div><strong>chem/lab</strong> · частицы · обмены · Feynman</div>
      <nav aria-label="Ссылки">
        <a href="../">chem/lab</a>
        <a href="../table/">таблица</a>
        <a href="../catalog/">3D-каталог</a>
        <a href="../reactions/">реакции</a>
        <a class="github-link" href="https://github.com/maliqq/chemlab">GitHub</a>
      </nav>
    </footer>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
