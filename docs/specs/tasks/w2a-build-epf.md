# Задача W2a: Сборка EPF из XML-исходников

Проект: `C:/MyProjects/1cDevTry/`. Все пути — от корня. Python: `python3`.

## Вход (готово)

- `scripts/v8args.py` — функция `epf_build_args(source_xml, output_epf)`: возвращает argv для
  subprocess-запуска `C:/Users/r.edokov/.pi/agent/skills/epf-build/scripts/epf-build.py`.
- Утилита `epf-build.py` уже умеет всё: найти 1cv8, собрать `.epf` из корневого XML.

## Цель

`scripts/wrap/build_epf.py` — CLI: `python3 scripts/wrap/build_epf.py --source <xml> --out <epf> [--dry-run]`.

## Правила (нарушение = переделка)

- **R1** Только Python, без BOM. **R2** кириллица argv — из v8args/build_cyrillic.
- **R3** Пути с кириллицей — glob. **R4** `subprocess.run(argv, shell=False)`, таймаут 600 сек.
- **R8** 2-attempt rule.
- В этой фазе НЕ запускать реальную сборку (нет исходников EPF — они появятся в W2b).
  Только `--dry-run` и unit-тесты.

## Спецификация build_epf.py

1. Аргументы: `--source` (корневой XML, например `src/epf/CheckCFE/CheckCFE.xml`),
   `--out` (выходной `.epf`).
2. `v8args.epf_build_args(source, out)` → subprocess.
3. Лог в `tests/logs/build_epf-<ts>.log` (JSONL, как у W1-скриптов).
4. Критерий успеха: exit 0 И файл `<out>` существует И размер > 0. Иначе — печать хвоста stdout
   (последние 20 строк) в лог и соответствующий код.
5. Exit codes: `0` BUILT_OK; `3` BUILD_FAILED; `4` TIMEOUT/INFRA.
6. `--dry-run`: JSON `{"argv": [...], "source": ..., "out": ...}` — печать и exit 0.
7. Если `--out` в каталоге, которого нет — создать `os.makedirs(exist_ok=True)`.

## Unit-тесты: `tests/unit/test_wrap_epf_build.py`

1. `test_dry_run_argv`: `build_epf.py --source X --out Y --dry-run` — argv содержит путь
   `epf-build.py`, `-SourceFile`, `X`, `-OutputFile`, `Y`; НЕТ `-Password`-значения при пустом
   пароле? (посмотри, что отдаёт v8args — если там `-Password` с пустой строкой, это допустимо
   для argparse-утилиты; просто зафиксируй фактическое поведение в тесте).
2. `test_creates_out_dir`: dry-run с `--out` в несуществующем каталоге — каталог создан
   (это допустимый side-effect dry-run) или хотя бы не падение.
3. `test_mocked_success`: мок subprocess → exit 0 + создать пустой файл-заглушку в tmp_path
   как `<out>` → скрипт вернул 0.

## Проверка (прогнать самому)

```bash
python3 -m pytest tests/unit/ -q
python3 scripts/wrap/build_epf.py --source src/epf/CheckCFE/CheckCFE.xml --out tests/tools/CheckCFE.epf --dry-run
```
(dry-run при несуществующем `--source` не должен падать — просто печатает argv.)

## Что вернуть (отчёт)

- Список файлов; вывод pytest (последние 3 строки); вывод dry-run (JSON); exit-коды.
- ≤ 8 строк текста.