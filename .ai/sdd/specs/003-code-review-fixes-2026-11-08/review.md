# Review: code-review-fixes-2026-11-08

> Status: Done
> Verdict: Approved with follow-ups
> Date: 2026-11-09

## Scope

Проверены требования, design, tasks, фактические изменения T1–T5 и evidence T6.

## Coverage

| Area | Result | Evidence |
|---|---|---|
| Secret/form | PASS | форма не читает сохранённый ключ при открытии; server helpers; PasswordMode=true у поля; role не содержит Constant OpenAIKey |
| BP interceptor | PASS | privileged mode удалён из метода; route result использует `РезультатСогласованияПоЗадаче`; safe WARNING catch |
| Queue concurrency | PASS | lock/reread/transaction в Repeat, Skip, retry и status update; ERROR after commit |
| URL/monitoring | PASS | invalid scheme/host/port rejected; SKIPPED in server/UI summary |
| Regression | PASS | server 16/16, full 22/22; db-load/CheckModules/UpdateDBCfg/rz_toggle PASS |
| Round-trip | PASS | 34 identical, 8 semantic-equal, 0 REAL content diff |
| BSL-LS | PASS (2026-11-09, post-commit rerun) | 19 файлов: 0 syntax errors; 21 Error — подтверждённые ложные срабатывания (см. EVIDENCE-GAP-01); 23 Warning/81 Info/263 Hint — стандартные замечания ИТС, без критичных |

## Findings

### LOW-01 — `SKIPPED` summary has limited operational visibility

`ПропуститьЗадачу` intentionally removes the record, while automatic `SKIPPED` records remain in the register. The new summary field is therefore useful for automatic skips but does not represent manual skips. This is not a release blocker because it preserves the existing manual-delete contract. Documented follow-up: decide whether manual skip should be retained as a status in a future change.

### LOW-02 — catch-all processing exceptions follow retry path

`ОбработатьОчередь` routes unexpected processing exceptions through retry. This matches the existing reliability contract but can retry programming/configuration errors. Follow-up: classify permanent internal errors separately after adding explicit error taxonomy and tests.

### EVIDENCE-GAP-01 — BSL-LS gateway — CLOSED (2026-11-09)

The MCP gateway did not accept the required `src` argument, so BSL-LS evidence was unavailable at review time. After gateway repair a full rerun on `src/cfe/neurodoc-summary` (19 files) completed successfully:

- **21 Error — all confirmed false positives:**
  - `CommitTransactionOutsideTryCatch` / `PairingBrokenTransaction` (18, Module.bsl:768–967, 3213, 3277): valid "early-return commit" pattern — multiple `ЗафиксироватьТранзакцию` inside one `Попытка` with `ОтменитьТранзакцию` in `Исключение`; the linter expects a single commit as the last statement of the try block.
  - `QueryToMissingMetadata` (3, Module.bsl:1822/1824/3126): `Справочник.Файлы`, `ВерсииФайлов`, `УчетныеЗаписиЭлектроннойПочты` are main-configuration (ERP) objects; BSL-LS analyzes the CFE in isolation. CheckModules gate passed on db-load, so the queries resolve in the applied base.
- 23 Warning / 81 Information / 263 Hint — standard ITS-style findings (complexity, region naming, typo hints for "Нейро"/"Дедуп"); no critical or high-severity product defect.

No new BSL syntax errors were observed; balance check passed for 19 files. Gap closed.

## Verification

- `python scripts/pre_load_validate.py` — PASS.
- `bsl_balance_check.py src/cfe/neurodoc-summary` — PASS, 19 files, 0 broken.
- `git diff --check` — PASS.
- `python scripts/run_all.py --suite server` — 16/16 PASS.
- `python scripts/run_all.py` — 22/22 PASS.
- db-load-xml and CheckModules — PASS.
- direct UpdateDBCfg — rc=0, DumpResult=0.
- `rz_toggle.bsl` — PASS.
- XML round-trip — 0 REAL differences.

## Verdict

**Approved with follow-ups.** No critical or high-severity implementation finding remains. The SDD implementation may move to `implementation:done`; BSL-LS evidence gap is closed (post-commit rerun 2026-11-09: 0 real errors, 21 linter false positives classified and documented). Follow-ups LOW-01 and LOW-02 should be tracked separately.
