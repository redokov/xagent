# Задача 12: Git commit + итоговый отчёт

## Что сделать
1. `git status` + `git diff --stat` — что вошло в коммит.
2. `git add -A`.
3. `git commit -m "T1-T11 (Фазы 0–3): см. docs/agent-execution-plan.md"` — один общий коммит по фазе.
4. `git log --oneline -5` для отчёта.

## НЕ делать
- Не пушить в remote без явной команды пользователя.
- Не коммитить чужие uncommitted изменения без явного запроса.

## Что вернуть
- commit hash
- `git log --oneline -5`
- `git diff --stat` (последний коммит)
