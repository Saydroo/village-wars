#!/bin/bash
# mauer_zeit.sh [bild]: Zeiten beim Antippen einer Mauer und beim Ausbau aller 64 Mauern (Sonden TEMP-PROBE in Kopien, danach alter Stand)
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
R="/c/Users/Ufuk/Claude Code/Village-Wars/apps/mobile/src"; S=/c/Users/Ufuk/AppData/Local/Temp/claude/s/329108284639/scratchpad
cp "$R/store/index.ts" $S/p_store; cp "$R/components/village/VillageCanvas.tsx" $S/p_canvas
ende(){ $A shell am force-stop com.villagewars.app; bash konto.sh zurueck | cut -c1-50; cp $S/p_store "$R/store/index.ts"; cp $S/p_canvas "$R/components/village/VillageCanvas.tsx"; echo "Sonden uebrig: $(cat "$R/store/index.ts" "$R/components/village/VillageCanvas.tsx" | grep -c TEMP-PROBE)"; }
bash konto.sh sichern | cut -c1-40 && trap ende EXIT || exit 1
python - "$(cygpath -m "$R")" <<'PY'
import sys
R=sys.argv[1]
def e(p,a,n):
    b=open(p,"rb").read().decode(); assert b.count(a)==1,(p,a); open(p,"wb").write(b.replace(a,n).encode())
e(R+"/store/index.ts","await apiClient.upgradeWalls(level);","const t0 = Date.now(); console.log('TEMP-PROBE start'); await apiClient.upgradeWalls(level); console.log('TEMP-PROBE api ' + (Date.now() - t0)); setTimeout(() => console.log('TEMP-PROBE js frei nach 8s-Timer, Verzug ' + (Date.now() - t0 - 8000)), 8000);")
p=R+"/components/village/VillageCanvas.tsx"
e(p,"  // Kamera: Grid-Mitte auf Bildschirmmitte zentrieren, Pan additiv.","  const tR = Date.now(); useEffect(() => { const d = Date.now() - tR; setTimeout(() => console.log('TEMP-PROBE Karte gebaut in ' + d + ' ms, danach blockiert ' + (Date.now() - tR - d)), 0); });\n  // Kamera: Grid-Mitte auf Bildschirmmitte zentrieren, Pan additiv.")
PY
bash start.sh; sleep 7; $A logcat -c; echo "Tipp Mauer $($A shell date +%H:%M:%S.%3N)"; $A shell input tap 165 1800; sleep 5
echo "Tipp Alle  $($A shell date +%H:%M:%S.%3N)"; $A shell input tap 540 2098
sleep 0.4; for i in 1 2 3 4 5 6; do $A exec-out screencap -p > ausgabe/m$i.png; done; sleep 2
$A logcat -d -v time | grep -a "TEMP-PROBE" | sed -E 's/I\/ReactNativeJS\([ 0-9]+\): TEMP-PROBE//' | cut -c7-130; $A logcat -d | grep -aiE "ReactNativeJS.*(error|warn)" | head -5
