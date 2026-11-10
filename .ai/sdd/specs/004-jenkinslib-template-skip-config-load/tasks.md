# Tasks: jenkinslib-template-skip-config-load

> Status: Approved (полномочие: промт продолжения v2, пользователь утвердил
> дизайн 2026-11-09 и прямо поручил «составить tasks.md и исполнять»).
> Design: `design.md` (Approved). Requirements: `requirements.md` (Approved).

## Порядок и зависимости

```
T1 (эталон) → T3 (пробы потока) → T4 (клиент) → T5 (сборка №3) → T6 (отчёт)
T2 (библиотека) ─────────────────────┘ (независима от T1, нужна до T5)
```

## Task list

### T1 — Пересборка DT-эталона без расширения
- Priority: P0; Estimate: 40 мин; Depends: —
- Work:
  - [x] В песочнице `%TEMP%\vrun-repro3\build\ib` (восстановлена из текущего
    эталона) пакетно удалить расширение:
    `1cv8 DESIGNER /F"<база>" /N"Администратор" /P"" /DeleteCfg -Extension "НейроРезюмеСогласования" /Out"<лог>" /DisableStartupDialogs`.
  - [x] Монопольный дамп `/DumpIB` → `C:\MyProjects\1cDevTry\build\ci_neurodoc_template.dt`
    (старый файл заменить; бэкап не хранить).
  - [x] Контроль: `/DumpDBCfgList -AllExtensions` — «НейроРезюмеСогласования»
    отсутствует, посторонние `EF_*` НЕ тронуты (FAQ-6).
- Files: `build/ci_neurodoc_template.dt` (замена), `scripts/rebuild_template_dt.py`.
- Acceptance: новый эталон без нашего расширения, с исходным набором `EF_*`;
  размер/версия Документооборота 3.0.21.3 в отчёте.
- Verification: PASS 2026-11-09 — baseline список содержит расширение; после
  DeleteCfg — 18 EF_* без «НейроРезюмеСогласования»; DumpIB rc=0; эталон
  357 552 772 байт, mtime 22:37:08 (логи `%TEMP%\t1-template\`).

### T2 — Патч библиотеки an/jenkins-lib
- Priority: P0; Estimate: 30 мин; Depends: —
- Work:
  - [x] В клоне `C:\MyProjects\1cDevTry\build\jenkins-lib-tmp` добавить
    `when { beforeAgent true; expression { !config.templateDBLoaded() } }`
    на стадию «Загрузка конфигурации» в `vars/pipeline1C.groovy` (и только там).
  - [x] Локальная сверка диффа (только одна стадия), коммит → push в
    `an/jenkins-lib` master.
- Files: `vars/pipeline1C.groovy`.
- Acceptance: минимальный диф (US-002); без эталона поведение не меняется.
- Verification: PASS — дифф 1 файл +4 строки; коммит `2c1be40` запушен
  (d2c5ffe..2c1be40 master); «Stage skipped» ожидаем в сборке №3.

### T3 — Обёртка vrunner.bat + локальная проба полного потока
- Priority: P0; Estimate: 60 мин; Depends: T1
- Work:
  - [x] В `C:\Users\r.edokov\bin\vrunner.bat` перед вызовом рваннера
    выставить `bin` платформы 8.5.4.2028 первым в PATH и
    `RUNNER_v8version=8.5.4.2028` (правка дизайна §2.3 утверждена
    пользователем 2026-11-09: PATH не участвует в резолве платформы
    рваннера, дефолт зашит «8.3» — F11).
  - [x] Локальная проба ПОЛНОГО потока в песочнице (N2): `restore` нового
    эталона → `compileexttocfe` из `src/cfe/neurodoc-summary` → подключение
    epf (`vrunner run … ЗагрузитьРасширениеВРежимеПредприятия.epf`) →
    `syntax-check --settings tools/vrunner.json`.
- Files: `C:\Users\r.edokov\bin\vrunner.bat`, `scripts/t3_flow_trial.py`.
- Acceptance: платформа 2028 по умолчанию (US-003, F3/F11); поток руками
  завершается «Ошибок не обнаружено».
- Verification: PASS 2026-11-09 — init-dev rc=0 (4 с), restore rc=0 (27 с),
  compileexttocfe rc=0 (8 с, cfe 67 036 байт), run-attach rc=0 (30 с),
  syntax-check rc=0 (182 с): «Результат синтакс-контроля: Ошибок не
  обнаружено» против `/F./build/ib` (лог `%TEMP%\t3-flow\trial.log`).

### T4 — Правки клиента 1cDevTry
- Priority: P0; Estimate: 20 мин; Depends: T3
- Work:
  - [x] `jobConfiguration.json`: в `initInfobase` добавить `templateDBPath`
    (абсолютный путь эталона), `vrunnerSettings` (явно — F12, утверждено
    пользователем 2026-11-09) и `extensions` (НейроРезюмеСогласования,
    fromSource, `src/cfe/neurodoc-summary`); `initMethod` оставить `fromSource`.
  - [x] `tools/vrunner.json`: `--ibconnection: "/F./build/ib"` (вместо
    `/Slocalhost\ci_neurodoc`); `--db-user`, `--v8version` не трогать.
  - [x] Коммит → push в `1cdevtry` (git.erp.band).
- Files: `jobConfiguration.json`, `tools/vrunner.json`.
- Acceptance: конфиг соответствует design §2.2 (с утверждённой правкой
  vrunnerSettings).
- Verification: PASS — JSON валиден; дифф 2 файла (+11/-2); `.dev.env`
  check-ignore OK; коммит `0c437f6c` запушен (6bbd59fd..0c437f6c master).

### T5 — Сборка №3 до SUCCESS
- Priority: P0; Estimate: 30 мин + ожидание; Depends: T1, T2, T4
- Work:
  - [x] Запустить сборку multibranch job `1cDevTry` (Jenkins).
  - [x] Проследить журнал: «Загрузка конфигурации» — skipped;
    «Загрузка расширений» — cfe подключён; syntax-check — против `/F build/ib`,
    0 ошибок; итог SUCCESS.
  - [x] Чеклист верификации design §5 — все строки.
- Acceptance: зелёная сборка (US-001).
- Verification: PASS 2026-11-10 — сборка №5 (коммит `4c0bc69`, библиотека
  `89ab7e3`) — SUCCESS за ~32 мин; «Загрузка конфигурации» — skipped due to
  when conditional; восстановление эталона `build/tmp/dump.dt` в `/F./build/ib`;
  синтаксический контроль «Проверка проекта завершена за 1454 с»;
  junit 0 провалов / 98 пропущено (файл исключений работает); SonarScanner
  completed successfully. Журнал:
  `ERPBandCIPipeline/scripts/build_logs/1cdevtry_master_5.log`.
- Промежуточный итог (2026-11-09, вечер): сборка №3 — FAILURE (скрытый дефект
  библиотеки CreateInfobase, факт F13, фикс `89ab7e3`); сборка №4 — UNSTABLE,
  механика конвейера работает целиком, 98 замечаний junit — все на объектах
  поставщика (факт F14); файл исключений `tools/syntax-check-exception-file.txt`
  создан (98 шаблонов) и проверен локально полной копией команды сборки
  (код 0, 1378 с, junit без провалов). Подробности:
  `ERPBandCIPipeline/docs/ci-pilot-progress-2026-11-09.md`.

### T6 — Отчёт и план сравнения вариантов 1/2
- Priority: P1; Estimate: 40 мин; Depends: T5
- Work:
  - [x] Отчёт `ERPBandCIPipeline/docs/adding-1cdevtry-2026-11-09.md`
    (стиль `docs/adding-apktechplan-2026-11-09.md`, русский, таблицы/чеклисты):
    поток, правки (`2c1be40`, `89ab7e3`, `0c437f6c`, `4c0bc69`), факты
    F1–F14, процедура обновления эталона (N4), версия поставщика
    (Документооборот 3.0.21.3), результаты сборок №1–№5, незавершённые
    правки BSL (п. 6.1 прогресс-отчёта).
  - [x] План сравнения вариантов 1/2 —
    `ERPBandCIPipeline/docs/compare-variants-1-2-plan-2026-11-09.md`
    (сервер 1c-sql-srv: платформа 8.3, образы в реестре `:5000`, docker API
    `http://192.168.200.52:2375`, SSH-ключей нет).
- Acceptance: N3 выполнен.
- Verification: PASS 2026-11-10 — оба документа существуют, проверены
  главной сессией (стиль, отсутствие секретов, `incoming/` не тронут,
  сверка фактов с design.md и журналом сборки №5).

## Requirement Coverage

| Требование | Задачи |
|---|---|
| US-001 (честная сборка) | T1, T3, T4, T5 |
| US-002 (предсказуемая библиотека) | T2, T5 |
| US-003 (платформа 2028) | T3 |
| N1 (секреты) | T2, T4, T6 (check-ignore, без цитат логов) |
| N2 (пробы прежде сборки) | T3 |
| N3 (отчёт) | T6 |
| N4 (эталон по абсолютному пути) | T4, T6 |

## Readiness Check

| Проверка | Итог |
|---|---|
| Все Must Have покрыты задачами | OK |
| Открытые критические вопросы требований | нет (решение 2026-11-09) |
| Каждая задача: критерии/файлы/зависимости/верификация | OK |
| Команды верификации известны | OK (design §5, локальные пробы + Jenkins API) |
| Конфликт design/requirements | нет |
