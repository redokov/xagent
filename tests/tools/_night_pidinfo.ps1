param([int]$Target)
$me = [Security.Principal.WindowsPrincipal]([Security.Principal.WindowsIdentity]::GetCurrent())
"am_admin: " + $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$p = Get-Process -Id $Target -ErrorAction SilentlyContinue
if ($p) {
  "name: " + $p.ProcessName
  try {
    $cim = Get-CimInstance Win32_Process -Filter ("ProcessId=" + $Target)
    "parent: " + $cim.ParentProcessId
    "cmdline: " + $cim.CommandLine
    $pproc = Get-Process -Id $cim.ParentProcessId -ErrorAction SilentlyContinue
    if ($pproc) { "parent_name: " + $pproc.ProcessName }
  } catch { "cim_err: " + $_.Exception.Message }
} else {
  "process not found"
}
