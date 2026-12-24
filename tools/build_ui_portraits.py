"""Baut die kleinen Bilder fuer Baukatalog, Gebaeude-Fenster und Armee aus den abgenommenen Grafiken.

  python tools/build_ui_portraits.py
Gebaeude: design/blender/buildings/<slug>_anime/menschen_<slug>_lNN_vXX.png (hoechste Fassung je Stufe)
Figuren:  Standbild aus den Bewegungs-Sammelbildern der App (Brustbild und ganze Figur)
Ziel:     apps/mobile/src/assets/ui/bilder/*.webp und apps/mobile/src/components/ui/portraitSources.ts
"""
import glob, json, os, re
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "apps/mobile/src/assets/ui/bilder")
UNITS = os.path.join(ROOT, "apps/mobile/src/assets/factions/humans/units")
PX = 208
GANZ = {"catapult"}      # Maschine mit Bedienern: auch im kleinen Bild ganz zeigen, sonst sieht man nur Balken
GEB = {t: t.replace("_", "-") for t in ("town_hall", "lumber_camp", "quarry", "gold_mine", "storage_wood", "storage_stone", "storage_gold",
                                        "barracks", "research_lab", "hero_hall", "clan_castle", "watchtower", "cannon", "trade_post")}


def speichern(im, name, px=PX):
    l, t, r, b = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    im = im.crop((l, t, r, b)); k = max(im.size)
    q = Image.new("RGBA", (k, k)); q.paste(im, ((k - im.width) // 2, k - im.height))
    q.resize((px, px), Image.LANCZOS).save(os.path.join(DST, name + ".webp"), quality=86, method=6, alpha_quality=95)


os.makedirs(DST, exist_ok=True)
namen = []
for typ, slug in list(GEB.items()) + [("wall", "wall-tower-nw")]:
    ordner = "wall_anime" if typ == "wall" else typ + "_anime"
    for n in range(1, 11):
        f = sorted(glob.glob(f"{ROOT}/design/blender/buildings/{ordner}/menschen_{slug}_l{n:02d}_v*.png"))
        assert f, (typ, n)
        speichern(Image.open(f[-1]).convert("RGBA"), f"{typ}_{n}"); namen.append(f"{typ}_{n}")
j = json.load(open(UNITS + "/bewegung.json"))
for typ in sorted(j):
    x, y, w, h, fx, fy = j[typ]["richtungen"]["az45"]["idle"][0]
    fig = Image.open(f"{UNITS}/{typ}_az45.webp").convert("RGBA").crop((x, y, x + w, y + h))
    speichern(fig, f"unit_{typ}"); namen.append(f"unit_{typ}")
    if typ in GANZ:
        speichern(fig, f"kopf_{typ}", PX); namen.append(f"kopf_{typ}"); continue
    oben = max(0, round(fy - j[typ]["oben"] * j[typ]["ppu"])) if "oben" in j[typ] else 0      # aufrechte Lanze zaehlt nicht
    s = int((fy - oben if oben else h) * 0.60); cx = int(fx) if fx < w else w // 2
    q = Image.new("RGBA", (s, s)); q.paste(fig.crop((max(0, cx - s // 2), oben, min(w, cx + s // 2), oben + s)), (max(0, s // 2 - cx), 0))
    q.resize((PX, PX), Image.LANCZOS).save(f"{DST}/kopf_{typ}.webp", quality=86, method=6, alpha_quality=95); namen.append(f"kopf_{typ}")
for f in glob.glob(DST + "/*.webp"):
    if os.path.basename(f)[:-5] not in namen: os.remove(f)
with open(os.path.join(ROOT, "apps/mobile/src/components/ui/portraitSources.ts"), "w", encoding="utf-8", newline="\n") as o:
    o.write("// Erzeugt von tools/build_ui_portraits.py, nicht von Hand aendern.\nexport const PORTRAITS: Record<string, number> = {\n"
            + "\n".join(f"  {n}: require('../../assets/ui/bilder/{n}.webp')," for n in namen) + "\n};\n")
print(len(namen), "Bilder,", sum(os.path.getsize(f"{DST}/{n}.webp") for n in namen) // 1024, "KB")
