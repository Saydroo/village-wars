"""Baut die App-Bilder der Gegnersuche aus den Blender-Renders (suche_szene.py, suche_inseln.py).

  python tools/build_ui_szenen.py
Quelle: design/blender/ui/szenen/ui_szene_<name>_vNN.png (es zaehlt die hoechste Fassung), dazu der abgenommene
        Bogenschuetze als Spaeher. Ziel: apps/mobile/src/assets/ui/szene/*.webp und components/battle/sceneSources.ts
"""
import glob, os, re
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, DST = os.path.join(ROOT, "design/blender/ui/szenen"), os.path.join(ROOT, "apps/mobile/src/assets/ui/szene")
SPAEHER = os.path.join(ROOT, "design/blender/units/archer/menschen_archer_idle-az45_v10.png")
ZEITEN = {"fruehling": "spring", "sommer": "summer", "herbst": "autumn", "winter": "winter"}
BREITE = dict(banner_blau=560, banner_rot=560, schwerter=620, fernrohr=760, flamme=220, wolke_a=1100, wolke_b=1100, wolke_c=1100)
BALLON_H, INSEL_B = 1150, 680
# Standorte der Gebaeude auf einer Insel: Bild-rechts und zur Kamera in Kacheln ab Inselmitte, Kantenlaenge in Kacheln
PLAETZE = [("town_hall", 0.15, -0.95, 3.9), ("a", -2.55, 1.05, 2.45), ("b", 2.6, 0.95, 2.45), ("c", 0.05, 2.35, 1.75)]
KACHEL, MITTE = 100, 730                                # Massstab in suche_inseln.py: ORT 14,6 Kacheln auf 1460 px, TZ -0,15

quelle = {}
for f in sorted(glob.glob(SRC + "/ui_szene_*_v*.png")):
    quelle[re.match(r"ui_szene_(.+)_v\d+\.png", os.path.basename(f)).group(1)] = f
os.makedirs(DST, exist_ok=True)
rahmen = lambda im: im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
eintraege, inseln = [], {}


def raus(name, im, b, qual=88):
    im = im.resize((b, round(im.height * b / im.width)), Image.LANCZOS)
    im.save(os.path.join(DST, name + ".webp"), quality=qual, method=6, alpha_quality=95)
    return im


# Ballon: drei Lagen mit demselben Ausschnitt (hinten, Spaeher, vorn)
h, v = (Image.open(quelle["ballon_" + k]).convert("RGBA") for k in ("hinten", "vorn"))
fig = Image.open(SPAEHER).convert("RGBA"); fig = fig.crop(rahmen(fig)); k = h.height / 1.24    # Bildpunkte je Einheit in ui_symbole.szene()
fh = round(0.335 * k); fig = fig.resize((round(fig.width * fh / fig.height), fh), Image.LANCZOS)
sp = Image.new("RGBA", h.size); sp.alpha_composite(fig, (h.width // 2 - fig.width // 2 + round(0.004 * k), round(h.height / 2 + 0.478 * k * 0.974) - fh))
l, t, r, b = rahmen(Image.alpha_composite(h, v)); box = (l - 6, t - 6, r + 6, b + 6)
for name, im in (("ballon_hinten", h), ("spaeher", sp), ("ballon_vorn", v)):
    im = im.crop(box); im = raus(name, im, round(im.width * BALLON_H / im.height)); eintraege.append((name, im.size))
for name, breit in BREITE.items():
    im = Image.open(quelle[name]).convert("RGBA"); im = raus(name, im.crop(rahmen(im)), breit); eintraege.append((name, im.size))
for key in "abc":
    for z, season in ZEITEN.items():
        im = Image.open(quelle[f"insel_{key}_{z}"]).convert("RGBA"); l, t, r, b = rahmen(im); w, hh = r - l, b - t
        raus(f"insel_{key}_{season}", im.crop((l, t, r, b)), INSEL_B, 86)
        orte = []
        for typ, u, vv, s in PLAETZE:                   # Unterkante des Gebaeudebilds = vordere Ecke seiner Grundflaeche
            x = MITTE + KACHEL * u; y = MITTE + KACHEL * ((vv + 0.707 * s) * 0.5 - 0.15 * 0.866)
            orte.append([typ, round((x - l) / w, 4), round((y - t) / hh, 4), round(1.414 * s * KACHEL / w, 4)])
        inseln.setdefault(key, {})[season] = (round(w / hh, 4), orte)

# Grosse Rathausbilder fuer Suche und Gegenueberstellung; Standbreite der kleinen Gebaeudebilder (Anteil ihrer Kante)
rathaus, breite = {}, {}
for n in range(1, 11):
    im = Image.open(sorted(glob.glob(f"{ROOT}/design/blender/buildings/town_hall_anime/menschen_town-hall_l{n:02d}_v*.png"))[-1]).convert("RGBA"); im = im.crop(rahmen(im))
    rathaus[n] = raus(f"rathaus_{n}", im, round(400 * min(1, 1.15 * im.width / im.height)), 86).size
for f in sorted(glob.glob(os.path.join(ROOT, "apps/mobile/src/assets/ui/bilder/*_*.webp"))):
    n = os.path.basename(f)[:-5]
    if not n.startswith(("wall_", "unit_", "kopf_", "town_hall_")):
        im = Image.open(f).convert("RGBA"); l, t, r, b = rahmen(im); breite[n] = round((r - l) / im.width, 3)

pfad = "../../assets/ui/szene/"
z = ["// Erzeugt von tools/build_ui_szenen.py, nicht von Hand aendern.", "import type { MapSeason } from '@village-wars/shared';", "",
     "export interface ScenePart { src: number; w: number; h: number }", "export const SCENE = {"]
z += [f"  {n}: {{ src: require('{pfad}{n}.webp') as number, w: {w}, h: {hh} }}," for n, (w, hh) in eintraege]
z += ["} as const satisfies Record<string, ScenePart>;", "", "/** Platz fuer ein Gebaeude: Kennung, Mitte unten (Anteil der Inselbreite und -hoehe), Breite (Anteil der Inselbreite). */",
      "export type IslandSlot = readonly [string, number, number, number];", "export interface Island { src: number; ratio: number; slots: readonly IslandSlot[] }",
      "export const ISLANDS: Record<MapSeason, readonly Island[]> = {"]
for season in ZEITEN.values():
    z.append(f"  {season}: [")
    for key in "abc":
        ratio, orte = inseln[key][season]
        z.append(f"    {{ src: require('{pfad}insel_{key}_{season}.webp') as number, ratio: {ratio}, slots: [" + ", ".join(f"['{o[0]}', {o[1]}, {o[2]}, {o[3]}]" for o in orte) + "] },")
    z.append("  ],")
z += ["};", "", "/** Rathaus je Stufe, Bildkante = Kante der Zeichnung. */", "export const TOWN_HALLS: readonly ScenePart[] = ["]
z += [f"  {{ src: require('{pfad}rathaus_{n}.webp') as number, w: {w}, h: {hh} }}," for n, (w, hh) in rathaus.items()]
z += ["];", "", "/** Breite der Zeichnung im quadratischen Gebaeudebild (Anteil der Kante), unten mittig. */", "export const PICTURE_WIDTH: Readonly<Record<string, number>> = {"]
typen = sorted({n.rsplit("_", 1)[0] for n in breite})
z += ["  " + " ".join(f"{t}_{n}: {breite[f'{t}_{n}']}," for n in range(1, 11)) for t in typen] + ["};"]
open(os.path.join(ROOT, "apps/mobile/src/components/battle/sceneSources.ts"), "w", encoding="utf-8", newline="\n").write("\n".join(z) + "\n")
print(len(eintraege) + 22, "Bilder,", sum(os.path.getsize(f) for f in glob.glob(DST + "/*.webp")) // 1024, "KB")
