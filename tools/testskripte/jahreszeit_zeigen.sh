#!/bin/bash
# jahreszeit_zeigen.sh <spring|summer|autumn> [kampf | last "1 10"]: Jahreszeit fuer eine Aufnahme erzwingen; die Spielwerte werden am Ende immer zurueckgestellt
cd "$(dirname "$0")"; C="C:/Users/Ufuk/Claude Code/Village-Wars/server/config/game-config.json"; K=$(mktemp); cp "$C" "$K"
neu(){ powershell.exe -NoProfile -Command "Stop-ScheduledTask VW_Backend; Start-Sleep 1; Start-ScheduledTask VW_Backend" >/dev/null; for i in $(seq 1 20); do sleep 1; curl -s -m 2 http://localhost:4000/api/config | grep -q map_season && return; done; echo "BACKEND FEHLT"; }
trap 'cp "$K" "$C"; rm -f "$K"; neu; curl -s http://localhost:4000/api/config | grep -o "\"map_season\":{[^}]*}"' EXIT
python - "$C" "$1" <<'P'
import sys,re; p,j=sys.argv[1:]; b=open(p,"rb").read(); alt=dict(spring="03-01",summer="06-01",autumn="09-01",winter="12-01")
for i,k in enumerate(x for x in alt if x!=j): alt[k]=f"01-0{i+1}"
alt[j]="01-09"; n,c=re.subn(rb'"map_season": \{[^}]*\}',('"map_season": { '+", ".join(f'"{k}": "{v}"' for k,v in alt.items())+" }").encode(),b), 0; assert n[1]==1; open(p,"wb").write(n[0])
P
neu; if [ "$2" = last ]; then bash last_dorf.sh ${3:-1 10}; elif [ -n "$2" ]; then KARTEN="150 414" JE=2 ARMEE="archer:20 knight:6 militia:8" bash kampf_miliz.sh 2>&1 | grep -E "Karte|KEIN|zurueck" | cut -c1-120; cp ausgabe/km_3.png "ausgabe/jz_$1_kampf.png"; else bash jahreszeit.sh "$1"; fi
