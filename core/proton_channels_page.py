"""Render the MVP proton-channel page.

    python3 core/proton_channels_page.py
"""

from __future__ import annotations

import argparse
import json
from html import escape
from pathlib import Path

try:
    from . import proton_channels
except ImportError:
    import proton_channels

ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / 'proton-channels-dist' / 'index.html'


def render(entries: list[dict] | None = None) -> str:
    entries = entries if entries is not None else proton_channels.load()
    errors = proton_channels.validate(entries)
    if errors:
        raise ValueError('invalid proton channels:\n' + '\n'.join(errors))
    channel = entries[0]
    rows = [proton_channels.report(entry) for entry in entries]
    options = ''.join(
        f'<option value="{index}">{escape(entry["name_ru"])}</option>'
        for index, entry in enumerate(entries)
    )
    return (
        HTML_TEMPLATE
        .replace('%%CHANNELS%%', json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
        .replace('%%OPTIONS%%', options)
        .replace('%%NAME%%', escape(channel['name_ru']))
        .replace('%%FAMILY%%', escape(channel['family']))
        .replace('%%SELECTIVITY%%', escape(channel['selectivity']))
        .replace('%%GATING%%', escape(channel['gating']))
        .replace('%%PORE%%', f"{channel['pore_radius_a']:.1f}")
        .replace('%%BARRIER%%', f"{channel['barrier_mev']:.0f}")
        .replace('%%CONDUCTANCE%%', f"{channel['conductance_ps']:.2f}")
        .replace('%%NOTE%%', escape(channel.get('note', '')))
        .replace('%%VOLTAGE%%', f"{channel['voltage_mv']:.0f}")
        .replace('%%PH_IN%%', f"{channel['ph_in']:.1f}")
        .replace('%%PH_OUT%%', f"{channel['ph_out']:.1f}")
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
    <meta name="description" content="chem/lab · MVP протонного канала: мембрана, Hv1, Grotthuss-перенос и движущая сила протонов." />
    <link rel="canonical" href="https://chemlab.korgoo.kg/proton-channels/" />
    <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%230f1c2e'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%231f4fff'/%3E%3C/svg%3E" />
    <title>Протонные каналы — chem/lab</title>
    <style>
      :root { --paper:#eef2f4; --paper-2:#f7f9fa; --ink:#0f1c2e; --muted:#5c6b7a; --line:#c6d0d8; --cobalt:#1f4fff; --sulfur:#ffd23f; --coral:#ff5a5f; --sage:#7fae9b; --display:'Avenir Next Condensed','Arial Narrow','Helvetica Neue',sans-serif; --body:'Avenir Next','Segoe UI','Helvetica Neue',sans-serif; --mono:'SFMono-Regular','Roboto Mono',Consolas,monospace; }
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
      .layout { display:grid; grid-template-columns:minmax(0,1.45fr) minmax(300px,.75fr); gap:16px; margin-top:30px; align-items:start; }
      .scene { padding:12px; border:1px solid var(--line); border-radius:4px; background:var(--paper-2); }
      .scene svg { display:block; width:100%; height:auto; }
      .scene svg text { font-family:var(--mono); font-size:11px; fill:var(--ink); }
      .scene svg .muted { fill:var(--muted); font-size:9px; }
      .scene svg .lipid { fill:var(--sage); opacity:.7; }
      .scene svg .tail { stroke:var(--sage); stroke-width:1.3; opacity:.5; }
      .scene svg .helix { fill:#dce3ef; stroke:#9aa8b8; }
      .scene svg .water { fill:#79a6ff; opacity:.55; }
      .scene svg .proton { fill:var(--coral); stroke:var(--paper-2); stroke-width:1.5; }
      .scene svg .gate { fill:var(--ink); transition:opacity .2s; }
      .scene svg .gate.open { opacity:0; }
      .scene svg .flow-label { fill:var(--coral); font-weight:600; }
      .panel { padding:17px 18px; border:1px solid var(--line); border-radius:4px; background:var(--paper-2); }
      .panel h2 { margin:0 0 12px; font-family:var(--display); font-size:26px; letter-spacing:-.03em; }
      .control { margin-bottom:14px; }
      .control label { display:block; font-family:var(--mono); font-size:9px; letter-spacing:.07em; text-transform:uppercase; color:var(--muted); }
      .control output { float:right; color:var(--ink); }
      .control input, .control select { width:100%; margin-top:6px; accent-color:var(--cobalt); }
      .control select { padding:7px 8px; border:1px solid var(--line); border-radius:2px; background:var(--paper); color:var(--ink); font-family:var(--mono); font-size:11px; }
      .channel-label { margin:-6px 0 12px; font-family:var(--mono); font-size:10px; line-height:1.5; color:var(--muted); }
      .gate-button { width:100%; min-height:38px; margin-bottom:14px; border:1px solid var(--ink); border-radius:3px; background:var(--ink); color:var(--paper-2); font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; cursor:pointer; }
      .gate-button.closed { background:var(--paper-2); color:var(--ink); }
      .readout { display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:14px; }
      .readout div { padding:8px 9px; border:1px solid var(--line); border-radius:2px; }
      .readout dt { font-family:var(--mono); font-size:8px; letter-spacing:.07em; text-transform:uppercase; color:var(--muted); }
      .readout dd { margin:4px 0 0; font-family:var(--mono); font-size:13px; }
      .direction { margin-top:13px; padding:10px 11px; border-left:3px solid var(--coral); background:var(--paper); font-family:var(--mono); font-size:10px; color:var(--muted); }
      .direction strong { color:var(--ink); }
      .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:9px; margin-top:30px; }
      .card { padding:14px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); }
      .card dt { font-family:var(--mono); font-size:8px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      .card dd { margin:6px 0 0; font-family:var(--mono); font-size:13px; }
      .explain { display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:10px; margin-top:30px; }
      .explain article { padding:15px; border:1px solid var(--line); border-top:3px solid var(--cobalt); border-radius:3px; background:var(--paper-2); }
      .explain h3 { margin:0; font-family:var(--display); font-size:21px; letter-spacing:-.02em; }
      .explain p { margin:8px 0 0; font-size:12px; line-height:1.5; color:var(--muted); }
      .note { margin-top:22px; padding:11px 13px; border:1px dashed var(--line); font-family:var(--mono); font-size:9px; line-height:1.6; color:var(--muted); }
      .links { display:flex; flex-wrap:wrap; gap:10px; margin-top:22px; }
      .links a { padding:9px 12px; border:1px solid var(--line); border-radius:3px; background:var(--paper-2); font-family:var(--mono); font-size:9px; letter-spacing:.06em; text-transform:uppercase; text-decoration:none; }
      .links a:hover { border-color:var(--ink); }
      footer.page-foot { max-width:1360px; margin:0 auto; padding:22px 28px 40px; border-top:1px solid var(--line); display:flex; justify-content:space-between; gap:18px; font-family:var(--mono); font-size:10px; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
      footer.page-foot nav { display:flex; gap:18px; }
      footer.page-foot a { text-decoration:none; border-bottom:1px solid var(--line); }
      @media (max-width:900px) { .layout{grid-template-columns:1fr} }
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
        <p class="eyebrow">MEMBRANE / Hv1 / MVP</p>
        <h1>Протонный <em>канал</em>.</h1>
        <p class="lede">MVP-схема потенциал-зависимого протонного канала: мембрана, воротный механизм, водная цепочка и электрохимическая движущая сила. Липидная модель и внутренние машины — следующий слой.</p>
      </section>

      <div class="layout">
        <figure class="scene">
          <svg viewBox="0 0 860 560" role="img" aria-label="Схема протонного канала в мембране">
            <defs>
              <linearGradient id="membrane" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stop-color="#7fae9b" stop-opacity=".13"/>
                <stop offset="1" stop-color="#7fae9b" stop-opacity=".04"/>
              </linearGradient>
            </defs>
            <text x="30" y="42" class="muted">СНАРУЖИ · pH %%PH_OUT%%</text>
            <text x="830" y="530" text-anchor="end" class="muted">ВНУТРИ · pH %%PH_IN%%</text>
            <rect x="40" y="185" width="780" height="210" fill="url(#membrane)"/>
            <line x1="40" y1="185" x2="820" y2="185" stroke="#7fae9b" stroke-width="1" opacity=".4"/>
            <line x1="40" y1="395" x2="820" y2="395" stroke="#7fae9b" stroke-width="1" opacity=".4"/>

            <!-- schematic lipid bilayer heads and tails -->
            <g id="lipids"></g>

            <!-- channel bundle -->
            <rect class="helix" x="365" y="155" width="34" height="260" rx="17"/>
            <rect class="helix" x="410" y="140" width="34" height="280" rx="17"/>
            <rect class="helix" x="465" y="140" width="34" height="280" rx="17"/>
            <rect class="helix" x="510" y="155" width="34" height="260" rx="17"/>
            <rect x="436" y="155" width="48" height="260" rx="18" fill="#f7f9fa" stroke="#c6d0d8"/>

            <!-- water wire and proton path -->
            <path id="proton-path" d="M460,430 L460,150" fill="none" stroke="none"/>
            <g id="water-sites">
              <circle class="water" cx="460" cy="400" r="10"/>
              <circle class="water" cx="460" cy="355" r="10"/>
              <circle class="water" cx="460" cy="310" r="10"/>
              <circle class="water" cx="460" cy="265" r="10"/>
              <circle class="water" cx="460" cy="220" r="10"/>
              <circle class="water" cx="460" cy="175" r="10"/>
            </g>
            <g id="protons">
              <circle class="proton" cx="460" cy="430" r="7"/>
              <circle class="proton" cx="460" cy="430" r="7"/>
              <circle class="proton" cx="460" cy="430" r="7"/>
            </g>
            <rect id="gate" class="gate" x="430" y="382" width="60" height="9" rx="4"/>
            <text x="575" y="400" class="muted">воротный фильтр</text>
            <text x="575" y="330" class="muted">водная цепочка</text>
            <text x="575" y="230" class="muted">селективность H⁺</text>
            <text x="310" y="330" text-anchor="end" class="muted">напряжение</text>
            <text x="310" y="350" text-anchor="end">+ + +</text>
            <text id="flow-label" x="460" y="115" text-anchor="middle" class="flow-label">поток H⁺</text>
          </svg>
          <figcaption class="note">Схема, не атомная структура: липидный бислой упрощён, белок показан как пучок спиралей.</figcaption>
        </figure>

        <aside class="panel">
          <h2>Управление</h2>
          <p class="channel-label" id="channel-name">%%NAME%%</p>
          <div class="control">
            <label for="channel-select">Запись канала</label>
            <select id="channel-select">%%OPTIONS%%</select>
          </div>
          <button id="gate-toggle" class="gate-button" type="button">Канал: открыт</button>
          <div class="control">
            <label for="voltage">Мембранный потенциал <output id="voltage-out">%%VOLTAGE%% мВ</output></label>
            <input id="voltage" type="range" min="-100" max="100" step="1" value="%%VOLTAGE%%" />
          </div>
          <div class="control">
            <label for="ph-in">pH внутри <output id="ph-in-out">%%PH_IN%%</output></label>
            <input id="ph-in" type="range" min="5" max="9" step="0.1" value="%%PH_IN%%" />
          </div>
          <div class="control">
            <label for="ph-out">pH снаружи <output id="ph-out-out">%%PH_OUT%%</output></label>
            <input id="ph-out" type="range" min="5" max="9" step="0.1" value="%%PH_OUT%%" />
          </div>
          <dl class="readout">
            <div><dt>Δp, мВ</dt><dd id="pmf">—</dd></div>
            <div><dt>E_H, мВ</dt><dd id="eq">—</dd></div>
            <div><dt>энергия</dt><dd id="energy">—</dd></div>
            <div><dt>поток</dt><dd id="flux">—</dd></div>
          </dl>
          <p class="direction" id="direction"><strong>Направление:</strong> —</p>
        </aside>
      </div>

      <section class="cards">
        <dl class="card"><dt>Семейство</dt><dd id="family">%%FAMILY%%</dd></dl>
        <dl class="card"><dt>Селективность</dt><dd id="selectivity">%%SELECTIVITY%%</dd></dl>
        <dl class="card"><dt>Гейтинг</dt><dd id="gating">%%GATING%%</dd></dl>
        <dl class="card"><dt>Пора / барьер</dt><dd><span id="pore">%%PORE%%</span> Å · <span id="barrier">%%BARRIER%%</span> мэВ</dd></dl>
        <dl class="card"><dt>Проводимость</dt><dd id="conductance">%%CONDUCTANCE%% пС</dd></dl>
      </section>
      <p class="note" id="channel-note">%%NOTE%%</p>

      <section class="explain">
        <article><h3>Hv1</h3><p>Потенциал-зависимый протонный канал плазматической мембраны. Деполяризация и закисление цитоплазмы открывают ворота; ток направлен наружу.</p></article>
        <article><h3>Grotthuss</h3><p>Протон не летит сквозь пору: он передаётся по сети водородных связей через H₃O⁺ и H₂O, перестраивая водный провод.</p></article>
        <article><h3>Движущая сила</h3><p>Δp = Δψ − 59.17·ΔpH при 25 °C. Она складывает мембранный потенциал и разность pH в одну величину.</p></article>
      </section>

      <p class="note">MVP: схема мембраны и Hv1. Следующие слои — липидный бислой с хвостами и внутренние машины (ATP synthase, bacteriorhodopsin, cytochrome c oxidase).</p>
      <div class="links">
        <a href="../constants/">Константы →</a>
        <a href="../particles/">Частицы →</a>
        <a href="../">chem/lab</a>
      </div>
    </main>
    <footer class="page-foot">
      <div><strong>chem/lab</strong> · протонные каналы</div>
      <nav><a href="../">chem/lab</a><a href="../constants/">константы</a><a href="../particles/">частицы</a><a href="https://github.com/maliqq/chemlab">GitHub</a></nav>
    </footer>
    <script>
      const CHANNELS = %%CHANNELS%%;
      let DATA = CHANNELS[0];
      const PATH = document.getElementById('proton-path');
      const PROTONS = [...document.querySelectorAll('#protons .proton')];
      const LIPIDS = document.getElementById('lipids');
      const gate = document.getElementById('gate');
      const gateButton = document.getElementById('gate-toggle');
      const channelSelect = document.getElementById('channel-select');
      const voltage = document.getElementById('voltage');
      const phIn = document.getElementById('ph-in');
      const phOut = document.getElementById('ph-out');
      const state = { open: true, voltage: DATA.voltage_mv, phIn: DATA.ph_in, phOut: DATA.ph_out };
      const factor = 59.17;
      const length = PATH.getTotalLength();
      let elapsed = 0;
      let previous = performance.now();

      // A schematic bilayer: heads on both faces, two tails per lipid.
      for (let x = 58; x < 820; x += 38) {
        for (const y of [205, 365]) {
          const head = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
          head.setAttribute('cx', x); head.setAttribute('cy', y);
          head.setAttribute('r', 7); head.setAttribute('class', 'lipid');
          LIPIDS.append(head);
          for (const offset of [-4, 4]) {
            const tail = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            tail.setAttribute('x1', x + offset); tail.setAttribute('y1', y + 7);
            tail.setAttribute('x2', x + offset * 2); tail.setAttribute('y2', y + (y < 300 ? 58 : -58));
            tail.setAttribute('class', 'tail');
            LIPIDS.append(tail);
          }
        }
      }

      const calc = () => {
        const eq = factor * (state.phIn - state.phOut);
        const pmf = state.voltage - eq;
        return { eq, pmf, energy: pmf * 96.485 / 1000 };
      };
      const applyChannel = () => {
        DATA = CHANNELS[Number(channelSelect.value)];
        state.open = true;
        state.voltage = DATA.voltage_mv;
        state.phIn = DATA.ph_in;
        state.phOut = DATA.ph_out;
        voltage.value = state.voltage;
        phIn.value = state.phIn;
        phOut.value = state.phOut;
        document.getElementById('channel-name').textContent = DATA.name_ru;
        document.getElementById('family').textContent = DATA.family;
        document.getElementById('selectivity').textContent = DATA.selectivity;
        document.getElementById('gating').textContent = DATA.gating;
        document.getElementById('pore').textContent = DATA.pore_radius_a.toFixed(1);
        document.getElementById('barrier').textContent = DATA.barrier_mev.toFixed(0);
        document.getElementById('conductance').textContent = DATA.conductance_ps.toFixed(2);
        document.getElementById('channel-note').textContent = DATA.note || '';
        update();
      };
      const update = () => {
        const { eq, pmf, energy } = calc();
        const open = state.open;
        const direction = !open || Math.abs(pmf) < 0.5 ? 'нет' : pmf > 0 ? 'наружу' : 'внутрь';
        document.getElementById('voltage-out').textContent = state.voltage + ' мВ';
        document.getElementById('ph-in-out').textContent = state.phIn.toFixed(1);
        document.getElementById('ph-out-out').textContent = state.phOut.toFixed(1);
        document.getElementById('pmf').textContent = (pmf >= 0 ? '+' : '') + pmf.toFixed(1) + ' мВ';
        document.getElementById('eq').textContent = (eq >= 0 ? '+' : '') + eq.toFixed(1) + ' мВ';
        document.getElementById('energy').textContent = (energy >= 0 ? '+' : '') + energy.toFixed(1) + ' кДж/моль';
        document.getElementById('flux').textContent = open ? Math.abs(pmf).toFixed(1) : '0';
        document.getElementById('direction').innerHTML = '<strong>Направление:</strong> ' + direction;
        document.getElementById('flow-label').textContent = direction === 'нет' ? 'поток остановлен' : 'поток H⁺ ' + direction;
        gate.classList.toggle('open', open);
        gateButton.classList.toggle('closed', !open);
        gateButton.textContent = 'Канал: ' + (open ? 'открыт' : 'закрыт');
      };
      voltage.addEventListener('input', () => { state.voltage = Number(voltage.value); update(); });
      phIn.addEventListener('input', () => { state.phIn = Number(phIn.value); update(); });
      phOut.addEventListener('input', () => { state.phOut = Number(phOut.value); update(); });
      gateButton.addEventListener('click', () => { state.open = !state.open; update(); });
      channelSelect.addEventListener('change', applyChannel);

      const frame = (now) => {
        const dt = Math.min((now - previous) / 1000, 0.05);
        previous = now;
        const { pmf } = calc();
        const moving = state.open && Math.abs(pmf) > 0.5;
        elapsed += dt * (moving ? Math.min(1.8, 0.25 + Math.abs(pmf) / 60) : 0);
        PROTONS.forEach((proton, index) => {
          const offset = (elapsed * length / 2 + index * length / 3) % length;
          const point = PATH.getPointAtLength(pmf >= 0 ? offset : length - offset);
          proton.setAttribute('cx', point.x);
          proton.setAttribute('cy', point.y);
          proton.style.opacity = moving ? '1' : '0';
        });
        requestAnimationFrame(frame);
      };
      update();
      requestAnimationFrame(frame);
    </script>
  </body>
</html>
"""


if __name__ == '__main__':
    main()
