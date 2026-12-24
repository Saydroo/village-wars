#!/bin/bash
# kampf.sh <name>: Gegner suchen, Kampf starten, 8 Bogenschuetzen setzen, Last messen, Bilder ausgabe/<name>_*.png, aufgeben
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; N=${1:-kampf}
bash start.sh || exit 1; sleep 2; $A shell input tap 180 380
for i in $(seq 1 34); do sleep 3; $A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml" | tr -d '\r' > ausgabe/u.xml; grep -q "Kampf starten" ausgabe/u.xml && { G=1; break; }; done; $A shell rm -f /sdcard/u.xml
[ -n "$G" ] || { echo "KEIN GEGNER"; exit 1; }; echo "Gegner nach ~$((i*3)) s: $(grep -o 'text="[^"]*Geb[^"]*"' ausgabe/u.xml | head -1)"
B=$(grep -o 'text="Kampf starten"[^>]*' ausgabe/u.xml | grep -o '\[[0-9]*,[0-9]*\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{print x/2,y/2}'); $A shell input tap $B; sleep 3; echo "ohne Truppen: $(bash ruhe.sh 1)"
$A shell "for p in '300 1250' '420 1320' '540 1380' '660 1320' '780 1250' '200 1150' '880 1150' '540 1250'; do input tap \$p; done"
echo "Truppen: $(bash ruhe.sh 1)"; $A exec-out screencap -p > "ausgabe/${N}_1.png"; echo "Ziehen: $(bash zieh_fps.sh)"; $A exec-out screencap -p > "ausgabe/${N}_2.png"
$A logcat -d -t 800 | grep -E "ReactNativeJS|AndroidRuntime|RNSkia" | grep -iE " E |error|exception" | tail -4; echo FERTIG
