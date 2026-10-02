# Task 28 — Валидация + загрузка расширения в dev_neirodoc_x

Фаза 4 плана. Код уже изменён фазами 1-2 (task-25, task-26), проверен bsl-ls. Здесь — только гейты загрузки.

## Шаги

1. Финальный пре-чек синтаксиса:
   - `python3 scripts/pre_load_validate.py` (из корня проекта) — exit 0.
   - MCP `bsl-ls` → `bsl_analyze` на `src/cfe/neurodoc-summary/CommonModules/НейроРезюмеСервер` и `src/cfe/neurodoc-summary/CommonForms/НейроРезюмеНастройки` — 0 Error каждый. Если Error — СТОП, вернуть список ошибок (не грузить).

2. Загрузка расширения (команда целиком, корень проекта):

```
powershell.exe -NoProfile -File C:/Users/r.edokov/.pi/agent/skills/db-load-xml/scripts/db-load-xml.ps1 -V8Path "C:\Program Files\1cv8\8.5.4.1683\bin" -InfoBaseServer "localhost" -InfoBaseRef "dev_neirodoc_x" -UserName "Администратор" -Password "" -ConfigDir "c:\MyProjects\1cDevTry\src\cfe\neurodoc-summary" -Mode Full -Extension "НейроРезюмеСогласования" -UpdateDB
```

3. Если вывод содержит «Расширение с таким именем уже существует» — повторить БЕЗ `-UpdateDB`, затем СНОВА С `-UpdateDB` (известная особенность, см. AGENTS.md).

4. Проверка применимости после загрузки (если скрипт не сделал сам): db-cfe-admin «проверка применимости» не обязателен — достаточно успешного выхода загрузки + UpdateDBCfg без ошибок.

## Ожидаемый результат

Выходной код 0, в логе загрузки нет сообщений об ошибках конфигурации, `ConfigDumpInfo.xml` не содержит конфликтов. «Предупреждение о нарушении ссылочной целостности» — не блокер, вернуть как замечание.

## Результат агенту

Краткий итог: exit-коды шагов, строки ошибок из лога загрузки (если были), пришлось ли применять обход «без -UpdateDB». Не пересказывать.
