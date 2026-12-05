# RFC-0001: DSL → Canonical IR → Sci/Chem Bridges + Lean 4 Validator

- **Status:** In Progress
- **Handoff Protocol:** `docs/rfc/README.md`
- **Epic:** `TODO.md` → **Epic 0**
- **Scope:** `core/`, `src/chemlab3d/`, будущие `core/adapters/` и `lean/`
- **Related:** `core/syntax.md`, `core/math.md`, `core/README.md`, `TODO.md`

---

## 1. Контекст и мотивация

Сейчас `chemlab` построен на компактном, читаемом в diff'ах DSL и плоских YAML-таблицах (`core/elements.yml`, `core/inorganic.yml`, `core/organic.yml`, `core/reactions.yml`, `core/biopolymers.yml`, `core/constants.yml`, `core/particles.yml`), которые разбираются Python-скриптами на стандартной библиотеке.

По мере расширения образовательного проекта для **физиков, космологов, биохимиков и фармакологов** по спектру **химия / биология / физика / космология** возникают две проблемы:

1. **Нецелесообразно переписывать научные расчёты с нуля.** Генерация 3D-конформеров, дескрипторы лекарственности (ADME/Lipinski), частичные заряды, минимальный базис циклов (SSSR), термодинамические таблицы, фолдинг РНК по $\Delta G$, космологические расстояния $d_L(z)$ и данные PDG уже решены в зрелых библиотеках (`RDKit`, `Astropy`, `SciPy`, `ViennaRNA`, `Biopython`, `Cantera`/`thermo`, `Particle`). В образовательной веб-лаборатории они работают как **фабрика точных учебных данных** на build-time, чтобы студент/исследователь получал мгновенную интерактивность в браузере.
2. **Нельзя потерять собственный DSL и строгие инварианты.** Если перейти на SMILES/PDB/внешние форматы как первичный источник истины, потеряется единая модель данных проекта (включая граф поддеревьев `T_i` из `core/math.md`, нужный для **вращения по узлам белков/пептидов с подсказками для биохимиков**). Кроме того, внешние библиотеки и браузерный JS-код могут молча расходиться по единицам измерения, балансу атомов/зарядов, топологии колец или численной устойчивости.

**Цель данного RFC** — зафиксировать четырёхслойную архитектуру:
1. Сохранение `chemlab` DSL как единственного источника истины (**SoT**).
2. Введение формального **Canonical IR (`chemlab.ir/v1`)** как стабильного контракта.
3. Подключение **адаптеров к научным и химическим библиотекам** поверх IR.
4. Введение **Lean 4 валидатора и машины доказательств** в CI для проверки инвариантов IR, размерностей СИ, баланса реакций и теорем ядра из `core/math.md`.

---

## 2. Цели и не-цели

### Цели
- **DSL остаётся первичным форматом авторства:** все молекулы, реакции, биополимеры, константы и частицы описываются в компактном синтаксисе `chemlab`.
- **Zero-dependency базовый парсер:** `core/molecule.py`, `core/elements.py`, `core/reactions.py`, `core/constants.py` продолжают работать на чистом Python 3.12+ stdlib.
- **Изолированные мосты к научным библиотекам (`core/adapters/`):** внешние пакеты читают только Canonical IR и возвращают обогащённые данные (`Enriched IR`).
- **Формальная верификация через Lean 4 (`lean/`):**
  - машинно-проверяемые доказательства ключевых инвариантов (сохранение массы/атомов/заряда, размерности СИ, телескопическое сглаживание из `core/math.md`);
  - быстрый исполняемый чекер (`chemlab-verify`), валидирующий JSON-артефакты IR и проверяющий эквивалентность до/после обогащения внешними библиотеками.

### Не-цели
- Не заменять наш DSL на SMILES, SELFIES, InChI или PDB в YAML-файлах.
- Не требовать установки `RDKit`/`Astropy`/`Lean 4` для базового локального запуска `core/molecule.py` или редактирования HTML-шаблонов.
- Не тащить тяжёлый `Mathlib` в Lean 4 на первом этапе, чтобы сборка в CI оставалась быстрой.

---

## 3. Архитектура конвейера

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 0: Authoring DSL & YAML (Single Source of Truth)                  │
│   syntax.md · elements.yml · inorganic/organic/farm.yml · reactions.yml │
│   biopolymers.yml · residues.yml · templates.yml · constants.yml        │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ pure Python stdlib (core/*.py)
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 1: Canonical IR  (chemlab.ir/v1 JSON)                             │
│   Детерминированный граф/таблица: atoms, bonds, cycles, composition,    │
│   reactions, biopolymers, constants, particles                          │
└──────────┬───────────────────────────────────────────┬──────────────────┘
           │                                           │
           ▼                                           ▼
┌──────────────────────────────┐         ┌────────────────────────────────┐
│ Layer 2a: Lean 4 Verifier    │         │ Layer 2b: Sci/Chem Bridges     │
│ (lean/)                      │         │ (core/adapters/)               │
│ • Статические теоремы        │         │ • rdkit_bridge (3D, q_i, SSSR) │
│   (math.md, SI, графы, циклы)│         │ • astropy_bridge (ΛCDM, z)     │
│ • Исполняемый чекер IR JSON  │◄───────►│ • viennarna_bridge (pairs, ΔG) │
│   (сверка Primary vs Enriched│         │ • biopython / thermo / scipy   │
│    IR, баланс, валентности)  │         │ • particle_bridge (PDG)        │
└──────────────────────────────┘         └───────────────┬────────────────┘
                                                         │
                                                         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer 3: Enriched IR & Consumers                                        │
│   catalog-data.json → Three.js (src/chemlab3d/)                         │
│   *_page.py → public/ (статический сайт)                                │
│   будущий Rust/WASM MD-кернел (по контракту math.md)                    │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Спецификация Canonical IR (`chemlab.ir/v1`)

Сейчас `--json` выводы в `core/molecule.py`, `core/reactions.py`, `core/biopolymers.py` и `core/constants.py` уже фактически образуют прото-IR, но без общей обёртки, версионирования и контракта обогащения.

### 4.1. Общий конверт (Envelope)

Каждый IR-документ (или элемент бандла) имеет единую структуру:

```json
{
  "schema": "chemlab.ir/v1",
  "domain": "molecule",
  "id": "aspirin",
  "source": {
    "dsl": "c{0}(c(=o) - [oh]) : c(o - c(=o) - c) : c : c : c : c : {0}",
    "file": "core/farm.yml"
  },
  "primary": { },
  "enriched": { },
  "provenance": {
    "parser": "core/molecule.py",
    "adapters": ["rdkit@2024.09"],
    "verified_by": "chemlab-verify@v1"
  }
}
```

Разделение **`primary`** vs **`enriched`** принципиально:
- `primary` порождается **только** вашим stdlib-парсером из DSL/YAML и полностью детерминирован.
- `enriched` содержит вычисленные внешними библиотеками данные (3D-координаты, частичные заряды, $\Delta G$, $C_\ell$ и т.п.) и **может быть пересчитан или перепроверен** в любой момент.

### 4.2. Доменные схемы `primary`

1. **`molecule` (расширение текущего `molecule.py --json`):**
   - `atoms`: `[{id, element, Z, mass_u, reference_isotope, charge_formal, unpaired_e, aromatic, stereo, hydrogens}]`
   - `bonds`: `[{id, a, b, order, aromatic, stereo, rotatable}]`
   - `cycles`: вычисленный базис циклов (`rings.py`)
   - `formula`, `mass_g_mol`, `net_charge`
   - в `enriched` (через `rdkit_bridge` для `farm.yml` и органики): `coords_3d`, `gasteiger_charges`, `sssr`, `adme` (`mw`, `clogp`, `hbd`, `hba`, `tpsa`, `rotatable_bonds`, `lipinski_pass`)
2. **`reaction` (`reactions.py --json`):**
   - `inputs`, `outputs`: `[{molecule_id, coefficient, formula, mass_g_mol, charge}]`
   - `atom_counts_in`, `atom_counts_out`, `energy_j`, `catalyst`
   - Опционально (для термодинамики/кинетики): `ea_j`, `delta_s_j_k`, `state`
3. **`biopolymer` (`biopolymers.py --json` & `peptides.py --json`):**
   - `kind`: `"dna" | "rna" | "protein"`
   - `sequence`, `pairs` (`[[i, j]]`), `loops`, `pseudoknot`, `charge_ph7`
   - для `protein` (атомная сборка + торсионная модель узлов): `dihedrals` (`[{residue_index, kind: "phi"|"psi"|"omega"|"chi1"|"chi2", atoms: [a,b,c,d], axis: [b,c], subtree_atoms: [...], current_deg, allowed_ranges, preferred_rotamers}]`) — прямое опирание на поддеревья `T_i` из `core/math.md` для интерактивного вращения по узлам белка в `src/chemlab3d/`.
4. **`constants` / `cosmology` / `particles`:**
   - Типизированные числовые записи с явными единицами СИ и вектором размерностей `[L, M, T, I, Θ, N, J]` как массивом из 7 целых чисел (`[int; 7]`).

---

## 5. Минимальные расширения DSL (без ломки `core/syntax.md`)

Чтобы мосты к `RDKit`, `Cantera` и `Biopython` могли покрыть пробелы из `TODO.md`, в `syntax.md` добавляются только ортогональные расширения (обратно совместимые со всеми 101 текущими молекулами):

1. **Формальный заряд и радикал в квадратных скобках или суффиксе:**
   - `[na+1]`, `[cl-1]`, `[nh4+1]`, `[so4-2]` — для разделения ионов в солях и расчёта электронейтральности в реакциях и Lean 4.
   - `[c.]` / `.1` — для радикалов (неспаренных электронов).
2. **Геометрия двойной связи ($E/Z$):**
   - Использование существующих маркеров `^` / `_` на связях по обе стороны `=` (например, `c - ^c = c - _c` для *trans* / $E$, `c - ^c = c - ^c` для *cis* / $Z$), чтобы адаптер `RDKit` однозначно проставлял `BondStereo`.
3. **Изотоп на конкретном атоме (опционально):**
   - `[13c]` или `c@13` для меченых атомов и ядерных реакций.

---

## 6. Мост на научные и химические библиотеки (`core/adapters/`)

### 6.1. Контракт адаптера

Каждый адаптер реализует единый интерфейс:

```python
class SciAdapter(Protocol):
    name: str
    domain: str
    def check_ir(self, ir: dict) -> list[str]: ...      # неинвазивная проверка
    def enrich(self, ir: dict) -> dict: ...             # возвращает блок для ir["enriched"]
```

### 6.2. Приоритетные мосты

| Адаптер | Библиотека | Вход из `primary` IR | Выход в `enriched` IR | Инвариант для сверки |
|---|---|---|---|---|
| `rdkit_bridge.py` | **RDKit** | `atoms`, `bonds`, `stereo`, `charge_formal` | `coords_3d` (ETKDGv3+MMFF94), `gasteiger_charges`, `sssr`, `cip_stereo`, `canonical_smiles`, `inchikey` | Брутто-формула, суммарный заряд, число тяжёлых атомов и число связей в `RWMol` обязаны совпадать с `primary`. |
| `mendeleev_bridge.py` | **mendeleev** | `elements.yml` | Точные массы изотопов, радиусы, степени окисления, 2-я+ ионизация | Сумма распространённостей изотопов, $Z$ и `reference_isotope` не нарушают `elements.py`. |
| `thermo_bridge.py` | **Cantera** / **thermo** | `reaction` + `canonical_smiles` | $\Delta H^\circ(T)$, $\Delta G^\circ(T)$, $\Delta S^\circ(T)$, $K_{\text{eq}}(T)$ | Знак и порядок величины $\Delta H$ согласуются с `energy_j` (в рамках допуска). |
| `viennarna_bridge.py` | **ViennaRNA** | `biopolymer` (`rna`/`dna`) | `predicted_pairs`, `mfe_kcal_mol`, `dot_bracket` | Индексы `pairs` валидны для `core/loops.py`. |
| `biopython_bridge.py` | **Biopython** | `biopolymer` (`protein`) | `pi`, `gravy`, `extinction_coeff`, `titration_curve` | Совпадение трансляции с `core/codons.py` и массы с `core/peptides.py`. |
| `astropy_bridge.py` | **Astropy** (`cosmology`) + **CAMB** | `constants.yml` ($H_0, \Omega_m, \Omega_\Lambda, \Omega_r, \Omega_k, T_{\text{CMB}}$) | Таблицы $H(z), d_L(z), d_A(z), t(z)$, спектр $C_\ell$ | Возраст Вселенной $t_0$ и $\rho_c$ совпадают с `constants.py` (и JS-калькулятором) в пределах $10^{-4}$. |
| `scipy_bridge.py` | **SciPy** | `constants`, `neutrinos`, `proton_channels` | Орбитали H $|\psi_{nlm}|^2$, 3-флейворные $P_{\alpha\to\beta}(L,E)$ + MSW, кривые Михаэлиса–Ментен и Ходжкина–Хаксли | Унитарность матрицы PMNS ($U^\dagger U = I$) и нормировка $\sum_\beta P_{\alpha\to\beta} = 1$. |
| `particle_bridge.py` | **Particle** (Scikit-HEP) | `particles.yml` | Пополнение мезонов/барионов, PDG ID, ширины распада | Заряд, спин и барионное/лептонное число в `exchanges.yml` сохраняются в каждой вершине. |

### 6.3. Сборка без замедления обычного workflow
- Python-зависимости объявляются в `pyproject.toml` в группе `[project.optional-dependencies] sci = [...]` (управление через `uv`).
- Тяжёлые расчёты (`rdkit_bridge`, `camb`, `scipy` сетки) запускаются отдельной командой `bun run build:sci` (или в отдельном CI-шаге) и пишут кэшированные JSON-пейлоады (например, `core/catalog-data.json`, `core/cosmology-data.json`).
- Обычный `bun run build` и `bun run test` продолжают работать мгновенно без обязательного `RDKit`/`CAMB` на локальной машине фронтендера.

---

## 7. Lean 4 валидатор и машина доказательств (`lean/`)

Выбор **чистого Lean 4 + `Lean.Data.Json`** (без `Mathlib` в основном пакете) даёт быструю компиляцию в CI и позволяет совместить две роли в одном Lake-проекте `lean/`:

### 7.1. Две роли Lean 4

#### Роль A: Статические теоремы (`Chemlab/Proofs/*.lean`)
Проверяются компилятором `lake build` на каждом PR, затрагивающем модель или `math.md`:

1. **`Chemlab/Dimensions.lean` — Алгебра размерностей СИ:**
   - Размерность представляется как `Dim := Fin 7 → Int` (`[L, M, T, I, Θ, N, J]`).
   - Доказывается, что умножение/деление величин образует коммутативную группу, безразмерные константы (`α`, `Ω_m`, `Ω_Λ`) имеют нулевой вектор `0`.
   - Верифицируются формулы из `constants.py` и `cosmology_page.py`:
     - `dim(1 / sqrt(μ₀ * ε₀)) = dim(c)`
     - `dim(e² / (4π ε₀ ħ c)) = 0` (тонкая структура $\alpha$ безразмерна)
     - `dim(3 H₀² / (8π G)) = dim(ρ_c)` (`M L⁻³`)
     - `dim(3 Ω_Λ H₀² / c²) = dim(Λ)` (`L⁻²`)
     - Планковские единицы ($l_P, t_P, m_P, E_P, T_P, \rho_P$).
2. **`Chemlab/Reactions.lean` — Законы сохранения:**
   - Формализация мультимножества атомов (`Element → Nat`) и суммарного заряда (`Int`).
   - Теорема: если мультимножества атомов `inputs` и `outputs` равны, то суммарная масса (`Rat`) и барионный/атомный состав строго сохраняются; аналогично для заряда в ионных уравнениях и вершинах Фейнмана (`exchanges.yml`).
3. **`Chemlab/Graph.lean` & `Chemlab/Loops.lean` — Графы и биополимеры:**
   - Теорема для `molecule.py`: корректный неориентированный граф + положительные порядки связей + `sum_bonds(i) ≤ valence(el_i)` гарантируют неотрицательность неявных водородов `h_i ≥ 0` и чётность суммы степеней (включая удвоенные дробные связи `2 * order`).
   - Теорема для `loops.py`: при отсутствии пересекающихся пар (`∀ (i,j),(k,l), ¬crosses`) отношение вложенности образует корректное дерево петель.
4. **`Chemlab/Math.lean` — Контракт из `core/math.md` §9:**
   - Доказательство телескопического тождества сглаживания выбросов (§8 `math.md`) над полем рациональных чисел `Rat`:
     $$\sum_{k=1}^{N} \tilde{y}_k + R_N = \sum_{k=1}^{N} y_k \quad \text{при } R_0 = 0.$$
   - Доказательство нормировки топологических весов (§7 `math.md`): $\sum_{j \in T_i} \Delta \mu_j = 1$ при $Z_i > 0$.

#### Роль B: Исполняемый верификатор IR (`chemlab-verify`)
Компилируется в бинарник через `lake build chemlab-verify` и вызывается в CI:

```sh
chemlab-verify --ir core/ir-dist/all.json
```

Что проверяет `chemlab-verify` на **реальных данных репозитория**:
1. **Валидация `molecule` IR:**
   - индексы `a, b` в `bonds` валидны, `a ≠ b`, нет дублирующих рёбер;
   - сумма порядков связей каждого атома согласована с валентностью и `hydrogens`;
   - если присутствует блок `enriched` от `rdkit_bridge`: проверяет **эквивалентность моста** — число тяжёлых атомов, элементы, суммарный заряд и порядки связей в `enriched` совпадают с `primary` (а также все 3D-координаты конечны, нет наложений атомов $d_{ij} > \varepsilon_{\min}$).
2. **Валидация `reaction` IR:**
   - точный символьный/целочисленный баланс атомов и зарядов по всем записям `reactions.yml`.
3. **Валидация `biopolymer` и торсионных узлов белка:**
   - алфавит, границы индексов `pairs`, сертификат отсутствия пересечений (или явный флаг `pseudoknot = true`) как для ручных пар, так и для пар от `viennarna_bridge`;
   - для `dihedrals` белка: ось вращения `(b, c)` является нециклическим ребром (мостом), поддерево `subtree_atoms` не содержит концов цикла с `b`, что гарантирует корректность жёсткого поворота поддерева без разрыва ковалентных связей, а допустимые области углов лежат в `[−180°, 180°]`.
4. **Валидация `particles` / `exchanges` IR:**
   - сохранение электрического заряда, цветового нейтралитета адронов и лептонного/кваркового числа на диаграммах Фейнмана.
5. **Вывод отчёта:** JSON-сертификат со статусом по каждому домену и ненулевым exit code при любом расхождении между DSL, Sci-библиотекой и Lean-инвариантом.

---

## 8. Интеграция в CI (`.github/workflows/ci.yml`)

В CI выделяются 3 понятных джоба:
1. **`core-test` (существующий, быстрый):** `bun run test`, `bun run typecheck`, `bun run build`.
2. **`sci-adapters` (Python + `uv`):** прогон `core/adapters/` (сверка `molecule.py == RDKit`, `constants.py == Astropy`, `neutrinos.py == SciPy`, `biopolymers.py == ViennaRNA`) и генерация `core/ir-dist/all.json`.
3. **`lean-verify` (`leanprover/lean-action`):** `lake build` (проверка статических теорем) + `chemlab-verify --ir core/ir-dist/all.json`.

---

## 9. Поэтапный план внедрения

- **Этап 1 — Canonical IR + `rdkit_bridge`:**
  - Зафиксировать JSON-схему `chemlab.ir/v1` и скрипт сборки `core/export_ir.py` (на базе существующих `--json` выходов).
  - Реализовать `core/adapters/rdkit_bridge.py` (`primary IR → RWMol → 3D + Gasteiger + SSSR`) и подключить 3D-координаты в `export_catalog.py`.
- **Этап 2 — Каркас Lean 4 (`lean/`):**
  - Инициализировать Lake-проект (чистый Lean 4 без Mathlib).
  - Реализовать `Dimensions.lean`, `Reactions.lean`, `Math.lean` (телескопическая сумма и нормировка) и CLI `chemlab-verify` с проверкой `molecule` и `reaction` IR.
- **Этап 3 — Расширение DSL и остальные Sci-мосты:**
  - Добавить заряды/радикалы и $E/Z$ в `core/syntax.md` и `core/molecule.py`.
  - Подключить `astropy_bridge`, `viennarna_bridge`, `biopython_bridge`, `thermo_bridge`, `particle_bridge` с обязательной сверкой через `chemlab-verify`.
- **Этап 4 — Подготовка к Rust/WASM ядру:**
  - Использовать единый `chemlab.ir/v1` и доказанные в `Chemlab/Math.lean` свойства как спецификацию для будущего WASM-симулятора.

---

## 10. Открытые вопросы до старта реализации

1. **Коммитить ли `Enriched IR` (`catalog-data.json` с 3D от RDKit, кривые CAMB) в git или генерировать только на этапе CI-деплоя?** (Рекомендация: предрасчитанные компактные JSON-ы коммитить или обновлять скриптом `just sci-sync`, чтобы `bun run build` работал локально без Python sci-окружения.)
2. **Синтаксис зарядов и $E/Z$ в DSL:** утвердить точную запись (`[na+1]` vs `na{+1}`, `^`/`_` на двойной связи), чтобы не конфликтовать с `C{20}` и `c{0}` в `core/molecule.py`.
3. **Версия Lean 4:** зафиксировать актуальный toolchain (`lean-toolchain`, без Mathlib на этапе 2) и перенести добавление `Mathlib` только если потребуется формализовать дифференциальные уравнения ОТО/КХД.

---

## 11. Handoff для имплементации (DeepSeek)

Ниже — готовые PR-срезы для последовательной реализации по протоколу [`docs/rfc/README.md`](README.md). При старте работы перевести `Status` этого RFC в `In Progress` и отмечать выполненные срезы в чек-листе.

### Правила владения файлами (File Ownership)
- **Не ломать (stdlib-контур):** `core/molecule.py`, `core/elements.py`, `core/reactions.py`, `core/constants.py`, `core/biopolymers.py` должны оставаться рабочими на чистом Python 3.12+ stdlib без импорта `rdkit`/`astropy`/`scipy`.
- **Новые директории:** `core/adapters/` (Python Sci-мосты), `lean/` (Lake-проект Lean 4).

### Срезы реализации (1 Slice = 1 PR)

#### `[x]` Slice 1A — Canonical IR (`chemlab.ir/v1`) (#62)
- **Ветка:** `feat/rfc-0001-canonical-ir`
- **Файлы:** `core/ir.py`, `core/export_ir.py`, `core/test_ir.py`
- **Что сделать:** обернуть текущие `--json` выходы (`molecule`, `reaction`, `biopolymer`, `constants`, `particles`) в конверт `chemlab.ir/v1` с `primary` и пустым `enriched`.
- **Acceptance:** `python3 core/export_ir.py --out core/ir-dist/all.json` генерирует валидный бандл для всех записей; `bun run test` зелёный.

#### `[x]` Slice 1B — Sci-контур и `rdkit_bridge` (#63)
- **Ветка:** `feat/rfc-0001-rdkit-bridge`
- **Файлы:** `pyproject.toml`, `core/adapters/__init__.py`, `core/adapters/rdkit_bridge.py`, `core/test_rdkit_bridge.py`, опциональный флаг/хук в `core/export_catalog.py`
- **Что сделать:** `primary IR → Chem.RWMol → ETKDGv3/MMFF94 3D + Gasteiger + SSSR`, сверка формулы/массы/валентностей с `primary`; при наличии данных передавать 3D-координаты в `catalog-data.json` для `src/chemlab3d/`.
- **Acceptance:** сверка всех 101 молекул `inorganic.yml` + `organic.yml` + `farm.yml` без расхождения формул; `bun run test && bun run typecheck`.

#### `[x]` Slice 2A — Каркас Lean 4 и статические теоремы
- **Ветка:** `feat/rfc-0001-lean4-proofs`
- **Файлы:** `lean/lean-toolchain`, `lean/lakefile.toml`, `lean/Chemlab/Dimensions.lean`, `lean/Chemlab/Reactions.lean`, `lean/Chemlab/Math.lean`
- **Что сделать:** чистый Lean 4 (без Mathlib); доказать алгебру размерностей СИ (`Fin 7 → Int`), сохранение атомов/заряда при балансе реакций и телескопическое сглаживание выбросов из `core/math.md`.
- **Acceptance:** `cd lean && lake build` завершается с кодом 0 без `sorry`.

#### `[x]` Slice 2B — Исполняемый верификатор `chemlab-verify` и CI
- **Ветка:** `feat/rfc-0001-lean4-verify-ci`
- **Файлы:** `lean/Chemlab/Verify.lean`, `lean/Main.lean`, `.github/workflows/ci.yml`
- **Что сделать:** CLI `chemlab-verify --ir core/ir-dist/all.json` на `Lean.Data.Json`, проверяющий молекулы, реакции, биополимеры и консистентность `primary` vs `enriched`; добавить джобы `sci-adapters` и `lean-verify` в CI.
- **Acceptance:** `chemlab-verify` проходит на полном экспорте `core/ir-dist/all.json` и падает на негативных фикстурах (дисбаланс атомов/зарядов, битые индексы связей).

#### `[x]` Slice 3A — Расширение DSL (заряды, радикалы, $E/Z$) (#66)
- **Ветка:** `feat/rfc-0001-dsl-charges-ez`
- **Файлы:** `core/syntax.md`, `core/molecule.py`, `core/test_molecule.py`
- **Что сделать:** поддержать формальные заряды (`[na+1]`, `[cl-1]`, `[so4-2]`), радикалы и $E/Z$-маркеры без поломки существующих 101 записей.
- **Acceptance:** все существующие тесты проходят + новые тесты на ионы/E-Z + `chemlab-verify`.

#### `[ ]` Slice 3B — Доменные Sci-мосты (`astropy`, `viennarna`, `biopython`, `thermo`, `scipy`, `particle`)
- **Ветка:** `feat/rfc-0001-domain-bridges` (можно бить на отдельные PR по доменам)
- **Файлы:** `core/adapters/*_bridge.py` + тесты сверки оракулов
- **Что сделать:** реализовать мосты из таблицы §6.2, включая ADME/Lipinski-дескрипторы для фармы (`rdkit_bridge`), и связать с задачами Epics 2–9 в `TODO.md`.
- **Acceptance:** cross-oracle тесты зелёные, `chemlab-verify` подтверждает инварианты `enriched` IR.

#### `[ ]` Slice 4A — Вращение по узлам белков и подсказки для биохимиков (`src/chemlab3d/` + `peptides.py`)
- **Ветка:** `feat/rfc-0001-protein-torsions`
- **Файлы:** `core/peptides.py` (экспорт атомной цепи + торсионных узлов `φ, ψ, ω, χ₁`), `src/chemlab3d/torsion.ts`, `src/chemlab3d/viewer.ts`, `src/chemlab3d/main.ts`, `core/motion.test.ts` (или `torsion.test.ts`)
- **Что сделать:**
  - поворот поддерева `T_v` вокруг оси связи `(b, c)` по формуле Родригеса/кватерниону с сохранением всех длин связей и валентных углов;
  - интерактивные подсказки в UI для биохимиков: мини-карта Рамачандрана `(φ, ψ)` с зонами α-спирали / β-листа / Pro / Gly, детектор стерических столкновений (clash-подсветка по VdW-радиусам), планарность пептидной связи `ω ≈ 180°`, пресеты ротамеров боковых цепей `χ₁` (`−60°, +60°, 180°`) и индикатор потенциальных H-связей остова (`i → i+4`).
- **Acceptance:** длина любой связи до и после поворота узла инвариантна в пределах `1e-6 Å`, карта Рамачандрана и clash-детектор обновляются в реальном времени, `bun run test && bun run typecheck && bun run build`.

