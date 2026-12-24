#!/bin/bash
# bilder.sh <video> <von> <schritt> <x0,y0,x1,y1> <spalten> <reihen> <ziel.png>: Einzelbilder eines Kampfvideos als Bogen
cd "$(dirname "$0")"; O=$(cygpath -m "$PWD/ausgabe"); D="ausgabe/$1"
[ -d "$D" ] || { mkdir -p "$D"; "/c/Users/Ufuk/Claude Code/Werkzeuge/Blender/blender-5.2.6-windows-x64/blender.exe" -b --factory-startup --python vid_frames.py -- "$O/$1.mp4" "$O/$1" < /dev/null >/dev/null 2>&1; }
python - "$@" <<'PY'
import sys, glob
from PIL import Image
v,a,st,box,c,r,ziel=sys.argv[1:8]; c,r=int(c),int(r); box=tuple(map(int,box.split(","))); fs=sorted(glob.glob(f"ausgabe/{v}/f_*.png")); w,h=box[2]-box[0],box[3]-box[1]
o=Image.new("RGB",(c*w,r*h))
for i,f in enumerate(fs[int(a)::int(st)][:c*r]): o.paste(Image.open(f).convert("RGB").crop(box),((i%c)*w,(i//c)*h))
o.save("ausgabe/"+ziel); print(len(fs),"Bilder,",ziel,o.size)
PY
