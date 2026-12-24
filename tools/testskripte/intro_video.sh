#!/bin/bash
# intro_video.sh <name> [sek]: Angriff antippen und Gegnersuche bis zur Kampfkarte aufnehmen -> ausgabe/<name>.mp4; danach zurueck ins Dorf
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; N=$1; S=${2:-15}
[ -z "$OHNE_START" ] && { bash start.sh || exit 1; sleep 3; }; $A logcat -c
$A shell "screenrecord --time-limit $S --size 720x1600 --bit-rate 10000000 /sdcard/k.mp4" & sleep 0.8; $A shell input tap 140 2180
wait; $A pull /sdcard/k.mp4 "ausgabe/$N.mp4" >/dev/null 2>&1; $A shell rm -f /sdcard/k.mp4; $A exec-out screencap -p > "ausgabe/${N}_ende.png"
$A logcat -d | grep -E " [WE] (ReactNativeJS|AndroidRuntime|RNSkia|unknown)" | cut -c1-400 | sort -k7 -u | tail -8; ls -la "ausgabe/$N.mp4" | cut -c20-
