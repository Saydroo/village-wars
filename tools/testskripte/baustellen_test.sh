#!/bin/bash
# baustellen_test.sh: sechs Baustellen (alle Abschnitte) ins Testkonto setzen, "Effekte reduzieren" an -> Ruhebild pruefen -> aus, Konto zurueck
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At -v ON_ERROR_STOP=1 "$@" | tr -d '\r'; }
ui(){ $A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml; rm -f /sdcard/u.xml" | tr -d '\r' > ausgabe/u.xml; }
mitte(){ grep -o "text=\"$1\"[^>]*" ausgabe/u.xml | tail -1 | grep -o '\[[0-9]*,[0-9]*\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{if(NR) print x/2,y/2}'; }
schalter(){ $A shell input tap 655 380; sleep 2; ui; $A shell input tap $(mitte Einstellungen); sleep 2; ui; grep -q "Effekte reduzieren" ausgabe/u.xml || { echo "KEINE EINSTELLUNGEN"; exit 1; }
 B=$(grep -o 'class="android.widget.Switch"[^>]*' ausgabe/u.xml | head -1 | grep -o '\[[0-9]*,[0-9]*\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{print x/2,y/2}'); $A shell input tap $B; sleep 1; ui
 echo "Schalter (Effekte reduzieren, Sound): $(grep -o 'class="android.widget.Switch"[^>]*' ausgabe/u.xml | grep -o 'checked="[a-z]*"' | tr '\n' ' ')"; $A shell input tap $(mitte ✕); sleep 2; }
bash konto.sh sichern || exit 1; trap 'bash konto.sh zurueck' EXIT
Q -c "with k(t,v) as (values ('barracks',0.3),('storage_wood',1.5),('hero_hall',2.6),('watchtower',0.3),('cannon',1.5),('research_lab',2.6)), z as (select distinct on (b.building_type) b.id,k.v from buildings b join k on k.t=b.building_type where b.player_id=(select id from players where username='emuclan') order by b.building_type,b.id) update buildings b set level=0,is_upgrading=true,upgrade_started_at=now()-interval '1 hour'*z.v,upgrade_finish_at=now()+interval '1 hour'*(3-z.v) from z where b.id=z.id"
bash start.sh; sleep 5; $A exec-out screencap -p > ausgabe/bewegt_0.png; $A shell input swipe 300 1500 900 1100 600; sleep 1; for i in 1 2 3 4; do $A exec-out screencap -p > ausgabe/bewegt_$i.png; done; schalter
for i in 1 2; do $A exec-out screencap -p > ausgabe/ruhig_$i.png; sleep 0.7; done; bash ruhe.sh 1; schalter
$A shell dumpsys activity activities | grep -m1 -o "topResumedActivity.*villagewars[^ ]*"
