#!/bin/bash
# Nutzung: drag_measure.sh <name>  → Video + Frames + Bewegungsreihe
NAME=$1
ADB='/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe'
SP='C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/ausgabe'
BL='C:\Users\Ufuk\Claude Code\Werkzeuge\Blender\blender-5.2.6-windows-x64\blender.exe'
rm -rf "$SP/$NAME"; mkdir -p "$SP/$NAME"
"$ADB" -s emulator-5554 emu screenrecord start --time-limit 7 "$SP/$NAME.webm" >/dev/null
sleep 2
# Ziehen: 4 Wischer hin und her (je 500 ms), damit eine Folge entsteht
MSYS_NO_PATHCONV=1 "$ADB" -s emulator-5554 shell "input swipe 300 1600 800 1300 500; input swipe 800 1300 300 1600 500; input swipe 300 1600 800 1300 500; input swipe 800 1300 300 1600 500"
sleep 4
"$BL" -b --factory-startup --python "C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/vid_frames.py" -- "$SP/$NAME.webm" "$SP/$NAME" 2>&1 | grep -a "FRAMES"
