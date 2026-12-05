"""Render the orbital-mechanics page.

    python3 core/orbits_page.py
"""

from __future__ import annotations

import argparse
import json
import math
from html import escape
from pathlib import Path

try:
    from . import orbits
except ImportError:
    import orbits

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'orbits-dist' / 'index.html'

R_MIN = orbits.R_EARTH
R_MAX = 5.0e8
V_MAX = 13.0e3


def _km(value: float | None) -> str:
    if value is None or not math.isfinite(value):
        return '∞'
    return f'{value / 1000:,.0f}'.replace(',', ' ')


def _speed(value: float) -> str:
    return f'{value / 1000:.2f}'


def _energy(value: float) -> str:
    return f'{value / 1e6:.2f}'


def _period(seconds: float | None) -> str:
    if seconds is None or not math.isfinite(seconds):
        return '—'
    hours = seconds / 3600
    if hours < 48:
        return f'{hours:.1f} ч'
    return f'{hours / 24:.1f} сут'


def _ecc(value: float) -> str:
    return f'{value:.3f}'


def _chart_x(radius: float) -> float:
    left, right = 58, 20
    low, high = math.log10(R_MIN), math.log10(R_MAX)
    return left + (math.log10(radius) - low) / (high - low) * (760 - left - right)


def _chart_y(speed: float) -> float:
    top, bottom = 18, 40
    return top + (1 - speed / V_MAX) * (320 - top - bottom)


def _velocity_chart() -> str:
    width, height = 760, 320
    left, right, top, bottom = 58, 20, 18, 40
    plot_w = width - left - right
    plot_h = height - top - bottom
    low, high = math.log10(R_MIN), math.log10(R_MAX)
    x = lambda r: left + (math.log10(r) - low) / (high - low) * plot_w
    y = lambda v: top + (1 - v / V_MAX) * plot_h
    circular = []
    escaping = []
    for index in range(161):
        radius = 10 ** (low + (high - low) * index / 160)
        circular.append(f'{x(radius):.1f},{y(orbits.circular_velocity(radius)):.1f}')
        escaping.append(f'{x(radius):.1f},{y(orbits.escape_velocity(radius)):.1f}')
    grid = []
    for tick in (1e4, 1e5):
        gx = x(tick)
        grid.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        label = '10⁴' if tick == 1e4 else '10⁵'
        grid.append(f'<text x="{gx:.1f}" y="{height-15}" text-anchor="middle">{label}</text>')
    for value in (0, 4, 8, 12):
        gy = y(value * 1000)
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value}</text>')
    marker_x = x(6771.0e3)
    marker_y = y(7660.0)
    return (
        f'<svg id="velocity-chart" class="velocity-chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Круговая и вторая космическая скорость как функции радиуса">'
        + ''.join(grid)
        + f'<polyline points="{" ".join(circular)}" class="curve circular"/>'
        + f'<polyline points="{" ".join(escaping)}" class="curve escaping"/>'
        + f'<circle id="orbit-marker" cx="{marker_x:.1f}" cy="{marker_y:.1f}" r="5.5" class="marker bound"/>'
        + '<text x="66" y="34" class="legend circular-label">v_c</text>'
        + '<text x="104" y="34" class="legend escaping-label">v_esc</text>'
        + f'<text x="{width-right}" y="{height-3}" text-anchor="end">r, км (лог)</text>'
        + f'<text x="16" y="{top+12}">v, км/с</text>'
        + '</svg>'
    )


def _preset_options() -> str:
    return ''.join(
        f'<option value="{entry["id"]}">{escape(entry["name_ru"])}</option>'
        for entry in orbits.PRESETS
    )


def _preset_rows() -> str:
    rows = []
    for entry in orbits.PRESETS:
        values = orbits.orbit(entry['radius_km'] * 1000, entry['speed_km_s'] * 1000)
        rows.append(
            f'<tr><td><b>{escape(entry["name_ru"])}</b></td>'
            f'<td>{_km(values["radius"] * 1000)}</td>'
            f'<td>{_speed(values["speed"])}</td>'
            f'<td>{_speed(values["circular_speed"])}</td>'
            f'<td>{_speed(values["escape_speed"])}</td>'
            f'<td>{_energy(values["energy"])}</td>'
            f'<td>{_ecc(values["eccentricity"])}</td>'
            f'<td>{_period(values["period"])}</td></tr>'
        )
    return ''.join(rows)


def render() -> str:
    return (
        HTML_TEMPLATE
        .replace('%%PRESET_OPTIONS%%', _preset_options())
        .replace('%%PRESET_ROWS%%', _preset_rows())
        .replace('%%VELOCITY_CHART%%', _velocity_chart())
        .replace('%%DATA_JS%%', json.dumps(
            {
                'mu': orbits.MU_EARTH,
                'earthRadius': orbits.R_EARTH,
                'G': orbits.G,
                'mpc': orbits.MPC_M,
                'presets': [
                    {
                        'id': entry['id'],
                        'name_ru': entry['name_ru'],
                        'radius_km': entry['radius_km'],
                        'speed_km_s': entry['speed_km_s'],
                    }
                    for entry in orbits.PRESETS
                ],
            },
            ensure_ascii=False,
            separators=(',', ':'),
        ))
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
    <meta name="description" content="chem/lab · орбитальная механика: удельная энергия, vis-viva, круговая и вторая космическая скорость." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/orbits/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Орбиты: энергия, vis-viva и убегание — chem/lab</title>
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
      .equations { display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:1px; margin-top:12px; border:1px solid var(--line); background:var(--line); }
      .equation { padding:13px 14px; background:var(--paper-2); }
      .equation h3 { margin:0 0 7px; font-family:var(--mono); font-size:8px; font-weight:500; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      .equation code { font-family:var(--mono); font-size:14px; color:var(--ink); }
      .orbit-layout { display:grid; grid-template-columns:minmax(0,1.25fr) minmax(300px,.75fr); gap:12px; margin-top:12px; align-items:start; }
      .panel { padding:14px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .panel h3 { margin:0 0 10px; font-family:var(--display); font-size:21px; letter-spacing:-.02em; }
      .control { margin-bottom:12px; }
      .control label { display:block; font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .control output { float:right; color:var(--ink); }
      .control input, .control select { width:100%; margin-top:6px; padding:7px 8px; border:1px solid var(--line); border-radius:2px; background:var(--paper); color:var(--ink); font-family:var(--mono); font-size:11px; }
      .control input[type=range] { padding:0; accent-color:var(--cobalt); }
      .readout { display:grid; grid-template-columns:1fr 1fr; gap:7px; margin-top:10px; }
      .readout div { padding:7px 8px; border:1px solid var(--line); border-radius:2px; }
      .readout dt { font-family:var(--mono); font-size:8px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .readout dd { margin:4px 0 0; font-family:var(--mono); font-size:12px; }
      .readout .wide { grid-column:1 / -1; }
      .readout .wide dd { font-size:13px; }
      .chart-wrap { padding:10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .velocity-chart { display:block; width:100%; height:auto; }
      .velocity-chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .velocity-chart .grid { stroke:var(--line); stroke-width:.8; }
      .velocity-chart .curve { fill:none; stroke-width:2.4; }
      .velocity-chart .curve.circular { stroke:var(--cobalt); }
      .velocity-chart .curve.escaping { stroke:var(--coral); stroke-dasharray:6 4; }
      .velocity-chart .marker { stroke:var(--ink); stroke-width:1.5; }
      .velocity-chart .marker.bound { fill:var(--sulfur); }
      .velocity-chart .marker.unbound { fill:var(--coral); }
      .velocity-chart .circular-label { fill:var(--cobalt); }
      .velocity-chart .escaping-label { fill:var(--coral); }
      .preset-table { width:100%; margin-top:12px; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
      .preset-table th, .preset-table td { padding:8px 9px; border:1px solid var(--line); text-align:right; white-space:nowrap; }
      .preset-table th { font-family:var(--mono); font-size:8px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .preset-table td:first-child, .preset-table th:first-child { text-align:left; white-space:normal; }
      .preset-table td b { font-weight:600; }
      .note { margin-top:18px; padding:11px 13px; border:1px dashed var(--line); font-family:var(--mono); font-size:9px; line-height:1.6; color:var(--muted); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .orbit-layout{grid-template-columns:1fr} }
      @media (max-width:760px) { .top{flex-direction:column;align-items:flex-start}.top nav{width:100%;flex-direction:column;align-items:flex-start;gap:8px}.wrap{padding:30px 18px 48px}footer.page-foot{padding:18px;flex-direction:column} }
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
        <p class="eyebrow">ORBITS / SPECIFIC ENERGY / VIS-VIVA</p>
        <h1>Орбиты: <em>энергия</em> и скорость.</h1>
        <p class="lede">Удельная энергия ε = v²/2 − μ/r решает судьбу аппарата: отрицательная — эллипс, ноль — парабола убегания, положительная — гипербола. Ниже интерактивный калькулятор и кривые круговой и второй космической скорости.</p>
        <dl class="stats">
          <div><dt>7.91</dt><dd>v_c у поверхности, км/с</dd></div>
          <div><dt>11.19</dt><dd>v_esc у поверхности, км/с</dd></div>
          <div><dt>3.986·10¹⁴</dt><dd>μ Земли, м³/с²</dd></div>
          <div><dt>2π√(a³/μ)</dt><dd>период Кеплера</dd></div>
        </dl>
      </section>

      <section class="group">
        <div class="group-head"><h2>Уравнения</h2><span>двухтельная задача, СИ</span></div>
        <div class="equations">
          <article class="equation"><h3>Удельная энергия</h3><code>ε = v²/2 − μ/r</code></article>
          <article class="equation"><h3>Vis-viva</h3><code>v² = μ(2/r − 1/a)</code></article>
          <article class="equation"><h3>Круговая</h3><code>v_c = √(μ/r)</code></article>
          <article class="equation"><h3>Убегание</h3><code>v_esc = √(2μ/r)</code></article>
          <article class="equation"><h3>Период</h3><code>T = 2π√(a³/μ)</code></article>
          <article class="equation"><h3>Эксцентриситет</h3><code>e = √(1 + 2εh²/μ²)</code></article>
          <article class="equation"><h3>Фридман (Λ = 0)</h3><code>H² = 8πGρ/3 − kc²/R²</code></article>
          <article class="equation"><h3>Критическая плотность</h3><code>ρ_c = 3H²/(8πG)</code></article>
          <article class="equation"><h3>Энергия оболочки</h3><code>ε = ½R²·(8πG/3)(ρ_c − ρ)</code></article>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Калькулятор</h2><span>тангенциальный запуск</span></div>
        <div class="orbit-layout">
          <div class="chart-wrap">%%VELOCITY_CHART%%</div>
          <div class="panel">
            <h3>Состояние (r, v)</h3>
            <div class="control">
              <label for="preset">Сценарий</label>
              <select id="preset">%%PRESET_OPTIONS%%</select>
            </div>
            <div class="control">
              <label for="r">Радиус r <output id="r-out">6 771 км</output></label>
              <input id="r" type="range" min="3.8041" max="5.6990" step="0.0001" value="3.8306" />
            </div>
            <div class="control">
              <label for="v">Скорость v <output id="v-out">7.66 км/с</output></label>
              <input id="v" type="range" min="0" max="12" step="0.01" value="7.66" />
            </div>
            <div class="readout" aria-live="polite">
              <div><dt>ε</dt><dd id="out-energy">—</dd></div>
              <div><dt>v / v_c</dt><dd id="out-ratio">—</dd></div>
              <div><dt>v_c</dt><dd id="out-vc">—</dd></div>
              <div><dt>v_esc</dt><dd id="out-vesc">—</dd></div>
              <div><dt>a</dt><dd id="out-axis">—</dd></div>
              <div><dt>e</dt><dd id="out-ecc">—</dd></div>
              <div><dt>Период T</dt><dd id="out-period">—</dd></div>
              <div><dt>Тип орбиты</dt><dd id="out-kind">—</dd></div>
            </div>
          </div>
        </div>
        <p class="note">ε — удельная энергия, МДж/кг. a — большая полуось (для гиперболы формально отрицательна, здесь знак сохраняется). r — либо перицентр, либо апоцентр в зависимости от v/v_c. Расчёт идеализирован: точечные массы, без сопротивления атмосферы и возмущений.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Связь с космологией</h2><span>ньютоновский аналог, Λ = 0</span></div>
        <div class="orbit-layout">
          <div class="panel">
            <h3>Хаббл и плотность</h3>
            <div class="control">
              <label for="h0">H₀ <output id="h0-out">67.4 км/с/Мпк</output></label>
              <input id="h0" type="range" min="50" max="90" step="0.1" value="67.4" />
            </div>
            <div class="control">
              <label for="omega">Ω = ρ/ρ_c <output id="omega-out">1.00</output></label>
              <input id="omega" type="range" min="0.05" max="2" step="0.01" value="1" />
            </div>
            <div class="readout" aria-live="polite">
              <div><dt>ρ_c</dt><dd id="cosmo-rhoc">—</dd></div>
              <div><dt>ρ</dt><dd id="cosmo-rho">—</dd></div>
              <div><dt>ε / R²</dt><dd id="cosmo-energy">—</dd></div>
              <div><dt>Судьба</dt><dd id="cosmo-fate">—</dd></div>
            </div>
          </div>
          <div class="panel">
            <h3>Как читать</h3>
            <p style="margin:0;font-size:11px;line-height:1.55;color:var(--muted)">Тот же знак ε = v²/2 − GM/R, что и у спутника, решает судьбу однородной вселенной: при ρ &gt; ρ_c энергия отрицательна (замкнутая, k = +1), при ρ = ρ_c равна нулю (плоская, k = 0), при ρ &lt; ρ_c положительна (открытая, k = −1). Для оболочки радиуса R: v = H₀R и M = (4/3)πρR³, поэтому ε = ½R²·(8πG/3)(ρ_c − ρ).</p>
          </div>
        </div>
        <p class="note">Факт-чек: в записи «H² = 8πG/3 · ρ_crit · R^(1/3)» степень неверна — размерность не сходится. Умножение уравнения Фридмана на R² даёт H²R² = (8πG/3)ρR² − kc², то есть R², а не R^(1/3). Критическая плотность — ρ_c = 3H²/(8πG); при H₀ = 67.4 км/с/Мпк это ≈ 8.5·10⁻²⁷ кг/м³. Здесь Λ = 0; в реальной ΛCDM полная Ω близка к 1 за счёт тёмной энергии.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Сценарии</h2><span>Земля, μ = GM</span></div>
        <table class="preset-table">
          <thead><tr><th>Орбита</th><th>r, км</th><th>v, км/с</th><th>v_c, км/с</th><th>v_esc, км/с</th><th>ε, МДж/кг</th><th>e</th><th>T</th></tr></thead>
          <tbody>%%PRESET_ROWS%%</tbody>
        </table>
      </section>

      <div class="links">
        <a href="../cosmology/">Космология →</a>
        <a href="../constants/">Константы →</a>
        <a href="../maxwell/">Максвелл →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · орбиты</div>
      <nav><a href="../">chem/lab</a><a href="../cosmology/">космология</a><a href="../constants/">константы</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
    <script>
      const DATA = %%DATA_JS%%;
      const $ = (id) => document.getElementById(id);
      const R_MIN = DATA.earthRadius;
      const R_MAX = 5.0e8;
      const V_MAX = 13.0e3;
      const rSlider = $('r');
      const vSlider = $('v');
      const marker = $('orbit-marker');
      const chartX = (radius) => 58 + (Math.log10(radius) - Math.log10(R_MIN)) / (Math.log10(R_MAX) - Math.log10(R_MIN)) * (760 - 58 - 20);
      const chartY = (speed) => 18 + (1 - speed / V_MAX) * (320 - 18 - 40);
      const km = (value) => Math.round(value).toLocaleString('ru-RU');
      const period = (seconds) => {
        if (!Number.isFinite(seconds)) return '—';
        const hours = seconds / 3600;
        return hours < 48 ? hours.toFixed(1) + ' ч' : (hours / 24).toFixed(1) + ' сут';
      };
      const update = () => {
        const radius = 10 ** Number(rSlider.value) * 1000;
        const speed = Number(vSlider.value) * 1000;
        const mu = DATA.mu;
        const vc = Math.sqrt(mu / radius);
        const vesc = Math.sqrt(2 * mu / radius);
        const energy = speed * speed / 2 - mu / radius;
        const h = radius * speed;
        const axis = energy === 0 ? Infinity : -mu / (2 * energy);
        let ecc = Math.sqrt(Math.max(0, 1 + 2 * energy * h * h / (mu * mu)));
        if (energy < 0) ecc = Math.min(1, ecc);
        const ratio = speed / vc;
        let kind;
        if (Math.abs(ratio - 1) <= 2e-3) kind = 'круговая';
        else if (ratio < 1) kind = 'эллипс · r — апоцентр';
        else if (ratio < Math.SQRT2 - 2e-3) kind = 'эллипс · r — перицентр';
        else if (Math.abs(ratio - Math.SQRT2) <= 2e-3) kind = 'парабола · убегание';
        else kind = 'гипербола · убегание';
        $('r-out').textContent = km(radius / 1000) + ' км';
        $('v-out').textContent = (speed / 1000).toFixed(2) + ' км/с';
        $('out-energy').textContent = (energy / 1e6).toFixed(2) + ' МДж/кг';
        $('out-ratio').textContent = ratio.toFixed(3);
        $('out-vc').textContent = (vc / 1000).toFixed(2) + ' км/с';
        $('out-vesc').textContent = (vesc / 1000).toFixed(2) + ' км/с';
        $('out-axis').textContent = Number.isFinite(axis) ? km(axis / 1000) + ' км' : '∞';
        $('out-ecc').textContent = ecc.toFixed(3);
        $('out-period').textContent = period(energy < 0 ? 2 * Math.PI * Math.sqrt(axis ** 3 / mu) : NaN);
        $('out-kind').textContent = kind;
        marker.setAttribute('cx', chartX(radius).toFixed(1));
        marker.setAttribute('cy', chartY(speed).toFixed(1));
        marker.setAttribute('class', energy < 0 ? 'marker bound' : 'marker unbound');
      };
      rSlider.addEventListener('input', update);
      vSlider.addEventListener('input', update);
      $('preset').addEventListener('change', () => {
        const entry = DATA.presets.find((candidate) => candidate.id === $('preset').value);
        if (!entry) return;
        rSlider.value = Math.log10(entry.radius_km).toFixed(4);
        vSlider.value = entry.speed_km_s;
        update();
      });
      update();

      const updateCosmo = () => {
        const h0 = Number($('h0').value);
        const omega = Number($('omega').value);
        const H = h0 * 1000 / DATA.mpc;
        const rhoC = 3 * H * H / (8 * Math.PI * DATA.G);
        const rho = omega * rhoC;
        const epsOverR2 = 0.5 * H * H * (1 - omega);
        $('h0-out').textContent = h0.toFixed(1) + ' км/с/Мпк';
        $('omega-out').textContent = omega.toFixed(2);
        $('cosmo-rhoc').textContent = rhoC.toExponential(2) + ' кг/м³';
        $('cosmo-rho').textContent = rho.toExponential(2) + ' кг/м³';
        $('cosmo-energy').textContent = (Math.abs(epsOverR2) < 1e-40 ? '0' : epsOverR2.toExponential(2)) + ' с⁻²';
        $('cosmo-fate').textContent = Math.abs(omega - 1) < 1e-3
          ? 'плоская · ε = 0'
          : (omega > 1 ? 'замкнутая · ε < 0' : 'открытая · ε > 0');
      };
      $('h0').addEventListener('input', updateCosmo);
      $('omega').addEventListener('input', updateCosmo);
      updateCosmo();
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
