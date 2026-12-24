#!/bin/bash
# ruhe.sh [n]: Dauerlast ohne Beruehrung, n Messungen a 4 s (100 % = ein Prozessorkern).
# Bilder/s: Fenster (gfxinfo) bzw. Karten-Ebene (SurfaceView, Zeitstempel aus SurfaceFlinger). GPU = Grafikkarte des PCs.
export MSYS_NO_PATHCONV=1; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; P=$($A shell pidof com.villagewars.app | tr -d '\r'); T="$(dirname "$0")/ausgabe"
pc(){ powershell.exe -NoProfile -Command "'{0:F0}' -f (Get-Process qemu-system-x86_64).TotalProcessorTime.TotalMilliseconds" | tr -d "\r"; }
for i in $(seq 1 ${1:-2}); do Q0=$(pc); QT0=$(date +%s%N); $A shell dumpsys gfxinfo com.villagewars.app reset >/dev/null; T0=$(date +%s%N)
$A shell top -H -b -d 4 -n 2 -m 40 -p $P | tr -d '\r' > "$T/top_h.txt" & nvidia-smi --query-gpu=utilization.gpu,clocks.gr --format=csv,noheader,nounits -lms 500 > "$T/gpu.txt" 2>/dev/null & G=$!
$A shell top -b -d 4 -n 2 -m 12 | tr -d '\r' > "$T/top_p.txt"; kill $G 2>/dev/null
MS=$(( ($(date +%s%N)-T0)/1000000 )); Q1=$(pc); PC=$(( (Q1-Q0)*100000000/($(date +%s%N)-QT0) )); N=$($A shell dumpsys gfxinfo com.villagewars.app | tr -d '\r' | awk '/Total frames/{print $4}')
S=$($A shell 'dumpsys SurfaceFlinger --list | grep SurfaceView | grep villagewars | grep BLAST | while read -r l; do l=${l#RequestedLayerState\{}; l=${l%% parentId*}; dumpsys SurfaceFlinger --latency "$l"; done' | tr -d '\r' | awk 'NF==3 && $2>0 && $2<9e18 {if(!a) a=$2; b=$2; k++} END{if(k>1) printf "%.0f", (k-1)*1e9/(b-a); else print "-"}')
wait; C=$(awk '/%CPU/{n++} n==2 && /composer/{print $9; exit}' "$T/top_p.txt"); GP=$(awk -F, '{g+=$1; c+=$2; n++} END{if(n) printf "%.0f%% @ %.0f MHz", g/n, c/n}' "$T/gpu.txt")
awk -v f=$(( N*1000/MS )) -v c="${C:-0}" -v s="$S" -v g2="$GP" -v pc="$PC" '/%CPU/{n++; next} n==2 && $9+0>0 {g+=$9; if($(NF-1)=="villagewars.app") u=$9; if(/RenderThread/) r+=$9; if(/mqt_v_js/) j+=$9} END{printf "UI %.0f | Render %.0f | JS %.0f | App gesamt %.0f | composer %.0f | Fenster %d/s, Karte %s/s | PC: Emulator %s%% CPU, GPU %s\n",u,r,j,g,c,f,s,pc,g2}' "$T/top_h.txt"; done
