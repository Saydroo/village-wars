#!/bin/bash
# App frisch starten und warten, bis die Karte zu sehen ist
export MSYS_NO_PATHCONV=1
A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
W='C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/ausgabe'
$A shell am force-stop com.villagewars.app; $A shell am start -n com.villagewars.app/.MainActivity >/dev/null
for i in $(seq 1 12); do sleep 2; rm -f "$W/start.png"; $A exec-out screencap -p > "$W/start.png"
  g=$(python -c "
from PIL import Image, ImageStat; i=Image.open('$W/start.png').convert('RGB'); r=i.getpixel((860,2180)); t=ImageStat.Stat(i.crop((0,700,1080,2000))); print(99*(r[1]>120 and r[1]>r[0]+40 and r[1]>r[2]+60 and max(t.stddev)>14))" 2>/dev/null || echo 0)
  [ "$g" -gt 20 ] && { echo "Karte da nach $((i*2))s"; exit 0; }; done; echo "KEINE KARTE"
