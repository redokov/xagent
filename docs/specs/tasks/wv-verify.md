# Задача WV: Интеграционная приёмка — полный цикл на живой базе

Проект: `C:/MyProjects/1cDevTry/`. Все пути — от корня. Python: `python3`.

## Вход (готово)

- `scripts/wrap/validate_cfe.py`, `scripts/wrap/load_cfe.py`, `scripts/wrap/unload_cfe.py`
- `scripts/wrap/build_epf.py`, `scripts/wrap/run_epf.py`
- `src/epf/CheckCFE/` — XML-исходники EPF-пробы (с самозакрытием)
- База: `localhost/dev_neirodoc_x`, пользователь `Администратор`, пароль пустой.

## Цель

Доказать и зафиксировать два воспроизводимых навыка:

- **N1**: XML → загруженное/обновленное расширение в базе (двухпроходно, идемпотентно).
- **N2**: XML → собранный EPF → headless-запуск → результат в `tests/logs/epf_result.txt`.

Правило: **запускаешь только команды из этого ТЗ**. Ошибку не чинишь — возвращаешь полный лог.
2-attempt rule: повторная та же ошибка → СТОП + отчёт.

## Шаги (по порядку; каждый фиксируй: команда → exit code → ключевые строки лога)

### Шаг 1. Unit-тесты
```bash
python3 -m pytest tests/unit/ -q
```
Ожидание: все зелёные. Если нет — СТОП (не чинить).

### Шаг 2. Валидация CFE
```bash
python3 scripts/wrap/validate_cfe.py
```
Ожидание: exit 0, «All CFE XML validated OK».

### Шаг 3. Загрузка CFE (N1) — первый полный прогон
```bash
python3 scripts/wrap/load_cfe.py
```
Ожидание: exit 0. Двухпроходный лог в `tests/logs/load_cfe-*.log`: 1-й проход без `-UpdateDB`,
2-й с `-UpdateDB`; в обоих нет `Error|Exception|Ошибка:` в финальных строках.
Это занимает 1–10 минут — ждать, не перезапускать.

### Шаг 4. Повторная загрузка (идемпотентность N1)
```bash
python3 scripts/wrap/load_cfe.py
```
Ожидание: exit 0 снова (двухпроходная стратегия должна переваривать уже существующее расширение).

### Шаг 5. Сборка EPF-пробы (N2, часть 1)
```bash
python3 scripts/wrap/build_epf.py --source src/epf/CheckCFE.xml --out tests/tools/CheckCFE.epf
```
(Корневой XML — `src/epf/CheckCFE.xml`, дети — в соседнем каталоге `src/epf/CheckCFE/`;
иерархическая раскладка Designer: root-XML + каталог-тёзка рядом, как в build/epf/CheckConstants.*)
Ожидание: exit 0, файл `tests/tools/CheckCFE.epf` создан (размер > 0).
Проверь: `python3 -c "import os; print(os.path.getsize('tests/tools/CheckCFE.epf'))"`.

### Шаг 6. Запуск EPF headless (N2, часть 2) — главный шаг
```bash
python3 scripts/wrap/run_epf.py --epf tests/tools/CheckCFE.epf
```
Ожидание: exit 0 за < 180 сек; процесс 1cv8 завершился сам; `tests/logs/epf_result.txt`
содержит строки: `TS=`, хотя бы одну `CONST=` (значения или `<missing>`), `DONE=1`.
Если `EXT=`-строки есть — записать в отчёт, какие расширения видны (должно быть наше).

### Шаг 7. Контроль содержимого
```bash
python3 - <<'EOF'
data = open('tests/logs/epf_result.txt', encoding='utf-8-sig').read()
print(data)
assert 'DONE=1' in data
EOF
```
Зафиксировать: все 5 констант присутствуют? Какая строка EXT у нашего расширения?

### Шаг 8. (Опционально, если быстро) Удаление CFE
```bash
python3 scripts/wrap/unload_cfe.py
```
Известно: Designer `/DeleteExtension` в этом билде может не поддерживаться. Любой исход
(0 или 3) — записать exit и одну строку лога; это не блокирует приёмку. При exit 0 —
перезапустить Шаг 3 (доказательство загрузки с нуля).

## Критерии приёмки (заполнить в отчёте)

- [ ] Шаги 1–7: exit 0 везде (Шаг 8 — любой).
- [ ] `epf_result.txt`: `DONE=1` + 5 `CONST=` строк + (если есть) `EXT=` с нашим расширением.
- [ ] Оба прогона Шага 3/4 успешны (идемпотентность).

## Отчёт

Таблица: Шаг | Команда | exit | Ключевой вывод (1-2 строки). Плюс содержимое `epf_result.txt` целиком.
Плюс список того, что НЕ получилось (если есть) с последними 10 строками соответствующего лога.
Не чинить, не перезапускать более 1 раза на шаг. Всё остальное — за ведущим.