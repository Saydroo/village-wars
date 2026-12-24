# -*- coding: utf-8 -*-
"""Kleine Probebilder einer Bewegung rendern, bevor der volle Export laeuft; nimmt Ruecksicht auf laufende Spiele.

  python bewegung_probe.py <einheit> <ordner> [res=380] [az=45,135] [pruefen] clip[:i,i..] ..
Ergebnis: Einzelbilder und je Clip ein Kontrollbogen bogen_<clip>.png; `pruefen` rendert nichts und meldet nur Durchdringungen.
"""
import os, re, subprocess, sys, time, json
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","..")); sys.path[:0]=[R+"/tools",R+"/design/blender/_scripts"]
import leise, bewegung_daten as daten
from PIL import Image, ImageDraw
from blender_exe import BLENDER as B
U,Z=sys.argv[1:3]; opt=dict(a.split("=") for a in sys.argv[3:] if "=" in a); res=opt.get("res","380"); azs=[int(a) for a in opt.get("az","45,135").split(",")]
nur="pruefen" in sys.argv; os.makedirs(Z,exist_ok=True)
clips=[]
for a in sys.argv[3:]:
    if "=" in a or a=="pruefen": continue
    c,_,l=a.partition(":"); clips.append((c,[int(x) for x in l.split(",")] if l else list(daten.CLIPS[U][c].get("bilder",range(daten.CLIPS[U][c]["n"])))))
jobs=[(c,i) for c,l in clips for i in l]; n=max(1,min(6,leise.gleichzeitig(6))); t0=time.time()
teile=[jobs[k::n] for k in range(n) if jobs[k::n]]; P=[]
for k,t in enumerate(teile):
    f=open(f"{Z}/log{k}.txt","w",encoding="utf-8",errors="replace")
    P.append((leise.starten([B,"-b","--factory-startup","--python",R+"/design/blender/_scripts/einheit_bewegung.py","--",U,Z,*[f"{c}:{i}" for c,i in t],f"res={res}","az="+",".join(map(str,azs)),*(["nurpruefen"] if nur else [])],stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT),f,k))
for p,f,k in P: p.wait(); f.close()
z=[]
for p,f,k in P:
    t=open(f"{Z}/log{k}.txt",encoding="utf-8",errors="replace").read()
    if "FERTIG" not in t: print("FEHLER\n"+t[-1800:])
    z+=[l[:230] for l in t.splitlines() if (l.startswith(("PRUEFUNG","HINWEIS")) and not l.endswith("OK"))]
print("\n".join(sorted(z)) or "keine Befunde"); print(f"{len(jobs)} Bilder, {n} gleichzeitig, {time.time()-t0:.0f} s")
if not nur:
    for c,l in clips:
        g=310; sp=min(len(l),10 if len(l)>14 else 7); rz=-(-len(l)//sp); o=Image.new("RGB",(sp*g,rz*g*len(azs)),(106,153,78))
        bb=[Image.open(f"{Z}/{c}_{i:02d}_az{az}.png").getbbox() for az in azs for i in l if os.path.exists(f"{Z}/{c}_{i:02d}_az{az}.png")]
        x0,y0,x1,y1=min(b[0] for b in bb),min(b[1] for b in bb),max(b[2] for b in bb),max(b[3] for b in bb); k_=max(x1-x0,y1-y0); mx,my=(x0+x1)//2,(y0+y1)//2; box=(mx-k_//2-4,my-k_//2-4,mx+k_//2+4,my+k_//2+4)
        for r,az in enumerate(azs):
            for k,i in enumerate(l):
                fn=f"{Z}/{c}_{i:02d}_az{az}.png"
                if not os.path.exists(fn): continue
                im=Image.open(fn).convert("RGBA").crop(box); im=im.resize((g,g),Image.LANCZOS); x,y=(k%sp)*g,(r*rz+k//sp)*g; o.paste(im,(x,y),im); ImageDraw.Draw(o).text((x+5,y+4),f"{c} {i} az{az}",fill="white")
        o.save(f"{Z}/bogen_{c}.png")
