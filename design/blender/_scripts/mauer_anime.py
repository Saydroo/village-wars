"""Menschen-Mauer im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python mauer_anime.py -- <teile> <stufen> <out_dir> [res] [tag]
  z. B.  ... -- run_n,tower_nw 1,2,3 C:/tmp/mauer 816 v01

Jede Mauerkachel zeichnet ihren Pfosten und nur die Wandstuecke zu den beiden HINTEREN Nachbarn (n = y-1, w = x-1).
Der vordere Nachbar schliesst mit seinem eigenen Wandstueck an -> keine Naht mitten in der Wand. Teile:
  run_n, run_w            Pfosten in gerader Mauer (Wand nach hinten rechts/links im Bild)
  lamp_n, lamp_w          dasselbe mit Licht/Schmuck (jede vierte Kachel)
  tower, tower_n/_w/_nw   Eckturm fuer Ecken, Enden, Abzweige und Einzelstuecke
Welches Teil wohin gehoert, entscheidet wallPiece() in packages/shared/src/game/wallConnect.ts.
Nur die Ecktuerme haben bewegte Ebenen; Laufstuecke sind ein einziges Bild (64 Mauern bleiben billig).
Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
"""
import math, os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector
import town_hall_anime as T
from town_hall_anime import *
import gebaeude_anime as G
from gebaeude_anime import *

T.ORTHO, T.TZ = 3.4, 1.1          # kleine Leinwand, gleiche Pixeldichte wie die Gebaeude (Export: MAUER-Werte)
R = 0.2                           # halbe Pfostenbreite
A, E = -1 + R - 0.01, -R + 0.01   # Wandstueck von Pfosten zu Pfosten
M_ = (A + E) / 2
W = E - A
D = 0.13                          # halbe Wanddicke


def hoehe(L):
    return 0.50 + 0.025 * (L - 1)


# ---------------------------------------------------------------- Bausteine
def quer(name, face, d0, d1, z0, z1, m, u0=A, u1=E, **kw):
    """Balken entlang der Mauer: d = Abstand von der Mauermitte (vorn +), z = Hoehe."""
    kw.setdefault("olw", OLW_S)
    return box(name, fp(face, (d0 + d1) / 2, (u0 + u1) / 2, (z0 + z1) / 2), fs(face, u1 - u0, z1 - z0, d1 - d0), m, **kw)


def wand(face, H, m, fuss="stone_d", kappe="stone", kh=0.07, fh=0.12):
    quer("wand" + face, face, -D, D, 0, H, wallmat(m, TOWER_PAT), olw=OLW)
    if fuss:
        quer("wfuss" + face, face, -D - 0.035, D + 0.035, 0, fh, fuss, bev=0.02)
    if kappe:
        quer("wkappe" + face, face, -D - 0.035, D + 0.035, H - 0.01, H - 0.01 + kh, kappe, bev=0.02)


def sattel(face, H, m="roof", h=0.17, d=D + 0.07):
    """Kleines Ziegeldach laengs auf der Mauer."""
    O = Vector(fp(face, 0, A, H))
    U, Nn = (Vector((1, 0, 0)), Vector((0, 1, 0))) if face == 'x' else (Vector((0, 1, 0)), Vector((1, 0, 0)))
    ln = math.hypot(d, h)

    def uv(f, p):
        q = p.y if face == 'x' else p.x
        return (q, (H + h - p.z) / h * ln)
    prism("sattel" + face, O, U, (0, 0, 1), Nn, [(-d, 0), (d, 0), (0, h)], W, m + ":ziegel", uv=uv, olw=OLW_S * 1.3)
    a, b = O + Vector((0, 0, h)), O + Nn * W + Vector((0, 0, h))
    rod("first" + face, a, b, 0.032, "roof_l", n=8, olw=OLW_S, shadow=False)


def zinnen(face, H, m, n=2, h=0.13):
    for k in range(n):
        u = A + W * (k + 0.5) / n
        quer(f"zinne{face}{k}", face, -D, D, H, H + h, m, u0=u - 0.095, u1=u + 0.095, bev=0.02)


def pfosten(H, m, r=R, fuss="stone_d", kappe=None):
    box("pfosten", (0, 0, H / 2), (2 * r, 2 * r, H), wallmat(m, TOWER_PAT), bev=0.025)
    if fuss:
        box("pfuss", (0, 0, 0.07), (2 * r + 0.08, 2 * r + 0.08, 0.14), fuss, bev=0.025, olw=OLW_S)
    if kappe:
        box("pkappe", (0, 0, H + 0.025), (2 * r + 0.08, 2 * r + 0.08, 0.08), kappe, bev=0.025, olw=OLW_S)
    return H + 0.065 if kappe else H


def pyramide(name, z, r, h, m, n=4):
    return lathe(name, (0, 0, z), [(r * math.sqrt(2) if n == 4 else r, 0), (0, h)], m, n=n, a0=math.pi / 4, smooth=False, olw=OLW_S * 1.2)


def flamme(c, s=1.0, bowl="iron"):
    """Feuerschale als festes Bild (kein eigenes Ebenenbild); das Flackern macht der Lichtschein."""
    lathe("schale", c, [(0.05 * s, 0), (0.17 * s, 0.09 * s), (0.2 * s, 0.17 * s), (0.17 * s, 0.17 * s)], bowl, n=12, olw=OLW_S)
    p = Vector(c) + Vector((0, 0, 0.15 * s))
    for i, (du, k) in enumerate(((0, 1.0), (-0.09, 0.62), (0.09, 0.7))):
        lathe(f"fl{i}", p + R_SCR * du * s, [(0.075 * s * k, 0), (0.115 * s * k, 0.1 * s * k), (0.06 * s * k, 0.27 * s * k), (0, 0.44 * s * k)],
              "flamme", n=12, olw=OLW_S * 0.7, shadow=False)
    lathe("flkern", p + TO_CAM * 0.11 * s, [(0.03 * s, 0.0), (0.06 * s, 0.08 * s), (0, 0.24 * s)], "flamme_l", n=10, olw=0, shadow=False)
    GLOWS.append(dict(at=p + Vector((0, 0, 0.14 * s)), r=0.42 * s, color="#FFB347"))


def licht(z, glass="glass", metal="iron", s=1.0):
    """Laterne auf dem Pfosten."""
    box("lsockel", (0, 0, z + 0.02), (0.2 * s, 0.2 * s, 0.05), metal, olw=OLW_S)
    box("lglas", (0, 0, z + 0.13 * s), (0.17 * s, 0.17 * s, 0.19 * s), glass, olw=OLW_S, shadow=False)
    for sx, sy in ((1, 1), (1, -1), (-1, 1)):
        box(f"lsteg{sx}{sy}", (sx * 0.085 * s, sy * 0.085 * s, z + 0.13 * s), (0.028, 0.028, 0.2 * s), metal, olw=0, shadow=False)
    pyramide("ldach", z + 0.225 * s, 0.135 * s, 0.13 * s, metal)
    GLOWS.append(dict(at=Vector((0, 0, z + 0.13 * s)), r=0.3 * s, color=PAL[glass][0]))


def wappen(face, u, z, w, h, m="flag", trim="gold"):
    """Kleines festes Banner auf der Wand."""
    fprism("wp" + face, face, D, [(u - w / 2, z), (u + w / 2, z), (u + w / 2, z - h), (u, z - h - w * 0.4), (u - w / 2, z - h)], 0.03, m, olw=OLW_S * 0.8, shadow=False)
    fprism("wps" + face, face, D + 0.03, [(u + a, z - h * 0.5 + b) for a, b in star_pts(w * 0.36, w * 0.15, 4, 90)], 0.015, trim, olw=0, shadow=False)


# ---------------------------------------------------------------- Stufen: wand(face, H) / run(H) / lamp(H) / tower(H)
# 1 Holz: Palisade
def w1(f, H):
    for k in range(4):
        u = A + W * (k + 0.5) / 4
        lathe(f"pfahl{f}{k}", fp(f, 0, u, 0), [(0.079, 0), (0.079, H + 0.03 * (k % 2)), (0, H + 0.14 + 0.03 * (k % 2))], ("wood", "wood_d")[k % 2], n=10)
    for z in (H * 0.34, H * 0.78):
        quer(f"querholz{f}{z:.2f}", f, 0.06, 0.115, z - 0.035, z + 0.035, "wood", bev=0.01)


def r1(H):
    lathe("stamm", (0, 0, 0), [(0.165, 0), (0.155, H + 0.12), (0.0, H + 0.32)], "wood", n=14)
    cyl("seil", (0, 0, H * 0.62), 0.175, 0.1, "sack", n=16, olw=OLW_S)


def l1(H):
    lathe("stamm", (0, 0, 0), [(0.165, 0), (0.155, H + 0.14)], "wood_d", n=14)
    cyl("seil", (0, 0, H * 0.5), 0.175, 0.1, "sack", n=16, olw=OLW_S)
    licht(H + 0.14, s=1.15)


def t1(H):
    box("huette", (0, 0, (H + 0.16) / 2), (0.46, 0.46, H + 0.16), "wood:planken", bev=0.02)
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        rod(f"eck{sx}{sy}", (sx * 0.23, sy * 0.23, 0), (sx * 0.23, sy * 0.23, H + 0.6), 0.055, "wood_d", n=8, olw=OLW_S * 1.2)
    box("boden", (0, 0, H + 0.18), (0.6, 0.6, 0.07), "wood_d", bev=0.015, olw=OLW_S * 1.2)
    for f in ('x', 'y'):
        box("brust" + f, fp(f, 0.25, 0, H + 0.32), fs(f, 0.5, 0.06, 0.05), "wood", olw=OLW_S)
    box("lampe", (0, 0, H + 0.36), (0.15, 0.15, 0.18), "glass", olw=OLW_S, shadow=False)
    GLOWS.append(dict(at=Vector((0, 0, H + 0.36)), r=0.4, color="#FFD36E"))
    cone_roof("dach", (0, 0, H + 0.58), 0.5, 0.36, "roof", rows=2, n=4, a0=math.pi / 4, tip="wood_d")
    flag("fahne", (0, 0, H + 0.9), 0.34, L=0.34, H=0.2)


# 2 Stein: Quadermauer mit blauem Ziegelfirst
def w2(f, H):
    wand(f, H - 0.06, "stone", kappe=None)
    quer("sims" + f, f, -D - 0.05, D + 0.05, H - 0.08, H - 0.02, "stone_d")
    sattel(f, H - 0.02)


def r2(H):
    z = pfosten(H + 0.1, "stone", kappe="stone_d")
    sphere("kugel", (0, 0, z + 0.075), 0.1, "stone", seg=14, olw=OLW_S)


def l2(H):
    licht(pfosten(H + 0.1, "stone", kappe="stone_d"), s=1.15)


def t2(H):
    rd_tower("turm", (0, 0), 0.27, 0, H + 0.5, "stone", roof="roof", roof_h=0.52, over=0.09, rows=2, tip="gold", n=22)
    cyl("tfuss", (0, 0, 0), 0.32, 0.14, "stone_d", n=22, olw=OLW_S)
    cyl("tband", (0, 0, H + 0.1), 0.295, 0.06, "stone_d", n=22, olw=OLW_S)
    for f in ('x', 'y'):
        window(f, 0.255, 0.0, H + 0.3, 0.13, 0.2, frame="stone_d", arch=True, cross=False, name="tf" + f)
    flag("fahne", (0, 0, H + 1.0), 0.36, L=0.36, H=0.21)


# 3 Metall: Stahlband mit Nieten, Stahlspitzen
def w3(f, H):
    wand(f, H, "stone", kappe="steel", fuss="stone_d")
    quer("stahlband" + f, f, D, D + 0.03, H * 0.42, H * 0.68, "steel")
    for k in range(4):
        u = A + W * (k + 0.5) / 4
        sphere(f"niet{f}{k}", fp(f, D + 0.035, u, H * 0.55), 0.026, "iron", seg=8, olw=0, shadow=False)
        lathe(f"dorn{f}{k}", fp(f, 0, u, H + 0.05), [(0.05, 0), (0, 0.17)], "steel", n=8, olw=OLW_S * 0.9)


def r3(H):
    z = pfosten(H + 0.08, "stone", kappe="steel")
    lathe("helm", (0, 0, z), [(0.17, 0), (0.15, 0.06), (0.075, 0.13), (0.02, 0.23), (0, 0.32)], "steel", n=16, olw=OLW_S)


def l3(H):
    flamme((0, 0, pfosten(H + 0.08, "stone", kappe="steel") - 0.01), 0.82)


def t3(H):
    rd_tower("turm", (0, 0), 0.27, 0, H + 0.46, "stone", roof="roof", roof_h=0.46, over=0.1, rows=2, band="steel", tip="steel", n=22)
    for z in (0.02, H + 0.02):
        cyl(f"tring{z:.2f}", (0, 0, z), 0.30, 0.1, "steel", n=22, olw=OLW_S)
        for k in range(10):
            t = 2 * math.pi * k / 10 + 0.3
            sphere(f"tniet{z:.2f}{k}", (0.305 * math.cos(t), 0.305 * math.sin(t), z + 0.05), 0.024, "iron", seg=8, olw=0, shadow=False)
    for f in ('x', 'y'):
        window(f, 0.255, 0.0, H + 0.28, 0.12, 0.18, frame="steel", arch=True, cross=False, name="tf" + f)
    lathe("spitze", (0, 0, H + 0.84), [(0.07, 0), (0.05, 0.12), (0, 0.4)], "steel", n=12, olw=OLW_S)
    twinkle((0, 0, H + 1.1), 0.12)


# 4 Magie: Runenband und schwebende Kristalle
def w4(f, H):
    wand(f, H, "stone", kappe="gold", kh=0.06)
    quer("runenband" + f, f, D, D + 0.02, H * 0.52, H * 0.60, "glass_m", olw=0, shadow=False)
    p = [(0.075 * a, 0.12 * b) for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0))]
    fprism("rune" + f, f, D + 0.01, [(M_ + a, H * 0.56 + b) for a, b in p], 0.03, "crystal", olw=OLW_S * 0.8, shadow=False)


def r4_(H):
    z = pfosten(H + 0.08, "stone", kappe="gold")
    crystal("k", (0, 0, z + 0.06), 0.09, 0.08, 0.2, shadow=False)


def l4(H):
    z = pfosten(H + 0.08, "stone", kappe="gold")
    for k in range(4):
        t = math.pi * k / 2
        rod(f"kralle{k}", (0.13 * math.cos(t), 0.13 * math.sin(t), z - 0.02), (0.1 * math.cos(t), 0.1 * math.sin(t), z + 0.14), 0.026, "gold", n=8, olw=OLW_S * 0.8)
    crystal("k", (0, 0, z + 0.16), 0.13, 0.14, 0.34, shadow=False)
    GLOWS.append(dict(at=Vector((0, 0, z + 0.24)), r=0.42, color="#8DEBFF"))


def t4(H):
    cyl("turm", (0, 0, 0), 0.27, H + 0.36, wallmat("stone", TOWER_PAT), r2=0.24, n=22)
    cyl("tfuss", (0, 0, 0), 0.32, 0.14, "stone_d", n=22, olw=OLW_S)
    cyl("tkranz", (0, 0, H + 0.32), 0.32, 0.09, "gold", n=22, olw=OLW_S)
    for k in range(3):
        crystal(f"einl{k}", Vector((0, 0, 0.26 + 0.2 * k)) + TO_CAM * 0.262, 0.045, 0.07, 0.07, shadow=False)
    for k in range(4):
        t = math.pi * k / 2 + math.pi / 4
        rod(f"kralle{k}", (0.24 * math.cos(t), 0.24 * math.sin(t), H + 0.38), (0.15 * math.cos(t), 0.15 * math.sin(t), H + 0.6), 0.036, "gold", n=8, olw=OLW_S)
    p = Vector((0, 0, H + 0.74))
    with fx_layer("kristall", "front_cut", move=(0, -3), period=3.6, phase=0.0):
        crystal("kristall", p, 0.19, 0.24, 0.44, fx=True, shadow=False)
    with fx_layer("ring", "front_cut", move=(0, -2), period=3.0, phase=0.3):
        torus("ring", p + Vector((0, 0, 0.08)), 0.34, 0.026, "glass_m", rot=(14, -12, 0), n=40, k=8, olw=OLW_S, fx=True, shadow=False)
    GLOWS.append(dict(at=p + Vector((0, 0, 0.1)), r=0.6, color="#8DEBFF"))
    twinkle(p + Vector((0, 0, 0.36)), 0.15, "#E8FCFF")


# 5 Legendaer: weiss-goldene Prunkmauer mit Wappenbannern
def pal5():
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)


def w5(f, H):
    wand(f, H, "stone", kappe="gold", fuss="gold", fh=0.09)
    zinnen(f, H + 0.05, "stone")
    wappen(f, M_, H - 0.05, 0.26, 0.24)


def r5(H):
    z = pfosten(H + 0.12, "stone", fuss="gold", kappe="gold")
    pyramide("dach", z, 0.2, 0.16, "roof")
    sphere("kugel", (0, 0, z + 0.19), 0.055, "gold", seg=12, olw=OLW_S)


def l5(H):
    licht(pfosten(H + 0.12, "stone", fuss="gold", kappe="gold"), metal="roof", s=1.25)


def t5(H):
    box("turm", (0, 0, (H + 0.42) / 2), (0.5, 0.5, H + 0.42), wallmat("stone", TOWER_PAT), bev=0.025)
    box("tfuss", (0, 0, 0.07), (0.6, 0.6, 0.14), "gold", bev=0.02, olw=OLW_S)
    for q in ((0.25, 0.25), (0.25, -0.25), (-0.25, 0.25)):
        box(f"tecke{q}", (*q, (H + 0.42) / 2 + 0.06), (0.07, 0.07, H + 0.3), "gold", olw=OLW_S)
    box("tkranz", (0, 0, H + 0.42), (0.62, 0.62, 0.09), "gold", bev=0.02, olw=OLW_S)
    for f in ('x', 'y'):
        window(f, 0.25, 0.0, H + 0.14, 0.15, 0.24, frame="gold", arch=True, cross=False, name="tf" + f)
    crown("krone", (0, 0, H + 0.46), 0.24)


# 6 Himmel: Marmor, blauer First, Wolken
def pal6():
    PAL["stone"] = ("#F4F2F8", (0.70, 0.70, 0.94), 0, False); PAL["stone_d"] = ("#C9CDE6", (0.70, 0.72, 0.94), 0, False)


def w6(f, H):
    wand(f, H - 0.04, "marble", kappe="gold", fuss="stone_d", kh=0.05)
    sattel(f, H, h=0.15, d=D + 0.05)
    for sg in (-0.14, 0.14):
        q = [(M_ + sg - 0.075, 0.18), (M_ + sg + 0.075, 0.18)] + arc(M_ + sg, H * 0.58, 0.075, 0, 180, 8)
        fprism(f"nische{f}{sg}", f, D, q, 0.012, "roof_l", olw=OLW_S * 0.8, shadow=False)


def r6(H):
    cyl("saeule", (0, 0, 0), 0.19, H + 0.12, "marble", r2=0.165, n=20)
    cyl("sfuss", (0, 0, 0), 0.23, 0.12, "gold", n=20, olw=OLW_S); cyl("skapitell", (0, 0, H + 0.1), 0.215, 0.08, "gold", n=20, olw=OLW_S)
    sphere("kugel", (0, 0, H + 0.27), 0.105, "roof_l", seg=14, olw=OLW_S); twinkle((0, 0, H + 0.33), 0.09)


def l6(H):
    cyl("saeule", (0, 0, 0), 0.19, H + 0.12, "marble", r2=0.165, n=20)
    cyl("sfuss", (0, 0, 0), 0.23, 0.12, "gold", n=20, olw=OLW_S); cyl("skapitell", (0, 0, H + 0.1), 0.215, 0.08, "gold", n=20, olw=OLW_S)
    cloud("wolke", (0, 0, H + 0.24), 0.27, seed=5, puffs=5, flat=0.3)
    sphere("stern", (0, 0, H + 0.5), 0.075, "glass_m", seg=12, olw=OLW_S, shadow=False)
    GLOWS.append(dict(at=Vector((0, 0, H + 0.5)), r=0.32, color="#8DEBFF"))


def t6(H):
    rd_tower("turm", (0, 0), 0.26, 0, H + 0.52, "marble", roof="roof", roof_h=0.54, over=0.1, rows=2, band="gold", tip="gold", n=24)
    cyl("tfuss", (0, 0, 0), 0.32, 0.12, "gold", n=24, olw=OLW_S); cyl("tband", (0, 0, H + 0.08), 0.29, 0.07, "gold", n=24, olw=OLW_S)
    for f in ('x', 'y'):
        window(f, 0.245, 0.0, H + 0.32, 0.12, 0.2, frame="gold", glass="glass_m", arch=True, cross=False, name="tf" + f)
    for i, (du, dz) in enumerate(((-0.3, H + 0.1), (0.32, H + 0.24))):
        with fx_layer(f"zug{i}", "front", move=(4 if i else -4, 0), period=7.0 + i, phase=0.3 * i):
            cloud(f"zug{i}", Vector((0, 0, dz)) + R_SCR * du + TO_CAM * 0.4, 0.23, seed=41 + i, puffs=5)


# 7 Sturm: Schiefer mit Leuchtschlitzen und Blitzspulen
def w7(f, H):
    wand(f, H, "stone", kappe="steel", kh=0.05)
    zinnen(f, H + 0.04, "stone_d")
    for sg in (-0.15, 0.15):
        quer(f"schlitz{f}{sg}", f, D, D + 0.015, H * 0.36, H * 0.76, "glass_m", u0=M_ + sg - 0.03, u1=M_ + sg + 0.03, olw=OLW_S * 0.8, shadow=False)


def r7(H):
    z = pfosten(H + 0.12, "stone", kappe="steel")
    pyramide("dach", z, 0.19, 0.2, "roof")


def spule(z, h, r):
    cyl("mast", (0, 0, z), r * 0.42, h, "iron", n=12, olw=OLW_S)
    for k in range(2):
        torus(f"sring{k}", (0, 0, z + h * (0.38 + 0.32 * k)), r * (1.0 - 0.18 * k), 0.034, "steel", n=24, k=8, olw=OLW_S * 0.8, shadow=False)
    p = Vector((0, 0, z + h + r * 0.5))
    sphere("skugel", p, r * 0.8, "glass_m", seg=16, olw=OLW_S, shadow=False)
    return p


def l7(H):
    p = spule(pfosten(H + 0.1, "stone", kappe="steel"), 0.24, 0.12)
    GLOWS.append(dict(at=p, r=0.36, color="#8DEBFF"))


def t7(H):
    box("turm", (0, 0, (H + 0.36) / 2), (0.5, 0.5, H + 0.36), wallmat("stone", TOWER_PAT), bev=0.025)
    box("tfuss", (0, 0, 0.07), (0.6, 0.6, 0.14), "stone_d", bev=0.02, olw=OLW_S)
    for q in ((0.25, 0.25), (0.25, -0.25), (-0.25, 0.25)):
        box(f"tecke{q}", (*q, (H + 0.36) / 2 + 0.06), (0.07, 0.07, H + 0.24), "steel", olw=OLW_S)
    for f in ('x', 'y'):
        window(f, 0.25, 0.0, H + 0.06, 0.12, 0.28, frame="steel", glass="glass_m", arch=True, cross=False, name="tf" + f)
    crenels_rect("tzinne", (0, 0), 0.6, 0.6, H + 0.36, "stone", mer=0.15, gap=0.1, h=0.14, d=0.12)
    lathe("sfuss", (0, 0, H + 0.36), [(0.2, 0), (0.12, 0.12)], "iron", n=16, olw=OLW_S)
    cyl("kern", (0, 0, H + 0.46), 0.075, 0.56, "roof", n=14, olw=OLW_S)
    for k in range(3):
        torus(f"tring{k}", (0, 0, H + 0.58 + 0.15 * k), 0.2 - 0.035 * k, 0.04, "steel", n=28, k=8, olw=OLW_S, shadow=False)
    p = Vector((0, 0, H + 1.12)); sphere("tkugel", p, 0.13, "glass_m", seg=18, olw=OLW_S, shadow=False)
    ARCS.append(dict(at=p, r=0.34, color="#C9F6FF")); GLOWS.append(dict(at=p, r=0.5, color="#8DEBFF"))


# 8 Sonne: Sandstein mit goldener Sonne
def w8(f, H):
    wand(f, H, "stone", kappe="gold", fuss="stone_d")
    z = H * 0.55
    fprism("strahl" + f, f, D, [(M_ + a, z + b) for a, b in star_pts(0.215, 0.15, 12, 90)], 0.02, "sun", olw=OLW_S * 0.8, shadow=False)
    fprism("ring" + f, f, D + 0.02, circle(M_, z, 0.13, 24), 0.012, "gold", olw=OLW_S * 0.6, shadow=False)
    fprism("scheibe" + f, f, D + 0.032, circle(M_, z, 0.095, 24), 0.012, "sun_l", olw=0, shadow=False)


def zwiebel(z, r, h, m):
    onion("zw", (0, 0, z), r, h, m=m, tip=False)
    cyl("zdorn", (0, 0, z + h * 0.92), 0.022, h * 0.26, "gold", n=8, olw=OLW_S)


def r8(H):
    zwiebel(pfosten(H + 0.1, "stone", kappe="gold"), 0.155, 0.32, "roof")


def l8(H):
    flamme((0, 0, pfosten(H + 0.1, "stone", kappe="gold") - 0.01), 0.86, bowl="gold")


def t8(H):
    lathe("turm", (0, 0, 0), [(0.29, 0), (0.27, H + 0.44)], wallmat("stone", TOWER_PAT), n=8, a0=math.pi / 8, smooth=False)
    lathe("tfuss", (0, 0, 0), [(0.34, 0), (0.32, 0.14)], "stone_d", n=8, a0=math.pi / 8, smooth=False, olw=OLW_S)
    for z in (H - 0.02, H + 0.4):
        cyl(f"tband{z:.2f}", (0, 0, z), 0.31, 0.08, "gold", n=24, olw=OLW_S)
    for f in ('x', 'y'):
        window(f, 0.25, 0.0, H + 0.22, 0.13, 0.22, frame="gold", arch=True, cross=False, name="tf" + f)
    sun_disc("sonne", Vector((0, 0, H + 0.86)) - TO_CAM * 0.45, 0.3, spin=8.0)
    onion_k("kuppel", (0, 0, H + 0.48), 0.27, 0.56, m="roof")
    GLOWS.append(dict(at=Vector((0, 0, H + 0.86)), r=0.6, color="#FFC04A"))


# 9 Kosmos: Sternenband, Planeten und Mond
def w9(f, H):
    wand(f, H, "stone", kappe="gold", fuss="stone_d", kh=0.06)
    quer("nacht" + f, f, D, D + 0.02, H * 0.32, H * 0.82, "dome", u0=A + 0.05, u1=E - 0.05, olw=OLW_S * 0.8, shadow=False)
    for k, (u, z, q) in enumerate(((-0.16, 0.62, 0.07), (0.02, 0.48, 0.05), (0.17, 0.64, 0.06))):
        fprism(f"stern{f}{k}", f, D + 0.02, [(M_ + u + a, H * z + b) for a, b in star_pts(q, q * 0.38, 4, 90)], 0.012, "gold_l", olw=0, shadow=False)


def r9(H):
    z = pfosten(H + 0.08, "stone", kappe="gold")
    lathe("becher", (0, 0, z), [(0.06, 0), (0.12, 0.08)], "gold", n=14, olw=OLW_S)
    sphere("planet", (0, 0, z + 0.16), 0.115, "planet", seg=16, olw=OLW_S)


def l9(H):
    z = pfosten(H + 0.08, "stone", kappe="gold")
    cyl("mstab", (0, 0, z), 0.024, 0.12, "gold", n=8, olw=OLW_S)
    crescent("mond", (0, 0, z + 0.27), 0.17)
    GLOWS.append(dict(at=Vector((0, 0, z + 0.27)), r=0.36, color="#FFE9A6"))


def t9(H):
    cyl("turm", (0, 0, 0), 0.28, H + 0.4, wallmat("stone", TOWER_PAT), r2=0.26, n=24)
    cyl("tfuss", (0, 0, 0), 0.33, 0.14, "stone_d", n=24, olw=OLW_S); cyl("tkranz", (0, 0, H + 0.38), 0.33, 0.08, "gold", n=24, olw=OLW_S)
    for f in ('x', 'y'):
        window(f, 0.255, 0.0, H + 0.16, 0.13, 0.24, frame="gold", glass="glass_m", arch=True, cross=False, name="tf" + f)
    kb = (0, 0, H + 0.45); dome("kuppel", kb, 0.29, 0.34, "dome")
    dome_stars("kst", kb, 0.29, 0.34, ((0, 24, 0.075), (44, 34, 0.055), (-42, 30, 0.055)))
    cyl("tstab", (0, 0, H + 0.76), 0.024, 0.2, "gold", n=8, olw=OLW_S)
    p = Vector((0, 0, H + 1.14))
    with fx_layer("planet", "front", move=(0, -3), period=4.6, phase=0.0):
        sphere("tplanet", p, 0.14, "planet", seg=18, olw=OLW_S * 1.3, fx=True); torus("tpring", p, 0.25, 0.024, "gold", rot=(20, -14, 0), olw=OLW_S, fx=True, shadow=False)
    ORBITS.append(dict(c=p, u=R_SCR * 0.4, v=TO_CAM * 0.32 + Vector((0, 0, 0.12)), n=2, period=6.5, r=0.07, color="#BFE3FF", kind="star"))


# 10 Goettlich: Marmor, Gold und Eiskristall
def pal10():
    pal6(); PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)


def w10(f, H):
    wand(f, H, "marble", kappe="gold", fuss="gold", fh=0.09)
    p = ((0, 1), (1, 0), (0, -1), (-1, 0))
    fprism("feld" + f, f, D, [(M_ + a * 0.25, H * 0.54 + b * 0.19) for a, b in p], 0.015, "roof", olw=OLW_S * 0.9, shadow=False)
    fprism("stein" + f, f, D + 0.015, [(M_ + a * 0.12, H * 0.54 + b * 0.13) for a, b in p], 0.03, "crystal", olw=OLW_S * 0.8, shadow=False)
    for k in range(3):
        crystal(f"kk{f}{k}", fp(f, 0, A + W * (k + 0.5) / 3, H + 0.08), 0.05, 0.05, (0.13, 0.2, 0.13)[k], shadow=False)


def r10(H):
    z = pfosten(H + 0.12, "marble", fuss="gold", kappe="gold")
    crystal("k", (0, 0, z + 0.06), 0.11, 0.08, 0.28, shadow=False)


def l10(H):
    z = pfosten(H + 0.12, "marble", fuss="gold", kappe="gold")
    crystal_crown("kk", (0, 0, z - 0.02), k=0.42, main=0.8)


def t10(H):
    cyl("turm", (0, 0, 0), 0.27, H + 0.5, "marble", r2=0.25, n=24)
    cyl("tfuss", (0, 0, 0), 0.33, 0.12, "gold", n=24, olw=OLW_S); cyl("tband", (0, 0, H + 0.06), 0.29, 0.07, "gold", n=24, olw=OLW_S)
    for f in ('x', 'y'):
        window(f, 0.245, 0.0, H + 0.3, 0.13, 0.22, frame="gold", glass="glass_m", arch=True, cross=False, name="tf" + f)
    cyl("tkranz", (0, 0, H + 0.48), 0.32, 0.08, "gold", n=24, olw=OLW_S)
    cone_roof("dach", (0, 0, H + 0.54), 0.36, 0.38, "roof", rows=2, n=22)
    crystal("tk", (0, 0, H + 0.94), 0.12, 0.1, 0.32, shadow=False); twinkle((0, 0, H + 1.2), 0.16, "#E8FCFF")
    for side in (-1, 1):
        p = Vector((0, 0, H + 0.42)) + R_SCR * (side * 0.22) - TO_CAM * 0.4
        with fx_layer(f"fluegel{side}", "back", swing=-7.0 * side, period=3.2, phase=0.0, pivot=p):
            wing(f"fluegel{side}", p, side, span=0.62, n=6, m="wing", edge="gold")
    for part in ("back", "front"):
        with fx_layer(f"schein_{part}", part, move=(0, -2), period=4.0, phase=0.0):
            torus(f"heiligenschein_{part}", (0, 0, H + 1.38), 0.22, 0.028, "gold", rot=(18, -12, 0), n=36, k=8, olw=OLW_S, shadow=False, fx=True, part=part)
    GLOWS.append(dict(at=Vector((0, 0, H + 1.0)), r=0.5, color="#BFF4FF"))


STUFEN = {1: (w1, r1, l1, t1, None), 2: (w2, r2, l2, t2, None), 3: (w3, r3, l3, t3, None), 4: (w4, r4_, l4, t4, None), 5: (w5, r5, l5, t5, pal5),
          6: (w6, r6, l6, t6, pal6), 7: (w7, r7, l7, t7, sturm_pal), 8: (w8, r8, l8, t8, sonne_pal), 9: (w9, r9, l9, t9, kosmos_pal), 10: (w10, r10, l10, t10, pal10)}
TEILE = ("run_n", "run_w", "lamp_n", "lamp_w", "tower", "tower_n", "tower_w", "tower_nw")


def teil(L, art, seiten):
    wd, run_, lamp, tower, pal = STUFEN[L]
    H = hoehe(L)
    if pal:
        pal()
    for s in seiten:
        wd('y' if s == "n" else 'x', H)      # Spielraster: gx = Blender-Y, gy = Blender-X (n = im Bild nach hinten rechts)
    dict(run=run_, lamp=lamp, tower=tower)[art](H)
    if art != "tower":                              # Laufstuecke: ein Bild, nur der Lichtschein lebt
        T.must(not FX, f"L{L} {art}: Laufstuecke duerfen keine Ebenen haben")
        TWINKLES.clear()


if __name__ == "__main__":
    T.HALF = 1.0
    T.HMAX = {L: 2.35 for L in range(1, 11)}
    auto = T.add_auto_layers
    for t_ in ARGV[0].split(","):
        T.must(t_ in TEILE, f"unbekanntes Teil {t_}")
        art_, _, seiten_ = t_.partition("_")
        T.add_auto_layers = auto if art_ == "tower" else (lambda: None)
        T.run("wall-" + t_.replace("_", "-"), {L: (lambda L=L: teil(L, art_, seiten_)) for L in STUFEN}, [int(x) for x in ARGV[1].split(",")])
