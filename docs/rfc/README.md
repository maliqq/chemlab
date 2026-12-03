# RFC Handoff Protocol (Design → DeepSeek Implementation)

Этот документ задаёт стандартную схему передачи архитектурных решений из RFC в реализацию (включая работу агентов вроде DeepSeek и создание GitHub Epics / Issues).

---

## 1. Жизненный цикл RFC

Каждый файл в `docs/rfc/NNNN-slug.md` имеет заголовок `Status`:

| Статус | Значение | Кто переводит |
|---|---|---|
| `Draft` | Идея и архитектура обсуждаются | Автор RFC |
| `Ready for Handoff` | Контракт и срезы (Slices) готовы к передаче в разработку (обычно в PR с RFC) | Автор / ревьюер |
| `In Progress` | DeepSeek / разработчик открыл PR по первому срезу | Исполнитель |
| `Implemented` | Все срезы из секции Handoff смержены в `main`, проверки зелёные | Исполнитель |
| `Superseded` | Заменено новым RFC | Автор RFC |

---

## 2. Обязательный блок `Handoff` в каждом RFC

Чтобы агент-исполнитель (DeepSeek) мог без догадок подхватить RFC, документ обязан содержать секцию **`Handoff для имплементации`**:

1. **Implementation Slices** — разбиение на небольшие PR-срезы (1 срез = 1 PR = 1–4 новых/изменяемых файла).
2. **File Ownership** — точный список файлов, которые создаются или изменяются в срезе, и файлов, которые **нельзя ломать** (например, stdlib-контур `core/molecule.py`).
3. **Acceptance Criteria** — конкретные тесты и команды проверки (`bun run test`, `bun run typecheck`, `bun run build`, `lake build`, `chemlab-verify`).
4. **Epic / Issue Mapping** — связь с задачами в `TODO.md` / GitHub Issues.

---

## 3. Протокол подхвата для DeepSeek (Pickup Loop)

При работе над новым RFC DeepSeek следует этому порядку:

```text
[1. Найти RFC со статусом Ready for Handoff / In Progress]
                         │
                         ▼
[2. Создать/сверить GitHub Epic и Issues из TODO.md + срезов RFC]
                         │
                         ▼
[3. Взять следующий незакрытый Slice (по порядку зависимостей)]
                         │
                         ▼
[4. Создать PR-ветку: feat/rfc-NNNN-slice-X (правило AGENTS.md)]
                         │
                         ▼
[5. Реализовать срез + unit/contract-тесты, обновить статус/чек-лист в RFC]
                         │
                         ▼
[6. Прогнать bun run test && bun run typecheck && bun run build (+ Lean/Sci)]
                         │
                         ▼
[7. Открыть PR с ссылкой на Epic/Issue и RFC-срез]
```

### Жёсткие инварианты (Guardrails) при имплементации
- **DSL — источник истины:** не заменять `chemlab`-синтаксис на SMILES/PDB в YAML.
- **Изоляция зависимостей:** базовый Python stdlib (`core/molecule.py`, `core/reactions.py`, `core/constants.py`, `core/biopolymers.py`) не должен требовать `rdkit`, `astropy` или `lean` для обычного `bun run test`.
- **Один срез — один PR:** не смешивать в одном PR изменение DSL, подключение тяжёлой sci-библиотеки и перестройку фронтенда.
- **Git-гигиена (`AGENTS.md`):** не пушить реализацию напрямую в `main`, закрывать/удалять ветки после мержа.
