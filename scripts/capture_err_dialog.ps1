# capture_err_dialog.ps1 - wait for an error dialog window of a process and dump its text via UIA.
# ASCII-only content. Usage:
#   powershell -NoProfile -File scripts\capture_err_dialog.ps1 -ProcName 1cv8c -MaxWaitSec 180 -OutFile tests\logs\err_dialog.txt
param(
    [string]$ProcName = "1cv8c",
    [int]$MaxWaitSec = 180,
    [string]$OutFile = "C:\MyProjects\1cDevTry\tests\logs\err_dialog.txt",
    [int]$StableSec = 20
)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

function Get-DumpText {
    param([string]$procName)
    $out = New-Object System.Text.StringBuilder
    $procs = Get-Process -Name $procName -ErrorAction SilentlyContinue
    if (-not $procs) { return $null }
    foreach ($p in $procs) {
        foreach ($name in @("MainWindowTitle", "MainWindowHandle")) { }
        $hwnd = $p.MainWindowHandle
        if ($hwnd -eq [IntPtr]::Zero) { continue }
        $root = [System.Windows.Automation.AutomationElement]::FromHandle($hwnd)
        $title = $root.Current.Name
        $cls = $root.Current.ClassName
        [void]$out.AppendLine("=== HWND $hwnd Class=$cls Title=$title")
        # walk children, collect all text elements
        $walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
        $stack = New-Object System.Collections.Stack
        $stack.Push($root)
        while ($stack.Count -gt 0) {
            $el = $stack.Pop()
            foreach ($child in $walker.GetChildren($el)) {
                [void]$stack.Push($child)
            }
            $type = $el.Current.ControlType
            $name = $el.Current.Name
            if ($type -eq [System.Windows.Automation.ControlType]::Text -or $type -eq [System.Windows.Automation.ControlType]::Button -or $type -eq [System.Windows.Automation.ControlType]::Document) {
                if ($name) { [void]$out.AppendLine("  [$($type.ProgrammaticName)] $name") }
            }
        }
    }
    return $out.ToString()
}

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$lastErr = ""
while ($sw.Elapsed.TotalSeconds -lt $MaxWaitSec) {
    Start-Sleep -Seconds 5
    $procs = Get-Process -Name $ProcName -ErrorAction SilentlyContinue
    if (-not $procs) { $lastErr = "no $ProcName process"; continue }
    foreach ($p in $procs) {
        if ($p.MainWindowHandle -ne [IntPtr]::Zero) {
            $txt = $null
            try { $txt = Get-DumpText $ProcName } catch { $lastErr = $_.Exception.Message }
            if ($txt) {
                $txt | Out-File -FilePath $OutFile -Encoding UTF8
                Write-Host "DUMPED -> $OutFile"
                exit 0
            }
        }
    }
}
Write-Host "NO DIALOG: $lastErr"
exit 1
