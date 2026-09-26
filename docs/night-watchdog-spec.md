# Спецификация: night watchdog — автопродолжение ночи без зависимости от живого pi-процесса

> Источник: инцидент ночи 19/20.09.2026. Резюме анализа (доказательства в
> `build/test/night_analysis.md`):

- Механизм cont-after-reset расширения pi-billing-window работает ТОЛЬКО
  пока жив pi-процесс, показывающий вооружённую сессию (poller in-process).
- Прошлой ночью (18.09) механизм сработал 8 раз — процесс жил всю ночь.
- Этой ночью процесс ночного диспетчера умер ~00:07 (последний LLM-вызов
  00:06:16, каскад 429 до 00:06:58; после — ни одного тика тикера, сброс окна
  #300 в ~00:16 не произошёл вообще: сбросы ленивые, их делает живой процесс).
  Машина была выключена/спала 00:07→05:04 (провал в System-журнале).
  Единственное «продолжение» в 22:16 было РУЧНЫМ («продолжай», за 19 с до
  грейса — расширение шлёт «продолжи» и не раньше 60 с после сброса).
  `repeat=20` в arms.json не тронут, TTL флага сгорел в 06:16.
- Вывод: нужен ВНЕШНИЙ по отношению к pi сторож, который переживает смерть
  терминала/процесса и перезапускает ночную сессию headless.

## Контракты, на которые опираемся (проверено, не менять)

- Состояние окна: `~/.pi/agent/pi-billing-window.json`
  `{provider, windowStartedAt(ms), windowMs(=7 200 000), lastResetAt(ms),
  resetCount, callsInWindow, firstCallEmittedAt?, last429At?}`.
- Флаги: `~/.pi/agent/pi-billing-window-arms.json` — map по полному пути
  файла сессии; запись `{repeat, armedAt, lastResetAtAtArm, expiresAt,
  phase?: "armed"|"pending", lastFireAt?}`.
- Живой pi-процесс с武装 сессией сбрасывает окно в течение секунд от границы
  (boundary-timer), БЕЗ флага — в течение ≤5 мин (тикер TICK_MS=5 мин).
  ⇒ «`lastResetAt` не продвинулся за границу в течение грейса+запаса» =
  живого процесса НЕТ (сильный сигнал, отдельные окна/процессы не важны —
  состояние глобальное на машину).
- Headless-продолжение сессии: `pi --session <uuid> --print "продолжи"`
  из cwd проекта (должно дописывать ту же сессию — верифицируется отдельной
  задачей до сдачи).

## 1. `scripts/night_watchdog.py` (новый)

Режимы:
- `--once` — одна проверка и выход (для Task Scheduler).
- `--loop` — вечный цикл: проверка каждые 60 с (для запуска детачем из
  arm-скрипта). Выход по тем же стоп-условиям.
- `--status` — печать конфига и последнего решения, выход.

Конфиг (единый на машину, путь `~/.pi/agent/night-watchdog.json`):
```json
{
  "sessionKey": "C:\\...\\sessions\\--c--MyProjects-1cDevTry--\\2026-..._<uuid>.jsonl",
  "sessionId": "<uuid>",
  "cwd": "c:/MyProjects/1cDevTry",
  "piCommand": ["pi"] или ["node", "C:\\...\\pi-coding-agent\\dist\\bundle\\cli.js"],
  "prompt": "продолжи",
  "repeat": 20, "fired": 0,
  "armedAt": <ms>, "until": <ms>,
  "graceMs": 60000, "slackMs": 480000, "quietSec": 180,
  "stopFile": "build/test/night_status.json",   // опц., относительный к cwd
  "stopKey": "tasks.settings_form.status", "stopValue": "done"  // опц.
}
```
Запись атомарная (tmp + os.replace), под простым lock-файлом
`~/.pi/agent/night-watchdog.lock` (O_EXCL, захват ≤120 с, протухший — снять).

### Чистое ядро решения (обязательна тестируемость без Windows/файлов):

```python
def decide(state, cfg, now_ms, *, armed, stop_satisfied, quiet) -> str
# "fire" | "wait:<причина>" | "stop:<причина>"
```
Порядок:
1. stop: `cfg.fired >= cfg.repeat` → `stop:repeat-exhausted`;
   `now >= cfg.until` → `stop:until`;
   `not armed` → `stop:disarmed` (arms-запись для sessionKey исчезла);
   `stop_satisfied` → `stop:done-marker`.
2. `state is None` → `wait:no-state`.
3. `boundary = state.windowStartedAt + state.windowMs`.
4. `state.lastResetAt >= boundary` → `wait:window-alive` (кто-то жив и уже
   сбросил окно).
5. `now < boundary + graceMs + slackMs` → `wait:too-early`.
6. `not quiet` → `wait:session-busy` (mtime файла сессии свежее quietSec —
   вдруг кто-то пишет).
7. иначе → `fire`.

`quiet` вычисляет обёртка: возраст mtime файла sessionKey ≥ quietSec
(отсутствие файла = quiet). `stop_satisfied`: прочитать stopFile (JSON),
достать по точечному пути stopKey, сравнить с stopValue (файл/ключ
отсутствуют → False).

### Действие fire (`--once`/`--loop` общее)

1. Собрать команду: `piCommand + ["--session", sessionId, "--print", prompt]`,
   cwd=cfg.cwd (создать build/test/ при необходимости).
2. Запустить ОТДЕЛЬНЫМ процессом (Windows: DETACHED_PROCESS |
   CREATE_NEW_PROCESS_GROUP; POSIX: start_new_session=True), stdout/stderr —
   ДОПОЛНЯТЬ в `<cwd>/build/test/watchdog.log` (с меткой времени и заголовком
   строки запуска). НЕ ждать завершения.
3. В конфиге: `fired += 1`, `lastFireAt = now` (атомарно, под lock).
4. Записать строку решения в `<cwd>/build/test/watchdog_status.json`
   `{lastCheckAt, lastDecision, fired, sessionKey}` (диагностика утром).

`--loop` между итерациями спит 60 с; каждая итерация = тот же путь, что
`--once`. Все исключения — в watchdog.log, не ронять цикл.

Резолюция `piCommand` в `--loop/--once`, если в конфиге нет: `shutil.which("pi")`
→ `["node", <cli.js>]`, cli.js = `~/.pi/agent/npm/…` НЕ существует — искать в
`%APPDATA%/npm/node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js`
(EnvVar APPDATA). Не нашли → `wait:no-pi`.

## 2. Правки `scripts/arm_cont_after_reset.py`

- Новый флаг `--watchdog` (совместим с `--repeat N`): дополнительно записать
  конфиг night-watchdog (см. §1) с `repeat` = тому же N, `fired=0`,
  `armedAt=now`, `until = now + max(12ч, N*2ч)`, `piCommand` = резолв как в
  §1 (записать РЕЗОЛЬВНУТЫЙ список в конфиг), `stopFile/stopKey/stopValue`
  как выше; затем запустить `night_watchdog.py --loop` детачем (Popen без
  wait, флаги как в §1; лог в build/test/watchdog.log; игнорировать ошибки
  запуска — Task Scheduler покроет). Повторный вызов с `--watchdog`
  перезаписывает конфиг (перевзвод) — это норм.
- Новый флаг `--off`: удалить запись arms для ключа сессии И конфиг watchdog
  (`~/.pi/agent/night-watchdog.json`, если его sessionKey совпадает). Это
  штатный способ диспетчера закончить ночь (шаг T5).
- Существующее поведение/вывод не ломать. `--status` дополнительно печатает
  watchdog-конфиг, если есть.
- Экспортировать резолюцию piCommand и работу с конфигом watchdog как
  импортируемые функции (их будут тестировать).

## 3. `scripts/register_night_watchdog.py` (новый)

- Регистрирует per-user задачу Task Scheduler «PiNightWatchdog»:
  триггер каждые 5 минут, действие:
  `python <abs>/night_watchdog.py --once` (абсолютные пути!),
  настройки StartWhenAvailable (догоняет пропущенные запуски после
  сна/выключения), MultipleInstances=IgnoreNew.
  Реализация через powershell.exe Register-ScheduledTask /
  New-ScheduledTaskSettingsSet (schtasks.exe не умеет StartWhenAvailable).
  Ошибка регистрации (нет прав/политика) — понятный вывод, код 1, НЕ падать
  молча; `--remove` удаляет задачу, `--status` показывает.
- Идемпотентно (повторная регистрация перезаписывает).

## 4. Тесты (новые, python)

`tests/test_night_watchdog.py`:
- decide(): все ветки — no-state, window-alive, too-early (граница+grace-1мс,
  граница+grace+slack-1мс), session-busy, fire (все условия), стоп-ветки
  (repeat, until, disarmed, done-marker). Параметризация по времени.
- конфиг/lock: атомарная запись, lock-захват, протухший lock снимается.
- резолв piCommand (monkeypatch which/APPDATA).
- stop_satisfied: файл есть/нет, ключ есть/нет, значение совпало/нет,
  вложенный путь "tasks.settings_form.status".
- spawn-команда: build_spawn_command(cfg) возвращает ожидаемый список argv.
Запуск: `python -m pytest tests/test_night_watchdog.py` (или unittest —
файл должен работать и так, и так).

`tests/test_arm_watchdog.py` (для §2): вызов флагов через функции-обёртки
(не subprocess), tmp-путями подменить ARMS/конфиг; проверка: --watchdog
пишет оба файла с ожидаемыми полями; --off удаляет; --repeat парсится.

## 5. Документация (отдельная задача после верификации)

- `docs/night-run.md` §0: T0 = `arm_cont_after_reset.py --repeat 20 --watchdog`;
  T5/финал = `--off`; абзац «что делать при 429» дополняется: процесс может
  умереть — watchdog перезапустит сессию headless в течение ~9 мин после
  границы окна.
- `docs/night-run-plan.md`: шаг T0 и T5 соответственно; примечание про
  регистрацию Task Scheduler (register_night_watchdog.py) как
  необязательный, но рекомендуемый слой защиты.

## Не делать

- НЕ менять расширение pi-billing-window (его логика корректна; проблема —
  смерть процесса).
- НЕ трогать night_status.json/night-report.md логику диспетчера.
- НЕ добавлять автозапуск чего-либо, кроме описанного. Никаких daemon'ов
  сверх --loop + опциональной задачи Task Scheduler.
