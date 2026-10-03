# Применение расширения в БД вручную: /UpdateDBCfg -Extension <Имя> -SessionTerminate force
$ErrorActionPreference = "Stop"
$v8 = "C:\Program Files\1cv8\8.5.4.1683\bin\1cv8.exe"
$out = "C:\MyProjects\1cDevTry\tests\logs\udbcfg_manual_out.txt"
$res = "C:\MyProjects\1cDevTry\tests\logs\udbcfg_manual_result.txt"
Remove-Item $out, $res -ErrorAction SilentlyContinue
& $v8 DESIGNER /S "localhost/dev_neirodoc_x" /N"Администратор" /UpdateDBCfg -Extension "НейроРезюмеСогласования" -SessionTerminate force /Out "$out" /DumpResult "$res" /DisableStartupDialogs
"RC=$LASTEXITCODE"
"--- DumpResult ---"
if (Test-Path $res) { Get-Content $res } else { "(no result file)" }
"--- Out log ---"
if (Test-Path $out) { Get-Content $out } else { "(no out log)" }
