# З24-З1: round-trip дамп расширения (права роли).
$ErrorActionPreference = "Stop"
& "C:/Users/r.edokov/.pi/agent/skills/db-dump-xml/scripts/db-dump-xml.ps1" `
  -V8Path "C:\Program Files\1cv8\8.5.4.1683\bin" `
  -InfoBaseServer "localhost" `
  -InfoBaseRef "dev_neirodoc_x" `
  -UserName "Администратор" `
  -Password "" `
  -ConfigDir "C:\MyProjects\1cDevTry\build\rt_dump" `
  -Mode Full `
  -Extension "НейроРезюмеСогласования"
Write-Host "DUMP_RC=$LASTEXITCODE"
