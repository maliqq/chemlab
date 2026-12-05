import catalogData from '../../core/catalog-data.json';
import { elementStyle } from './elements';
import { layoutMolecule } from './layout';
import type { Catalog, CatalogItem, Layout, PickedAtom } from './types';
import { createMoleculeViewer } from './viewer';

function find<T extends Element>(selector: string): T {
  const element = document.querySelector<T>(selector);
  if (!element) throw new Error(`catalog shell is missing ${selector}`);
  return element;
}

const catalog = catalogData as Catalog;
const viewerHost = find<HTMLElement>('#viewer');
const list = find<HTMLElement>('#list');
const search = find<HTMLInputElement>('#search');
const count = find<HTMLElement>('#count');
const stageTitle = find<HTMLElement>('#stage-title');
const stageSub = find<HTMLElement>('#stage-sub');
const stageNote = find<HTMLElement>('#stage-note');
const stageAtoms = find<HTMLElement>('#stage-atoms');
const stageBonds = find<HTMLElement>('#stage-bonds');
const spinButton = find<HTMLButtonElement>('#spin');
const resetButton = find<HTMLButtonElement>('#reset');
const labelsButton = find<HTMLButtonElement>('#labels');
const expandAllButton = find<HTMLButtonElement>('#expand-all');
const collapseAllButton = find<HTMLButtonElement>('#collapse-all');
const atomCard = find<HTMLElement>('#atom-card');
const atomCardBody = find<HTMLElement>('#atom-card-body');
const atomCardClose = find<HTMLButtonElement>('#atom-card-close');

const viewer = createMoleculeViewer(viewerHost);
const layouts = new Map<string, Layout>();
const cards = new Map<string, HTMLButtonElement>();
const axes = {
  yaw: document.querySelector<HTMLInputElement>('#yaw')!,
  pitch: document.querySelector<HTMLInputElement>('#pitch')!,
  roll: document.querySelector<HTMLInputElement>('#roll')!,
};
const outputs = {
  yaw: document.querySelector<HTMLOutputElement>('#yaw-value')!,
  pitch: document.querySelector<HTMLOutputElement>('#pitch-value')!,
  roll: document.querySelector<HTMLOutputElement>('#roll-value')!,
};

const LAYERS: Record<CatalogItem['layer'], string> = {
  inorganic: 'неорганика',
  organic: 'органика',
  medicine: 'лекарства',
};

const LAYER_TITLES: Record<CatalogItem['layer'], string> = {
  inorganic: 'Неорганика',
  organic: 'Органика',
  medicine: 'Лекарства',
};

const LAYER_ORDER: CatalogItem['layer'][] = [
  'inorganic',
  'organic',
  'medicine',
];

const CATEGORY_TITLES: Record<string, string> = {
  acid: 'кислоты',
  alcohol: 'спирты',
  aldehyde: 'альдегиды',
  alicyclic: 'алициклические',
  alkane: 'алканы',
  alkene: 'алкены',
  'aromatic acid': 'ароматические кислоты',
  'aromatic aldehyde': 'ароматические альдегиды',
  'aromatic ether': 'ароматические эфиры',
  aromatic: 'ароматика',
  base: 'основания',
  diene: 'диены',
  element: 'элементы',
  ether: 'эфиры',
  'fatty acid': 'жирные кислоты',
  halogen: 'галогены',
  'hydrogen halide': 'галогеноводороды',
  hydride: 'гидриды',
  heteroaromatic: 'гетероароматика',
  nitrogen: 'азот',
  oxide: 'оксиды',
  oxygen: 'кислород',
  organic: 'органика',
  polyol: 'полиолы',
  salt: 'соли',
  sugar: 'сахара',
  triglyceride: 'триглицериды',
  water: 'вода',
  'analgesic / antipyretic': 'анальгетики',
  'biguanide antidiabetic': 'бигуаниды',
  keratolytic: 'кератолитики',
  NSAID: 'НПВС',
};

const collapsedLayers = new Set<string>();
const collapsedCategories = new Set<string>();

function categoryTitle(category: string): string {
  return CATEGORY_TITLES[category] ?? category;
}

function plural(value: number, one: string, few: string, many: string): string {
  const mod10 = value % 10;
  const mod100 = value % 100;
  if (mod10 === 1 && mod100 !== 11) return one;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few;
  return many;
}

function escapeHtml(value: string): string {
  return value.replace(
    /[&<>"']/g,
    (character) =>
      ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
      })[character]!,
  );
}

let labelsVisible = true;

const params = new URLSearchParams(window.location.search);
function initialAngle(name: string, min: number, max: number): number {
  const raw = params.get(name);
  if (raw === null) return 0;
  const value = Number(raw);
  if (!Number.isFinite(value)) return 0;
  return Math.max(min, Math.min(max, value));
}

const orientation = {
  yaw: initialAngle('yaw', -180, 180),
  pitch: initialAngle('pitch', -89, 89),
  roll: initialAngle('roll', -180, 180),
};
let spinning =
  !params.has('yaw') && !params.has('pitch') && !params.has('roll');
let current: CatalogItem | null = null;

function layoutFor(item: CatalogItem): Layout {
  const cached = layouts.get(item.id);
  if (cached) return cached;
  const computed = layoutMolecule(item);
  layouts.set(item.id, computed);
  return computed;
}

function thumbnail(item: CatalogItem): string {
  const model = layoutFor(item);
  const points = [
    ...model.positions.values(),
    ...model.hydrogens.map((hydrogen) => hydrogen.position),
  ];
  const xs = points.map((point) => point.x);
  const ys = points.map((point) => point.y);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const span = Math.max(maxX - minX, maxY - minY, 0.8);
  const size = 54;
  const padding = 5;
  const scale = (size - padding * 2) / span;
  const centerX = (minX + maxX) / 2;
  const centerY = (minY + maxY) / 2;
  const projectX = (value: number): string =>
    (size / 2 + (value - centerX) * scale).toFixed(1);
  const projectY = (value: number): string =>
    (size / 2 - (value - centerY) * scale).toFixed(1);

  const bonds = item.bonds
    .map((bond) => {
      const a = model.positions.get(bond.a);
      const b = model.positions.get(bond.b);
      if (!a || !b) return '';
      return (
        `<line x1="${projectX(a.x)}" y1="${projectY(a.y)}" ` +
        `x2="${projectX(b.x)}" y2="${projectY(b.y)}" ` +
        `stroke="${bond.aromatic ? '#8fa3bb' : '#b3c0cf'}" stroke-width="1.6" ` +
        'stroke-linecap="round"/>'
      );
    })
    .join('');

  const hydrogenBonds = model.hydrogens
    .map((hydrogen) => {
      const parent = model.positions.get(hydrogen.parent);
      if (!parent) return '';
      return (
        `<line x1="${projectX(parent.x)}" y1="${projectY(parent.y)}" ` +
        `x2="${projectX(hydrogen.position.x)}" y2="${projectY(hydrogen.position.y)}" ` +
        'stroke="#c3ceda" stroke-width="1"/>'
      );
    })
    .join('');

  const atoms = [...model.positions.entries()]
    .map(([id, point]) => {
      const atom = item.atoms.find((entry) => entry.id === id);
      if (!atom) return '';
      const style = elementStyle(atom.element);
      const radius = Math.max(1.8, Math.min(3.8, style.radius * 6.6));
      return (
        `<circle cx="${projectX(point.x)}" cy="${projectY(point.y)}" r="${radius.toFixed(1)}" ` +
        `fill="${style.color}" stroke="#0f1c2e" stroke-width="0.7"/>`
      );
    })
    .join('');

  const hydrogens = model.hydrogens
    .map(
      (hydrogen) =>
        `<circle cx="${projectX(hydrogen.position.x)}" ` +
        `cy="${projectY(hydrogen.position.y)}" r="1.5" ` +
        'fill="#e8eef4" stroke="#0f1c2e" stroke-width="0.6"/>',
    )
    .join('');

  return (
    `<svg viewBox="0 0 ${size} ${size}" aria-hidden="true">` +
    `<rect width="${size}" height="${size}" fill="none"/>` +
    `${bonds}${hydrogenBonds}${atoms}${hydrogens}</svg>`
  );
}

function cardFor(item: CatalogItem): HTMLButtonElement {
  const card = document.createElement('button');
  card.type = 'button';
  card.className = 'card';
  card.dataset.id = item.id;
  card.setAttribute('aria-pressed', 'false');

  const thumb = document.createElement('span');
  thumb.className = 'card-thumb';
  thumb.innerHTML = thumbnail(item);

  const text = document.createElement('span');
  text.className = 'card-text';
  const name = document.createElement('span');
  name.className = 'card-name';
  name.textContent = item.name_ru;
  const meta = document.createElement('span');
  meta.className = 'card-meta';
  meta.textContent = `${item.formula} · ${item.mass.toFixed(2)} g/mol`;
  text.append(name, meta);

  card.append(thumb, text);
  card.addEventListener('click', () => select(item));
  cards.set(item.id, card);
  return card;
}

function matches(item: CatalogItem, query: string): boolean {
  if (!query) return true;
  const haystack = [
    item.name,
    item.name_ru,
    item.formula,
    item.id,
    item.category,
    item.layer,
    LAYERS[item.layer],
    item.note ?? '',
  ]
    .join(' ')
    .toLowerCase();
  return haystack.includes(query);
}

function renderList(query = ''): void {
  const normalized = query.trim().toLowerCase();
  const visible = catalog.items.filter((item) => matches(item, normalized));
  list.replaceChildren();
  if (visible.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'empty';
    empty.textContent = 'Ничего не найдено. Попробуйте формулу или класс.';
    list.append(empty);
  } else {
    const grouped = new Map<CatalogItem['layer'], Map<string, CatalogItem[]>>();
    for (const item of visible) {
      const categories = grouped.get(item.layer) ?? new Map();
      const items = categories.get(item.category) ?? [];
      items.push(item);
      categories.set(item.category, items);
      grouped.set(item.layer, categories);
    }

    for (const layer of LAYER_ORDER) {
      const categories = grouped.get(layer);
      if (!categories) continue;
      const layerCount = [...categories.values()].reduce(
        (sum, items) => sum + items.length,
        0,
      );
      const layerDetails = document.createElement('details');
      layerDetails.className = 'layer-group';
      layerDetails.dataset.layer = layer;
      layerDetails.open = Boolean(normalized) || !collapsedLayers.has(layer);
      layerDetails.addEventListener('toggle', () => {
        if (normalized) return;
        if (layerDetails.open) collapsedLayers.delete(layer);
        else collapsedLayers.add(layer);
      });

      const layerSummary = document.createElement('summary');
      layerSummary.className = 'layer-summary';
      const layerName = document.createElement('span');
      layerName.textContent = LAYER_TITLES[layer];
      const layerBadge = document.createElement('span');
      layerBadge.className = 'group-count';
      layerBadge.textContent = String(layerCount);
      layerSummary.append(layerName, layerBadge);

      const layerBody = document.createElement('div');
      layerBody.className = 'layer-body';
      const sortedCategories = [...categories.entries()].sort(
        ([categoryA, itemsA], [categoryB, itemsB]) =>
          itemsB.length - itemsA.length ||
          categoryTitle(categoryA).localeCompare(
            categoryTitle(categoryB),
            'ru',
          ),
      );

      for (const [category, items] of sortedCategories) {
        const key = `${layer}/${category}`;
        const categoryDetails = document.createElement('details');
        categoryDetails.className = 'category-group';
        categoryDetails.dataset.category = category;
        categoryDetails.open =
          Boolean(normalized) || !collapsedCategories.has(key);
        categoryDetails.addEventListener('toggle', () => {
          if (normalized) return;
          if (categoryDetails.open) collapsedCategories.delete(key);
          else collapsedCategories.add(key);
        });

        const categorySummary = document.createElement('summary');
        const categoryName = document.createElement('span');
        categoryName.textContent = categoryTitle(category);
        const categoryBadge = document.createElement('span');
        categoryBadge.className = 'group-count';
        categoryBadge.textContent = String(items.length);
        categorySummary.append(categoryName, categoryBadge);
        categoryDetails.append(categorySummary);

        const categoryBody = document.createElement('div');
        categoryBody.className = 'category-body';
        for (const item of items) {
          categoryBody.append(cards.get(item.id) ?? cardFor(item));
        }
        categoryDetails.append(categoryBody);
        layerBody.append(categoryDetails);
      }

      layerDetails.append(layerSummary, layerBody);
      list.append(layerDetails);
    }
  }
  count.textContent = `${visible.length} / ${catalog.count}`;
  if (current) markActive(current.id);
}

function markActive(id: string): void {
  cards.forEach((card, cardId) => {
    const active = cardId === id;
    card.classList.toggle('is-active', active);
    card.setAttribute('aria-pressed', String(active));
  });
}

function updateStage(item: CatalogItem): void {
  stageTitle.textContent = item.name_ru;
  const adme = item.adme
    ? ` · cLogP ${item.adme.clogp} · HBD/HBA ${item.adme.hbd}/${item.adme.hba}` +
      ` · TPSA ${item.adme.tpsa} · rot ${item.adme.rotatable_bonds}`
    : '';
  stageSub.textContent =
    `${item.name} · ${item.formula} · ${item.mass.toFixed(3)} g/mol · ` +
    `${item.category}${adme}`;
  if (item.note) {
    stageNote.textContent = item.note;
    stageNote.hidden = false;
  } else {
    stageNote.textContent = '';
    stageNote.hidden = true;
  }
  stageAtoms.textContent =
    `${item.atoms.length} ` +
    plural(item.atoms.length, 'атом', 'атома', 'атомов');
  stageBonds.textContent =
    `${item.bonds.length} ` +
    plural(item.bonds.length, 'связь', 'связи', 'связей');
  viewerHost.setAttribute(
    'aria-label',
    `Трёхмерная модель: ${item.name_ru}, ${item.formula}. ` +
      'Перетаскивание меняет yaw и pitch, колесо — масштаб.',
  );
}

function showAtomCard(atom: PickedAtom): void {
  const info = catalog.elements[atom.element];
  if (!info) return;
  const color = elementStyle(atom.element).color;
  const facts: Array<[string, string]> = [
    ['Масса', `${info.atomic_mass} а. е. м.`],
    ['Изотоп', String(info.reference_isotope)],
    ['Оболочки', info.shells.join(' · ')],
    ['Заряд ядра', `Z = ${info.nuclear_charge}`],
  ];
  if (atom.element === 'H' && atom.parent !== undefined) {
    facts.push(['Связан с', `атом #${atom.parent}`]);
  } else {
    facts.push(['H при атоме', String(atom.hydrogens)]);
  }
  facts.push(['Молекула', current?.name_ru ?? '—']);
  atomCardBody.innerHTML =
    '<div class="atom-card-head" style="--atom-color:' +
    escapeHtml(color) +
    '">' +
    '<span class="atom-card-symbol">' +
    escapeHtml(atom.element) +
    '</span>' +
    '<div><strong>' +
    escapeHtml(info.element_name_ru) +
    '</strong><span>' +
    escapeHtml(info.element_name) +
    ' · № ' +
    info.number +
    ' · ' +
    escapeHtml(info.category_ru) +
    '</span></div></div>' +
    '<dl>' +
    facts
      .map(
        ([label, value]) =>
          '<div><dt>' +
          escapeHtml(label) +
          '</dt><dd>' +
          escapeHtml(value) +
          '</dd></div>',
      )
      .join('') +
    '</dl>';
  atomCard.hidden = false;
}

function setLabels(visible: boolean): void {
  labelsVisible = visible;
  viewer.setLabelsVisible(visible);
  labelsButton.setAttribute('aria-pressed', String(visible));
  labelsButton.textContent = `Подписи: ${visible ? 'вкл' : 'выкл'}`;
}

function revealItem(item: CatalogItem): void {
  collapsedLayers.delete(item.layer);
  collapsedCategories.delete(`${item.layer}/${item.category}`);
  const layerDetails = [
    ...list.querySelectorAll<HTMLDetailsElement>('details.layer-group'),
  ].find((details) => details.dataset.layer === item.layer);
  if (!layerDetails) return;
  layerDetails.open = true;
  const categoryDetails = [
    ...layerDetails.querySelectorAll<HTMLDetailsElement>(
      'details.category-group',
    ),
  ].find((details) => details.dataset.category === item.category);
  if (categoryDetails) categoryDetails.open = true;
}

function select(item: CatalogItem, scroll = false): void {
  current = item;
  atomCard.hidden = true;
  viewer.show(item);
  viewer.setOrientation(orientation.yaw, orientation.pitch, orientation.roll);
  updateStage(item);
  markActive(item.id);
  const hash = `#${encodeURIComponent(item.id)}`;
  if (window.location.hash !== hash) {
    window.history.replaceState(null, '', hash);
  }
  revealItem(item);
  if (scroll) {
    const card = cards.get(item.id);
    if (card) {
      const cardBox = card.getBoundingClientRect();
      const listBox = list.getBoundingClientRect();
      if (cardBox.top < listBox.top) {
        list.scrollTop -= listBox.top - cardBox.top;
      } else if (cardBox.bottom > listBox.bottom) {
        list.scrollTop += cardBox.bottom - listBox.bottom;
      }
    }
  }
}

function syncControls(): void {
  (Object.keys(orientation) as Array<keyof typeof orientation>).forEach(
    (axis) => {
      axes[axis].value = String(Math.round(orientation[axis]));
      outputs[axis].textContent = `${Math.round(orientation[axis])}°`;
    },
  );
}

function applyOrientation(): void {
  viewer.setOrientation(orientation.yaw, orientation.pitch, orientation.roll);
}

function wrap(degrees: number): number {
  return ((((degrees + 180) % 360) + 360) % 360) - 180;
}

function setSpin(active: boolean): void {
  spinning = active;
  if (active) viewer.resetTumble();
  spinButton.setAttribute('aria-pressed', String(active));
  spinButton.textContent = `Кувырок: ${active ? 'вкл' : 'выкл'}`;
}

function setAxis(axis: keyof typeof orientation, value: number): void {
  orientation[axis] =
    axis === 'pitch' ? Math.max(-89, Math.min(89, value)) : wrap(value);
  syncControls();
  applyOrientation();
}

for (const axis of Object.keys(axes) as Array<keyof typeof orientation>) {
  axes[axis].addEventListener('input', () => {
    setSpin(false);
    setAxis(axis, Number(axes[axis].value));
  });
}

document
  .querySelectorAll<HTMLButtonElement>('[data-axis]')
  .forEach((button) => {
    button.addEventListener('click', () => {
      const axis = button.dataset.axis as keyof typeof orientation;
      const delta = Number(button.dataset.delta ?? 0);
      if (!(axis in orientation)) return;
      setSpin(false);
      setAxis(axis, orientation[axis] + delta);
    });
  });

spinButton.addEventListener('click', () => setSpin(!spinning));
labelsButton.addEventListener('click', () => setLabels(!labelsVisible));
atomCardClose.addEventListener('click', () => {
  atomCard.hidden = true;
});
viewer.onPick(showAtomCard);

resetButton.addEventListener('click', () => {
  setSpin(false);
  orientation.yaw = 0;
  orientation.pitch = 0;
  orientation.roll = 0;
  viewer.resetTumble();
  syncControls();
  applyOrientation();
  viewer.resetCamera();
});

viewerHost.addEventListener('pointerdown', () => {
  if (spinning) setSpin(false);
});

search.addEventListener('input', () => renderList(search.value));

expandAllButton.addEventListener('click', () => {
  collapsedLayers.clear();
  collapsedCategories.clear();
  renderList(search.value);
});

collapseAllButton.addEventListener('click', () => {
  for (const item of catalog.items) {
    collapsedLayers.add(item.layer);
    collapsedCategories.add(`${item.layer}/${item.category}`);
  }
  search.value = '';
  renderList();
});

renderList();

const requested = decodeURIComponent(window.location.hash.replace('#', ''));
const initial =
  catalog.items.find((item) => item.id === requested) ??
  catalog.items.find((item) => item.id === 'water') ??
  catalog.items[0];
if (initial) {
  select(initial, true);
}

window.addEventListener('hashchange', () => {
  const id = decodeURIComponent(window.location.hash.replace('#', ''));
  const item = catalog.items.find((entry) => entry.id === id);
  if (item && item.id !== current?.id) select(item, true);
});

setLabels(true);
setSpin(spinning);
syncControls();

let previous = performance.now();
function frame(now: number): void {
  const delta = Math.min((now - previous) / 1000, 0.05);
  previous = now;
  if (spinning) {
    viewer.tumble(delta);
    const tumbled = viewer.getOrientation();
    orientation.yaw = tumbled.yaw;
    orientation.pitch = tumbled.pitch;
    orientation.roll = tumbled.roll;
    syncControls();
  }
  viewer.render();
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

window.addEventListener('beforeunload', () => viewer.dispose(), { once: true });
