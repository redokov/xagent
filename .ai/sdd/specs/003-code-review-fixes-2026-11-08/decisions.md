# Decisions: code-review-fixes-2026-11-08

- 2026-11-08: Создана новая SDD-спека 003 по свежему отчёту `docs/review/code-review-2026-11-08.md`; завершённую спеку 002 не переиспользуем и не меняем.
- 2026-11-08: Планирование подготовлено как draft. Реализация и смена статусов на approved/in-progress требуют явного подтверждения пользователя.
- 2026-11-08: Подтверждено локальной сверкой: вызов `НаборЗаписей.Записать()` в privileged helper существует; утверждение о «скрытой записи без Записать» исключено из нового плана.
- 2026-11-08: Утечка ключа рассматривается как отдельный P0: `PasswordMode=true` недостаточно, сохранённый ключ не должен загружаться в реквизит управляемой формы.
- 2026-11-08: UI-гейты не будут объявляться PASS в headless-сессии; без подтверждённого интерактивного десктопа их статус — `SKIPPED:GUI`.
- 2026-11-08 T1: сохранённый OpenAI-ключ исключён из чтения при создании формы; проверка и установка выполняются экспортными серверными helper-методами без возврата ключа. Частичную правку первого субагента откатили; финальная T1-правка прошла pre-load и balance check.
- 2026-11-08 T2: в перехватчике БП убрано глобальное включение privileged mode, исправлена переменная результата маршрута «Ознакомиться», пустой catch заменён на безопасное WARNING-логирование с идентификатором задачи и обрезанной причиной. pre-load/balance/diff-check PASS.
- 2026-11-08 T3a: ручные Repeat/Skip обёрнуты в короткую транзакцию с исключительной блокировкой и перечитыванием; COMPLETED не возвращается устаревшей командой Repeat. pre-load/balance/diff-check PASS. Исправлен якорь подготовленного скрипта без изменения его целевой области.
- 2026-11-08 T3b: `ЗафиксироватьНеудачуПопытки` и `ОбновитьСтатус` переведены на общий helper lock+reread и короткие транзакции; ERROR вызывается после commit без вложенной транзакции, а финализация защищена флагом `ТолькоЕслиВОбработке`. pre-load/balance/diff-check PASS; bsl-ls gateway не принял вызов.
- 2026-11-08 T4: добавлен `SKIPPED` в серверную и UI-сводку; `РазобратьURL` отклоняет неизвестную схему, пустой host и некорректный порт, а проверка подключения OpenAI/схемы блокирует HTTP до создания соединения. pre-load/balance/diff-check PASS; bsl-ls gateway не принял вызов.
- 2026-11-08 T5: новые feature-файлы не добавлялись: существующие Vanessa-шаги не дают безопасного узкого теста для client-context secret/URL parser без риска выдумать шаги. Acceptance-контракт и evidence-гейты документированы в `docs/test-plan.md` §8.4; UI требует interactive session.
2026-11-08 T4: SKIPPED status added to summary and form; URL parse validation (scheme/host/port, no 80/443 substitution); invalid URLs rejected before HTTP connection; pre_load PASS, balance rechecked, diff-check PASS.
- 2026-11-09 T6: db-load-xml first pass rc=0 and CheckModules PASS; UpdateDBCfg command produced empty/ambiguous logs and is not claimed PASS; rz_toggle PASS; server 16/16 and full 22/22 PASS; DB extension dump captured, round-trip content compare remains pending; bsl-ls MCP unavailable.
2026-11-09 T6b: direct UpdateDBCfg returned process_rc=0 and DumpResult=0; rz_toggle2 PASS; DB extension dump captured after update; server/full regression remain 16/16 and 22/22 PASS.
2026-11-09 verification: static gates PASS; full scenario run `python scripts/run_all.py` PASS 22/22; db-dump XML PASS; compare_dump_dirs completed with 34 identical and 8 semantic-equal files, no REAL content diffs; BSL-LS MCP still blocked by gateway schema error.

- 2026-11-09 (решения владельца по итогам ревью, сессия подтверждена интерактивной):
  - LOW-01: оставить как есть — ручной «ПропуститьЗадачу» по-прежнему удаляет запись, статус manual-skip НЕ вводится. Follow-up закрыт без изменений кода.
  - LOW-02: классификация ошибок (временные/постоянные) НЕ вводится — все неожиданные исключения остаются в retry-пути по действующему контракту надёжности. Follow-up закрыт как wont-fix.
  - Т1/секрет: текущая схема устраивает (ключ в константе, смена вводом нового значения целиком). В бэклог записана задача «перенос OpenAI-ключа из константы в безопасное хранилище данных» — делать пока не будем.
  - Сеанс интерактивный: UI-проверки можно запускать, статус SKIPPED:GUI для них больше не требуется.
  - EVIDENCE-GAP-01 закрыт повторным прогоном BSL-LS (0 реальных ошибок, 21 Error — ложные срабатывания, классификация в review.md).
