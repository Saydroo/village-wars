#!/bin/bash
# kampf_video.sh <name> [sek]: Kampf starten, Truppen von unten und oben setzen, Video + Einzelbilder nach ausgabe/<name>.mp4
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; N=${1:-kampfvideo}; S=${2:-28}
bash start.sh || exit 1; $A logcat -c; sleep 2; $A shell input tap 180 380
for i in $(seq 1 34); do sleep 3; $A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml" | tr -d '\r' > ausgabe/u.xml; grep -q "Kampf starten" ausgabe/u.xml && { G=1; break; }; done; $A shell rm -f /sdcard/u.xml
[ -n "$G" ] || { echo "KEIN GEGNER"; exit 1; }
B=$(grep -o 'text="Kampf starten"[^>]*' ausgabe/u.xml | grep -o '\[[0-9]*,[0-9]*\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{print x/2,y/2}'); $A shell input tap $B; sleep 3
$A shell "screenrecord --time-limit $S --size 720x1600 --bit-rate 8000000 /sdcard/k.mp4" & sleep 1
$A shell "for i in 1 2 3; do for p in '540 1900' '300 1850' '800 1850' '540 1800' '400 1950' '680 1950'; do input tap \$p; done; done; input tap 415 2210; for p in '200 1700' '900 1700' '130 420' '950 420'; do input tap \$p; done"
wait; sleep 1; $A pull /sdcard/k.mp4 "ausgabe/$N.mp4" >/dev/null; $A shell rm -f /sdcard/k.mp4; $A exec-out screencap -p > "ausgabe/${N}_ende.png"
$A logcat -d | grep -E " [WE] (ReactNativeJS|AndroidRuntime|RNSkia|unknown)" | cut -c1-300 | sort -k7 -u | tail -5; ls -la "ausgabe/$N.mp4"; echo FERTIG
