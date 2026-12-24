#!/bin/bash
# Vorschau: geb_vorschau.sh <typ> <stufen> <tag> [aufloesung]  -> ausgabe/<typ>_<tag>.png (Ruhebild aller Ebenen)
S="/c/Users/Ufuk/Claude Code/Village-Wars/design/blender/_scripts"; BL="/c/Users/Ufuk/Claude Code/Werkzeuge/Blender/blender-5.2.6-windows-x64/blender.exe"
O="C:/Users/Ufuk/AppData/Local/Temp/claude/s/329108284639/scratchpad/geb/$3"; mkdir -p "$O"; R=${4:-1400}
IFS=, read -ra L <<< "$2"; H=$(( (${#L[@]}+1)/2 ))
t(){ [ -n "$1" ] && "$BL" -b --factory-startup --python "$S/gebaeude_anime.py" -- "$TY" "$1" "$O" "$R" "$TG" 2>&1 | grep -aE "ABBRUCH|Error|error:|line [0-9]+, in" | cut -c1-230; }
TY=$1; TG=$3; a=$(IFS=,; echo "${L[*]:0:$H}"); b=$(IFS=,; echo "${L[*]:$H}"); t "$a" & t "$b" & wait
python - "$O" "$1" "$2" "$3" <<'PY'
import json,sys,os
from PIL import Image
O,ty,lv,tag=sys.argv[1:]; slug=ty.replace("_","-"); T=[]
for L in lv.split(","):
    stem=f"{O}/menschen_{slug}_l{int(L):02d}_{tag}"
    if not os.path.exists(stem+".json"): continue
    m=json.load(open(stem+".json")); base=Image.open(stem+".png").convert("RGBA"); r=Image.new("RGBA",base.size)
    for z in ("back","base","front"):
        if z=="base": r.alpha_composite(base); continue
        for ly in m["layers"]:
            if ly["z"]==z and not ly.get("kind"): r.alpha_composite(Image.open(f"{O}/{ly['file']}").convert("RGBA"))
    k=r.width/1400; T.append(r.crop(tuple(int(v*k) for v in ((400,330,1000,1240) if ty=="watchtower" else (380,500,1020,1240)))))
w=max(t.width for t in T); h=T[0].height; n=min(4,len(T)); rows=(len(T)+n-1)//n
o=Image.new("RGBA",(n*w,rows*h),(236,228,205,255))
for i,t in enumerate(T): o.alpha_composite(t,((i%n)*w,(i//n)*h))
o.convert("RGB").save(f"C:/Users/Ufuk/Claude Code/Village-Wars/tools/testskripte/ausgabe/{ty}_{tag}.png"); print(o.size)
PY
