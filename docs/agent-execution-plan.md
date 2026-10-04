# План последовательного выполнения агентами (минимальный контекст)

## Цель

Каждый агент получает **только ту информацию, которой нет в артефактах** (ТЗ, шаблоны, индексы), и **ровно один раз** модифицирует свою зону. Никаких повторных разведок.

## Артефакты, которые создаются ДО запуска агентов

Эти артефакты делает ведущий агент (я) один раз перед запуском цепочки. После этого каждый агент читает только то, что относится к его задаче.

| Файл | Назначение |
|------|-----------|
| `docs/1c-meta-rules.md` | Шпаргалка по XML метаданных 1С (точные шаблоны) |
| `docs/1c-known-modules.md` | Имена/сигнатуры общих модулей ДОО и БСП |
| `docs/standards/` | Скачанные PDF стандартов v8std №498/499/748, разделы 31/33/35 |
| `scripts/apply_bsl_edits.py` | Утилита безопасных правок BSL/XML в UTF-8 |
| `scripts/pre_load_validate.py` | Валидация XML перед загрузкой |
| `docs/tasks/` | Папка с ТЗ на каждый этап (по одному .md на агента) |
| `docs/code-review.md` | Уже существует — карта замечаний C-1..C-6, W-1..W-12 |

Каждое ТЗ для агента содержит:
1. Точную ссылку на исходный файл (относительный путь)
2. Точный фрагмент файла для замены (если нужно)
3. Шаблон XML из `1c-meta-rules.md` (если добавляется атрибут)
4. Имя метода из `1c-known-modules.md` (если вызывается БСП-метод)
5. Ожидаемый результат (что должно появиться в файле)
6. Команду проверки

Это **1-3 КБ** на агента, вместо 30 КБ перечитывания.

## Принципы экономии контекста

1. **Агент НЕ читает весь Module.bsl** — получает в ТЗ вырезку нужной процедуры + ссылку на файл:строку.
2. **Агент НЕ ищет структуру XML** — получает шаблон + указание, в какой `<Attribute>` вставить.
3. **Агент НЕ угадывает имена методов БСП** — получает точное имя из `1c-known-modules.md`.
4. **Агент НЕ ходит в браузер** — стандарты уже скачаны в `docs/standards/`.
5. **Агент возвращает только diff** — не пересказывает, что сделал.
6. **Агент делает одну задачу за запуск** — никаких «заодно ещё поправлю».

## Фазы

### Фаза 0. Подготовка артефактов (делаю я, 1 раз)

| # | Задача | Артефакт | Время |
|---|--------|----------|-------|
| 0.1 | Скачать стандарты v8std №498, №499, №748, разделы 31/33/35 | `docs/standards/*.pdf` или `.html` | 10 мин |
| 0.2 | Написать `1c-meta-rules.md` — точные шаблоны `<Attribute>`, `<Resource>`, `<Constant>`, `<EventSubscription.Source>`, `<ScheduledJob>`, `NumberQualifiers` | `docs/1c-meta-rules.md` | 15 мин |
| 0.3 | Написать `1c-known-modules.md` — модули ДОО/БСП с сигнатурами | `docs/1c-known-modules.md` | 15 мин |
| 0.4 | Написать `scripts/apply_bsl_edits.py` (Python + UTF-8) | `scripts/apply_bsl_edits.py` | 10 мин |
| 0.5 | Написать `scripts/pre_load_validate.py` (XML-парсер) | `scripts/pre_load_validate.py` | 10 мин |
| 0.6 | Составить `docs/tasks/task-NN-*.md` для каждого агента (8-10 файлов) | `docs/tasks/*.md` | 15 мин |

Суммарно: ~75 мин работы ведущего агента. После этого каждый агент тратит 1-3 КБ контекста.

### Фаза 1. Применение правок (по 1 агенту на задачу)

Агенты запускаются **последовательно** (не параллельно), потому что каждый следующий проверяет, что предыдущий не сломал общие файлы (Configuration.xml, Module.bsl).

| Шаг | Агент | Файл правки | ТЗ | Проверка |
|------|-------|-------------|-----|----------|
| 1.1 | `epf-builder` или `general-purpose` | `Configuration.xml` — добавить `<Constant>НейроРезюмеNeuronirURL</Constant>` в `<ChildObjects>` | `docs/tasks/task-01-config.md` | `pre_load_validate.py Configuration.xml` |
| 1.2 | `general-purpose` | `src/cfe/neurodoc-summary/EventSubscriptions/НейроРезюмеПередЗаписьюСогласования.xml` — `<Source>` заполнить | `docs/tasks/task-02-event-source.md` | `pre_load_validate.py` + grep на Source |
| 1.3 | `general-purpose` | `src/cfe/neurodoc-summary/InformationRegisters/НейроРезюмеСогласования.xml` — добавить `<Resource>Ошибка</Resource>` | `docs/tasks/task-03-register-error.md` | `pre_load_validate.py` |
| 1.4 | `general-purpose` | `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl` — серия мелких правок через `apply_bsl_edits.py` | `docs/tasks/task-04-module-fixes.md` | `pre_load_validate.py` всех XML; `diff` для BSL |
| 1.5 | `general-purpose` | `src/cfe/neurodoc-summary/BusinessProcesses/Согласование/Ext/ObjectModule.bsl` — снять привилегированный режим | `docs/tasks/task-05-object-module.md` | grep на `УстановитьПривилегированныйРежим(Ложь)` |
| 1.6 | `general-purpose` | `src/cfe/neurodoc-summary/ScheduledJobs/НейроРезюмеОбработкаОчереди/Ext/Schedule.xml` — создать с периодичностью 30 мин | `docs/tasks/task-06-schedule.md` | `xmllint` валидность |

### Фаза 2. Валидация и загрузка (1 агент)

| Шаг | Агент | Задача | ТЗ |
|------|-------|--------|-----|
| 2.1 | `cfe-validate` | Прогнать валидацию всех XML CFE, BSL-линтер | `docs/tasks/task-07-validate.md` |
| 2.2 | `general-purpose` | Загрузить расширение в `dev_neirodoc_x` через `db-load-xml` | `docs/tasks/task-08-load.md` |

### Фаза 3. Тесты (отдельные агенты)

| Шаг | Агент | Задача | ТЗ |
|------|-------|--------|-----|
| 3.1 | `vanessa-author` | Написать 1 E2E feature-файл: «согласование с .docx → резюме → уведомление» | `docs/tasks/task-09-vanessa.md` |
| 3.2 | `general-purpose` | Поднять `mock_llm_server.py`, прогнать feature через `vrunner` | `docs/tasks/task-10-run-feature.md` |
| 3.3 | `vanessa-author` | Тиражировать шаблон: 5 feature по кейсам из `test-plan.md` (без файла, с двумя версиями, с ошибкой LLM, с большим файлом, с пустым ответом) | `docs/tasks/task-11-vanessa-more.md` |

### Фаза 4. Финализация

| Шаг | Агент | Задача | ТЗ |
|------|-------|--------|-----|
| 4.1 | `general-purpose` | Git commit с осмысленным сообщением, ссылками на issues/таски | `docs/tasks/task-12-commit.md` |

### Фаза 5. Пост-E2E (после задачи 14: полный multi-участник E2E — VERDICT: PASS)

Порядок: 15 → 16 → 17; 18 независимо (можно параллельно с 17); 19 по желанию после 17.

| Шаг | Агент | Задача | ТЗ |
|------|-------|--------|-----|
| 5.1 | `general-purpose` | Естественная постановка в очередь: почему подписка BeforeWrite не ставит задачи при старте | `docs/tasks/task-15-subscription-queue.md` |
| 5.2 | `general-purpose` | Git commit итогов T14/T15 | `docs/tasks/task-16-commit.md` |
| 5.3 | `vanessa-author`/`general-purpose` | Санация фич 01–06 + сводный прогон (F04/F06) | `docs/tasks/task-17-features-suite.md` |
| 5.4 | `general-purpose` | Моки: старт/стоп-скрипты + совместимость пути с реальным neuronir | `docs/tasks/task-18-mocks-infra.md` |
| 5.5 | `vanessa-author` | UT-01..UT-11 из test-plan.md §2 | `docs/tasks/task-19-unit-tests.md` |

### Фаза 6. UI-канон E2E (сценарные тесты в режиме агента тестирования, БЕЗ серверного кода)

Порядок строго последовательный: 21 → 22 → 23. Все требуют GUI (TestClient) — PRE-FLIGHT вопрос об интерактивной сессии.

| Шаг | Агент | Задача | ТЗ |
|------|-------|--------|-----|
| 6.1 | `general-purpose` | UI-создание и старт согласования (2 исполнителя + .docx) только шагами TestClient | `docs/tasks/task-21-ui-e2e-create.md` |
| 6.2 | `general-purpose` | UI-верификация резюме (COMPLETED → «📋 Нейро-резюме…» в UI) + полный UI-E2E multi | `docs/tasks/task-22-ui-e2e-verify.md` |
| 6.3 | `general-purpose` | Тираж UI-канона, санация, сводный прогон, коммит T15–T23 | `docs/tasks/task-23-ui-suite-commit.md` |

## Шаблон ТЗ для агента

Каждое ТЗ — 1-3 КБ, формат:

```markdown
# Задача N: <название>

## Что сделать
<одно предложение>

## Файл
`<относительный путь>`

## Точные правки
<либо блок кода который заменить, либо шаблон для вставки>
<для XML — со ссылкой на `docs/1c-meta-rules.md#section-N`>
<для BSL — со ссылкой на `docs/1c-known-modules.md#module-N`>

## Чем делать
<Python-скрипт или ручной sed/awk>

## Проверка
<одна команда или один grep>

## Что вернуть
- список изменённых файлов
- результат проверки (exit code или вывод grep)
```

## Оценка экономии

| Подход | Контекст на задачу | Контекст суммарно на 12 задач |
|--------|--------------------|------------------------------|
| Текущий (как в прошлой сессии) | 30-50 КБ (перечитывает Module.bsl, ищет в XML, угадывает имена) | 400-600 КБ + 4 неудачные загрузки в БД |
| С артефактами и ТЗ | 2-5 КБ на агента | 30-60 КБ + 1 загрузка в БД |

Экономия: **~10x по токенам**, **~3-4x по времени** (нет итераций с угадыванием).

## Минимальный первый запуск (если времени мало)

Если запускать только Фазу 0 + минимальную Фазу 1 (без полного покрытия), хватит:

1. Сделать 0.2, 0.3, 0.4 (3 артефакта — ~40 мин).
2. Составить ТЗ только для 1.1, 1.2, 1.4, 2.1, 2.2 (5 ТЗ).
3. Запустить 5 агентов последовательно.
4. Результат: расширение валидно и загружено в базу.

Тесты — отдельной итерацией после стабилизации кода.

## Конкретное содержание каждого ТЗ (что в них писать)

### task-01-config.md (~500 байт)
- Файл: `src/cfe/neurodoc-summary/Configuration.xml`
- Найти: `<Constant>НейроРезюмеOpenAIURL</Constant>` в `<ChildObjects>`
- Перед ним вставить: `<Constant>НейроРезюмеNeuronirURL</Constant>`
- Проверка: `grep -c "Constant" Configuration.xml` = 5

### task-02-event-source.md (~700 байт)
- Файл: `src/cfe/neurodoc-summary/EventSubscriptions/НейроРезюмеПередЗаписьюСогласования.xml`
- Заменить `<Source>...</Source>` на:
  ```
  <Source>
      <v8:Type>cfg:BusinessProcessObject.Согласование</v8:Type>
  </Source>
  ```
- Ссылка: `1c-meta-rules.md#event-subscription-source`
- Проверка: `grep "BusinessProcessObject" <file>`

### task-03-register-error.md (~1 КБ)
- Файл: `src/cfe/neurodoc-summary/InformationRegisters/НейроРезюмеСогласования.xml`
- Вставить перед `</ChildObjects>` шаблон `<Resource>Ошибка</Resource>` из `1c-meta-rules.md#resource-string`
- Проверка: `pre_load_validate.py <file>` exit 0

### task-04-module-fixes.md (~3 КБ)
- Файл: `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl`
- Список из ~8 точечных правок (замены строк):
  - T4 (3 места): `HTTP = Новый HTTPСоединение(NeuronirURL);` → использовать `РазобратьURL(...)`
  - T5: добавить `НаборЗаписей.Прочитать();` перед `Количество()`
  - T6: все `ОписаниеОшибки()` → `ОбработкаОшибок.ПодробноеПредставлениеОшибки(ИнформацияОбОшибке())`
  - T3: удалить вызов `Пауза(1000)` и процедуру `Пауза`
  - T8: `Строка(Текст)` → `Лев(Строка(Текст), 10000)`
  - T11: обернуть `ПолучитьОбъект()` в `Попытка/Исключение`
  - T7: разделить `ОбновитьСтатус` (Ошибка в отдельный реквизит) и `ПолучитьРезюмеДляЗадачи`
- Каждая правка подаётся через `apply_bsl_edits.py` (JSON-список операций).
- Агент НЕ думает о содержимом — только применяет точечные замены.

### task-05-object-module.md (~600 байт)
- Файл: `src/cfe/neurodoc-summary/BusinessProcesses/Согласование/Ext/ObjectModule.bsl`
- Добавить `УстановитьПривилегированныйРежим(Ложь);` перед `Возврат Результат;` в конце функции.

### task-06-schedule.md (~700 байт)
- Файл (создать): `src/cfe/neurodoc-summary/ScheduledJobs/НейроРезюмеОбработкаОчереди/Ext/Schedule.xml`
- Содержимое — шаблон JobSchedule с `RepeatPeriodInDay="1800"`.
- Ссылка: `1c-meta-rules.md#schedule-xml`

### task-07-validate.md (~500 байт)
- Запустить `pre_load_validate.py` на всех XML CFE.
- Запустить bsl-linter если есть.
- Вернуть список ошибок (если есть).

### task-08-load.md (~700 байт)
- Команда: `powershell.exe -NoProfile -File C:/MyProjects/PiPack/skills/1c/db-load-xml/scripts/db-load-xml.ps1 -V8Path "C:\Program Files\1cv8\8.5.4.1683\bin" -InfoBaseServer "localhost" -InfoBaseRef "dev_neirodoc_x" -UserName "Администратор" -Password "" -ConfigDir "C:\MyProjects\1cDevTry\src\cfe\neurodoc-summary" -Mode Full -Extension "НейроРезюмеСогласования" -UpdateDB`
- Если ошибка — НЕ исправлять. Вернуть полный лог для ведущего агента.

### task-09-vanessa.md (~1 КБ)
- Прочитать skill `vanessa-author`.
- Написать `tests/features/01-basic-docx.feature` по шаблону из skill.
- Сценарий: создать согласование с `contract_v1.docx`, дождаться COMPLETED, проверить текст уведомления содержит «Изменения в договоре» (или похожее).

### task-10-run-feature.md (~800 байт)
- Запустить `mock_llm_server.py` в фоне.
- Запустить feature через `vrunner`.
- Захватить stderr/stdout, вернуть результат.

### task-11-vanessa-more.md (~1 КБ)
- На основе шаблона из task-09 тиражировать 5 feature: пустой файл, без файла, две версии, большие файлы, ошибка LLM.

### task-12-commit.md (~400 байт)
- `git add -A`, `git commit -m "T1-T12: ... (см. docs/agent-execution-plan.md)"`.

## Контроль качества между фазами

После каждого шага 1.x — ведущий агент запускает `pre_load_validate.py` (1-2 КБ). Если ошибка — откатывает шаг (`git checkout -- file`), переписывает ТЗ с указанием ошибки, запускает заново.

После шага 2.2 — ведущий агент читает лог загрузки (≤2 КБ). Если «Load completed successfully» — переходим к Фазе 3. Иначе — диагностика: какие из T1-T11 фактически не применились.

## Почему последовательно, а не параллельно

Параллельный запуск экономит wall-clock, но:
1. Все агенты пишут в разные файлы — конфликтов нет, можно параллелить.
2. **НО**: после параллельной правки нужно запустить `pre_load_validate` на всём дереве, и если 3 из 5 агентов сломали формат — диагностика сложнее.
3. Для 12 простых агентов wall-clock экономия ~30 сек, зато цена ошибки выше.

Компромисс: запустить параллельно шаги 1.1, 1.2, 1.3, 1.5, 1.6 (все пишут в разные файлы), а шаг 1.4 (Module.bsl) — отдельно последним, потому что он самый большой.

## Итого: одна команда на весь план (для будущей автоматизации)

Когда артефакты готовы, можно описать весь план в одном workflow-файле для `SubagentWorkflow`, где каждая фаза — `agent()` с конкретным ТЗ из `docs/tasks/`. Workflow сам прогонит валидации между фазами и вернёт финальный отчёт.

Сейчас же — запуск по 1 агенту за вызов.


---

## Token hygiene (task-23-token-tools, verified 2026-09-08)

Rules to stop the main token-burn sources (proven by session analysis of task 22):

1. **Help before action.** Platform API questions: first MCP `1c-syntax-helper`
   (find_1c_help / list_object_members) or `rac help <mode>`, THEN the live probe.
   No "method-name guessing" loops (RZ_META_NOT_FOUND, «РегистрСведений.РегламентныеЗадания"" - cost diagnostic cycles).
2. **Live BSL probes — one command:** `python scripts/run_snippet.py <file.bsl> [--tag T] [--ui]`.
   Writes a temp feature, runs it, prints VERDICT (scripts/parse_va_results.py) + all
   `Сообщить` lines; deletes the temp feature. Verified: valid probe → PASS with marker
   in first run; invalid call → FAIL with cause in first run (no re-roll loops).
3. **New VA steps — look them up first:** `docs/va-steps.md` (generated by
   `scripts/va_steps_index.py` from VA sources). Includes exact grammar for buttons by
   caption, trees, «стал равен» checks; tail of the file lists CONFIRMED-MISSING steps
   of VA 1.2.043 («содержит текст», «я вижу текст"".
4. **UI reconnaissance:** `scripts/window_shot.ps1` (window-only screenshot by PID,
   PrintWindow fullcontent; full-screen shots are FORBIDDEN "" PII). Form audit:
   `scripts/dump_form_elements.py`.
5. **Environment facts are a cache:** `docs/env-facts.md` "" UPDATE it, never re-probe
   (each fact has a date + evidence). Cluster/IB constants: §1; RZ behavior: §3.
6. **Batch probes:** one snippet may collect several facts (files + Сообщить markers);
   2-attempt rule still applies to each sub-question.

## Token-budget & Cyrillic rules (added after Phase 2)

These rules apply when continuing this project's work in any session.
They are also in the global skill `token-efficient-workflow` and
`1c-cyrillic-safe-ops`.

### Per-task token budgets

| Task                                        | Budget  |
|---------------------------------------------|---------|
| verification-only (already applied)         | 0       |
| single-file edit                            | ~3K     |
| multi-file edit                             | ~5–8K   |
| Module.bsl > 600 lines                      | ~8–12K  |
| db-load-xml.ps1 invocation                  | ~3–5K   |
| E2E / BDD feature                           | ~10–15K |

If a task exceeds its budget by 2x, STOP and ask the user.

### 2-attempt stop rule

If the same error appears twice in a row, do NOT retry. Reclassify:

1. Print the exact error bytes ().
2. Re-read the error in original language (Russian for 1C errors).
3. Is the operation failing, or its prerequisite (auth, lock, namespace)?
4. Ask the user with a 2–3 sentence summary.

### Cyrillic safety

- **Never** type inline Cyrillic in bash/powershell/Python string literals
  that get transported through the tool interface.
- Use `scripts/build_cyrillic.py` (verified builders for known strings)
  or read the string from a project file.
- For new strings: compute index sequence against the Cyrillic alphabet
  map (see `1c-cyrillic-safe-ops` skill) and verify against a reference.

### Helper scripts available

- `scripts/build_cyrillic.py` — Cyrillic builders for known strings.
- `scripts/apply_bsl_edits.py` — UTF-8 safe find/replace for BSL/XML.
- `scripts/pre_load_validate.py` — XML structural validation.
- `scripts/delete_ext.py` — designer /DeleteExtension via subprocess.

### Phase-3 / Phase-4 reminder

User said: stop after Phase 2. Phase 3 (tests) and Phase 4 (commit) require
a different context (running 1C server with TestClient, mock LLM, vrunner).
They are deferred to the next session.

### Gotchas hit in this session (Phase 0–2)

1. **db-load-xml does not overwrite the DB on conflict.** When the
   extension already exists and you pass `-UpdateDB`, the load is
   rejected. Workaround: run WITHOUT `-UpdateDB` first (refreshes file
   config), then WITH `-UpdateDB`. `/DeleteExtension` designer command
   either doesn't exist or requires interactive UI in this build.

2. **Designer /N Cyrillic auth**: `/NАдминистратор` (quoted). With empty
   password, do NOT pass `/P` — db-load-xml doesn't and it works. Built
   Cyrillic via `build_cyrillic.py` is bit-identical to the reference.

3. **Module.bsl `Лог` function**: standard #498 requires NStr(ru=…)
   for the event source string but NOT for the comment argument, which is
   just a string (already truncated to 10K). Do NOT wrap the Лев(Строка(...),
   10000) call in NStr() — that produces invalid BSL.

4. **pre_load_validate.py namespace bug**: `root.find('Configuration')`
   silently returns None because the root is in the MDClasses namespace.
   Fixed in this session: use `{http://v8.1c.ru/8.3/MDClasses}Configuration`.
   Without the fix, check #3 silently skipped and never validated constants.

5. **Tasks 01–04, 06 already applied in previous session** — verification
   only; do NOT re-run agents for them. Phase 2 task-05 (Privileged False)
   was the only actual edit needed in Phase 1.

## Phase-3 session gotchas (added after Phase 3 attempt)

6. **GUI IS AVAILABLE — always check first.** Confirmed in this session:
   `powershell.exe -NoProfile -File scripts/check_headless.ps1` → exit 0,
   `INTERACTIVE session=2`. Vanessa TestManager + TestClient, EPF `/Execute`,
   and Designer interactive commands ARE all runnable. Use `check_headless.ps1`
   from `1c-headless-capability` skill **before any Phase 3 attempt**. The
   20-minute failure loop on EPF launch was caused by skipping this check.

7. **Write tool + inline Cyrillic in bash heredoc is unreliable for paths.**
   "C:/MyProjects/1cDevTry/build/Форма/Ext/Module.bsl" via bash heredoc
   becomes mangled (\ufffd). Always use `glob.glob("**/*.bsl", recursive=True)`
   or `os.path.join` with glob-resolved root.

8. **Backslash in cmd paths causes tab-expansion.** `"\tests"` in cmd.exe
   becomes `\tests` literal but shell-interpreted as tab character. Use
   forward slashes: `C:/MyProjects/...`.

9. **Diagnose before retry.** When something fails twice, run
   `python3 scripts/diagnose.py <file> [<reference>]` BEFORE attempt 3.
   Prints byte hex + first mismatch against reference.

10. **Cyrillic index math error: index 16 = р lowercase (U+0440)**, not Р
    uppercase. Easy to confuse when building "Нейро" sequences. Inline
    literals with byte-verify are more reliable than index math.

11. **BP write events carry РежимЗаписи = Неопределено.** Business processes
    have no posting; typical DO signs BP BeforeWrite subscriptions as
    (Источник, Отказ). Guard `РежимЗаписи <> РежимЗаписиДокумента.Запись`
    rejects EVERY BP write (T15 root cause — proven by ЖР: Строка(РежимЗаписи)
    empty in 100% calls). Soften with `РежимЗаписи <> Неопределено`.

12. **ЖР text is the 5TH param of ЗаписьЖурналаРегистрации** (Метаданные is
    3rd, Данные 4th). Passing text as 3rd param silently drops it — event
    records appear with EMPTY comment (cost T15 a diagnostic cycle). Read ЖР
    via ВыгрузитьЖурналРегистрации (filter structure keys: ДатаНачала +
    Событие=массив) + scripts/jrn_summary.py; parse by record boundaries
    `<v8e:Event><v8e:Level>` — both record wrapper and event name are
    `<v8e:Event>` tags.

### Фаза 7. Закрытие T22 + продукт + регресс-инфраструктура (2026-09-09, ВЫПОЛНЕНО)

| Шаг | Что | Результат |
|------|-----|-----------|
| 7.1 | Двухклиентный UI-E2E `05-ui-e2e-multi.feature` (T22) | PASS (multi8/multi10); обходы: e1cib-список вместо дерева «Задачи мне», гиперссылка «Согласовано» на карточке ДействиеЗадачи, ИБ-логин «Федоров О.П. (директор)» |
| 7.2 | Откаты env-facts §7 по решению пользователя | РЗ уведомлений 600 с (сниппет rz_rollback); мёртвая `НастроитьРегламентноеЗадание` удалена (98c19a35) |
| 7.3 | Вариант (в) БЕЗ правок CFE: чисто-UI проверка резюме через автоформу регистра | multi10 PASS (742 с, пауза 660 с); замена серверного шага на UI-шаги (5ea560fc) |
| 7.4 | Продукт: подсистема «Нейро-резюме» → раздел с пунктом «Резюме согласований» | round-trip OK 28/28; UseOneCommand=false (иначе VA-шаг меню падает); ОГРАНИЧЕНИЕ: роль без прав (Rights.xml расширения не принят загрузчиком — 3 формата отклонены; эталон Rights.xml добыть из реального дампа роли с правами) |
| 7.5 | Сводный регресс одной командой | `scripts/run_all.py`: моки + fail-мок 11499 → сервер 01–06 + 10-ut-* → пре-чеки UI → UI 5 фич; валидирован 15/15 PASS |
| 7.6 | Гигиена демо-данных | `cleanup_demo_register.bsl`: 121 тестовая запись регистра + 34 уведомления удалены, демо-данные не тронуты |

Правило пайплайна после ЛЮБОГО UpdateDBCfg: deny on → load → deny off → **тоггл РЗ**
(`rz_toggle.bsl`) — иначе ОбработкаПроизошедшихБизнесСобытий замирает с накоплением
необработанных событий (симптомы/лечение: env-facts §3).

### Фаза 8.1–8.2. Закрыто ранее (права роли — вручную пользователем; баг «Ошибка» — З24)

### Фаза 8.3. Гигиена тестовых БП/задач — ВЫПОЛНЕНО 2026-10-04

| Шаг | Что | Результат |
|------|-----|-----------|
| 8.3 | Разовая чистка тестового мусора (`scripts/snippets/test_garbage_cleanup.bsl`, подтверждение пользователя получено) | 88 БП + 94 задачи + 81 запись регистра + 188 ДействийЗадачи + 22 уведомления удалены; демо-данные целы; контроль: инвентаризации = 0, серверный регресс 13/13 PASS на чистой базе |
| 8.4 | Документация + пуш | env-facts §6 (ловушки Прав/Формат), user-guide §5, коммиты |

Прочее из фазы 8 (запланированное ранее, но уже закрытое к 2026-10-04):
PRE-SANITIZE гейт в run_all (З26-систематика), e-mail админу при ERROR
(ОтправитьПисьмоАдминистратору + E2E-08 + SMTP-мок 2525), user-guide §5
приведён к реальным статусам. Открытых задач по расширению НЕТ.

| Шаг | Что | ТЗ |
|------|-----|-----|
| 8.1 | Права роли расширения (эталон Rights.xml из дампа роли ДО → раздел «Нейро-резюме» доступен обычным пользователям; UI-проба под Федоровым) | `docs/tasks/task-24-rights-and-bugfix.md` |
| 8.2 | Фикс бага «Ошибка» в ОбновитьСтатус + обновление контракта E2E-05 + серверный регресс | там же |
| 8.3 | Гигиена тестовых БП/задач в базе (только после подтверждения пользователя) | там же |
| 8.4 | Документация + пуш | там же |

Исключено пользователем: CI/ночные прогоны/задачи вокруг run_all (run_all.py
остаётся локальным ручным раннером).
