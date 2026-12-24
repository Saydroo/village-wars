#!/bin/bash
# wirkung_test.sh: Handelsposten, Mauer-Knopf und Kaserne im Dorf antippen (Konto vorher mit konto.sh sichern)
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@" | tr -d '\r'; }
dump(){ $A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml; rm -f /sdcard/u.xml" | tr -d '\r' > ausgabe/u.xml; }
texte(){ grep -oE 'text="[^"]+"' ausgabe/u.xml | sed 's/&#10;/ | /g' | grep -E "$1"; }
tipp(){ XY=$(grep -oE "text=\"[^\"]*$1[^\"]*\"[^>]*" ausgabe/u.xml | head -1 | grep -oE '\[[0-9]+,[0-9]+\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{if(NR)print int(x/NR),int(y/NR)}'); [ -n "$XY" ] && $A shell input tap $XY || echo "nicht gefunden: $1"; }
Q -c "update players set wood=8000, stone=3000 where username='emuclan'"; bash start.sh; sleep 5
echo "== Handelsposten"; $A shell input tap 120 1450; sleep 2; dump; texte "Handel|Holz|→|Stufe|Upgrade|Level"; $A exec-out screencap -p > ausgabe/w_handel.png
tipp "800 🪵 →"; sleep 2; bash konto.sh stand | cut -d'|' -f1
Q -c "update players set stone=9000 where username='emuclan'"; bash start.sh; sleep 5
echo "== Mauer"; $A shell input tap 165 1800; sleep 2; dump; texte "Mauer|→|Level|sofort"; $A exec-out screencap -p > ausgabe/w_mauer.png
tipp "Mauern →"; sleep 3; $A exec-out screencap -p > ausgabe/w_mauer2.png; bash konto.sh stand | grep -oE "Stein [0-9]+|wall[0-9]+x[0-9]+"
