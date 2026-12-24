#!/bin/bash
# zurueck_pruefen.sh: Suche ueberspringen (Antippen), Zurueck-Taste vor dem Kampf und im Kampf. Konto danach zurueck
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; O=ausgabe/ui_v3; n=0
sh(){ n=$((n+1)); $A exec-out screencap -p > $O/z_$n.png; }
gefunden(){ for i in $(seq 1 25); do $A exec-out screencap -p > $O/z.png; r=$(python -c "
from PIL import Image; i=Image.open('$O/z.png').convert('RGB'); a=i.getpixel((60,1300)); b=i.getpixel((1000,1500)); print(int(b[0]>110 and b[2]<70 and b[1]<70))"); [ "$r" = 1 ] && return 0; sleep 0.2; done; echo "KEINE GEGENUEBERSTELLUNG"; return 1; }
rm -f $O/z_*.png; bash kampf_konto.sh sichern || exit 1; trap '$A shell am force-stop com.villagewars.app; sleep 1; bash kampf_konto.sh zurueck' EXIT
bash start.sh; sleep 4; $A shell input tap 140 2180; gefunden; sh; $A shell input tap 540 1200; sleep 0.25; sh; sleep 1.5; sh
$A shell input keyevent 4; sleep 2; sh
$A shell input tap 140 2180; gefunden; $A shell input tap 540 1200; sleep 2.5; $A shell input tap 700 2215; sleep 2; sh; $A shell input keyevent 4; sleep 1; sh; $A shell input keyevent 4; sleep 1; sh
$A shell input keyevent 4; sleep 1; $A shell input tap 765 1413; sleep 2.5; sh; $A shell input keyevent 4; sleep 2.5; sh
python - <<'P'
from PIL import Image
o=Image.new("RGB",(9*220,484))
for i in range(9): o.paste(Image.open(f"ausgabe/ui_v3/z_{i+1}.png").convert("RGB").resize((216,480),Image.LANCZOS),(i*220,0))
o.save("ausgabe/ui_v3/_z.png")
P
