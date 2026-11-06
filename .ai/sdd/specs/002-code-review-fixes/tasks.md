# Tasks: code-review-fixes (ревью 2026-11-06)

> Status: Approved

Порядок: строго последовательный, task-01 → task-09, по одному субагенту на задачу.
Каждый агент читает: `.ai/steering/*`, `.ai/sdd/specs/002-code-review-fixes/{requirements,design,decisions}.md`
и СВОЙ блок ниже. Гейты каждой задачи: `pre_load_validate.py` → `bsl_analyze` →
db-load-xml (+UpdateDBCfg + `rz_toggle.bsl`) → Vanessa-цель. После работы: дописать
решения в decisions.md, строку в `docs/unattended-2026-11-06/heartbeat.log`,
вернуть ≤20 строк. Полные тексты находок: `.ai/crossreview-findings.json` (id указаны).

## task-01 — R1.1/R1.2 Идемпотентная постановка + атомарный claim

Файл: `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер/Ext/Module.bsl`.
1. `ПоставитьВОчередь` (findings #4): `Прочитать()` после отбора; существующая запись
   QUEUED/PROCESSING/COMPLETED — пропуск; ERROR — ре-кью, счётчик в 0.
2. Claim перед `ОбработатьЗадачу` (finding #1, D1): `БлокировкаДанных` + проверка
   статуса + `ПопытокОбработки+1` + `Записать(Истина)`; вне блокировки — HTTP.
Deps: —. Estimate: 2ч.
Гейты: pre_load; bsl_analyze; db-load; Vanessa: 00-smoke, 07-dedup.
AC: повторный BeforeWrite не создаёт дубль; двойной вызов `ОбработатьОчередь`
последовательно не двоит захват; регресс дедупа PASS.

## task-02 — R1.3–R1.5 Retry-контур (P0, findings #2, #3)

Тот же файл. По D2:
1. Классификация transient/permanent в `ОчиститьФайл`/`СформироватьРезюме`.
2. Transient → QUEUED + `ДатаПоследнейОбработки=сейчас` (backoff в отборе очереди);
   ERROR только при `Попытки >= ПределПопыток` (ЖР+email только на этом переходе);
   permanent → ERROR с первой попытки.
3. Catch цикла `ОбработатьОчередь`: retry-переход вместо `Лог()`.
Deps: task-01. Estimate: 3ч.
Гейты: полные; Vanessa: 05-llm-error (ожидаемо меняется — статус после 1-го сбоя
теперь QUEUED; поправить feature согласованно с task-07 НЕ здесь, только код).
AC: 3 последовательных сбоя → ERROR на 3-й, письмо 1; успешная 2-я попытка → COMPLETED.

## task-03 — R2.1/R2.2 HTTPS-only + лимит файлов (findings #7, #8)

Тот же файл, D3: валидация схемы URL (http только localhost/127.0.0.1, иначе
permanent-ошибка «требуется HTTPS»); лимит 25 МБ суммарно по D3, превышение → COMPLETED
с пустым резюме + причина «файл превышает лимит» (в форму мониторинга статус попадает
как COMPLETED — отдельный SKIPPED НЕ вводим, чтобы не ломать форму).
Deps: task-02. Estimate: 1.5ч. AC: http на внешний хост → ERROR без вызова;
oversized → COMPLETED без внешних вызовов; localhost http работает (моки PASS).

## task-04 — R2.3–R2.5 Гигиена данных (findings #9, #12, #14)

Тот же файл + `BusinessProcesses/Согласование/Ext/ObjectModule.bsl`, D4: санитизация
`Лог`/email (без тел ответов, 120 симв. причины); валидация LLM-ответа (типы, длина
8000, управляющие символы; провал = transient); санитизация имени в multipart.
Deps: task-03. Estimate: 1.5ч. AC: grep по коду — `ПолучитьТелоКакСтроку` не попадает
в `Лог` с уровнем ERROR/email; LLM-мок с мусорным ответом → retry, не COMPLETED.

## task-05 — R3 Права/роль/форма (findings #15, #16, #18) + round-trip

`Roles/.../Rights.xml` (D5): константа ключа — все права false; регистр — Update/Edit
false (при необходимости привилегированная запись в серверном модуле).
`CommonForms/НейроРезюмеНастройки/Ext/Form.xml`: PasswordMode. Структурная правка →
ОБЯЗАТЕЛЬНЫЙ round-trip (N2): content diff REAL = блокер.
Deps: task-04. Estimate: 1.5ч. AC: round-trip 0 REAL; Vanessa 00-ui (форма настроек
открывается, ключ скрыт); очередь пишет записи при снятых Update у роли.

## task-06 — R4 Python-инфра (findings #20, #21, #22, #26)

`tests/real_neuronir_shim.py` (D6: дамп за env-флагом, tempfile, finally);
`scripts/start_mocks.py` (try/finally stop_all, wait после kill);
`scripts/run_all.py` (check кода возврата start_mocks; парсинг только нового лога);
`scripts/pre_load_validate.py` (None-проверки, ParseError).
Deps: task-05 (просто порядок). Estimate: 1ч. AC: unit-запуск pre_load на битой XML —
список ошибок, не traceback; start_mocks при занятом порте → откат всех поднятытых.

## task-07 — R5.1/R5.2 Тесты retry и admin-email (findings #30, #31)

`tests/features/09-retry-error.feature` (D7: лимит=2, 2 вызова, промежуточные
статусы, финальный ERROR, письмо); `10-admin-email-e2e.feature` (реальный путь ERROR →
SMTP-лог: 1 письмо, RCPT, тема). Поправить `05-llm-error.feature` под новый контракт
статусов (QUEUED после 1-го сбоя).
Deps: task-02, task-06 (моки). Estimate: 2ч. AC: оба feature PASS; 05-llm-error PASS.

## task-08 — R5.3/R5.4 Тест PII-цепочки + exclusion probe-фич (findings #29, #37)

`tests/features/11-pii-chain.feature` (по логам моков: PII в neuronir-запросе,
отсутствует в LLM-payload); `run_vanessa.py`/`run_all.py`: glob без `tmp-*`.
Deps: task-07. Estimate: 1.5ч. AC: 11-pii-chain PASS; в регрессе нет tmp-* фич.

## task-09 — Финальный гейт

Полный регресс `scripts/run_all.py` (N3: без новых FAIL), round-trip финальный,
сводный отчёт `docs/unattended-2026-11-06/final-report.md` (что сделано, гейты,
отклонения), git commit + push.
Deps: task-08. Estimate: 1ч. AC: регресс PASS (или задокументированные известные FAIL),
отчёт на диске, всё запушено.

## Requirement Coverage

| Req | Tasks |
|-----|-------|
| R1.1–R1.5 | task-01, task-02 |
| R2.1–R2.5 | task-03, task-04 |
| R3.1–R3.3 | task-05 |
| R4.1–R4.4 | task-06 |
| R5.1–R5.4 | task-07, task-08 |
| N1–N5 | все (гейты), task-05/task-09 (round-trip), task-09 (регресс) |

## Readiness Check

| Проверка | Статус |
|----------|--------|
| Все Must-have покрыты задачами | OK |
| Каждая задача: AC + файлы + deps + верификация | OK |
| Команды верификации известны | OK (tech-stack.md, AGENTS.md) |
| Открытые вопросы-блокеры | нет (спорные находки сняты кросс-ревью) |
