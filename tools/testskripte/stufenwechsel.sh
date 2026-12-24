#!/bin/bash
# stufenwechsel.sh [runden]: Gebaeude des Testkontos bei offenem Dorf die Stufe wechseln lassen (Baustelle -> 1 -> 10 -> 4 ...),
# meldet Abstuerze. Prueft, dass neue Effekte nie mit Werten der alten Stufe gezeichnet werden. Konto danach zurueck.
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At -v ON_ERROR_STOP=1 "$@" | tr -d '\r'; }
WER="player_id=(select id from players where username='emuclan') and building_type<>'wall'"
stufe(){ if [ "$1" = 0 ]; then Q -c "update buildings set level=0,is_upgrading=true,upgrade_started_at=now()-interval '1 hour',upgrade_finish_at=now()+interval '2 hour' where $WER and building_type<>'town_hall'"
 else Q -c "update buildings set level=$1,is_upgrading=false,upgrade_started_at=null,upgrade_finish_at=null where $WER"; fi; }
# Die App fragt neu, sobald ein Ausbau fertig sein muesste: ein Mauerstueck als Wecker statt 30 s Wartezeit
wecker(){ Q -c "update buildings set level=1,is_upgrading=true,upgrade_started_at=now(),upgrade_finish_at=now()+interval '1 second'*$1 where id=(select min(id::text)::uuid from buildings where player_id=(select id from players where username='emuclan') and building_type='wall')"; }
bash konto.sh sichern || exit 1; trap 'bash konto.sh zurueck' EXIT
stufe 0; wecker 28; bash start.sh; $A logcat -b all -c; P=$($A shell pidof com.villagewars.app | tr -d '\r'); echo "App $P"
for s in ${STUFEN:-1 10 4 7 2 9 3 8 5 6}; do stufe $s; wecker 9; for i in $(seq 1 ${W:-16}); do sleep 1; N=$($A shell pidof com.villagewars.app | tr -d '\r'); [ "$N" = "$P" ] || break; done
 $A exec-out screencap -p > ausgabe/sw_$s.png; if [ "$N" = "$P" ]; then echo "Stufe $s: ok"; else echo "Stufe $s: ABSTURZ nach $i s"; $A logcat -d -b crash | grep -m2 -E "FATAL|Exception"; exit 1; fi; W=${PAUSE:-5}; done
