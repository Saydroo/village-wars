# emulator-daemon.ps1 - Android-Emulator (AVD vw_pixel) als SESSIONFESTER Daemon.
#
# Wird von der Windows-Scheduled-Task "VW_Emulator" ausgefuehrt (Task-Scheduler-Dienst
# statt Tool-Shell -> der Emulator ueberlebt Shell/Session-Wechsel).
#
# Log: pro Start eine eigene Datei logs\emulator_JJJJ-MM-TT_HHmmss.log, damit die Spur
# eines Haengers beim Neustart nicht ueberschrieben wird. Es bleiben nur die letzten
# $keep Logs, aeltere loescht das Skript VOR dem Start selbst (kein Zumuellen).
#
# Starten: Start-ScheduledTask VW_Emulator   (NIE per Start-Process aus einer Tool-Shell)
# Stoppen: adb emu kill                      (sauber, speichert den Schnellstart-Stand)
# Task-Aktion neu setzen (z. B. nach Neuinstallation):
#   $a = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "<repo>\emulator-daemon.ps1"'
#   Set-ScheduledTask -TaskName VW_Emulator -Action $a
$ErrorActionPreference = 'Stop'
$keep   = 5
$logDir = Join-Path $PSScriptRoot 'logs'
New-Item -ItemType Directory -Force $logDir | Out-Null

# Rotation: die neuesten ($keep - 1) behalten, der neue Log kommt als $keep-ter dazu.
Get-ChildItem $logDir -Filter 'emulator_*.log' |
  Sort-Object LastWriteTime -Descending |
  Select-Object -Skip ($keep - 1) |
  Remove-Item -Force -ErrorAction SilentlyContinue

$log = Join-Path $logDir ('emulator_{0}.log' -f (Get-Date -Format 'yyyy-MM-dd_HHmmss'))
$emu = Join-Path $env:LOCALAPPDATA 'Android\Sdk\emulator\emulator.exe'

# Blockiert bewusst -> die Task bleibt "Running", solange der Emulator laeuft.
& cmd.exe /c "`"$emu`" -avd vw_pixel -gpu host -verbose > `"$log`" 2>&1"
exit $LASTEXITCODE
