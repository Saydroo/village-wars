"""Uebersichtsbogen der Mauer: je Stufe ein Ring mit Abzweig und Laternen, gezeichnet wie im Spiel.

  python design/blender/_scripts/mauer_bogen.py v01

Setzt die App-Bilder nach Anker und Anzeigebreite aus dem Manifest zusammen und prueft damit auch die Anschluesse.
Die Teileauswahl folgt wallPiece() in packages/shared/src/game/wallConnect.ts.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ASSETS = os.path.join(ROOT, "apps", "mobile", "src", "assets", "factions", "humans")
OUT = os.path.join(ROOT, "design", "blender", "buildings", "wall_anime")
N, Z = 6, 1.8                                        # Ringgroesse in Kacheln, Bildpixel je Weltpixel
RING = {(x, y) for x in range(N) for y in range(N) if x in (0, N - 1) or y in (0, N - 1)} | {(2, 1), (2, 2)}


def piece(x, y):
    n, e, s, w = (x, y - 1) in RING, (x + 1, y) in RING, (x, y + 1) in RING, (x - 1, y) in RING
    if (n and s and not e and not w) or (e and w and not n and not s):
        return ("wall_lamp_" if (x + y) % 4 == 0 else "wall_run_") + ("n" if n else "w")
    q = ("n" if n else "") + ("w" if w else "")
    return "wall_tower" + ("_" + q if q else "")


def main():
    tag = sys.argv[1]
    levels = json.load(open(os.path.join(ASSETS, "manifest.json"), encoding="utf-8"))["building_levels"]
    cw, ch = round((N * 64 + 40) * Z), round((N * 32 + 90) * Z)
    out = Image.new("RGBA", (cw * 5, (ch + 60) * 2), (236, 228, 205, 255))
    d, font = ImageDraw.Draw(out), ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 34)
    for L in range(1, 11):
        ox, oy = (L - 1) % 5 * cw + cw / 2, (L - 1) // 5 * (ch + 60) + 78 * Z
        for x, y in sorted(RING, key=sum):
            typ = piece(x, y)
            e = levels[typ][str(L)]
            fassung = e["file"].rsplit("_", 1)[1]              # jede Stufe zaehlt mit ihrer eigenen Fassung
            im = Image.open(os.path.join(OUT, f"menschen_{typ.replace('_', '-')}_l{L:02d}_{fassung}")).convert("RGBA")
            w = round(e["display_width"] * Z)
            im = im.convert("RGBa").resize((w, round(w * im.height / im.width)), Image.LANCZOS).convert("RGBA")
            sx, sy = ox + (x - y) * 32 * Z, oy + (x + y + 1) * 16 * Z
            out.alpha_composite(im, (round(sx - e["anchor"][0] * im.width), round(sy - e["anchor"][1] * im.height)))
        d.text((ox, oy - 78 * Z + ch + 24), f"Stufe {L} · {levels['wall_run_n'][str(L)]['theme']}", fill=(60, 50, 40, 255), font=font, anchor="mm")
    out.save(os.path.join(OUT, f"menschen_wall_stufen_{tag}.png"), optimize=True)
    print(out.size)


if __name__ == "__main__":
    main()
