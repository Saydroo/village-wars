#!/bin/bash
# dungeon_film.sh <name>: oeffnet den Dungeon NUR fuer diesen Test, laesst emuclan eine Welle kaempfen und filmt sie.
# Danach: Spielwerte, Armee, Spieler und Dungeon-Laeufe wieder wie vorher. ARMEE="spearman:8 knight:4" SEK=18
# WERTE=<datei.json> setzt fuer diesen Test andere Dungeon-Werte ein (Form wie bei dungeon_trupp.ts), STUFE=Schwer waehlt die Schwierigkeit, WAHL den Trupp, TH=8 das Rathaus.
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; O=ausgabe/$1; mkdir -p "$O"
G="/c/Users/Ufuk/Claude Code/Village-Wars/server/config/game-config.json"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@" | tr -d '\r'; }
P="(select id from players where username='emuclan')"
stand(){ Q -c "select username||' G'||gold||' D'||gems||' T'||trophies||' ['||coalesce((select string_agg(unit_type||quantity,' ' order by unit_type) from units u where u.player_id=p.id),'')||'] Laeufe '||(select count(*) from dungeon_runs d where d.player_id=p.id) from players p where username='emuclan'"; }
backend(){ schtasks.exe /end /tn VW_Backend >/dev/null; sleep 1; schtasks.exe /run /tn VW_Backend >/dev/null; for i in $(seq 1 30); do curl -s -m 2 http://localhost:4000/api/health | grep -q '"ok"' && return 0; sleep 1; done; echo "BACKEND STARTET NICHT"; return 1; }
[ "$(Q -c "select count(*) from information_schema.schemata where schema_name='sicherung'")" = 0 ] || { echo "ALTE SICHERUNG VORHANDEN, erst zurueckstellen"; exit 1; }
grep -q '"dev_always_open": false' "$G" || { echo "dev_always_open steht nicht auf false"; exit 1; }
Q -c "create schema sicherung; create table sicherung.players as select * from players where id=$P; create table sicherung.units as select * from units where player_id=$P; create table sicherung.laeufe as select id from dungeon_runs where player_id=$P; create table sicherung.tag as select * from player_daily_rewards where player_id=$P"
echo "vorher:  $(stand)"
S=$(Q -c "select string_agg(quote_ident(column_name)||'=s.'||quote_ident(column_name), ', ') from information_schema.columns where table_schema='public' and table_name='players' and column_name<>'id' and is_generated='NEVER'")
cp "$G" "$O/config.sicherung"
trap '$A shell am force-stop com.villagewars.app; cp "$O/config.sicherung" "$G" && rm -f "$O/config.sicherung"; Q -c "update players p set $S from sicherung.players s where s.id=p.id; delete from units where player_id=$P; insert into units select * from sicherung.units; delete from dungeon_runs where player_id=$P and id not in (select id from sicherung.laeufe); update player_daily_rewards d set last_claim_date=s.last_claim_date from sicherung.tag s where s.player_id=d.player_id; drop schema sicherung cascade"; backend; echo "zurueck: $(stand)"' EXIT
sed -i 's/"dev_always_open": false/"dev_always_open": true/' "$G"
[ -z "$WERTE" ] || python - "$(cygpath -m "$G")" "$(cygpath -m "$WERTE")" <<'PY' || exit 1
import json,sys
c=json.load(open(sys.argv[1],encoding="utf-8")); w=json.load(open(sys.argv[2],encoding="utf-8")); d=c["dungeon"]; s=w.pop("schwer",{})
for k,v in w.items(): d[k]={**d[k],**v} if isinstance(v,dict) else v
for x in d["difficulties"]: x.update(s.get(x["id"],{}))
json.dump(c,open(sys.argv[1],"w",encoding="utf-8"),ensure_ascii=False,indent=2)
PY
backend || exit 1
[ -z "$TH" ] || Q -c "update players set village_level=$TH where id=$P"
Q -c "update player_daily_rewards set last_claim_date=(now() at time zone 'Europe/Berlin')::date where player_id in (select id from sicherung.players)"   # sonst liegt an einem neuen Tag die taegliche Belohnung ueber dem Bildschirm
Q -c "delete from units where player_id=$P"
for a in ${ARMEE:-spearman:8 knight:4}; do Q -c "insert into units(player_id, unit_type, quantity) values ($P, '${a%%:*}', ${a#*:})"; done
F(){ $A exec-out screencap -p > "$O/$1.png"; }
knopf(){ python - "$1" <<'PY'
# Knopf an seiner Farbe finden (Spalte x=200) und antippen
import io,os,subprocess,sys,time
from PIL import Image
z=tuple(int(sys.argv[1][i:i+2],16) for i in (0,2,4)); adb=[os.path.expanduser("~/AppData/Local/Android/Sdk/platform-tools/adb.exe"),"-s","emulator-5554"]
for _ in range(14):
    i=Image.open(io.BytesIO(subprocess.run(adb+["exec-out","screencap","-p"],capture_output=True).stdout)).convert("RGB"); lauf=0
    for y in range(500,2380):
        lauf = lauf+1 if max(abs(a-b) for a,b in zip(i.getpixel((200,y)),z))<34 else 0
        if lauf>=45: subprocess.run(adb+["shell","input","tap","540",str(y-10)]); print("Knopf bei",y-10); sys.exit(0)
    time.sleep(.5)
print("KNOPF NICHT GEFUNDEN",sys.argv[1]); sys.exit(1)
PY
}
tippe(){ # Knopf ueber seinen Vorlese-Text finden und antippen: tippe "Dungeon betreten" [anzahl]
  $A shell uiautomator dump /sdcard/u.xml >/dev/null 2>&1; $A shell cat /sdcard/u.xml > "$O/u.xml"
  python - "$O/u.xml" "$1" "${2:-1}" <<'PY'
import os,re,subprocess,sys,time
x=open(sys.argv[1],encoding="utf-8").read(); m=[n for n in re.findall(r"<node [^>]*>",x) if re.search(r'(content-desc|text)="'+re.escape(sys.argv[2]),n)]
if not m: print("NICHT GEFUNDEN:",sys.argv[2],"| zu sehen:",re.findall(r'content-desc="([^"]+)"',x)[:30]); sys.exit(1)
b=list(map(int,re.findall(r"\d+",re.search(r'bounds="([^"]+)"',m[0]).group(1)))); adb=[os.path.expanduser("~/AppData/Local/Android/Sdk/platform-tools/adb.exe"),"-s","emulator-5554"]
for _ in range(int(sys.argv[3])): subprocess.run(adb+["shell","input","tap",str((b[0]+b[2])//2),str((b[1]+b[3])//2)]); time.sleep(.35)
print("getippt:",sys.argv[2],b)
PY
}
bash start.sh || exit 1; $A logcat -c
if [ -n "$TOR" ]; then   # TOR=1: vorher die Portalinsel mit offenem Tor filmen (tor.png, tor.mp4)
  for i in 1 2 3; do $A shell input swipe 500 1500 900 700 350; sleep 0.4; done; $A shell input swipe 200 1200 800 1200 400; sleep 1.2; $A shell input swipe 950 1200 250 1050 700; sleep 1.5; F tor
  $A shell "screenrecord --time-limit 5 --size 720x1600 --bit-rate 9000000 /sdcard/t.mp4"; $A pull /sdcard/t.mp4 "$O/tor.mp4" >/dev/null; $A shell rm -f /sdcard/t.mp4
fi
$A shell input tap 742 2205; sleep 0.9; $A shell input tap 667 2175; sleep 2; F offen
if [ -n "$STUFE" ]; then tippe "$STUFE,"; sleep 0.8; F stufe; fi   # STUFE=Albtraum
if [ -n "$WAHL" ]; then   # WAHL="Trupp leeren|Eine Einheit Ritter mehr*3": eigenen Trupp antippen
  $A shell input swipe 540 1900 540 ${HOCH:-900} 500; sleep 0.8; F auswahl
  IFS='|' read -ra W <<< "$WAHL"; for w in "${W[@]}"; do case "$w" in *'*'*) tippe "${w%%\**}" "${w##*\*}";; *) tippe "$w";; esac; done; sleep 0.5; F gewaehlt
fi
for i in 1 2; do $A shell input swipe 540 1900 540 500 300; sleep 0.5; done; F unten
tippe "Dungeon betreten" || { F fehler; exit 1; }; sleep 1.8; F lauf
$A shell "screenrecord --time-limit ${SEK:-18} --size 720x1600 --bit-rate 9000000 /sdcard/d.mp4" & V=$!; sleep 0.7
knopf "${ORANGE:-f8922d}" || F fehler; wait $V; F ende; $A pull /sdcard/d.mp4 "$O/film.mp4" >/dev/null; $A shell rm -f /sdcard/d.mp4
$A logcat -d | grep -E " [WE] (ReactNativeJS|AndroidRuntime|RNSkia|unknown)" | cut -c1-300 | sort -k7 -u | tail -5
