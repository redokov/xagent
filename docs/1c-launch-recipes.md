# 1C launch recipes — neurodoc-summary / dev_neirodoc_x

Выверенные командные строки запуска 1С в виде Python-argv-списков.
Все argv генерирует `scripts/v8args.py` (ASCII-only, кириллица — только из
`scripts/build_cyrillic.py`). Запуск всегда: `subprocess.run(argv, shell=False)`.

## Исходные данные (сверено с файлами)

| Параметр | Значение | Источник |
|---|---|---|
| Платформа | `C:/Program Files/1cv8/8.5.4.1683/bin/1cv8.exe` (существует; там же `ibcmd.exe`) | проверено |
| База | серверная `localhost` / `dev_neirodoc_x` | `.v8-project.json` → `databases[0]` |
| Пользователь | `Администратор` (builder: `build_user()`) | `.v8-project.json` + `build_cyrillic.py` |
| Пароль | ПУСТОЙ → ключ `/P` (и `-Password`) в argv **не передаётся** | `.v8-project.json` |
| Имя расширения | `НейроРезюмеСогласования` (builder: `build_ext_name()`) | `src/cfe/neurodoc-summary/Configuration.xml` |
| Каталог CFE | `src/cfe/neurodoc-summary` | проект |
| Утилита загрузки | `C:/Users/r.edokov/.pi/agent/skills/db-load-xml/scripts/db-load-xml.py` | argparse: `-V8Path -InfoBaseServer -InfoBaseRef -UserName -Password -ConfigDir -Mode Full\|Partial -Extension <имя> -UpdateDB` |
| Утилита сборки EPF | `C:/Users/r.edokov/.pi/agent/skills/epf-build/scripts/epf-build.py` | argparse: `-V8Path -InfoBaseServer -InfoBaseRef -UserName -Password -SourceFile <xml> -OutputFile <epf>` |

Объекты расширения (builders в `build_cyrillic.py`): константы — `build_constants()`
(5 шт.), регистр — `build_register_name()`, модуль — `build_module_name()`.

## Как вызывать

```python
import sys, subprocess
sys.path.insert(0, 'scripts')
import v8args

r = subprocess.run(v8args.designer_load_extension_args(update_db=False),
                   capture_output=True, text=True)
print(r.returncode, r.stdout)
```

`v8args.py` читает `server/ref/user/password` из `.v8-project.json`
(`load_project()`) и подставляет exe-пути из констант модуля (`V8_EXE`,
`V8_BIN_DIR`). Работать из корня проекта (CWD = `C:/MyProjects/1cDevTry`).

---

## 1. Загрузка CFE (двухпроходная)

**Назначение:** загрузить расширение из XML-исходников. 1-й вызов — загрузка
без обновления БД, 2-й — с обновлением. Если расширение уже загружено ранее и
не было удалено, 1-й проход может завершиться сообщением «already exists /
уже существует» — это не ошибка (тогда сразу 2-й проход с `-UpdateDB`).

**argv (1-й вызов, БЕЗ `-UpdateDB`):**

```python
v8args.designer_load_extension_args(update_db=False)
# [python, '.../skills/db-load-xml/scripts/db-load-xml.py',
#  '-V8Path', 'C:/Program Files/1cv8/8.5.4.1683/bin',
#  '-InfoBaseServer', 'localhost', '-InfoBaseRef', 'dev_neirodoc_x',
#  '-UserName', 'Администратор',
#  '-ConfigDir', 'C:/MyProjects/1cDevTry/src/cfe/neurodoc-summary',
#  '-Mode', 'Full', '-Extension', 'НейроРезюмеСогласования']
```

**argv (2-й вызов, С `-UpdateDB`):** то же + `'-UpdateDB'` в конце.

**Успех:** exit=0 у ОБОИХ вызовов; в stdout отсутствуют строки с
`Error`, `Exception`, `Ошибка:`. Предупреждения («already loaded»,
`[warning] log contains N rejection(s)` без `Ошибка:`) — не ошибка, но
отображаются.

## 2. Удаление CFE (fallback-путь)

**Назначение:** удалить расширение из базы перед повторной загрузкой.
**Статус неизвестен: может не работать в этом билде — проверяется в WV
(фиксируется в W1).** Рецепт записан; если `/DeleteExtension` не сработает —
использовать альтернативы из `1c-headless-capability`.

**argv:**

```python
v8args.designer_delete_extension_args()
# ['C:/Program Files/1cv8/8.5.4.1683/bin/1cv8.exe', 'DESIGNER',
#  '/S', 'localhost/dev_neirodoc_x',
#  '/NАдминистратор',
#  '/DeleteExtension', 'НейроРезюмеСогласования',
#  '/DisableStartupDialogs',
#  '/Out', 'C:/MyProjects/1cDevTry/tests/logs/designer-delete-ext.log']
```

**Успех:** exit=0 и отсутствие `Error|Exception|Ошибка:` в
`tests/logs/designer-delete-ext.log`; повторная загрузка (рецепт 1) проходит
без «already exists».

## 3. Сборка EPF

**Назначение:** скомпилировать внешнюю обработку из XML-исходников в `.epf`.

**argv:**

```python
v8args.epf_build_args('src/epf/CheckCFE/CheckCFE.xml', 'tests/tools/CheckCFE.epf')
# [python, '.../skills/epf-build/scripts/epf-build.py',
#  '-V8Path', 'C:/Program Files/1cv8/8.5.4.1683/bin',
#  '-InfoBaseServer', 'localhost', '-InfoBaseRef', 'dev_neirodoc_x',
#  '-UserName', 'Администратор',
#  '-SourceFile', 'src/epf/CheckCFE/CheckCFE.xml',
#  '-OutputFile', 'tests/tools/CheckCFE.epf']
```

**Успех:** exit=0 и файл `.epf` создан с размером > 0
(`os.path.getsize(out) > 0`).

## 4. Запуск EPF headless

**Назначение:** выполнить внешнюю обработку на серверной базе без UI.

**argv (точно этот порядок и состав):**

```python
v8args.enterprise_execute_epf_args('tests/tools/CheckCFE.epf', 'tests/logs/epf-out.log')
# ['C:/Program Files/1cv8/8.5.4.1683/bin/1cv8.exe', 'ENTERPRISE',
#  '/S', 'localhost/dev_neirodoc_x',
#  '/NАдминистратор',
#  '/Execute', 'tests/tools/CheckCFE.epf',
#  '/DisableStartupDialogs', '/DisableStartupMessages',
#  '/Out', 'tests/logs/epf-out.log']
```

БЕЗ `/P` (пароль пустой). `/S` — один аргумент `server/ref`. `/N` — слитно.

**Успех:** процесс завершился САМ за < 180 сек — обязательство самозакрытия
лежит на EPF (он обязан вызвать `ЗавершениеРаботы`/выгрузку и закрытие);
внешний таймаут (`subprocess.run(..., timeout=180)`) — только страховка.
Результаты проверки — в `tests/logs/epf-out.log` (и в stdout процесса).
