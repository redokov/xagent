# Task 30 — Прогон Vanessa: моки + оба feature + отчёт

Фаза 6 плана. Запускается ТОЛЬКО после GUI-префлайт чека (интерактивная сессия подтверждена основным потоком).

## Инфраструктура

Моки (после — обязательно остановить):

1. Здоровый: `python scripts/start_mocks.py` (поднимет 11434 LLM + 8004 neuronir; идемпотентно). Проверить `curl POST /v1/chat/completions` → 200.
2. FAIL-мок: `MOCK_LLM_PORT=11499 MOCK_LLM_FAIL=1 python tests/mock_llm_server.py` (фон, лог в tests/logs/mock-11499-fail.log). Проверить POST → 500.
3. AUTH-мок: `MOCK_LLM_PORT=11498 MOCK_LLM_REQUIRE_AUTH=1 python tests/mock_llm_server.py` (фон, tests/logs/mock-11498-auth.log). Проверить POST без Authorization → 401, с Bearer → 200.

(Порты 11498/11499 вместо «оба на 11499 последовательно» из дизайна — разрешение конфликта см. task-29, отражено в отчёте.)

## Прогон

```
python tests/run_vanessa.py --feature tests/features/10-ut-12-llm-check.feature
python tests/run_vanessa.py --feature tests/features/07-ui-llm-check.feature
```

Логи VA и jstil — под tests/logs/ (run_vanessa.py кладёт их сам). Если сценарий падает на выдуманном шаге — прочитать фактический текст ошибки из лога, ОДНО исправление формулировки шага в feature-файле допустимо (только шаг, не тестируемый код), повторный прогон. Больше одной правки на сценарий — СТОП, вернуть ошибку.

После прогонов: `python scripts/stop_mocks.py` (все три порта).

## Артефакт: docs/llm-test-button/test-report.md

Содержимое (кратко, таблицы):

- Дата прогона, feature,passed/failed по сценариям (LLM-CHECK-1..5, UI-1..3).
- Для каждого FAIL: имя сценария + фактический текст ошибки из лога VA (до 5 строк).
- Отклонение от дизайна: порты моков 11498/11499 (обоснование — см. task-29).
- Статус фичи: DONE / DONE-WITH-FAILS (со списком) / BLOCKED.

## Результат агенту

Путь к отчёту + итоговая строка passed/failed по каждому feature. Полные логи НЕ пересылать в основной поток.
