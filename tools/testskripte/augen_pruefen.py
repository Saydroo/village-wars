# -*- coding: utf-8 -*-
"""Prüft, ob in den Vorderansichten einer Einheit ein Auge fehlt (sprite_qa merkt das nicht).

  python augen_pruefen.py <einheit>
Die Ansichten az45 und az315 zeigen dieselbe Figur gespiegelt: Das Augenweiß im Kopfbereich muss fast gleich groß sein.
Nicht für das Katapult: Seine Ansichten sind nicht gespiegelt, mal steht der eine, mal der andere Mann vorn.
"""
import glob, os, re, sys
from PIL import Image

W = r"C:\Users\Ufuk\Claude Code\Werkzeuge\Einheiten-Einzelbilder"


def weiss(pfad):
    im = Image.open(pfad).convert("RGBA"); l, t, r, b = im.getbbox()
    k = im.crop((l, t, r, t + int((b - t) * 0.55)))
    return sum(1 for r_, g, b_, a in k.get_flattened_data() if a > 250 and min(r_, g, b_) > 225 and max(r_, g, b_) - min(r_, g, b_) < 14)


u = sys.argv[1]; schlecht = n = 0
for p in sorted(glob.glob(os.path.join(W, u, "*_az45.png"))):
    name = re.sub(r"_az45\.png$", "", os.path.basename(p))
    if name.startswith("death"):
        continue
    a, b = weiss(p), weiss(p.replace("_az45.png", "_az315.png")); n += 1
    if min(a, b) < 0.88 * max(a, b):
        schlecht += 1; print(f"AUGE PRÜFEN {name}: az45 {a} Punkte, az315 {b} Punkte")
print(f"{u}: {n} Bildpaare geprüft, {schlecht} auffällig")
sys.exit(1 if schlecht else 0)
