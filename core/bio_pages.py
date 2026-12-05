"""Static pages for peptides, biopolymers, polysaccharides and geometry.

The four pages share one shell and the existing Python data layers; this keeps
the biology section navigable without duplicating a large HTML template.

    python3 core/bio_pages.py
"""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path

try:
    from . import biopolymers, geometry, molecules, peptides, polysaccharides
    from .molecule import parse
except ImportError:
    import biopolymers
    import geometry
    import molecules
    import peptides
    import polysaccharides
    from molecule import parse

ROOT = Path(__file__).resolve().parent
PAGES = {
    'peptides': ROOT / 'peptides-dist' / 'index.html',
    'biopolymers': ROOT / 'biopolymers-dist' / 'index.html',
    'polysaccharides': ROOT / 'polysaccharides-dist' / 'index.html',
    'geometry': ROOT / 'geometry-dist' / 'index.html',
}

NAV = '''<nav class="domain-nav" aria-label="Домены">
  <a href="../table/">Таблица</a>
  <a href="../catalog/">3D-каталог</a>
  <a href="../reactions/">Реакции</a>
  <a href="../pharma/">Фарма</a>
  <a href="../proteins/">Белки</a>
  <a href="../proton-channels/">Протоны</a>
  <a href="../peptides/">Пептиды</a>
  <a href="../biopolymers/">Биополимеры</a>
  <a href="../polysaccharides/">Полисахариды</a>
  <a href="../geometry/">Геометрия</a>
  <a href="../particles/">Частицы</a>
  <a href="../constants/">Константы</a>
  <a href="../orbits/">Орбиты</a>
  <a href="../cosmology/">Космология</a>
</nav>'''

CSS = '''
:root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --coral:#ff5a5f; --sage:#7fae9b; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
* { box-sizing:border-box; }
body { margin:0; color:var(--ink); background:linear-gradient(90deg,#dbe4e9 1px,transparent 1px) 0 0/72px 72px,linear-gradient(#dbe4e9 1px,transparent 1px) 0 0/72px 72px,var(--paper); font-family:var(--body); -webkit-font-smoothing:antialiased; }
a { color:inherit; }
.top { display:flex; align-items:center; justify-content:space-between; gap:18px; max-width:1360px; margin:0 auto; padding:18px 28px; border-bottom:1px solid var(--line); background:color-mix(in srgb,var(--paper) 92%,transparent); backdrop-filter:blur(8px); flex-wrap:wrap; }
.brand { font-family:var(--display); font-weight:800; font-size:30px; letter-spacing:-.055em; line-height:1; text-decoration:none; }
.brand span { color:var(--cobalt); font-weight:500; }
.domain-nav { display:flex; flex-wrap:wrap; gap:12px; font-family:var(--mono); font-size:9px; letter-spacing:.08em; text-transform:uppercase; }
.domain-nav a { text-decoration:none; padding-bottom:2px; border-bottom:1px solid transparent; }
.domain-nav a:hover { border-color:var(--ink); }
.wrap { max-width:1360px; margin:0 auto; padding:42px 28px 64px; }
.eyebrow { margin:0 0 10px; font-family:var(--mono); font-size:10px; letter-spacing:.16em; text-transform:uppercase; color:var(--cobalt); }
h1 { margin:0; font-family:var(--display); font-size:clamp(40px,5vw,72px); line-height:.95; letter-spacing:-.05em; font-weight:800; }
h1 em { font-style:normal; color:var(--cobalt); background:linear-gradient(transparent 66%,var(--sulfur) 0); padding:0 .03em; }
.lede { max-width:74ch; margin:18px 0 0; font-size:17px; line-height:1.6; color:var(--muted); }
.stats { display:flex; flex-wrap:wrap; gap:26px; margin:28px 0 0; padding:14px 0 0; border-top:1px solid var(--line); }
.stats dt { font-family:var(--display); font-size:30px; font-weight:800; line-height:1; letter-spacing:-.04em; }
.stats dd { margin:5px 0 0; font-family:var(--mono); font-size:9px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
.group { margin-top:34px; }
.group-head { display:flex; align-items:baseline; gap:10px; padding-bottom:9px; border-bottom:1px solid var(--line); }
.group-head h2 { margin:0; font-family:var(--display); font-size:28px; letter-spacing:-.03em; }
.group-head span { font-family:var(--mono); font-size:9px; color:var(--muted); }
table { width:100%; margin-top:12px; border-collapse:collapse; font-size:11px; background:var(--paper-2); }
th, td { padding:8px 9px; border:1px solid var(--line); text-align:left; vertical-align:top; }
th { font-family:var(--mono); font-size:8px; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); }
td code { font-family:var(--mono); font-size:10px; }
.note { margin-top:18px; padding:11px 13px; border:1px dashed var(--line); font-family:var(--mono); font-size:9px; line-height:1.6; color:var(--muted); }
.links { display:flex; flex-wrap:wrap; gap:10px; margin-top:24px; }
.links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
footer { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); flex-wrap:wrap; }
@media (max-width:760px) { .top{align-items:flex-start;flex-direction:column}.wrap{padding:30px 18px 48px}footer{flex-direction:column} }
'''


def page(title: str, canonical: str, eyebrow: str, heading: str, lede: str,
         stats, body: str, active: str) -> str:
    stat_html = ''.join(
        f'<div><dt>{escape(str(value))}</dt><dd>{escape(str(label))}</dd></div>'
        for value, label in stats
    )
    return f'''<!doctype html>
<html lang="ru">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="theme-color" content="#eef2f4" />
<meta name="description" content="chem/lab · {escape(title)}" />
<link rel="canonical" href="{escape(canonical)}" />
<title>{escape(title)} — chem/lab</title>
<style>{CSS}</style>
</head>
<body>
<header class="top">
  <a class="brand" href="../">chem<span>/lab</span></a>
  {NAV}
</header>
<main class="wrap">
  <section>
    <p class="eyebrow">{escape(eyebrow)}</p>
    <h1>{heading}</h1>
    <p class="lede">{lede}</p>
    <dl class="stats">{stat_html}</dl>
  </section>
  {body}
  <div class="links">
    <a href="../proteins/">Белки →</a>
    <a href="../catalog/">3D-каталог →</a>
    <a href="../">chem/lab</a>
  </div>
</main>
<footer><div><strong>chem/lab</strong> · {escape(active)}</div>
<nav><a href="../">chem/lab</a><a href="../proteins/">белки</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav></footer>
</body>
</html>'''


def render_peptides() -> str:
    sequences = ('MKWVTF', 'ACDEFGHIK', 'GGG')
    rows = []
    for sequence in sequences:
        built = peptides.build(sequence)
        rows.append(
            f'<tr><td><code>{escape(sequence)}</code></td><td>{built["length"]}</td>'
            f'<td>{escape(built["formula"])}</td><td>{built["charge_ph7"]:+d}</td>'
            f'<td>{built["water_losses"]}</td></tr>'
        )
    detail = peptides.build('MKWVTF')
    residue_rows = ''.join(
        f'<tr><td>{residue["index"] + 1}</td><td><code>{escape(residue["code"])}</code></td>'
        f'<td>{escape(residue["three"])}</td><td>{escape(residue["name_ru"])}</td>'
        f'<td>{escape(residue["formula"])}</td><td>{residue["charge_ph7"]:+d}</td></tr>'
        for residue in detail['residues']
    )
    body = f'''<section class="group"><div class="group-head"><h2>Пептидные последовательности</h2><span>residue graph</span></div>
<table><thead><tr><th>Последовательность</th><th>Длина</th><th>Формула</th><th>Заряд pH 7</th><th>Потери H₂O</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
</section>
<section class="group"><div class="group-head"><h2>MKWVTF по остаткам</h2><span>N → C</span></div>
<table><thead><tr><th>#</th><th>Код</th><th>Триплет</th><th>Остаток</th><th>Формула</th><th>Заряд</th></tr></thead><tbody>{residue_rows}</tbody></table>
<p class="note">Пептид — граф остатков, а не рукописный атомный граф: каждая пептидная связь теряет одну воду. Полный атомный уровень появится вместе со структурным слоем.</p>
</section>'''
    return page(
        'Пептиды: остатки и формула', 'https://chemlab.korgoo.kg/peptides/',
        'BIOLOGY / PEPTIDES', 'Пептиды из <em>последовательности</em>.',
        'Остатки, формулы, заряд при pH 7 и потери воды на пептидные связи.',
        [(len(sequences), 'последовательностей'), (detail['length'], 'остатков в примере'),
         (f"{detail['charge_ph7']:+d}", 'заряд MKWVTF')],
        body, 'пептиды',
    )


def render_biopolymers() -> str:
    entries = biopolymers.load()
    rows = biopolymers.report(entries)
    table_parts = []
    for row in rows:
        gc = '—' if row['gc_content'] is None else f"{row['gc_content'] * 100:.1f}%"
        table_parts.append(
            f'<tr><td><b>{escape(row["id"])}</b></td><td>{escape(row["type"])}</td>'
            f'<td>{row["length"]}</td><td>{gc}</td>'
            f'<td>{escape(row["translation"][:24])}</td>'
            f'<td>{row["loops"]["pair_count"]}</td><td>{len(row["loops"]["loops"])}</td>'
            f'<td>{"да" if row["loops"]["pseudoknot"] else "нет"}</td></tr>'
        )
    table = ''.join(table_parts)
    hairpin = next((row for row in rows if row['id'] == 'dna_hairpin'), rows[0])
    dots = ['.'] * hairpin['length']
    for left, right in hairpin['loops']['pairs']:
        dots[left] = '('
        dots[right] = ')'
    dot_bracket = ''.join(dots)
    body = f'''<section class="group"><div class="group-head"><h2>Биополимеры</h2><span>DNA / RNA / protein</span></div>
<table><thead><tr><th>id</th><th>Тип</th><th>Длина</th><th>GC</th><th>Трансляция</th><th>Пары</th><th>Петли</th><th>Псевдоузел</th></tr></thead><tbody>{table}</tbody></table>
</section>
<section class="group"><div class="group-head"><h2>Шпилька dna_hairpin</h2><span>dot-bracket</span></div>
<table><tbody><tr><th>sequence</th><td><code>{escape(hairpin["syntax"])}</code></td></tr>
<tr><th>dot-bracket</th><td><code>{escape(dot_bracket)}</code></td></tr>
<tr><th>пары</th><td><code>{escape(str(hairpin["loops"]["pairs"]))}</code></td></tr>
<tr><th>петли</th><td>{len(hairpin["loops"]["loops"])} · {escape(", ".join(loop["type"] for loop in hairpin["loops"]["loops"]))}</td></tr></tbody></table>
<p class="note">Пары заданы явно; `loops.py` классифицирует hairpin/internal/bulge/multiloop/exterior и отмечает pseudoknot при пересечении.</p>
</section>'''
    return page(
        'Биополимеры: пары и петли', 'https://chemlab.korgoo.kg/biopolymers/',
        'BIOLOGY / DNA / RNA', 'Биополимеры и <em>петли</em>.',
        'Последовательности, GC-состав, трансляция, явные пары и вторичная структура.',
        [(len(rows), 'записей'), (sum(row['loops']['pair_count'] for row in rows), 'пар'),
         (sum(len(row['loops']['loops']) for row in rows), 'петель')],
        body, 'биополимеры',
    )


def render_polysaccharides() -> str:
    entries = polysaccharides.load()
    rows = polysaccharides.report(entries)
    table = ''.join(
        f'<tr><td><b>{escape(row["id"])}</b></td><td>{escape(row["formula"])}</td>'
        f'<td>{row["count"]}</td><td>{escape(row["linkage"])}</td>'
        f'<td><code>{escape(row["graph_formula"])}</code></td>'
        f'<td>{row["graph_atoms"]}</td><td>{row["graph_bonds"]}</td></tr>'
        for row in rows
    )
    body = f'''<section class="group"><div class="group-head"><h2>Полисахариды</h2><span>repeat unit → graph</span></div>
<table><thead><tr><th>Полимер</th><th>Формула</th><th>DP</th><th>Связь</th><th>Граф (3 остатка)</th><th>Атомы</th><th>Связи</th></tr></thead><tbody>{table}</tbody></table>
<p class="note">Графы строятся `sugars.polymer()`: pyranose/furanose, стереохимия заместителей, α/β-1,4 и α-1,6 ветки. DP в YAML — иллюстративный.</p>
</section>'''
    return page(
        'Полисахариды: графы остатков', 'https://chemlab.korgoo.kg/polysaccharides/',
        'BIOLOGY / CARBOHYDRATES', 'Полисахариды как <em>графы</em>.',
        'Амилоза, целлюлоза, гликоген и хитин: остаток, связь и небольшой атомный граф.',
        [(len(rows), 'полимеров'), (len(polysaccharides.UNIT_FORMULAS), 'остатков'), (3, 'остатка в графе')],
        body, 'полисахариды',
    )


def render_geometry() -> str:
    by_id = {entry['id']: entry for entry in molecules.load_all()}
    rows = []
    resolved = []
    for record in geometry.load():
        entry = by_id.get(record['molecule'])
        if entry is None:
            continue
        try:
            resolved.append(geometry.resolve(record, parse(entry['syntax'])))
        except ValueError as error:
            rows.append(f'<tr><td>{escape(record["id"])}</td><td colspan="4">{escape(str(error))}</td></tr>')
    for record in resolved:
        for center in record['centers']:
            peers = ', '.join(peer['name'] for peer in center['peers'])
            angles = ', '.join(
                f'{item["between"][0]}–{item["between"][1]} {item["degrees"]:.1f}°'
                for item in center['angles'][:4]
            )
            shape = center['context'].get('shape') or '—'
            rows.append(
                f'<tr><td><b>{escape(record["molecule"])}</b></td>'
                f'<td>{escape(str(center["element"]))} #{center["atom"]}</td>'
                f'<td>{escape(str(shape))}</td><td>{escape(peers)}</td><td>{escape(angles)}</td></tr>'
            )
    body = f'''<section class="group"><div class="group-head"><h2>Атом-центричная геометрия</h2><span>VSEPR / bond lengths</span></div>
<table><thead><tr><th>Молекула</th><th>Центр</th><th>Форма</th><th>Соседи</th><th>Углы</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<p class="note">`geometry.yml` задаёт центр, соседей, длины связей и углы; `geometry.resolve()` сверяет их с фактическим графом молекулы. Эти же данные использует 3D-layout.</p>
</section>'''
    return page(
        'Геометрия: углы и длины связей', 'https://chemlab.korgoo.kg/geometry/',
        'BIOLOGY / GEOMETRY', 'Геометрия <em>молекул</em>.',
        'Центр, соседи, длины связей и углы VSEPR — проверенные по графу молекулы.',
        [(len(resolved), 'записей'), (sum(len(record['centers']) for record in resolved), 'центров'),
         (sum(len(center['angles']) for record in resolved for center in record['centers']), 'углов')],
        body, 'геометрия',
    )


def render_all() -> dict[str, str]:
    return {
        'peptides': render_peptides(),
        'biopolymers': render_biopolymers(),
        'polysaccharides': render_polysaccharides(),
        'geometry': render_geometry(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=None)
    args = parser.parse_args()
    for name, html in render_all().items():
        target = args.out / name / 'index.html' if args.out else PAGES[name]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding='utf-8')
        print(target)


if __name__ == '__main__':
    main()
