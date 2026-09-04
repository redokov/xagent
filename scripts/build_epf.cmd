@echo off
chcp 65001 >nul
powershell.exe -NoProfile -File "C:\Users\r.edokov\.pi\agent\skills\epf-build\scripts\epf-build.ps1" -V8Path "C:\Program Files\1cv8\8.5.4.1683\bin" -InfoBaseServer "localhost" -InfoBaseRef "dev_neirodoc_x" -UserName "Администратор" -Password "" -SourceFile "build\epf\CheckConstants.xml" -OutputFile "tests\tools\check_constants.epf"
