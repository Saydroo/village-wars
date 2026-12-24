#!/bin/bash
# kampf_serie.sh: RUNDEN Kaempfe gegen botfull ohne App-Neustart, Speicher nach jedem; REDUZIERT=1: mit 'Effekte reduzieren' (danach wieder aus). Konten danach zurueck
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@" | tr -d '\r'; }
W="username in ('emuclan','botfull')"
Q -c "drop schema if exists sicherung cascade; create schema sicherung; create table sicherung.players as select * from players where $W; create table sicherung.units as select * from units where player_id in (select id from players where $W); create table sicherung.stufen as select id, level from buildings where player_id in (select id from players where $W); create table sicherung.solo as select * from leaderboard_solo where player_id in (select id from players where $W)"
stand(){ Q -c "select string_agg(username||' H'||wood||' S'||stone||' G'||gold||' T'||trophies||' ['||coalesce((select string_agg(unit_type||quantity,' ' order by unit_type) from units u where u.player_id=p.id),'')||']', ' | ' order by username) from players p where $W"; }
echo "vorher: $(stand)"
SPALTEN=$(Q -c "select string_agg(quote_ident(column_name)||'=s.'||quote_ident(column_name), ', ') from information_schema.columns where table_schema='public' and table_name='players' and column_name<>'id' and is_generated='NEVER'")
trap '$A shell am force-stop com.villagewars.app; sleep 2; Q -c "update players p set $SPALTEN from sicherung.players s where s.id=p.id; update buildings b set level=s.level from sicherung.stufen s where s.id=b.id and b.level<>s.level; delete from units where player_id in (select id from sicherung.players); insert into units select * from sicherung.units; update leaderboard_solo l set trophies=s.trophies, rank=s.rank from sicherung.solo s where s.player_id=l.player_id; drop schema sicherung cascade"; echo "zurueck: $(stand)"' EXIT
Q -c "update players set trophies=1221 where username='emuclan'"
# STUFEN="cannon:4,7 watchtower:7,8": Verteidigung von botfull fuer diesen Kampf auf andere Stufen setzen (von unten nach oben im Bild)
for s in $STUFEN; do i=0; for l in $(echo ${s#*:} | tr , ' '); do i=$((i+1)); Q -c "update buildings set level=$l where id=(select b.id from buildings b join players p on p.id=b.player_id where p.username='botfull' and building_type='${s%%:*}' order by grid_x+grid_y desc, grid_x offset $((i-1)) limit 1)"; done; done
ui(){ for i in $(seq 1 ${2:-15}); do $A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml; rm -f /sdcard/u.xml" | tr -d '\r' > ausgabe/u.xml; grep -qE "$1" ausgabe/u.xml && return 0; sleep 1; done; return 1; }
mitte(){ grep -oE "text=\"$1\"[^>]*" ausgabe/u.xml | head -1 | grep -oE '\[[0-9]+,[0-9]+\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{if(NR)print int(x/NR),int(y/NR)}'; }
speicher(){ [ -z "$OHNE_TRIM" ] && for k in 1 2; do $A shell am send-trim-memory com.villagewars.app RUNNING_CRITICAL >/dev/null 2>&1; sleep 0.8; done; $A shell dumpsys meminfo com.villagewars.app | tr -d '\r' | awk '/^ +Native Heap /{n=$3} /^ +Dalvik Heap /{d=$3} /^ +Unknown /{u=$3} /^ +Gfx dev /{g=$3} /^ +(EGL|GL) mtrack /{e+=$3} /^ +Other mmap /{o=$3} /TOTAL PSS:/{t=$3} END{printf "Native %d, Java %d, Hermes/Unbekannt %d, Grafik %d+%d, gesamt %d MB",n/1024,d/1024,u/1024,g/1024,e/1024,t/1024}'
 $A logcat -d | grep -oE "SPEICHER (js|ui) .*" | tail -2 | tr '\n' '|' | sed "s/'//g;s/SPEICHER//g"; echo; }
schalter(){ $A shell input tap 655 380; ui Einstellungen 6; $A shell input tap $(mitte Einstellungen); ui 'Effekte reduzieren' 6 || { echo "KEINE EINSTELLUNGEN"; return 1; }
 B=$(grep -o 'class="android.widget.Switch"[^>]*' ausgabe/u.xml | head -1 | grep -o '\[[0-9]*,[0-9]*\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{print x/2,y/2}'); $A shell input tap $B; sleep 1; ui 'Effekte reduzieren' 3
 echo "Effekte reduzieren: $(grep -o 'class="android.widget.Switch"[^>]*' ausgabe/u.xml | head -1 | grep -o 'checked="[a-z]*"')"; $A shell input tap $(mitte ✕); sleep 1.5; }
$A logcat -b all -c; bash start.sh || exit 1; sleep 2; echo "Dorf vorher: $(speicher)"; [ -n "$REDUZIERT" ] && schalter
# VOLL=1: schwerster erlaubter Kampf: beide Rathaus 10, botfull ganz auf Stufe 10, volle Armee (75 im Bestand, 65 Plaetze)
[ -n "$VOLL" ] && Q -c "update players set village_level=10 where $W; update buildings set level=10 where player_id=(select id from players where username='botfull')" && powershell.exe -NoProfile -Command "Stop-ScheduledTask VW_BotPresence; Start-Sleep 1; Start-ScheduledTask VW_BotPresence" && bash start.sh && sleep 3
for r in $(seq 1 ${RUNDEN:-3}); do
 [ -n "$VOLL" ] && Q -c "delete from units where player_id=(select id from players where username='emuclan'); insert into units(player_id, unit_type, quantity) select id, t, n from players, (values ('archer',45),('militia',30)) v(t,n) where username='emuclan'"
 [ -n "$GROSS" ] && Q -c "delete from units where player_id=(select id from players where username='emuclan'); insert into units(player_id, unit_type, quantity) select id, t, n from players, (values ('archer',60),('knight',24),('militia',24)) v(t,n) where username='emuclan'"   # GROSS=1: 36 Einheiten je Kampf
 Q -c "update players set trophies=1221 where $W"; $A shell input tap 140 2180; ui 'Angreifen' 20 || { echo "KEIN GEGNER"; exit 1; }
 $A logcat -c; $A shell input tap $(mitte 'Angreifen'); sleep 5
 $A logcat -d | grep -o "HAENGER [0-9]*" | awk -v r=$r '{n++;s+=$2;if($2>m)m=$2}END{if(n)printf "Kampfstart %d: %d Haenger, Summe %.2f s, laengster %.2f s\n",r,n,s/1000,m/1000}'   # braucht die TEMP-Sonde (HAENGER <ms>) in apps/mobile/index.ts
 $A shell input tap 641 2204; sleep 0.6   # neue Leiste (Dez. 2026): Karten bei x 232, 436, 641, 847
 if [ -n "$VOLL" ]; then $A exec-out screencap -p > ausgabe/ks_voll_start.png; $A shell 'for c in 334 539; do input tap $c 2204; sleep 0.3; for i in 1 2 3 4 5 6 7; do for p in "540 1620" "360 742" "742 742" "225 1530" "765 1575" "945 1440"; do input tap $p; done; done; done'
 elif [ -n "$GROSS" ]; then $A shell 'for c in 641 232 436; do input tap $c 2204; sleep 0.3; for i in 1 2; do for p in "540 1620" "360 742" "742 742" "225 1530" "765 1575" "945 1440"; do input tap $p; done; done; done'; else $A shell "for p in '540 1620' '225 1530' '765 1575' '360 742' '742 742'; do input tap \$p; done"; fi; sleep 1.2; for i in 0 1 2 3; do $A exec-out screencap -p > ausgabe/ks_${r}_$i.png; sleep 0.4; done
 [ "$r" = 1 ] && [ -n "$LAST" ] && bash ruhe.sh 1
 [ -n "$LANG_SEK" ] && for z in $(seq 10 10 $LANG_SEK); do sleep 9; echo "  im Kampf nach ${z} s: $(speicher)"; done   # LANG_SEK=60: Speicher waehrend eines langen Kampfs
 $A shell input tap 909 196; sleep 1.2; $A shell input tap 765 1413; sleep 2; $A exec-out screencap -p > ausgabe/ks_${r}_ende.png; $A shell input tap 540 1766; sleep 5; echo "nach Kampf $r: $(speicher)"
done
[ -n "$REDUZIERT" ] && { $A exec-out screencap -p > ausgabe/ks_dorf_a.png; sleep 0.7; $A exec-out screencap -p > ausgabe/ks_dorf_b.png; schalter; }
$A logcat -d -b crash,main | grep -E "FATAL|Missing uniform| E ReactNativeJS| W ReactNativeJS" | tail -5
