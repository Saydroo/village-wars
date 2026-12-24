#!/bin/bash
# gebstufen.sh <stufe...>: Goldtresor und Wachtuerme von emuclan auf die Stufe setzen, App frisch starten, Bild; danach alte Stufen
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"
A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@" | tr -d '\r'; }
WER="player_id=(select id from players where username='emuclan') and building_type in ('storage_gold','watchtower')"
ALT=$(Q -c "select 'update buildings set level='||level||' where id='''||id||''';' from buildings where $WER"); echo "$ALT" > ausgabe/gebstufen_alt.sql
trap 'Q -c "$ALT"; echo "zurueck: $(Q -c "select string_agg(building_type||level, chr(44) order by building_type) from buildings where $WER")"' EXIT
for L in "$@"; do Q -c "update buildings set level=$L where $WER"; bash start.sh >/dev/null; sleep 6; $A exec-out screencap -p > "ausgabe/geb_st$L.png"; echo "Stufe $L"; done
