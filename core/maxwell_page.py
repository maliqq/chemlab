"""Render the Maxwell-equations explainer page.

    python3 core/maxwell_page.py
"""

from __future__ import annotations

import argparse
import math
from html import escape
from pathlib import Path

try:
    from . import constants
except ImportError:
    import constants

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'maxwell-dist' / 'index.html'


def _wave() -> str:
    width, height = 760, 300
    axis = 150
    points_e = []
    points_b = []
    for index in range(181):
        x = 40 + index * 680 / 180
        phase = index / 180 * 4 * math.pi
        points_e.append(f'{x:.1f},{axis - 70 * math.sin(phase):.1f}')
        points_b.append(f'{x:.1f},{axis + 70 * math.sin(phase):.1f}')
    return (
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        'aria-label="Электромагнитная волна: E и B перпендикулярны">'
        f'<line x1="40" y1="{axis}" x2="720" y2="{axis}" stroke="#c6d0d8"/>'
        f'<polyline points="{" ".join(points_e)}" fill="none" stroke="#ff5a5f" stroke-width="2.5"/>'
        f'<polyline points="{" ".join(points_b)}" fill="none" stroke="#1f4fff" stroke-width="2.5"/>'
        f'<text x="40" y="58" fill="#ff5a5f" font-family="monospace" font-size="12">E</text>'
        f'<text x="40" y="272" fill="#1f4fff" font-family="monospace" font-size="12">B</text>'
        f'<text x="720" y="{axis - 8}" text-anchor="end" fill="#5c6b7a" font-family="monospace" font-size="10">c →</text>'
        '</svg>'
    )


def render() -> str:
    values = constants.index()
    c = constants.value(values, 'c')
    eps = constants.value(values, 'epsilon0')
    mu = constants.value(values, 'mu_0')
    computed_c = 1 / math.sqrt(mu * eps)
    return (
        HTML_TEMPLATE
        .replace('%%C%%', f'{c:.0f}')
        .replace('%%COMPUTED_C%%', f'{computed_c:.2f}')
        .replace('%%EPS%%', f'{eps:.6e}')
        .replace('%%MU%%', f'{mu:.6e}')
        .replace('%%WAVE%%', _wave())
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
    <meta name="description" content="chem/lab · уравнения Максвелла, электромагнитная волна и скорость света." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/maxwell/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Уравнения Максвелла — chem/lab</title>
    <style>
      :root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --coral:#ff5a5f; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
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
      .equations { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:10px; margin-top:12px; }
      .equation { padding:15px 17px; border:1px solid var(--line); border-top:3px solid var(--cobalt); border-radius:3px; background:var(--paper-2); }
      .equation h2 { margin:0 0 8px; font-family:var(--mono); font-size:9px; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); }
      .equation p { margin:0; font-size:16px; line-height:1.8; }
      .equation code { font-family:var(--mono); font-size:14px; }
      .wave { margin-top:12px; padding:12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .wave svg { display:block; width:100%; height:auto; }
      .wave p { margin:8px 0 0; font-size:12px; line-height:1.5; color:var(--muted); }
      .apps { display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:10px; margin-top:12px; }
      .app { padding:14px; border:1px solid var(--line); border-top:3px solid var(--coral); border-radius:3px; background:var(--paper-2); }
      .app h3 { margin:0 0 7px; font-family:var(--display); font-size:20px; letter-spacing:-.02em; }
      .app code { display:block; margin-bottom:8px; font-family:var(--mono); font-size:13px; }
      .app p { margin:6px 0; font-size:11px; line-height:1.5; color:var(--muted); }
      .app label { display:block; margin-top:7px; font-family:var(--mono); font-size:8px; letter-spacing:.05em; text-transform:uppercase; color:var(--muted); }
      .app output { float:right; color:var(--ink); text-transform:none; letter-spacing:0; }
      .app input, .app select { width:100%; margin-top:4px; padding:5px 6px; border:1px solid var(--line); border-radius:2px; background:var(--paper); color:var(--ink); font-family:var(--mono); font-size:10px; }
      .note { margin-top:22px; padding:11px 13px; border:1px dashed var(--line); font-family:var(--mono); font-size:9px; line-height:1.6; color:var(--muted); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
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
        <p class="eyebrow">ELECTROMAGNETISM / MAXWELL</p>
        <h1>Уравнения <em>Максвелла</em>.</h1>
        <p class="lede">Четыре уравнения связывают электрическое и магнитное поля, заряды и токи. Их волновое решение — свет; скорость волны следует из электрической и магнитной постоянных.</p>
        <dl class="stats">
          <div><dt>4</dt><dd>уравнения</dd></div>
          <div><dt>2</dt><dd>поля</dd></div>
          <div><dt>%%COMPUTED_C%%</dt><dd>м/с из μ₀, ε₀</dd></div>
          <div><dt>%%C%%</dt><dd>м/с принято</dd></div>
        </dl>
      </section>

      <section class="group">
        <div class="group-head"><h2>Дифференциальная форма</h2><span>SI</span></div>
        <div class="equations">
          <article class="equation"><h2>Гаусс</h2><code>∇·E = ρ/ε₀</code></article>
          <article class="equation"><h2>Нет магнитных зарядов</h2><code>∇·B = 0</code></article>
          <article class="equation"><h2>Фарадей</h2><code>∇×E = −∂B/∂t</code></article>
          <article class="equation"><h2>Ампер — Максвелл</h2><code>∇×B = μ₀J + μ₀ε₀ ∂E/∂t</code></article>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Волна</h2><span>E ⊥ B ⊥ c</span></div>
        <div class="wave">%%WAVE%%<p>В вакууме E и B колеблются в фазе, перпендикулярны друг другу и направлению распространения. Скорость: c = 1/√(μ₀ε₀) = %%COMPUTED_C%% м/с (принятое c = %%C%% м/с).</p></div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Постоянные</h2><span>CODATA</span></div>
        <div class="equations">
          <article class="equation"><h2>Электрическая</h2><code>ε₀ = %%EPS%% Ф/м</code></article>
          <article class="equation"><h2>Магнитная</h2><code>μ₀ = %%MU%% Н/А²</code></article>
          <article class="equation"><h2>Скорость света</h2><code>c = 1/√(μ₀ε₀)</code></article>
        </div>
      </section>

      <section class="group">
        <div class="group-head"><h2>Приложения</h2><span>сила · индукция · RLC · оптика</span></div>
        <div class="apps">
          <article class="app"><h3>Лоренц</h3><code>F = q(E + v × B)</code>
            <p>Заряд в скрещённых полях: электрическая сила и магнитная составляющая перпендикулярны скорости.</p>
          </article>
          <article class="app"><h3>Фарадей</h3><code>ε = −N ΔΦ/Δt</code>
            <p>Изменение магнитного потока индуцирует ЭДС; моторный вариант: ε = Bℓv.</p>
          </article>
          <article class="app"><h3>RLC-контур</h3>
            <label>R, Ом <input id="rlc-r" type="number" value="10" min="0" step="1" /></label>
            <label>L, Гн <input id="rlc-l" type="number" value="0.1" min="0.001" step="0.01" /></label>
            <label>C, мкФ <input id="rlc-c" type="number" value="100" min="1" step="1" /></label>
            <label>f, Гц <input id="rlc-f" type="number" value="50" min="1" step="1" /></label>
            <p>Z = <output id="rlc-z">—</output> · I = <output id="rlc-i">—</output> · f₀ = <output id="rlc-f0">—</output></p>
          </article>
          <article class="app"><h3>Снелл и Малюс</h3>
            <label>n₁ <input id="opt-n1" type="number" value="1" min="0.01" step="0.01" /></label>
            <label>n₂ <input id="opt-n2" type="number" value="1.5" min="0.01" step="0.01" /></label>
            <label>θ₁, ° <input id="opt-a" type="number" value="30" min="0" max="89" step="1" /></label>
            <p>θ₂ = <output id="opt-a2">—</output> · Брюстер = <output id="opt-brew">—</output> · I/I₀ = <output id="opt-malus">—</output></p>
          </article>
        </div>
      </section>

      <p class="note">Педагогическая схема: уравнения приведены в вакууме/СИ без тензорной записи и калибровочных тонкостей. В среде ε и μ заменяются на материальные параметры.</p>
      <div class="links">
        <a href="../constants/">Константы →</a>
        <a href="../qcd/">КХД →</a>
        <a href="../proton-channels/">Протонные каналы →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · Максвелл</div>
      <nav><a href="../">chem/lab</a><a href="../constants/">константы</a><a href="../particles/">частицы</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
    <script>
      const $ = (id) => document.getElementById(id);
      const updateRlc = () => {
        const r = Math.max(0, Number($('rlc-r').value));
        const l = Math.max(1e-6, Number($('rlc-l').value));
        const c = Math.max(1e-12, Number($('rlc-c').value) * 1e-6);
        const f = Math.max(1e-6, Number($('rlc-f').value));
        const omega = 2 * Math.PI * f;
        const x = omega * l - 1 / (omega * c);
        const z = Math.hypot(r, x);
        $('rlc-z').textContent = z.toFixed(2) + ' Ом';
        $('rlc-i').textContent = (10 / z).toFixed(3) + ' А';
        $('rlc-f0').textContent = (1 / (2 * Math.PI * Math.sqrt(l * c))).toFixed(1) + ' Гц';
      };
      const updateOptics = () => {
        const n1 = Math.max(0.01, Number($('opt-n1').value));
        const n2 = Math.max(0.01, Number($('opt-n2').value));
        const angle = Number($('opt-a').value) * Math.PI / 180;
        const ratio = n1 * Math.sin(angle) / n2;
        $('opt-a2').textContent = ratio <= 1 ? (Math.asin(ratio) * 180 / Math.PI).toFixed(2) + '°' : 'полное отражение';
        $('opt-brew').textContent = (Math.atan(n2 / n1) * 180 / Math.PI).toFixed(2) + '°';
        const malus = Math.cos(angle) ** 2;
        $('opt-malus').textContent = malus < 0.001 ? '<0.001' : malus.toFixed(3);
      };
      ['rlc-r', 'rlc-l', 'rlc-c', 'rlc-f'].forEach((id) => $(id).addEventListener('input', updateRlc));
      ['opt-n1', 'opt-n2', 'opt-a'].forEach((id) => $(id).addEventListener('input', updateOptics));
      updateRlc();
      updateOptics();
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
