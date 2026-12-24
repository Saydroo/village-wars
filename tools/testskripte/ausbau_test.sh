#!/bin/bash
# ausbau_test.sh: Goldtresor von emuclan (Stufe 1, Rathaus voruebergehend 2) in der App ausbauen, Fertigstellung ausloesen, Bilder; danach alter Stand
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@" | tr -d '\r'; }
P="(select id from players where username='emuclan')"; TH=2ea0debb-7483-4d2d-90e5-39096e0a6972; TR=5941cb7a-6517-4f5e-b1c4-c0d4e8a85d9f
stand(){ Q -c "select 'Holz '||wood||' Stein '||stone||' Gold '||gold||' Level '||(select string_agg(building_type||level||case when is_upgrading then '*' else '' end, ' ' order by building_type) from buildings where id in ('$TH','$TR')) from players where id=$P"; }
Q -c "update players set gold=6480 where id=$P"; ALT=$(Q -c "select 'update players set wood='||wood||', stone='||stone||', gold='||gold||' where id='''||id||''';' from players where id=$P"); echo "vorher: $(stand)"
trap '$A shell am force-stop com.villagewars.app; sleep 1; Q -c "update buildings set level=1 where id='"'$TH'"'; update buildings set level=5, is_upgrading=false, upgrade_started_at=null, upgrade_finish_at=null where id='"'$TR'"'; $ALT"; echo "zurueck: $(stand)"' EXIT
Q -c "update buildings set level=2 where id='$TH'; update buildings set level=1 where id='$TR'"
ui(){ for i in 1 2 3 4 5 6; do $A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml; rm -f /sdcard/u.xml" | tr -d '\r' > ausgabe/u.xml; grep -qE "$1" ausgabe/u.xml && return 0; sleep 1; done; return 1; }
bash start.sh; sleep 6; $A exec-out screencap -p > ausgabe/ausbau_1.png; $A shell input tap 555 1480; sleep 2; $A exec-out screencap -p > ausgabe/ausbau_2.png
ui 'text="[^"]*(Ausbau|ausbau|Upgrade)[^"]*"'; grep -oE 'text="[^"]+"' ausgabe/u.xml | sort -u | grep -iE "ausbau|upgrade|stufe|tresor|lager|min|2\.000|1\.000" | head
B=$(grep -oE 'text="[^"]*(Ausbauen|Upgrade|Ausbau starten)[^"]*"[^>]*' ausgabe/u.xml | tail -1 | grep -oE '\[[0-9]+,[0-9]+\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{if(NR)print int(x/NR),int(y/NR)}'); echo "Knopf: $B"
[ -n "$B" ] && { $A shell input tap $B; sleep 3; $A exec-out screencap -p > ausgabe/ausbau_3.png; echo "nach Tipp: $(stand)"
Q -c "update buildings set upgrade_finish_at=now() where id='$TR' and is_upgrading"; for i in $(seq 1 33); do [ "$(Q -c "select level from buildings where id='$TR'")" = 2 ] && break; sleep 2; done; echo "fertig nach $((i*2))s"; for i in 1 2 3 4 5 6 7 8; do sleep 1; $A exec-out screencap -p > ausgabe/ausbau_f$i.png; done; echo "nach Fertigstellung: $(stand)"; }
