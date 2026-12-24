#!/bin/bash
# ladezeit.sh: App neu starten, messen, wann Karte und Gebaeude zu sehen sind (Sekunden ab Start), je ~0,5 s ein Bild
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
$A logcat -c; $A shell am force-stop com.villagewars.app
$A shell 'rm -f /data/local/tmp/lz_*; u() { read x y < /proc/uptime; echo ${x%.*}${x#*.}; }; a=$(u); am start -n com.villagewars.app/.MainActivity >/dev/null; i=100; t=0; while [ $t -lt 1500 ]; do t=$(( $(u)-a )); screencap /data/local/tmp/lz_$i.raw; echo "$i $t"; i=$((i+1)); sleep 0.25; done' | tr -d '\r' > ausgabe/lz.txt
rm -rf ausgabe/lz; mkdir -p ausgabe/lz; $A pull /data/local/tmp/. ausgabe/lz/ >/dev/null 2>&1; $A shell 'rm -f /data/local/tmp/lz_*.raw'
python - <<'PY'
from PIL import Image, ImageStat
import os
k=g=None; dunkel=False
for z in open("ausgabe/lz.txt"):
    i,t=z.split(); t=int(t)/100; p=f"ausgabe/lz/lz_{i}.raw"
    if not os.path.exists(p): continue
    d=open(p,"rb").read(); w,h=int.from_bytes(d[:4],"little"),int.from_bytes(d[4:8],"little"); im=Image.frombytes("RGBA",(w,h),d[len(d)-w*h*4:]).convert("RGB")
    s=ImageStat.Stat(im.crop((0,700,1080,2100))); gr=s.mean[1]-s.mean[0]; st=s.stddev[0]
    if gr<3 and st<3: dunkel=True
    if not dunkel: continue
    if k is None and gr>20: k=t
    if k and g is None and st>38: g=t
    if k: print(f"{t:.1f}s {gr:.0f}/{st:.0f}",end=" | ")
print(f"\nKarte {k}s, Gebaeude {g}s")
PY
$A logcat -d | grep -a "PROBE\|Running \"main\"" | sed -E 's/^[0-9-]+ ([0-9:.]+).*ReactNativeJS: /\1 /' | cut -c1-150; rm -rf ausgabe/lz
