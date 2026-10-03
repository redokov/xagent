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
    # The powershell that runs this script is spawned BY the TestManager
    # (VA "команда системы" step). Exclude the parent pid, otherwise the
    # pick can grab the TestManager window (it may start LATER than a
    # reused TestClient and would win the by-StartTime sort).
    $parentPid = (Get-CimInstance Win32_Process -Filter "ProcessId=$PID").ParentProcessId
    # TestManager (1cv8c launched with /TESTMANAGER) must NEVER be picked:
    # its window has the same size and title as the TestClient's main window,
    # and when the TestClient briefly shows a closing 255x85 file dialog the
    # TestManager wins the by-area sort and gets captured instead.
    $tmPids = @{}
    Get-CimInstance Win32_Process -Filter "Name='1cv8c.exe'" -ErrorAction SilentlyContinue | ForEach-Object {
        if ($_.CommandLine -and $_.CommandLine -match 'testmanager') { $tmPids[[int]$_.ProcessId] = $true }
    }
    $procs = Get-Process -Name $ProcName -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne 0 -and $_.Id -ne $parentPid -and -not $tmPids.ContainsKey($_.Id) }
    if (-not $procs) { return $null }
    # Prefer the LARGEST window (the real client UI); tie-break by start time.
    $scored = $procs | ForEach-Object {
        $r = New-Object Win32Cap+RECT
        [void][Win32Cap]::GetWindowRect([IntPtr]$_.MainWindowHandle, [ref]$r)
        $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
        if ($w -le 0 -or $ht -le 0) { $w = 0; $ht = 0 }
        New-Object psobject -Property @{ Proc = $_; Area = ($w * $ht) }
    }
    $best = ($scored | Sort-Object -Property @{E='Area'; Desc=$true}, @{E={$_.Proc.StartTime}; Desc=$true} | Select-Object -First 1)
    if ($best) { return $best.Proc }
    return $null
}

$p = Pick-Proc

# diagnostics: dump all 1cv8c windows (pid, size, title) for debugging pick
$diag = "C:\MyProjects\1cDevTry\tests\logs\window_shot_diag.log"
Get-Process -Name 1cv8c,1cv8 -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object {
    $r = New-Object Win32Cap+RECT
    [void][Win32Cap]::GetWindowRect([IntPtr]$_.MainWindowHandle, [ref]$r)
    $line = "{0} pid={1} {2}x{3} title='{4}'" -f (Get-Date -Format 'HH:mm:ss'), $_.Id, ($r.Right - $r.Left), ($r.Bottom - $r.Top), $_.MainWindowTitle
    Add-Content -Path $diag -Value $line -Encoding UTF8
}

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
