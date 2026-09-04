# Задача W1: CFE-цикл — validate / load (двухпроходно) / unload

Проект: `C:/MyProjects/1cDevTry/`. Все пути — от корня. Python: `python3`.

## Вход (уже готово, использовать, не дублировать)

- `scripts/v8args.py` — конструкторы argv (функции `designer_load_extension_args(update_db)`,
  `designer_delete_extension_args()`); прочти его.
- `scripts/build_cyrillic.py` — builders кириллицы (`build_ext_name()` — имя расширения).
- `scripts/pre_load_validate.py` — существующий XML-валидатор CFE (exit 0 = OK, 1 = ошибки).
- Утилита `C:/Users/r.edokov/.pi/agent/skills/db-load-xml/scripts/db-load-xml.py` — вызывается
  через `v8args.designer_load_extension_args()`.

## Цель

Три скрипта в `scripts/wrap/` (+ `scripts/wrap/__init__.py` — пустой):
каждый — CLI с `--dry-run`, JSONL-логом в `tests/logs/`, фиксированными exit codes.

## Правила (нарушение = переделка)

- **R1** Никаких `.cmd`/`.ps1`. Только Python, файлы без BOM.
- **R2** Кириллица в argv — только через `v8args.py`/`build_cyrillic.py`. Inline-кириллица
  в .py-литералах — с byte-verify `assert`.
- **R3** Пути с кириллицей — `glob.glob()`.
- **R4** `subprocess.run(argv, shell=False)`, слэши `/`, при пустом пароле НЕТ `/P` (v8args уже это делает — не переопределять).
- **R6/R7** Загрузка ДВУХПРОХОДНАЯ: 1-й проход без `-UpdateDB`, 2-й — с `-UpdateDB` (так
  обходит ограничение «db-load-xml не перезаписывает существующее CFE»).
- **R8** 2-attempt rule: ошибка второй раз → СТОП, полный лог в отчёт, НЕ чинить вслепую.
- Таймаут на каждый subprocess: 600 сек (load), 180 сек (остальное). При таймауте — kill,
  exit=4.
- Сами скрипты НЕ вызывают `db-load-xml.py` в этой фазе — только `--dry-run` и unit-тесты.
  Реальный прогон — фаза WV (не твоя).

## Спецификации

### `scripts/wrap/validate_cfe.py`
- Запускает `python3 scripts/pre_load_validate.py` (subprocess, cwd=корень).
- Печатает его stdout; exit: 0 = OK, 1 = ошибки валидации, 4 = не смог запустить.
- `--dry-run`: печатает JSON `{"argv": [...]}` и exit 0.

### `scripts/wrap/load_cfe.py`
- Шаг 1: вызвать `validate_cfe.py` как subprocess; при его exit 1 → свой exit 1, стоп.
- Шаг 2: `v8args.designer_load_extension_args(update_db=False)` → subprocess (лог в
  `tests/logs/load_cfe-<ts>.log`, stdout+stderr сохранить).
- Шаг 3: `v8args.designer_load_extension_args(update_db=True)` → subprocess.
- Парсинг результата: exit 0 + в stdout НЕТ строк `Error|Exception|Ошибка:` (case-insensitive,
  кроме строк, где `Error` в слове `ErrorHandler` — не усложняй, хватит простого фильтра) = успех.
- Exit codes: `0` LOADED_OK; `1` VALIDATION_FAILED; `3` LOAD_REJECTED (у 1С/ibcmd ошибка); `4` TIMEOUT/INFRA.
- `--dry-run`: печатает JSON с argv ОБОИХ проходов.
- `--skip-validate` — флаг для WV (после ручной валидации).

### `scripts/wrap/unload_cfe.py`
- Вызывает `v8args.designer_delete_extension_args()` → subprocess `1cv8 DESIGNER /DeleteExtension`.
  Внимание: в этой сборке платформы команда может не поддерживаться — это НОРМАЛЬНО:
  скрипт честно возвращает exit 3 с логом, вызывающий (WV) решает что делать. Не пытаться чинить.
- Exit codes: `0` DELETED; `3` DELETE_FAILED (в т.ч. unknown command); `4` TIMEOUT/INFRA.
- `--dry-run` аналогично.

## Общая рама всех трёх скриптов

- `logging` в файл `tests/logs/<name>-<UTC-timestamp>.log`, формат JSON Lines:
  `{"ts": "...", "level": "...", "msg": "...", "data": {...}}` (свои поля допускаются).
- stdout — только итоговые строки (`OK ...` / `FAIL ... <код>`), не сырые логи.
- `subprocess` с `capture_output=True, text=True, encoding='utf-8', errors='replace'`.

## Unit-тесты: `tests/unit/test_wrap_load.py` (pytest)

Создай `tests/unit/__init__.py` (пустой) и тесты (мок `subprocess.run` через `unittest.mock.patch`):

1. `test_load_dry_run_argv`: `load_cfe.py --dry-run` (запуск через subprocess как отдельный
   процесс, ИЛИ импорт main) — в argv 1-го прохода НЕТ `-UpdateDB`, во 2-м ЕСТЬ; НЕТ `/P`;
   `'/N' + 'Администратор'` — байты кириллицы корректны (проверить, что строка равна
   `'/N' + build_user()`).
2. `test_load_stops_on_validation_fail`: мок validate → exit 1 → load вернул 1, db-load-xml НЕ вызывался.
3. `test_unload_dry_run_argv`: argv содержит `/DeleteExtension` и имя расширения из `build_ext_name()`.
4. `test_no_bom_in_created_files`: прочитать `scripts/wrap/*.py` — первые 3 байта каждого не BOM.

## Проверка (прогнать самому)

```bash
python3 -m pytest tests/unit/ -q          # все зелёные
python3 scripts/wrap/load_cfe.py --dry-run    # JSON с двумя argv, exit 0
python3 scripts/wrap/unload_cfe.py --dry-run   # JSON с argv, exit 0
python3 scripts/wrap/validate_cfe.py           # реальный прогон валидатора — он безопасен (только чтение)
```

## Что вернуть (отчёт)

- Список файлов.
- Вывод pytest (последние 3 строки) + вывод обоих `--dry-run` (JSON).
- Коды exit каждой проверочной команды.
- ≤ 10 строк сопроводительного текста.