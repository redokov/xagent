
# Задача 8: Загрузка расширения в dev_neirodoc_x

## Что сделать
powershell.exe -NoProfile -File "C:/Users/r.edokov/.pi/agent/skills/db-load-xml/scripts/db-load-xml.ps1" -V8Path
"C:\Program Filescv8\8.5.4.1683in" -InfoBaseServer "localhost" -InfoBaseRef "dev_neirodoc_x" -UserName
"Администратор" -Password "" -ConfigDir "C:\MyProjectscDevTry\src\cfe
eurodoc-summary" -Mode Full -Extension
"Нейро�РезюмеСогласования" -UpdateDB

## Проверка
stdout: «Load completed successfully» или error log.

## Что вернуть
- полный stdout/stderr (НЕ исправлять ошибки — вернуть вед агенту)
