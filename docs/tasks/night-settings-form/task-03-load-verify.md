# Задача 03: Загрузка расширения и round-trip верификация

## Что сделать
Загрузить исходники в тестовую базу dev_neirodoc_x, обновить БД, выгрузить
в НОВЫЙ каталог и сравнить с исходниками.

## Команда загрузки
```
powershell.exe -NoProfile -File C:/Users/r.edokov/.pi/agent/skills/db-load-xml/scripts/db-load-xml.ps1
  -V8Path "C:\Program Files\1cv8\8.5.4.1683\bin" -InfoBaseServer "localhost"
  -InfoBaseRef "dev_neirodoc_x" -UserName "Администратор" -Password ""
  -ConfigDir "c:/MyProjects/1cDevTry/src/cfe/neurodoc-summary" -Mode Full
  -Extension "НейроРезюмеСогласования" -UpdateDB
```
При ошибке «Расширение с таким именем уже существует» — повторить без -UpdateDB, затем с ним.

## Затем
- db-update (UpdateDBCfg)
- Выгрузка: db-dump-xml.ps1 в `%TEMP%\rt_settings`
- Сравнение: `compare_dump_dirs.py src/cfe/neurodoc-summary %TEMP%\rt_settings`

## Проверка
`ROUND-TRIP OK` = PASS. `content diff (REAL)` = блокер.

## Что вернуть
- PASS/FAIL + только реальные диффы
