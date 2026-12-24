#!/bin/bash
# kampf_rundgang.sh <ordner>: Suche abbrechen (Zurueck-Taste), neu suchen, Kampf starten, Einheiten setzen, Rueckfrage, Aufgeben, Ergebnis. Bilder je Schritt, Konto wird gesichert und zurueckgestellt.
export MSYS_NO_PATHCONV=1; cd "$(dirname "$0")"; O=$1; mkdir -p "$O"; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
F(){ $A exec-out screencap -p > "$O/$1.png"; }; T(){ $A shell input tap $1 $2; sleep ${3:-1}; }
W(){ python - "$1" "$2" "$3" "$4" "${5:-12}" <<'PY'
import io,os,subprocess,sys,time
from PIL import Image
x,y=int(sys.argv[1]),int(sys.argv[2]); z=tuple(int(sys.argv[3][i:i+2],16) for i in (0,2,4)); t0=time.time()
while time.time()-t0<float(sys.argv[5]):
    i=Image.open(io.BytesIO(subprocess.run([os.path.expanduser("~/AppData/Local/Android/Sdk/platform-tools/adb.exe"),"-s","emulator-5554","exec-out","screencap","-p"],capture_output=True).stdout)).convert("RGB")
    if max(abs(a-b) for a,b in zip(i.getpixel((x,y)),z))<40: print(f"{sys.argv[4]} nach {time.time()-t0:.1f}s"); sys.exit(0)
    time.sleep(.3)
print(sys.argv[4],"NICHT gesehen, Farbe",i.getpixel((x,y))); sys.exit(1)
PY
}
bash kampf_konto.sh sichern || exit 1
bash start.sh; $A logcat -c
T 140 2180 1.6; F a_suche; $A shell input keyevent 4; sleep 1.6; F b_abgebrochen
W 860 2230 "$($A exec-out screencap -p | python -c "import sys,io; from PIL import Image; print('%02x%02x%02x'%Image.open(io.BytesIO(sys.stdin.buffer.read())).convert('RGB').getpixel((860,2230)))")" "Dorf-Leiste" 1
T 140 2180 1; W 540 2215 f08a24 "Knopf Angreifen" 24 ; F c_setup
$A shell "uiautomator dump /sdcard/u.xml >/dev/null 2>&1; cat /sdcard/u.xml" | grep -oE 'content-desc="(Kampf starten|Zurück)"[^>]*bounds="[^"]*"' | sed -E 's/content-desc="([^"]*)".*bounds="([^"]*)"/\1 \2/'
T 700 2215 2.5; F d_kampf; T 540 2160 0.6; T 130 700 0.5; T 130 760 0.8; F e_gesetzt
T 909 196 1.3; F f_rueckfrage
bash kampf_konto.sh stand
$A logcat -d | grep -E " [WE] (ReactNativeJS|AndroidRuntime|RNSkia|unknown)" | cut -c1-300 | sort -k7 -u | tail -5
