"""Render the simple-proteins and prions page.

    python3 core/proteins_page.py
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

try:
    from . import enzymes, proteins
except ImportError:
    import enzymes
    import proteins

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'proteins-dist' / 'index.html'


def _polyline(points, x, y) -> str:
    return ' '.join(
        f'{x(px):.1f},{y(py):.1f}' for px, py in points
    )


def _oxygen_chart() -> str:
    width, height = 760, 300
    left, right, top, bottom = 58, 20, 18, 38
    plot_w = width - left - right
    plot_h = height - top - bottom
    x = lambda value: left + value / 100 * plot_w
    y = lambda value: top + (1 - value) * plot_h
    hb_74 = proteins.oxygen_curve(7.4, p50_mmhg=26.0, hill=2.8)
    hb_72 = proteins.oxygen_curve(7.2, p50_mmhg=26.0, hill=2.8)
    mb = proteins.oxygen_curve(7.4, p50_mmhg=2.8, hill=1.0)
    grid = []
    for value in (0, 20, 40, 60, 80, 100):
        gx = x(value)
        grid.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{height-bottom}" class="grid"/>')
        grid.append(f'<text x="{gx:.1f}" y="{height-13}" text-anchor="middle">{value}</text>')
    for value in (0, 0.25, 0.5, 0.75, 1.0):
        gy = y(value)
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{width-right}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{left-8}" y="{gy+3:.1f}" text-anchor="end">{value:.2f}</text>')
    marker_x = x(26)
    return (
        f'<svg id="oxygen-chart" class="oxygen-chart" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Кривые насыщения кислородом: гемоглобин и миоглобин">'
        + ''.join(grid)
        + f'<polyline points="{_polyline(mb, x, y)}" class="curve mb"/>'
        + f'<polyline points="{_polyline(hb_72, x, y)}" class="curve hb-bohr"/>'
        + f'<polyline points="{_polyline(hb_74, x, y)}" class="curve hb"/>'
        + f'<line id="po2-marker" x1="{marker_x:.1f}" y1="{top}" x2="{marker_x:.1f}" y2="{height-bottom}" class="marker"/>'
        + '<text x="20" y="14" class="legend hb-label">Hb pH 7.4</text>'
        + '<text x="120" y="14" class="legend bohr-label">Hb pH 7.2</text>'
        + '<text x="225" y="14" class="legend mb-label">миоглобин</text>'
        + f'<text x="{width-right}" y="{height-3}" text-anchor="end">pO₂, мм рт. ст.</text>'
        + f'<text x="16" y="30">Y</text>'
        + '</svg>'
    )


def _hemoglobin_svg() -> str:
    return '''<svg class="hemoglobin-svg" viewBox="0 0 720 300" role="img" aria-label="Тетрамер гемоглобина α₂β₂ с четырьмя гемами">
      <circle cx="188" cy="104" r="54" class="globin alpha"/>
      <circle cx="188" cy="196" r="54" class="globin alpha"/>
      <circle cx="330" cy="104" r="54" class="globin beta"/>
      <circle cx="330" cy="196" r="54" class="globin beta"/>
      <text x="188" y="109" text-anchor="middle" class="subunit">α</text>
      <text x="188" y="201" text-anchor="middle" class="subunit">α</text>
      <text x="330" y="109" text-anchor="middle" class="subunit">β</text>
      <text x="330" y="201" text-anchor="middle" class="subunit">β</text>
      <g class="heme-group"><rect x="160" y="82" width="20" height="20" rx="3"/><text x="170" y="97" text-anchor="middle">Fe</text></g>
      <g class="heme-group"><rect x="160" y="174" width="20" height="20" rx="3"/><text x="170" y="189" text-anchor="middle">Fe</text></g>
      <g class="heme-group"><rect x="302" y="82" width="20" height="20" rx="3"/><text x="312" y="97" text-anchor="middle">Fe</text></g>
      <g class="heme-group"><rect x="302" y="174" width="20" height="20" rx="3"/><text x="312" y="189" text-anchor="middle">Fe</text></g>
      <text x="500" y="86" class="label">4 субъединицы</text>
      <text x="500" y="110" class="muted">α₂β₂-тетрамер</text>
      <text x="500" y="148" class="label">4 гема</text>
      <text x="500" y="172" class="muted">Fe²⁺ обратимо связывает O₂</text>
      <text x="500" y="210" class="label">кооперативность</text>
      <text x="500" y="234" class="muted">Hill n ≈ 2.8</text>
      <path d="M380,150 C420,130 450,120 490,110" class="callout"/>
      <path d="M380,180 C420,195 450,205 490,200" class="callout"/>
      <text x="360" y="34" text-anchor="middle" class="muted">O₂</text>
      <path d="M360,42 L360,64" class="o2"/>
      <path d="M342,52 L360,64 L378,52" class="o2"/>
    </svg>'''


def _heme_svg(metal: str) -> str:
    data = proteins.HEME_METALS[metal]
    active = 'active' if data['binding'] else 'inactive'
    return f'''<svg class="heme-svg" viewBox="0 0 260 190" role="img" aria-label="{data['title']}: {data['label']}">
      <rect x="18" y="18" width="224" height="154" rx="16" class="porphyrin"/>
      <path d="M130,42 L188,76 L188,132 L130,166 L72,132 L72,76 Z" class="ring"/>
      <text x="130" y="38" text-anchor="middle" class="ligand">N</text>
      <text x="205" y="104" text-anchor="middle" class="ligand">N</text>
      <text x="130" y="184" text-anchor="middle" class="ligand">N</text>
      <text x="55" y="104" text-anchor="middle" class="ligand">N</text>
      <circle cx="130" cy="104" r="23" class="metal {active}"/>
      <text x="130" y="110" text-anchor="middle" class="metal-label">{data['label']}</text>
      <text x="130" y="18" text-anchor="middle" class="heme-title">{data['title']}</text>
    </svg>'''


def _chlorophyll_svg() -> str:
    return '''<svg class="chlorophyll-svg" viewBox="0 0 320 210" role="img" aria-label="Хлорофилл a: Mg²⁺ в хлориновом кольце">
      <rect x="18" y="18" width="284" height="174" rx="16" class="porphyrin"/>
      <path d="M130,42 L188,76 L188,132 L130,166 L72,132 L72,76 Z" class="ring"/>
      <text x="130" y="38" text-anchor="middle" class="ligand">N</text>
      <text x="205" y="104" text-anchor="middle" class="ligand">N</text>
      <text x="130" y="184" text-anchor="middle" class="ligand">N</text>
      <text x="55" y="104" text-anchor="middle" class="ligand">N</text>
      <circle cx="130" cy="104" r="23" class="metal mg"/>
      <text x="130" y="110" text-anchor="middle" class="metal-label">Mg²⁺</text>
      <path d="M188,132 L210,148 L232,132 L254,148 L276,132" class="phytol"/>
      <text x="282" y="164" text-anchor="end" class="phytol-label">фитол</text>
      <text x="130" y="18" text-anchor="middle" class="heme-title">Chlorophyll a</text>
    </svg>'''

def _ramachandran_svg() -> str:
    width, height = 640, 360
    left, top, plot = 58, 18, 300
    def x(phi: float) -> float:
        return left + (phi + 180) / 360 * plot

    def y(psi: float) -> float:
        return top + (1 - (psi + 180) / 360) * plot

    grid = []
    for value in (-180, -90, 0, 90, 180):
        gx, gy = x(value), y(value)
        grid.append(f'<line x1="{gx:.1f}" y1="{top}" x2="{gx:.1f}" y2="{top+plot}" class="grid"/>')
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{left+plot}" y2="{gy:.1f}" class="grid"/>')
        grid.append(f'<text x="{gx:.1f}" y="{top+plot+15}" text-anchor="middle">{value}</text>')
        grid.append(f'<text x="{left-7}" y="{gy+3:.1f}" text-anchor="end">{value}</text>')
    regions = (
        f'<ellipse cx="{x(-60):.1f}" cy="{y(-45):.1f}" rx="{40/360*plot:.1f}" ry="{35/360*plot:.1f}" class="region-alpha"/>'
        f'<ellipse cx="{x(-120):.1f}" cy="{y(135):.1f}" rx="{55/360*plot:.1f}" ry="{45/360*plot:.1f}" class="region-beta"/>'
        f'<ellipse cx="{x(-75):.1f}" cy="{y(145):.1f}" rx="{30/360*plot:.1f}" ry="{30/360*plot:.1f}" class="region-ppii"/>'
        f'<ellipse cx="{x(60):.1f}" cy="{y(45):.1f}" rx="{28/360*plot:.1f}" ry="{28/360*plot:.1f}" class="region-left"/>'
    )
    points = []
    for label, phi, psi, state in proteins.PRION_DIHEDRAL_POINTS:
        if state == 'cellular':
            points.append(
                f'<circle cx="{x(phi):.1f}" cy="{y(psi):.1f}" r="4" class="point-cellular"/>'
            )
        else:
            points.append(
                f'<rect x="{x(phi)-4:.1f}" y="{y(psi)-4:.1f}" width="8" height="8" class="point-scrapie"/>'
            )
    return (
        f'<svg class="ramachandran-svg" viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Диэдральная карта Рамачандрана: PrP^C в α-области, PrP^Sc в β-области">'
        + ''.join(grid) + ''.join(regions) + ''.join(points)
        + '<text x="20" y="14" class="legend alpha-label">α-спираль</text>'
        + '<text x="100" y="14" class="legend beta-label">β-слой</text>'
        + '<text x="175" y="14" class="legend ppii-label">PPII</text>'
        + '<text x="235" y="14" class="legend left-label">левая α</text>'
        + f'<text x="{left+plot+18}" y="{top+150}" class="legend point-label">● PrP^C</text>'
        + f'<text x="{left+plot+18}" y="{top+172}" class="legend point-label">■ PrP^Sc</text>'
        + f'<text x="{left+plot/2}" y="{height-3}" text-anchor="middle">φ, градусы</text>'
        + f'<text x="14" y="{top+plot/2}" text-anchor="middle" transform="rotate(-90 14 {top+plot/2})">ψ, градусы</text>'
        + '</svg>'
    )


def _prion_svg() -> str:
    return '''<svg id="prion-figure" class="prion-svg" viewBox="0 0 760 300" role="img" aria-label="Превращение PrP^C в PrP^Sc и агрегация">
      <rect x="24" y="58" width="246" height="190" rx="22" class="prion-box normal"/>
      <rect x="490" y="58" width="246" height="190" rx="22" class="prion-box scrapie"/>
      <text x="147" y="88" text-anchor="middle" class="prion-title">PrP^C</text>
      <text x="147" y="110" text-anchor="middle" class="prion-sub">α-спирали · растворим</text>
      <path d="M58,150 C80,122 102,178 124,150 S168,122 190,150" class="helix"/>
      <path d="M58,180 C80,152 102,208 124,180 S168,152 190,180" class="helix"/>
      <path d="M58,210 C80,182 102,238 124,210 S168,182 190,210" class="helix"/>
      <text x="147" y="238" text-anchor="middle" class="prion-sub">протеаза-чувствителен</text>

      <text x="613" y="88" text-anchor="middle" class="prion-title">PrP^Sc</text>
      <text x="613" y="110" text-anchor="middle" class="prion-sub">β-слои · нерастворим</text>
      <polygon points="540,148 585,138 585,154 540,164" class="beta"/>
      <polygon points="615,148 660,138 660,154 615,164" class="beta"/>
      <polygon points="540,178 585,168 585,184 540,194" class="beta"/>
      <polygon points="615,178 660,168 660,184 615,194" class="beta"/>
      <polygon points="540,208 585,198 585,214 540,224" class="beta"/>
      <polygon points="615,208 660,198 660,214 615,224" class="beta"/>
      <text x="613" y="244" text-anchor="middle" class="prion-sub">протеаза-устойчив · инфекционен</text>

      <path d="M286,154 L454,154" class="convert-arrow"/>
      <polygon points="454,145 472,154 454,163" class="convert-head"/>
      <text x="370" y="136" text-anchor="middle" class="convert-label">seed / convert</text>
      <text x="370" y="184" text-anchor="middle" class="prion-sub">PrP^Sc + PrP^C → 2 PrP^Sc</text>
      <text x="370" y="208" text-anchor="middle" class="prion-sub">амилоидные фибриллы</text>
    </svg>'''


def _dihedral_rows() -> str:
    rows = []
    for entry in proteins.PRION_DIHEDRALS:
        phi = f"{entry['phi'][0]}…{entry['phi'][1]}°"
        psi = f"{entry['psi'][0]}…{entry['psi'][1]}°"
        rows.append(
            f'<tr><td><b>{entry["label"]}</b><span>{entry["where_ru"]}</span></td>'
            f'<td>{phi}</td><td>{psi}</td><td>{entry["omega"]}°</td>'
            f'<td>{entry["note_ru"]}</td></tr>'
        )
    return ''.join(rows)


def _protein_rows() -> str:
    rows = []
    for entry in sorted(proteins.PROTEINS, key=lambda item: item['length']):
        classes = ' class="highlight"' if entry.get('highlight') else ''
        cofactor = entry.get('cofactor') or '—'
        rows.append(
            f'<tr{classes}><td><b>{entry["name_ru"]}</b><span>{entry["name"]}</span></td>'
            f'<td>{entry["length"]}</td><td>{entry["chains"]}</td>'
            f'<td>{cofactor}</td><td>{entry["role_ru"]}</td></tr>'
        )
    return ''.join(rows)


def _prion_rows() -> str:
    rows = []
    for state in proteins.PRION_STATES:
        flag = 'да' if state['infectious'] else 'нет'
        rows.append(
            f'<tr><td><b>{state["label"]}</b><span>{state["name_ru"]}</span></td>'
            f'<td>{state["structure_ru"]}</td><td>{state["solubility_ru"]}</td>'
            f'<td>{state["protease_ru"]}</td><td>{flag}</td></tr>'
        )
    return ''.join(rows)


def _disease_rows() -> str:
    return ''.join(
        f'<li><b>{code}</b> — {name}. <span>{note}</span></li>'
        for code, name, note in proteins.PRION_DISEASES
    )


def render() -> str:
    return (
        HTML_TEMPLATE
        .replace('%%OXYGEN_CHART%%', _oxygen_chart())
        .replace('%%HEMOGLOBIN_SVG%%', _hemoglobin_svg())
        .replace('%%HEME_FE%%', _heme_svg('Fe'))
        .replace('%%CHLOROPHYLL_SVG%%', _chlorophyll_svg())
        .replace('%%PRION_SVG%%', _prion_svg())
        .replace('%%RAMACHANDRAN_SVG%%', _ramachandran_svg())
        .replace('%%DIHEDRAL_ROWS%%', _dihedral_rows())
        .replace('%%ENZYME_OPTIONS%%', ''.join(
            f'<option value="{key}">{value["name_ru"]}</option>'
            for key, value in enzymes.ENZYMES.items()
        ))
        .replace('%%ENZYMES_JS%%', json.dumps(enzymes.ENZYMES, ensure_ascii=False, separators=(',', ':')))
        .replace('%%PROTEIN_ROWS%%', _protein_rows())
        .replace('%%PRION_ROWS%%', _prion_rows())
        .replace('%%DISEASE_ROWS%%', _disease_rows())
        .replace('%%HB_P50%%', '26.0')
        .replace('%%HB_HILL%%', '2.8')
        .replace('%%MB_P50%%', '2.8')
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
    <meta name="description" content="chem/lab · простые белки, гемоглобин и прионы: структура, кислородная кривая, PrP^C → PrP^Sc." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/proteins/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Простые белки и прионы — chem/lab</title>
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
      .lede { max-width:74ch; margin:18px 0 0; font-size:17px; line-height:1.6; color:var(--muted); }
      .stats { display:flex; flex-wrap:wrap; gap:28px; margin:30px 0 0; padding:16px 0 0; border-top:1px solid var(--line); }
      .stats div { min-width:100px; }
      .stats dt { font-family:var(--display); font-size:34px; font-weight:800; line-height:1; letter-spacing:-.04em; }
      .stats dd { margin:5px 0 0; font-family:var(--mono); font-size:9px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
      .group { margin-top:34px; }
      .group-head { display:flex; align-items:baseline; gap:10px; padding-bottom:9px; border-bottom:1px solid var(--line); }
      .group-head h2 { margin:0; font-family:var(--display); font-size:28px; letter-spacing:-.03em; }
      .group-head span { font-family:var(--mono); font-size:9px; color:var(--muted); }
      .protein-table { width:100%; margin-top:12px; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
      .protein-table th, .protein-table td { padding:9px 10px; border:1px solid var(--line); text-align:left; vertical-align:top; }
      .protein-table th { font-family:var(--mono); font-size:8px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      .protein-table td span { display:block; margin-top:2px; font-family:var(--mono); font-size:8px; color:var(--muted); }
      .protein-table tr.highlight { background:color-mix(in srgb,var(--cobalt) 8%,var(--paper-2)); }
      .protein-table tr.highlight td:first-child { border-left:3px solid var(--cobalt); }
      .layout { display:grid; grid-template-columns:minmax(0,1.15fr) minmax(300px,.85fr); gap:12px; margin-top:12px; align-items:start; }
      .figure { margin:0; padding:10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .figure svg { display:block; width:100%; height:auto; }
      .hemoglobin-svg text, .heme-svg text, .prion-svg text { font-family:var(--mono); font-size:11px; fill:var(--ink); }
      .hemoglobin-svg .globin { fill:#dce3ef; stroke:#9aa8b8; stroke-width:1.5; }
      .hemoglobin-svg .globin.alpha { fill:#f3d5d7; stroke:#c98f94; }
      .hemoglobin-svg .globin.beta { fill:#dce3ef; stroke:#9aa8b8; }
      .hemoglobin-svg .subunit { font-family:var(--display); font-size:26px; font-weight:800; fill:var(--ink); }
      .hemoglobin-svg .heme-group rect { fill:var(--sulfur); stroke:var(--ink); stroke-width:1; }
      .hemoglobin-svg .heme-group text { font-size:8px; }
      .hemoglobin-svg .label { font-size:12px; font-weight:700; }
      .hemoglobin-svg .muted, .muted { fill:var(--muted); color:var(--muted); }
      .hemoglobin-svg .callout { fill:none; stroke:var(--line); stroke-width:1; stroke-dasharray:3 3; }
      .hemoglobin-svg .o2 { fill:none; stroke:var(--coral); stroke-width:1.5; }
      .heme-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:10px; }
      .heme-svg .porphyrin { fill:var(--paper); stroke:var(--line); }
      .heme-svg .ring { fill:none; stroke:var(--sage); stroke-width:3; }
      .heme-svg .ligand { font-size:10px; fill:var(--muted); }
      .heme-svg .metal { fill:var(--paper-2); stroke:var(--ink); stroke-width:2; }
      .heme-svg .metal.active { fill:var(--coral); }
      .heme-svg .metal.inactive { fill:var(--sage); }
      .heme-svg .metal-label { font-family:var(--display); font-size:16px; font-weight:800; }
      .heme-svg .heme-title { font-size:10px; fill:var(--muted); }
      .heme-card h3 { margin:0 0 6px; font-family:var(--display); font-size:20px; letter-spacing:-.02em; }
      .heme-card p { margin:0; font-size:11px; line-height:1.5; color:var(--muted); }
      .hemoglobin-copy { padding:14px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .hemoglobin-copy h3 { margin:0 0 8px; font-family:var(--display); font-size:22px; letter-spacing:-.02em; }
      .hemoglobin-copy p { margin:0 0 10px; font-size:12px; line-height:1.55; color:var(--muted); }
      .hemoglobin-copy .facts { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
      .hemoglobin-copy .facts span { padding:7px 8px; border:1px solid var(--line); font-family:var(--mono); font-size:9px; color:var(--muted); }
      .chlorophyll-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:12px; }
      .chlorophyll-card { padding:12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .chlorophyll-card h3 { margin:0 0 8px; font-family:var(--display); font-size:21px; letter-spacing:-.02em; }
      .chlorophyll-card p { margin:0; font-size:11px; line-height:1.5; color:var(--muted); }
      .chlorophyll-svg { display:block; width:100%; height:auto; margin-bottom:8px; }
      .chlorophyll-svg .porphyrin { fill:var(--paper); stroke:var(--line); }
      .chlorophyll-svg .ring { fill:none; stroke:var(--sage); stroke-width:3; }
      .chlorophyll-svg .ligand { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .chlorophyll-svg .metal { fill:var(--sage); stroke:var(--ink); stroke-width:2; }
      .chlorophyll-svg .metal-label { font-family:var(--display); font-size:16px; font-weight:800; }
      .chlorophyll-svg .heme-title { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .chlorophyll-svg .phytol { fill:none; stroke:var(--sulfur); stroke-width:3; }
      .chlorophyll-svg .phytol-label { font-family:var(--mono); font-size:9px; fill:var(--muted); }
      .chlorophyll-facts { display:flex; flex-wrap:wrap; gap:6px; margin-top:9px; }
      .chlorophyll-facts span { padding:5px 7px; border:1px solid var(--line); font-family:var(--mono); font-size:8px; color:var(--muted); }
      .oxygen-wrap { margin-top:12px; padding:10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .oxygen-chart { display:block; width:100%; height:auto; }
      .oxygen-chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .oxygen-chart .grid { stroke:var(--line); stroke-width:.8; }
      .oxygen-chart polyline { fill:none; stroke-width:2.4; }
      .oxygen-chart .hb { stroke:var(--cobalt); }
      .oxygen-chart .hb-bohr { stroke:var(--coral); stroke-dasharray:5 4; }
      .oxygen-chart .mb { stroke:var(--sage); }
      .oxygen-chart .marker { stroke:var(--coral); stroke-dasharray:3 3; stroke-width:1; }
      .oxygen-chart .legend { font-size:9px; }
      .oxygen-chart .hb-label { fill:var(--cobalt); }
      .oxygen-chart .bohr-label { fill:var(--coral); }
      .oxygen-chart .mb-label { fill:var(--sage); }
      .controls { display:grid; grid-template-columns:minmax(0,1fr) 180px auto auto; gap:12px; align-items:end; margin-top:10px; padding-top:10px; border-top:1px solid var(--line); }
      .controls label { font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
      .controls input, .controls select { width:100%; margin-top:5px; padding:7px 8px; border:1px solid var(--line); border-radius:2px; background:var(--paper); color:var(--ink); font-family:var(--mono); font-size:12px; }
      .readout { font-family:var(--display); font-size:28px; color:var(--cobalt); line-height:1; }
      .readout.mb { color:var(--sage); }
      .enzyme-chart { display:block; width:100%; height:auto; }
      .enzyme-chart text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .enzyme-chart .grid { stroke:var(--line); stroke-width:.8; }
      .enzyme-chart .curve { fill:none; stroke:var(--cobalt); stroke-width:2.4; }
      .enzyme-chart .marker { fill:var(--sulfur); stroke:var(--ink); stroke-width:1.2; }
      .prion-layout { display:grid; grid-template-columns:minmax(0,1.25fr) minmax(280px,.75fr); gap:12px; margin-top:12px; align-items:start; }
      .prion-svg .prion-box.normal { fill:#f3f8f6; stroke:var(--sage); stroke-width:1.5; }
      .prion-svg .prion-box.scrapie { fill:#fff1f1; stroke:var(--coral); stroke-width:1.5; }
      .prion-svg .prion-title { font-family:var(--display); font-size:23px; font-weight:800; }
      .prion-svg .prion-sub { font-size:10px; fill:var(--muted); }
      .prion-svg .helix { fill:none; stroke:var(--sage); stroke-width:3; }
      .prion-svg .beta { fill:var(--coral); stroke:#b23d42; stroke-width:1; }
      .prion-svg .convert-arrow { stroke:var(--ink); stroke-width:2; }
      .prion-svg .convert-head { fill:var(--ink); }
      .prion-svg .convert-label { font-size:10px; fill:var(--muted); }
      .prion-table { width:100%; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
      .prion-table th, .prion-table td { padding:8px 9px; border:1px solid var(--line); text-align:left; vertical-align:top; }
      .prion-table th { font-family:var(--mono); font-size:8px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
      .prion-table td span { display:block; margin-top:2px; font-family:var(--mono); font-size:8px; color:var(--muted); }
      .dihedral-layout { display:grid; grid-template-columns:minmax(0,1.05fr) minmax(300px,.95fr); gap:12px; margin-top:12px; align-items:start; }
      .ramachandran-svg { display:block; width:100%; height:auto; padding:10px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .ramachandran-svg text { font-family:var(--mono); font-size:10px; fill:var(--muted); }
      .ramachandran-svg .grid { stroke:var(--line); stroke-width:.8; }
      .ramachandran-svg .region-alpha { fill:var(--cobalt); fill-opacity:.16; }
      .ramachandran-svg .region-beta { fill:var(--coral); fill-opacity:.16; }
      .ramachandran-svg .region-ppii { fill:var(--sulfur); fill-opacity:.24; }
      .ramachandran-svg .region-left { fill:var(--sage); fill-opacity:.14; }
      .ramachandran-svg .point-cellular { fill:var(--cobalt); }
      .ramachandran-svg .point-scrapie { fill:var(--coral); }
      .ramachandran-svg .legend { font-size:9px; }
      .ramachandran-svg .alpha-label { fill:var(--cobalt); }
      .ramachandran-svg .beta-label { fill:var(--coral); }
      .ramachandran-svg .ppii-label { fill:#a88400; }
      .ramachandran-svg .left-label { fill:var(--sage); }
      .ramachandran-svg .point-label { fill:var(--ink); }
      .dihedral-table { width:100%; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
      .dihedral-table th, .dihedral-table td { padding:8px 9px; border:1px solid var(--line); text-align:left; vertical-align:top; }
      .dihedral-table th { font-family:var(--mono); font-size:8px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); }
      .dihedral-table td span { display:block; margin-top:2px; font-family:var(--mono); font-size:8px; color:var(--muted); }
      .diseases { margin:12px 0 0; padding:12px 14px 12px 30px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-size:11px; line-height:1.7; color:var(--muted); }
      .diseases b { color:var(--ink); }
      .note { margin-top:18px; padding:11px 13px; border:1px dashed var(--line); font-family:var(--mono); font-size:9px; line-height:1.6; color:var(--muted); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .layout,.prion-layout,.dihedral-layout{grid-template-columns:1fr} .heme-grid{grid-template-columns:1fr} }
      @media (max-width:760px) { .top{flex-direction:column;align-items:flex-start}.top nav{width:100%;flex-direction:column;align-items:flex-start;gap:8px}.wrap{padding:30px 18px 48px}.controls{grid-template-columns:1fr}footer.page-foot{padding:18px;flex-direction:column} }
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
        <p class="eyebrow">PROTEINS / FOLDING / PRIONS</p>
        <h1>Простые белки и <em>прионы</em>.</h1>
        <p class="lede">От глутатиона из трёх аминокислот до гемоглобина и прионного белка. Одна и та же цепь может быть растворимой, работать переносчиком кислорода — или стать матрицей для собственного misfolded-состояния.</p>
        <dl class="stats">
          <div><dt>20</dt><dd>аминокислот</dd></div>
          <div><dt>4</dt><dd>уровня структуры</dd></div>
          <div><dt>287</dt><dd>aa в α₂β₂ гемоглобине</dd></div>
          <div><dt>253</dt><dd>aa в PrP</dd></div>
        </dl>
      </section>

      <section class="group">
        <div class="group-head"><h2>Простые белки</h2><span>по длине цепи</span></div>
        <table class="protein-table">
          <thead><tr><th>Белок</th><th>Длина, aa</th><th>Цепи</th><th>Кофактор</th><th>Роль</th></tr></thead>
          <tbody>%%PROTEIN_ROWS%%</tbody>
        </table>
        <p class="note">«Простой» здесь — учебная шкала, а не формальная классификация. Гемоглобин — тетрамер с четырьмя гемами; его α- и β-цепи по отдельности гораздо проще.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Гемоглобин</h2><span>α₂β₂ + 4 гема</span></div>
        <div class="layout">
          <figure class="figure">%%HEMOGLOBIN_SVG%%</figure>
          <div class="hemoglobin-copy">
            <h3>Почему четыре гема?</h3>
            <p>Каждая субъединица несёт один гем. Связывание O₂ с одним гемом меняет конформацию тетрамера и повышает сродство следующих субъединиц — это кооперативность, а не четыре независимых миоглобина.</p>
            <div class="facts"><span>α₂β₂</span><span>4 × Fe²⁺</span><span>P50 ≈ 26 мм рт. ст.</span><span>Hill n ≈ 2.8</span></div>
          </div>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Fe и Mg: гем и хлорофилл</h2><span>два порфирина</span></div>
        <div class="chlorophyll-grid">
          <article class="chlorophyll-card"><h3>Гем: Fe²⁺</h3>%%HEME_FE%%<p>Железо в порфириновом кольце обратимо связывает O₂. Это рабочая группа гемоглобина и миоглобина.</p><div class="chlorophyll-facts"><span>Fe²⁺</span><span>O₂ transport</span><span>гем</span></div></article>
          <article class="chlorophyll-card"><h3>Хлорофилл a: Mg²⁺</h3>%%CHLOROPHYLL_SVG%%<p>Магний в хлориновом кольце поглощает свет и участвует в переносе электрона в фотосистеме II. Это не переносчик O₂.</p><div class="chlorophyll-facts"><span>430 нм</span><span>662 нм</span><span>фотосистема II</span></div></article>
        </div>
        <p class="note">6 CO₂ + 6 H₂O + свет → C₆H₁₂O₆ + 6 O₂. «Гемоглобин с Mg» не является физиологической формой: Mg²⁺ — металл хлорофилла, Fe²⁺ — металл гема. Сравнение полезно как what-if, но не как замена железа в гемоглобине.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Кислородная кривая</h2><span>Hill equation</span></div>
        <div class="oxygen-wrap">
          %%OXYGEN_CHART%%
          <div class="controls">
            <label>pO₂, мм рт. ст. <output id="po2-out">26</output><input id="po2" type="range" min="1" max="100" step="1" value="26" /></label>
            <label>pH<select id="ph"><option value="7.4">7.4 — норма</option><option value="7.2">7.2 — ацидоз</option></select></label>
            <div><span class="eyebrow">Hb</span><div id="hb-out" class="readout">50%</div></div>
            <div><span class="eyebrow">Mb</span><div id="mb-out" class="readout mb">—</div></div>
          </div>
          <p class="note">Y = pO₂ⁿ / (P50ⁿ + pO₂ⁿ). Hb: P50 = 26 мм рт. ст., n = 2.8; Mb: P50 = 2.8 мм рт. ст., n = 1. Понижение pH сдвигает кривую Hb вправо (эффект Бора).</p>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Прионы</h2><span>PrP^C → PrP^Sc</span></div>
        <div class="prion-layout">
          <figure class="figure">%%PRION_SVG%%</figure>
          <div>
            <table class="prion-table">
              <thead><tr><th>Форма</th><th>Структура</th><th>Растворимость</th><th>Протеазы</th><th>Инфекционна</th></tr></thead>
              <tbody>%%PRION_ROWS%%</tbody>
            </table>
            <ul class="diseases">%%DISEASE_ROWS%%</ul>
          </div>
        </div>
        <p class="note">Прионная гипотеза: инфекционность передаётся белковой конформацией, без нуклеиновой кислоты. PrP^Sc служит матрицей, превращающей PrP^C в ту же β-богатую форму; агрегаты устойчивы к протеазам. Не все амилоиды инфекционны, а «prion-like» распространение в нейродегенерации — более широкое и осторожное понятие.</p>
      </section>

      <section class="group">
        <div class="group-head"><h2>Диэдры прионов</h2><span>φ, ψ, ω</span></div>
        <div class="dihedral-layout">
          <figure class="figure">%%RAMACHANDRAN_SVG%%</figure>
          <div>
            <p class="lede" style="margin-top:0;font-size:14px">Остов белка описывают три диэдра: φ (Cα–C), ψ (N–Cα) и ω (пептидная связь). Переход PrP^C → PrP^Sc — это переупаковка φ/ψ из α-области в β-область, а не только изменение внешней «формы».</p>
            <table class="dihedral-table">
              <thead><tr><th>Область</th><th>φ</th><th>ψ</th><th>ω</th><th>Смысл</th></tr></thead>
              <tbody>%%DIHEDRAL_ROWS%%</tbody>
            </table>
            <p class="note" style="margin-top:10px">ω обычно 180° (trans). У X-Pro встречается cis ≈ 0°; изомеризация пролина медленная и может влиять на конверсию. Gly-богатый N-конец PrP не имеет фиксированных φ/ψ. Точки на карте — репрезентативные, не результат подгонки структуры.</p>
          </div>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Ферментативная кинетика</h2><span>Michaelis–Menten · inhibition</span></div>
        <div class="oxygen-wrap">
          <svg id="enzyme-chart" class="enzyme-chart" viewBox="0 0 760 300" role="img"
            aria-label="Скорость ферментативной реакции от концентрации субстрата"></svg>
          <div class="controls">
            <label>Фермент<select id="enzyme">%%ENZYME_OPTIONS%%</select></label>
            <label>Субстрат, ×Km <output id="substrate-out">1.0</output>
              <input id="substrate" type="range" min="-2" max="1" step="0.1" value="0" />
            </label>
            <label>Ингибитор, ×Ki <output id="inhibitor-out">0.0</output>
              <input id="inhibitor" type="range" min="0" max="2" step="0.05" value="0" />
            </label>
            <label>Тип<select id="inhibit-mode">
              <option value="competitive">конкурентный</option>
              <option value="noncompetitive">неконкурентный</option>
              <option value="uncompetitive">неконкурентный (uncompetitive)</option>
            </select></label>
            <div><span class="eyebrow">v / Vmax</span><div id="enzyme-out" class="readout">—</div></div>
          </div>
          <p class="note" id="enzyme-note">V = Vmax·[S]/(Km+[S]); конкурентный ингибитор повышает Km, не меняя Vmax. Неконкурентный снижает Vmax, Km остаётся; uncompetitive снижает оба.</p>
        </div>
      </section>

      <div class="links">
        <a href="../proton-channels/">Протонные каналы →</a>
        <a href="../reactions/">Реакции →</a>
        <a href="../catalog/">3D-каталог →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · белки и прионы</div>
      <nav><a href="../">chem/lab</a><a href="../proton-channels/">протоны</a><a href="../catalog/">каталог</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
    <script>
      const DATA = { hbP50: %%HB_P50%%, hbN: %%HB_HILL%%, mbP50: %%MB_P50%%, shift: 0.6 };
      const $ = (id) => document.getElementById(id);
      const sat = (p, p50, n) => p ** n / (p50 ** n + p ** n);
      const update = () => {
        const po2 = Number($('po2').value);
        const ph = Number($('ph').value);
        const p50 = DATA.hbP50 * 10 ** (DATA.shift * (7.4 - ph));
        const hb = sat(po2, p50, DATA.hbN);
        const mb = sat(po2, DATA.mbP50, 1);
        $('po2-out').textContent = String(po2);
        $('hb-out').textContent = (hb * 100).toFixed(1) + '%';
        $('mb-out').textContent = (mb * 100).toFixed(1) + '%';
        const x = 58 + po2 / 100 * (760 - 58 - 20);
        const marker = $('po2-marker');
        if (marker) {
          marker.setAttribute('x1', x.toFixed(1));
          marker.setAttribute('x2', x.toFixed(1));
        }
      };
      $('po2').addEventListener('input', update);
      $('ph').addEventListener('change', update);
      update();

      const ENZYMES = %%ENZYMES_JS%%;
      const enzymeSelect = $('enzyme');
      const substrate = $('substrate');
      const inhibitor = $('inhibitor');
      const inhibitMode = $('inhibit-mode');
      const drawEnzyme = () => {
        const entry = ENZYMES[enzymeSelect.value];
        const ratio = 10 ** Number(substrate.value);
        const s = entry.km * ratio;
        const iOverKi = Number(inhibitor.value);
        const factor = 1 + iOverKi;
        const mode = inhibitMode.value;
        let vmax = entry.vmax;
        let km = entry.km;
        if (mode === 'competitive') km *= factor;
        if (mode === 'noncompetitive') vmax /= factor;
        if (mode === 'uncompetitive') { vmax /= factor; km /= factor; }
        const velocity = vmax * s / (km + s);
        $('substrate-out').textContent = ratio.toFixed(2);
        $('inhibitor-out').textContent = iOverKi.toFixed(2);
        $('enzyme-out').textContent = (velocity / entry.vmax * 100).toFixed(1) + '%';
        $('enzyme-note').textContent =
          'Vmax_app = ' + vmax.toFixed(3) + ' · Km_app = ' + km.toFixed(3) +
          ' (в единицах Km фермента). Конкурентный ингибитор повышает Km, неконкурентный снижает Vmax, uncompetitive — оба.';
        const W = 760, H = 300, L = 58, R = 20, T = 18, B = 38;
        const maxS = Math.max(entry.km * 5, s * 1.2);
        const x = (value) => L + (value / maxS) * (W - L - R);
        const y = (value) => T + (1 - value / entry.vmax) * (H - T - B);
        const points = [];
        for (let index = 0; index <= 120; index += 1) {
          const value = maxS * index / 120;
          points.push(x(value).toFixed(1) + ',' + y(vmax * value / (km + value)).toFixed(1));
        }
        const grid = [];
        for (let tick = 0; tick <= 4; tick += 1) {
          const gx = L + tick / 4 * (W - L - R);
          grid.push('<line class="grid" x1="' + gx.toFixed(1) + '" y1="' + T + '" x2="' + gx.toFixed(1) + '" y2="' + (H - B) + '"/>');
          grid.push('<text x="' + gx.toFixed(1) + '" y="' + (H - 18) + '" text-anchor="middle">' + (tick * maxS / 4).toFixed(2) + '</text>');
        }
        for (let tick = 0; tick <= 4; tick += 1) {
          const gy = T + tick / 4 * (H - T - B);
          grid.push('<line class="grid" x1="' + L + '" y1="' + gy.toFixed(1) + '" x2="' + (W - R) + '" y2="' + gy.toFixed(1) + '"/>');
          grid.push('<text x="' + (L - 8) + '" y="' + (gy + 3).toFixed(1) + '" text-anchor="end">' + (entry.vmax * (1 - tick / 4)).toFixed(2) + '</text>');
        }
        $('enzyme-chart').innerHTML = grid.join('') +
          '<polyline class="curve" points="' + points.join(' ') + '"/>' +
          '<circle class="marker" cx="' + x(s).toFixed(1) + '" cy="' + y(velocity).toFixed(1) + '" r="5"/>' +
          '<text x="' + (W - R) + '" y="' + (H - 3) + '" text-anchor="end">[S]</text>' +
          '<text x="8" y="' + (T + 4) + '">v</text>';
      };
      enzymeSelect.addEventListener('change', drawEnzyme);
      substrate.addEventListener('input', drawEnzyme);
      inhibitor.addEventListener('input', drawEnzyme);
      inhibitMode.addEventListener('change', drawEnzyme);
      drawEnzyme();
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
