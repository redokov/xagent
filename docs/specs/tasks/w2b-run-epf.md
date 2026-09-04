# Задача W2b: Запуск EPF headless + EPF-проба CheckCFE

Проект: `C:/MyProjects/1cDevTry/`. Все пути — от корня. Python: `python3`.

## Вход (готово)

- `scripts/v8args.py` — `enterprise_execute_epf_args(epf_path, out_log)`: argv для
  `1cv8.exe ENTERPRISE /Execute <epf>` (БЕЗ `/P` — пароль пустой; `/N` слитно).
- `scripts/wrap/build_epf.py` — сборка EPF (фаза W2a).
- Образец структуры XML исходников EPF: `build/epf/CheckConstants/` (корневой `CheckConstants.xml`,
  `Ext/ObjectModule.bsl`, `Forms/Форма.xml`, `Forms/Форма/Ext/Form.xml`,
  `Forms/Форма/Ext/Form/Module.bsl`). Изучить, скопировать как основу.

## Цель

1. EPF-проба `src/epf/CheckCFE/` — XML-исходники обработки, которая: пишет диагностический файл
   (timestamp, список расширений, значения констант) и **сама завершает работу 1С**
   (это ключевой фикс прошлой ошибки: EPF без самозакрытия висел бесконечно).
2. `scripts/wrap/run_epf.py` — headless-запуск EPF с таймаутом, kill-страховкой и проверкой результата.

## Правила (нарушение = переделка)

- **R1** Только Python/XML/BSL, без BOM. **R2** кириллические BSL-тексты — генерировать
  Python-скриптом с byte-verify (образец: `scripts/build_form_module.py` — прочти его).
- **R3** Пути с кириллицей («Форма») — `glob.glob()`; копирование — `shutil.copytree` +
  `glob` для доступа к кириллическим подкаталогам.
- **R4** `subprocess.run(argv, shell=False)`, слэши `/`. **R8** 2-attempt rule.
- **R6 (главный)** Модуль формы EPF ОБЯЗАН заканчиваться `ЗавершитьРаботуСистемы(Ложь);`
  внутри `ПриОткрытии`. Внешний таймаут (run_epf) — только страховка.
- Реальный запуск 1С в этой фазе — НЕ делать (это фаза WV). Только unit-тесты и dry-run.

## 1. EPF-проба `src/epf/CheckCFE/`

- Скопировать структуру `build/epf/CheckConstants/` → `src/epf/CheckCFE/`.
- В корневом `CheckCFE.xml` и `Forms/Форма.xml`: заменить имя объекта `CheckConstants` →
  `CheckCFE` (замену делать Python-скриптом, не руками; UUID оставить — они уникальны для
  исходников, дубликат в другой обработке допустим).
- Модуль формы (`Forms/Форма/Ext/Form/Module.bsl`) — сгенерировать скриптом
  `scripts/build_checkcfe_module.py` (по образцу `build_form_module.py`). Содержимое (BSL):

```
&НаКлиенте
Процедура ПриОткрытии(Отказ)
	Результат = "";
	Результат = Результат + "TS=" + Строка(ТекущаяУниверсальнаяДатаВМиллисекундах()) + Символы.ПС;
	// расширения
	Попытка
		Для каждого Расш Из РасширенияКонфигурации.Получить() Цикл
			Результат = Результат + "EXT=" + Расш.Имя + ";версия=" + Расш.Версия + Символы.ПС;
		КонецЦикла;
	Исключение
		Результат = Результат + "EXT_ERROR=" + ОписаниеОшибки() + Символы.ПС;
	КонецПопытки;
	// константы
	Имена = Новый Массив;
	Имена.Добавить("<конст1>");
	// ... все 5 имён констант (из scripts/build_cyrillic.py build_constants())
	Для каждого Имя Из Имена Цикл
		Попытка
			Результат = Результат + "CONST=" + Имя + "=" + Строка(Константы[Имя].Получить()) + Символы.ПС;
		Исключение
			Результат = Результат + "CONST=" + Имя + "=<missing>" + Символы.ПС;
		КонецПопытки;
	Результат = Результат + "DONE=1" + Символы.ПС;
	ЗаписьТекста = Новый ЗаписьТекста("C:/MyProjects/1cDevTry/tests/logs/epf_result.txt");
	ЗаписьТекста.ЗаписатьСтроку(Результат);
	ЗаписьТекста.Закрыть();
	ЗавершитьРаботуСистемы(Ложь);
КонецПроцедуры
```

- Имена констант в `Имена.Добавить(...)` — строить в Python-генераторе из
  `build_cyrillic.build_constants()` (не inline в BSL руками): генератор собирает BSL-текст
  программно и пишет в файл с byte-verify (`assert` на несколько известных фрагментов).
- BSL-текст проверяй: `ЗавершитьРаботуСистемы(Ложь)` — ровно один раз, последняя строка перед
  `КонецПроцедуры`.
- `ObjectModule.bsl` оставить как в образце (пустой/стандартный).

## 2. `scripts/wrap/run_epf.py`

CLI: `python3 scripts/wrap/run_epf.py --epf <path> [--result tests/logs/epf_result.txt] [--timeout 180] [--dry-run]`.

Логика:
1. `--dry-run`: JSON `{"argv": enterprise_execute_epf_args(...), "timeout": N}` и exit 0.
2. Удалить старый `--result`-файл (если есть) перед запуском.
3. `v8args.enterprise_execute_epf_args(epf, out_log)` → `subprocess.run(..., timeout=timeout)`.
   `out_log` = `tests/logs/epf-1c-out-<ts>.log`.
4. `subprocess.TimeoutExpired` → kill процесса, exit `4`, лог.
5. После завершения: проверить `--result`-файл существует и содержит строку `DONE=1`
   → exit `0`. Если процесс завершился, но файла нет / нет `DONE=1` → exit `3`
   (в лог — последние 20 строк `out_log`).
6. Лог скрипта: `tests/logs/run_epf-<ts>.log` (JSONL).
7. Exit codes: `0` EPF_OK; `3` EPF_NO_RESULT; `4` TIMEOUT/INFRA.

## 3. Unit-тесты: `tests/unit/test_wrap_epf_run.py`

1. `test_dry_run_argv`: `run_epf.py --epf X --dry-run` — argv: `/Execute`, `X`, `/Out`,
   `/DisableStartupDialogs`; НЕТ `/P`; `/N` слитно с `build_user()`.
2. `test_timeout_kills`: мок subprocess → `TimeoutExpired` → скрипт вернул 4.
3. `test_result_check`: tmp_path с файлом `DONE=1` → мок subprocess exit 0 → скрипт вернул 0;
   без файла → 3.
4. `test_bs_module_selfcloses`: прочитать сгенерированный `src/epf/CheckCFE/**/Module.bsl`
   (glob!) — содержит `ЗавершитьРаботуСистемы(Ложь)` ровно 1 раз.

## Проверка (прогнать самому)

```bash
python3 scripts/build_checkcfe_module.py        # генерирует Module.bsl + byte-verify asserts
python3 - <<'EOF'
import glob
p = glob.glob('src/epf/CheckCFE/**/Module.bsl', recursive=True)
print(p)
data = open(p[0], 'rb').read()
assert data[:3] != b'\xef\xbb\xbf', 'BOM!'
assert 'ЗавершитьРаботуСистемы(Ложь)'.encode('utf-8') in data
print('OK', len(data), 'bytes')
EOF
python3 -m pytest tests/unit/ -q
python3 scripts/wrap/run_epf.py --epf tests/tools/CheckCFE.epf --dry-run
```

## Что вернуть (отчёт)

- Список файлов (src/epf/CheckCFE дерево + scripts + tests).
- Вывод блока проверки Module.bsl (путь, OK, размер).
- Вывод pytest (последние 3 строки) + dry-run JSON + exit-коды.
- ≤ 10 строк текста.