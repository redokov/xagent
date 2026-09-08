# window_shot.ps1 - capture ONLY the window of a given process (PrintWindow by MainWindowHandle).
# Replaces scripts/screenshot.ps1 (full-screen shots captured personal data - forbidden).
# ASCII-only content (Cyrillic in .ps1 breaks in transport - see skill 1c-cyrillic-safe-ops).
#
# Usage:
#   powershell -NoProfile -File scripts\window_shot.ps1 [-ProcName 1cv8c] [-Out path.png] [-Pid <n>]
#   -ProcName : process name without .exe (default 1cv8c - thin client / TestClient)
#   -Pid      : explicit process id (optional; overrides -ProcName)
#   -Out      : output PNG path (default tests\logs\window_shot.png)
param(
    [string]$ProcName = "1cv8c",
    [int]$ProcId = 0,
    [string]$Out = "C:\MyProjects\1cDevTry\tests\logs\window_shot.png"
)

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32Cap {
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT rect);
    [DllImport("user32.dll")]
    public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdc, uint flags);
    [DllImport("user32.dll")]
    public static extern bool IsWindow(IntPtr hWnd);
}
"@

function Pick-Proc {
    if ($ProcId -gt 0) {
        return Get-Process -Id $ProcId -ErrorAction SilentlyContinue
    }
    $procs = Get-Process -Name $ProcName -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne 0 }
    if (-not $procs) { return $null }
    return ($procs | Sort-Object StartTime -ErrorAction SilentlyContinue | Select-Object -Last 1)
}

$p = Pick-Proc
if (-not $p -or $p.MainWindowHandle -eq 0) {
    Write-Host "ERROR: no window for process '$ProcName' (pid=$ProcId). Is the client running?"
    exit 2
}
$h = [IntPtr]$p.MainWindowHandle
if (-not [Win32Cap]::IsWindow($h)) { Write-Host "ERROR: invalid window handle"; exit 2 }

$rect = New-Object Win32Cap+RECT
[void][Win32Cap]::GetWindowRect($h, [ref]$rect)
$w = $rect.Right - $rect.Left
$ht = $rect.Bottom - $rect.Top
if ($w -le 0 -or $ht -le 0) { Write-Host "ERROR: zero-size window"; exit 2 }

$bmp = New-Object System.Drawing.Bitmap($w, $ht)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
# PW_RENDERFULLCONTENT = 2 (captures even occluded windows on Win8.1+)
$ok = [Win32Cap]::PrintWindow($h, $hdc, 2)
$g.ReleaseHdc($hdc)
$g.Dispose()

$outDir = Split-Path -Parent $Out
if ($outDir -and -not (Test-Path $outDir)) { New-Item -ItemType Directory -Force -Path $outDir | Out-Null }
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()

if ($ok) {
    Write-Host "OK: $Out (${w}x${ht}, pid $($p.Id), PrintWindow=fullcontent)"
    exit 0
} else {
    Write-Host "WARN: PrintWindow returned false; image may be empty: $Out"
    exit 1
}
