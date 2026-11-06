# SDD Index

## Plan

- `.ai/sdd/PLAN.md`: отсутствует (roadmap не требуется)

## Specs

| ID | Feature | Status | Requirements | Design | Tasks | Review |
|----|---------|--------|--------------|--------|-------|--------|
| 001 | neurodoc-functional-batch (F1–F5) | review:done | OK | OK | OK | R1 done; R2 blocked (D-14 — универсальная форма Документ.ДействиеЗадачи, решение за человеком); R3 done-без-email (D-15, только ЖР); R4 done; R5 done. NFR: N1 round-trip OK (33 identical + 9 semantic-equal, 0 REAL); N2 15/15 серверных PASS; N3 07-dedup PASS; N4 подтверждено (0 запросов к мокам); N5 соблюдено |
| 002 | code-review-fixes (ревью 2026-11-06) | tasks:approved | OK | OK | OK | — |

## Handoff

- `.ai/sdd/handoff/sdd-brief.md`: готов к реализации (спека 002)

## Next Actions

- [x] requirements/design/tasks утверждены (полномочие пользователя, отсутствует — см. decisions)
- [x] Последовательное исполнение task-01…task-08 субагентами (ночной запуск 2026-10-03,
  итог — `docs/unattended-2026-10-03/final-report.md`)
- [ ] Ночной запуск спеки 002: task-01…task-09 (`docs/unattended-2026-11-06/prompt.md`)
