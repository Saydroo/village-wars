#!/bin/bash
# jahreszeit.sh <name>: App starten, Dorf nah und in der Uebersicht aufnehmen, Fehler der App zeigen
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
$A logcat -c; bash start.sh; sleep 3; $A exec-out screencap -p > "ausgabe/jz_$1_nah.png"
$A logcat -d | grep -aE "ReactNativeJS|FATAL" | grep -aiE "error|warn|fatal|exception" | cut -c1-260 | sort -u | head -5
python - "$1" <<'P'
import sys; from PIL import Image; im=Image.open(f"ausgabe/jz_{sys.argv[1]}_nah.png").convert("RGB"); print(im.size); im.resize((540,1200)).save(f"ausgabe/jz_{sys.argv[1]}_klein.png")
P
