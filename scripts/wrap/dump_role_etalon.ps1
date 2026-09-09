# З24-З1: partial dump роли БазовыеПраваБСП (эталон Rights.xml).
# Кириллица в файле-обёртке, НЕ инлайн в командной строке.
$ErrorActionPreference = "Stop"
& "C:/Users/r.edokov/.pi/agent/skills/db-dump-xml/scripts/db-dump-xml.ps1" `
  -V8Path "C:\Program Files\1cv8\8.5.4.1683\bin" `
  -InfoBaseServer "localhost" `
  -InfoBaseRef "dev_neirodoc_x" `
  -UserName "Администратор" `
  -Password "" `
  -ConfigDir "C:\MyProjects\1cDevTry\build\role_etalon" `
  -Mode Partial `
  -Objects "Role.БазовыеПраваБСП"
Write-Host "DUMP_RC=$LASTEXITCODE"
