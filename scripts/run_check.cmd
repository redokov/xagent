@echo off
chcp 65001 >nul
"C:/Program Files/1cv8/8.5.4.1683/bin/1cv8.exe" ENTERPRISE /S "localhost/dev_neirodoc_x" /N "Администратор" /P "" /Execute "C:/MyProjects/1cDevTry/tests/tools/check_constants.epf" /DisableStartupDialogs /DisableStartupMessages
