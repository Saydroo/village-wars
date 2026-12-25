"""Boden der Dorf- und Kampfkarte im Anime-Look (ART_STYLE.md §4.6): eine Insel mit Klippe, Wald und Meer.

  blender -b --factory-startup --python boden_anime.py -- boden <teil> <out_dir> [jahreszeit]
      teil = deko | kueste:<k> (0-4) | karte        jahreszeit = sommer (Vorgabe) | fruehling | herbst | winter

deko    Einzelbilder (Baeume, Buesche, Felsen, Blumen ...), <out>/deko_<name>.png + deko.json (Fusspunkt)
kueste  Klippe mit Graskante, Steg und Boot in fuenf Ausschnitten, <out>/kueste_<k>.png
karte   Landkarte fuer den Shader (groundShader.ts): <out>/karte.png
          r = Abstand zur Graskante (0,5 = Kante, innen groesser, 1 Stufe = 0,25 px)
          g = Abstand zur Wasserlinie auf der Wasserflaeche (1 Stufe = 1 px)
          b = Wiesenflecken, gleichverteilt 0..1 (Schwellwert = Flaechenanteil)
Jede Jahreszeit hat eigene Einzelbilder und eine eigene Kueste (eigener out_dir); Insel, Landkarte und Standorte sind
immer dieselben. Danach: python boden_export.py <basis_dir> <tag>   (basis_dir/<jahreszeit>/...)

Koordinaten: 1 Blender-Einheit = 1 Kachel; Kartenfeld (gx, gy) = Blender (gy - 22, gx - 22).
"""
import json, math, os, random, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
JAHR = next((a for a in sys.argv if a in ("fruehling", "herbst", "winter")), "sommer")
sys.argv = [a for a in sys.argv if a != JAHR]        # das vierte Argument waere im Baukasten die Bildgroesse
from wirtschaft_teile import *
import town_hall_anime as T
import numpy as np

OUT_DIR = T.OUT
GRID = 44
PX = 45.2548                 # Weltpixel je Kachel in Bildebene (64 px Kachelbreite)
HK = 1.35                    # Klippenhoehe ueber Wasser (Kacheln)
# Bildausschnitte der Kueste: Mitte x, Mitte y, Hoehe (Weltpixel), je 920 breit; sie folgen der Raute
SCHNITTE = ((-1380, 1010, 900), (-460, 1330, 900), (460, 1330, 900), (1380, 1010, 900), (-1380, 330, 460))
KX0, KY0, KW, KH = -1840, -240, 3680, 2020      # Weltpixel-Ausschnitt der Landkarte
KQ = 4                       # Weltpixel je Kartenpunkt

BASE_PAL.update({
    "wiese_k":  ("#5E9F3E", (0.66, 0.76, 0.84), 0, False),
    "wiese_s":  ("#2C5A2C", None, 0, True),
    "klippe":   ("#BF9C78", (0.62, 0.54, 0.76), 0, False),
    "klippe_l": ("#DABF9A", (0.64, 0.56, 0.78), 0, False),
    "klippe_d": ("#9C7C62", (0.62, 0.54, 0.76), 0, False),
    "fels":     ("#A9A5A8", (0.60, 0.58, 0.82), 0, False),
    "fels_l":   ("#C9C6C6", (0.62, 0.60, 0.84), 0, False),
    "fels_d":   ("#8B8790", (0.60, 0.58, 0.82), 0, False),
    "gelb_d":   ("#4C8F3C", (0.62, 0.74, 0.82), 0, False),
    "gelb":     ("#7DBD49", (0.62, 0.74, 0.80), 0, False),
    "gelb_l":   ("#C0E26C", (0.68, 0.78, 0.76), 0, False),
    "kirsch_d": ("#CF6A90", (0.66, 0.56, 0.84), 0, False),
    "kirsch":   ("#F296B3", (0.70, 0.58, 0.84), 0, False),
    "kirsch_l": ("#FFD0DC", (0.78, 0.66, 0.88), 0, False),
    "nadel_d":  ("#23694F", (0.64, 0.76, 0.90), 0, False),
    "nadel":    ("#35895A", (0.62, 0.74, 0.86), 0, False),
    "nadel_l":  ("#63B46B", (0.64, 0.76, 0.80), 0, False),
    "pilz":     ("#E4534A", (0.66, 0.48, 0.70), 0, False),
    "sand":     ("#EBD6A2", (0.72, 0.62, 0.78), 0, False),
    "blau":     ("#6F9BF2", (0.60, 0.60, 0.90), 0, False),
    "gelbbl":   ("#FFD24A", (0.84, 0.64, 0.52), 0, False),
})
TOENE = {"laub": ("leaf_d", "leaf", "leaf_l"), "gelb": ("gelb_d", "gelb", "gelb_l"), "kirsch": ("kirsch_d", "kirsch", "kirsch_l")}

# ---------------------------------------------------------------- Jahreszeiten
_warm, _rosa, _kalt = (0.74, 0.58, 0.66), (0.80, 0.66, 0.86), (0.66, 0.76, 0.96)
FARBEN = {                   # Farben, die sich gegenueber dem Sommer aendern
    "sommer": {},
    "fruehling": {
        "leaf_d": ("#4C9F45", (0.64, 0.76, 0.80)), "leaf": ("#7CC853", (0.66, 0.78, 0.76)), "leaf_l": ("#C2EE82", (0.70, 0.82, 0.76)),
        "gelb_d": ("#5BA543", (0.64, 0.76, 0.80)), "gelb": ("#8ACD52", (0.66, 0.78, 0.76)), "gelb_l": ("#CDF08C", (0.72, 0.82, 0.76)),
        "ton2_d": ("#D79BBB", _rosa), "ton2": ("#F6DCE8", _rosa), "ton2_l": ("#FFFFFF", (0.84, 0.76, 0.92)),
        "nadel_d": ("#2B7A58", (0.64, 0.76, 0.90)), "nadel": ("#419C63", (0.62, 0.74, 0.86)), "nadel_l": ("#86CF77", (0.64, 0.76, 0.80)),
        "wiese_k": ("#72B844", (0.68, 0.78, 0.84)), "wiese_s": ("#356B2E", None),
    },
    "herbst": {
        "leaf_d": ("#B5502A", _warm), "leaf": ("#E07B30", _warm), "leaf_l": ("#FFB450", (0.80, 0.62, 0.60)),
        "gelb_d": ("#9A8A34", (0.70, 0.66, 0.66)), "gelb": ("#BBA440", (0.72, 0.66, 0.64)), "gelb_l": ("#E2CB63", (0.78, 0.70, 0.62)),
        "ton2_d": ("#C98A22", _warm), "ton2": ("#F0B93A", (0.78, 0.64, 0.58)), "ton2_l": ("#FFE27C", (0.84, 0.70, 0.58)),
        "kirsch_d": ("#97303A", (0.68, 0.50, 0.74)), "kirsch": ("#D2463C", (0.70, 0.50, 0.68)), "kirsch_l": ("#FF8660", (0.78, 0.56, 0.62)),
        "nadel_d": ("#2E6350", (0.64, 0.74, 0.90)), "nadel": ("#4A7F54", (0.64, 0.74, 0.84)), "nadel_l": ("#86A95F", (0.68, 0.76, 0.78)),
        "wiese_k": ("#A3913C", (0.72, 0.66, 0.70)), "wiese_s": ("#5A4A22", None), "halm": ("#A6993F", (0.70, 0.68, 0.66)),
    },
    "winter": {
        "leaf_d": ("#3D7A72", (0.66, 0.76, 0.94)), "leaf": ("#86B4B8", (0.68, 0.78, 0.96)), "leaf_l": ("#F6FBFF", _kalt),
        "gelb_d": ("#8FA592", _kalt), "gelb": ("#A9BCA0", _kalt), "gelb_l": ("#E3EED8", _kalt),
        "ton2_d": ("#A3B8DA", (0.74, 0.82, 0.96)), "ton2": ("#DCE8F8", (0.76, 0.84, 0.97)), "ton2_l": ("#FFFFFF", (0.80, 0.88, 0.98)),
        "nadel_d": ("#1F5F5E", (0.64, 0.76, 0.94)), "nadel": ("#2F7C6C", (0.62, 0.74, 0.92)), "nadel_l": ("#4E9A80", (0.64, 0.76, 0.90)),
        "wiese_k": ("#EDF5FF", (0.70, 0.80, 0.98)), "wiese_s": ("#4F6C9C", None), "halm": ("#8FAE9C", _kalt),
        "fels_l": ("#F4F9FF", _kalt), "klippe_l": ("#F1F7FF", _kalt), "klippe": ("#A89AA6", (0.62, 0.60, 0.86), ), "klippe_d": ("#877C90", (0.62, 0.58, 0.84)),
        "rinde": ("#7A5A50", (0.62, 0.58, 0.84)), "schnitt": ("#F4F9FF", _kalt), "kern": ("#DCE8F8", _kalt),
    },
}
BASE_PAL.update({"schnee": ("#F7FBFF", _kalt, 0, False), "kohle": ("#3B3B4C", (0.6, 0.6, 0.9), 0, False), "moehre": ("#F28A2E", (0.78, 0.56, 0.6), 0, False),
                 "kuerbis": ("#F08A2C", (0.76, 0.54, 0.62), 0, False), "kuerbis_l": ("#FFB04A", (0.8, 0.6, 0.6), 0, False), "eis": ("#8FD0EE", (0.62, 0.78, 0.96), 0, False), "lila": ("#A77BE0", (0.64, 0.56, 0.9), 0, False)})
for _k, (_h, _t) in FARBEN[JAHR].items():
    BASE_PAL[_k] = (_h, _t, 0, _t is None)
BASE_PAL.setdefault("halm", BASE_PAL["leaf"])
if JAHR != "sommer":
    TOENE["gelb"] = ("ton2_d", "ton2", "ton2_l")


# ---------------------------------------------------------------- Pflanzen und Kleinteile
def krone(name, c, R, ton, seed, n=24):
    """Laubballen: dunkler Kern, darauf Blattbueschel-Kugeln (oben hell)."""
    rnd = random.Random(seed); c = Vector(c)
    sphere(name + "_kern", c, R, ton[0], sz=0.9, seg=18, olw=OLW)
    for i in range(n):
        z = 1 - 1.35 * (i + 0.5) / n; a = i * 2.39996 + rnd.uniform(-0.25, 0.25); q = math.sqrt(max(0.0, 1 - z * z))
        d = Vector((q * math.cos(a), q * math.sin(a), z))
        hell = z * 0.75 + d.dot(CAMD) * 0.3 - d.dot(R_SCR) * 0.22 + rnd.uniform(-0.12, 0.12)
        sphere(f"{name}_{i}", c + Vector((d.x, d.y, d.z * 0.9)) * R, rnd.uniform(0.27, 0.36) * R,
               ton[2] if hell > 0.66 else (ton[1] if hell > 0.1 else ton[0]), sz=0.9, seg=12, olw=OLW_S, shadow=False)


def laub(name, s=1.0, ton="laub", seed=1, form=0):
    ton = TOENE[ton]
    lathe(name + "_stamm", (0, 0, 0), [(0.2 * s, 0), (0.12 * s, 0.16 * s), (0.1 * s, 0.9 * s)], "rinde", n=12, olw=OLW)
    for k in range(4):
        a = math.radians(30 + 90 * k)
        rod(f"{name}_wurzel{k}", (0, 0, 0.1 * s), (0.27 * s * math.cos(a), 0.27 * s * math.sin(a), 0.0), 0.05 * s, "rinde", n=8, olw=OLW_S)
    for i, sg in enumerate((-1, 1)):
        rod(f"{name}_ast{i}", (0, 0, 0.55 * s), R_SCR * 0.34 * sg * s + Vector((0, 0, 1.0 * s)), 0.055 * s, "rinde", n=8, olw=OLW_S)
    B = (((0, 0, 1.42, 0.5), (-0.42, 0.05, 1.12, 0.36), (0.43, 0.0, 1.08, 0.36), (0.02, 0.26, 1.0, 0.34)),
         ((-0.12, 0, 1.55, 0.44), (0.3, 0.02, 1.25, 0.42), (-0.36, 0.1, 1.08, 0.36), (0.02, 0.28, 0.98, 0.3)),
         ((0.0, 0, 1.2, 0.52), (-0.34, 0.12, 0.96, 0.32), (0.36, 0.1, 0.98, 0.32)))[form]
    for i, (du, dv, z, R) in enumerate(B):
        krone(f"{name}_b{i}", R_SCR * du * s + TO_CAM * dv * s + Vector((0, 0, z * s)), R * s, ton, seed * 10 + i)


def tannenbaum(name, s=1.0, lagen=4, seed=1):
    """Nadelbaum: gezackte Kegel, oben heller."""
    rnd = random.Random(seed)
    lathe(name + "_stamm", (0, 0, 0), [(0.13 * s, 0), (0.09 * s, 0.4 * s)], "rinde", n=10, olw=OLW)
    for k in range(lagen):
        q = k / (lagen - 1); r = (0.56 - 0.33 * q) * s; z = (0.24 + 1.12 * q * 0.86) * s; h = (0.62 - 0.08 * q) * s; n = 11 - k
        bm = bmesh.new(); u = []
        for i in range(2 * n):
            a = math.pi * i / n + 0.35 * k + rnd.uniform(-0.05, 0.05); spitz = i % 2 == 0
            rr = r * (1.0 if spitz else 0.74); zz = z - (0.07 * s if spitz else 0.0)
            u.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), zz)))
        o = [bm.verts.new((r * 0.42 * math.cos(math.pi * i / n + 0.35 * k), r * 0.42 * math.sin(math.pi * i / n + 0.35 * k), z + h * 0.5)) for i in range(2 * n)]
        sp = bm.verts.new((0, 0, z + h)); m_ = bm.verts.new((0, 0, z + 0.05 * s))
        for i in range(2 * n):
            j = (i + 1) % (2 * n)
            bm.faces.new((u[i], u[j], o[j], o[i])); bm.faces.new((o[i], o[j], sp)); bm.faces.new((u[j], u[i], m_))
        mk(f"{name}_{k}", bm, "nadel_l" if k == lagen - 1 else ("nadel" if k % 2 else "nadel_d"), smooth=True, sharp=30, olw=OLW)
        if JAHR == "winter":                              # Schneedecke: gleicher gezackter Kegel, kuerzer, liegt obenauf
            bm = bmesh.new(); sr = random.Random(seed * 31 + k); u = []; w = 2 * n
            for i in range(w):
                a = math.pi * i / n + 0.35 * k; q = sr.uniform(0.80, 0.90) if i % 2 == 0 else sr.uniform(0.60, 0.70); rr = r * q
                u.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z + 0.05 * s + (1 - q) * h * 0.5)))
            o = [bm.verts.new((r * 0.46 * math.cos(math.pi * i / n + 0.35 * k), r * 0.46 * math.sin(math.pi * i / n + 0.35 * k), z + h * 0.52)) for i in range(w)]
            sp = bm.verts.new((0, 0, z + h * 1.04))
            for i in range(w):
                j = (i + 1) % w; bm.faces.new((u[i], u[j], o[j], o[i])); bm.faces.new((o[i], o[j], sp))
            mk(f"{name}_schnee{k}", bm, "schnee", smooth=True, sharp=40, olw=OLW_S)


def bluete(name, p, r, m, mitte="gelbbl"):
    for j in range(5):
        t = 2 * math.pi * j / 5 + 0.3
        cam_prism(f"{name}_{j}", p, circle(r * 1.05 * math.cos(t), r * 1.05 * math.sin(t), r * 0.95, 9), 0.012, m, olw=OLW_S * 0.8, shadow=False)
    cam_prism(f"{name}_m", Vector(p) + CAMD * 0.014, circle(0, 0, r * 0.72, 9), 0.012, mitte, olw=0, shadow=False)


def halm(name, x, y, h, neig, m, b=0.05):
    """Ein breiter Grashalm in Bildebene."""
    p = Vector((x, y, 0.0))
    cam_prism(name, p, [(-b, 0), (b, 0), (b * 0.75 + neig * 0.45, h * 0.55), (neig, h), (-b * 0.75 + neig * 0.35, h * 0.5)], 0.012, m, olw=OLW_S * 0.8, shadow=False)


def grasbueschel(name, s=1.0, seed=0, c=(0, 0)):
    rnd = random.Random(seed); n = 5
    for i in sorted(range(n), key=lambda i: -abs(i - 2)):
        t = i - 2; q = R_SCR * 0.062 * t * s
        halm(f"{name}_{i}", c[0] + q.x, c[1] + q.y, (0.34 - 0.05 * abs(t) + rnd.uniform(-0.03, 0.03)) * s, 0.075 * t * s, ("gelb", "halm", "gelb_l", "halm", "gelb")[i], 0.05 * s)


def blumen(name, farbe_, seed, n=5, mitte="gelbbl"):
    rnd = random.Random(seed)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.4, 0.4); q = 0.0 if i == 0 else rnd.uniform(0.2, 0.33)
        x, y = q * math.cos(a), q * math.sin(a)
        for sg in (-1, 1):
            o = R_SCR * 0.05 * sg
            halm(f"{name}_h{i}{sg}", x + o.x, y + o.y, 0.13, 0.07 * sg, "halm" if sg > 0 else "gelb", 0.036)
        bluete(f"{name}_{i}", (x, y, rnd.uniform(0.14, 0.2)), 0.045, farbe_, mitte)


def fliegenpilz(name, c, s):
    lathe(name + "_stiel", c, [(0.075 * s, 0), (0.05 * s, 0.1 * s), (0.055 * s, 0.2 * s)], "white", n=10, olw=OLW_S)
    lathe(name + "_hut", (c[0], c[1], c[2] + 0.16 * s), [(0.17 * s, 0), (0.17 * s, 0.04 * s), (0.11 * s, 0.13 * s), (0, 0.17 * s)], "pilz", n=16, olw=OLW_S)
    for i, (du, dz) in enumerate(((-0.07, 0.10), (0.05, 0.13), (0.09, 0.05))):
        cam_prism(f"{name}_p{i}", Vector((c[0], c[1], c[2] + 0.16 * s)) + R_SCR * du * s + Vector((0, 0, dz * s)) + CAMD * 0.17 * s, circle(0, 0, 0.026 * s, 8), 0.01, "white", olw=0, shadow=False)


def stumpf(name, s=1.0):
    lathe(name, (0, 0, 0), [(0.3 * s, 0), (0.22 * s, 0.1 * s), (0.21 * s, 0.3 * s)], "rinde", n=14, olw=OLW)
    cyl(name + "_s", (0, 0, 0.3 * s), 0.19 * s, 0.014, "schnitt", n=16, olw=0, shadow=False)
    cyl(name + "_k", (0, 0, 0.314 * s), 0.1 * s, 0.01, "kern", n=14, olw=0, shadow=False)


def haube(name, c, r, h, m="schnee", olw=OLW_S, n=16):
    """Flache Kuppe mit ebener Unterseite (Schneehaufen, Schneehaube)."""
    lathe(name, c, [(r, 0), (r * 0.97, h * 0.3), (r * 0.78, h * 0.68), (r * 0.42, h * 0.93), (0, h)], m, n=n, olw=olw)


def kahl(name, s=1.0, seed=1, beeren=False):
    """Kahler Baum: kraeftige Astgabeln in Bildebene, Schnee auf den Aesten."""
    rnd = random.Random(seed)
    lathe(name + "_stamm", (0, 0, 0), [(0.17 * s, 0), (0.1 * s, 0.14 * s), (0.078 * s, 0.6 * s)], "rinde", n=12, olw=OLW)
    for k in range(4):
        a = math.radians(30 + 90 * k)
        rod(f"{name}_wurzel{k}", (0, 0, 0.09 * s), (0.24 * s * math.cos(a), 0.24 * s * math.sin(a), 0.0), 0.042 * s, "rinde", n=8, olw=OLW_S)
    def ast(nm, p, w, l, d, tiefe):
        q = p + (R_SCR * math.sin(w) + Vector((0, 0, math.cos(w))) + TO_CAM * rnd.uniform(-0.2, 0.2)) * l
        rod(nm, p, q, d, "rinde", n=8, olw=OLW_S)
        if abs(math.sin(w)) > 0.3:                        # Schnee bleibt nur auf schraegen Aesten liegen
            for i, t in enumerate((0.38, 0.72)):
                sphere(f"{nm}_schnee{i}", p.lerp(q, t) + Vector((0, 0, d * 0.95)), max(d * 1.25, 0.042 * s), "schnee", sz=0.6, sx=1.25, sy=1.25, seg=12, olw=OLW_S, shadow=False)
        if tiefe == 0:
            if beeren:
                for i in range(2):
                    sphere(f"{nm}_beere{i}", q + R_SCR * (0.05 * (2 * i - 1)) * s + Vector((0, 0, -0.035 * s * i)), 0.046 * s, "pilz", seg=10, olw=OLW_S * 0.8, shadow=False)
            else:
                sphere(nm + "_spitze", q, 0.055 * s, "schnee", sz=0.8, seg=12, olw=OLW_S, shadow=False)
            return
        for i, dw in enumerate((-0.44, 0.4)):
            ast(f"{nm}{i}", q, w + dw + rnd.uniform(-0.12, 0.12), l * rnd.uniform(0.66, 0.82), max(d * 0.66, 0.02 * s), tiefe - 1)
    for i, (w, z, l, t) in enumerate(((-0.85, 0.46, 0.4, 1), (0.8, 0.52, 0.4, 1), (-0.28, 0.58, 0.46, 2), (0.34, 0.57, 0.42, 2))):
        ast(f"{name}_a{i}", Vector((0, 0, z * s)), w, l * s, 0.056 * s, t)


def blatt(name, p, r, w, m):
    """Einzelnes Laubblatt in Bildebene."""
    c, si = math.cos(w), math.sin(w); F = ((0, -1.0), (0.55, -0.35), (0.5, 0.35), (0, 1.0), (-0.5, 0.35), (-0.55, -0.35))
    cam_prism(name, p, [((x * c - y * si) * r, (x * si + y * c) * r) for x, y in F], 0.012, m, olw=OLW_S * 0.7, shadow=False)


def laubhaufen(name, seed, toene, s=1.0):
    rnd = random.Random(seed); haube(name + "_h", (0, 0, 0), 0.3 * s, 0.17 * s, toene[0], n=14)
    for i in range(13):
        a = rnd.uniform(0, 2 * math.pi); q = rnd.uniform(0.05, 0.34) * s; z = max(0.03, 0.19 * s * (1 - (q / (0.34 * s)) ** 2))
        blatt(f"{name}_{i}", Vector((q * math.cos(a), q * math.sin(a), z)) + CAMD * (0.05 + 0.012 * i), rnd.uniform(0.07, 0.095) * s, rnd.uniform(0, math.pi), toene[1 + i % (len(toene) - 1)])


def kuerbis(name, c, s):
    c = Vector(c)
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        sphere(f"{name}_{i}", c + Vector((0.1 * s * math.cos(a), 0.1 * s * math.sin(a), 0.14 * s)), 0.145 * s, "kuerbis_l" if Vector((math.cos(a), math.sin(a), 0)).dot(CAMD) > 0.35 and i % 2 else "kuerbis", sz=0.92, seg=14, olw=OLW_S)
    rod(name + "_stiel", c + Vector((0, 0, 0.24 * s)), c + Vector((0.03 * s, 0.05 * s, 0.36 * s)), 0.032 * s, "nadel_d", n=8, olw=OLW_S)


def tulpen(name, seed, farben, n=5):
    rnd = random.Random(seed)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.4, 0.4); q = 0.0 if i == 0 else rnd.uniform(0.2, 0.32); x, y = q * math.cos(a), q * math.sin(a); h = rnd.uniform(0.2, 0.28)
        for sg in (-1, 1):
            halm(f"{name}_h{i}{sg}", x + R_SCR.x * 0.03 * sg, y + R_SCR.y * 0.03 * sg, 0.17, 0.085 * sg, "halm" if sg > 0 else "gelb", 0.036)
        rod(f"{name}_s{i}", (x, y, 0), (x, y, h), 0.018, "leaf_d", n=6, olw=OLW_S * 0.7)
        lathe(f"{name}_k{i}", (x, y, h - 0.01), [(0.02, 0), (0.07, 0.035), (0.078, 0.09), (0.05, 0.155), (0.0, 0.13)], farben[i % len(farben)], n=10, olw=OLW_S * 0.8)


def schneehaufen(name, seed):
    rnd = random.Random(seed); haube(name, (0, 0, 0), 0.3, 0.17)
    haube(name + "b", tuple(R_SCR * rnd.choice((-0.27, 0.27)) + TO_CAM * 0.06), 0.17, 0.1)


def eiszapfen(name, seed):
    """Kleine Eiskristalle, die aus dem Schnee ragen."""
    rnd = random.Random(seed); haube(name, (0, 0, 0), 0.24, 0.08)
    for i, (du, h) in enumerate(((-0.12, 0.2), (0.02, 0.32), (0.14, 0.17))):
        p = R_SCR * du + TO_CAM * rnd.uniform(-0.03, 0.05); lathe(f"{name}_{i}", (p.x, p.y, 0.03), [(0.05, 0), (0.062, h * 0.55), (0, h)], "ton2", n=6, olw=OLW_S)


def schneemann(name, s=1.0):
    lathe(name + "_u", (0, 0, 0), [(0.2 * s, 0), (0.29 * s, 0.1 * s), (0.31 * s, 0.24 * s), (0.25 * s, 0.4 * s), (0.12 * s, 0.5 * s), (0, 0.52 * s)], "schnee", n=20, olw=OLW)
    m = Vector((0, 0, 0.62 * s)); k = Vector((0, 0, 0.98 * s))
    sphere(name + "_m", m, 0.215 * s, "schnee", seg=18, olw=OLW); sphere(name + "_k", k, 0.18 * s, "schnee", seg=18, olw=OLW)
    for i, z in enumerate((0.52, 0.66)):
        cam_prism(f"{name}_knopf{i}", Vector((0, 0, z * s)) + CAMD * 0.225 * s, circle(0, 0, 0.03 * s, 8), 0.012, "kohle", olw=0, shadow=False)
    for sg in (-1, 1):
        cam_prism(f"{name}_auge{sg}", k + R_SCR * 0.068 * sg * s + Vector((0, 0, 0.02 * s)) + CAMD * 0.187 * s, circle(0, 0, 0.03 * s, 8), 0.012, "kohle", olw=0, shadow=False)
        a = m + R_SCR * 0.18 * sg * s + Vector((0, 0, 0.03 * s)); b = a + R_SCR * 0.27 * sg * s + Vector((0, 0, 0.16 * s))
        rod(f"{name}_arm{sg}", a, b, 0.024 * s, "rinde", n=6, olw=OLW_S); rod(f"{name}_finger{sg}", a.lerp(b, 0.7), a.lerp(b, 0.7) + R_SCR * 0.12 * sg * s, 0.018 * s, "rinde", n=6, olw=OLW_S)
    n0 = k + CAMD * 0.16 * s - Vector((0, 0, 0.045 * s)); rod(name + "_nase", n0, n0 + CAMD * 0.1 * s + R_SCR * 0.12 * s - Vector((0, 0, 0.03 * s)), 0.032 * s, "moehre", n=8, olw=OLW_S)
    torus(name + "_schal", (0, 0, 0.82 * s), 0.15 * s, 0.05 * s, "roof", rot=(0, 0, 0), n=22, k=8, olw=OLW_S)
    e = Vector((0, 0, 0.8 * s)) + CAMD * 0.2 * s - R_SCR * 0.08 * s; rod(name + "_schal2", e, e - Vector((0, 0, 0.2 * s)) - R_SCR * 0.03 * s, 0.045 * s, "roof", n=8, olw=OLW_S)
    cyl(name + "_krempe", (0, 0, 1.125 * s), 0.15 * s, 0.03 * s, "kohle", n=20, olw=OLW_S); cyl(name + "_hut", (0, 0, 1.15 * s), 0.1 * s, 0.18 * s, "kohle", n=18, olw=OLW_S)
    haube(name + "_hutschnee", (0, 0, 1.33 * s), 0.095 * s, 0.045 * s)


def flach(name, c, rx, ry, m, seed=1, z=0.02, n=11, olw=OLW_S, zack=0.12):
    """Unregelmaessige flache Platte am Boden (Pfuetze, Eisscholle); rx laengs der Bildwaagrechten."""
    rnd = random.Random(seed); bm = bmesh.new(); c = Vector(c); u = []; o = []
    for i in range(n):
        a = 2 * math.pi * i / n; q = 1 + rnd.uniform(-zack, zack); p = c + R_SCR * rx * q * math.cos(a) + TO_CAM * ry * q * math.sin(a)
        u.append(bm.verts.new(p)); o.append(bm.verts.new(p + Vector((0, 0, z))))
    bm.faces.new(o)
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((u[i], u[j], o[j], o[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mk(name, bm, m, smooth=False, olw=olw)


def eispfuetze(name, seed):
    flach(name, (0, 0, 0), 0.42, 0.34, "schnee", seed); flach(name + "e", (0, 0, 0.012), 0.34, 0.26, "eis", seed + 1, 0.014, olw=0)
    for i, (u, v, l) in enumerate(((-0.1, 0.04, 0.13), (0.06, -0.05, 0.09))):
        p = R_SCR * u + TO_CAM * v + Vector((0, 0, 0.034)); q = (R_SCR * 0.8 - TO_CAM * 0.6) * l
        rod(f"{name}_g{i}", p - q, p + q, 0.017, "schnee", n=6, olw=0, shadow=False)


def scholle(name, seed, s=1.0):
    """Eisscholle im Meer: blaue Kante, Schnee obenauf."""
    flach(name, (0, 0, 0), 0.62 * s, 0.5 * s, "eis", seed, 0.12 * s, n=8, olw=OLW, zack=0.2); flach(name + "s", (0, 0, 0.12 * s), 0.52 * s, 0.41 * s, "schnee", seed, 0.035 * s, n=8, olw=0, zack=0.2)


def lose(name, seed, toene, n=6, r=(0.055, 0.075), weit=0.42):
    """Einzelne Blaetter oder Bluetenblaetter auf der Wiese."""
    rnd = random.Random(seed)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.5, 0.5); q = weit * rnd.uniform(0.35, 1.0)
        blatt(f"{name}{i}", R_SCR * q * math.cos(a) + TO_CAM * q * math.sin(a) + Vector((0, 0, 0.05)), rnd.uniform(*r), rnd.uniform(0, math.pi), toene[i % len(toene)])


DEKO = {
    "baum_a": lambda: laub("b", 1.12, "laub", 1, 0), "baum_b": lambda: laub("b", 1.18, "gelb", 2, 1), "baum_c": lambda: laub("b", 0.95, "laub", 3, 2),
    "kirsche": lambda: laub("b", 1.08, "kirsch", 4, 1),
    "tanne_a": lambda: tannenbaum("t", 1.45, 4, 1), "tanne_b": lambda: tannenbaum("t", 1.15, 4, 2), "tanne_c": lambda: tannenbaum("t", 0.85, 3, 3),
    "busch_a": lambda: bush("b", (0, 0, 0), 2.1, 7), "busch_b": lambda: bush("b", (0, 0, 0), 1.7, 9, "white"), "busch_c": lambda: bush("b", (0, 0, 0), 1.7, 11, "flower"),
    "fels_a": lambda: fels("f", (0, 0, 0), 0.5, 0.62, 3), "fels_b": lambda: (fels("f", (0, 0, 0), 0.34, 0.34, 5), fels("g", R_SCR * 0.42 + TO_CAM * 0.12, 0.2, 0.18, 8)),
    "fels_c": lambda: (fels("f", (0, 0, 0), 0.44, 0.92, 12, oben=0.5), fels("g", R_SCR * -0.45 + TO_CAM * 0.2, 0.26, 0.3, 14), fels("h", R_SCR * 0.42 + TO_CAM * 0.22, 0.22, 0.2, 15)),
    "kiesel": lambda: (fels("f", (0, 0, 0), 0.13, 0.1, 21, olw=OLW_S), fels("g", R_SCR * 0.22 + TO_CAM * 0.06, 0.09, 0.07, 22, olw=OLW_S), fels("h", R_SCR * 0.02 + TO_CAM * 0.2, 0.07, 0.05, 23, olw=OLW_S)),
    "gras_a": lambda: grasbueschel("g", 1.0, 1), "gras_b": lambda: (grasbueschel("g", 0.8, 2, tuple((R_SCR * -0.14)[:2])), grasbueschel("h", 0.62, 3, tuple((R_SCR * 0.2 + TO_CAM * 0.1)[:2]))),
    "blumen_w": lambda: blumen("b", "white", 1), "blumen_r": lambda: blumen("b", "flower", 2), "blumen_b": lambda: blumen("b", "blau", 3), "blumen_g": lambda: blumen("b", "gelbbl", 4, mitte="gold"),
    "pilze": lambda: (fliegenpilz("p", (0, 0, 0), 1.15), fliegenpilz("q", tuple(R_SCR * 0.24 + TO_CAM * 0.06), 0.75)),
    "stumpf": lambda: (stumpf("s", 1.05), grasbueschel("g", 0.7, 5, tuple((R_SCR * 0.3 + TO_CAM * 0.12)[:2]))),
    "stamm": lambda: (stamm("s", R_SCR * -0.55 + Vector((0, 0, 0.17)), R_SCR * 0.4 + TO_CAM * 0.2 + Vector((0, 0, 0.17)), 0.17, enden=(-1, 1)), fliegenpilz("p", tuple(R_SCR * 0.05 + TO_CAM * 0.33), 0.6)),
}

if JAHR == "fruehling":
    DEKO.update({
        "blaetter": lambda: lose("l", 1, ("kirsch", "kirsch_l", "ton2"), 6, (0.045, 0.06)),
        "pilze": lambda: tulpen("t", 3, ("flower", "gelbbl", "kirsch")), "blumen_r": lambda: tulpen("t", 5, ("flower", "kirsch_l")), "blumen_g": lambda: tulpen("t", 7, ("gelbbl", "white")),
        "busch_a": lambda: bush("b", (0, 0, 0), 2.1, 7, "kirsch"),
        "stamm": lambda: (stamm("s", R_SCR * -0.55 + Vector((0, 0, 0.17)), R_SCR * 0.4 + TO_CAM * 0.2 + Vector((0, 0, 0.17)), 0.17, enden=(-1, 1)), grasbueschel("g", 0.7, 5, tuple((R_SCR * 0.05 + TO_CAM * 0.33)[:2]))),
    })
elif JAHR == "herbst":
    DEKO.update({
        "blumen_w": lambda: laubhaufen("l", 1, ("leaf_d", "leaf", "ton2", "leaf_l")), "blumen_r": lambda: laubhaufen("l", 2, ("kirsch_d", "kirsch", "leaf", "kirsch_l"), 0.9),
        "blumen_b": lambda: blumen("b", "lila", 3), "blumen_g": lambda: laubhaufen("l", 4, ("ton2_d", "ton2", "ton2_l", "leaf"), 0.85),
        "busch_b": lambda: bush("b", (0, 0, 0), 1.7, 9, "pilz"), "busch_c": lambda: bush("b", (0, 0, 0), 1.7, 11, "lila"),
        "blaetter": lambda: lose("l", 1, ("leaf", "ton2", "kirsch")), "blaetter_b": lambda: lose("l", 6, ("ton2", "leaf_l", "leaf_d"), 5),
        "kuerbisse": lambda: (kuerbis("k", R_SCR * -0.2, 1.25), kuerbis("l", R_SCR * 0.24 + TO_CAM * 0.14, 0.9), kuerbis("m", R_SCR * -0.02 + TO_CAM * 0.42, 0.65)),
    })
elif JAHR == "winter":
    def _mit_haube(fn, *hauben):
        return lambda: (fn(), *[haube(f"schneehaube{i}", *h) for i, h in enumerate(hauben)])
    DEKO.update({
        "baum_a": lambda: laub("b", 1.12, "gelb", 1, 0), "baum_b": lambda: kahl("b", 1.3, 2), "baum_c": lambda: laub("b", 0.95, "gelb", 3, 2), "kirsche": lambda: kahl("b", 1.15, 9, beeren=True),
        "busch_b": lambda: bush("b", (0, 0, 0), 1.7, 9, "pilz"), "busch_c": lambda: bush("b", (0, 0, 0), 1.7, 11, "pilz"),
        "blumen_w": lambda: schneehaufen("s", 1), "blumen_r": lambda: eiszapfen("e", 2), "blumen_b": lambda: eispfuetze("e", 5), "blumen_g": lambda: schneehaufen("s", 4),
        "pilze": lambda: bush("b", (0, 0, 0), 1.0, 5, "pilz"),
        "stumpf": lambda: (stumpf("s", 1.05), haube("h", (0, 0, 0.31), 0.24, 0.13)),
        "stamm": lambda: (stamm("s", R_SCR * -0.55 + Vector((0, 0, 0.17)), R_SCR * 0.4 + TO_CAM * 0.2 + Vector((0, 0, 0.17)), 0.17, enden=(-1, 1)),
                          [haube(f"h{i}", tuple(R_SCR * u + TO_CAM * (0.1 + 0.21 * u) + Vector((0, 0, 0.3))), 0.19, 0.1) for i, u in enumerate((-0.36, -0.06, 0.24))]),
        "schneemann": lambda: schneemann("m", 1.15), "scholle_a": lambda: scholle("s", 3), "scholle_b": lambda: scholle("s", 8, 0.7),
    })


def szene(ortho, res, tz, hoehe=3.0, res_y=None):
    T.ORTHO, T.RES, T.TZ = ortho, res, tz
    sc = setup_scene(); sc.eevee.taa_render_samples = 32
    if res_y:
        sc.render.resolution_y = res_y
    PAL.clear(); PAL.update(BASE_PAL); reset_registers(); FELSEN.clear(); CUR_H[0] = hoehe
    return sc


def deko():
    meta = {}
    for name, fn in DEKO.items():
        sc = szene(4.4, 1056, 1.05)                       # 240 px je Kachel, die Ausgabe wird halbiert
        fn(); add_outlines(); bpy.context.view_layer.update()
        sc.render.filepath = f"{OUT_DIR}/deko_{name}.png"; bpy.ops.render.render(write_still=True)
        meta[name] = [0.5, 0.5 + 1.05 * math.cos(math.radians(EL)) / 4.4]
        print("DEKO", name)
    json.dump(dict(px_je_kachel=240, fuss=meta), open(f"{OUT_DIR}/deko.json", "w"), indent=1)


# ---------------------------------------------------------------- Kuestenlinie (Kartenfeld-Koordinaten)
def wellen(seed, lagen, amp):
    rnd = random.Random(seed); w = [(k, rnd.uniform(0, 2 * math.pi), rnd.uniform(0.6, 1.0)) for k in lagen]
    s = sum(a for _, _, a in w)
    return lambda t: amp * sum(a * math.sin(2 * math.pi * k * t + p) for k, p, a in w) / s * 1.6


def rund_eck(x0, y0, x1, y1, r, step=0.25):
    """Rechteck mit runden Ecken, gleichmaessig abgetastet, im Uhrzeigersinn auf dem Bildschirm."""
    L = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for k in range(41):
            a = math.radians(a0 + 90 * k / 40); L.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return abtasten(L, step)


def abtasten(L, step):
    L = L + L[:1]; seg = [math.dist(a, b) for a, b in zip(L, L[1:])]; ges = sum(seg); n = round(ges / step); out = []; i = 0; weg = 0.0
    for k in range(n):
        z = ges * k / n
        while weg + seg[i] < z:
            weg += seg[i]; i += 1
        q = (z - weg) / seg[i]; out.append((L[i][0] + (L[i + 1][0] - L[i][0]) * q, L[i][1] + (L[i + 1][1] - L[i][1]) * q))
    return out


def normale(P, i):
    a, b = P[i - 1], P[(i + 1) % len(P)]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy)
    return dy / l, -dx / l                            # nach aussen (Umlauf x -> y)


def verbeult(P, seed, lagen, amp):
    w = wellen(seed, lagen, amp); N = [normale(P, i) for i in range(len(P))]
    return abtasten([(x + n[0] * w(i / len(P)), y + n[1] * w(i / len(P))) for i, ((x, y), n) in enumerate(zip(P, N))], 0.25)


def insel(cx, cy, r, seed):
    P = [(cx + r * math.cos(2 * math.pi * k / 60), cy + r * math.sin(2 * math.pi * k / 60)) for k in range(60)]
    return verbeult(P, seed, (2, 3, 5), r * 0.14)


PORTAL = (40.0, 52.3)        # Portalinsel: Mitte (gx, gy); das Tor selbst zeichnet die App (portal_anime.py)
HAUPT = verbeult(rund_eck(-4.2, -4.2, GRID + 2.9, GRID + 2.9, 6.5), 5, (5, 7, 11, 17, 23, 31), 0.62)
INSELN = [HAUPT, insel(GRID + 7.2, 11.0, 1.7, 3), insel(3.0, GRID + 7.6, 2.0, 8), insel(-8.6, 27.0, 1.6, 12), insel(*PORTAL, 2.55, 21)]
SEEFELSEN = [(GRID + 5.6, 30.5, 0.62, 0.95, 4), (GRID + 6.6, 31.6, 0.42, 0.5, 6), (19.5, GRID + 5.9, 0.55, 0.8, 9), (18.4, GRID + 6.4, 0.34, 0.4, 10),
             (GRID + 4.9, GRID - 4.0, 0.5, 0.7, 13), (34.2, GRID + 5.6, 0.45, 0.62, 17), (GRID + 5.4, 3.5, 0.5, 0.75, 19), (33.4, GRID + 6.7, 0.36, 0.42, 23)]
BRUECKE = 41.15               # gx der Steinbruecke zur Portalinsel
STEG = 27.0                  # gx des Stegs an der vorderen linken Kueste


def b3(p, z=0.0):
    return Vector((p[1] - GRID / 2, p[0] - GRID / 2, z))   # Bild-rechts ist +gx, im Baukasten +y


def klippe(P, k0, seed):
    """Felsblock-Reihe unter der Graskante, nur an den sichtbaren Seiten."""
    rnd = random.Random(seed); n = len(P); vorn = lambda i: sum(normale(P, i % n)) / math.sqrt(2)
    bm = bmesh.new(); bs = bmesh.new()
    def rand(bm, i, z, aus):
        p = P[i % n]; nx, ny = normale(P, i % n); return bm.verts.new(b3((p[0] + nx * aus, p[1] + ny * aus), z))
    zack = [rnd.uniform(0.5, 1.0) for _ in range(997)]
    def tief(q):                                       # Tiefe der Graskante: Bueschel aus spitzen Halmen
        u = q * 1.15; f = u % 1.0; return 0.13 + 0.07 * (0.5 + 0.5 * math.sin(q * 0.55)) + 0.17 * zack[int(u) % 997] * (1 - abs(2 * f - 1))
    M = 5                                              # Graskante: herabhaengende Bueschel, fein abgetastet
    def auf(i, m):
        a, b = P[i % n], P[(i + 1) % n]; t = m / M; na, nb = normale(P, i % n), normale(P, (i + 1) % n)
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (na[0] + (nb[0] - na[0]) * t, na[1] + (nb[1] - na[1]) * t)
    for i in range(n):
        if vorn(i) < -0.25:
            continue
        for m in range(M):
            for b, dz, aus in ((bm, 0.0, 0.05), (bs, 0.045, 0.03)):
                v = []
                for mm in (m, m + 1):
                    (x, y), nn = auf(i, mm); t = tief(i + mm / M)
                    v.append((b.verts.new(b3((x, y), 0.0)), b.verts.new(b3((x + nn[0] * aus, y + nn[1] * aus), -t - dz))))
                b.faces.new((v[0][1], v[1][1], v[1][0], v[0][0]))
    mk(f"k{k0}_gras", bm, "wiese_k", smooth=False, olw=0); mk(f"k{k0}_grasrand", bs, "wiese_s", smooth=False, olw=0, shadow=False)
    i = 0; j = 0
    while i < n:                                       # hintere, hohe Bloecke
        br = rnd.choice((2, 3, 3, 4)); p = P[i % n]
        if vorn(i) > -0.02:
            nx, ny = normale(P, i); r = br * 0.25 * 0.5 + 0.2
            fels(f"k{k0}_{j}", b3((p[0] - nx * (r * 0.55), p[1] - ny * (r * 0.55)), -HK - 0.2), r, HK + 0.16, seed * 1000 + j, oben=rnd.uniform(1.0, 1.25), ton="klippe", unten=rnd.uniform(1.0, 1.18))
        i += br; j += 1
    i = 1
    while i < n:                                       # davor kleinere Bloecke am Fuss
        if vorn(i) > 0.05 and rnd.random() < 0.72:
            p = P[i % n]; nx, ny = normale(P, i); r = rnd.uniform(0.2, 0.36); h = rnd.uniform(0.35, 0.95)
            fels(f"k{k0}_v{i}", b3((p[0] + nx * 0.2, p[1] + ny * 0.2), -HK - 0.15), r, h, seed * 2000 + i, oben=0.75, ton="klippe")
        i += rnd.choice((2, 3, 4, 5))
    # Wiese: ausgestanzt, die malt der Shader
    top = bmesh.new(); top.faces.new([top.verts.new(b3(p, 0.0)) for p in P])
    ob = mk(f"k{k0}_wiese", top, "wiese_k", smooth=False, olw=0, shadow=False); ob.data.materials[0] = T._holdout(False)


def steg():
    """Holztreppe an der Klippe, Steg und Ruderboot."""
    y = max(p[1] for p in HAUPT if abs(p[0] - STEG) < 0.4); o = b3((STEG, y)); zs = -HK + 0.42
    for i in range(6):
        t = i / 5; box(f"stufe{i}", o + Vector((0.12 + 0.62 * t, 0, -0.02 + (zs + 0.02) * t)), (0.2, 0.86, 0.07), "wood", olw=OLW_S)
    for sg in (-1, 1):
        rod(f"wange{sg}", o + Vector((0.0, 0.45 * sg, -0.05)), o + Vector((0.8, 0.45 * sg, zs - 0.03)), 0.045, "wood_d", olw=OLW_S)
    for i in range(11):
        box(f"diele{i}", o + Vector((0.98 + 0.25 * i, 0, zs)), (0.215, 1.02, 0.075), "wood", olw=OLW_S, rz=(-1) ** i * 0.6)
        if JAHR == "winter" and i % 4 != 2:
            box(f"dschnee{i}", o + Vector((0.98 + 0.25 * i, 0.06 * (-1) ** i, zs + 0.055)), (0.2, 0.8, 0.05), "schnee", olw=OLW_S * 0.7, shadow=False)
    for i in range(4):
        for sg in (-1, 1):
            p = o + Vector((0.95 + 0.83 * i, 0.5 * sg, 0)); rod(f"pfahl{i}{sg}", p + Vector((0, 0, -HK - 0.3)), p + Vector((0, 0, zs + (0.34 if i in (0, 3) else 0.12))), 0.07, "wood_d", n=10, olw=OLW_S)
    with placed(o + Vector((3.35, 0.0, zs + 0.03)), s=0.9):
        lantern("steglampe", (0, 0.3, 0), 0.8)
    c = o + Vector((2.2, 1.25, -HK - 0.02)); bm = bmesh.new(); ringe = []      # Boot: Rumpf aus vier Ringen
    for z, br, la, inn in ((0.0, 0.2, 0.62, 0), (0.3, 0.34, 0.86, 0), (0.3, 0.27, 0.77, 1), (0.1, 0.19, 0.6, 1)):
        R = []
        for k in range(20):
            a = 2 * math.pi * k / 20; q = math.cos(a); y = br * math.sin(a) * (1 - 0.28 * abs(q) ** 3)
            R.append(bm.verts.new(c + Vector((la * q, y, z + 0.13 * abs(q) ** 4 * (z > 0.2)))))
        ringe.append(R)
    for A, B in zip(ringe, ringe[1:]):
        for k in range(20):
            j = (k + 1) % 20; bm.faces.new((A[k], A[j], B[j], B[k]))
    bm.faces.new(ringe[-1]); bm.faces.new(ringe[0][::-1])
    mk("boot", bm, "wood", smooth=True, sharp=40, olw=OLW)
    if JAHR == "winter":
        haube("bootschnee", c + Vector((0.0, 0, 0.1)), 0.2, 0.12)
    for i, dx in enumerate((-0.3, 0.28)):
        box(f"bank{i}", c + Vector((dx, 0, 0.24)), (0.14, 0.56, 0.05), "wood_d", olw=OLW_S)
    rod("ruder", c + Vector((-0.6, 0.1, 0.36)), c + Vector((0.62, -0.08, 0.37)), 0.024, "schnitt", olw=OLW_S); box("blatt", c + Vector((0.72, -0.1, 0.38)), (0.24, 0.12, 0.03), "schnitt", olw=OLW_S)


def bruecke():
    """Steinbruecke vom Dorf zur Portalinsel, dahinter Trittsteine bis vor die Stufen des Tors."""
    a = max(p[1] for p in HAUPT if abs(p[0] - BRUECKE) < 0.5) - 0.35; e = min(p[1] for p in INSELN[4] if abs(p[0] - BRUECKE) < 0.5) + 0.35
    o = b3((BRUECKE, 0)); x0, x1 = a - GRID / 2, e - GRID / 2; y = o.y; b = 0.52; L = x1 - x0; mitte = (x0 + x1) / 2
    hoch = lambda t: 0.05 + 0.30 * math.sin(math.pi * t)                     # leicht gewoelbt
    r = min(0.92, L * 0.33); zb = -HK + 0.10; n = 14
    oben = [(x0 + L * i / n, hoch(i / n)) for i in range(n + 1)]
    pts = [(x0, -HK - 0.2)] + oben + [(x1, -HK - 0.2), (mitte + r, -HK - 0.2)] + arc(mitte, zb, r, 0, 180, 14) + [(mitte - r, -HK - 0.2)]
    fprism("br_koerper", 'y', y - b, pts[::-1], 2 * b, "fels", smooth=False, olw=OLW)
    arch_ring("br_bogen", 'y', y + b, mitte, zb, r - 0.01, r + 0.17, "fels_l", n=9, key="fels_l", d=0.05)
    for i in range(n):                                                      # Platten
        t = (i + 0.5) / n; box(f"br_pl{i}", (x0 + L * t, y, hoch(t) + 0.01), (L / n * 0.93, 2 * b - 0.10, 0.07), ("fels_l", "fels", "fels_l")[i % 3], rot=(0, -math.degrees(math.atan(0.30 * math.pi / L * math.cos(math.pi * t))), 0), olw=OLW_S * 0.9)
    for sg in (-1, 1):                                                      # Bruestung aus Bloecken, an den Enden Pfosten mit Laterne
        for i in range(7):
            t = (i + 0.5) / 7; box(f"br_br{sg}{i}", (x0 + L * t, y + sg * b, hoch(t) + 0.13), (L / 7 * 0.80, 0.15, 0.24), "fels_l" if i % 2 else "fels", bev=0.03, olw=OLW_S)
            if JAHR == "winter" and i % 3 != 1:
                box(f"br_sn{sg}{i}", (x0 + L * t, y + sg * b, hoch(t) + 0.27), (L / 7 * 0.72, 0.16, 0.06), "schnee", bev=0.02, olw=OLW_S * 0.7, shadow=False)
        for j, x in enumerate((x0 + 0.02, x1 - 0.02)):
            box(f"br_pf{sg}{j}", (x, y + sg * b, 0.22), (0.24, 0.24, 0.5), "fels_l", bev=0.04, olw=OLW_S)
            lathe(f"br_ph{sg}{j}", (x, y + sg * b, 0.46), [(0.18, 0), (0.18, 0.05), (0, 0.2)], "schnee" if JAHR == "winter" else "fels", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S)
    rnd = random.Random(8); m = b3(PORTAL)                                   # Trittsteine: vom Brueckenende aussen herum zur Treppe
    for i, (dx, dy) in enumerate(((1.42, -1.36), (1.72, -0.92), (1.92, -0.42), (1.98, 0.12), (1.86, 0.62), (1.60, 1.06))):
        lathe(f"tritt{i}", m + Vector((dy, dx, 0.0)), [(0.2 * rnd.uniform(0.85, 1.1), 0), (0.17, 0.05)], "fels_l" if i % 2 else "fels", n=7, a0=rnd.uniform(0, 3), smooth=False, olw=OLW_S * 0.9, shadow=False)


def kueste(k):
    mx, my, hoch = SCHNITTE[k]; B = 920; res = 2.0        # 2 px je Weltpixel (doppelt gerendert); die laengere Bildseite bestimmt den Massstab der Kamera
    sc = szene(max(B, hoch) / PX, round(B * res * 2), 0.0, hoehe=14.0, res_y=round(hoch * res * 2))
    sc.eevee.taa_render_samples = 16                       # wird halbiert, bleibt glatt
    for i, P in enumerate(INSELN):
        klippe(P, i, 40 + i)
    for i, (x, y, r, h, s) in enumerate(SEEFELSEN):
        fels(f"see{i}", b3((x, y), -HK - 0.1), r, h + 0.1, s, oben=0.6, ton="klippe")
    steg()
    bruecke()
    bm = bmesh.new()                                      # Wasserflaeche: ausgestanzt, malt der Shader
    bm.faces.new([bm.verts.new(b3((x, y), -HK)) for x, y in ((-60, -60), (110, -60), (110, 110), (-60, 110))])
    w = mk("wasser", bm, "wiese_k", smooth=False, olw=0, shadow=False); w.data.materials[0] = T._holdout(False)
    add_outlines()
    cam = sc.camera; cam.location = cam.location + R_SCR * (mx / PX) - UP * ((my - 704) / PX)
    sc.render.filepath = f"{OUT_DIR}/kueste_{k}.png"; bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)
    json.dump(dict(x0=mx - B / 2, y0=my - hoch / 2, px=res * 2), open(f"{OUT_DIR}/kueste_{k}.json", "w"))
    print("KUESTE", k)


# ---------------------------------------------------------------- Landkarte fuer den Shader
def bild(P, z=0.0):
    """Kartenfeld -> Weltpixel (wie gridToScreen)."""
    A = np.asarray(P, float); return np.stack([(A[:, 0] - A[:, 1]) * 32, (A[:, 0] + A[:, 1]) * 16 - z * PX * math.cos(math.radians(EL))], 1)


def abstand(X, Y, Q, innen=True):
    """Abstand der Punkte zum Polygon Q; innen negativ."""
    A, B = Q, np.roll(Q, -1, 0); out = np.empty(X.size); x, y = X.ravel(), Y.ravel()
    for s in range(0, x.size, 20000):
        px, py = x[s:s + 20000, None], y[s:s + 20000, None]; dx, dy = B[:, 0] - A[:, 0], B[:, 1] - A[:, 1]
        t = np.clip(((px - A[:, 0]) * dx + (py - A[:, 1]) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
        d = np.sqrt(((px - A[:, 0] - t * dx) ** 2 + (py - A[:, 1] - t * dy) ** 2).min(1))
        kreuz = ((A[:, 1] > py) != (B[:, 1] > py)) & (px < (dx * (py - A[:, 1]) / np.where(dy == 0, 1e-9, dy) + A[:, 0]))
        out[s:s + 20000] = np.where(kreuz.sum(1) % 2 == 1, -d, d)
    return out.reshape(X.shape)


def rauschen(w, h, groesse, seed):
    """Weiches Zufallsfeld (nahtlos), Fleckengroesse in Weltpixeln auf der Bodenebene (Bild-y zaehlt doppelt)."""
    rng = np.random.default_rng(seed); f = np.fft.rfft2(rng.standard_normal((h, w)))
    ky = np.fft.fftfreq(h)[:, None] / (KQ * 2); kx = np.fft.rfftfreq(w)[None] / KQ
    f *= np.exp(-(kx ** 2 + ky ** 2) * (groesse * 1.6) ** 2); n = np.fft.irfft2(f, (h, w)); return (n - n.mean()) / n.std()


def karte():
    w, h = KW // KQ, KH // KQ
    X, Y = np.meshgrid(KX0 + (np.arange(w) + 0.5) * KQ, KY0 + (np.arange(h) + 0.5) * KQ)
    land = np.full(X.shape, 1e9); see = np.full(X.shape, 1e9)
    for P in INSELN:
        Q = bild(P[::2]); land = np.minimum(land, abstand(X, Y, Q))
        for k in range(5):
            S = bild(P[::2], -HK * k / 4); see = np.minimum(see, abstand(X, Y * 2, S * [1, 2]))
    for x, y, r, *_ in SEEFELSEN:
        K = [(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
        see = np.minimum(see, abstand(X, Y * 2, bild(K, -HK) * [1, 2]))
    n = rauschen(w, h, 150, 11) + 0.55 * rauschen(w, h, 62, 12)
    rang = np.empty(n.size); rang[np.argsort(n, axis=None)] = np.arange(n.size) / (n.size - 1)
    rgb = np.stack([np.clip(0.5 - land / 64, 0, 1), np.clip(see / 255, 0, 1), rang.reshape(n.shape)], 2)
    px = np.ones((h, w, 4), np.float32); px[..., :3] = rgb[::-1]
    im = bpy.data.images.new("karte", w, h, alpha=False, float_buffer=False); im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(px.ravel()); im.file_format = "PNG"; im.filepath_raw = f"{OUT_DIR}/karte.png"; im.save()
    json.dump(dict(x0=KX0, y0=KY0, q=KQ, w=w, h=h, hk=HK, grid=GRID, kuesten=[[list(p) for p in P] for P in INSELN], seefelsen=[list(s) for s in SEEFELSEN], steg=STEG, portal=list(PORTAL), bruecke=BRUECKE), open(f"{OUT_DIR}/karte.json", "w"))
    print("KARTE", w, h)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True); teil = ARGV[1]
    if teil == "deko":
        deko()
    elif teil == "karte":
        karte()
    else:
        kueste(int(teil.split(":")[1]))
