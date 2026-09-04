# Задача W0: Артефакты — рецепты запуска 1С + конструктор argv + кириллические builders

Проект: `C:/MyProjects/1cDevTry/` (расширение 1С:Документооборот, база `dev_neirodoc_x`).
Все пути в командах — от корня проекта. Python: `python3` (3.11+, Windows).

## Цель

Создать три артефакта, на которых будут строиться все последующие скрипты обвязки:

1. `docs/1c-launch-recipes.md` — выверенные командные строки запуска 1С (в виде Python argv-списков).
2. `scripts/v8args.py` — конструктор этих argv (ASCII-only исходник, кириллица только из `scripts/build_cyrillic.py`).
3. `scripts/build_cyrillic.py` — дополнить тремя builders с self-verify.

## Исходные данные (сверить в файлах, не выдумывать)

- Платформа: `C:/Program Files/1cv8/8.5.4.1683/bin/1cv8.exe` (и `ibcmd.exe` там же). Проверь существование.
- База: серверная, `localhost` / `dev_neirodoc_x`, пользователь `Администратор`, пароль ПУСТОЙ.
- Реестр баз: `.v8-project.json` (поля `v8path`, `databases[0].server/ref/user/password`).
- Расширение: имя взять из `src/cfe/neurodoc-summary/Configuration.xml` → элемент
  `{http://v8.1c.ru/8.3/MDClasses}Configuration/{...}Properties/{...}Name`
  (это уже делает функция `build_ext_name()` в `scripts/build_cyrillic.py` — прочти её).
- Утилита загрузки конфигурации: `C:/Users/r.edokov/.pi/agent/skills/db-load-xml/scripts/db-load-xml.py`
  (чистый Python). Параметры (см. её argparse): `-V8Path -InfoBaseServer -InfoBaseRef -UserName
  -Password -ConfigDir -Mode Full|Partial -Extension <имя> -UpdateDB`.
- Утилита сборки EPF: `C:/Users/r.edokov/.pi/agent/skills/epf-build/scripts/epf-build.py`
  (чистый Python). Параметры: `-V8Path -InfoBaseServer -InfoBaseRef -UserName -Password
  -SourceFile <путь к корневому XML> -OutputFile <путь к .epf>`.
- Существующие константы расширения (5 шт.): имена см. файлы в `src/cfe/neurodoc-summary/Constants/*/`
  — имя каждого каталога и есть имя константы (префикс `НейроРезюме...`). Проверь `os.listdir`.
- Регистр расширения: каталог `src/cfe/neurodoc-summary/InformationRegisters/` (имя каталога = имя регистра).
- Модуль расширения: `src/cfe/neurodoc-summary/CommonModules/` (имя каталога = имя модуля).

## Правила (нарушение = переделка; выведены из прошлых ошибок)

- **R1** Никаких `.cmd`/`.bat`/`.ps1`. Только Python. Файлы писать без BOM
  (`open(p, 'w', encoding='utf-8')`, НЕ `utf-8-sig`; проверка: `data[:3] != b'\xef\xbb\xbf'`).
- **R2** Inline-кириллица в коде Python допустима ТОЛЬКО как литералы в .py-файлах,
  созданных через write-инструмент, с byte-verify (`assert 'строка'.encode() == b'...'`).
  Для argv-аргументов — импорт из `scripts/build_cyrillic.py`.
- **R3** Пути с кириллическими сегментами получать через `glob.glob(..., recursive=True)`,
  не вписывать вручную.
- **R4** `subprocess.run(argv_list, shell=False)`. Слэши только `/`. При ПУСТОМ пароле ключ
  `/P` вообще НЕ передавать в 1cv8.
- **R5** Точные параметры — только из этого ТЗ и из argparse-исходников утилит. Ничего не угадывать.
- **R9** Формат `/N` для 1cv8: один аргумент `'/N' + user` (слитно, без кавычек в argv).
  Для утилит с argparse (`db-load-xml.py`, `epf-build.py`) — отдельные аргументы `-UserName <user>`.

## Что сделать

### 1. `scripts/v8args.py` (ASCII-only исходник)

Функции, каждая возвращает список аргументов argv (для `subprocess.run`):

```python
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_cyrillic import build_user, build_ext_name

def load_project():   # читает .v8-project.json -> dict
def designer_load_extension_args(update_db: bool) -> list   # db-load-xml.py + все параметры
def epf_build_args(source_xml: str, output_epf: str) -> list  # epf-build.py + параметры
def enterprise_execute_epf_args(epf_path: str, out_log: str) -> list  # 1cv8.exe ENTERPRISE /Execute
def designer_delete_extension_args() -> list  # 1cv8.exe DESIGNER /DeleteExtension (fallback-путь)
```

`enterprise_execute_epf_args` — точно такой вид (порядок и состав):
```
[1cv8.exe, 'ENTERPRISE', '/S', 'localhost/dev_neirodoc_x', '/N<Администратор>',
 '/Execute', '<epf_path>', '/DisableStartupDialogs', '/DisableStartupMessages',
 '/Out', '<out_log>']
```
— БЕЗ `/P` (пароль пустой). `/S` — один аргумент `server/ref`.

`designer_delete_extension_args`:
```
[1cv8.exe, 'DESIGNER', '/S', 'localhost/dev_neirodoc_x', '/N<Администратор>',
 '/DeleteExtension', '<имя_расширения>', '/DisableStartupDialogs', '/Out', '<log>']
```

Все функции получают пути к exe/базе из `load_project()` + константы модуля (V8_EXE и т.п.).
`--dry-run` не нужен (это библиотека, не скрипт).

### 2. `docs/1c-launch-recipes.md`

Документ-справка. Для каждого сценария — назначение, точный Python argv-список (как вызывать
через `v8args.py`), и что считать успехом (строки лога):

- **Загрузка CFE (двухпроходная)**: 1-й вызов `db-load-xml.py` БЕЗ `-UpdateDB`, 2-й С `-UpdateDB`.
  Успех: отсутствие `Error`/`Exception` в stdout и exit=0 у обоих вызовов; предупреждения
  («already loaded» и т.п.) — не ошибка.
- **Удаление CFE**: `1cv8 DESIGNER /DeleteExtension` (может не работать в этом билде — тогда
  это фиксируется в W1; рецепт всё равно записать с пометкой «статус неизвестен, проверяется в WV»).
- **Сборка EPF**: `epf-build.py` (успех: exit=0 и файл `.epf` создан, размер > 0).
- **Запуск EPF headless**: `1cv8 ENTERPRISE /Execute` (успех: процесс завершился сам за < 180 сек
  — обязательство самозакрытия лежит на EPF; внешний таймаут — страховка).

### 3. `scripts/build_cyrillic.py` — дополнить (не ломая существующие функции)

- `build_constants()` → список имён 5 констант. Имена сверить с `os.listdir('src/cfe/neurodoc-summary/Constants')`.
  Строить строки из inline-литералов с byte-verify (как `build_user()`: `assert` против
  Unicode-последовательностей). НЕ парсить каталоги в рантайме — builders должны быть статичны.
- `build_register_name()` → имя регистра (сверить с `os.listdir('.../InformationRegisters')`).
- `build_module_name()` → имя модуля (сверить с `os.listdir('.../CommonModules')`).

Каждый builder: `assert built == expected_unicode` внутри функции (self-verify, как
`_verify` у существующих), где expected — inline-литерал рядом.

## Проверка (прогнать самому, результат — в отчёт)

```bash
python3 - <<'EOF'
import sys; sys.path.insert(0, 'scripts')
from v8args import designer_load_extension_args, epf_build_args, enterprise_execute_epf_args
print(designer_load_extension_args(update_db=False))
print(designer_load_extension_args(update_db=True))
print(epf_build_args('src/epf/CheckCFE/CheckCFE.xml', 'tests/tools/CheckCFE.epf'))
print(enterprise_execute_epf_args('tests/tools/CheckCFE.epf', 'tests/logs/epf-out.log'))
from build_cyrillic import build_constants, build_register_name, build_module_name
print(build_constants()); print(build_register_name()); print(build_module_name())
EOF
```
Ожидание: argv-списки с корректной кириллицей (Администратор, имя расширения); БЕЗ `/P`;
`-UpdateDB` только во втором load-argv. BOM-проверка новых файлов: первые байты не `\xef\xbb\xbf`.

## Что вернуть (отчёт)

- Список созданных/изменённых файлов.
- Вывод проверочного блока (argv-списки целиком).
- Подтверждение: BOM отсутствует, существующие функции `build_cyrillic.py` не изменены (только добавлены).
- Не более 15 строк текста сверх выводов.