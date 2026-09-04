# Returns INTERACTIVE / HEADLESS via exit code 0/1
# Run via: powershell.exe -NoProfile -File scripts/check_headless.ps1
$session = (Get-Process -PID $PID).SessionId
try {
    Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
    $f = New-Object System.Windows.Forms.Form
    $f.Show()
    Start-Sleep -Milliseconds 50
    $visible = $f.Visible
    $f.Close()
    if ($session -gt 0 -and $visible) {
        Write-Host "INTERACTIVE session=$session"
        exit 0
    } else {
        Write-Host "HEADLESS session=$session visible=$visible"
        exit 1
    }
} catch {
    Write-Host "HEADLESS no GUI: $_"
    exit 1
}
