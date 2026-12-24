#!/bin/bash
# suche_pruefen.sh: Gegnersuche mit Antippen ueberspringen, danach dasselbe mit "Effekte reduzieren" (wird wieder ausgeschaltet). Startet keinen Kampf.
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; O=ausgabe/ui_v3
sh(){ $A exec-out screencap -p > $O/$1.png; }
ui(){ for i in 1 2 3 4 5 6; do $A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml 2>/dev/null; rm -f /sdcard/u.xml" | tr -d '\r' > ausgabe/u.xml; grep -qE "$1" ausgabe/u.xml && return 0; sleep 0.5; done; return 1; }
mitte(){ grep -oE "$1[^>]*" ausgabe/u.xml | head -1 | grep -oE '\[[0-9]+,[0-9]+\]' | tr -d '[]' | tr ',' ' ' | awk '{x+=$1;y+=$2}END{if(NR)print int(x/NR),int(y/NR)}'; }
schalter(){ $A shell input tap 742 2205; sleep 1.5; ui 'Einstellungen' || echo "KEIN MENUE"; $A shell input tap $(mitte 'text="Einstellungen"'); sleep 1.2; ui 'android.widget.Switch' || echo "KEIN SCHALTER"
 $A shell input tap $(mitte 'class="android.widget.Switch"'); sleep 0.8; ui 'android.widget.Switch'; echo "Schalter: $(grep -o 'class="android.widget.Switch"[^>]*' ausgabe/u.xml | head -1 | grep -o 'checked="[a-z]*"')"; sh "$1"; $A shell input keyevent 4; sleep 1.2; }
suche(){ $A shell input tap 140 2180; for k in 1 2 3 4 5 6 7 8 9 10 11 12; do sleep 0.45; sh "$1_$k"; done; }
bash start.sh; sleep 5
suche a; $A shell input tap 540 1200; sleep 1.6; sh a_nach; $A shell input keyevent 4; sleep 2; sh a_dorf
schalter r_an; suche r; $A shell input tap 540 1200; sleep 1.2; sh r_nach; $A shell input keyevent 4; sleep 2; schalter r_aus
python - <<'P'
from PIL import Image
for g,l in (("a",[f"a_{k}" for k in range(1,13)]+["a_nach","a_dorf"]),("r",[f"r_{k}" for k in range(1,13)]+["r_nach","r_aus"])):
    o=Image.new("RGB",(7*260,2*572))
    for i,n in enumerate(l): o.paste(Image.open(f"ausgabe/ui_v3/{n}.png").convert("RGB").resize((255,567),Image.LANCZOS),((i%7)*260,(i//7)*572))
    o.save(f"ausgabe/ui_v3/_suche_{g}.png")
P
