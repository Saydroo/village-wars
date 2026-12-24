# -*- coding: utf-8 -*-
"""Vorschau der Einheiten-Bewegungen aus den App-Sammelbildern (genau das, was das Spiel zeichnet).

  python bewegung_vorschau.py film <aus.webp> <clip> [einheit ..]      bewegtes Bild, je Einheit von vorn und hinten
  python bewegung_vorschau.py alle <aus.webp> <einheit>                 alle fuenf Bewegungen einer Einheit, vorn und hinten
  python bewegung_vorschau.py bogen <aus.png> <einheit> <clip> <az>    alle Bilder nebeneinander
"""
import json, os, sys
from PIL import Image, ImageDraw
U = r"C:\Users\Ufuk\Claude Code\Village-Wars\apps\mobile\src\assets\factions\humans\units"
D = json.load(open(os.path.join(U, "bewegung.json"), encoding="utf-8")); GRAS = (106, 153, 78, 255)
if sys.argv[1] != "bogen":                                               # Bilder, die mehrere Takte stehen (Katapult), wie in der App vervielfachen
    for e in D.values():
        for c, k in e["clips"].items():
            if "takte" in k:
                for r in e["richtungen"].values():
                    if c in r: r[c] = [f for f, t in zip(r[c], k["takte"]) for _ in range(t)]
                k["n"] = sum(k["takte"])
_a = {}
def atlas(u, az):
    if (u, az) not in _a: _a[u, az] = Image.open(os.path.join(U, f"{u}_{az}.webp")).convert("RGBA")
    return _a[u, az]
def male(ziel, u, az, clip, i, fx, fy, s=1.0):
    r0 = 96 * D[u].get("schatten", 31 / 96) * s; s *= 96 / D[u]["ppu"]      # alle Figuren im selben Massstab
    x, y, b, h, ax, ay = D[u]["richtungen"][az][clip][i]
    t = atlas(u, az).crop((x, y, x + b, y + h))
    if s != 1: t = t.resize((max(1, round(b * s)), max(1, round(h * s))), Image.LANCZOS)
    lie = min(1, i / (D[u]["clips"][clip]["n"] - 1)) ** 2 if clip == "death" else 0      # wie battleUnits.ts
    r = r0 + (b * s * .4 - r0) * lie; fl = r * (.4 - .06 * lie); mx = fx + (b / 2 - ax) * s * lie; my = fy + ((h - ay) * s - fl * 1.3) * lie
    sch = Image.new("RGBA", ziel.size, (0, 0, 0, 0)); ImageDraw.Draw(sch).ellipse((mx - r, my - fl, mx + r, my + fl), fill=(0, 0, 0, 68)); ziel.alpha_composite(sch)
    ziel.alpha_composite(t, (round(fx - ax * s), round(fy - ay * s)))
if sys.argv[1] == "bogen":
    aus, u, clip, az = sys.argv[2:6]; n = len(D[u]["richtungen"][az][clip]); V = 1.5 if "schatten" in D[u] else 1; S = 10; W, H = [int(V * v) for v in ((440, 360) if clip == "death" else (330, 300))]
    o = Image.new("RGBA", (S * W, -(-n // S) * H), GRAS); d = ImageDraw.Draw(o)
    for i in range(n):
        x, y = i % S * W, i // S * H; k = Image.new("RGBA", (W * 3, H * 3), (0, 0, 0, 0)); male(k, u, az, clip, i, W * 1.5, H + 245 * V)
        o.alpha_composite(k.crop((W, H, 2 * W, 2 * H)), (x, y)); d.text((x + 4, y + 3), f"{i:02d}", fill="white")
    o.convert("RGB").save(aus); print(aus, o.size)
elif sys.argv[1] == "alle":
    aus, u = sys.argv[2:4]; V = 1.4 if "schatten" in D[u] else 1; M = 0.68 if D[u].get("platz", 1) > 2 else 1.0; F, dauer = 15, 5.6 if M == 1 else 7.5; B = []; X = [int(V * v) for v in (0, 300, 620, 1040, 1380, 1920)]; H = int(370 * V)      # Spalten: Stehen, Laufen, Angriff, Jubel, Umfallen
    for f in range(round(dauer * F)):
        o = Image.new("RGBA", (X[-1], 2 * H), GRAS)
        for c, clip in enumerate(("idle", "walk", "attack", "victory", "death")):
            k = D[u]["clips"][clip]; i = int(f / F * k["fps"] + 1e-6); i = i % k["n"] if k["loop"] else min(max(0, int((f / F % (dauer / 2)) * k["fps"]) - 3), k["n"] - 1)
            for z, az in enumerate(("az45", "az135")):
                if clip in D[u]["richtungen"][az]: male(o, u, az, clip, i, (X[c] + X[c + 1]) / 2 + V * {"attack": 50, "death": -75}.get(clip, 0) * (1 if z == 0 else -1), H * z + V * (195 if clip == "death" and z else 280), M)
        B.append(o.convert("RGB"))
    B[0].save(aus, save_all=True, append_images=B[1:], duration=round(1000 / F), loop=0, quality=86); print(aus, len(B), "Bilder", os.path.getsize(aus) // 1024, "KB"); B[33].save(aus[:-5] + "_probe.png")
else:
    aus, clip = sys.argv[2:4]; us = sys.argv[4:] or sorted(D); W, H = 360, 330
    fps = {u: D[u]["clips"][clip]["fps"] for u in us}; azs = [a for a in ("az45", "az135") if a in D[us[0]]["richtungen"] and clip in D[us[0]]["richtungen"][a]]
    dauer = max(D[u]["clips"][clip]["n"] / fps[u] for u in us) + (0 if D[us[0]]["clips"][clip]["loop"] else 0.8); F = max(fps.values()); B = []
    for f in range(round(dauer * F)):
        o = Image.new("RGBA", (W * len(us), H * len(azs)), GRAS)
        for c, u in enumerate(us):
            n = D[u]["clips"][clip]["n"]; i = int(f / F * fps[u]); i = i % n if D[u]["clips"][clip]["loop"] else min(i, n - 1)
            for z, az in enumerate(azs): male(o, u, az, clip, i, W * (c + .5), H * z + 270)
        B.append(o.convert("RGB"))
    B[0].save(aus, save_all=True, append_images=B[1:], duration=round(1000 / F), loop=0, quality=88); print(aus, len(B), "Bilder", os.path.getsize(aus) // 1024, "KB")
