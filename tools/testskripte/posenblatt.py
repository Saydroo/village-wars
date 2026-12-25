# -*- coding: utf-8 -*-
"""Posen-Blatt und Einzelposen einer Einheit aus den fertigen Einzelbildern des Exports.

  python posenblatt.py <einheit> <version> idle=0 walk=2 attack=7 victory=5      Bildnummer je Bewegung
Ziel: design/blender/units/<einheit>/menschen_<einheit>_<bewegung>-az<az>_<version>.png und .._posen_<version>.png
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
W = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
u, ver = sys.argv[1:3]; wahl = {k: int(v) for k, v in (a.split("=") for a in sys.argv[3:])}
Z = os.path.join(os.path.dirname(W), "Werkzeuge", "Einheiten-Einzelbilder", u); U = os.path.join(W, "design", "blender", "units", u, f"menschen_{u}_")
name = {"idle": "Stehen", "walk": {"catapult": "Fahren", "archangel": "Fliegen"}.get(u, "Laufen"), "attack": "Heilen" if u == "healer" else "Angriff", "victory": "Sieg", "death": "Besiegt"}
o = Image.new("RGBA", (20 + 492 * len(wahl), 1190), (236, 230, 215, 255)); d = ImageDraw.Draw(o)
f1, f2 = ImageFont.truetype("arial.ttf", 26), ImageFont.truetype("arial.ttf", 18); grau = (120, 115, 100)
for i, (p, b) in enumerate(wahl.items()):
    x = 20 + 492 * i; d.text((x, 6), name[p], font=f1, fill=(30, 28, 24)); d.text((x, 1062), "Spielgroesse 80 px", font=f2, fill=grau)
    for j, a in enumerate((45, 315 if p == "victory" else 135)):
        im = Image.open(os.path.join(Z, f"{p}_{b:02d}_az{a}.png")).convert("RGBA"); l, t, r, u_ = im.getbbox()
        ziel = U + f"{p}-az{a}_{ver}.png"; assert not os.path.exists(ziel), ziel + " gibt es schon"
        im.crop((l - 16, t - 16, r + 16, u_ + 16)).save(ziel); im = im.crop((l, t, r, u_)); y = 44 + 510 * j; d.text((x, y), f"az{a}", font=f2, fill=grau)
        k = min(440 / im.width, 455 / im.height); g = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS); o.alpha_composite(g, (x + (460 - g.width) // 2, y + 22 + 455 - g.height))
        k = 80 / im.height; g = im.resize((int(im.width * k), 80), Image.LANCZOS); o.alpha_composite(g, (x + 40 + 150 * j, 1092))
o.convert("RGB").save(U + f"posen_{ver}.png"); print(U + f"posen_{ver}.png")
