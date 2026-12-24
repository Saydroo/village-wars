#!/bin/bash
# ab.sh: 3x 2 s Ziehen, Bilder je Sekunde + Threadlast (JS/UI) waehrend eines langen Zugs
export MSYS_NO_PATHCONV=1; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
for i in 1 2 3; do $A shell dumpsys gfxinfo com.villagewars.app reset >/dev/null; T0=$(date +%s%N)
$A shell "input swipe 300 1600 800 1300 500; input swipe 800 1300 300 1600 500; input swipe 300 1600 800 1300 500; input swipe 800 1300 300 1600 500"
G=$($A shell dumpsys gfxinfo com.villagewars.app | tr -d '\r'); MS=$(( ($(date +%s%N)-T0)/1000000 )); N=$(echo "$G" | awk '/Total frames/{print $4}'); echo "Bilder/s $(( N*1000/MS )) | $(echo "$G" | grep -aE '50th perc|90th perc' | tr '\n' ' ')"; done
P=$($A shell pidof com.villagewars.app | tr -d '\r'); $A shell "input swipe 300 1600 800 1300 5000" & $A shell top -H -b -d 3 -n 2 -m 12 -p $P | tr -d '\r' | awk '/%CPU/{n++} n==2' | awk '/villagewars/{print $9, $NF}' | grep -E "mqt_v_js|RenderThread|villagewars" | head -3 | tr '\n' ';'; wait; echo
