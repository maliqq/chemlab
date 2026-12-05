"""Render the p-n junction page.

    python3 core/semiconductors_page.py
"""

from __future__ import annotations

import argparse
import json
import math
from html import escape
from pathlib import Path

try:
    from . import semiconductors
except ImportError:
    import semiconductors

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'semiconductors-dist' / 'index.html'

JUNCTION_X = 450
FIELD_HALF = 300
TOP = 200
BOTTOM = 340


def _carriers() -> str:
    """Static hole/electron grids; the depletion zone is hidden by clip paths."""
    parts: list[str] = []
    parts.append('<g clip-path="url(#p-bulk)">')
    y = TOP + 12
    while y < BOTTOM:
        x = 58
        while x < JUNCTION_X - 6:
            parts.append(f'<circle class="hole" cx="{x}" cy="{y}" r="3.4"/>')
            x += 26
        y += 24
    parts.append('</g>')
    parts.append('<g clip-path="url(#n-bulk)">')
    y = TOP + 12
    while y < BOTTOM:
        x = JUNCTION_X + 8
        while x < 858:
            parts.append(f'<circle class="electron" cx="{x}" cy="{y}" r="3.4"/>')
            x += 26
        y += 24
    parts.append('</g>')
    return ''.join(parts)


def _ions() -> str:
    """Fixed ionised dopants inside the (clipped) depletion zone."""
    parts: list[str] = []
    parts.append('<g clip-path="url(#p-depletion)">')
    y = TOP + 14
    while y < BOTTOM:
        x = JUNCTION_X - 18
        while x > JUNCTION_X - FIELD_HALF:
            parts.append(
                f'<g class="acceptor"><circle cx="{x}" cy="{y}" r="6.5"/>'
                f'<line x1="{x - 4}" y1="{y}" x2="{x + 4}" y2="{y}"/></g>')
            x -= 24
        y += 26
    parts.append('</g>')
    parts.append('<g clip-path="url(#n-depletion)">')
    y = TOP + 14
    while y < BOTTOM:
        x = JUNCTION_X + 18
        while x < JUNCTION_X + FIELD_HALF:
            parts.append(
                f'<g class="donor"><circle cx="{x}" cy="{y}" r="6.5"/>'
                f'<line x1="{x}" y1="{y - 4}" x2="{x}" y2="{y + 4}"/>'
                f'<line x1="{x - 4}" y1="{y}" x2="{x + 4}" y2="{y}"/></g>')
            x += 24
        y += 26
    parts.append('</g>')
    return ''.join(parts)


SUP = str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹')


def sci_cm(value: float) -> str:
    exponent = int(math.floor(math.log10(value)))
    mantissa = value / 10 ** exponent
    return f'{mantissa:.1f}×10{str(exponent).translate(SUP)}'


BAND_KIND_RU = {
    'metal': 'металл',
    'semiconductor': 'полупроводник',
    'insulator': 'изолятор',
}


def _band_svg() -> str:
    """Three schematic band diagrams: metal, semiconductor, insulator."""
    panels = (
        ('Металл', 'Cu', 0.0),
        ('Полупроводник', 'Si', 1.12),
        ('Изолятор', 'Алмаз', 5.47),
    )
    width, height = 900, 270
    bottom = 232
    parts = [
        f'<svg class="band-svg" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Зонные диаграммы металла, полупроводника и изолятора">'
    ]
    for index, (title, symbol, eg) in enumerate(panels):
        x = 40 + index * 300
        kind = semiconductors.classify_gap(eg)
        parts.append(f'<text x="{x + 100}" y="22" text-anchor="middle" class="band-title">{title}</text>')
        parts.append(f'<text x="{x + 100}" y="40" text-anchor="middle" class="muted">{symbol}</text>')
        if kind == 'metal':
            cond_h = 32
            cond_y = bottom - 2 * cond_h + 6
            val_y = bottom - cond_h
            val_h = cond_h
            gap_label = 'зоны перекрываются'
        else:
            gap_px = 34 + eg * 13
            cond_h = 46
            val_h = 46
            val_y = bottom - val_h
            cond_y = val_y - gap_px - val_h
            gap_label = f'E_g = {eg:.2f} эВ'
        parts.append(
            f'<rect x="{x}" y="{cond_y}" width="200" height="{cond_h}" class="band-conduction"/>'
            f'<rect x="{x}" y="{val_y}" width="200" height="{val_h}" class="band-valence"/>'
        )
        parts.append(f'<text x="{x + 8}" y="{cond_y + 16}" class="band-label">зона проводимости</text>')
        parts.append(f'<text x="{x + 8}" y="{val_y + val_h - 8}" class="band-label">валентная зона</text>')
        if kind != 'metal':
            mid = (cond_y + cond_h + val_y) / 2
            parts.append(
                f'<line x1="{x + 100}" y1="{cond_y + cond_h}" x2="{x + 100}" y2="{val_y}" class="gap-line"/>'
                f'<text x="{x + 108}" y="{mid + 3}" class="gap-label">{gap_label}</text>'
            )
        else:
            parts.append(f'<text x="{x + 100}" y="252" text-anchor="middle" class="gap-label">{gap_label}</text>')
    parts.append(f'<text x="{width - 20}" y="{height - 8}" text-anchor="end" class="muted">E</text>')
    parts.append('</svg>')
    return ''.join(parts)


def _fermi_chart() -> str:
    width, height = 760, 320
    left, right, top, bottom = 58, 20, 52, 40
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda energy: left + (energy + 0.3) / 0.6 * plot_w
    y = lambda value: top + (1 - value) * plot_h
    parts = [
        f'<svg class="fermi-chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Распределение Ферми–Дирака при трёх температурах">'
    ]
    for tick in (-0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3):
        gx = x(tick)
        parts.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        label = '0' if tick == 0 else f'{tick:+.1f}'
        parts.append(f'<text x="{gx:.1f}" y="{height-16}" text-anchor="middle">{label}</text>')
    for value in (0, 0.25, 0.5, 0.75, 1):
        gy = y(value)
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        parts.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value:.2f}</text>')
    for temperature, css in ((300, 't300'), (600, 't600'), (1000, 't1000')):
        points = []
        for index in range(121):
            energy = -0.3 + 0.6 * index / 120
            value = semiconductors.fermi_dirac(energy, 0.0, temperature)
            points.append(f'{x(energy):.1f},{y(value):.1f}')
        parts.append(f'<polyline points="{" ".join(points)}" class="curve {css}"/>')
    parts.append(f'<text x="{width-right}" y="{height-3}" text-anchor="end">E − E_F, эВ</text>')
    parts.append('<text x="16" y="16">f(E)</text>')
    parts.append(f'<text x="{left+8}" y="22" class="legend t300">300 K</text>')
    parts.append(f'<text x="{left+72}" y="22" class="legend t600">600 K</text>')
    parts.append(f'<text x="{left+136}" y="22" class="legend t1000">1000 K</text>')
    parts.append('</svg>')
    return ''.join(parts)


def _bcs_chart() -> str:
    width, height = 760, 320
    left, right, top, bottom = 58, 20, 52, 40
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda ratio: left + ratio / 1.1 * plot_w
    y = lambda value: top + (1 - value) * plot_h
    parts = [
        f'<svg class="bcs-chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Щель BCS и критическое поле как функции T/Tc">'
    ]
    for tick in (0, 0.25, 0.5, 0.75, 1):
        gx = x(tick)
        parts.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        parts.append(f'<text x="{gx:.1f}" y="{height-16}" text-anchor="middle">{tick:.2f}</text>')
    for value in (0, 0.25, 0.5, 0.75, 1):
        gy = y(value)
        parts.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        parts.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value:.2f}</text>')
    for label, ratio_fn, css in (
        ('Δ(T)/Δ₀', lambda t: (semiconductors.bcs_gap_at(1.0, t) / semiconductors.bcs_gap_ev(1.0)) if t < 1 else 0.0, 'gap'),
        ('B_c(T)/B_c(0)', lambda t: semiconductors.critical_field_ratio(t, 1.0), 'field'),
    ):
        points = []
        for index in range(111):
            t = 1.1 * index / 110
            points.append(f'{x(t):.1f},{y(ratio_fn(t)):.1f}')
        parts.append(f'<polyline points="{" ".join(points)}" class="curve {css}"/>')
    parts.append(f'<text x="{width-right}" y="{height-3}" text-anchor="end">T / T_c</text>')
    parts.append('<text x="16" y="16">Δ, B_c</text>')
    parts.append(f'<text x="{left+8}" y="22" class="legend gap">Δ(T)/Δ₀</text>')
    parts.append(f'<text x="{left+104}" y="22" class="legend field">B_c/B_c(0)</text>')
    parts.append('</svg>')
    return ''.join(parts)


def _band_rows() -> str:
    rows = []
    for entry in semiconductors.BAND_EXAMPLES:
        kind = BAND_KIND_RU[semiconductors.classify_gap(entry['eg_ev'])]
        rows.append(
            f'<tr><td><b>{escape(entry["symbol"])}</b> {escape(entry["name_ru"])}</td>'
            f'<td>{entry["eg_ev"]:.2f}</td><td>{kind}</td>'
            f'<td>{escape(entry["note_ru"])}</td></tr>'
        )
    return ''.join(rows)


def _sc_rows() -> str:
    rows = []
    for entry in semiconductors.SUPERCONDUCTORS:
        gap_mev = semiconductors.bcs_gap_ev(entry['tc_k']) * 1000
        rows.append(
            f'<tr><td><b>{escape(entry["symbol"])}</b> {escape(entry["name_ru"])}</td>'
            f'<td>{entry["tc_k"]:.2f}</td><td>{gap_mev:.2f}</td><td>3.53</td></tr>'
        )
    return ''.join(rows)


def _sc_options() -> str:
    return ''.join(
        f'<option value="{index}">{escape(entry["name_ru"])}</option>'
        for index, entry in enumerate(semiconductors.SUPERCONDUCTORS)
    )


def render(entries: list[dict] | None = None) -> str:
    entries = entries if entries is not None else semiconductors.load()
    errors = semiconductors.validate(entries)
    if errors:
        raise ValueError('invalid materials:\n' + '\n'.join(errors))
    rows = [semiconductors.report(entry) for entry in entries]
    options = ''.join(
        f'<option value="{index}">{escape(entry["name_ru"])}</option>'
        for index, entry in enumerate(entries)
    )
    first = entries[0]
    default = rows[0]
    return (
        HTML_TEMPLATE
        .replace('%%MATERIALS%%', json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
        .replace('%%OPTIONS%%', options)
        .replace('%%NAME%%', escape(first['name_ru']))
        .replace('%%EG%%', f"{default['eg_ev']:.2f}")
        .replace('%%EPSR%%', f"{default['eps_r']:.1f}")
        .replace('%%NI%%', sci_cm(default['ni_300_cm3']))
        .replace('%%MUN%%', f"{default['mu_n_cm2']:.0f}")
        .replace('%%MUP%%', f"{default['mu_p_cm2']:.0f}")
        .replace('%%VBI%%', f"{default['v_bi']:.3f}")
        .replace('%%WIDTH%%', f"{default['width_um']:.3f}")
        .replace('%%CAP%%', f"{default['cap_nf_cm2']:.1f}")
        .replace('%%FIELD%%', f"{default['field_mv_m']:.2f}")
        .replace('%%CARRIERS%%', _carriers())
        .replace('%%IONS%%', _ions())
        .replace('%%BAND_SVG%%', _band_svg())
        .replace('%%FERMI_CHART%%', _fermi_chart())
        .replace('%%BCS_CHART%%', _bcs_chart())
        .replace('%%BAND_ROWS%%', _band_rows())
        .replace('%%SC_ROWS%%', _sc_rows())
        .replace('%%SC_OPTIONS%%', _sc_options())
        .replace('%%SC_JS%%', json.dumps(
            semiconductors.SUPERCONDUCTORS, ensure_ascii=False, separators=(',', ':')))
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
    <meta name="description" content="chem/lab · твёрдое тело: зонная теория, уровень Ферми, p-n переход и сверхпроводимость." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/semiconductors/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Полупроводники и p-n переход — chem/lab</title>
    <style>
      :root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --coral:#ff5a5f; --sage:#7fae9b; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
      * { box-sizing:border-box; }
      body { margin:0; color:var(--ink); background:linear-gradient(90deg,#dbe4e9 1px,transparent 1px) 0 0/72px 72px,linear-gradient(#dbe4e9 1px,transparent 1px) 0 0/72px 72px,var(--paper); font-family:var(--body); -webkit-font-smoothing:antialiased; }
      a { color:inherit; }
      a:focus-visible, button:focus-visible, input:focus-visible, select:focus-visible { outline:2px dashed var(--cobalt); outline-offset:3px; }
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
      .layout { display:grid; grid-template-columns:minmax(0,1.45fr) minmax(300px,.75fr); gap:16px; margin-top:30px; align-items:start; }
      .scene { padding:12px; border:1px solid var(--line); border-radius:4px; background:var(--paper-2); }
      .scene svg { display:block; width:100%; height:auto; }
      .scene svg text { font-family:var(--mono); font-size:11px; fill:var(--ink); }
      .scene svg .muted { fill:var(--muted); font-size:9px; }
      .scene svg .hole { fill:#fff; stroke:var(--coral); stroke-width:1.6; }
      .scene svg .electron { fill:var(--cobalt); }
      .scene svg .acceptor circle { fill:none; stroke:var(--coral); stroke-width:1.2; opacity:.85; }
      .scene svg .acceptor line { stroke:var(--coral); stroke-width:1.2; }
      .scene svg .donor circle { fill:none; stroke:var(--cobalt); stroke-width:1.2; opacity:.85; }
      .scene svg .donor line { stroke:var(--cobalt); stroke-width:1.2; }
      .scene svg .band { fill:color-mix(in srgb,var(--sulfur) 22%,transparent); }
      .scene svg .edge { stroke:var(--muted); stroke-width:1; stroke-dasharray:2 3; }
      .scene svg .junction { stroke:var(--muted); stroke-dasharray:3 4; opacity:.55; }
      .scene svg .carrier { transition:opacity .2s; }
      .panel { padding:17px 18px; border:1px solid var(--line); border-radius:4px; background:var(--paper-2); }
      .panel h2 { margin:0 0 12px; font-family:var(--display); font-size:26px; letter-spacing:-.03em; }
      .control { margin-bottom:14px; }
      .control label { display:block; font-family:var(--mono); font-size:9px; letter-spacing:.07em; text-transform:uppercase; color:var(--muted); }
      .control output { float:right; color:var(--ink); }
      .control input, .control select { width:100%; margin-top:6px; accent-color:var(--cobalt); }
      .control select { padding:7px 8px; border:1px solid var(--line); border-radius:2px; background:var(--paper); color:var(--ink); font-family:var(--mono); font-size:11px; }
      .material-label { margin:-6px 0 12px; font-family:var(--mono); font-size:10px; line-height:1.5; color:var(--muted); }
      .readout { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:14px; }
      .readout div { padding:8px 9px; border:1px solid var(--line); border-radius:2px; }
      .readout dt { font-family:var(--mono); font-size:8px; letter-spacing:.07em; text-transform:uppercase; color:var(--muted); }
      .readout dd { margin:4px 0 0; font-family:var(--mono); font-size:13px; }
      .barrier { margin-top:13px; padding:10px 11px; border-left:3px solid var(--coral); background:var(--paper); font-family:var(--mono); font-size:10px; color:var(--muted); }
      .barrier strong { color:var(--ink); }
      .barrier-track { position:relative; height:8px; margin-top:8px; background:var(--line); border-radius:4px; overflow:hidden; }
      .barrier-fill { position:absolute; inset:0 auto 0 0; width:100%; background:linear-gradient(90deg,var(--cobalt),var(--coral)); border-radius:4px; }
      .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:9px; margin-top:30px; }
      .card { padding:14px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .card dt { font-family:var(--mono); font-size:8px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      .card dd { margin:6px 0 0; font-family:var(--mono); font-size:13px; }
      .equations { display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:9px; margin-top:30px; }
      .equation { padding:14px; border:1px solid var(--line); border-top:3px solid var(--cobalt); border-radius:3px; background:var(--paper-2); }
      .equation .tag { font-family:var(--mono); font-size:8px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      .equation code { display:block; margin-top:8px; font-family:var(--mono); font-size:14px; line-height:1.5; color:var(--ink); }
      .equation p { margin:8px 0 0; font-size:12px; line-height:1.5; color:var(--muted); }
      .explain { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:10px; margin-top:16px; }
      .explain article { padding:15px; border:1px solid var(--line); border-top:3px solid var(--cobalt); border-radius:3px; background:var(--paper-2); }
      .explain h3 { margin:0; font-family:var(--display); font-size:21px; letter-spacing:-.02em; }
      .explain p { margin:8px 0 0; font-size:12px; line-height:1.5; color:var(--muted); }
      .group { margin-top:36px; }
      .group-head { display:flex; align-items:baseline; gap:10px; padding-bottom:9px; border-bottom:1px solid var(--line); }
      .group-head h2 { margin:0; font-family:var(--display); font-size:28px; letter-spacing:-.03em; }
      .group-head span { font-family:var(--mono); font-size:9px; color:var(--muted); }
      .split { display:grid; grid-template-columns:minmax(0,1.3fr) minmax(280px,.7fr); gap:14px; margin-top:14px; align-items:start; }
      .band-svg .band-title { font-family:var(--display); font-size:15px; font-weight:700; fill:var(--ink); }
      .band-svg .band-conduction { fill:color-mix(in srgb,var(--cobalt) 16%,transparent); stroke:var(--cobalt); }
      .band-svg .band-valence { fill:color-mix(in srgb,var(--coral) 16%,transparent); stroke:var(--coral); }
      .band-svg .band-label { font-size:9px; fill:var(--ink); }
      .band-svg .gap-line { stroke:var(--muted); stroke-dasharray:3 3; }
      .band-svg .gap-label { font-size:10px; fill:var(--muted); }
      .fermi-chart .grid, .bcs-chart .grid { stroke:var(--line); stroke-width:.8; }
      .fermi-chart .curve, .bcs-chart .curve { fill:none; stroke-width:2.3; }
      .fermi-chart .t300 { stroke:var(--cobalt); }
      .fermi-chart .t600 { stroke:var(--sage); }
      .fermi-chart .t1000 { stroke:var(--coral); }
      .fermi-chart .legend.t300 { fill:var(--cobalt); }
      .fermi-chart .legend.t600 { fill:var(--sage); }
      .fermi-chart .legend.t1000 { fill:var(--coral); }
      .bcs-chart .gap { stroke:var(--cobalt); }
      .bcs-chart .field { stroke:var(--coral); stroke-dasharray:6 4; }
      .bcs-chart .legend.gap { fill:var(--cobalt); }
      .bcs-chart .legend.field { fill:var(--coral); }
      .data-table { width:100%; margin-top:12px; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
      .data-table th, .data-table td { padding:8px 9px; border:1px solid var(--line); text-align:right; }
      .data-table th { font-family:var(--mono); font-size:8px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .data-table td:first-child, .data-table th:first-child { text-align:left; }
      .data-table td:last-child, .data-table th:last-child { text-align:left; }
      .note { margin-top:22px; padding:11px 13px; border:1px dashed var(--line); font-family:var(--mono); font-size:9px; line-height:1.6; color:var(--muted); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .layout{grid-template-columns:1fr}.split{grid-template-columns:1fr} }
      @media (max-width:760px) { .top{padding:15px 18px;align-items:flex-start;flex-direction:column;gap:10px}.wrap{padding:30px 18px 48px}footer.page-foot{padding:18px;flex-direction:column} }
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
        <p class="eyebrow">SOLID STATE / BANDS / p-n / BCS</p>
        <h1>Полупроводники: <em>p-n</em> переход.</h1>
        <p class="lede">Зонная теория отделяет металл от полупроводника и изолятора, уровень Ферми задаёт концентрацию носителей, а на границе p- и n-слоёв возникает обеднённая зона с барьером. Ниже — p-n переход, распределение Ферми–Дирака и сверхпроводимость по BCS.</p>
      </section>

      <div class="layout">
        <figure class="scene">
          <svg viewBox="0 0 900 500" role="img" aria-label="Схема p-n перехода: p-область, обеднённая зона, n-область">
            <defs>
              <clipPath id="p-bulk"><rect id="clip-p-bulk" x="40" y="190" width="410" height="160"/></clipPath>
              <clipPath id="n-bulk"><rect id="clip-n-bulk" x="450" y="190" width="410" height="160"/></clipPath>
              <clipPath id="p-depletion"><rect id="clip-p-dep" x="450" y="190" width="0" height="160"/></clipPath>
              <clipPath id="n-depletion"><rect id="clip-n-dep" x="450" y="190" width="0" height="160"/></clipPath>
              <linearGradient id="p-grad" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stop-color="#ff5a5f" stop-opacity=".05"/>
                <stop offset="1" stop-color="#ff5a5f" stop-opacity=".14"/>
              </linearGradient>
              <linearGradient id="n-grad" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stop-color="#1f4fff" stop-opacity=".14"/>
                <stop offset="1" stop-color="#1f4fff" stop-opacity=".05"/>
              </linearGradient>
            </defs>

            <text x="40" y="52" class="muted">p-область · акцепторы N_A</text>
            <text x="860" y="52" text-anchor="end" class="muted">n-область · доноры N_D</text>

            <rect x="40" y="190" width="410" height="160" fill="url(#p-grad)"/>
            <rect x="450" y="190" width="410" height="160" fill="url(#n-grad)"/>
            <rect id="band" class="band" x="450" y="190" width="0" height="160"/>
            <line id="edge-p" class="edge" x1="450" y1="186" x2="450" y2="354"/>
            <line id="edge-n" class="edge" x1="450" y1="186" x2="450" y2="354"/>
            <line class="junction" x1="450" y1="176" x2="450" y2="366"/>

            %%IONS%%
            %%CARRIERS%%

            <g id="flow" opacity="0">
              <line x1="380" y1="386" x2="520" y2="386" stroke="#ff5a5f" stroke-width="2"/>
              <path d="M520,386 l-9,-5 l0,10 z" fill="#ff5a5f"/>
              <text x="380" y="402" class="muted">дырки → n</text>
              <line x1="520" y1="424" x2="380" y2="424" stroke="#1f4fff" stroke-width="2"/>
              <path d="M380,424 l9,-5 l0,10 z" fill="#1f4fff"/>
              <text x="520" y="440" class="muted">← электроны</text>
              <g id="moving-carriers"></g>
            </g>

            <text id="zone-label" x="450" y="176" text-anchor="middle" class="muted">обеднённая зона</text>
            <line x1="40" y1="380" x2="860" y2="380" stroke="#c6d0d8"/>
            <text x="40" y="452" class="muted">−  ионизованный акцептор</text>
            <text x="200" y="452" class="muted">○  дырка</text>
            <text x="330" y="452" class="muted">●  электрон</text>
            <text x="470" y="452" class="muted">+  ионизованный донор</text>
            <text x="860" y="484" text-anchor="end" class="muted">схема, не масштаб атомной решётки</text>
          </svg>
          <figcaption class="note">Ширина обеднённой зоны и знак смещения меняются при движении ползунков. Заряды ионов показаны схематично: реальная плотность — 10¹⁵–10¹⁸ см⁻³.</figcaption>
        </figure>

        <aside class="panel">
          <h2>Управление</h2>
          <p class="material-label" id="material-name">%%NAME%%</p>
          <div class="control">
            <label for="material-select">Материал</label>
            <select id="material-select">%%OPTIONS%%</select>
          </div>
          <div class="control">
            <label for="na">N_A, см⁻³ <output id="na-out">1.0e16</output></label>
            <input id="na" type="range" min="14" max="18" step="0.1" value="16" />
          </div>
          <div class="control">
            <label for="nd">N_D, см⁻³ <output id="nd-out">1.0e16</output></label>
            <input id="nd" type="range" min="14" max="18" step="0.1" value="16" />
          </div>
          <div class="control">
            <label for="temp">Температура <output id="temp-out">300 K</output></label>
            <input id="temp" type="range" min="250" max="400" step="1" value="300" />
          </div>
          <div class="control">
            <label for="bias">Смещение <output id="bias-out">0.00 В</output></label>
            <input id="bias" type="range" min="-1" max="0.6" step="0.01" value="0" />
          </div>
          <dl class="readout">
            <div><dt>V_bi</dt><dd id="vbi">%%VBI%% В</dd></div>
            <div><dt>барьер</dt><dd id="barrier">%%VBI%% эВ</dd></div>
            <div><dt>W</dt><dd id="width">%%WIDTH%% мкм</dd></div>
            <div><dt>C_j</dt><dd id="cap">%%CAP%% нФ/см²</dd></div>
            <div><dt>E_max</dt><dd id="field">%%FIELD%% МВ/м</dd></div>
            <div><dt>I / I_s,ref</dt><dd id="current">0</dd></div>
          </dl>
          <div class="barrier">
            <strong id="mode">Равновесие</strong>
            <div class="barrier-track"><div class="barrier-fill" id="barrier-fill"></div></div>
          </div>
        </aside>
      </div>

      <section class="cards">
        <dl class="card"><dt>Материал</dt><dd id="m-symbol">Si</dd></dl>
        <dl class="card"><dt>Зона E_g</dt><dd><span id="eg">%%EG%%</span> эВ</dd></dl>
        <dl class="card"><dt>ε_r</dt><dd id="epsr">%%EPSR%%</dd></dl>
        <dl class="card"><dt>n_i (300 K)</dt><dd><span id="ni">%%NI%%</span> см⁻³</dd></dl>
        <dl class="card"><dt>µ_n / µ_p</dt><dd><span id="mobility">%%MUN%% / %%MUP%%</span> см²/В·с</dd></dl>
      </section>
      <p class="note" id="material-note">Кремний: основной материал планарных техпроцессов.</p>

      <section class="equations">
        <article class="equation"><span class="tag">контактная разность</span><code>V_bi = (kT/q)·ln(N_A·N_D / n_i²)</code><p>Диффузия останавливается, когда дрейф в поле перехода уравновешивает её.</p></article>
        <article class="equation"><span class="tag">обеднение</span><code>W = √(2ε(V_bi−V)/q · (1/N_A + 1/N_D))</code><p>Обратное смещение расширяет зону, прямое — сужает до нуля.</p></article>
        <article class="equation"><span class="tag">ёмкость</span><code>C_j/A = ε / W</code><p>Переход — конденсатор с зазором W: варикап использует это напрямую.</p></article>
        <article class="equation"><span class="tag">вольт-ампер</span><code>I = I_s·(e^{qV/kT} − 1)</code><p>Прямое смещение — экспонента, обратное — насыщение I_s ∝ n_i².</p></article>
        <article class="equation"><span class="tag">Ферми–Дирак</span><code>f(E) = 1 / (1 + e^{(E−E_F)/kT})</code><p>Вероятность занять состояние; при E = E_F она равна ½.</p></article>
        <article class="equation"><span class="tag">уровень Ферми</span><code>E_F − E_i = kT·ln(n / n_i)</code><p>Легирование сдвигает E_F к зоне проводимости (n) или к валентной (p).</p></article>
        <article class="equation"><span class="tag">щель BCS</span><code>Δ₀ = 1.764·k_B·T_c</code><p>Слабая связь: 2Δ₀/k_BT_c ≈ 3.53. Выше T_c щель исчезает.</p></article>
        <article class="equation"><span class="tag">критическое поле</span><code>B_c(T) = B_c(0)·[1 − (T/T_c)²]</code><p>Ниже T_c поле выталкивается из объёма — эффект Мейснера.</p></article>
      </section>

      <section class="explain">
        <article><h3>Почему зона обедняется</h3><p>Электроны уходят из n в p, дырки — навстречу. На месте ушедших остаются неподвижные ионы: отрицательные акцепторы слева, положительные доноры справа. Их поле и есть барьер.</p></article>
        <article><h3>Почему ток односторонний</h3><p>Прямое смещение снижает барьер, и диффузионный ток растёт экспоненциально. Обратное — поднимает его: остаётся только ток неосновных носителей, почти не зависящий от V.</p></article>
        <article><h3>Почему это датчик</h3><p>n_i растёт с температурой примерно как exp(−E_g/2kT). Поэтому обратный ток удваивается каждые ~10 K, а V_bi падает — диод заодно термометр.</p></article>
      </section>

      <section class="group">
        <div class="group-head"><h2>Зонная теория</h2><span>металл / полупроводник / изолятор</span></div>
        <div class="split">
          <figure class="scene">%%BAND_SVG%%</figure>
          <aside class="panel">
            <h2>Правило</h2>
            <p class="material-label">Ширину запрещённой зоны E_g при 300 K используют как учебный классификатор. Граница 3 эВ условна: важны ещё плотность состояний, легирование и температура.</p>
            <dl class="readout">
              <div><dt>Металл</dt><dd>E_g ≈ 0</dd></div>
              <div><dt>Полупроводник</dt><dd>0 &lt; E_g &lt; 3 эВ</dd></div>
              <div><dt>Изолятор</dt><dd>E_g ≥ 3 эВ</dd></div>
              <div><dt>Носители</dt><dd>n_i ∝ e<sup>−E_g/2kT</sup></dd></div>
            </dl>
          </aside>
        </div>
        <table class="data-table">
          <thead><tr><th>Материал</th><th>E_g, эВ</th><th>Класс</th><th>Почему</th></tr></thead>
          <tbody>%%BAND_ROWS%%</tbody>
        </table>
        <p class="note">У металлов зоны перекрываются, поэтому E_g = 0 — упрощение: у меди проводимость есть при любой температуре, у кремния носители появляются тепловым возбуждением или легированием.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Уровень Ферми</h2><span>распределение Ферми–Дирака</span></div>
        <div class="split">
          <figure class="scene">%%FERMI_CHART%%</figure>
          <aside class="panel">
            <h2>Смещение E_F</h2>
            <div class="control">
              <label for="fermi-kind">Тип проводимости</label>
              <select id="fermi-kind">
                <option value="n">n-тип · электроны</option>
                <option value="p">p-тип · дырки</option>
              </select>
            </div>
            <div class="control">
              <label for="fermi-doping">Концентрация, см⁻³ <output id="fermi-doping-out">1.0e16</output></label>
              <input id="fermi-doping" type="range" min="10" max="19" step="0.1" value="16" />
            </div>
            <dl class="readout">
              <div><dt>E_F − E_i</dt><dd id="fermi-offset">—</dd></div>
              <div><dt>n / n_i</dt><dd id="fermi-ratio">—</dd></div>
              <div><dt>Материал</dt><dd id="fermi-material">Si</dd></div>
              <div><dt>T</dt><dd id="fermi-temp">300 K</dd></div>
            </dl>
          </aside>
        </div>
        <p class="note">E_i — середина запрещённой зоны. Для невырожденного полупроводника E_F − E_i = kT·ln(n/n_i); для p-типа знак меняется. Распределение на графике нормировано на E_F = 0: с ростом T ступенька размывается.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Сверхпроводимость</h2><span>BCS / эффект Мейснера</span></div>
        <div class="split">
          <figure class="scene">%%BCS_CHART%%</figure>
          <aside class="panel">
            <h2>Ниже T_c</h2>
            <div class="control">
              <label for="sc-select">Материал</label>
              <select id="sc-select">%%SC_OPTIONS%%</select>
            </div>
            <div class="control">
              <label for="sc-t">T / T_c <output id="sc-t-out">0.50 · 0.60 K</output></label>
              <input id="sc-t" type="range" min="0.02" max="1.1" step="0.01" value="0.5" />
            </div>
            <dl class="readout">
              <div><dt>Состояние</dt><dd id="sc-state">—</dd></div>
              <div><dt>Δ(T)</dt><dd id="sc-gap">—</dd></div>
              <div><dt>B_c / B_c(0)</dt><dd id="sc-field">—</dd></div>
              <div><dt>2Δ₀ / k_BT_c</dt><dd>3.53</dd></div>
            </dl>
          </aside>
        </div>
        <table class="data-table">
          <thead><tr><th>Материал</th><th>T_c, K</th><th>Δ₀, meV</th><th>2Δ₀ / k_BT_c</th></tr></thead>
          <tbody>%%SC_ROWS%%</tbody>
        </table>
        <p class="note">Δ(T) — интерполяция двухжидкостной модели, B_c(T) — параболическое приближение. Реальные ВТСП не описываются слабой связью BCS: у YBCO щель d-волновая, а критическое поле анизотропно.</p>
      </section>

      <p class="note">Уровень: одномерная модель Шокли с резким переходом, без генерации-рекомбинации в обеднённой зоне и без пробоя. Для реальных диодов нужны профиль легирования, подвижности с полевой зависимостью и температура кристалла.</p>
      <div class="links">
        <a href="../constants/">Константы →</a>
        <a href="../particles/">Частицы →</a>
        <a href="../qcd/">КХД →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · p-n переход</div>
      <nav><a href="../">chem/lab</a><a href="../maxwell/">максвелл</a><a href="../proton-channels/">протоны</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
    <script>
      const MATERIALS = %%MATERIALS%%;
      const SC = %%SC_JS%%;
      const K_B = 8.617333262e-5;
      const Q = 1.602176634e-19;
      const EPS0 = 8.8541878128e-12;
      const T_REF = 300;
      const JX = 450;
      const state = { index: 0, na: 1e16, nd: 1e16, temp: 300, bias: 0 };
      const $ = (id) => document.getElementById(id);
      const els = {
        select: $('material-select'), na: $('na'), nd: $('nd'), temp: $('temp'), bias: $('bias'),
        naOut: $('na-out'), ndOut: $('nd-out'), tempOut: $('temp-out'), biasOut: $('bias-out'),
        clipPBulk: $('clip-p-bulk'), clipNBulk: $('clip-n-bulk'),
        clipPDep: $('clip-p-dep'), clipNDep: $('clip-n-dep'),
        band: $('band'), flow: $('flow'), moving: $('moving-carriers'), mode: $('mode'),
        edgeP: $('edge-p'), edgeN: $('edge-n'),
        fill: $('barrier-fill'), zone: $('zone-label')
      };

      const ni = (m, T) => m.ni_300_cm3 * Math.pow(T / T_REF, 1.5)
        * Math.exp(m.eg_ev / (2 * K_B) * (1 / T_REF - 1 / T));

      const calc = () => {
        const m = MATERIALS[state.index];
        const T = state.temp;
        const n_i = ni(m, T);
        const ratio = state.na * state.nd / (n_i * n_i);
        const vbi = ratio > 1 ? K_B * T * Math.log(ratio) : 0;
        const v = Math.max(vbi - state.bias, 0);
        const width = v > 0
          ? Math.sqrt(2 * m.eps_r * EPS0 * v / Q * (1 / (state.na * 1e6) + 1 / (state.nd * 1e6)))
          : 0;
        const cap = width > 0 ? m.eps_r * EPS0 / width * 1e5 : 0;
        const field = width > 0 ? 2 * v / width / 1e6 : 0;
        const scale = Math.pow(n_i / m.ni_cm3, 2) * (1 / state.na + 1 / state.nd) / (2 / 1e16);
        const i = scale * Math.expm1(state.bias / (K_B * T));
        return { m, vbi, width, cap, field, i };
      };

      const sci = (x) => {
        if (!isFinite(x)) return '—';
        if (x === 0) return '0';
        const sign = x < 0 ? '−' : '';
        const a = Math.abs(x);
        if (a >= 0.01 && a < 1e4) return sign + a.toFixed(2);
        const exp = Math.floor(Math.log10(a));
        const mant = a / Math.pow(10, exp);
        const sup = String(exp).replace('-', '⁻').replace(/[0-9]/g, d => '⁰¹²³⁴⁵⁶⁷⁸⁹'[d]);
        return sign + mant.toFixed(1) + '×10' + sup;
      };

      const layout = (c) => {
        const wUm = c.width * 1e6;
        const total = Math.max(0, Math.min(300, wUm * 120));
        const wp = total * state.nd / (state.na + state.nd);
        const wn = total - wp;
        els.clipPDep.setAttribute('x', JX - wp);
        els.clipPDep.setAttribute('width', wp);
        els.clipNDep.setAttribute('x', JX);
        els.clipNDep.setAttribute('width', wn);
        els.clipPBulk.setAttribute('x', 40);
        els.clipPBulk.setAttribute('width', Math.max(0, JX - wp - 40));
        els.clipNBulk.setAttribute('x', JX + wn);
        els.clipNBulk.setAttribute('width', Math.max(0, 860 - JX - wn));
        els.band.setAttribute('x', JX - wp);
        els.band.setAttribute('width', wp + wn);
        els.edgeP.setAttribute('x1', JX - wp); els.edgeP.setAttribute('x2', JX - wp);
        els.edgeN.setAttribute('x1', JX + wn); els.edgeN.setAttribute('x2', JX + wn);
        els.zone.textContent = total < 2 ? 'нет обеднения' : 'обеднённая зона';
      };

      const moving = () => {
        const c = calc();
        const fwd = state.bias > 0.02 && c.width > 0;
        els.flow.setAttribute('opacity', fwd ? '1' : '0');
        els.mode.textContent = state.bias > 0.02
          ? 'Прямое смещение · барьер снижен'
          : state.bias < -0.02
            ? 'Обратное смещение · барьер выше, зона шире'
            : 'Равновесие · ток равен нулю';
        const share = Math.max(0, Math.min(1, (c.vbi - state.bias) / Math.max(c.vbi, 1e-6)));
        els.fill.style.width = (share * 100).toFixed(0) + '%';
        if (fwd) {
          els.moving.innerHTML = '';
          const speed = Math.min(0.9, 0.08 + Math.log10(Math.abs(c.i) + 1) / 12);
          for (let k = 0; k < 4; k += 1) {
            const t = ((performance.now() / 1000) * speed + k / 4) % 1;
            const x = 400 + t * 100;
            const hole = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            hole.setAttribute('cx', x); hole.setAttribute('cy', 386); hole.setAttribute('r', 5);
            hole.setAttribute('fill', '#fff'); hole.setAttribute('stroke', '#ff5a5f');
            hole.setAttribute('stroke-width', '1.8');
            els.moving.append(hole);
            const electron = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            electron.setAttribute('cx', 500 - t * 100); electron.setAttribute('cy', 424);
            electron.setAttribute('r', 5); electron.setAttribute('fill', '#1f4fff');
            els.moving.append(electron);
          }
        } else {
          els.moving.innerHTML = '';
        }
      };

      const update = () => {
        state.na = Math.pow(10, Number(els.na.value));
        state.nd = Math.pow(10, Number(els.nd.value));
        state.temp = Number(els.temp.value);
        state.bias = Number(els.bias.value);
        const r = calc();
        const m = r.m;
        els.naOut.textContent = sci(state.na);
        els.ndOut.textContent = sci(state.nd);
        els.tempOut.textContent = state.temp + ' K';
        els.biasOut.textContent = (state.bias >= 0 ? '+' : '') + state.bias.toFixed(2) + ' В';
        $('vbi').textContent = r.vbi.toFixed(3) + ' В';
        $('barrier').textContent = Math.max(0, r.vbi - state.bias).toFixed(3) + ' эВ';
        $('width').textContent = (r.width * 1e6).toFixed(3) + ' мкм';
        $('cap').textContent = r.cap.toFixed(1) + ' нФ/см²';
        $('field').textContent = r.field.toFixed(2) + ' МВ/м';
        $('current').textContent = sci(r.i);
        $('m-symbol').textContent = m.symbol;
        $('eg').textContent = m.eg_ev.toFixed(2);
        $('epsr').textContent = m.eps_r.toFixed(1);
        $('ni').textContent = sci(m.ni_300_cm3);
        $('mobility').textContent = m.mu_n_cm2.toFixed(0) + ' / ' + m.mu_p_cm2.toFixed(0);
        $('material-note').textContent = m.note || '';
        $('material-name').textContent = m.name_ru;
        layout(r);
        updateFermi();
        updateSc();
      };

      const updateFermi = () => {
        const m = MATERIALS[state.index];
        const doping = Math.pow(10, Number($('fermi-doping').value));
        const kind = $('fermi-kind').value;
        const n_i = ni(m, state.temp);
        const ratio = doping / n_i;
        const offset = K_B * state.temp * Math.log(ratio) * (kind === 'n' ? 1 : -1);
        $('fermi-doping-out').textContent = sci(doping);
        $('fermi-offset').textContent = (offset >= 0 ? '+' : '−')
          + Math.abs(offset * 1000).toFixed(1) + ' мэВ';
        $('fermi-ratio').textContent = sci(ratio);
        $('fermi-material').textContent = m.symbol;
        $('fermi-temp').textContent = state.temp + ' K';
      };

      const updateSc = () => {
        const entry = SC[Number($('sc-select').value)];
        const t = Number($('sc-t').value);
        const temperature = entry.tc_k * t;
        const gap0 = 1.764 * K_B * entry.tc_k;
        let gap = 0;
        let field = 0;
        if (t < 1) {
          gap = gap0 * Math.tanh(1.74 * Math.sqrt(1 / t - 1));
          field = 1 - t * t;
        }
        $('sc-t-out').textContent = t.toFixed(2) + ' · ' + temperature.toFixed(2) + ' K';
        $('sc-state').textContent = t < 1 ? 'Мейснер · B = 0' : 'нормальное · поле проникает';
        $('sc-gap').textContent = (gap * 1000).toFixed(2) + ' мэВ';
        $('sc-field').textContent = field.toFixed(3);
      };

      $('fermi-kind').addEventListener('change', updateFermi);
      $('fermi-doping').addEventListener('input', updateFermi);
      $('sc-select').addEventListener('change', updateSc);
      $('sc-t').addEventListener('input', updateSc);

      els.select.addEventListener('change', () => {
        state.index = Number(els.select.value);
        update();
      });
      [els.na, els.nd, els.temp, els.bias].forEach((el) => el.addEventListener('input', update));

      const loop = () => { moving(); requestAnimationFrame(loop); };
      update();
      requestAnimationFrame(loop);
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
