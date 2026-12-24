#!/bin/bash
# last_dorf.sh <stufe...>: alle Gebaeude von emuclan auf die Stufe setzen, Last ohne Beruehrung messen; Konto danach zurueck. N=2 Messungen je Stufe
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@" | tr -d '\r'; }
bash konto.sh sichern || exit 1; trap '$A shell am force-stop com.villagewars.app; bash konto.sh zurueck; bash konto.sh stand' EXIT
for L in "$@"; do Q -c "update buildings set level=$L where level>0 and player_id=(select id from players where username='emuclan')"; echo "Stufe $L: $(bash start.sh)"; sleep 9; bash ruhe.sh ${N:-2}; $A exec-out screencap -p > "ausgabe/last_dorf_$L.png"; done
