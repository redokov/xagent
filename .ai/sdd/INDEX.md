# SDD Index

## Plan

- `.ai/sdd/PLAN.md`: отсутствует (roadmap не требуется)

## Specs

| ID | Feature | Status | Requirements | Design | Tasks | Review |
|----|---------|--------|--------------|--------|-------|--------|
| 001 | neurodoc-functional-batch (F1–F5) | review:done | OK | OK | OK | R1 done; R2 blocked (D-14 — универсальная форма Документ.ДействиеЗадачи, решение за человеком); R3 done-без-email (D-15, только ЖР); R4 done; R5 done. NFR: N1 round-trip OK (33 identical + 9 semantic-equal, 0 REAL); N2 15/15 серверных PASS; N3 07-dedup PASS; N4 подтверждено (0 запросов к мокам); N5 соблюдено |
| 002 | code-review-fixes (ревью 2026-11-06) | **done** | OK | OK | OK | R1 done (task-01/02), R2 done (task-03/04), R3 done (task-05, round-trip 0 REAL), R4 done (task-06), R5 done (task-07/08); NFR: N1 (pre_load→bsl→db-load+rz_toggle→Vanessa) выполнен на каждой задаче; N2 (round-trip) 0 REAL; N3 21/22 PASS (05-ui-e2e-multi — известный flake, 3 ночи до task-02); N4 подтверждено (деструктивных операций не было); N5 соблюдено (07-dedup, 05-llm-error-контракт, PII-очистка в регрессе); 34 находки закрыты из 37; 14 коммитов; финальный регресс 20 мин. |
| 003 | code-review-fixes-2026-11-08 | **implementation:done** | Approved | Approved | Approved | T1–T6 выполнены; server 16/16, full 22/22, load/update/rz_toggle PASS, round-trip 0 REAL; review APPROVED_WITH_FOLLOWUPS; BSL-LS gateway rerun 2026-11-09: 0 реальных ошибок (21 Error — ложные срабатывания, заклассифицированы); committed c1ee635a, pushed. Итог `docs/unattended-2026-11-08/final-report.md`. Handoff: `.ai/sdd/handoff/sdd-brief-003-code-review-fixes-2026-11-08.md` |
| 004 | jenkinslib-template-skip-config-load | **implementation:done** | Approved (2026-11-09) | Approved (2026-11-09, +F11–F14) | T1–T6 done | Сборка №5 SUCCESS (~32 мин): эталон DT → расширение из исходников → контроль 1454 с, junit 0 провалов/98 пропущено (файл исключений `4c0bc69`) → Sonar. Библиотека: `2c1be40`, `89ab7e3`; клиент: `0c437f6c`. Итоги: `ERPBandCIPipeline/docs/adding-1cdevtry-2026-11-09.md`, `docs/compare-variants-1-2-plan-2026-11-09.md`; прогресс: `docs/ci-pilot-progress-2026-11-09.md`. Открыто: незавершённые правки BSL (4 файла, решение за владельцем); дымовые Vanessa — отложены |
| 005 | summary-in-task-card (D-14/R2) | **implementation:done** | Approved (2026-11-09) | Approved (2026-11-09) | Approved (2026-11-09) | Вариант В реализован: cfe-borrow ОбзорЗадач (ORD-11) + перехватчик ПолучитьОбзорПредметаЗадачи + РезюмеДляОбзораПредмета/ЭкранироватьHTML. Гейты: T4 CHECK1–4=1 (ORD-15 root-cause DuringRequest), round-trip rt-005b/c 44=44 0 REAL, T6 — пара скриншотов ДЗ ca44 (блок «Резюме изменений: T6-Тест» только при записи, D1: файл-предмет e2e-карточки — типовое поведение). Review: review.md в спеке. Открыто: D-15 (backlog) |

## Handoff

- `.ai/sdd/handoff/sdd-brief.md`: готов к реализации (спека 002)

## Next Actions

- [x] requirements/design/tasks утверждены (полномочие пользователя, отсутствует — см. decisions)
- [x] Последовательное исполнение task-01…task-08 субагентами (ночной запуск 2026-10-03,
  итог — `docs/unattended-2026-10-03/final-report.md`)
- [x] Ночной запуск спеки 002: task-01…task-09 (`docs/unattended-2026-11-06/prompt.md`) — **ЗАВЕРШЕН**:
  все 9 задач DONE (task-09: финальный регресс 21/22 PASS + round-trip 0 REAL + отчёт),
  финал — `docs/unattended-2026-11-06/final-report.md`
