#!/bin/bash
# serie.sh <ordner> <anzahl> <pause> <suchwort>: App neu starten, auf das Suchwort im Protokoll warten, Bilder aufnehmen, Uebersicht bauen
export MSYS_NO_PATHCONV=1; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; O="/c/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/ausgabe/$1"
mkdir -p "$O"; rm -f "$O"/s_*.png; $A logcat -c; $A shell am force-stop com.villagewars.app; $A shell am start -n com.villagewars.app/.MainActivity >/dev/null
for i in $(seq 1 25); do sleep 0.6; $A logcat -d -s ReactNativeJS:V 2>/dev/null | grep -q "$4" && break; done
for i in $(seq 1 $2); do $A exec-out screencap -p > "$O/s_$(printf %02d $i).png"; sleep $3; done
$A logcat -d -s ReactNativeJS:V AndroidRuntime:E | grep -v beginning | tail -6 | cut -c1-260
python - "C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/ausgabe/$1" <<'P'
import glob,sys; from PIL import Image
l=sorted(glob.glob(sys.argv[1]+"/s_*.png")); z=-(-len(l)//6); o=Image.new("RGB",(6*330,z*740))
for i,p in enumerate(l): o.paste(Image.open(p).convert("RGB").resize((324,720),Image.LANCZOS),((i%6)*330,(i//6)*740))
o.save(sys.argv[1]+"/_s.png")
P
