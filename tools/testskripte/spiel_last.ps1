# Misst je Sekunde: CPU des Spiels (in Threads), GPU-Anteil des Spiels und von Blender, CPU von Blender
param([int]$Sek = 8, [string]$Spiel = 'ArkAscended')
$g = Get-Process $Spiel -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $g) { 'kein Spiel'; exit }
$c0 = $g.CPU; $t0 = Get-Date; $sg = @(); $bg = @(); $bc = 0
for ($i = 0; $i -lt $Sek; $i++) {
  $e = Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine | Where-Object { $_.Name -match 'engtype_3D' -and $_.UtilizationPercentage -gt 0 }
  $sg += ($e | Where-Object { $_.Name -match "pid_$($g.Id)_" } | Measure-Object UtilizationPercentage -Sum).Sum
  $b = @(Get-Process blender -ErrorAction SilentlyContinue)
  $s = 0; foreach ($p in $b) { $s += ($e | Where-Object { $_.Name -match "pid_$($p.Id)_" } | Measure-Object UtilizationPercentage -Sum).Sum }
  $bg += $s; $x = ($b | Measure-Object CPU -Sum).Sum; if ($x -gt $bc) { $bc = $x }
  Start-Sleep -Milliseconds 600
}
$g.Refresh(); $d = ((Get-Date) - $t0).TotalSeconds
'Spiel: CPU {0:N1} Threads, GPU {1:N0} % | Blender: GPU Mittel {2:N1} %, Spitze {3:N0} %, CPU gesamt {4:N1} s | {5:N0} s' -f (($g.CPU - $c0) / $d), ($sg | Measure-Object -Average).Average, ($bg | Measure-Object -Average).Average, ($bg | Measure-Object -Maximum).Maximum, $bc, $d
