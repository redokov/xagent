param()
$proc = Start-Process -FilePath "C:\Program Files\1cv8\8.5.4.1683\bin\1cv8.exe" -ArgumentList @(
    "DESIGNER", "/S", "localhost/dev_neirodoc_x",
    "/N", ([char]0x410+[char]0x434+[char]0x43C+[char]0x438+[char]0x43D+[char]0x438+[char]0x441+[char]0x442+[char]0x440+[char]0x430+[char]0x442+[char]0x43E+[char]0x440),
    "/UpdateDBCfg", "-Extension", ([char]0x41D+[char]0x435+[char]0x439+[char]0x440+[char]0x43E+[char]0x420+[char]0x435+[char]0x437+[char]0x44E+[char]0x43C+[char]0x435+[char]0x421+[char]0x43E+[char]0x433+[char]0x43B+[char]0x430+[char]0x441+[char]0x43E+[char]0x432+[char]0x430+[char]0x43D+[char]0x438+[char]0x44F),
    "/Out", "C:\MyProjects\1cDevTry\tests\logs\udbcfg_e2e07.txt",
    "/DisableStartupDialogs"
) -NoNewWindow -Wait -PassThru
Write-Output ("RC=" + $proc.ExitCode)
