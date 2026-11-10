# Tasks: code-review-fixes-2026-11-08

> Status: Approved
> Requirements: `requirements.md`
> Design: `design.md`
> Источник находок: `docs/review/code-review-2026-11-08.md`
> Правило: задачи подготовлены для будущего запуска; реализация до явной команды пользователя не выполняется.

## Requirement Coverage

| Requirement | Tasks |
|---|---|
| FR-001–FR-003, NFR-001 | T1 |
| FR-004–FR-006 | T2 |
| FR-007, NFR-002 | T3 |
| FR-008–FR-009 | T4 |
| FR-010–FR-012, NFR-003–NFR-006 | T5, T6 |

## Design Coverage Check

| Requirement group | Design section | Status |
|---|---|---|
| Security/form | §2.1 | Pass (draft; needs approval) |
| BP notification | §2.2 | Pass (draft; needs approval) |
| Queue state | §2.3 | Pass (draft; needs approval) |
| URL/monitoring | §2.4–2.5 | Pass (draft; needs approval) |
| Verification | §5 | Pass (draft; needs approval) |

## Implementation Readiness Check

| Check | Status | Notes |
|---|---|---|
| Must Have requirements have tasks | Pass | T1–T4 cover FR-001–FR-010 |
| Tasks map to requirements/design | Pass | Each task has explicit coverage |
| Critical questions answered | Pass | Q-001–Q-003 answered in requirements |
| Tasks have dependencies, AC, files, verification | Pass | See T1–T6 |
| Commands identified | Pass with manual UI gate | UI requires interactive session |
| Blocking design/requirements gaps | **BLOCKED** | requirements/design are drafts until user approval |

## Task Summary

| Task | Title | Priority | Estimate | Dependencies | Status |
|---|---|---:|---:|---|---|
| T1 | Секрет и безопасный контракт формы | P0 | 2–3 ч | none | pending |
| T2 | Перехватчик БП и безопасное уведомление | P0 | 1–2 ч | T1 | pending |
| T3 | Конкурентные переходы очереди | P0 | 2–3 ч | T1 | pending |
| T4 | Строгий URL и мониторинг SKIPPED | P1 | 1–2 ч | T1 | pending |
| T5 | Acceptance/regression тесты | P1 | 2–3 ч | T1–T4 | pending |
| T6 | Полный ночной гейт и отчёт | P0 | 2–4 ч | T5 | pending |

## Dependency Diagram

```mermaid
flowchart LR
    T1[T1: секрет и форма] --> T2[T2: перехватчик БП]
    T1 --> T3[T3: очередь]
    T1 --> T4[T4: URL/мониторинг]
    T2 --> T5[T5: тесты]
    T3 --> T5
    T4 --> T5
    T5 --> T6[T6: финальные гейты]
```

## Общий контракт субагента

- Прочитать `.ai/steering/*`, `requirements.md`, `design.md`, свой блок задачи и только необходимые исходники.
- Работать только в перечисленных файлах; не делать широких рефакторингов.
- Перед каждой правкой BSL/XML сохранить/проверить diff; кириллицу передавать файловыми инструментами.
- После правки вернуть не более 20 строк: изменённые файлы, AC, проверки и блокеры.
- Дописать решение и отклонения в `.ai/sdd/specs/003-code-review-fixes-2026-11-08/decisions.md`, а heartbeat — в `docs/unattended-2026-11-08/heartbeat.log`.
- При одинаковой ошибке два раза остановиться, классифицировать причину и записать BLOCKED; не выполнять деструктивных действий.

## Task T1: Секрет и безопасный контракт формы

**Priority:** P0  
**Estimate:** 2–3ч  
**Dependencies:** none  
**Covers:** FR-001–FR-003, NFR-001  
**Status:** pending

### Overview

Устранить передачу OpenAI-ключа в клиентскую форму и прямое небезопасное переключение привилегий. Сохранить возможность безопасно ввести/изменить ключ и проверить подключение, не возвращая сохранённый секрет.

### Files

- `src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form.xml` — удалить/заменить bind к сохранённому секрету; не ломать UX команды.
- `src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки/Ext/Form/Module.bsl` — серверный save/check contract и безопасное восстановление режима.
- `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl` — privileged helper only where necessary.
- `src/cfe/neurodoc-summary/Constants/НейроРезюмеOpenAIKey.xml` — проверить/исправить защитное свойство, если это совместимо с round-trip.
- `src/cfe/neurodoc-summary/Roles/НейроРезюмеСогласования_ОсновнаяРоль/Ext/Rights.xml` — не возвращать Read/View на ключ.

### Work

- [ ] Удалить чтение существующего ключа в `ПриСозданииНаСервере`; форма должна знать только «ключ задан»/безопасную маску.
- [ ] Проверка подключения должна читать ключ только на сервере и возвращать безопасный результат.
- [ ] Сохранение нового ключа должно иметь гарантированное восстановление исходного privileged mode.
- [ ] Согласовать команду «оставить существующий ключ» без передачи старого значения клиенту.
- [ ] Добавить/обновить UI/серверный тест контракта.

### Acceptance Criteria

- [ ] grep/ручная проверка: нет присваивания сохранённого ключа реквизиту формы при создании.
- [ ] Секрет не присутствует в возвращаемой структуре результата проверки и логах.
- [ ] Открытие формы и сохранение настроек работают с валидными данными.
- [ ] XML проходит round-trip без REAL diff.

### Verification

- [ ] `python scripts/pre_load_validate.py`
- [ ] `python C:/MyProjects/PiPack/skills/1c/bsl-ls/scripts/bsl_balance_check.py src/cfe/neurodoc-summary`
- [ ] MCP `bsl-ls_bsl_analyze` по изменённым каталогам
- [ ] round-trip + `scripts/compare_dump_dirs.py`
- [ ] `00-ui.feature`, `07-ui-settings.feature` — только при интерактивной сессии; иначе `SKIPPED:GUI`

## Task T2: Перехватчик БП и безопасное уведомление

**Priority:** P0  
**Estimate:** 1–2ч  
**Dependencies:** T1  
**Covers:** FR-004–FR-006  
**Status:** pending

### Files

- `src/cfe/neurodoc-summary/BusinessProcesses/Согласование/Ext/ObjectModule.bsl`
- `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl` — только если требуется безопасный helper/log.

### Work

- [ ] Убрать privileged mode вокруг всего метода либо завернуть его в гарантированное восстановление исходного состояния.
- [ ] Исправить проверки результата «Ознакомиться» на `РезультатСогласованияПоЗадаче`.
- [ ] В пустом catch оставить уведомление рабочим, но записывать безопасное предупреждение в ЖР с ссылкой на задачу; не писать тело/PII.
- [ ] Сохранить поведение типового результата для всех ветвей маршрута.

### Acceptance Criteria

- [ ] ранний `Возврат` и исключение не оставляют privileged mode включённым;
- [ ] три исхода результата «Ознакомиться» отображаются корректно;
- [ ] ошибка резюме не ломает уведомление и появляется в безопасном ЖР-событии;
- [ ] баланс процедур/функций не нарушен.

### Verification

- [ ] pre-load, balance check, bsl-ls
- [ ] серверный тест уведомления/ошибки, либо документированная manual probe
- [ ] smoke/regression feature

## Task T3: Конкурентные переходы очереди

**Priority:** P0  
**Estimate:** 2–3ч  
**Dependencies:** T1  
**Covers:** FR-007, NFR-002  
**Status:** pending

### Files

- `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl`
- `src/cfe/neurodoc-summary/DataProcessors/НейроРезюмеМониторинг/Forms/Форма/Ext/Form/Module.bsl` — только отображение/контракт, если потребуется.
- `tests/features/10-ut-01-02-queue.feature` и новый узкий feature при необходимости.

### Work

- [ ] Унифицировать операции `ОбновитьСтатус`, `ПовторитьОбработкуЗадачи`, `ПропуститьЗадачу`, финализации и retry под lock → reread → validate → write.
- [ ] Не держать блокировку во время HTTP и не перезаписывать финальный статус устаревшим набором.
- [ ] Сохранить retry/backoff/claim предыдущей реализации.
- [ ] Добавить проверку конкурентного сценария доступными серверными средствами; GUI не требуется.

### Acceptance Criteria

- [ ] повторная постановка идемпотентна;
- [ ] ручной repeat/skip не затирает более новое финальное состояние без явного разрешения;
- [ ] исключение не оставляет `PROCESSING` без retry/error;
- [ ] существующие `07-dedup`, `05-llm-error`, `09-retry-error` не регрессируют.

### Verification

- [ ] pre-load, balance check, bsl-ls
- [ ] `scripts/run_snippet.py` для двух последовательных/конфликтующих операций
- [ ] целевые Vanessa server features: `00-smoke`, `07-dedup`, `05-llm-error`, `09-retry-error`

## Task T4: Строгий URL и мониторинг SKIPPED

**Priority:** P1  
**Estimate:** 1–2ч  
**Dependencies:** T1  
**Covers:** FR-008–FR-009  
**Status:** pending

### Files

- `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl`
- `src/cfe/neurodoc-summary/DataProcessors/НейроРезюмеМониторинг/Forms/Форма/Ext/Form/Module.bsl`
- точечные tests/features при необходимости.

### Work

- [ ] Разбор URL возвращает invalid для пустого host, неизвестной схемы, нечислового/вне диапазона порта.
- [ ] Заданный невалидный URL не заменяется fallback URL; внешний запрос не создаётся.
- [ ] Сохранить HTTP только для localhost/127.* и HTTPS для внешних сервисов.
- [ ] Добавить `SKIPPED` в сводку и строку мониторинга.

### Acceptance Criteria

- [ ] внешний HTTP и невалидный порт дают управляемую ошибку до HTTP;
- [ ] localhost HTTP и внешний HTTPS продолжают работать;
- [ ] `SKIPPED` виден в серверной сводке и форме.

### Verification

- [ ] pre-load, balance check, bsl-ls
- [ ] smoke + URL/transport tests
- [ ] мониторинг UI при интерактивной сессии; иначе `SKIPPED:GUI`

## Task T5: Acceptance/regression тесты

**Priority:** P1  
**Estimate:** 2–3ч  
**Dependencies:** T1, T2, T3, T4  
**Covers:** FR-010–FR-012, NFR-003–NFR-006  
**Status:** pending

### Files

- `tests/features/` — только новые узкие сценарии и актуализация существующих контрактов.
- `scripts/run_all.py` — только если необходимы свежие логи/исключения.
- `docs/test-plan.md` — при добавлении acceptance-сценариев.

### Work

- [ ] Добавить/актуализировать сценарий безопасной формы без раскрытия ключа.
- [ ] Добавить сценарий уведомления с маршрутом «Ознакомиться» и безопасным catch.
- [ ] Проверить retry/dedup/PII/large-file регресс.
- [ ] Не считать известный `05-ui-e2e-multi` новым дефектом без доказательства связи.

### Acceptance Criteria

- [ ] все новые сценарии имеют наблюдаемые assertions;
- [ ] PII отсутствуют в LLM payload, а ключ отсутствует в клиентских/логовых артефактах;
- [ ] серверные тесты проходят без новых FAIL;
- [ ] UI-сценарии имеют явный статус `PASS` или `SKIPPED:GUI`.

### Verification

- [ ] target server features
- [ ] `scripts/parse_va_results.py` только по свежим логам
- [ ] full `python scripts/run_all.py` после загрузки

## Task T6: Полный ночной гейт и отчёт

**Текущий статус:** PARTIAL — исходники проверены и серверный регресс PASS; UpdateDBCfg/round-trip требуют отдельного подтверждения.

**Priority:** P0  
**Estimate:** 2–4ч  
**Dependencies:** T5  
**Covers:** NFR-003–NFR-006  
**Status:** pending

### Files

- `docs/unattended-2026-11-08/prompt.md` — инструкция ночного запуска.
- `docs/unattended-2026-11-08/heartbeat.log` — прогресс.
- `docs/unattended-2026-11-08/final-report.md` — итог.
- `.ai/sdd/specs/003-code-review-fixes-2026-11-08/decisions.md` — решения/отклонения.
- `.ai/sdd/handoff/sdd-brief.md`, `.ai/sdd/INDEX.md` — обновление после завершения.

### Work

- [ ] Выполнить pre-load → balance → bsl-ls в полном контексте.
- [ ] Загрузить CFE в тестовую ИБ штатным скриптом, выполнить UpdateDBCfg и `rz_toggle`.
- [ ] Выполнить round-trip после структурных правок; REAL diff — blocker.
- [ ] Выполнить серверный регресс и UI-гейты только в интерактивной сессии.
- [ ] Сформировать финальный отчёт с evidence, отклонениями и known flakes.
- [ ] Не делать commit/push и не снимать/взводить billing-флаг без явной инструкции запускающей ночной сессии.

### Acceptance Criteria

- [ ] каждый выполненный task имеет доказательства гейтов;
- [ ] нет новых high/critical findings;
- [ ] известные ограничения и `SKIPPED:GUI` явно отражены;
- [ ] рабочее дерево и статус SDD отражают фактическое состояние.

### Verification

- [ ] `python scripts/pre_load_validate.py`
- [ ] `bsl_balance_check.py`
- [ ] MCP `bsl-ls_bsl_analyze`
- [ ] штатный `db-load-xml` + `UpdateDBCfg` + `rz_toggle`
- [ ] `scripts/compare_dump_dirs.py`
- [ ] `python scripts/run_all.py`

## Completion Rules

- До явного подтверждения пользователя все артефакты остаются draft, код не меняется.
- После утверждения требований, design и tasks ночной промт может перевести `.status` в `implementation:in-progress` и запускать T1–T6 последовательно.
- Нельзя отмечать задачу DONE без команд, exit code, логов или явного `SKIPPED:GUI`.
- Деструктивные операции с базой запрещены.
