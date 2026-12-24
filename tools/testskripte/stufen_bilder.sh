#!/bin/bash
# stufen_bilder.sh "2 3 4": setzt alle Anime-Gebaeude von emuclan auf Stufe N, Uebersicht + Nahbild nach ausgabe/. Vorher konto.sh sichern!
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@" | tr -d '\r'; }
[ "$(Q -c "select to_regclass('vw_sicher_b') is not null")" = t ] || { echo "erst konto.sh sichern"; exit 1; }
for L in $1; do Q -c "update buildings set level=$L where player_id=(select id from players where username='emuclan') and building_type in ('town_hall','storage_gold','watchtower','cannon','wall','barracks','research_lab','hero_hall','clan_castle','gold_mine','quarry','lumber_camp','storage_wood','storage_stone','trade_post'); update players set village_level=$L where username='emuclan'"
bash start.sh | tr '\n' ' '; sleep 4.5; N=$(printf %02d $L); $A exec-out screencap -p > ausgabe/m_l${N}.png; $A shell input tap 995 2065; sleep 1.5; $A exec-out screencap -p > ausgabe/m_u${N}.png; echo "Stufe $L"; [ -n "$2" ] && bash ruhe.sh $2; done
