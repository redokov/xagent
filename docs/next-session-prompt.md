Ты работаешь в проекте C:/MyProjects/1cDevTry/ — расширение 1С:Документооборот `neurodoc-summary`.
База: dev_neirodoc_x на localhost, пользователь Администратор, пароль пустой.
Платформа 1С: 8.5.4.1683, бинарник в C:\Program Files\1cv8\8.5.4.1683\bin\ibcmd.exe и 1cv8.exe.

═══════════════════════════════════════════════════════════════════
СОСТОЯНИЕ НА НАЧАЛО СЕССИИ (Фазы 0–2 УЖЕ ВЫПОЛНЕНЫ)
═══════════════════════════════════════════════════════════════════

Фаза 0 (артефакты) и Фаза 1 (правки) и Фаза 2 (валидация + загрузка) завершены:
- `docs/1c-meta-rules.md`, `docs/1c-known-modules.md`, `docs/standards/README.md` созданы.
- `scripts/apply_bsl_edits.py`, `scripts/pre_load_validate.py`, `scripts/build_cyrillic.py`, `scripts/delete_ext.py` созданы и валидируются.
- `docs/tasks/task-01..task-08.md` существуют.
- `python3 scripts/pre_load_validate.py` → `All CFE XML validated OK` (exit 0).
- `cfe-validate.ps1` → 0 errors, 3 warnings (порядок типов, неблокирующие).
- `db-load-xml.ps1 ... -UpdateDB` → "Load completed successfully" (log пустой, без silent rejections).
- Правки из code-review.md (C-1..C-6, T3/T4/T5/T7/T11) уже применены в рабочей копии (uncommitted).
- Применённые правки Phase 1: task-05 (Privileged False перед Возврат Результат) — единственная реальная правка этой фазы, остальные — verification-only.
- Task-04 агент оставил баг (НСтр вокруг Лев(Строка(...),10000)) — откачено вручную.

═══════════════════════════════════════════════════════════════════
ОБЯЗАТЕЛЬНО К ЧТЕНИЮ В НАЧАЛЕ СЕССИИ
═══════════════════════════════════════════════════════════════════

Прочитай (по одному разу, без повторов):
1. C:/Users/r.edokov/.pi/agent/AGENTS.md — глобальные правила (token-efficiency, кириллица, helper-scripts).
2. C:/Users/r.edokov/.pi/agent/skills/token-efficient-workflow/SKILL.md — pre-agent checklist, per-task budgets, 2-attempt stop rule, anti-stuck.
3. C:/Users/r.edokov/.pi/agent/skills/1c-cyrillic-safe-ops/SKILL.md — кириллица и `scripts/build_cyrillic.py`.
4. C:/MyProjects/1cDevTry/docs/agent-execution-plan.md — план фаз 0–4.
5. C:/MyProjects/1cDevTry/docs/agent-execution-plan.md — секция "Token-budget & Cyrillic rules" (в конце файла) — это project-local override.
6. C:/MyProjects/1cDevTry/docs/test-plan.md — карта тест-кейсов для Фазы 3.

═══════════════════════════════════════════════════════════════════
КЛЮЧЕВЫЕ ПРАВИЛА (нарушение = re-roll)
═══════════════════════════════════════════════════════════════════

1. **Verification-only не делегировать.** Перед запуском агента проверь состояние сам через grep / pre_load_validate.py. Если задача уже применена — верни отчёт без агента.
2. **Inline кириллица в bash/powershell/Python — НЕЛЬЗЯ.** Используй `scripts/build_cyrillic.py` (verified builders для Администратор, имя расширения, имя бизнес-процесса). Для новых строк — `from_index_sequence()` с verify-against-reference.
3. **Helper-scripts первый, inline — последний.** Если что-то делаешь 2+ раза — пиши `scripts/<verb>_<noun>.py` с ASCII-контентом (через write tool), импортируй из него.
4. **Перед загрузкой расширения в БД** — `python3 scripts/pre_load_validate.py`. Если exit ≠ 0 — откати шаг через `git checkout -- <file>` и перезапусти с явной диагностикой.
5. **2-attempt stop rule.** Если ошибка повторилась дважды — СТОП, перечитай ошибку в её родном языке (русский для 1С), переклассифицируй (operation vs prerequisite: auth / lock / namespace), спроси пользователя короткой формулировкой (2–3 предложения).
6. **`***` в выводе утилит 1С — redaction, не literal.** В ps1 echo видишь `/N***` → реальный аргумент `/N"Администратор"` (через `build_user()`).
7. **Стандарты ИТС уже не скачиваем** — `docs/standards/README.md` содержит сводку. Если нужен PDF — спроси пользователя.

═══════════════════════════════════════════════════════════════════
ЗАДАЧА: ФАЗЫ 3 И 4
═══════════════════════════════════════════════════════════════════

Сделай **только Фазу 3 и Фазу 4** из agent-execution-plan.md. Не возвращайся к Фазам 0–2.

═══════════════════════════════════════════════════════════════════
ФАЗА 3 — ТЕСТЫ
═══════════════════════════════════════════════════════════════════

Сначала создай `docs/tasks/task-09..task-12.md` по образцу из существующих `task-08.md` (1–3 КБ на файл, формат: Что сделать / Файл / Точные правки / Чем делать / Проверка / Что вернуть). Учти, что для тестов потребуется mock LLM (`tests/mock_llm_server.py` уже существует) и Vanessa-ADD для feature-файлов.

### 3.1 — Один E2E feature (task-09)

**Агент:** `vanessa-author`.
**Что сделать:** Написать `tests/features/01-basic-docx.feature` — сценарий «согласование с .docx → резюме → уведомление».
**Вход:** прочитай skill `vanessa-author` целиком + `docs/test-plan.md` §1.
**Выход:** один .feature-файл + список связанных step-definition (если требуются кастомные шаги — положи их в `tests/features/step_definitions/`).
**Проверка:** `vrunner --settings ./tools/vrunner.json --feature tests/features/01-basic-docx.feature --dry-run` (или эквивалент dry-run из skill).

### 3.2 — Поднять mock и прогнать feature (task-10)

**Агент:** `general-purpose` (или самостоятельно).
**Что сделать:**
1. Поднять `python3 tests/mock_llm_server.py` в фоне (порт 8004 / 11434 — посмотри в `tests/mock_llm_server.py`).
2. Проверить, что `НейроРезюмеNeuronirURL` и `НейроРезюмеOpenAIURL` указывают на mock (если нет — поправить через `apply_bsl_edits.py`, НЕ через edit/write с кириллицей).
3. Запустить feature через `vrunner`.
4. Захватить stderr/stdout целиком.
**Проверка:** feature проходит, в журнале регистрации `dev_neirodoc_x` появились записи `НейроРезюме.Сервер`.
**Что вернуть:** exit code, ссылку на лог-файл (положи в `tests/logs/run-01.log`).

### 3.3 — Тиражировать шаблон (task-11)

**Агент:** `vanessa-author`.
**Что сделать:** На основе шаблона из task-09 написать ещё 4–5 feature:
- `02-two-versions.feature` — две версии файла (предыдущая + текущая).
- `03-empty-file.feature` — пустой .docx (или `.txt`), обработка не падает.
- `04-no-file.feature` — согласование без прикреплённого файла → статус SKIPPED.
- `05-llm-error.feature` — mock возвращает 500 / timeout → статус ERROR, в реквизит `Ошибка` записывается `ОбработкаОшибок.ПодробноеПредставлениеОшибки(...)`.
- `06-large-file.feature` — большой файл (>1 МБ), обработка завершается с разумным временем.
**Выход:** 5 feature-файлов + лог dry-run.

### 3.4 — Прогнать все feature через vrunner (опц.)

Если время/токены позволяют: запустить все 5 фич, собрать отчёт. Если нет — оставить прогон на Фазу 4.

═══════════════════════════════════════════════════════════════════
ФАЗА 4 — ФИНАЛИЗАЦИЯ
═══════════════════════════════════════════════════════════════════

### 4.1 — Git commit (task-12)

**Агент:** `general-purpose` (или самостоятельно).
**Что сделать:**
1. `git status` + `git diff --stat` — что вошло в коммит.
2. `git add -A`.
3. `git commit -m "T1-T11 (Фазы 0–3): см. docs/agent-execution-plan.md"` — один общий коммит по фазе (или несколько по phase — на твоё усмотрение, но не коммить чужие uncommitted изменения без явного запроса).
4. Покажи `git log --oneline -5`.
**Что НЕ делать:** не пушить в remote без явной команды пользователя.

### 4.2 — Итоговый отчёт

Краткий отчёт (≤300 слов):
- Какие .feature-файлы созданы, какие прошли / какие упали.
- Сколько feature прошло из test-plan.md §1 (дымовые).
- Какие gotchas встретились в Фазе 3 и как решены.
- Какие helper-scripts добавились в `scripts/` для следующих сессий.
- Git state (commit hash, что вошло).

═══════════════════════════════════════════════════════════════════
TOKEN BUDGETS (per-task, soft)
═══════════════════════════════════════════════════════════════════

| Task                | Budget  | Method                         |
|---------------------|---------|--------------------------------|
| 3.1 single feature  | ~10K    | `vanessa-author` agent         |
| 3.2 mock + run      | ~8K     | self (run scripts)             |
| 3.3 4–5 features    | ~15K    | `vanessa-author` agent         |
| 3.4 run all         | ~5K     | self (vrunner)                 |
| 4.1 commit          | ~2K     | self (git)                     |
| 4.2 report          | ~1K     | self (write report)            |

Если какая-то задача превышает свой budget в 2x — СТОП, спроси пользователя.

═══════════════════════════════════════════════════════════════════
ОСТАНОВИСЬ после Фазы 4 (commit + отчёт). Не начинай никаких
новых работ — следующая сессия определит следующий шаг.
═══════════════════════════════════════════════════════════════════
