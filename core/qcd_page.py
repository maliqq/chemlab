"""Render the quantum-chromodynamics reference page.

    python3 core/qcd_page.py
"""

from __future__ import annotations

import argparse
import math
from html import escape
from pathlib import Path

try:
    from . import constants, particles_page, qcd
except ImportError:
    import constants
    import particles_page
    import qcd

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'qcd-dist' / 'index.html'


def _chart() -> str:
    width, height = 760, 280
    left, right, top, bottom = 58, 20, 20, 38
    curve = qcd.running_curve()
    x_min, x_max = math.log10(1), math.log10(1000)
    y_max = 0.8
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda q: left + (math.log10(q) - x_min) / (x_max - x_min) * plot_w
    y = lambda a: top + (1 - a / y_max) * plot_h
    path = ' '.join(
        ('M' if index == 0 else 'L') + f'{x(q):.1f},{y(a):.1f}'
        for index, (q, a) in enumerate(curve)
    )
    grid = []
    for value in (1, 10, 100, 1000):
        gx = x(value)
        grid.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        grid.append(f'<text x="{gx:.1f}" y="{height-14}" text-anchor="middle">{value}</text>')
    for value in (0, 0.2, 0.4, 0.6, 0.8):
        gy = y(value)
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value:.1f}</text>')
    mz = x(constants.value(constants.index(), 'm_z_gev'))
    thresholds = []
    for q, label in ((1.27, 'c'), (4.18, 'b'), (172.5, 't')):
        gx = x(q)
        thresholds.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="threshold"/>')
        thresholds.append(f'<text x="{gx+4:.1f}" y="{top+12}" class="threshold-label">{label}</text>')
    return (
        f'<svg class="chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Бег сильной константы связи">'
        + ''.join(grid)
        + ''.join(thresholds)
        + f'<path d="{path}" class="curve"/>'
        + f'<line x1="{mz:.1f}" y1="{top}" x2="{mz:.1f}" y2="{height-bottom}" class="mz"/>'
        + f'<text x="{mz+5:.1f}" y="{top+12}">M_Z</text>'
        + f'<text x="{width-right}" y="{height-4}" text-anchor="end">Q, ГэВ</text>'
        + '</svg>'
    )


def _marker(marker_id: str) -> str:
    return particles_page._marker(marker_id, '#0f1c2e')


def _qcd_diagram(kind: str) -> str:
    if kind == 'annihilation':
        marker = 'qcd-annihilation'
        parts = [
            _marker(marker),
            particles_page._fermion('M25,60 L150,95', marker),
            particles_page._fermion('M25,130 L150,95', marker),
            particles_page._wavy(150, 95, 335, 95, '#7fae9b', 7, 16),
            particles_page._label(20, 48, 'q', 'start'),
            particles_page._label(20, 148, 'q̄', 'start'),
            particles_page._label(330, 83, 'g'),
        ]
    elif kind == 'splitting':
        marker = 'qcd-splitting'
        parts = [
            _marker(marker),
            particles_page._wavy(25, 95, 150, 95, '#7fae9b', 7, 16),
            particles_page._fermion('M150,95 L335,55', marker),
            particles_page._fermion('M150,95 L335,135', marker),
            particles_page._label(25, 83, 'g', 'start'),
            particles_page._label(340, 43, 'q', 'end'),
            particles_page._label(340, 153, 'q̄', 'end'),
        ]
    else:
        parts = [
            particles_page._wavy(25, 55, 180, 95, '#7fae9b', 7, 16),
            particles_page._wavy(25, 135, 180, 95, '#7fae9b', 7, 16),
            particles_page._wavy(180, 95, 335, 95, '#7fae9b', 7, 16),
            particles_page._label(20, 43, 'g', 'start'),
            particles_page._label(20, 153, 'g', 'start'),
            particles_page._label(340, 83, 'g', 'end'),
        ]
    title = {
        'annihilation': 'q q̄ → g',
        'splitting': 'g → q q̄',
        'triple': 'g g g',
    }[kind]
    return (
        f'<figure class="diagram"><svg viewBox="0 0 360 190" role="img" '
        f'aria-label="{title}">' + ''.join(parts) + '</svg>'
        f'<figcaption>{escape(title)}</figcaption></figure>'
    )



def _confinement_svg(mode: str) -> str:
    if mode == 'tube':
        body = (
            '<circle cx="62" cy="95" r="13" class="quark"/><text x="62" y="100" text-anchor="middle">q</text>'
            '<circle cx="298" cy="95" r="13" class="antiquark"/><text x="298" y="100" text-anchor="middle">q̄</text>'
            '<path d="M75,88 C130,60 230,60 285,88" class="flux"/>'
            '<path d="M75,95 C130,72 230,72 285,95" class="flux"/>'
            '<path d="M75,102 C130,84 230,84 285,102" class="flux"/>'
            '<line x1="42" y1="95" x2="18" y2="95" class="pull"/>'
            '<line x1="318" y1="95" x2="342" y2="95" class="pull"/>'
            '<text x="180" y="52" text-anchor="middle">V(r) ≈ σr</text>'
            '<text x="180" y="158" text-anchor="middle" class="muted">натяжение струны</text>'
        )
    else:
        body = (
            '<circle cx="45" cy="70" r="11" class="quark"/><text x="45" y="74" text-anchor="middle">q</text>'
            '<circle cx="215" cy="70" r="11" class="antiquark"/><text x="215" y="74" text-anchor="middle">q̄</text>'
            '<circle cx="270" cy="120" r="11" class="quark"/><text x="270" y="124" text-anchor="middle">q</text>'
            '<circle cx="330" cy="120" r="11" class="antiquark"/><text x="330" y="124" text-anchor="middle">q̄</text>'
            '<path d="M56,67 C110,55 160,55 204,67" class="flux"/>'
            '<path d="M56,73 C110,64 160,64 204,73" class="flux"/>'
            '<path d="M226,76 C245,90 255,100 263,111" class="flux"/>'
            '<path d="M278,124 C295,124 315,124 318,124" class="flux"/>'
            '<text x="180" y="158" text-anchor="middle" class="muted">струна рвётся → адроны</text>'
        )
    return (
        '<figure class="conf-figure"><svg viewBox="0 0 360 180" role="img" '
        f'aria-label="{mode} confinement">'
        '<defs><marker id="conf-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
        '<path d="M0,0 L8,4 L0,8 z" fill="#0f1c2e"/></marker></defs>'
        + body +
        '</svg></figure>'
    )

def render() -> str:
    values = constants.index()
    alpha = constants.value(values, 'alpha_s_mz')
    mz = constants.value(values, 'm_z_gev')
    lam = qcd.lambda_qcd_mev()
    colors = ''.join(
        f'<div class="color" style="--color:{item["hex"]}"><strong>{item["label"]}</strong>'
        f'<span>{item["name"]}</span><em>анти: {item["anti"]}</em></div>'
        for item in qcd.COLORS
    )
    gluons = ''.join(f'<code>{escape(label)}</code>' for label in qcd.GLUONS)
    diagrams = ''.join(_qcd_diagram(kind) for kind in ('annihilation', 'splitting', 'triple'))
    return (
        HTML_TEMPLATE
        .replace('%%COLORS%%', colors)
        .replace('%%GLUONS%%', gluons)
        .replace('%%CHART%%', _chart())
        .replace('%%DIAGRAMS%%', diagrams)
        .replace('%%CONFINEMENT%%', '<div class="conf-figures">' + _confinement_svg('tube') + _confinement_svg('break') + '</div>')
        .replace('%%ALPHA%%', f'{alpha:.4f}')
        .replace('%%MZ%%', f'{mz:.3f}')
        .replace('%%LAMBDA%%', f'{lam:.0f}')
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
    <meta name="description" content="chem/lab · квантовая хромодинамика: цветовой заряд, октет глюонов, асимптотическая свобода и конфайнмент." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/qcd/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>КХД — chem/lab</title>
    <style>
      :root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --sage:#7fae9b; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
      * { box-sizing:border-box; }
      body { margin:0; color:var(--ink); background:linear-gradient(90deg,#dbe4e9 1px,transparent 1px) 0 0/72px 72px,linear-gradient(#dbe4e9 1px,transparent 1px) 0 0/72px 72px,var(--paper); font-family:var(--body); -webkit-font-smoothing:antialiased; }
      a { color:inherit; }
      a:focus-visible { outline:2px dashed var(--cobalt); outline-offset:3px; }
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
      .colors { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px; margin-top:12px; }
      .color { padding:16px; border:1px solid var(--line); border-top:4px solid var(--color); border-radius:3px; background:var(--paper-2); }
      .color strong { display:block; font-family:var(--display); font-size:44px; line-height:1; color:var(--color); }
      .color span { display:block; margin-top:5px; font-size:13px; }
      .color em { display:block; margin-top:5px; font-family:var(--mono); font-size:9px; font-style:normal; color:var(--muted); }
      .gluons { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:7px; margin-top:12px; }
      .gluons code { padding:9px 10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:12px; text-align:center; }
      .chart { display:block; width:100%; height:auto; margin-top:12px; border:1px solid var(--line); background:var(--paper-2); }
      .chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .chart .grid { stroke:var(--line); stroke-width:.8; }
      .chart .curve { fill:none; stroke:var(--cobalt); stroke-width:2.5; }
      .chart .threshold { stroke:var(--coral); stroke-dasharray:3 3; stroke-width:1; opacity:.7; }
      .chart .threshold-label { fill:var(--coral); font-size:9px; }
      .chart .mz { stroke:var(--coral,#ff5a5f); stroke-dasharray:4 4; stroke-width:1; }
      .equation { margin-top:12px; padding:16px 18px; border:1px solid var(--line); border-left:4px solid var(--sage); border-radius:3px; background:var(--paper-2); font-size:16px; line-height:1.8; }
      .equation code { font-family:var(--mono); font-size:14px; }
      .diagrams { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:10px; margin-top:12px; }
      .diagram { margin:0; padding:10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .diagram svg { display:block; width:100%; height:auto; }
      .diagram svg text { font-family:var(--mono); font-size:11px; fill:var(--ink); }
      .diagram figcaption { margin-top:6px; font-family:var(--mono); font-size:9px; letter-spacing:.06em; color:var(--muted); }
      .confinement { display:grid; grid-template-columns:minmax(0,1fr) minmax(0,1fr); gap:10px; margin-top:12px; }
      .conf-copy { padding:16px 18px; border:1px solid var(--line); border-left:4px solid var(--sage); border-radius:3px; background:var(--paper-2); }
      .conf-copy h3 { margin:0 0 8px; font-family:var(--display); font-size:24px; letter-spacing:-.02em; }
      .conf-copy p { margin:0 0 10px; font-size:12px; line-height:1.55; color:var(--muted); }
      .conf-copy .flux-eq { padding:9px 10px; border:1px dashed var(--line); font-family:var(--mono); font-size:12px; color:var(--ink); }
      .conf-facts { display:grid; grid-template-columns:1fr 1fr; gap:6px; margin-top:10px; }
      .conf-facts span { padding:6px 7px; border:1px solid var(--line); font-family:var(--mono); font-size:9px; color:var(--muted); }
      .conf-figures { display:grid; gap:8px; }
      .conf-figure { margin:0; padding:8px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .conf-figure svg { display:block; width:100%; height:auto; }
      .conf-figure svg text { font-family:var(--mono); font-size:11px; fill:var(--ink); }
      .conf-figure svg .muted { fill:var(--muted); font-size:9px; }
      .conf-figure svg .quark { fill:#dce3ef; stroke:#9aa8b8; stroke-width:1.5; }
      .conf-figure svg .antiquark { fill:#f3d5d7; stroke:#c98f94; stroke-width:1.5; }
      .conf-figure svg .flux { fill:none; stroke:var(--sage); stroke-width:2; }
      .conf-figure svg .pull { fill:none; stroke:var(--ink); stroke-width:1.2; marker-end:url(#conf-arrow); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:24px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .confinement{grid-template-columns:1fr} }
      @media (max-width:760px) { .top{padding:15px 18px;align-items:flex-start;flex-direction:column;gap:10px}.wrap{padding:30px 18px 48px}.colors{grid-template-columns:1fr}footer.page-foot{padding:18px;flex-direction:column} }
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
        <p class="eyebrow">QCD / COLOUR & CONFINEMENT</p>
        <h1>Квантовая <em>хромодинамика</em>.</h1>
        <p class="lede">Цветовой заряд, восемь глюонов, асимптотическая свобода и конфайнмент. КХД — не просто «сильное взаимодействие»: это неабелева калибровочная теория с самодействующими глюонами.</p>
        <dl class="stats">
          <div><dt>3</dt><dd>цвета</dd></div>
          <div><dt>8</dt><dd>глюонов</dd></div>
          <div><dt>%%ALPHA%%</dt><dd>α_s(M_Z)</dd></div>
          <div><dt>%%LAMBDA%% МэВ</dt><dd>Λ_QCD</dd></div>
        </dl>
      </section>

      <section class="group">
        <div class="group-head"><h2>Цветовой заряд</h2><span>3 + 3</span></div>
        <div class="colors">%%COLORS%%</div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Октет глюонов</h2><span>8</span></div>
        <div class="gluons">%%GLUONS%%</div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Бег α_s</h2><span>2-loop, n_f(Q)</span></div>
        %%CHART%%
        <p class="note">n_f(Q): 3 ниже массы c, 4 между c и b, 5 между b и t, 6 выше t. На порогах меняются β₀ и β₁; α_s остаётся непрерывной. M_Z отмечена пунктиром.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Лагранжиан</h2><span>QCD</span></div>
        <div class="equation">
          <code>L = −¼ G<sup>a</sup><sub>μν</sub>G<sup>aμν</sup> + Σ<sub>q</sub> q̄(iγ<sup>μ</sup>D<sub>μ</sub> − m<sub>q</sub>)q</code><br />
          <code>D<sub>μ</sub> = ∂<sub>μ</sub> − i g<sub>s</sub> t<sup>a</sup>A<sup>a</sup><sub>μ</sub></code><br />
          <code>G<sup>a</sup><sub>μν</sub> = ∂<sub>μ</sub>A<sup>a</sup><sub>ν</sub> − ∂<sub>ν</sub>A<sup>a</sup><sub>μ</sub> + g<sub>s</sub> f<sup>abc</sup>A<sup>b</sup><sub>μ</sub>A<sup>c</sup><sub>ν</sub></code>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Вершины</h2><span>build-time SVG</span></div>
        <div class="diagrams">%%DIAGRAMS%%</div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Конфайнмент</h2><span>почему нет свободных кварков</span></div>
        <div class="confinement">
          <div class="conf-copy">
            <h3>Цветовая струна</h3>
            <p>При удалении кварка энергия цветового поля растёт линейно, а не падает как кулоновская. На масштабе около 1 фм струна рвётся рождением новой q q̄-пары, и наблюдаются адроны, а не свободные кварки.</p>
            <div class="flux-eq">V(r) = −4α_s/(3r) + σr</div>
            <div class="conf-facts"><span>σ ≈ 0.9 ГэВ/фм</span><span>r_conf ≈ 1 фм</span><span>Λ_QCD ≈ 200 МэВ</span><span>адронизация</span></div>
          </div>
          %%CONFINEMENT%%
        </div>
      </section>

      <div class="links">
        <a href="../constants/">Все константы →</a>
        <a href="../cosmology/">Космология ΛCDM →</a>
        <a href="../particles/">Каталог частиц →</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · КХД</div>
      <nav><a href="../">chem/lab</a><a href="../constants/">константы</a><a href="../cosmology/">космология</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
