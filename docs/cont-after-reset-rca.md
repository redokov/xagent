# RCA: почему /cont-after-reset ни разу не сработал (ночь 2026-09-24→25)

Статус: **исправлено** (commit `949c744` в C:\Tools\pi-billing-window, задеплоено в
~/.pi/agent/extensions/pi-billing-window/, все тесты зелёные 43+136+51+52).

## Симптом

Ночь 24→25 сентября: сессия `01a0d40e` (проект 1cDevTry) взведена в 22:44:53
(repeat=10, TTL 8ч). После взвода окно сбрасывалось 4 раза (00:29:47, 02:34:47,
04:39:47, 06:44:46) — ни одной отправки «продолжи» (в jsonl сессии
пользовательских «продолжи» после 22:44 нет; поле `phase` в arms-записи
отсутствует → markFired не выполнялся ни разу). Пользователь в TUI видел
сообщение:

```
[pi-billing-window] cont-after-reset: pi устарел (сессия заменена),
poller остановлен до session_start
```

## Root cause (доказанная цепочка)

1. **Триггер**: в какой-то момент ночи `piApi.sendUserMessage("продолжи")`
   бросил `Error: This extension ctx is stale after session replacement...`.
   Это возможно даже без реальной замены сессии: pi инвалидирует захваченный
   `piApi` при любом session-replacement-событии (в т.ч. внутренних), а
   расширение хранило `piApi` в module-scope с эпохой `piApiEpoch`.
2. **Фатальное решение** (src/index.ts, fireContinue, catch-ветка):
   при stale-ошибке код вызывал `stopArmedPoller()` — «до session_start».
   Ночью сессия idle, никакой `session_start` не приходит → **poller мёртв
   до утра**, флаг жив, но его никто не проверяет. Один transient-stale
   гасил механизм на всю ночь. Это подтверждается сообщением, которое видел
   пользователь (оно печатается ровно в этой ветке), и тем, что после 22:44
   не было НИ ОДНОЙ попытки (arms-запись без phase, без lastFireAt).
3. **Недиагностируемость**: все остальные тихие ветки (not-idle, no-pi,
   epoch-mismatch, send-error) писали только `console.warn` — в TUI-процессе
   это невидимо, лог-файла не было. Отказ был невозможно разобрать постфактум.

Дополнительные улики:
- crashes.json (2026-09-22): uncaught_exception `ctx is stale` из
  refreshMarker ← evaluateArmedReset ← armedPollTimer — обращение к геттеру
  stale ctx вне try/catch. Этот краш уже был ранее закрыт коммитом f7fdfb9
  (ctxIsTui-guard), но он показывал класс проблемы: таймеры расширения
  дотрагивались до инвалидированных ссылок.
- watchdog-слой не спас: `night_watchdog.py --loop` при старте в 18:35
  увидел `stop:disarmed` (arms-запись была снята в тот момент), вышел;
  Task Scheduler-задача PiNightWatchdog указывает на ДРУГОЙ проект
  (TabDocLoad) и запускается раз в сутки в 08:00 — ночью она не стреляла.

## Фиксы (commit 949c744)

1. **fireContinue: stale-ошибка больше не убивает poller.** Флаг и poller
   сохраняются, повтор отправки с ограничением частоты
   (`staleRetryNotBefore`, по умолчанию 10 мин) — фабрика обновит `piApi`
   при ближайшей замене сессии, poller подхватит. Полный ночной сценарий
   покрыт регресс-тестом `testStaleSendKeepsPollerRetries`.
2. **Сериализация тиков** `evaluateArmedReset` (in-flight guard) — раньше
   poller-тик и немедленная оценка из session_start могли перекрыться и
   отправить «продолжи» дважды за один сброс (воспроизведено в тестах).
3. **armslog.ts — персистентная диагностика**
   `~/.pi/agent/pi-billing-window-arms.log` (ротация 512КБ): arm-seen /
   arm-gone / session-start / fire:reset-ready / fire:send-ok /
   fire:confirmed / block:not-idle / block:no-pi / block:epoch-mismatch /
   send-error:stale / send-error. Каждый следующий отказ диагностируем.
4. Тесты: replacement-тест переписан честно (эмулирует перезапуск фабрики
   при замене сессии — старый тест гонял handlers мёртвой фабрики и был
   flaky 4/8). Итог: lifecycle 43 passed, test.mts 136, arms 51, history 52.

## Рекомендации — ВЫПОЛНЕНЫ (2026-09-26)

- ✅ **PiNightWatchdog (Task Scheduler)**: задача пересоздана — теперь
  `C:\MyProjects\1cDevTry\scripts\night_watchdog.py --once`, старт 01:00,
  повтор каждые 5 мин в течение 10 ч (покрывает все ночные сбросы окон).
- ✅ **night_watchdog --loop**: добавлен wait-retry — при `stop:disarmed`
  на старте ждёт взвода 10 тиков (DISARMED_WAIT_TICKS) вместо немедленного
  выхода (гонка arm↔watchdog больше не убивает сторож). Скрипт синхронизирован
  с TabDocLoad (тесты 69 passed).
- После следующего ночного прогона проверить
  `~/.pi/agent/pi-billing-window-arms.log` — теперь каждая ночь оставляет
  полный след решений.
