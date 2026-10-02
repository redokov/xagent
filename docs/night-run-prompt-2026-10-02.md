# Ночной прогон 2026-10-02/03 — промпт для запускающей сессии

> Запуск: `pi --model wormsoft/qwen/qwen3.8:27b` из `C:/MyProjects/1cDevTry/`.
> ЭТОТ файл — сам текст промпта. Всё проверено в подготовительной сессии 02.10:
> night-real-01/02 PASS, shot-фичи PASS, сниппеты PASS, коммит 225779f5 запушен.

---

Ты работаешь в проекте `C:/MyProjects/1cDevTry/` — расширение 1С:Документооборот
«neurodoc-summary» (НейроРезюме). База: dev_neirodoc_x на localhost, пользователь
Администратор, пароль пустой. Платформа 8.5.4.1683. Сессия интерактивная
(видимый десктоп, TestClient может открывать окна).

**Субагентов запускай ПОСЛЕДОВАТЕЛЬНО (не параллельно), модель
`wormsoft/qwen/qwen3.8:27b` (указывай её в каждом Agent-вызове явно), один
агент = одна фаза. Лёгкие проверки (grep, curl, запуск сниппета/скрипта) делай
САМ — не порождай агента ради одной команды.**

═══════════════════════════════════════════════════════════════════
ФАЗА 0 — АВТОНОМНОСТЬ (делай САМ, ~2K токенов, сразу)
═══════════════════════════════════════════════════════════════════

1. Взведи продолжение после сброса 2ч-биллинг-окна wormsoft:
   `python scripts/arm_cont_after_reset.py --repeat 8 --ttl 14 --watchdog`
   (внешний взвод по $PI_SESSION_FILE ЭТОЙ сессии; --watchdog поднимет
   внешний сторож scripts/night_watchdog.py --loop).
2. Проверь взвод: `python scripts/arm_cont_after_reset.py --check` —
   файл сессии должен совпадать с текущей сессией, repeat=8.
3. Heartbeat: каждые 2–5 минут дописывай строку в
   `tests/logs/night_heartbeat.log` (формат: ISO-время + текущая фаза/шаг).
   Все промежуточные результаты — сразу на диск.
4. Если придёт сообщение «продолжи» — это НОРМА: продолжай с места
   остановки (по heartbeat и отчётам фаз).

═══════════════════════════════════════════════════════════════════
ФАЗА A — БАЗОВЫЙ РЕГРЕСС НА МОКАХ (субагент, ~15K токенов)
═══════════════════════════════════════════════════════════════════

Gate A: регресс 17/17 PASS.

Агент `general-purpose`, модель qwen. ТЗ:
1. `python scripts/start_mocks.py` — моки llm 11434 + neuronir-mock 8004
   (проверка здоровья через POST, не GET). Если «port occupied, health failed»
   — инфраструктурная ошибка, СТОП с текстом.
2. Пречистка UI-мусора: `python scripts/run_snippet.py
   scripts/snippets/p3_cleanup.bsl --tag nrA1` и `subs_fix.bsl --tag nrA2`.
3. `python scripts/run_all.py` (12 фич + UT, таймаут инструмента 3600 с).
   Verdict — только из SUMMARY (run_all exit 0 = всё PASS).
4. FAIL любой фичи → перезапусти ЭТУ фичу через `python tests/run_vanessa.py
   --feature <имя> --timeout 900` (2 попытки max), приложи текст ошибки из
   свежего tests/logs/va_1c_*.log. Повторный FAIL → СТОП, классифицируй
   (мок? кластер? код?).

Стоп-условие фазы: gate не пройден ×2 → отчёт и стоп.

═══════════════════════════════════════════════════════════════════
ФАЗА B — РЕАЛЬНЫЕ СЕРВИСЫ: neuronir + wormsoft qwen (субагент, ~20K)
═══════════════════════════════════════════════════════════════════

Gate B: night-real-01 и night-real-02 PASS.

Агент `general-purpose`, модель qwen. ТЗ:
1. Останови мок neuronir (порт 8004): найди PID слушателя 8004
   (`powershell Get-NetTCPConnection -LocalPort 8004 -State Listen`) и
   `taskkill /F /PID <pid>`. Мок llm 11434 НЕ трогай. Запомни PID для возврата.
2. Подними РЕАЛЬНЫЙ neuronir (порт 8000):
   `(cd C:/MyProjects/neurodoc && ./.venv/Scripts/uvicorn.exe neironir.main:app
   --host 127.0.0.1 --port 8000 > C:/MyProjects/1cDevTry/tests/logs/night_neuronir_stdout.log
   2> C:/MyProjects/1cDevTry/tests/logs/night_neuronir_stderr.log & )` —
   паттерн субшелла обязателен (иначе процесс умрёт с командой).
   Проверь: `curl -m 10 http://127.0.0.1:8000/api/v1/health` (старт до 30 с).
3. Подними shim: `(cd C:/MyProjects/1cDevTry && python tests/real_neuronir_shim.py
   > tests/logs/night_shim_stdout.log 2>&1 & )`. Шим: 8004→8000, LF→CRLF
   нормализация multipart 1С, output_format=md, пейсинг опроса 1.5 с.
   Проверь health: `curl -m 5 http://127.0.0.1:8004/api/v1/health`.
4. Подними wormsoft-прокси: `(cd C:/MyProjects/1cDevTry && python
   tests/wormsoft_proxy.py > tests/logs/night_wormsoft_proxy_stdout.log 2>&1 & )`.
   Проверь: `curl -m 5 http://127.0.0.1:11500/health`.
5. Константы: `python scripts/run_snippet.py scripts/snippets/night_set_real.bsl
   --tag nrB1` (VERDICT: PASS).
6. `python tests/run_vanessa.py --feature night-real-01 --timeout 900`,
   затем `--feature night-real-02 --timeout 900`. Verdict — parse_va_results
   на свежем va_1c_*.log (PYTHONPATH=scripts python -c "...parse_1c_log...").
   Ожидаемо: COMPLETED + резюме на русском от qwen + PII-ассерты.
   FAIL → 1 повтор; повторный FAIL → СТОП + приложи: текст ошибки из лога,
   хвост tests/logs/night_shim.log, tail tests/logs/night_neuronir_stderr.log,
   tail tests/logs/wormsoft_usage.log (пустой content → смотри reasoning).
7. Обратный переключатель: `night_set_mock.bsl --tag nrB2` (VERDICT: PASS).
   Останови shim (8004), proxy (11500), реальный neuronir (8000) — taskkill
   по Windows-PID (Get-NetTCPConnection; git-bash $! — не Windows PID!).
   Мок neuronir 8004 верни: `python scripts/start_mocks.py`.

Зачем: доказать, что расширение работает с боевой цепочкой (реальная очистка
PII ~25 с/файл + реальная суммаризация qwen ~10-20 с). Ассерты night-real-*
уже ослаблены: COMPLETED + резюме >20 симв. + отсутствие сырых PII.

═══════════════════════════════════════════════════════════════════
ФАЗА C — ДОКУМЕНТАЦИЯ СО СКРИНАМИ (субагент, ~15K токенов)
═══════════════════════════════════════════════════════════════════

Gate C: все 7 PNG перегенерированы, фичи 40/41/42 PASS.

Агент `general-purpose`, модель qwen. ТЗ:
1. Нужны ТРИ мок-LLM инстанса (для 40-shot-settings):
   `python scripts/start_mocks.py` (11434), затем отдельно:
   `(MOCK_LLM_PORT=11499 MOCK_LLM_FAIL=1 python tests/mock_llm_server.py > tests/logs/night_mockllm_11499.log 2>&1 & )`
   `(MOCK_LLM_PORT=11498 MOCK_LLM_REQUIRE_AUTH=1 python tests/mock_llm_server.py > tests/logs/night_mockllm_11498.log 2>&1 & )`
2. `python tests/run_vanessa.py --feature 40-shot-settings --timeout 900`
   → PASS, PNG в docs/user-guide/img/: settings_form, settings_check_ok,
   settings_check_err500, settings_check_err401 (размер ~1936x1048; 255x85
   = снято не то окно — перегон фичи).
3. `--feature 41-shot-process --timeout 900` → process_list, process_card.
4. `--feature 42-shot-register --timeout 900` → register_list (нужны записи
   «протокол изменений» из Фазы A — поэтому фаза C строго ПОСЛЕ A).
5. Вычитай docs/user-guide.md (скилл ru-text режим review): факты должны
   соответствовать скринам и текущему UI; путь «Нейро-резюме → Настройки
   нейро-резюме»; таблица диагностики без изменений.
6. Итог фазы: список PNG + размеры (python PIL) + вердикты 3 фич.

═══════════════════════════════════════════════════════════════════
ФАЗА D — ФИНАЛИЗАЦИЯ (делай САМ, ~5K токенов)
═══════════════════════════════════════════════════════════════════

1. Убеди: константы на моках (night_set_mock уже выполнен в фазе B; если
   фаза B упала до п.7 — выполни night_set_mock.bsl обязательно).
2. Все сервисы остановлены (8000/8004/11500 — закрыты; 11434/11498/11499
   моки остановлены). Порты проверь curl'ом.
3. Отчёт `docs/session-2026-10-03-night-report.md`:
   - Фаза A: X/17 PASS (таблица), Фаза B: night-real-01/02 вердикты + пример
     резюме qwen + строки из wormsoft_usage.log (токены/кредиты),
   - Фаза C: PNG + вердикты, Фаза D: чистота портов/констант.
   - Аномалии (stall, 429, рестарты watchdog).
4. `git add -A && git commit -m "Night run 2026-10-03: regression, real
   services, user guide refresh"` + `git push`.
5. НАПИШИ ИТОГ И ОСТАНОВИСЬ. После Фазы D ничего не продолжай.

═══════════════════════════════════════════════════════════════════
BUDGET (soft) и СТОП-УСЛОВИЯ
═══════════════════════════════════════════════════════════════════

| Фаза | Budget | Method |
|---|---|---|
| 0 | ~2K | сам |
| A | ~15K | агент qwen |
| B | ~20K | агент qwen |
| C | ~15K | агент qwen |
| D | ~5K | сам |
| Фаза ×2 от budget | СТОП | классифицируй и жди «продолжи»/утро |

- user-visible ошибка повторилась дважды → СТОП и отчёт.
- Gate не пройден → СТОП и отчёт (не пробуй чинить дальше).
- Ошибки 429/сгорание окна — норма: после сброса «продолжи» придёт само.
- Служба кластера 1С может падать (сегодня падала, 1067): если run_vanessa
  пишет «Свободный рабочий процесс сервера не найден» — проверь
  `sc query "1C:Enterprise 8.5 Server Agent (x86-64)"`; при STOPPED —
  зафиксируй в отчёте и СТОП (нужны права администратора, их у сессии нет).

**Ключевые правила: 1) вся история только wormsoft/qwen; 2) субагенты строго
последовательно; 3) прогресс — на диск (heartbeat); 4) после Фазы D — стоп.**
