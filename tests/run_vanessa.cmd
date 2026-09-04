@echo off
chcp 65001 >nul
set V8PATH=C:\Program Files\1cv8\8.5.4.1683\bin\1cv8.exe
set VA=C:\Program Files\OneScript\lib\vanessa-automation-single\vanessa-automation-single.epf
set VAP=C:\MyProjects\1cDevTry\tests\bdd\VAParams.json
set LOG=C:\Users\r.edokov\AppData\Local\Temp\va_out.log

"%V8PATH%" ENTERPRISE /S "localhost\dev_neirodoc_x" /N "Администратор" /P "" /Execute "%VA%" /C"StartFeaturePlayer;VAParams=%VAP%" /DisableStartupDialogs /DisableStartupMessages /Out "%LOG"
