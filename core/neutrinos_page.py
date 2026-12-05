"""Render the schematic neutrino-oscillation page.

    python3 core/neutrinos_page.py
"""

from __future__ import annotations

import argparse
import math
from html import escape
from pathlib import Path

try:
    from . import neutrinos
except ImportError:
    import neutrinos

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'neutrinos-dist' / 'index.html'


def _chart() -> str:
    width, height = 760, 300
    left, right, top, bottom = 58, 20, 18, 38
    x_max = 1200
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda value: left + value / x_max * plot_w
    y = lambda value: top + (1 - value) * plot_h
    curves = (
        ('normal', neutrinos.curve(x_max, 1.0, 180, hierarchy='normal'), 'curve'),
        ('inverted', neutrinos.curve(x_max, 1.0, 180, hierarchy='inverted'), 'curve inverted'),
        ('matter', neutrinos.curve(x_max, 1.0, 180, hierarchy='normal', matter=True, density_g_cm3=3.0), 'curve matter'),
    )
    paths = []
    for label, points, klass in curves:
        path = ' '.join(
            ('M' if index == 0 else 'L') + f'{x(l):.1f},{y(p):.1f}'
            for index, (l, p) in enumerate(points)
        )
        paths.append(f'<path d="{path}" class="{klass}"/>')
    grid = []
    for value in (0, 200, 400, 600, 800, 1000, 1200):
        gx = x(value)
        grid.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        grid.append(f'<text x="{gx:.1f}" y="{height-14}" text-anchor="middle">{value}</text>')
    for value in (0, 0.25, 0.5, 0.75, 1):
        gy = y(value)
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value:.2f}</text>')
    marker_x = x(295)
    return (
        f'<svg id="osc-chart" class="chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Вероятность νμ → ντ в зависимости от L/E: normal, inverted и MSW">'
        + ''.join(grid)
        + ''.join(paths)
        + f'<line id="marker" x1="{marker_x:.1f}" y1="{top}" x2="{marker_x:.1f}" y2="{height-bottom}" class="marker"/>'
        + f'<text x="{marker_x+5:.1f}" y="{top+14}" class="marker-label">L = 295 км</text>'
        + '<text x="20" y="14" class="legend normal-label">normal</text>'
        + '<text x="88" y="14" class="legend inverted-label">inverted</text>'
        + '<text x="175" y="14" class="legend matter-label">MSW 3 г/см³</text>'
        + f'<text x="{width-right}" y="{height-4}" text-anchor="end">L/E, км/ГэВ</text>'
        + '</svg>'
    )


def _matrix() -> str:
    magnitudes = neutrinos.matrix_magnitudes()
    rows = []
    for flavor, row in zip(('νe', 'νμ', 'ντ'), magnitudes):
        cells = ''.join(
            f'<span style="--value:{value:.3f}">{value:.3f}</span>' for value in row
        )
        rows.append(f'<div class="matrix-row"><b>{flavor}</b>{cells}</div>')
    return (
        '<div class="matrix">'
        '<div class="matrix-head"><b></b><span>ν1</span><span>ν2</span><span>ν3</span></div>'
        + ''.join(rows)
        + '</div>'
    )


def render() -> str:
    m = neutrinos.MIXING
    p_at_295 = neutrinos.three_flavour_probability('mu', 'tau', 295, 1)
    return (
        HTML_TEMPLATE
        .replace('%%MATRIX%%', _matrix())
        .replace('%%CHART%%', _chart())
        .replace('%%TH12%%', f"{m['theta12_deg']:.2f}")
        .replace('%%TH13%%', f"{m['theta13_deg']:.2f}")
        .replace('%%TH23%%', f"{m['theta23_deg']:.2f}")
        .replace('%%DM21%%', f"{m['dm21_eV2']:.2e}")
        .replace('%%DM31%%', f"{m['dm31_eV2']:.2e}")
        .replace('%%DCP%%', f"{m['delta_cp_deg']:.0f}")
        .replace('%%P295%%', f'{p_at_295:.3f}')
        .replace('%%PROB%%', f'{p_at_295:.3f}')
        .replace('%%DM21_JS%%', str(m['dm21_eV2']))
        .replace('%%DM31_JS%%', str(m['dm31_eV2']))
        .replace('%%TH12_JS%%', str(m['theta12_deg']))
        .replace('%%TH13_JS%%', str(m['theta13_deg']))
        .replace('%%TH23_JS%%', str(m['theta23_deg']))
        .replace('%%DCP_JS%%', str(m['delta_cp_deg']))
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
    <meta name="description" content="chem/lab · нейтринные осцилляции: ароматы, массовые состояния, PMNS и вероятность νμ → ντ." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/neutrinos/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Нейтринные осцилляции — chem/lab</title>
    <style>
      :root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --coral:#ff5a5f; --sage:#7fae9b; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
      * { box-sizing:border-box; }
      body { margin:0; color:var(--ink); background:linear-gradient(90deg,#dbe4e9 1px,transparent 1px) 0 0/72px 72px,linear-gradient(#dbe4e9 1px,transparent 1px) 0 0/72px 72px,var(--paper); font-family:var(--body); -webkit-font-smoothing:antialiased; }
      a { color:inherit; }
      a:focus-visible, input:focus-visible { outline:2px dashed var(--cobalt); outline-offset:3px; }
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
      .stats div { min-width:100px; }
      .stats dt { font-family:var(--display); font-size:34px; font-weight:800; line-height:1; letter-spacing:-.04em; }
      .stats dd { margin:5px 0 0; font-family:var(--mono); font-size:9px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
      .group { margin-top:34px; }
      .group-head { display:flex; align-items:baseline; gap:10px; padding-bottom:9px; border-bottom:1px solid var(--line); }
      .group-head h2 { margin:0; font-family:var(--display); font-size:28px; letter-spacing:-.03em; }
      .group-head span { font-family:var(--mono); font-size:9px; color:var(--muted); }
      .layout { display:grid; grid-template-columns:minmax(0,1fr) 360px; gap:16px; align-items:start; margin-top:12px; }
      .matrix-wrap, .formula, .chart-wrap { padding:15px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .matrix { margin-top:0; }
      .matrix-head, .matrix-row { display:grid; grid-template-columns:46px repeat(3,1fr); gap:5px; align-items:center; }
      .matrix-head { padding-bottom:5px; font-family:var(--mono); font-size:9px; color:var(--muted); text-align:center; }
      .matrix-row { margin-top:5px; }
      .matrix-row b { font-family:var(--mono); font-size:11px; text-align:left; }
      .matrix-row span { padding:9px 3px; border:1px solid var(--line); border-radius:2px; text-align:center; font-family:var(--mono); font-size:11px; background:color-mix(in srgb,var(--cobalt) calc(var(--value) * 24%),var(--paper)); }
      .formula { margin-top:0; }
      .formula h2, .chart-wrap h2 { margin:0 0 10px; font-family:var(--mono); font-size:9px; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
      .formula p { margin:0; font-size:15px; line-height:1.8; }
      .formula code { font-family:var(--mono); font-size:13px; }
      .chart { display:block; width:100%; height:auto; margin-top:8px; }
      .chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .chart .grid { stroke:var(--line); stroke-width:.8; }
      .chart .curve { fill:none; stroke:var(--cobalt); stroke-width:2.5; }
      .chart .curve.inverted { stroke:var(--coral); stroke-dasharray:5 4; }
      .chart .curve.matter { stroke:var(--sage); stroke-width:1.8; stroke-dasharray:2 3; }
      .chart .legend { font-size:9px; }
      .chart .normal-label { fill:var(--cobalt); }
      .chart .inverted-label { fill:var(--coral); }
      .chart .matter-label { fill:var(--sage); }
      .chart .marker { stroke:var(--coral); stroke-dasharray:4 4; stroke-width:1; }
      .chart .marker-label { fill:var(--coral); }
      .controls { display:flex; gap:12px; align-items:end; margin-top:10px; padding:12px; border:1px solid var(--line); background:var(--paper-2); }
      .controls label { flex:1; font-family:var(--mono); font-size:9px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
      .controls input, .controls select { width:100%; margin-top:5px; accent-color:var(--cobalt); }
      .controls select { padding:7px 8px; border:1px solid var(--line); border-radius:2px; background:var(--paper); color:var(--ink); font-family:var(--mono); font-size:11px; }
      .controls output { float:right; color:var(--ink); }
      .controls strong { font-family:var(--display); font-size:28px; color:var(--cobalt); }
      .facts { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:9px; margin-top:12px; }
      .fact { padding:11px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .fact dt { font-family:var(--mono); font-size:8px; letter-spacing:.07em; text-transform:uppercase; color:var(--muted); }
      .fact dd { margin:4px 0 0; font-family:var(--mono); font-size:12px; }
      .note { margin-top:22px; padding:11px 13px; border:1px dashed var(--line); font-family:var(--mono); font-size:9px; line-height:1.6; color:var(--muted); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .layout{grid-template-columns:1fr} }
      @media (max-width:760px) { .top{padding:15px 18px;align-items:flex-start;flex-direction:column;gap:10px}.wrap{padding:30px 18px 48px}.controls{flex-direction:column;align-items:stretch}footer.page-foot{padding:18px;flex-direction:column} }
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
        <p class="eyebrow">NEUTRINOS / FLAVOUR OSCILLATIONS</p>
        <h1>Нейтринные <em>осцилляции</em>.</h1>
        <p class="lede">Нейтрино рождаются в ароматовых состояниях, но распространяются как массовые. Смешивание PMNS превращает νe → νμ → ντ по пути; вероятность зависит от L/E.</p>
        <dl class="stats">
          <div><dt>3</dt><dd>аромата</dd></div>
          <div><dt>3</dt><dd>массовых состояния</dd></div>
          <div><dt>%%TH23%%°</dt><dd>θ₂₃</dd></div>
          <div><dt>%%DM31%%</dt><dd>эВ²</dd></div>
        </dl>
      </section>

      <section class="group">
        <div class="group-head"><h2>Смешивание</h2><span>PMNS, |U|</span></div>
        <div class="layout">
          <div class="matrix-wrap">%%MATRIX%%</div>
          <div class="formula">
            <h2>Трёхфлейворная вероятность</h2>
            <p><code>P(νμ → ντ) = |Σ_i U_τi U*_μi exp(−i 1.267 Δm²_i1 L / E)|²</code></p>
            <p class="note">L — км, E — ГэВ, Δm² — эВ². Учтены θ₁₂, θ₁₃, θ₂₃, δ_CP, Δm²₂₁ и Δm²₃₁. Кривая MSW — постоянная плотность 3 г/см³, Y_e = 0.5; это учебная модель, не фит эксперимента.</p>
          </div>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Осцилляционная кривая</h2><span>E = 1 ГэВ</span></div>
        <div class="chart-wrap">
          %%CHART%%
          <div class="controls">
            <label>L, км <output id="L-out">295</output><input id="L" type="range" min="0" max="1200" step="5" value="295" /></label>
            <label>E, ГэВ <output id="E-out">1.0</output><input id="E" type="range" min="0.2" max="5" step="0.1" value="1" /></label>
            <label>Иерархия<select id="hierarchy"><option value="normal">normal</option><option value="inverted">inverted</option></select></label>
            <div><span class="eyebrow">P(νμ → ντ)</span><strong id="P">%%PROB%%</strong></div>
          </div>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Параметры</h2><span>NuFIT, нормальная иерархия</span></div>
        <div class="facts">
          <dl class="fact"><dt>θ₁₂</dt><dd>%%TH12%%°</dd></dl>
          <dl class="fact"><dt>θ₁₃</dt><dd>%%TH13%%°</dd></dl>
          <dl class="fact"><dt>θ₂₃</dt><dd>%%TH23%%°</dd></dl>
          <dl class="fact"><dt>Δm²₂₁</dt><dd>%%DM21%% эВ²</dd></dl>
          <dl class="fact"><dt>Δm²₃₁</dt><dd>%%DM31%% эВ²</dd></dl>
          <dl class="fact"><dt>δ_CP</dt><dd>%%DCP%%°</dd></dl>
        </div>
      </section>

      <p class="note">Схема: вакуумные осцилляции, двухфлейворное приближение. На реальных экспериментах важны энергетический спектр, эффективная масса в материи (MSW), CP-фаза и иерархия масс.</p>
      <div class="links">
        <a href="../particles/">Каталог частиц →</a>
        <a href="../standard-model/">Стандартная модель →</a>
        <a href="../constants/">Константы →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · нейтрино</div>
      <nav><a href="../">chem/lab</a><a href="../particles/">частицы</a><a href="../constants/">константы</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
    <script>
      const DATA = {
        th12: %%TH12_JS%%, th13: %%TH13_JS%%, th23: %%TH23_JS%%,
        dcp: %%DCP_JS%%, dm21: %%DM21_JS%%, dm31: %%DM31_JS%%,
      };
      const c = (re, im = 0) => ({ re, im });
      const add = (a, b) => c(a.re + b.re, a.im + b.im);
      const mul = (a, b) => c(a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re);
      const abs2 = (a) => a.re * a.re + a.im * a.im;
      const expi = (x) => c(Math.cos(x), Math.sin(x));
      const conj = (a) => c(a.re, -a.im);
      const deg = Math.PI / 180;
      const pmns = () => {
        const t12 = DATA.th12 * deg, t13 = DATA.th13 * deg, t23 = DATA.th23 * deg;
        const d = DATA.dcp * deg;
        const c12 = Math.cos(t12), s12 = Math.sin(t12);
        const c13 = Math.cos(t13), s13 = Math.sin(t13);
        const c23 = Math.cos(t23), s23 = Math.sin(t23);
        const e = c(Math.cos(d), Math.sin(d));
        return [
          [c(c12 * c13), c(s12 * c13), mul(c(s13), conj(e))],
          [c(-s12 * c23 - c12 * s23 * s13 * e.re, -c12 * s23 * s13 * e.im),
           c(c12 * c23 - s12 * s23 * s13 * e.re, -s12 * s23 * s13 * e.im),
           c(s23 * c13)],
          [c(s12 * s23 - c12 * c23 * s13 * e.re, -c12 * c23 * s13 * e.im),
           c(-c12 * s23 - s12 * c23 * s13 * e.re, -s12 * c23 * s13 * e.im),
           c(c23 * c13)],
        ];
      };
      const probability = (l, e, hierarchy) => {
        const u = pmns();
        const mass = hierarchy === 'inverted'
          ? [0, DATA.dm21, -DATA.dm31]
          : [0, DATA.dm21, DATA.dm31];
        let amplitude = c(0);
        for (let i = 0; i < 3; i += 1) {
          const phase = -1.267 * mass[i] * l / e;
          amplitude = add(amplitude, mul(mul(u[1][i], conj(u[2][i])), expi(phase)));
        }
        return abs2(amplitude);
      };
      const L = document.getElementById('L');
      const E = document.getElementById('E');
      const hierarchy = document.getElementById('hierarchy');
      const P = document.getElementById('P');
      const update = () => {
        const l = Number(L.value);
        const e = Number(E.value);
        const prob = probability(l, e, hierarchy.value);
        document.getElementById('L-out').textContent = String(l);
        document.getElementById('E-out').textContent = e.toFixed(1);
        P.textContent = prob.toFixed(3);
      };
      L.addEventListener('input', update);
      E.addEventListener('input', update);
      hierarchy.addEventListener('change', update);
      update();
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
