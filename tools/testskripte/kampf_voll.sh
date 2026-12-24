#!/bin/bash
# kampf_voll.sh <name>: Kampf gegen botfull (80 Gebaeude). Misst JS-Haenger beim Start, Last mit 8 Bogenschuetzen, Ziehen.
# Braucht die TEMP-Sonde in apps/mobile/index.ts (HAENGER <ms>) und emuclan mit ~1221 Trophaeen.
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; N=${1:-voll}
h(){ $A logcat -d | grep -o "HAENGER [0-9]*" | awk '{n++;s+=$2;if($2>m)m=$2}END{printf "%d Haenger, Summe %.1f s, laengster %.1f s",n,s/1000,m/1000}'; }
bash start.sh || exit 1; sleep 2; $A shell input tap 180 380
for i in $(seq 1 20); do sleep 2; $A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml" | tr -d '\r' > ausgabe/u.xml; grep -q "Kampf starten" ausgabe/u.xml && { G=1; break; }; done; $A shell rm -f /sdcard/u.xml
[ -n "$G" ] || { echo "KEIN GEGNER"; exit 1; }; grep -o 'text="[^"]*Geb[^"]*"' ausgabe/u.xml | head -1
B=$(grep -o 'text="Kampf starten"[^>]*' ausgabe/u.xml | grep -o '\[[0-9]*,[0-9]*\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{print x/2,y/2}'); $A logcat -c; $A shell input tap $B
sleep 5; $A exec-out screencap -p > "ausgabe/${N}_5s.png"; sleep 9; echo "Start (14 s): $(h)"; $A logcat -c
$A shell "for p in '540 1900' '300 1850' '800 1850' '540 1800' '400 1950' '680 1950' '200 1900' '860 1900'; do input tap \$p; done"
echo "8 Truppen: $(bash ruhe.sh 1)"; echo "  dabei $(h)"; $A exec-out screencap -p > "ausgabe/${N}_1.png"; echo "Ziehen: $(bash zieh_fps.sh)"; echo FERTIG
