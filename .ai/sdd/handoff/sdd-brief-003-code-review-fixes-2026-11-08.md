# SDD Handoff: 003-code-review-fixes-2026-11-08

> Status: Done
> Readiness: Ready for QA — implementation and verification complete; BSL-LS remains an infrastructure evidence gap
> Updated: 2026-11-08

## Metadata

- **Spec ID:** `003-code-review-fixes-2026-11-08`
- **Spec Path:** `.ai/sdd/specs/003-code-review-fixes-2026-11-08/`
- **Current .status:** `implementation:done`
- **Source:** `docs/review/code-review-2026-11-08.md`
- **Previous completed spec:** `.ai/sdd/specs/002-code-review-fixes/` — не изменять и не переиспользовать.

## Цель

Устранить критические и высокие дефекты текущего ревью расширения neurodoc-summary: убрать секрет из клиентского контекста, безопасно управлять privileged mode, исправить уведомления, сериализовать конкурентные переходы очереди, валидировать URL и дополнить мониторинг.

## Артефакты

- `.ai/sdd/specs/003-code-review-fixes-2026-11-08/requirements.md` — Approved
- `.ai/sdd/specs/003-code-review-fixes-2026-11-08/design.md` — Approved
- `.ai/sdd/specs/003-code-review-fixes-2026-11-08/tasks.md` — Approved
- `.ai/sdd/specs/003-code-review-fixes-2026-11-08/decisions.md`
- `docs/review/code-review-2026-11-08.md`

## Задачи

- **T1 P0** — секрет и безопасный контракт формы; форма, модуль формы, серверный helper, права.
- **T2 P0** — перехватчик БП: privileged mode, результат «Ознакомиться», safe logging.
- **T3 P0** — конкурентные переходы очереди: lock/reread/validate/write.
- **T4 P1** — строгий URL parser и `SKIPPED` в мониторинге.
- **T5 P1** — acceptance/regression features.
- **T6 P0** — полный гейт, загрузка, round-trip, регресс и отчёт.

Рекомендуемый порядок: `T1 → (T2, T3, T4) → T5 → T6`. В общей рабочей копии безопаснее выполнять последовательно.

## Обязательные гейты

```text
python scripts/pre_load_validate.py
python C:/MyProjects/PiPack/skills/1c/bsl-ls/scripts/bsl_balance_check.py src/cfe/neurodoc-summary
MCP bsl-ls_bsl_analyze по абсолютному изменённому каталогу
штатный db-load-xml + UpdateDBCfg + rz_toggle.bsl
scripts/compare_dump_dirs.py после структурных XML-правок
python scripts/run_all.py; вердикт по свежим tests/logs/va_1c_*.log
```

UI-фичи можно считать PASS только в подтверждённой интерактивной сессии. В headless статус `SKIPPED:GUI`, не FAIL.

## Ограничения

- Не выполнять деструктивные операции с ИБ.
- Не изменять завершённую спеку 002.
- Не объявлять успех без evidence.
- При повторе одинаковой ошибки дважды остановиться и записать классификацию.
- Не выполнять commit/push автоматически без явного разрешения в ночном запуске.

## Completion

T1–T6 выполнены. Реализация завершена, основные проверки и сценарный регресс пройдены. Следующий шаг — отдельное исправление инфраструктурного BSL-LS gateway и плановые follow-up LOW-01/LOW-02.

## Latest Evidence

- `docs/unattended-2026-11-08/final-report.md` — T1–T6 report.
- Server regression: 16/16 PASS; full regression: 22/22 PASS.
- Remaining evidence gap: BSL-LS MCP gateway не принимает `src`; round-trip compare выполнен через `C:/MyProjects/PiPack/skills/1c/1c-roundtrip-verify/scripts/compare_dump_dirs.py`, REAL diff не обнаружен.

## Review

- Review: `.ai/sdd/specs/003-code-review-fixes-2026-11-08/review.md`
- Verdict: Approved with follow-ups
- Follow-ups: BSL-LS gateway evidence, LOW-01 manual SKIPPED semantics, LOW-02 exception classification.
