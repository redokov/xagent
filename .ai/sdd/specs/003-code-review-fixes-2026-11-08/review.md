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
| BSL-LS | GAP | MCP gateway rejects required `src`; product/runtime checks passed |

## Findings

### LOW-01 — `SKIPPED` summary has limited operational visibility

`ПропуститьЗадачу` intentionally removes the record, while automatic `SKIPPED` records remain in the register. The new summary field is therefore useful for automatic skips but does not represent manual skips. This is not a release blocker because it preserves the existing manual-delete contract. Documented follow-up: decide whether manual skip should be retained as a status in a future change.

### LOW-02 — catch-all processing exceptions follow retry path

`ОбработатьОчередь` routes unexpected processing exceptions through retry. This matches the existing reliability contract but can retry programming/configuration errors. Follow-up: classify permanent internal errors separately after adding explicit error taxonomy and tests.

### EVIDENCE-GAP-01 — BSL-LS gateway

The MCP gateway did not accept the required `src` argument, so BSL-LS evidence is unavailable. No new BSL syntax errors were observed by `CheckModules`; balance check passed for 19 files. Re-run BSL-LS after gateway repair.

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

**Approved with follow-ups.** No critical or high-severity implementation finding remains. The SDD implementation may move to `implementation:done`; BSL-LS is an infrastructure evidence gap, not a confirmed product defect. Follow-ups LOW-01 and LOW-02 should be tracked separately.
