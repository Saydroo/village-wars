# -*- coding: utf-8 -*-
"""Baut Referenz-Blatt und Vergleichsbild einer neuen Einheit aus ihren Sheet-Renders.

Aufruf: python tools/testskripte/referenzblatt.py <einheit> <Anzeigename> <render-ordner> <ortho> <vorige einheit> [gesicht=titel ..]
  <render-ordner>  sheet_front/threequarter/side/back.png und die Gesichts-Bilder
  <ortho>          ortho_scale der Sheet-Ansichten (steht als "ORTHO sheet" im Render-Protokoll)
  <vorige einheit> deren Vergleichsbild wird nach rechts um die neue Einheit erweitert
Vergleichsbild: gleicher Massstab fuer alle (geeicht an den Stiefeln des Milizionaers), Umriss-Test, 80-px-Test auf Gras.
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
P = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); U = os.path.join(P, "design", "blender", "units")
einheit, name, ordner, ortho, vorige = sys.argv[1:6]; gesichter = [a.split("=", 1) for a in sys.argv[6:]]; ortho = float(ortho)
F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 28); ziel = os.path.join(U, einheit); os.makedirs(ziel, exist_ok=True)
lies = lambda n: Image.open(os.path.join(ordner, n + ".png")).convert("RGBA")
A = {n: lies("sheet_" + n) for n in ("front", "threequarter", "side", "back")}


def ziel_name(art):
    v = 1
    while os.path.exists(os.path.join(ziel, f"menschen_{einheit}_{art}_v{v:02d}.png")):
        v += 1                                      # gezeigte Fassungen nie ueberschreiben
    return os.path.join(ziel, f"menschen_{einheit}_{art}_v{v:02d}.png")


# --- Blatt: vier Ansichten im selben Ausschnitt, dazu die Gesichter
R = A["front"].width; bb = [im.getbbox() for im in A.values()]; y0 = max(0, min(b[1] for b in bb) - 12); y1 = min(R, max(b[3] for b in bb) + 12); h = y1 - y0
kacheln = [(t, A[n].crop((0, y0, R, y1))) for n, t in (("front", "Front"), ("threequarter", "3/4"), ("side", "Seite"), ("back", "Rücken"))]
kacheln += [(t, lies(g).resize((h, h), Image.LANCZOS)) for g, t in gesichter]
o = Image.new("RGB", (24 + sum(k.width + 24 for _, k in kacheln), h + 68), (255, 255, 255)); d = ImageDraw.Draw(o); x = 24
for t, k in kacheln:
    o.paste(k, (x, 44), k); d.text((x + k.width / 2, 24), t, font=F, fill=(17, 17, 17), anchor="mm"); x += k.width + 24
z = ziel_name("ref-sheet"); o.save(z); print(os.path.basename(z), o.size)

# --- Vergleich: Reihen des vorigen Bildes finden (Gras-Oberkante), rechts anbauen
alt = Image.open(os.path.join(U, vorige, f"menschen_{vorige}_vergleich_v01.png")).convert("RGB"); W0, H0 = alt.size; gras = alt.getpixel((3, H0 - 3))
yg = next(y for y in range(H0 - 1, 0, -1) if alt.getpixel((3, y)) != gras) + 1
ee = yg - 960; hoch = (ee + 825) / 1.8 if ee > 0 else 440; E, E2 = max(0, round(hoch) - 440), max(0, round(hoch * 0.8) - 385)      # Kopfraum der beiden oberen Reihen
xs = [x for x in range(330, 520) for y in range(503 + E, 515 + E) if sum(alt.getpixel((x, y))) < 700]; bw = max(xs) - min(xs) + 1
k = (768 / 3.5192) * (bw / 202) / (R / ortho)
f = {n: A[n].crop(A[n].getbbox()) for n in ("threequarter", "back")}; H = max(i.height for i in f.values()) * k
N = max(0, round(H) - 440 - E); N2 = max(0, round(H * 0.8) - 385 - E2); NW = round(sum(i.width for i in f.values()) * k + 180)
o = Image.new("RGB", (W0 + NW, H0 + N + N2), (255, 255, 255)); d = ImageDraw.Draw(o); m = 530 + E
o.paste(alt.crop((0, 0, W0, m)), (0, N)); o.paste(alt.crop((0, m, W0, H0)), (0, m + N + N2)); d.rectangle((W0, yg + N + N2, W0 + NW, H0 + N + N2), fill=gras)
d.text((W0 + NW / 2, 28), name, font=F, fill=(17, 17, 17), anchor="mm"); x = W0 + 60


def setz(im, mitte, boden):
    o.paste(im, (round(mitte - im.width / 2), round(boden - im.height)), im)


for i in f.values():
    g = lambda q: i.resize((max(1, round(i.width * q)), max(1, round(i.height * q))), Image.LANCZOS)
    mitte = x + i.width * k / 2; x += i.width * k + 60; setz(g(k), mitte, 517 + E + N)
    s = g(k * 0.8); u = Image.new("RGBA", s.size, (20, 20, 20, 255)); u.putalpha(s.getchannel("A")); setz(u, mitte, 928 + E + E2 + N + N2)
    c = g(k * 0.25); setz(c, mitte, 1093 + E + E2 + N + N2); setz(c.resize((c.width * 2, c.height * 2), Image.NEAREST), mitte, 1363 + E + E2 + N + N2)
z = ziel_name("vergleich"); o.save(z); print(os.path.basename(z), o.size, f"Massstab {k:.3f}, Hoehe {H:.0f} px")
