#!/bin/bash
# anmelden.sh: meldet emuclan auf dem Anmeldebildschirm an. Das Passwort kommt aus docs/STATUS.md und wird nie ausgegeben.
export MSYS_NO_PATHCONV=1; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"
P=$(sed -n 's/^- `emuclan` \/ `\([^`]*\)`.*/\1/p' "/c/Users/Ufuk/Claude Code/Village-Wars/docs/STATUS.md"); [ -n "$P" ] || { echo "kein Passwort gefunden"; exit 1; }
$A shell input tap 764 570; sleep 1.2   # Reiter "Anmelden" (auf dem Reiter "Neues Konto" oben rechts)
$A shell input tap 540 1806; sleep 0.8; $A shell input text emuclan; $A shell input keyevent 61; sleep 0.3; $A shell input text "'$P'" >/dev/null 2>&1; $A shell input keyevent 4; sleep 0.8; $A shell input tap 540 2160
