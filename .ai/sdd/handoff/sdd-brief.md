# SDD Handoff: 002-code-review-fixes

Статус: ready for implementation (tasks:approved).

- Источники: `.ai/sdd/specs/002-code-review-fixes/{requirements,design,tasks,decisions}.md`
- Контекст ревью: `docs/code-review-2026-11-06.md`, данные находок:
  `.ai/crossreview-findings.json`, `.ai/crossreview-verdicts.json`.
- Исполнение: task-01 → task-09, строго последовательно, один субагент на задачу,
  модель наследуется, контент каждого ТЗ — в tasks.md.
- Контракт возврата агента: ≤20 строк (файлы, гейты PASS/FAIL, отклонения); решения —
  в decisions.md (append), heartbeat — в `docs/unattended-2026-11-06/heartbeat.log`.
- Гейты пайплайна: pre_load_validate.py → bsl_analyze (MCP bsl-ls; «0 файлов» =
  проверка НЕ выполнена) → db-load-xml (команды — AGENTS.md, «Project-specific quick
  paths»; после UpdateDBCfg: deny on → load → deny off → `rz_toggle.bsl`) → round-trip
  (task-05, task-09; content diff REAL = блокер) → Vanessa (`scripts/run_all.py`,
  вердикт только через `scripts/parse_va_results.py`).
- Спека 001 (neurodoc-functional-batch) — review:done, завершена 2026-10-03/04;
  активный контракт — эта спека.
- Блокеры: НЕ останавливать ночную работу — пометить BLOCKED в heartbeat, решение в
  decisions.md, продолжить со следующей задачи, если зависимости позволяют.
- Деструктивные операции с данными базы — запрещены (пользователь недоступен).
