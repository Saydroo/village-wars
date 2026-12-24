#!/bin/bash
# zieh.sh: 4 Wischer, danach Bildstatistik + Threadlast waehrend des Ziehens (ohne Video)
export MSYS_NO_PATHCONV=1
A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; P=$($A shell pidof com.villagewars.app | tr -d '\r')
$A shell dumpsys gfxinfo com.villagewars.app reset >/dev/null
$A shell "input swipe 300 1600 800 1300 500; input swipe 800 1300 300 1600 500; input swipe 300 1600 800 1300 500; input swipe 800 1300 300 1600 500" &
$A shell top -H -b -d 2 -n 2 -m 6 -p $P | tr -d '\r' | awk '/%CPU/{n++} n==2{print $9, $NF}' | tail -6 | tr '\n' ' '; wait
echo; $A shell dumpsys gfxinfo com.villagewars.app | tr -d '\r' | grep -aE "Total frames|Janky frames:|50th|90th" | head -4 | tr '\n' ' '; echo
