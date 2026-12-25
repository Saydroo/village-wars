#!/bin/bash
# kampf_film.sh <name>: Kampf mit eigener Armee filmen (neues Interface), Konten emuclan und botfull danach zurueckstellen.
#   ARMEE="spearman:12 knight:2" SEK=25 ORTE="x y,x y" KARTEN="540:12" SIEG=1 WARTE=45 (bis zum Ergebnis filmen/nachsehen)
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; N=$1; O=ausgabe/$N; mkdir -p "$O"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@" | tr -d '\r'; }
W="username in ('emuclan','botfull')"
stand(){ Q -c "select string_agg(username||' H'||wood||' S'||stone||' G'||gold||' T'||trophies||' ['||coalesce((select string_agg(unit_type||quantity,' ' order by unit_type) from units u where u.player_id=p.id),'')||']', ' | ' order by username) from players p where $W"; }
[ "$(Q -c "select count(*) from information_schema.schemata where schema_name='sicherung'")" = 0 ] || { echo "ALTE SICHERUNG VORHANDEN, erst zurueckstellen"; exit 1; }
Q -c "create schema sicherung; create table sicherung.players as select * from players where $W; create table sicherung.units as select * from units where player_id in (select id from players where $W); create table sicherung.solo as select * from leaderboard_solo where player_id in (select id from players where $W); create table sicherung.heroes as select * from heroes where player_id in (select id from players where $W); create table sicherung.alle as select id, wood, trophies from players; create table sicherung.tag as select * from player_daily_rewards where player_id in (select id from players where $W)"
echo "vorher: $(stand)"
S=$(Q -c "select string_agg(quote_ident(column_name)||'=s.'||quote_ident(column_name), ', ') from information_schema.columns where table_schema='public' and table_name='players' and column_name<>'id' and is_generated='NEVER'")
trap '$A shell am force-stop com.villagewars.app; sleep 2; echo "andere Konten veraendert: $(Q -c "select count(*) from players p join sicherung.alle a using(id) where p.trophies<>a.trophies and p.username not in ('"'emuclan','botfull'"')")"; Q -c "update players p set $S from sicherung.players s where s.id=p.id; delete from units where player_id in (select id from sicherung.players); insert into units select * from sicherung.units; update heroes h set regenerates_at=s.regenerates_at, level=s.level from sicherung.heroes s where s.player_id=h.player_id; update leaderboard_solo l set trophies=s.trophies, rank=s.rank from sicherung.solo s where s.player_id=l.player_id; update player_daily_rewards d set last_claim_date=s.last_claim_date from sicherung.tag s where s.player_id=d.player_id; drop schema sicherung cascade"; echo "zurueck: $(stand)"' EXIT
Q -c "update player_daily_rewards set last_claim_date=(now() at time zone 'Europe/Berlin')::date where player_id in (select id from sicherung.players)"   # sonst liegt an einem neuen Tag die taegliche Belohnung ueber dem Bildschirm
Q -c "update players set trophies=(select trophies from players where username='botfull') where username='emuclan'"   # sonst liegt botfull ausserhalb der Suche
Q -c "delete from units where player_id=(select id from players where username='emuclan')"
for a in $ARMEE; do Q -c "insert into units(player_id, unit_type, quantity) select id, '${a%%:*}', ${a#*:} from players where username='emuclan'"; done
F(){ $A exec-out screencap -p > "$O/$1.png"; }
farbe(){ python - "$1" "$2" "$3" "$4" <<'PY'
import io,os,subprocess,sys,time
from PIL import Image
x,y=int(sys.argv[1]),int(sys.argv[2]); z=tuple(int(sys.argv[3][i:i+2],16) for i in (0,2,4)); t0=time.time()
while time.time()-t0<float(sys.argv[4]):
    i=Image.open(io.BytesIO(subprocess.run([os.path.expanduser("~/AppData/Local/Android/Sdk/platform-tools/adb.exe"),"-s","emulator-5554","exec-out","screencap","-p"],capture_output=True).stdout)).convert("RGB")
    if max(abs(a-b) for a,b in zip(i.getpixel((x,y)),z))<40: sys.exit(0)
    time.sleep(.3)
sys.exit(1)
PY
}
bash start.sh || exit 1; $A logcat -c
$A shell input tap 330 2205; sleep 2.5; F armee; $A shell input swipe 540 1900 540 900 400; sleep 1; F armee2; $A shell input keyevent 4; sleep 1.2
$A shell input tap 140 2180; sleep 1; farbe 540 2215 f08a24 30 || { echo "KEIN GEGNER"; F fehler; exit 1; }; F setup
T0=$SECONDS; $A shell input tap 700 2215; sleep 3.5; F kampf0
$A shell "screenrecord --time-limit ${SEK:-25} --size 720x1600 --bit-rate 9000000 /sdcard/k.mp4" & V=$!; sleep 1
IFS=',' read -ra P <<< "${ORTE:-130 700,130 760,180 820,900 700,950 760,870 820,200 1500,260 1560,880 1500,820 1560,540 1800,480 1780,600 1780}"
n=0; for kz in ${KARTEN:-540:12}; do B="input tap ${kz%:*} 2160; sleep 0.4;"; for k in $(seq 1 ${kz#*:}); do B="$B input tap ${P[$((n % ${#P[@]}))]}; sleep 0.1;"; n=$((n+1)); done; $A shell "$B"; F karte${kz%:*}; done   # KARTEN="320:9 540:13": Karte bei x, Anzahl
[ -n "$ZOOM" ] && { for z in $(seq 1 $ZOOM); do $A shell input tap 995 ${PLUS:-1579}; sleep 0.4; done; $A shell input swipe ${ZIEH:-540 1450 540 900} 500; }   # ZOOM=2 ZIEH="x y x y": nach dem Aufstellen heranzoomen und Karte ziehen
for i in 1 2 3 4 5 6; do sleep 2.2; F k$i; done; wait $V; sleep 1; $A pull /sdcard/k.mp4 "$O/film.mp4" >/dev/null; $A shell rm -f /sdcard/k.mp4
[ -n "$LAST" ] && bash ruhe.sh 1
if [ -n "$SIEG" ]; then   # SIEG=1: alle 3 s nachsehen, die letzten Bilder vor dem Ergebnis behalten (Jubel)
  for i in $(seq 1 ${WARTE:-45}); do F w$((i % 6)); python -c "
from PIL import Image; p=Image.open('$O/w$((i % 6)).png').convert('RGB').getpixel((540,1850)); raise SystemExit(0 if p[0]>215 and p[0]-p[2]>35 else 1)" && { echo "Ergebnis nach etwa $((SECONDS-T0)) s"; break; }; sleep .4; done; sleep 1; F ende
else $A shell input tap 909 196; sleep 1.3; $A shell input tap 765 1413; sleep 2.5; F ende; fi
$A logcat -d | grep -E " [WE] (ReactNativeJS|AndroidRuntime|RNSkia|unknown)" | cut -c1-300 | sort -k7 -u | tail -5
