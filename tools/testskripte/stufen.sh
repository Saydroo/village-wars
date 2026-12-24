#!/bin/bash
# stufen.sh <stufe...>: Rathausstufe setzen, App frisch starten, Video + Screenshot; am Ende immer Stufe 1
export MSYS_NO_PATHCONV=1
A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
Q(){ "/c/Users/Ufuk/Claude Code/Werkzeuge/Testdatenbank/pgsql/bin/psql.exe" -h localhost -p 55432 -U postgres -d village_wars -q -At "$@"; }
ID=2ea0debb-7483-4d2d-90e5-39096e0a6972
W='C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/ausgabe'
trap 'Q -c "update buildings set level=1 where id='"'$ID'"'"; echo "Stufe zurueck: $(Q -c "select level from buildings where id='"'$ID'"'")"' EXIT
for L in "$@"; do
  Q -c "update buildings set level=$L where id='$ID'"
  $A shell am force-stop com.villagewars.app; $A shell am start -n com.villagewars.app/.MainActivity >/dev/null
  for i in 1 2 3 4 5 6 7 8 9 10; do sleep 2; $A exec-out screencap -p > "$W/st$L.png"
    g=$(python -c "
from PIL import Image, ImageStat; s=ImageStat.Stat(Image.open('$W/st$L.png').convert('RGB').crop((0,1500,1080,2100))).mean; print(int(s[1]-s[0]))"); [ "$g" -gt 25 ] && break; done
  sleep 2; $A exec-out screencap -p > "$W/st$L.png"
  $A emu screenrecord start --time-limit ${SEK:-8} "$W/st$L.webm" >/dev/null; sleep $((${SEK:-8}+1))
  echo "Stufe $L aufgenommen"
done
