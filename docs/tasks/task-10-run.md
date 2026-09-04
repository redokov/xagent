# Задача 10: Поднимать mock LLM и прогнать feature

## Что сделать
1. Поднять `python3 tests/mock_llm_server.py` в фон (порт 127.0.1:11434).
2. Проверить, что `Нейро�РезюмеOpenAIURL` в константах `dev_neirodoc_x` указывает на mock (`http://127.0.0.1:11434/v1`), `NeuronirURL` = `http://127.0.0.1:8004`.
3. Запустить feature через Vanessa (task-09).
4. Захватить stderr/stdout целиком в `tests/logs/run-01.log`.

## Проверка
feature проходит; в журнал регистрации `dev_neirodoc_x` появились записи `Нейро�Резюме.Сервер`.

## Что вернуть
- exit code
- ссылка на `tests/logs/run-01.log`
