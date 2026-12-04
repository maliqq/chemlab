"""Render the pharmacology basics page.

    python3 core/pharma_page.py
"""

from __future__ import annotations

import argparse
import json
import math
from html import escape
from pathlib import Path

try:
    from . import pharma
except ImportError:
    import pharma

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'pharma-dist' / 'index.html'


def _dose_path(ec50: float = 1.0, hill: float = 1.5, points: int = 121) -> str:
    width, height = 760, 300
    left, right, top, bottom = 58, 20, 18, 38
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda logc: left + (logc + 3) / 6 * plot_w
    y = lambda response: top + (1 - response) * plot_h
    pieces = []
    for index in range(points):
        logc = -3 + 6 * index / (points - 1)
        response = pharma.hill_response(10 ** logc, ec50, hill)
        pieces.append(('M' if index == 0 else 'L') + f'{x(logc):.1f},{y(response):.1f}')
    return ' '.join(pieces)


def _dose_chart() -> str:
    width, height = 760, 300
    left, right, top, bottom = 58, 20, 18, 38
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda logc: left + (logc + 3) / 6 * plot_w
    y = lambda response: top + (1 - response) * plot_h
    grid = []
    for logc, label in ((-3, '0.001'), (-2, '0.01'), (-1, '0.1'), (0, '1'), (1, '10'), (2, '100'), (3, '1000')):
        gx = x(logc)
        grid.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        grid.append(f'<text x="{gx:.1f}" y="{height-14}" text-anchor="middle">{label}</text>')
    for value in (0, 0.25, 0.5, 0.75, 1):
        gy = y(value)
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value:.2f}</text>')
    marker_x = x(0)
    return (
        f'<svg id="dose-chart" class="dose-chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Кривая доза–эффект по уравнению Хилла">'
        + ''.join(grid)
        + f'<path id="dose-curve" d="{_dose_path()}" class="dose-curve"/>'
        + f'<line id="dose-marker" x1="{marker_x:.1f}" y1="{top}" x2="{marker_x:.1f}" y2="{height-bottom}" class="dose-marker"/>'
        + f'<text x="{width-right}" y="{height-3}" text-anchor="end">концентрация, усл. ед.</text>'
        + f'<text x="16" y="{top+12}">эффект</text>'
        + '</svg>'
    )


def _drug_rows() -> str:
    rows = []
    for entry in pharma.DRUGS:
        values = pharma.partition(entry)
        rows.append(
            f'<tr><td><b>{entry["name_ru"]}</b><span>{entry["name"]}</span></td>'
            f'<td>{entry["pka"]:.2f}</td><td>{entry["kind"]}</td>'
            f'<td>{values["stomach"] * 100:.1f}%</td><td>{values["blood"] * 100:.1f}%</td>'
            f'<td>{entry["target_ru"]}</td></tr>'
        )
    return ''.join(rows)


def _chiral_rows() -> str:
    return ''.join(
        f'<tr><td><b>{entry["name"]}</b></td><td>{entry["pair"]}</td><td>{entry["note_ru"]}</td></tr>'
        for entry in pharma.CHIRAL_DRUGS
    )


def _mirror_svg() -> str:
    return '''<svg id="mirror-svg" class="mirror-svg" viewBox="0 0 360 220" role="img" aria-label="Зеркальные энантиомеры R и S">
      <line x1="180" y1="24" x2="180" y2="196" class="mirror"/>
      <text x="180" y="16" text-anchor="middle" class="mirror-label">зеркало</text>
      <path d="M48,150 L84,92 L142,118 L124,176 L64,188 Z" class="chiral-shape r"/>
      <text x="96" y="204" text-anchor="middle" class="chiral-label">R</text>
      <path d="M312,150 L276,92 L218,118 L236,176 L296,188 Z" class="chiral-shape s"/>
      <text x="264" y="204" text-anchor="middle" class="chiral-label">S</text>
      <circle cx="84" cy="92" r="7" class="center"/>
      <circle cx="276" cy="92" r="7" class="center"/>
      <text x="84" y="76" text-anchor="middle" class="center-label">C*</text>
      <text x="276" y="76" text-anchor="middle" class="center-label">C*</text>
    </svg>'''


def render() -> str:
    options = ''.join(
        f'<option value="{index}">{escape(entry["name_ru"])}</option>'
        for index, entry in enumerate(pharma.DRUGS)
    )
    return (
        HTML_TEMPLATE
        .replace('%%OPTIONS%%', options)
        .replace('%%DRUG_ROWS%%', _drug_rows())
        .replace('%%CHIRAL_ROWS%%', _chiral_rows())
        .replace('%%DOSE_CHART%%', _dose_chart())
        .replace('%%MIRROR_SVG%%', _mirror_svg())
        .replace('%%DRUGS_JS%%', json.dumps(pharma.DRUGS, ensure_ascii=False, separators=(',', ':')))
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    page = render()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding='utf-8')
    print(args.out)


HTML_TEMPLATE = """<!doctype html>
<html lang="ru">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <meta name="theme-color" content="#eef2f4" />
    <meta name="description" content="chem/lab · фарма: pKa, ионизация, кривая доза–эффект и хиральность лекарств." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/pharma/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Фарма: pKa, эффект и хиральность — chem/lab</title>
    <style>
      :root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --coral:#ff5a5f; --sage:#7fae9b; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
      * { box-sizing:border-box; }
      body { margin:0; color:var(--ink); background:linear-gradient(90deg,#dbe4e9 1px,transparent 1px) 0 0/72px 72px,linear-gradient(#dbe4e9 1px,transparent 1px) 0 0/72px 72px,var(--paper); font-family:var(--body); -webkit-font-smoothing:antialiased; }
      a { color:inherit; }
      a:focus-visible, input:focus-visible, select:focus-visible { outline:2px dashed var(--cobalt); outline-offset:3px; }
      .top { display:flex; align-items:center; justify-content:space-between; gap:24px; max-width:1360px; margin:0 auto; padding:18px 28px; border-bottom:1px solid var(--line); background:color-mix(in srgb,var(--paper) 92%,transparent); backdrop-filter:blur(8px); }
      .brand { font-family:var(--display); font-weight:800; font-size:30px; letter-spacing:-.055em; line-height:1; text-decoration:none; }
      .brand span { color:var(--cobalt); font-weight:500; }
      .top nav { display:flex; flex-wrap:wrap; gap:18px; font-family:var(--mono); font-size:11px; letter-spacing:.12em; text-transform:uppercase; }
      .top nav a { text-decoration:none; border-bottom:1px solid transparent; padding-bottom:3px; }
      .top nav a:hover { border-color:var(--ink); }
      .top nav .nav-cta { color:var(--cobalt); border-color:color-mix(in srgb,var(--cobalt) 35%,transparent); }
      .github-link { display:inline-flex; align-items:center; gap:7px; }
      .github-mark { width:14px; height:14px; flex:0 0 auto; fill:currentColor; }
      .top nav .nav-domain { position:relative; display:inline-block; }
      .top nav .nav-domain summary { list-style:none; cursor:pointer; padding-bottom:3px; border-bottom:1px solid transparent; color:inherit; }
      .top nav .nav-domain summary::-webkit-details-marker { display:none; }
      .top nav .nav-domain summary::after { content:'▾'; display:inline-block; margin-left:5px; font-size:8px; opacity:.55; }
      .top nav .nav-domain summary:hover, .top nav .nav-domain[open] summary { border-color:var(--ink); }
      .top nav .nav-menu { position:absolute; top:calc(100% + 9px); left:0; z-index:30; display:grid; min-width:190px; padding:7px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); box-shadow:0 12px 28px rgba(15,28,46,.14); }
      .top nav .nav-menu a { padding:7px 9px; border-bottom:0; white-space:nowrap; }
      .top nav .nav-menu a:hover { background:var(--paper); }
      @media (max-width:760px) { .top{flex-direction:column;align-items:flex-start}.top nav{width:100%;flex-direction:column;align-items:flex-start;gap:8px}.top nav .nav-domain{position:static;display:block;width:100%}.top nav .nav-menu{position:static;margin-top:4px;min-width:0;width:100%;box-shadow:none} }
      .wrap { max-width:1360px; margin:0 auto; padding:42px 28px 64px; }
      .eyebrow { margin:0 0 10px; font-family:var(--mono); font-size:10px; letter-spacing:.16em; text-transform:uppercase; color:var(--cobalt); }
      h1 { margin:0; font-family:var(--display); font-size:clamp(44px,5.6vw,80px); line-height:.92; letter-spacing:-.055em; font-weight:800; }
      h1 em { font-style:normal; color:var(--cobalt); background:linear-gradient(transparent 66%,var(--sulfur) 0); padding:0 .03em; }
      .lede { max-width:74ch; margin:18px 0 0; font-size:17px; line-height:1.6; color:var(--muted); }
      .stats { display:flex; flex-wrap:wrap; gap:28px; margin:30px 0 0; padding:16px 0 0; border-top:1px solid var(--line); }
      .stats div { min-width:100px; }
      .stats dt { font-family:var(--display); font-size:34px; font-weight:800; line-height:1; letter-spacing:-.04em; }
      .stats dd { margin:5px 0 0; font-family:var(--mono); font-size:9px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
      .group { margin-top:34px; }
      .group-head { display:flex; align-items:baseline; gap:10px; padding-bottom:9px; border-bottom:1px solid var(--line); }
      .group-head h2 { margin:0; font-family:var(--display); font-size:28px; letter-spacing:-.03em; }
      .group-head span { font-family:var(--mono); font-size:9px; color:var(--muted); }
      .drug-table { width:100%; margin-top:12px; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
      .drug-table th, .drug-table td { padding:8px 9px; border:1px solid var(--line); text-align:left; vertical-align:top; }
      .drug-table th { font-family:var(--mono); font-size:8px; letter-spacing:.07em; text-transform:uppercase; color:var(--muted); }
      .drug-table td span { display:block; margin-top:2px; font-family:var(--mono); font-size:8px; color:var(--muted); }
      .pka-layout { display:grid; grid-template-columns:minmax(0,1.15fr) minmax(300px,.85fr); gap:12px; margin-top:12px; align-items:start; }
      .panel { padding:14px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .panel h3 { margin:0 0 10px; font-family:var(--display); font-size:21px; letter-spacing:-.02em; }
      .control { margin-bottom:12px; }
      .control label { display:block; font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .control output { float:right; color:var(--ink); }
      .control input, .control select { width:100%; margin-top:6px; padding:7px 8px; border:1px solid var(--line); border-radius:2px; background:var(--paper); color:var(--ink); font-family:var(--mono); font-size:11px; }
      .ion-bar { height:18px; margin-top:8px; overflow:hidden; border:1px solid var(--line); border-radius:2px; background:var(--paper); }
      .ion-bar span { display:block; height:100%; width:0; background:var(--coral); transition:width .15s; }
      .pka-readout { display:grid; grid-template-columns:1fr 1fr; gap:7px; margin-top:10px; }
      .pka-readout div { padding:7px 8px; border:1px solid var(--line); border-radius:2px; }
      .pka-readout dt { font-family:var(--mono); font-size:8px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .pka-readout dd { margin:4px 0 0; font-family:var(--mono); font-size:12px; }
      .dose-wrap { margin-top:12px; padding:10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .dose-chart { display:block; width:100%; height:auto; }
      .dose-chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .dose-chart .grid { stroke:var(--line); stroke-width:.8; }
      .dose-chart .dose-curve { fill:none; stroke:var(--cobalt); stroke-width:2.4; }
      .dose-chart .dose-marker { stroke:var(--coral); stroke-dasharray:4 4; stroke-width:1; }
      .dose-controls { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)) auto; gap:10px; align-items:end; margin-top:10px; padding-top:10px; border-top:1px solid var(--line); }
      .dose-readout { font-family:var(--display); font-size:26px; color:var(--cobalt); }
      .chiral-layout { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1.2fr); gap:12px; margin-top:12px; align-items:start; }
      .mirror-svg { display:block; width:100%; height:auto; padding:10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .mirror-svg .mirror { stroke:var(--line); stroke-dasharray:4 4; }
      .mirror-svg .mirror-label { font-family:var(--mono); font-size:9px; fill:var(--muted); }
      .mirror-svg .chiral-shape { stroke-width:2; }
      .mirror-svg .r { fill:color-mix(in srgb,var(--cobalt) 18%,var(--paper-2)); stroke:var(--cobalt); }
      .mirror-svg .s { fill:color-mix(in srgb,var(--coral) 18%,var(--paper-2)); stroke:var(--coral); }
      .mirror-svg .center { fill:var(--sulfur); stroke:var(--ink); }
      .mirror-svg .center-label, .mirror-svg .chiral-label { font-family:var(--mono); font-size:11px; fill:var(--ink); }
      .chiral-table { width:100%; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
      .chiral-table th, .chiral-table td { padding:8px 9px; border:1px solid var(--line); text-align:left; vertical-align:top; }
      .chiral-table th { font-family:var(--mono); font-size:8px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
      .note { margin-top:18px; padding:11px 13px; border:1px dashed var(--line); font-family:var(--mono); font-size:9px; line-height:1.6; color:var(--muted); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .pka-layout,.chiral-layout{grid-template-columns:1fr} }
      @media (max-width:760px) { .top{flex-direction:column;align-items:flex-start}.top nav{width:100%;flex-direction:column;align-items:flex-start;gap:8px}.wrap{padding:30px 18px 48px}.dose-controls{grid-template-columns:1fr}footer.page-foot{padding:18px;flex-direction:column} }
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
        <p class="eyebrow">PHARMA / PKA / DOSE–RESPONSE / CHIRALITY</p>
        <h1>Фарма: <em>pKa</em> и эффект.</h1>
        <p class="lede">Почему лекарство ионизуется в желудке и крови, как выглядит кривая доза–эффект и почему зеркальные энантиомеры могут действовать по-разному. Учебные приближения, не клинические рекомендации.</p>
        <dl class="stats">
          <div><dt>5</dt><dd>препаратов</dd></div>
          <div><dt>1.5 / 7.4</dt><dd>pH желудка / крови</dd></div>
          <div><dt>Hill</dt><dd>доза–эффект</dd></div>
          <div><dt>R / S</dt><dd>хиральность</dd></div>
        </dl>
      </section>

      <section class="group">
        <div class="group-head"><h2>pKa и ионизация</h2><span>Henderson–Hasselbalch</span></div>
        <table class="drug-table">
          <thead><tr><th>Препарат</th><th>pKa</th><th>Тип</th><th>Ионизация pH 1.5</th><th>Ионизация pH 7.4</th><th>Мишень</th></tr></thead>
          <tbody>%%DRUG_ROWS%%</tbody>
        </table>
        <div class="pka-layout">
          <div class="panel">
            <h3>Калькулятор ионизации</h3>
            <div class="control">
              <label for="drug">Препарат</label>
              <select id="drug">%%OPTIONS%%</select>
            </div>
            <div class="control">
              <label for="ph">pH <output id="ph-out">7.4</output></label>
              <input id="ph" type="range" min="0" max="14" step="0.1" value="7.4" />
            </div>
            <div class="ion-bar"><span id="ion-fill"></span></div>
            <div class="pka-readout">
              <div><dt>Ионизовано</dt><dd id="ion-frac">—</dd></div>
              <div><dt>Состояние</dt><dd id="ion-state">—</dd></div>
            </div>
          </div>
          <div class="panel">
            <h3>Как читать</h3>
            <p style="margin:0;font-size:11px;line-height:1.55;color:var(--muted)">Для кислоты доля депротонированной формы растёт с pH; для основания доля протонированной формы падает с pH. При pH = pKa ионизована половина молекул. Ионизация влияет на растворимость и проницаемость мембран, но не заменяет PK/PD.</p>
          </div>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Доза–эффект</h2><span>уравнение Хилла</span></div>
        <div class="dose-wrap">
          %%DOSE_CHART%%
          <div class="dose-controls">
            <label>EC₅₀ <input id="ec50" type="number" min="0.01" max="100" step="0.01" value="1" /></label>
            <label>Hill n <output id="hill-out">1.5</output><input id="hill" type="range" min="0.5" max="4" step="0.1" value="1.5" /></label>
            <label>Концентрация <output id="conc-out">1.0</output><input id="conc" type="range" min="-3" max="3" step="0.1" value="0" /></label>
            <div><span class="eyebrow">Эффект</span><div id="dose-out" class="dose-readout">—</div></div>
          </div>
          <p class="note">E = E_max · Cⁿ / (EC₅₀ⁿ + Cⁿ). EC₅₀ — концентрация полумаксимального эффекта; n — наклон/кооперативность. Конкурентный антагонист сдвигает EC₅₀ вправо, не меняя E_max; неконкурентный снижает E_max.</p>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Хиральность</h2><span>R / S</span></div>
        <div class="chiral-layout">
          <figure class="figure" style="margin:0">%%MIRROR_SVG%%</figure>
          <table class="chiral-table">
            <thead><tr><th>Препарат</th><th>Пара</th><th>Почему важно</th></tr></thead>
            <tbody>%%CHIRAL_ROWS%%</tbody>
          </table>
        </div>
        <p class="note">Энантиомеры имеют одинаковую формулу, но разную пространственную укладку. Биологические мишени хиральны, поэтому R- и S-формы могут связываться по-разному. Рацемизация in vivo иногда стирает различие.</p>
      </section>

      <div class="links">
        <a href="../proteins/">Белки →</a>
        <a href="../proton-channels/">Протонные каналы →</a>
        <a href="../catalog/">3D-каталог →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · фарма</div>
      <nav><a href="../">chem/lab</a><a href="../proteins/">белки</a><a href="../catalog/">каталог</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
    <script>
      const DRUGS = %%DRUGS_JS%%;
      const $ = (id) => document.getElementById(id);
      const drugSelect = $('drug');
      const ph = $('ph');
      const updatePka = () => {
        const entry = DRUGS[Number(drugSelect.value)];
        const value = Number(ph.value);
        const fraction = entry.kind === 'acid'
          ? 1 / (1 + 10 ** (entry.pka - value))
          : 1 / (1 + 10 ** (value - entry.pka));
        $('ph-out').textContent = value.toFixed(1);
        $('ion-frac').textContent = (fraction * 100).toFixed(1) + '%';
        $('ion-state').textContent = fraction >= 0.5
          ? (entry.kind === 'acid' ? 'депротонировано' : 'протонировано')
          : (entry.kind === 'acid' ? 'нейтрально' : 'нейтрально');
        $('ion-fill').style.width = (fraction * 100).toFixed(1) + '%';
      };
      drugSelect.addEventListener('change', updatePka);
      ph.addEventListener('input', updatePka);
      updatePka();

      const doseCurve = $('dose-curve');
      const doseMarker = $('dose-marker');
      const drawDose = () => {
        const ec50 = Math.max(0.01, Number($('ec50').value) || 1);
        const hill = Number($('hill').value);
        const logC = Number($('conc').value);
        const W = 760, H = 300, L = 58, R = 20, T = 18, B = 38;
        const x = (value) => L + (value + 3) / 6 * (W - L - R);
        const y = (value) => T + (1 - value) * (H - T - B);
        const pieces = [];
        for (let i = 0; i <= 120; i += 1) {
          const exponent = -3 + 6 * i / 120;
          const concentration = 10 ** exponent;
          const response = concentration ** hill / (ec50 ** hill + concentration ** hill);
          pieces.push(`${i === 0 ? 'M' : 'L'}${x(exponent).toFixed(1)},${y(response).toFixed(1)}`);
        }
        const concentration = 10 ** logC;
        const response = concentration ** hill / (ec50 ** hill + concentration ** hill);
        doseCurve.setAttribute('d', pieces.join(' '));
        const markerX = x(logC);
        doseMarker.setAttribute('x1', markerX.toFixed(1));
        doseMarker.setAttribute('x2', markerX.toFixed(1));
        $('conc-out').textContent = concentration < 1 ? concentration.toFixed(2) : concentration.toFixed(1);
        $('hill-out').textContent = hill.toFixed(1);
        $('dose-out').textContent = (response * 100).toFixed(1) + '%';
      };
      $('ec50').addEventListener('input', drawDose);
      $('hill').addEventListener('input', drawDose);
      $('conc').addEventListener('input', drawDose);
      drawDose();
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
