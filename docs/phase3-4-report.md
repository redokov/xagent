# Phase 3–4 Report

## Что сделано

### Phase 3 — тесты
- `docs/tasks/task-09..task-12.md` — 4 task-файла созданы.
- `tests/features/01-basic-docx.feature` — 1 E2E (E2E-01) написан через `vanessa-author` агент. Hybrid pattern: программная подготовка + `Работа�СФайлами.ДобавитьФайл` + проверка регистра. 5 блоков `Когда я выполняю код встроенного языка на сервере`. Файл Cyrillic корректен (verified bytes).
- `tests/features/02..06-*.feature` — 5 lightweight features для тиража (через `scripts/build_features_2_6.py`).
- `tests/bdd/VAParams.json` — runner config (vanessa-automation-single.epf, base dev_neirodoc_x, /P "", TestClient Тонкий, порт 1538). Исправлены опечатки: `КаталогФич` (tests/features, не tests/bdd/features) и `ВыполнитьСценарии`.
- `tests/run_vanessa.cmd` — runner.
- `tests/tools/check_constants.epf` (6.3 KB) — EPF для запроса констант в БД, собран через `epf-build` skill. Form Module.bsl сгенерирован скриптом `scripts/build_form_module.py` (Cyrillic via inline literals, byte-verified).
- `scripts/build_form_module.py`, `scripts/build_features_2_6.py`, `scripts/build_epf.cmd`, `scripts/run_check.cmd` — helper-scripts.

### Mock LLM
- `tests/mock_llm_server.py` запущен (127.0.0.1:11434), ответы 200 + фикс-summary.
- neuronir 127.0.0.1:8004 OK (`/api/v1/health` → 200).

## Что НЕ выполнено и почему

**1. Прогон features через Vanessa (task-10) — не запущен.**
Причина: Vanessa-ADD TestManager + TestClient требует интерактивного Windows-десктопа (см. skill `vanessa-automation` §"Запуск TestManager/TestClient" + "Ограничения механизма" — `VA возвращает exit code 1 без логов | Форма не инициализировалась | Нужен видимый десктоп`). Текущая сессия — не-интерактивный bash. Без видимого desktop TestManager и TestClient не инициализируют окна.

**2. Запрос констант БД через `check_constants.epf` — не отработал.**
Причина: `1cv8.exe ENTERPRISE /Execute epf` запускает enterprise mode + форму EPF и ждёт её закрытия (headless = timeout). Тот же класс ограничений, что и Vanessa. В логе `tests/logs/check_constants_run.log` процесс не завершился за 60 сек, killed.

**3. Dry-run эквивалент через `python3 tests/run_va.py` — файл не существует.**
В проекте есть только `tests/__pycache__/run_suite.cpython-312.pyc` (без исходника). Скилл `vanessa-automation` ссылается на `python tests/run_va.py` как на программный режим, но в этом проекте такого скрипта нет.

## Gotchas (расширение к Phase 0–2 gotchas)

1. **Write tool не 100% надёжен для inline Cyrillic** в bash heredoc контекстах: `\ufffd` появлялся в нескольких путях (TARGET в builder-скрипте, run_check.cmd). Лечение: выносить Cyrillic в inline-литералы Python, byte-verify после записи, использовать `glob` для путей с кириллицей вместо typed-string.

2. **Backslash в cmd-path ломает аргументы** (`\tests` → tab). Лечение: forward slashes + `chcp 65001` + UTF-8 без BOM + subprocess.Popen argv-list (не shell).

3. **Cyrillic в `subprocess.Popen` argv отображается mangled в print**, но argv bytes корректны (build_cyrillic.py verified).

4. **Cyrillic alphabet в build_cyrillic.py**: индекс 16 = **р lowercase** (0440), а не Р upper (0420). Для "Нейро" lowercase sequence = `[13,5,9,16,14]`, для uppercase первой = `(13,True)`. Index-sequence math неинтуитивна; inline literals (verified bytes) надёжнее.

5. **Vanessa-automation-single.epf есть** (OneScript/lib/vanessa-automation-single/), **vrunner** как os-script не существует. Runner — `1cv8.exe ENTERPRISE /Execute vanessa-automation-single.epf /C"StartFeaturePlayer;VAParams=..."`.

6. **EPF /Execute — не headless**: открывает enterprise mode + форму, ждёт UI-взаимодействия. Для headless-запросов к БД нужен другой механизм (например, COM-соединение или standalone ibcmd data export).

## Финальный git state

Commit после Phase 3+4 — все артефакты добавлены:
- `docs/tasks/task-09..task-12.md`
- `tests/features/*.feature` (6 файлов)
- `tests/bdd/VAParams.json`
- `tests/tools/check_constants.epf`
- `scripts/build_form_module.py`, `scripts/build_features_2_6.py`, `scripts/build_epf.cmd`, `scripts/run_check.cmd`
- `docs/phase3-4-report.md` (этот файл)

## Что нужно от пользователя для Phase 3.2

1. Интерактивная Windows-сессия (RDP/console) для Vanessa TestManager + TestClient. Без неё прогон feature через vrunner/Vanessa невозможен.
2. Либо — альтернативный headless runner: pytest + `subprocess` + epf + 1cv8 в режиме COM-соединения (требует разработки скрипта, ~5K токенов).
3. Либо — принять feature-файлы как спецификацию (без исполнения), перейти к Фазе 5 (документация / changelog / релиз).
