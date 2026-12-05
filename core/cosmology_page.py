"""Render the flat-LCDM cosmology page.

    python3 core/cosmology_page.py
"""

from __future__ import annotations

import argparse
import json
import math
from html import escape
from pathlib import Path

try:
    from . import constants, cosmology
except ImportError:
    import constants
    import cosmology

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'cosmology-dist' / 'index.html'
MPC_M = 3.0856775814913673e22
YEAR_S = 3.15576e7


def _sci(value: float) -> str:
    return f'{value:.4e}'



def _curvature_chart() -> str:
    width, height = 720, 300
    left, right, top, bottom = 52, 18, 18, 36
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda t: left + t / 1.3 * plot_w
    y = lambda a: top + (1 - a / 1.5) * plot_h
    closed = []
    flat = []
    opened = []
    for index in range(101):
        t = 1.3 * index / 100
        closed.append(f'{x(t):.1f},{y(1.2 * math.sin(math.pi * t)):.1f}' if t <= 1 else '')
        flat.append(f'{x(t):.1f},{y(1.45 * (t / 1.3) ** (2 / 3)):.1f}')
        opened.append(f'{x(t):.1f},{y(0.7 * (math.cosh(1.8 * t) - 1) / (math.cosh(1.8 * 1.3) - 1)):.1f}')
    grid = []
    for value in (0, 0.5, 1.0, 1.5):
        gy = y(value)
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value:.1f}</text>')
    for value in (0, 0.5, 1.0):
        gx = x(value)
        grid.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        grid.append(f'<text x="{gx:.1f}" y="{height-12}" text-anchor="middle">{value:.1f}</text>')
    big_crunch = x(1.0)
    return (
        f'<svg class="curvature-chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Три судьбы вселенной: закрытая, плоская, открытая">'
        + ''.join(grid)
        + f'<polyline points="{" ".join(p for p in closed if p)}" class="closed"/>'
        + f'<polyline points="{" ".join(flat)}" class="flat"/>'
        + f'<polyline points="{" ".join(opened)}" class="open"/>'
        + f'<line x1="{big_crunch:.1f}" y1="{top}" x2="{big_crunch:.1f}" y2="{height-bottom}" class="crunch"/>'
        + f'<text x="{big_crunch-6:.1f}" y="{top+16}" text-anchor="end" class="crunch-label">Big Crunch</text>'
        + '<text x="20" y="14" class="legend closed-label">закрытая</text>'
        + '<text x="120" y="14" class="legend flat-label">плоская</text>'
        + '<text x="210" y="14" class="legend open-label">открытая</text>'
        + f'<text x="{width-right}" y="{height-4}" text-anchor="end">время t</text>'
        + f'<text x="16" y="30">a(t)</text>'
        + '</svg>'
    )

def _observables_chart(rows: list[dict]) -> str:
    width, height = 760, 320
    left, right, top, bottom = 58, 20, 18, 42
    z_max = 5.0
    mu_min, mu_max = 35.0, 50.0
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda z: left + z / z_max * plot_w
    y = lambda mu: top + (1 - (mu - mu_min) / (mu_max - mu_min)) * plot_h
    points = [row for row in rows if row['z'] >= 0.05]
    path = ' '.join(
        ('M' if index == 0 else 'L') + f'{x(row["z"]):.1f},{y(row["distance_modulus"]):.1f}'
        for index, row in enumerate(points)
    )
    grid = []
    for value in (0, 1, 2, 3, 4, 5):
        gx = x(value)
        grid.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        grid.append(f'<text x="{gx:.1f}" y="{height-16}" text-anchor="middle">{value}</text>')
    for value in (35, 40, 45, 50):
        gy = y(value)
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value}</text>')
    marker_x = x(1.0)
    return (
        f'<svg id="obs-chart" class="obs-chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Модуль расстояния μ(z) в плоской ΛCDM">'
        + ''.join(grid)
        + f'<path d="{path}" class="obs-curve"/>'
        + f'<line id="obs-marker" x1="{marker_x:.1f}" y1="{top}" x2="{marker_x:.1f}" y2="{height-bottom}" class="obs-marker"/>'
        + f'<text x="{marker_x+5:.1f}" y="{top+14}" class="obs-marker-label">z = 1.0</text>'
        + f'<text x="{width-right}" y="{height-3}" text-anchor="end">z</text>'
        + f'<text x="16" y="{top+12}">μ(z)</text>'
        + '</svg>'
    )


def _observables_table(values: dict[str, float], redshifts=(0.05, 0.1, 0.5, 1.0, 2.0, 3.0, 5.0)) -> str:
    rows = []
    for z in redshifts:
        row = cosmology.observables(
            z,
            values['h0_km_s_mpc'],
            values['omega_m'],
            values['omega_lambda'],
            values['omega_r'],
            values['omega_k'],
        )
        rows.append(
            f'<tr><td>{z:.2f}</td><td>{row["h_z"]:.1f}</td>'
            f'<td>{row["lookback_gyr"]:.2f}</td><td>{row["comoving_mpc"]:.1f}</td>'
            f'<td>{row["luminosity_mpc"]:.1f}</td><td>{row["angular_mpc"]:.1f}</td>'
            f'<td>{row["distance_modulus"]:.2f}</td></tr>'
        )
    return ''.join(rows)


def render(entries: list[dict] | None = None) -> str:
    entries = entries if entries is not None else constants.load()
    errors = constants.validate(entries)
    if errors:
        raise ValueError('invalid constants:\n' + '\n'.join(errors))
    payload = constants.report(entries)
    computed = payload['derived']
    values = {entry['id']: float(entry['value']) for entry in payload['constants']}
    obs_rows = cosmology.grid(
        z_max=5.0,
        points=101,
        h0=values['h0_km_s_mpc'],
        omega_m=values['omega_m'],
        omega_lambda=values['omega_lambda'],
        omega_r=values['omega_r'],
        omega_k=values['omega_k'],
    )
    data = {
        'c': values['c'],
        'G': values['G'],
        'h0': values['h0_km_s_mpc'],
        'om': values['omega_m'],
        'ol': values['omega_lambda'],
        'orr': values['omega_r'],
        'ok': values['omega_k'],
        'mpc': MPC_M,
        'year': YEAR_S,
    }
    return (
        HTML_TEMPLATE
        .replace('%%DATA%%', json.dumps(data, separators=(',', ':')))
        .replace('%%H0%%', f"{values['h0_km_s_mpc']:.2f}")
        .replace('%%OM%%', f"{values['omega_m']:.4f}")
        .replace('%%OL%%', f"{values['omega_lambda']:.4f}")
        .replace('%%OR%%', f"{values['omega_r']:.2e}")
        .replace('%%AGE%%', f"{computed['age_gyr']:.3f}")
        .replace('%%C2%%', _sci(computed['c2']))
        .replace('%%COEFF%%', _sci(computed['eight_pi_g_over_c4']))
        .replace('%%RHO%%', _sci(computed['rho_c']))
        .replace('%%LAMBDA%%', _sci(computed['lambda_si']))
        .replace('%%LAMBDAC2%%', _sci(computed['lambda_c2']))
        .replace('%%OMK%%', f"{values['omega_k']:.3f}")
        .replace('%%CURVATURE%%', _curvature_chart())
        .replace('%%OBS_CHART%%', _observables_chart(obs_rows))
        .replace('%%OBS_TABLE%%', _observables_table(values))
        .replace('%%OBS_JS%%', json.dumps(obs_rows, ensure_ascii=False, separators=(',', ':')))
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
    <meta name="description" content="chem/lab · космология ΛCDM: 8πG/c⁴, Λc², критическая плотность, H₀ и возраст." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/cosmology/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Космология — chem/lab</title>
    <style>
      :root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --sage:#7fae9b; --coral:#ff5a5f; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
      * { box-sizing:border-box; }
      body { margin:0; color:var(--ink); background:linear-gradient(90deg,#dbe4e9 1px,transparent 1px) 0 0/72px 72px,linear-gradient(#dbe4e9 1px,transparent 1px) 0 0/72px 72px,var(--paper); font-family:var(--body); -webkit-font-smoothing:antialiased; }
      a { color:inherit; }
      a:focus-visible, button:focus-visible, input:focus-visible { outline:2px dashed var(--cobalt); outline-offset:3px; }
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
      .lede { max-width:72ch; margin:18px 0 0; font-size:17px; line-height:1.6; color:var(--muted); }
      .stats { display:flex; flex-wrap:wrap; gap:28px; margin:30px 0 0; padding:16px 0 0; border-top:1px solid var(--line); }
      .stats div { min-width:96px; }
      .stats dt { font-family:var(--display); font-size:34px; font-weight:800; line-height:1; letter-spacing:-.04em; }
      .stats dd { margin:5px 0 0; font-family:var(--mono); font-size:9px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
      .group { margin-top:34px; }
      .group-head { display:flex; align-items:baseline; gap:10px; padding-bottom:9px; border-bottom:1px solid var(--line); }
      .group-head h2 { margin:0; font-family:var(--display); font-size:28px; letter-spacing:-.03em; }
      .group-head span { font-family:var(--mono); font-size:9px; color:var(--muted); }
      .equations { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:10px; margin-top:12px; }
      .equation { padding:15px 17px; border:1px solid var(--line); border-top:3px solid var(--cobalt); border-radius:3px; background:var(--paper-2); font-size:16px; line-height:1.8; }
      .equation h2 { margin:0 0 8px; font-family:var(--mono); font-size:9px; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
      .equation code { font-family:var(--mono); font-size:14px; }
      .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(230px,1fr)); gap:9px; margin-top:12px; }
      .card { padding:13px 14px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .card dt { font-family:var(--mono); font-size:8px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      .card dd { margin:5px 0 0; font-family:var(--mono); font-size:12px; overflow-wrap:anywhere; }
      .budget { margin-top:12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); padding:12px 14px; }
      .bar { display:flex; height:28px; overflow:hidden; border-radius:2px; background:var(--paper); }
      .bar span { display:flex; align-items:center; justify-content:center; font-family:var(--mono); font-size:9px; color:var(--paper-2); white-space:nowrap; overflow:hidden; }
      .bar .dark { background:var(--cobalt); }
      .bar .matter { background:var(--coral); }
      .bar .rad { background:var(--sage); min-width:3px; }
      .budget p { margin:8px 0 0; font-family:var(--mono); font-size:9px; color:var(--muted); }
      .curvature { display:grid; grid-template-columns:minmax(0,1.35fr) minmax(300px,.65fr); gap:12px; margin-top:12px; align-items:stretch; }
      .curvature-chart { display:block; width:100%; height:auto; padding:10px; border:1px solid var(--line); background:var(--paper-2); }
      .curvature-chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .curvature-chart .grid { stroke:var(--line); stroke-width:.8; }
      .curvature-chart polyline { fill:none; stroke-width:2.4; }
      .curvature-chart .closed { stroke:var(--coral); }
      .curvature-chart .flat { stroke:var(--cobalt); }
      .curvature-chart .open { stroke:var(--sage); }
      .curvature-chart .crunch { stroke:var(--coral); stroke-dasharray:4 4; stroke-width:1; }
      .curvature-chart .crunch-label { fill:var(--coral); font-size:9px; }
      .curvature-chart .legend { font-size:10px; }
      .curvature-chart .closed-label { fill:var(--coral); }
      .curvature-chart .flat-label { fill:var(--cobalt); }
      .curvature-chart .open-label { fill:var(--sage); }
      .fates { display:grid; gap:7px; }
      .fate { padding:10px 11px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .fate h3 { margin:0; font-family:var(--display); font-size:19px; letter-spacing:-.02em; }
      .fate p { margin:5px 0 0; font-size:11px; line-height:1.45; color:var(--muted); }
      .fate.closed { border-left:3px solid var(--coral); }
      .fate.flat { border-left:3px solid var(--cobalt); }
      .fate.open { border-left:3px solid var(--sage); }
      .history { margin-top:12px; padding:10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .history-chart { display:block; width:100%; height:auto; }
      .history-chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .history-chart .grid { stroke:var(--line); stroke-width:.8; }
      .history-chart .curve { fill:none; stroke:var(--cobalt); stroke-width:2.4; }
      .history-chart .today { stroke:var(--coral); stroke-dasharray:4 4; stroke-width:1; }
      .history-chart .today-label { fill:var(--coral); font-size:9px; }
      .history-chart .axis { fill:var(--muted); }
      .obs-layout { display:grid; grid-template-columns:minmax(0,1.3fr) minmax(280px,.7fr); gap:12px; margin-top:12px; align-items:start; }
      .obs-chart { display:block; width:100%; height:auto; padding:10px; border:1px solid var(--line); background:var(--paper-2); }
      .obs-chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .obs-chart .grid { stroke:var(--line); stroke-width:.8; }
      .obs-chart .obs-curve { fill:none; stroke:var(--cobalt); stroke-width:2.4; }
      .obs-chart .obs-marker { stroke:var(--coral); stroke-dasharray:4 4; stroke-width:1; }
      .obs-chart .obs-marker-label { fill:var(--coral); font-size:9px; }
      .obs-panel { padding:12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .obs-controls label { display:block; font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .obs-controls input { width:100%; margin-top:6px; accent-color:var(--cobalt); }
      .obs-controls output { float:right; color:var(--ink); }
      .obs-readout { display:grid; grid-template-columns:1fr 1fr; gap:7px; margin-top:11px; }
      .obs-readout div { padding:7px 8px; border:1px solid var(--line); border-radius:2px; }
      .obs-readout dt { font-family:var(--mono); font-size:8px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .obs-readout dd { margin:4px 0 0; font-family:var(--mono); font-size:12px; }
      .obs-table { width:100%; margin-top:10px; border-collapse:collapse; font-size:10px; background:var(--paper-2); }
      .obs-table th, .obs-table td { padding:7px 8px; border:1px solid var(--line); text-align:right; }
      .obs-table th { font-family:var(--mono); font-size:8px; letter-spacing:.05em; text-transform:uppercase; color:var(--muted); }
      .obs-table td:first-child, .obs-table th:first-child { text-align:left; }
      .calculator { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)) auto; gap:10px; align-items:end; margin-top:12px; padding:15px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .calculator label { display:block; font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .calculator input { width:100%; margin-top:5px; padding:8px 9px; border:1px solid var(--line); border-radius:2px; background:var(--paper); color:var(--ink); font-family:var(--mono); font-size:12px; }
      .calculator button { height:35px; padding:0 12px; border:1px solid var(--ink); border-radius:2px; background:var(--ink); color:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; cursor:pointer; }
      .outputs { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:9px; margin-top:9px; }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:24px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .curvature,.obs-layout{grid-template-columns:1fr} }
      @media (max-width:760px) { .top{padding:15px 18px;align-items:flex-start;flex-direction:column;gap:10px}.wrap{padding:30px 18px 48px}.calculator{grid-template-columns:1fr}footer.page-foot{padding:18px;flex-direction:column} }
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
        <p class="eyebrow">COSMOLOGY / FLAT ΛCDM</p>
        <h1>Космология <em>ΛCDM</em>.</h1>
        <p class="lede">Эйнштейн, Фридман и энергетический бюджет Вселенной. 8πG/c⁴ связывает энергию с кривизной; Λc²/3 задаёт ускоренное расширение.</p>
        <dl class="stats">
          <div><dt>%%H0%%</dt><dd>H₀, км/с/Мпк</dd></div>
          <div><dt>%%OM%%</dt><dd>Ω_m</dd></div>
          <div><dt>%%OL%%</dt><dd>Ω_Λ</dd></div>
          <div><dt>%%AGE%%</dt><dd>млрд лет</dd></div>
        </dl>
      </section>

      <section class="group">
        <div class="group-head"><h2>Уравнения</h2><span>SI</span></div>
        <div class="equations">
          <article class="equation"><h2>Эйнштейн</h2><code>G<sub>μν</sub> + Λg<sub>μν</sub> = (8πG/c⁴) T<sub>μν</sub></code></article>
          <article class="equation"><h2>Фридман</h2><code>H² = 8πGρ/3 + Λc²/3 − kc²/a²</code></article>
          <article class="equation"><h2>Критическая плотность</h2><code>ρ_c = 3H₀²/(8πG)</code></article>
          <article class="equation"><h2>Λ из Ω</h2><code>Λ = 3Ω_ΛH₀²/c²</code></article>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Производные значения</h2><span>Planck 2018</span></div>
        <div class="cards">
          <dl class="card"><dt>c²</dt><dd>%%C2%% м²/с²</dd></dl>
          <dl class="card"><dt>8πG/c⁴</dt><dd>%%COEFF%% м·кг⁻¹·с²</dd></dl>
          <dl class="card"><dt>ρ_c</dt><dd>%%RHO%% кг/м³</dd></dl>
          <dl class="card"><dt>Λ</dt><dd>%%LAMBDA%% м⁻²</dd></dl>
          <dl class="card"><dt>Λc²</dt><dd>%%LAMBDAC2%% с⁻²</dd></dl>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Бюджет плотности</h2><span>Ω</span></div>
        <div class="budget">
          <div class="bar" aria-label="Доли Ω_Λ, Ω_m, Ω_r">
            <span class="dark" style="width:68.89%">Ω_Λ 68.89%</span>
            <span class="matter" style="width:31.11%">Ω_m 31.11%</span>
            <span class="rad" style="width:0.5%">Ω_r</span>
          </div>
          <p>Ω_Λ = %%OL%% · Ω_m = %%OM%% · Ω_r = %%OR%% · Ω_k = %%OMK%%</p>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Кривизна и судьба</h2><span>Ω_k = %%OMK%%</span></div>
        <div class="curvature">
          %%CURVATURE%%
          <div class="fates">
            <article class="fate closed"><h3>Закрытая</h3><p>Ω_k &lt; 0, положительная кривизна. В простой модели без Λ расширение сменяется сжатием — Big Crunch, «схлопнутая» вселенная. Λ может остановить сжатие.</p></article>
            <article class="fate flat"><h3>Плоская</h3><p>Ω_k = 0, параболический случай. Расширение замедляется, но стремится к остановке асимптотически; с Λ — ускоряется.</p></article>
            <article class="fate open"><h3>Открытая</h3><p>Ω_k &gt; 0, отрицательная кривизна, гиперболический случай. Расширение продолжается вечно.</p></article>
          </div>
        </div>
        <p class="note">Ω_k = 1 − Ω_m − Ω_Λ − Ω_r. В Planck 2018 плоская модель совместима с Ω_k ≈ 0; кривые выше — качественная схема без радиации.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Наблюдаемые от z</h2><span>H(z), χ, dL, dA, μ</span></div>
        <div class="obs-layout">
          <figure class="figure" style="margin:0">%%OBS_CHART%%</figure>
          <div class="obs-panel">
            <div class="obs-controls">
              <label>Красное смещение z <output id="obs-z-out">1.00</output><input id="obs-z" type="range" min="0.05" max="5" step="0.05" value="1" /></label>
            </div>
            <div class="obs-readout">
              <div><dt>H(z), км/с/Мпк</dt><dd id="obs-h">—</dd></div>
              <div><dt>lookback, млрд лет</dt><dd id="obs-lookback">—</dd></div>
              <div><dt>χ, Мпк</dt><dd id="obs-chi">—</dd></div>
              <div><dt>dL, Мпк</dt><dd id="obs-dl">—</dd></div>
              <div><dt>dA, Мпк</dt><dd id="obs-da">—</dd></div>
              <div><dt>μ, mag</dt><dd id="obs-mu">—</dd></div>
            </div>
          </div>
        </div>
        <table class="obs-table">
          <thead><tr><th>z</th><th>H(z), км/с/Мпк</th><th>lookback, млрд лет</th><th>χ, Мпк</th><th>dL, Мпк</th><th>dA, Мпк</th><th>μ, mag</th></tr></thead>
          <tbody>%%OBS_TABLE%%</tbody>
        </table>
        <p class="note">Плоская ΛCDM: E²(z) = Ω_m(1+z)³ + Ω_r(1+z)⁴ + Ω_Λ + Ω_k(1+z)². χ — comoving distance; dL = (1+z)dM; dA = dM/(1+z); μ = 5 log₁₀(dL/10 pc).</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Калькулятор</h2><span>плоская ΛCDM</span></div>
        <div class="calculator">
          <label>H₀, км/с/Мпк<input id="in-h0" type="number" step="0.01" value="%%H0%%" /></label>
          <label>Ω_m<input id="in-om" type="number" step="0.001" value="%%OM%%" /></label>
          <label>Ω_Λ<input id="in-ol" type="number" step="0.001" value="%%OL%%" /></label>
          <button id="calc" type="button">Пересчитать</button>
        </div>
        <div class="outputs">
          <dl class="card"><dt>H₀, с⁻¹</dt><dd id="out-h0">—</dd></dl>
          <dl class="card"><dt>ρ_c, кг/м³</dt><dd id="out-rho">—</dd></dl>
          <dl class="card"><dt>Λ, м⁻²</dt><dd id="out-lambda">—</dd></dl>
          <dl class="card"><dt>Λc², с⁻²</dt><dd id="out-lambdac2">—</dd></dl>
          <dl class="card"><dt>Ω_k = 1 − Ω_m − Ω_Λ − Ω_r</dt><dd id="out-ok">—</dd></dl>
          <dl class="card"><dt>Возраст, млрд лет</dt><dd id="out-age">—</dd></dl>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>История расширения</h2><span>a(t) из уравнения Фридмана</span></div>
        <div class="history">
          <svg id="history-chart" class="history-chart" viewBox="0 0 760 300" role="img" aria-label="Масштабный фактор a(t)"></svg>
          <p class="note">Численное интегрирование da/dt = H₀ a E(a), где E² = Ω_m a⁻³ + Ω_r a⁻⁴ + Ω_Λ + Ω_k a⁻². Радиация включена; кривые строятся для введённых H₀, Ω_m и Ω_Λ.</p>
        </div>
      </section>

      <div class="links">
        <a href="../constants/">Все константы →</a>
        <a href="../orbits/">Орбиты →</a>
        <a href="../qcd/">КХД →</a>
        <a href="../particles/">Каталог частиц →</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · космология</div>
      <nav><a href="../">chem/lab</a><a href="../constants/">константы</a><a href="../qcd/">КХД</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
    <script>
      const DATA = %%DATA%%;
      const $ = (id) => document.getElementById(id);
      const fmt = (value, digits = 4) => value.toExponential(digits);
      const update = () => {
        const h0 = Number($('in-h0').value) * 1000 / DATA.mpc;
        const om = Number($('in-om').value);
        const ol = Number($('in-ol').value);
        const orr = DATA.orr;
        const ok = 1 - om - ol - orr;
        const E = (a) => Math.sqrt(Math.max(
          om * a ** -3 + orr * a ** -4 + ol + ok * a ** -2,
          0,
        ));
        const rho = 3 * h0 * h0 / (8 * Math.PI * DATA.G);
        const lambda = 3 * ol * h0 * h0 / (DATA.c * DATA.c);
        const age = (() => {
          const steps = 600;
          const low = 1e-5;
          const high = 1;
          const step = (high - low) / steps;
          const f = (a) => 1 / (a * Math.max(E(a), 1e-30));
          let sum = f(low) + f(high);
          for (let i = 1; i < steps; i += 1) sum += (i % 2 ? 4 : 2) * f(low + i * step);
          return (step / 3) * sum / h0 / DATA.year / 1e9;
        })();
        $('out-h0').textContent = fmt(h0);
        $('out-rho').textContent = fmt(rho);
        $('out-lambda').textContent = fmt(lambda);
        $('out-lambdac2').textContent = fmt(lambda * DATA.c * DATA.c);
        $('out-ok').textContent = ok.toFixed(4);
        $('out-age').textContent = age.toFixed(3);
        drawHistory(h0, E, age);
      };

      const drawHistory = (h0, E, age) => {
        const svg = $('history-chart');
        const W = 760, H = 300, L = 58, R = 18, T = 18, B = 36;
        const steps = 420, a0 = 1e-4, aMax = 1.3;
        const points = [];
        let t = 0;
        let previous = a0;
        let previousRate = 1 / (previous * Math.max(E(previous), 1e-30));
        for (let i = 1; i <= steps; i += 1) {
          const a = a0 + (aMax - a0) * i / steps;
          const rate = 1 / (a * Math.max(E(a), 1e-30));
          if (!Number.isFinite(rate) || rate <= 0) break;
          t += 0.5 * (previousRate + rate) * (a - previous) / h0 / DATA.year / 1e9;
          if (!Number.isFinite(t)) break;
          points.push([t, a]);
          previous = a;
          previousRate = rate;
        }
        if (!points.length) {
          svg.innerHTML = '<text x="20" y="24">нет решения для этих параметров</text>';
          return;
        }
        const timeMax = Math.max(points[points.length - 1][0], 1e-6);
        const x = (value) => L + value / timeMax * (W - L - R);
        const y = (value) => T + (1 - value / aMax) * (H - T - B);
        const path = points.map((point, index) =>
          `${index ? 'L' : 'M'}${x(point[0]).toFixed(1)},${y(point[1]).toFixed(1)}`
        ).join(' ');
        const grid = [];
        for (let tick = 0; tick <= 4; tick += 1) {
          const gx = L + tick / 4 * (W - L - R);
          const value = timeMax * tick / 4;
          grid.push(`<line x1="${gx.toFixed(1)}" y1="${T}" x2="${gx.toFixed(1)}" y2="${H - B}" class="grid"/>`);
          grid.push(`<text x="${gx.toFixed(1)}" y="${H - 16}" text-anchor="middle">${value.toFixed(1)}</text>`);
        }
        for (let tick = 0; tick <= 4; tick += 1) {
          const gy = T + tick / 4 * (H - T - B);
          const value = aMax * (1 - tick / 4);
          grid.push(`<line x1="${L}" y1="${gy.toFixed(1)}" x2="${W - R}" y2="${gy.toFixed(1)}" class="grid"/>`);
          grid.push(`<text x="${L - 7}" y="${(gy + 3).toFixed(1)}" text-anchor="end">${value.toFixed(2)}</text>`);
        }
        const todayX = x(age);
        svg.innerHTML = grid.join('') +
          `<path d="${path}" class="curve"/>` +
          `<line x1="${todayX.toFixed(1)}" y1="${T}" x2="${todayX.toFixed(1)}" y2="${H - B}" class="today"/>` +
          `<text x="${(todayX + 4).toFixed(1)}" y="${T + 12}" class="today-label">сегодня</text>` +
          `<text x="${W - R}" y="${H - 3}" text-anchor="end">t, млрд лет</text>` +
          `<text x="14" y="28">a(t)</text>`;
      };
      $('calc').addEventListener('click', update);
      update();

      const OBS = %%OBS_JS%%;
      const obsSlider = $('obs-z');
      const updateObservables = () => {
        const z = Number(obsSlider.value);
        let row = OBS[0];
        for (const candidate of OBS) {
          if (Math.abs(candidate.z - z) < Math.abs(row.z - z)) row = candidate;
        }
        $('obs-z-out').textContent = z.toFixed(2);
        $('obs-h').textContent = row.h_z.toFixed(1);
        $('obs-lookback').textContent = row.lookback_gyr.toFixed(2);
        $('obs-chi').textContent = row.comoving_mpc.toFixed(1);
        $('obs-dl').textContent = row.luminosity_mpc.toFixed(1);
        $('obs-da').textContent = row.angular_mpc.toFixed(1);
        $('obs-mu').textContent = row.distance_modulus.toFixed(2);
        const marker = $('obs-marker');
        if (marker) {
          const x = 58 + row.z / 5 * (760 - 58 - 20);
          marker.setAttribute('x1', x.toFixed(1));
          marker.setAttribute('x2', x.toFixed(1));
        }
      };
      obsSlider.addEventListener('input', updateObservables);
      updateObservables();
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
