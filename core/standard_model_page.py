"""Render the Standard Model table, including the Higgs boson.

The table is a separate page from the particle catalog. It reuses
`particles.yml` and arranges the 17 fundamental fields into three generations
plus the gauge-boson column; the Higgs is presented as a highlighted scalar.

    python3 core/standard_model_page.py
"""

from __future__ import annotations

import argparse
import copy
from html import escape
from pathlib import Path

try:
    from . import particles
except ImportError:
    import particles

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'standard-model-dist' / 'index.html'

TYPE_COLORS = {
    'quark': '#ff5a5f',
    'lepton': '#1f4fff',
    'gauge boson': '#7fae9b',
    'scalar': '#d9a441',
    'baryon': '#607d8b',
}
GENERATIONS = {
    1: {
        'up': 'up',
        'down': 'down',
        'charged': 'electron',
        'neutrino': 'electron_neutrino',
    },
    2: {
        'up': 'charm',
        'down': 'strange',
        'charged': 'muon',
        'neutrino': 'muon_neutrino',
    },
    3: {
        'up': 'top',
        'down': 'bottom',
        'charged': 'tau',
        'neutrino': 'tau_neutrino',
    },
}


def _mass(value: float) -> str:
    if value >= 1000:
        return f'{value / 1000:.2f} ГэВ'
    if value == 0:
        return '0'
    text = f'{value:.3f}'.rstrip('0').rstrip('.')
    return f'{text} МэВ'


def _gauge_w(rows: dict[str, dict]) -> dict:
    entry = copy.deepcopy(rows['w_minus'])
    entry.update({
        'symbol': 'W±',
        'name': 'W boson',
        'name_ru': 'W-бозон',
        'charge': '±1',
        'charge_label': '±1',
        'antiparticle': 'W∓',
    })
    return entry


def _tile(row: dict) -> str:
    href = f'../particles/#particle-{row["id"]}'
    return (
        f'<a class="tile" href="{href}" style="--type:{TYPE_COLORS[row["type"]]}" '
        f'aria-label="{escape(row["name_ru"], quote=True)} в каталоге частиц">'
        f'<span class="tile-symbol">{escape(row["symbol"])}</span>'
        f'<strong>{escape(row["name_ru"])}</strong>'
        f'<span class="tile-facts">{_mass(row["mass_mev"])} · '
        f'{escape(row["charge_label"])} e</span>'
        '</a>'
    )


def _row_label(text: str, charge: str) -> str:
    return (
        '<div class="row-label">'
        f'<strong>{escape(text)}</strong>'
        f'<span>{escape(charge)}</span>'
        '</div>'
    )


def render(entries: list[dict] | None = None) -> str:
    entries = entries if entries is not None else particles.load_particles()
    errors = particles.validate_particles(entries)
    if errors:
        raise ValueError('invalid particle data:\n' + '\n'.join(errors))
    rows = {row['id']: row for row in particles.particle_report(entries)}

    gauge_stack = (
        '<div class="gauge-stack">'
        f'{_tile(rows["photon"])}'
        f'{_tile(rows["gluon"])}'
        f'{_tile(_gauge_w(rows))}'
        f'{_tile(rows["z_boson"])}'
        '</div>'
    )
    cells = [
        '<div class="sm-corner"><span>поколение</span></div>',
        '<div class="sm-gen">I</div>',
        '<div class="sm-gen">II</div>',
        '<div class="sm-gen">III</div>',
        '<div class="sm-gen gauge">Калибровочные бозоны</div>',
        gauge_stack,
        _row_label('Кварки', '+2/3'),
    ]
    for generation in (1, 2, 3):
        cells.append(_tile(rows[GENERATIONS[generation]['up']]))
    cells.append(_row_label('Кварки', '−1/3'))
    for generation in (1, 2, 3):
        cells.append(_tile(rows[GENERATIONS[generation]['down']]))
    cells.append(_row_label('Лептоны', '−1'))
    for generation in (1, 2, 3):
        cells.append(_tile(rows[GENERATIONS[generation]['charged']]))
    cells.append(_row_label('Нейтрино', '0'))
    for generation in (1, 2, 3):
        cells.append(_tile(rows[GENERATIONS[generation]['neutrino']]))

    higgs = rows['higgs']
    return (
        HTML_TEMPLATE
        .replace('%%CELLS%%', ''.join(cells))
        .replace(
            '%%HIGGS%%',
            '<a class="tile-symbol higgs-symbol" style="--type:#d9a441" '
            'href="../particles/#particle-higgs">'
            f'{escape(higgs["symbol"])}</a>',
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--particles', type=Path, default=particles.PARTICLES_FILE)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    entries = particles.load_particles(args.particles)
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
      content="chem/lab · таблица Стандартной модели: три поколения кварков и лептонов, калибровочные бозоны и бозон Хиггса."
    />
    <link rel="canonical" href="https://chemlab.korgoo.kg/standard-model/" />
    <link
      rel="icon"
      href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E"
    />
    <title>Стандартная модель — chem/lab</title>
    <style>
      :root {
        --paper: #eef2f4;
        --paper-2: #f7f9fa;
        --ink: #0f1c2e;
        --muted: #5c6b7a;
        --line: #c6d0d8;
        --cobalt: #1f4fff;
        --sulfur: #ffd23f;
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
      a:focus-visible, button:focus-visible {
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
        max-width: 70ch;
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
      .sm-table {
        display: grid;
        grid-template-columns: 112px repeat(3, minmax(0, 1fr)) minmax(200px, 1.08fr);
        grid-template-rows: 28px repeat(4, minmax(82px, auto));
        gap: 8px;
        margin-top: 34px;
      }
      .sm-corner, .sm-gen, .row-label {
        display: flex;
        flex-direction: column;
        justify-content: flex-end;
        padding: 3px 2px;
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .sm-corner span { display: none; }
      .sm-gen { justify-content: center; text-align: center; }
      .sm-gen.gauge { align-items: center; }
      .row-label { justify-content: center; border-right: 1px solid var(--line); }
      .row-label strong { color: var(--ink); font-family: var(--body); font-size: 12px; }
      .row-label span { margin-top: 4px; }
      .tile {
        display: flex;
        flex-direction: column;
        justify-content: center;
        min-width: 0;
        padding: 10px 12px;
        border: 1px solid var(--line);
        border-top: 3px solid var(--type);
        border-radius: 3px;
        background: var(--paper-2);
        color: inherit;
        text-decoration: none;
        transition: transform 120ms ease, border-color 120ms ease, box-shadow 120ms ease;
      }
      .tile:hover {
        transform: translateY(-1px);
        border-color: var(--type);
        box-shadow: 3px 3px 0 color-mix(in srgb, var(--type) 18%, transparent);
      }
      .tile-symbol {
        font-family: var(--display);
        font-size: 32px;
        font-weight: 800;
        line-height: 1;
        color: var(--type);
      }
      .tile strong {
        margin-top: 5px;
        overflow: hidden;
        font-size: 14px;
        line-height: 1.15;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .tile-facts {
        margin-top: 5px;
        font-family: var(--mono);
        font-size: 8px;
        letter-spacing: 0.03em;
        color: var(--muted);
      }
      .gauge-stack {
        grid-column: 5;
        grid-row: 2 / span 4;
        display: grid;
        gap: 8px;
      }
      .gauge-stack .tile { border-top-width: 3px; }
      .higgs {
        display: grid;
        grid-template-columns: 90px minmax(0, 1fr) auto;
        align-items: center;
        gap: 18px;
        margin-top: 8px;
        padding: 16px 20px;
        border: 1px solid color-mix(in srgb, #d9a441 55%, var(--line));
        border-top: 4px solid #d9a441;
        border-radius: 4px;
        background: color-mix(in srgb, #d9a441 8%, var(--paper-2));
        box-shadow: 5px 5px 0 color-mix(in srgb, #d9a441 15%, transparent);
      }
      .higgs .tile-symbol { font-size: 54px; }
      .higgs-symbol { text-decoration: none; }
      .higgs h2 {
        margin: 0;
        font-family: var(--display);
        font-size: 30px;
        line-height: 1;
        letter-spacing: -0.04em;
      }
      .higgs p {
        margin: 6px 0 0;
        font-size: 12px;
        line-height: 1.4;
        color: var(--muted);
      }
      .higgs .facts {
        font-family: var(--mono);
        font-size: 9px;
        line-height: 1.6;
        color: var(--muted);
        text-align: right;
      }
      .legend {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        margin-top: 24px;
        font-family: var(--mono);
        font-size: 9px;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--muted);
      }
      .legend span { display: inline-flex; align-items: center; gap: 6px; }
      .legend i {
        width: 9px;
        height: 9px;
        border-radius: 2px;
        background: var(--type);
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
      @media (max-width: 900px) {
        .sm-table {
          grid-template-columns: 1fr 1fr;
          grid-auto-rows: auto;
        }
        .sm-corner, .sm-gen, .row-label { display: none; }
        .gauge-stack {
          grid-column: 1 / -1;
          grid-row: auto;
          grid-template-columns: 1fr 1fr;
          order: 1;
        }
        .higgs { grid-template-columns: 60px 1fr; }
        .higgs .facts { grid-column: 1 / -1; text-align: left; }
      }
      @media (max-width: 760px) {
        .top { padding: 15px 18px; align-items: flex-start; flex-direction: column; gap: 10px; }
        .wrap { padding: 30px 18px 48px; }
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
        <p class="eyebrow">STANDARD MODEL / 17 FIELDS</p>
        <h1>Стандартная <em>модель</em>.</h1>
        <p class="lede">
          Три поколения кварков и лептонов, четыре калибровочных бозона и
          скалярный бозон Хиггса. Массы — приближённые значения Particle Data
          Group; заряды указаны в единицах элементарного заряда.
        </p>
        <dl class="stats">
          <div><dt>17</dt><dd>фундаментальных полей</dd></div>
          <div><dt>3</dt><dd>поколения</dd></div>
          <div><dt>4</dt><dd>калибровочных бозона</dd></div>
          <div><dt>1</dt><dd>бозон Хиггса</dd></div>
        </dl>
      </section>

      <section class="sm-table" aria-label="Таблица Стандартной модели">
        %%CELLS%%
      </section>

      <section class="higgs" style="--type:#d9a441">
        %%HIGGS%%
        <div>
          <h2>Бозон Хиггса</h2>
          <p>
            Квант поля Хиггса; объясняет массу калибровочных бозонов и
            фермионов через спонтанное нарушение симметрии.
          </p>
        </div>
        <div class="facts">
          масса 125.25 ГэВ<br />
          спин 0 · заряд 0 · слабое взаимодействие
        </div>
      </section>

      <div class="legend" aria-label="Типы частиц">
        <span style="--type:#ff5a5f"><i></i>кварки</span>
        <span style="--type:#1f4fff"><i></i>лептоны</span>
        <span style="--type:#7fae9b"><i></i>калибровочные бозоны</span>
        <span style="--type:#d9a441"><i></i>скаляр</span>
      </div>

      <div class="links">
        <a href="../particles/">Каталог частиц и Feynman-диаграммы →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>

    <footer class="page-foot">
      <div><strong>chem/lab</strong> · Стандартная модель</div>
      <nav aria-label="Ссылки">
        <a href="../">chem/lab</a>
        <a href="../particles/">частицы</a>
        <a href="../table/">таблица</a>
        <a href="../catalog/">3D-каталог</a>
        <a class="github-link" href="https://github.com/maliqq/chemlab">GitHub</a>
      </nav>
    </footer>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
