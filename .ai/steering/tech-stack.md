# Технологический стек и среда

- Платформа 8.5.4.1683 (`C:\Program Files\1cv8\8.5.4.1683\bin`), база `dev_neirodoc_x`
  (localhost), Конфигуратор headless.
- Исходники расширения: `src/cfe/neurodoc-summary/` (XML, namespace `{MDClasses}MetaDataObject`).
- Полный дамп типовой конфигурации ДО: `src/cf/` — источник для заимствований и поиска
  типовых API.
- Пайплайн правки: `scripts/pre_load_validate.py` → MCP `bsl-ls` `bsl_analyze` →
  db-load-xml (PowerShell-скрипт, см. `C:\Users\r.edokov\.pi\agent\AGENTS.md`, раздел
  «Project-specific quick paths») → round-trip verify (`scripts/compare_dump_dirs.py`).
- Тесты: Vanessa (`tests/features/`, раннер `tests/run_vanessa.py`, полный регресс
  `scripts/run_all.py`; моки `scripts/start_mocks.py`). Вердикт — только через
  `scripts/parse_va_results.py` по логам `tests/logs/va_1c_*.log`.
- BSL-сниппеты одной командой: `scripts/run_snippet.py`; сниппеты в `scripts/snippets/`
  (в т.ч. `rz_toggle.bsl` — тоггл РЗ после UpdateDBCfg, ОБЯЗАТЕЛЕН).
- Правило после UpdateDBCfg: deny on → load → deny off → тоггл РЗ `rz_toggle.bsl`.
