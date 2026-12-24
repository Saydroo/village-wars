#!/bin/bash
# zieh_fps.sh: Bilder/s der Karte waehrend eines 4-s-Zugs + Threadlast
export MSYS_NO_PATHCONV=1; A="/c/Users/Ufuk/AppData/Local/Android/Sdk/platform-tools/adb.exe -s emulator-5554"; P=$($A shell pidof com.villagewars.app | tr -d '\r')
$A shell "input swipe 300 1600 800 1300 2000; input swipe 800 1300 300 1600 2000" & sleep 0.8
$A shell top -H -b -d 2 -n 2 -m 12 -p $P | tr -d '\r' | awk '/%CPU/{n++;next} n==2 && $9+0>1 {k=$(NF-1); if(k=="villagewars.app") u=$9; if(/mqt_v_js/) j+=$9; if(/RenderThread/) r=$9} END{printf "UI %.0f | Render %.0f | JS %.0f", u,r,j}'
$A shell 'dumpsys SurfaceFlinger --list | grep SurfaceView | grep villagewars | grep BLAST | while read -r l; do l=${l#RequestedLayerState\{}; l=${l%% parentId*}; dumpsys SurfaceFlinger --latency "$l"; done' | tr -d '\r' | awk 'NF==3 && $2>0 && $2<9e18 {t[++k]=$2} END{s=k>40?k-40:1; printf " | Karte beim Ziehen %.0f Bilder/s\n", (k-s)*1e9/(t[k]-t[s])}'; wait
