# Log — хронология (append-only)

## [2026-09-04 20:50] ingest | ИТС v854doc: старт вики
- raw/its-maps-v854doc.txt — карты разделов dev (id 1..54) и admin (id 55..77).
- raw/v854doc_dev_pr7_zod-snapshot.txt — раздел 7.10 «Защита от опасных действий» (dev Прил.7, id 48).
- raw/v854doc_admin_pr7_commandline-snapshot.txt — админ Прил.7 «Параметры командной строки» (id 76).
- wiki: [[Запуск-EPF-внешних-обработок]], [[Защита-от-опасных-действий]], [[Командная-строка-1С]], [[Формы-управляемые-события]].
- Повод: блокер «запуск EPF headless» в проекте neurodoc-summary (docs/specs/wv-result.md).

## [2026-09-04 21:10] verify | N2 доказан: headless-запуск EPF
- ЗОД отключена пользователем + фикс события OnOpen → `run_epf.py` exit 0 за ~27 c,
  epf_result.txt: TS/5×CONST/DONE=1, EXT включает НейроРезюмеСогласования.
- docs/specs/wv-result.md: приёмка N2 закрыта.
