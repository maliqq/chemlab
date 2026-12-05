"""Render the fundamental-constants and equations page.

    python3 core/constants_page.py
"""

from __future__ import annotations

import argparse
from html import escape
from pathlib import Path

try:
    from . import constants
except ImportError:
    import constants

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'constants-dist' / 'index.html'


def _number(value: float) -> str:
    if value == 0:
        return '0'
    if abs(value) >= 1e5 or abs(value) < 1e-3:
        return f'{value:.6e}'
    text = f'{value:.9g}'
    return text


def _base_card(entry: dict) -> str:
    flag = 'точно' if entry.get('exact') else 'CODATA/Planck'
    return (
        '<article class="constant">'
        f'<div class="constant-symbol">{escape(entry["symbol"])}</div>'
        '<div>'
        f'<h3>{escape(entry["name_ru"])}</h3>'
        f'<p>{escape(entry["name"])} · {flag}</p>'
        f'<strong>{_number(float(entry["value"]))} <span>{escape(entry["unit"])}</span></strong>'
        '</div>'
        '</article>'
    )


def _derived_card(item: tuple, computed: dict) -> str:
    key, name, symbol, unit = item
    return (
        '<article class="constant derived">'
        f'<div class="constant-symbol">{escape(symbol)}</div>'
        '<div>'
        f'<h3>{escape(name)}</h3>'
        f'<p>вычислено из базовых констант</p>'
        f'<strong>{_number(computed[key])} <span>{escape(unit)}</span></strong>'
        '</div>'
        '</article>'
    )


def render(entries: list[dict] | None = None) -> str:
    entries = entries if entries is not None else constants.load()
    errors = constants.validate(entries)
    if errors:
        raise ValueError('invalid constants:\n' + '\n'.join(errors))
    payload = constants.report(entries)
    computed = payload['derived']
    by_id = {entry['id']: entry for entry in payload['constants']}
    groups = [
        ('Электромагнетизм и кванты', ['c', 'hbar', 'e', 'epsilon0', 'alpha']),
        ('Гравитация и космология', ['G', 'h0_km_s_mpc', 'omega_m', 'omega_lambda', 'omega_r', 'omega_k', 't_cmb_k']),
        ('Сильное взаимодействие', ['alpha_s_mz', 'm_z_gev', 'lambda_qcd_mev']),
    ]
    cards = ''.join(
        '<section class="group"><div class="group-head">'
        f'<h2>{escape(title)}</h2><span>{len(ids)}</span></div>'
        '<div class="grid">'
        + ''.join(_base_card(by_id[key]) for key in ids)
        + '</div></section>'
        for title, ids in groups
    )
    derived = ''.join(_derived_card(item, computed) for item in payload['meta'])
    return (
        HTML_TEMPLATE
        .replace('%%CARDS%%', cards)
        .replace('%%DERIVED%%', derived)
        .replace('%%INV_ALPHA%%', f'{computed["inverse_alpha"]:.12f}')
        .replace('%%COEFF%%', f'{computed["eight_pi_g_over_c4"]:.6e}')
        .replace('%%RHO_C%%', f'{computed["rho_c"]:.6e}')
        .replace('%%LAMBDA%%', f'{computed["lambda_si"]:.6e}')
        .replace('%%AGE%%', f'{computed["age_gyr"]:.3f}')
        .replace('%%PLANCK_L%%', f'{computed["planck_length_m"]:.6e}')
        .replace('%%PLANCK_T%%', f'{computed["planck_time_s"]:.6e}')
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
    <meta name="description" content="chem/lab · фундаментальные константы: α = 1/137, c², G, 8πG/c⁴, Λ, H₀ и критическая плотность." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/constants/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Константы и уравнения — chem/lab</title>
    <style>
      :root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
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
      .equations { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:10px; margin-top:30px; }
      .equation { padding:15px 17px; border:1px solid var(--line); border-top:3px solid var(--cobalt); border-radius:3px; background:var(--paper-2); }
      .equation h2 { margin:0 0 8px; font-family:var(--mono); font-size:9px; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
      .equation p { margin:0; font-size:16px; line-height:1.8; }
      .equation em { color:var(--cobalt); font-style:normal; }
      .group { margin-top:34px; }
      .group-head { display:flex; align-items:baseline; gap:10px; padding-bottom:9px; border-bottom:1px solid var(--line); }
      .group-head h2 { margin:0; font-family:var(--display); font-size:28px; letter-spacing:-.03em; }
      .group-head span { font-family:var(--mono); font-size:9px; color:var(--muted); }
      .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:9px; margin-top:12px; }
      .constant { display:flex; gap:12px; padding:12px 13px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .constant.derived { border-left:3px solid var(--sulfur); }
      .constant-symbol { flex:0 0 48px; font-family:var(--display); font-size:28px; font-weight:800; line-height:1; color:var(--cobalt); }
      .constant h3 { margin:0; font-size:14px; line-height:1.15; }
      .constant p { margin:4px 0 6px; font-family:var(--mono); font-size:8px; color:var(--muted); }
      .constant strong { font-family:var(--mono); font-size:11px; font-weight:500; }
      .constant strong span { color:var(--muted); font-size:8px; }
      .alpha-callout { display:flex; flex-wrap:wrap; align-items:baseline; gap:12px; margin-top:30px; padding:18px 22px; border:1px solid color-mix(in srgb,var(--cobalt) 35%,var(--line)); border-radius:4px; background:color-mix(in srgb,var(--cobalt) 6%,var(--paper-2)); }
      .alpha-callout strong { font-family:var(--display); font-size:44px; line-height:1; letter-spacing:-.04em; color:var(--cobalt); }
      .alpha-callout span { font-family:var(--mono); font-size:10px; color:var(--muted); }
      .planck { display:grid; grid-template-columns:minmax(0,1fr) minmax(300px,.9fr); gap:18px; margin-top:26px; padding:18px 20px; border:1px solid color-mix(in srgb,#d9a441 45%,var(--line)); border-radius:4px; background:color-mix(in srgb,#d9a441 7%,var(--paper-2)); }
      .planck h2 { margin:0; font-family:var(--display); font-size:29px; letter-spacing:-.03em; }
      .planck p:not(.eyebrow) { margin:9px 0 0; font-size:12px; line-height:1.5; color:var(--muted); }
      .planck dl { display:grid; gap:8px; margin:0; }
      .planck dl div { padding:8px 10px; border:1px solid var(--line); background:var(--paper-2); }
      .planck dt { font-family:var(--mono); font-size:8px; letter-spacing:.07em; text-transform:uppercase; color:var(--muted); }
      .planck dd { margin:4px 0 0; font-family:var(--mono); font-size:11px; overflow-wrap:anywhere; }
      .dimensions { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:9px; margin-top:12px; }
      .dimension-card { padding:14px; border:1px solid var(--line); border-top:3px solid var(--cobalt); border-radius:3px; background:var(--paper-2); }
      .dimension-card h3 { margin:0 0 9px; font-family:var(--display); font-size:21px; letter-spacing:-.02em; }
      .dimension-card ul { margin:0; padding:0; list-style:none; }
      .dimension-card li { padding:3px 0; border-bottom:1px dotted var(--line); font-size:11px; color:var(--muted); }
      .dimension-card code { font-family:var(--mono); font-size:10px; color:var(--ink); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:24px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .planck{grid-template-columns:1fr}.dimensions{grid-template-columns:1fr} }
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
        <p class="eyebrow">FUNDAMENTAL CONSTANTS / CODATA + PLANCK</p>
        <h1>Константы и <em>уравнения</em>.</h1>
        <p class="lede">От тонкой структуры α = 1/137 до кривизны, тёмной энергии и критической плотности. Базовые значения — CODATA 2018 и Planck 2018; производные комбинации считаются из них при сборке.</p>
      </section>

      <div class="alpha-callout">
        <strong>α = 1/137.036</strong>
        <span>1/α = %%INV_ALPHA%%</span>
        <span>α = e² / (4πε₀ħc)</span>
        <span>бегущая константа: α(M_Z) ≈ 1/127.95</span>
      </div>

      <section class="planck">
        <div>
          <p class="eyebrow">PLANCK SCALE / SPACE + TIME</p>
          <h2>Планковские длина и время</h2>
          <p>Масштаб, на котором гравитация и квантовая теория должны встретиться. Это не «пиксель пространства-времени», а порядок величины, где классическое описание перестаёт быть достаточным.</p>
        </div>
        <dl>
          <div><dt>Планковская длина</dt><dd>l<sub>P</sub> = √(ħG/c³) = %%PLANCK_L%% м</dd></div>
          <div><dt>Планковское время</dt><dd>t<sub>P</sub> = l<sub>P</sub>/c = %%PLANCK_T%% с</dd></div>
        </dl>
      </section>

      <section class="group">
        <div class="group-head"><h2>Размерности</h2><span>[L M T I Θ N J]</span></div>
        <div class="dimensions">
          <article class="dimension-card">
            <h3>Базовые</h3>
            <ul>
              <li><code>[L]</code> длина</li>
              <li><code>[M]</code> масса</li>
              <li><code>[T]</code> время</li>
              <li><code>[I]</code> сила тока</li>
              <li><code>[Θ]</code> температура</li>
              <li><code>[N]</code> количество вещества</li>
              <li><code>[J]</code> сила света</li>
            </ul>
          </article>
          <article class="dimension-card">
            <h3>Производные</h3>
            <ul>
              <li>скорость <code>L T⁻¹</code></li>
              <li>ускорение <code>L T⁻²</code></li>
              <li>сила <code>M L T⁻²</code></li>
              <li>энергия <code>M L² T⁻²</code></li>
              <li>заряд <code>I T</code></li>
              <li>потенциал <code>M L² T⁻³ I⁻¹</code></li>
            </ul>
          </article>
          <article class="dimension-card">
            <h3>Постоянные</h3>
            <ul>
              <li><code>c</code> — <code>L T⁻¹</code></li>
              <li><code>G</code> — <code>M⁻¹ L³ T⁻²</code></li>
              <li><code>ħ</code> — <code>M L² T⁻¹</code></li>
              <li><code>e</code> — <code>I T</code></li>
              <li><code>α</code> — <code>1</code> (безразмерная)</li>
              <li><code>Λ</code> — <code>L⁻²</code></li>
              <li><code>8πG/c⁴</code> — <code>M⁻¹ L⁻¹ T²</code></li>
            </ul>
          </article>
        </div>
        <p class="note">Обе части физического уравнения имеют одну размерность; аргументы экспонент, синусов и логарифмов безразмерны. В планковских единицах c = G = ħ = 1, поэтому длина, время и масса выражаются друг через друга.</p>
      </section>

      <section class="equations">
        <article class="equation"><h2>Эйнштейн</h2><p>G<sub>μν</sub> + <em>Λ</em>g<sub>μν</sub> = (<em>8πG/c⁴</em>) T<sub>μν</sub></p></article>
        <article class="equation"><h2>Фридман</h2><p>H² = 8πGρ/3 + <em>Λc²/3</em> − kc²/a²</p></article>
        <article class="equation"><h2>Тонкая структура</h2><p><em>α</em> = k<sub>e</sub>e²/ħc ≈ 1/137.036</p></article>
        <article class="equation"><h2>Критическая плотность</h2><p>ρ<sub>c</sub> = 3H₀² / <em>8πG</em> = %%RHO_C%% кг/м³</p></article>
        <article class="equation"><h2>Космологическая постоянная</h2><p><em>Λ</em> = 3Ω<sub>Λ</sub>H₀²/c² = %%LAMBDA%% м⁻²</p></article>
        <article class="equation"><h2>Возраст ΛCDM</h2><p>t₀ = %%AGE%% млрд лет</p></article>
      </section>

      %%CARDS%%

      <section class="group">
        <div class="group-head"><h2>Производные комбинации</h2><span>16</span></div>
        <div class="grid">%%DERIVED%%</div>
      </section>

      <div class="links">
        <a href="../qcd/">КХД и сильная связь →</a>
        <a href="../cosmology/">Космология ΛCDM →</a>
        <a href="../particles/">Каталог частиц →</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · константы</div>
      <nav><a href="../">chem/lab</a><a href="../qcd/">КХД</a><a href="../cosmology/">космология</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
