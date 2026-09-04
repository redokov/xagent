# Задача 10: Поднимать mock LLM и прогнать feature

## PRE-FLIGHT (ОБЯЗАТЕЛЬНО)

```bash
powershell.exe -NoProfile -File scripts/check_headless.ps1
```

Если exit 0 → proceed. Если exit 1 → переключись на spec-only / COM-соединение.

## Что сделать

1. Поднять `python3 tests/mock_llm_server.py` в фон (порт 127.0.1:11434). Проверить: `curl -s http://127.0.0.1:11434/api/tags` → `{"models": [{"name": "mock-model"}]}`.
2. **Constants check через headless-путь** (см. gotcha: EPF `/Execute` не headless):
   - Вариант A: `ibcmd.exe data export` для таблицы `Константы` — проверить значения
   - Вариант B: powershell с COM-соединением (см. `1c-headless-capability` §Option 3)
   - Вариант C: добавить `ОчиститьВОчередь` в check_constants.epf и запускать через COM
   - Вариант D (если GUI есть, как в этой сессии): `1cv8.exe ENTERPRISE /S ... /Execute check_constants.epf` — но процесс не завершится сам, придётся kill через timeout.
3. Запустить feature через Vanessa:
   ```bash
   cd C:/MyProjects/1cDevTry
   cmd.exe /c tests/run_vanessa.cmd
   ```
   Или через Start-Process с capture stdout/stderr:
   ```powershell
   Start-Process -FilePath 'cmd.exe' -ArgumentList '/c','C:\MyProjects\1cDevTry\tests\run_vanessa.cmd' -RedirectStandardOutput 'tests\logs\run-01.log' -RedirectStandardError 'tests\logs\run-01.err' -Wait -PassThru | Select-Object ExitCode
   ```
4. Захватить stderr/stdout целиком в `tests/logs/run-01.log`.

## Проверка
feature проходит; в журнал регистрации `dev_neirodoc_x` появились записи `Нейро�Резюме.Сервер`.

## Что вернуть
- exit code
- ссылка на `tests/logs/run-01.log`
- итог: сколько feature прошло / упало
