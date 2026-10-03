# SDD Handoff: 001-neurodoc-functional-batch

Статус: ready for implementation (tasks:approved).

- Источники: `.ai/sdd/specs/001-neurodoc-functional-batch/{requirements,design,tasks,decisions}.md`
- Исполнение: task-01 → task-08, строго последовательно, один субагент на задачу,
  модель наследуется (wormsoft), контент каждого ТЗ — в tasks.md.
- Контракт возврата агента: ≤20 строк (файлы, гейты PASS/FAIL, отклонения); решения —
  в decisions.md (append), heartbeat — в docs/unattended-2026-10-03/heartbeat.log.
- Гейты пайплайна: pre_load_validate.py → bsl_analyze (MCP bsl-ls) → db-load-xml →
  round-trip → Vanessa серверный регресс. Команды — в `.ai/steering/tech-stack.md` и
  AGENTS.md.
- Блокеры/вопросы — НЕ останавливать ночную работу: зафиксировать в decisions.md,
  продолжить со следующей задачей; при блокере задачи — пометить BLOCKED в tasks-логе
  heartbeat и перейти к следующей, если зависимости позволяют.
- Деструктивные операции с данными базы — запрещены (пользователь недоступен).
