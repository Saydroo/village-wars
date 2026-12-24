#!/bin/bash
# last.sh <stufe>: CPU-Last je Thread im Ruhezustand auf dieser Rathausstufe, danach wieder Stufe 1
export MSYS_NO_PATHCONV=1
A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@"; }
ID=2ea0debb-7483-4d2d-90e5-39096e0a6972; D="$(dirname "$0")"
trap 'Q -c "update buildings set level=1 where id='"'$ID'"'"; echo "Stufe zurueck: $(Q -c "select level from buildings where id='"'$ID'"'")"' EXIT
Q -c "update buildings set level=$1 where id='$ID'"; bash "$D/start.sh"; sleep 6
P=$($A shell pidof com.villagewars.app | tr -d '\r')
$A shell top -H -b -d 5 -n 2 -m 12 -p $P | tr -d '\r' | awk '/%CPU/{n++} n==2' | awk '{print $9, $NF, $(NF-1)}' | head -9
$A shell dumpsys gfxinfo com.villagewars.app reset >/dev/null; sleep 5; $A shell dumpsys gfxinfo com.villagewars.app | grep -aE "Total frames|Janky frames:|50th|90th" | head -4
$A exec-out screencap -p > "$D/ausgabe/last_$1.png"
