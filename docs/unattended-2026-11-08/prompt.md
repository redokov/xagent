# Ночной прогон: SDD 003 code-review-fixes-2026-11-08

Скопируй этот текст в новую/текущую pi-сессию после явного утверждения SDD-артефактов.

## Контекст и gate

Ты работаешь над `1cDevTry`, пользователь недоступен ночью. Сначала прочитай:

- `.ai/sdd/handoff/sdd-brief-003-code-review-fixes-2026-11-08.md`
- `.ai/sdd/specs/003-code-review-fixes-2026-11-08/{README,requirements,design,tasks,decisions}.md`
- `.ai/steering/{product,tech-stack,conventions}.md`
- `docs/review/code-review-2026-11-08.md`

Перед любым изменением кода проверь `.status`. Допустимый gate для реализации: `tasks:approved`. Если статус ниже — не исправляй код, запиши BLOCKED в heartbeat и остановись с отчётом.

## Автопродолжение

Оцени оставшуюся работу в 8–12 часах, то есть 4–6 двухчасовых billing windows. Если пользователь просил ночное выполнение и `PI_SESSION_FILE` доступен, взведи:

```bash
python C:/Tools/pi-billing-window/scripts/arm_cont_after_reset.py "$PI_SESSION_FILE" --repeat 6 --ttl 18
python C:/Tools/pi-billing-window/scripts/arm_cont_after_reset.py "$PI_SESSION_FILE" --check
```

Не редактируй arms JSON вручную. Если придёт сообщение `продолжи`, продолжай с последнего зафиксированного task, не начинай заново.

## Pre-flight GUI

До UI/видимого окна 1С задай один раз вопрос: «Сессия интерактивная? (RDP / console с видимым десктопом, где TestClient может открыть окно)?»

- Если интерактивная — можно выполнять UI-фичи.
- Если headless — серверные тесты выполняй, UI помечай `SKIPPED:GUI`, не называй это FAIL.

## Heartbeat и порядок

Создай/дополняй `docs/unattended-2026-11-08/heartbeat.log` каждые 2–5 минут, после каждого гейта и каждого task. Состояние сохраняй в `decisions.md` и в отчёте, а не только в чате.

Выполняй строго последовательно субагентами:

1. **T1 P0 — секрет и форма**
   - только `CommonForms/НейроРезюмеНастройки`, серверный helper, права/константа;
   - сохранённый OpenAIKey не загружается в реквизит формы;
   - проверка и запись ключа не возвращают секрет;
   - не расширять права обычной роли.
2. **T2 P0 — перехватчик БП**
   - безопасный privileged mode с восстановлением при normal/early-return/exception;
   - исправить `РезультатСогласованияПоЗадаче`;
   - safe ЖР warning вместо пустого catch.
3. **T3 P0 — очередь**
   - единый lock → reread → validate transition → write → commit для статусов;
   - HTTP вне блокировки;
   - сохранить retry/backoff/claim/dedup.
4. **T4 P1 — URL/мониторинг**
   - invalid scheme/host/port не fallback;
   - HTTP только localhost/127.*, внешний HTTPS;
   - `SKIPPED` в сводке и форме.
5. **T5 P1 — тесты**
   - точечные server/UI сценарии, не ломая существующие features;
   - PII/secret checks без записи секретов на диск.
6. **T6 P0 — финальные проверки**
   - full source validation, load/update, round-trip, server regression, UI if GUI;
   - отчёт `docs/unattended-2026-11-08/final-report.md`.

Один субагент получает одну задачу, scope fence и max_turns. Не запускать параллельные агенты на общем `Module.bsl`.

## Гейты после каждой правки

Для BSL/XML:

```text
python scripts/pre_load_validate.py
python C:/MyProjects/PiPack/skills/1c/bsl-ls/scripts/bsl_balance_check.py src/cfe/neurodoc-summary
MCP bsl-ls_bsl_analyze(src=<absolute changed directory>, severities=Error,Warning)
```

После структурной правки XML: загрузка в тестовую базу штатным проектным скриптом, обязательный `UpdateDBCfg`, затем `scripts/run_snippet.py scripts/snippets/rz_toggle.bsl`; после этого round-trip в новый dump и `scripts/compare_dump_dirs.py`.

Server regression: `python scripts/run_all.py`, итог только по свежим `tests/logs/va_1c_*.log` через `scripts/parse_va_results.py`. Если start_mocks не стартовал или runner не создал свежий лог — FAIL, старые логи не принимать.

## Правила безопасности

- Не выполнять RestoreIB/DumpIB/удаление расширения/данных/объектов.
- Не делать третью попытку после одной и той же ошибки дважды: классифицировать auth/namespace/builder/headless и записать решение.
- Не писать API-ключ, PII, HTTP payload или полное тело ошибки в ЖР, логи и heartbeat.
- Не менять завершённую `.ai/sdd/specs/002-code-review-fixes`.
- Если обнаружен gap требований/design — BLOCKED, не выдумывать решение.
- Commit/push — только если явная команда ночного запуска это разрешает; иначе оставить diff и отчёт.

## Финал

После всех выполнимых задач:

1. `docs/unattended-2026-11-08/final-report.md`: task, файлы, гейты, exit codes, отклонения, known flakes, `SKIPPED:GUI`, остатки.
2. Дописать `decisions.md`, heartbeat и `.ai/sdd/handoff/sdd-brief-003-code-review-fixes-2026-11-08.md`.
3. Не переводить `.status` в `implementation:done` без фактических evidence; review после ночи — отдельный шаг.
4. При завершении работы по согласованной ночной задаче снять billing-флаг через `--remove`; если потом появятся новые задачи — перевзвести его до их выполнения.
5. Вернуть пользователю краткий итог и остановиться.
