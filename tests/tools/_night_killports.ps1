# Kill listeners on ports 8000, 8004, 11500 via wmic (taskkill gets access-denied).
foreach ($p in @(8000, 8004, 11500)) {
  $c = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
  if (-not $c) { Write-Output ("port {0} : no listener" -f $p); continue }
  $pids = @($c.OwningProcess | Select-Object -Unique)
  foreach ($x in $pids) {
    $r = & wmic process where ("processid=" + $x) call terminate 2>&1
    $val = ($r | Select-String -SimpleMatch "ReturnValue").Line
    Write-Output ("port {0} pid {1} : wmic terminate -> {2}" -f $p, $x, $val.Trim())
  }
}
