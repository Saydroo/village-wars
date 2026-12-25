"""Menschen-Kanone im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python kanone_anime.py -- cannon <stufen> <out_dir> [res] [tag] [nur_ebene]

Bausteine, Kamera, Massstab und Farben kommen aus town_hall_anime.py / gebaeude_anime.py.
Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
Jede Stufe hat eine eigene Waffe auf eigenem Unterbau (2 x 2 Kacheln); das Rohr zielt nach +X (im Bild links unten).
Die Waffe dreht sich im Spiel (Block `with waffe(...)`, 24 Richtungen): im Schwenkbereich steht nichts Festes,
check_drehung() bricht sonst ab.
"""
import math, os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector
import town_hall_anime as T
from town_hall_anime import *
import gebaeude_anime as G
from gebaeude_anime import *


# ---------------------------------------------------------------- Waffen-Bausteine
class gezielt(placed):
    """Teile im Block entlang +Z bauen (Rohrachse, -X = oben); danach nach +X gedreht und um pitch Grad gehoben."""

    def __init__(self, c, rz=0.0, pitch=13.0, s=1.0):
        super().__init__(c, rz, s)
        self.M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ \
            Matrix.Rotation(math.radians(90 - pitch), 4, 'Y') @ Matrix.Scale(s, 4)


def rohr(name, L, r, m, band="iron", bell=None, rings=(-0.24, 0.02, 0.26), bore="dark", flare=1.32, knob=None, rw=0.06):
    """Kanonenrohr: Verschluss mit Knauf, konischer Lauf, Ringe, ausgestellte Muendung mit Bohrung."""
    prof = [(0.0, -0.40), (0.75, -0.385), (1.16, -0.32), (1.2, -0.2), (1.1, 0.0), (0.96, 0.46)]
    lathe(name, (0, 0, 0), [(r * a, L * z) for a, z in prof], m, n=28)
    lathe(name + "_muendung", (0, 0, L * 0.46), [(r * 0.96, 0), (r * flare, 0.05), (r * flare, 0.15), (r * flare * 0.9, 0.18)], bell or m, n=28)
    cyl(name + "_seele", (0, 0, L * 0.46 + 0.172), r * flare * 0.66, 0.014, bore, n=24, olw=0, shadow=False)
    for i, t in enumerate(rings):
        k = next(a0 + (a1 - a0) * (t - z0) / (z1 - z0) for (a0, z0), (a1, z1) in zip(prof, prof[1:]) if z0 <= t <= z1)
        cyl(f"{name}_ring{i}", (0, 0, L * t - rw / 2), r * k + 0.024, rw, band, n=28, olw=OLW_S, shadow=False)
    cyl(name + "_hals", (0, 0, -L * 0.45), r * 0.22, L * 0.08, knob or band, n=12, olw=OLW_S)
    sphere(name + "_knauf", (0, 0, -L * 0.47), r * 0.36, knob or band, seg=14, olw=OLW_S)
    twinkle((-r * 1.05, 0, L * 0.2), 0.14)


def rad(name, c, R, m="wood", reif="iron", hub="iron", spokes=8, w=0.045):
    """Speichenrad, Achse entlang Y (die Seite +Y sieht man)."""
    c = Vector(c)
    torus(name + "_reif", c, R, w * 0.72, reif, rot=(90, 0, 0), n=32, k=8, olw=OLW_S)
    torus(name + "_felge", c, R - w * 1.05, w, m, rot=(90, 0, 0), n=32, k=8, olw=OLW_S * 0.7, shadow=False)
    for k in range(spokes // 2):
        a = math.pi * k / (spokes // 2) + 0.2
        d = Vector((math.cos(a), 0, math.sin(a))) * (R - w)
        rod(f"{name}_sp{k}", c - d, c + d, w * 0.6, m, n=8, olw=OLW_S * 0.8, shadow=False)
    rod(name + "_nabe", c - Vector((0, w * 1.4, 0)), c + Vector((0, w * 2.0, 0)), R * 0.24, hub, n=14, olw=OLW_S, shadow=False)


def lafette(name, c, rz=0.0, s=1.0, m="wood", metal="iron", hub="iron", R=0.29, y=0.17, vorn=0.16, hinten=None, reif="iron"):
    """Raederlafette mit zwei gestuften Wangen; Rohrlager bei (0, 0, 0.5) * s. Gibt den Lagerpunkt zurueck."""
    with placed(c, rz, s):
        prof = [(-0.66, 0.10), (-0.66, 0.22), (-0.44, 0.22), (-0.44, 0.34), (-0.2, 0.34), (-0.2, 0.46), (-0.08, 0.52), (0.12, 0.52),
                (0.3, 0.34), (0.34, 0.12)]
        for sg in (-1, 1):
            prism(f"{name}_wange{sg}", (0, sg * y - 0.045, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), prof, 0.09, m, olw=OLW_S * 1.2, smooth=False)
            box(f"{name}_beschlag{sg}", (0.03, sg * (y + 0.05), 0.42), (0.1, 0.02, 0.2), metal, olw=OLW_S * 0.7, shadow=False)
            for k, (px, pz) in enumerate(((-0.55, 0.16), (-0.32, 0.27), (0.22, 0.24))):
                sphere(f"{name}_niet{sg}{k}", (px, sg * (y + 0.05), pz), 0.028, metal, seg=8, olw=None, shadow=False)
        box(name + "_riegel", (-0.5, 0, 0.17), (0.1, 2 * y, 0.1), m, olw=OLW_S)
        box(name + "_keil", (-0.26, 0, 0.36), (0.26, 2 * y - 0.1, 0.07), metal, olw=OLW_S)
        rod(name + "_zapfen", (0.02, -y - 0.1, 0.5), (0.02, y + 0.1, 0.5), 0.052, metal, n=12, olw=OLW_S)
        for sg in (-1, 1):
            rad(f"{name}_rad{sg}", (vorn, sg * (y + 0.13), R), R, m, reif, hub)
            if hinten:
                rad(f"{name}_hrad{sg}", (-0.5, sg * (y + 0.12), hinten), hinten, m, reif, hub, spokes=6, w=0.036)
        rod(name + "_achse", (vorn, -y - 0.14, R), (vorn, y + 0.14, R), 0.045, metal, n=10, olw=OLW_S)
    return Vector(c) + Matrix.Rotation(math.radians(rz), 3, 'Z') @ Vector((0.02 * s, 0, 0.5 * s))


def gabel(name, c, R, h, m="gold", r=0.055, rz=0.0, sockel=0.3):
    """Drehfuss mit U-foermiger Gabel (quer zum Rohr); gibt den Lagerpunkt zurueck."""
    with placed(c, rz):
        lathe(name + "_fuss", (0, 0, 0), [(sockel, 0), (sockel * 0.86, 0.09), (sockel * 0.42, 0.15), (sockel * 0.34, h - R + 0.02)], m, n=20, olw=OLW_S * 1.2)
        q = [Vector((0, R * math.cos(math.pi * (1 + i / 14)), h + R * math.sin(math.pi * (1 + i / 14)))) for i in range(15)]
        for i in range(14):
            rod(f"{name}_b{i}", q[i], q[i + 1], r, m, n=10, olw=OLW_S, shadow=False)
        for sg in (-1, 1):
            rod(f"{name}_lager{sg}", (0, sg * (R - 0.05), h), (0, sg * (R + 0.07), h), r * 1.8, m, n=16, olw=OLW_S)
    return Vector(c) + Vector((0, 0, h))


def kugeln(name, c, r=0.085, m="iron", tief=2):
    """Kugelstapel (Pyramide)."""
    c = Vector(c); q = r * 1.94
    for lage in range(tief):
        n = tief - lage
        for i in range(n):
            for j in range(n):
                sphere(f"{name}{lage}{i}{j}", c + Vector(((i - (n - 1) / 2) * q, (j - (n - 1) / 2) * q, r + lage * q * 0.72)), r, m, seg=14, olw=OLW_S)
    twinkle(c + Vector((0, 0, r + (tief - 1) * q * 0.72 + r)), 0.11)


def rondell(P, r=0.8, h=0.22, wall="stone_d", rand="stone", trim=None, zinnen=None, belag="pave", offen=52):
    """Runde Geschuetzbastion auf dem Sockel; Zinnen nur hinten (offen = halber Oeffnungswinkel zur Schussrichtung)."""
    cyl("bastion", (0, 0, P), r, h, wallmat(wall, TOWER_PAT), n=36)
    cyl("bastion_rand", (0, 0, P + h - 0.03), r + 0.03, 0.07, rand, n=36, olw=OLW_S)
    cyl("bastion_belag", (0, 0, P + h + 0.02), r - 0.1, 0.03, belag, n=36, olw=OLW_S)
    if trim:
        cyl("bastion_band", (0, 0, P + h * 0.42), r + 0.02, 0.06, trim, n=36, olw=OLW_S)
    if zinnen:
        n = 16
        for k in range(n):
            a = 360.0 * k / n + 11.25
            d = min(abs((a - 20) % 360), 360 - abs((a - 20) % 360))      # frei nach vorn links (Rohr) und zur Kamera
            if d > offen + 34:
                t = math.radians(a)
                box(f"zinne{k}", ((r - 0.05) * math.cos(t), (r - 0.05) * math.sin(t), P + h + 0.13), (0.11, 0.2, 0.2), zinnen, rz=a, bev=0.02, olw=OLW_S)
    return P + h + 0.05


def spitzhelm(name, c, h, r=0.1, m="steel", post="stone_d"):
    cyl(name + "_pf", c, r * 0.95, h, post, n=14, olw=OLW_S)
    lathe(name + "_helm", (c[0], c[1], c[2] + h), [(r * 1.5, 0), (r * 1.35, 0.07), (r * 0.7, 0.17), (r * 0.18, 0.3), (0, 0.46)], m, n=16, olw=OLW_S)
    twinkle((c[0], c[1], c[2] + h + 0.34), 0.11)


def schweb_kristalle(spots, r=0.085):
    for i, (p, k) in enumerate(spots):
        with fx_layer(f"schwebe{i}", "front_cut", move=(0, -3 if i % 2 else 3), period=3.0 + 0.5 * i, phase=0.25 * i):
            crystal(f"schwebe{i}", p, r * k, 0.13 * k, 0.2 * k, fx=True, shadow=False)
        GLOWS.append(dict(at=Vector(p), r=0.28 * k, color="#8DEBFF"))


def vorn(a, pitch, l, rz=0.0):
    """Punkt l Kacheln vor dem Lager a auf der Rohrachse (Muendung)."""
    p, q = math.radians(pitch), math.radians(rz)
    return Vector(a) + Vector((math.cos(p) * math.cos(q), math.cos(p) * math.sin(q), math.sin(p))) * l


# ---------------------------------------------------------------- Stufen
def kan_1():
    """Holz: Feldkanone auf Bohlenplattform, hinten Palisade, Pulverfass, Kugeln, Laterne."""
    for q in ((0.72, 0.72), (0.72, -0.72), (-0.72, 0.72)):
        box("eckstein", (*q, 0.06), (0.3, 0.3, 0.12), "stone_d", bev=0.03, olw=OLW_S)
    box("bohlen", (0, 0, 0.16), (1.76, 1.76, 0.12), "wood:planken", bev=0.02)
    for sg in (-1, 1):
        rod(f"kantx{sg}", (sg * 0.86, -0.9, 0.17), (sg * 0.86, 0.9, 0.17), 0.075, "wood_d", n=10, olw=OLW_S * 1.2)
        rod(f"kanty{sg}", (-0.9, sg * 0.86, 0.2), (0.9, sg * 0.86, 0.2), 0.075, "wood_d", n=10, olw=OLW_S * 1.2)
    P = 0.22
    for i in range(9):                              # Palisade an den beiden hinteren Kanten
        u = -0.8 + 0.195 * i; h = 0.27 + (0.05 if i % 2 else 0.0) + 0.52 * u * u
        lathe(f"pfahl_a{i}", (-0.8, u, P), [(0.092, 0), (0.092, h), (0, h + 0.15)], "wood" if i % 2 else "wood_d", n=9, olw=OLW_S * 1.2)
        if i:
            lathe(f"pfahl_b{i}", (u, -0.8, P), [(0.092, 0), (0.092, h), (0, h + 0.15)], "wood_d" if i % 2 else "wood", n=9, olw=OLW_S * 1.2)
    rod("seil_a", (-0.70, -0.72, P + 0.2), (-0.70, 0.82, P + 0.2), 0.03, "sack", n=8, olw=OLW_S * 0.8)
    rod("seil_b", (-0.72, -0.70, P + 0.2), (0.82, -0.70, P + 0.2), 0.03, "sack", n=8, olw=OLW_S * 0.8)
    cyl("scheibe", (0, 0, P), 0.66, 0.12, "wood_d", n=32, olw=OLW_S * 1.2)      # Drehscheibe aus Bohlen
    cyl("scheibe_o", (0, 0, P + 0.11), 0.6, 0.05, "wood:planken", n=32, olw=OLW_S)
    z = P + 0.16
    with waffe((0, 0, z)):
        a = lafette("laf", (0.08, 0.0, z), s=1.06, R=0.27, hinten=0.14)
        with gezielt(a, pitch=14):
            rohr("rohr", 1.26, 0.19, "iron", band="wood", bell="iron", knob="iron", rings=(-0.22, 0.03, 0.27))
    schuss("kugel", vorn(a, 14, 1.26 * 0.46 + 0.2), "#4A4F5C", r=0.11); WAFFE["frei"] = ("scheibe",)
    barrel("fass", (-0.62, 0.74, P), r=0.12, h=0.28)
    kugeln("kugel", (0.42, 0.78, P), r=0.075)
    lantern("laterne", (0.72, 0.72, P), h=0.46)
    flag("fahne", (-0.8, -0.8, P), 1.72, L=0.52, H=0.3)
    garden(0.0, [(-0.74, 0.8, 0.42, "flower")])


def kan_2():
    """Stein: runde Quaderbastion mit Uhr, darauf drehbar die Belagerungskanone; hinten Munitionshaus mit rauchendem Kamin."""
    PAL["plaster"] = ("#F7EEDB", (0.70, 0.64, 0.86), 0, False)
    P = plinth(s=1.8, h=0.16, steps=None, path=None)
    q = (-0.81, -0.81)                               # schlankes Pulvertuermchen in der Ecke, Kamin raucht
    FOOT.append((-0.95, -0.69, -0.95, -0.69))
    box("pturm", (*q, P + 0.5), (0.24, 0.24, 1.0), wallmat("stone", TOWER_PAT), bev=0.02)
    box("pturm_oben", (*q, P + 1.12), (0.27, 0.27, 0.3), "plaster", bev=0.02)
    for face in ('x', 'y'):
        for u in (-0.105, 0.105):
            box("fachwerk" + face, fp(face, q[0] + 0.135, q[0] + u, P + 1.12, 0.005), fs(face, 0.055, 0.3, 0.03), "wood_d", olw=OLW_S)
        box("fachriegel" + face, fp(face, q[0] + 0.135, q[0], P + 0.98, 0.005), fs(face, 0.29, 0.06, 0.04), "wood_d", olw=OLW_S)
    hip_roof("dach", (*q, P + 1.27), 0.23, 0.23, 0.4, "roof", ridge=0.04, over=0.03, rows=2)
    box("kamin", (q[0] - 0.02, q[1] - 0.06, P + 1.55), (0.09, 0.09, 0.4), wallmat("stone_d", TOWER_PAT), olw=OLW_S)
    SMOKE.append(Vector((q[0] - 0.02, q[1] - 0.06, P + 1.78)))
    cyl("bastion_fuss", (0.03, 0.03, P), 0.8, 0.12, wallmat("stone_d", TOWER_PAT), n=36)
    z = rondell(P, r=0.74, h=0.46, wall="stone", rand="stone_d", belag="pave")
    small_clock("uhr", 'y', 0.75, 0.0, P + 0.29, 0.2)
    window('x', 0.74, 0.0, P + 0.29, 0.22, 0.2, frame="wood_d", name="bf")
    cyl("scheibe", (0, 0, z - 0.01), 0.62, 0.06, "wood_d", n=32, olw=OLW_S)
    z += 0.05
    with waffe((0, 0, z)):
        a = lafette("laf", (0.08, 0.0, z), s=1.08, R=0.27, hinten=0.15)
        with gezielt(a, pitch=15):
            rohr("rohr", 1.26, 0.21, "iron", band="steel", bell="iron", knob="steel", rings=(-0.24, -0.02, 0.18, 0.34))
    schuss("kugel", vorn(a, 15, 1.26 * 0.46 + 0.2), "#4A4F5C", r=0.13); WAFFE["frei"] = ("scheibe",)
    kugeln("kugel", (0.74, -0.7, P), r=0.085)
    barrel("fass", (-0.62, 0.78, P), r=0.12, h=0.28)
    lantern("laterne", (0.78, 0.78, P), h=0.42)
    flag("fahne", (-0.9, 0.5, P), 2.06, L=0.5, H=0.29)
    garden(P, [(-0.46, 0.8, 0.42, "flower")])


def kan_3():
    """Metall: Stahlplattform mit Nieten, Zwillingsrohr hinter Panzerschild, Spitzhelme und Feuerschale."""
    P = plinth(s=1.8, h=0.16, steps=None, path=None)
    z = rondell(P, r=0.82, h=0.26, trim="steel", zinnen=None)
    for k in range(18):
        t = 2 * math.pi * k / 18
        sphere(f"niet{k}", (0.85 * math.cos(t), 0.85 * math.sin(t), P + 0.14), 0.034, "iron", seg=8, olw=OLW_S * 0.6, shadow=False)
    cyl("drehkranz", (0, 0, z - 0.01), 0.58, 0.09, "steel", n=36, olw=OLW_S * 1.2)
    cyl("drehkranz2", (0, 0, z + 0.07), 0.48, 0.05, "iron", n=36, olw=OLW_S)
    z += 0.11
    dreh = waffe((0, 0, z)); dreh.__enter__()
    for sg in (-1, 1):                               # Lagerboecke
        prism(f"bock{sg}", (0, sg * 0.4 - 0.05, z), (1, 0, 0), (0, 0, 1), (0, 1, 0), [(-0.32, 0), (0.3, 0), (0.12, 0.56), (-0.14, 0.56)], 0.1, "steel", olw=OLW_S * 1.2)
        rod(f"lager{sg}", (0, sg * 0.36, z + 0.46), (0, sg * 0.5, z + 0.46), 0.11, "iron", n=16, olw=OLW_S)
        sphere(f"lagerkopf{sg}", (0, sg * 0.5, z + 0.46), 0.05, "gold", seg=10, olw=OLW_S * 0.7, shadow=False)
    a = Vector((0, 0, z + 0.46))
    with gezielt(a, pitch=13):
        for sg in (-1, 1):
            with placed((0, sg * 0.185, 0)):
                rohr(f"rohr{sg}", 1.36, 0.145, "iron", band="steel", bell="steel", knob="steel", rings=(-0.24, 0.0, 0.3))
        # Panzerschild quer zum Rohr, oben abgeschraegt, mit blauem Feld und Wappenstern
        pts = [(-0.52, -0.26), (0.52, -0.26), (0.56, 0.14), (0.34, 0.42), (-0.34, 0.42), (-0.56, 0.14)]
        prism("schild", (0, 0, 0.2), (0, 1, 0), (-1, 0, 0), (0, 0, 1), pts, 0.07, "steel", smooth=False)
        prism("schildfeld", (0, 0, 0.265), (0, 1, 0), (-1, 0, 0), (0, 0, 1), [(u * 0.82, v * 0.82 + 0.015) for u, v in pts], 0.02, "roof", olw=OLW_S * 0.8, shadow=False)
        prism("schildstern", (0, 0, 0.28), (0, 1, 0), (-1, 0, 0), (0, 0, 1), [(u, v + 0.24) for u, v in star_pts(0.13, 0.05, 4, 90)], 0.025, "gold", olw=OLW_S * 0.7, shadow=False)
        for k, (u, v) in enumerate(((-0.48, 0.1), (0.48, 0.1), (-0.32, 0.36), (0.32, 0.36), (-0.46, -0.2), (0.46, -0.2))):
            sphere(f"schildniet{k}", (-v, u, 0.275), 0.03, "iron", seg=8, olw=None, shadow=False)
    dreh.__exit__()
    schuss("kugel", vorn(a, 13, 1.36 * 0.46 + 0.2), "#7E8696", r=0.1)
    for i, q in enumerate(((0.79, -0.79), (-0.79, 0.79))):
        spitzhelm(f"helm{i}", (*q, P), 0.62)
    kugeln("kugel", (0.74, 0.74, P), r=0.085)
    fire("feuer", (-0.3, 0.8, P + 0.02), 0.85)
    cyl("fahnenfuss", (-0.79, -0.79, P), 0.095, 0.7, "stone_d", n=14, olw=OLW_S); cyl("fahnenring", (-0.79, -0.79, P + 0.68), 0.12, 0.07, "steel", n=14, olw=OLW_S)
    flag("fahne", (-0.79, -0.79, P + 0.6), 1.62, L=0.52, H=0.3, pole="steel")


def kan_4():
    """Magie: Kristallkanone in goldener Gabel, Zauberringe um das Rohr, leuchtender Runenkreis, schwebende Kristalle."""
    P = plinth(s=1.8, h=0.15, tiers=2, side="stone_d", curb="stone", shrink=0.22, steps=None, path=None)
    z = rondell(P, r=0.7, h=0.12, wall="stone", rand="gold")
    for R in (0.58, 0.44):
        torus(f"runenring{R}", (0, 0, z + 0.0), R, 0.02, "glass_m", n=40, k=6, olw=None, shadow=False)
    for k in range(8):
        t = 2 * math.pi * k / 8
        box(f"rune{k}", (0.51 * math.cos(t), 0.51 * math.sin(t), z + 0.005), (0.05, 0.09, 0.02), "glass_m", rz=math.degrees(t), olw=None, shadow=False)
    dreh = waffe((0, 0, z)); dreh.__enter__()
    a = gabel("gabel", (0, 0, z), 0.34, 0.66, sockel=0.3)
    with gezielt(a, pitch=16):
        rohr("rohr", 1.42, 0.215, "roof", band="gold", bell="gold", knob="crystal", bore="glass_m", rings=(-0.25, 0.0, 0.24))
        for k in range(5):                           # Kristalle rund um die Muendung
            t = 2 * math.pi * k / 5 + math.pi
            crystal(f"mk{k}", (0.27 * math.cos(t), 0.27 * math.sin(t), 0.74), 0.06, 0.09, 0.2, shadow=False)
        crystal("aufsatz", (-0.3, 0, -0.18), 0.1, 0.1, 0.001, shadow=False)
        GLOWS.append(dict(at=Vector((0, 0, 0.86)), r=0.5, color="#8DEBFF"))
    d = Vector((math.cos(math.radians(16)), 0, math.sin(math.radians(16))))
    torus("zauberring", a + d * 0.5, 0.42, 0.028, "glass_m", rot=(0, 90 - 16, 0), n=44, k=8, olw=OLW_S, shadow=False)
    crystal("spitze", (a.x - 0.26, 0, a.z + 0.36), 0.13, 0.14, 0.34, tilt=(0, -12, 0), shadow=False)
    dreh.__exit__()
    schuss("licht", vorn(a, 16, 0.95), "#5AD8FF", kern="#E8FCFF", r=0.15)
    for i, (q, k) in enumerate((((0.78, -0.72), 1.0), ((-0.72, 0.78), 1.15), ((0.76, 0.76), 0.8))):
        crystal(f"boden{i}a", (*q, P + 0.05), 0.1 * k, 0.05, 0.36 * k, tilt=(8, -6, 0)); crystal(f"boden{i}b", (q[0] + 0.1, q[1] - 0.09, P + 0.04), 0.07 * k, 0.05, 0.22 * k, tilt=(-12, 14, 0))
    schweb_kristalle([((0.0, -0.9, a.z + 0.72), 1.15), ((-0.9, 0.0, a.z + 0.66), 1.0), ((-0.6, -0.6, a.z + 0.95), 1.3)])
    PARTS.append(dict(at=a + Vector((0, 0, 0.2)), w=1.6, h=1.4, n=6, period=3.8, kind="star", color="#BFF4FF"))
    flag("fahne", (-0.79, -0.79, P), 1.72, L=0.5, H=0.29, pole="gold")


def kan_5():
    """Legendaer: weisse Prunkbastion, Paradekanone in Blau und Gold auf Goldraedern, Koenigskrone, Banner."""
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)
    P = plinth(s=1.84, h=0.16, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.22, steps=None, path=None)
    z = rondell(P, r=0.72, h=0.34, wall="stone", rand="gold", trim="gold")
    for k in range(9):                               # Edelsteine rund um die Bastion
        t = math.radians(45 + (k - 4) * 22)
        sphere(f"bstein{k}", (0.735 * math.cos(t), 0.735 * math.sin(t), P + 0.24), 0.05, ("rot", "crystal")[k % 2], seg=10, olw=OLW_S * 0.8, shadow=False)
    q = (-0.79, -0.79)                               # Kronenturm in der hinteren Ecke
    FOOT.append((-0.96, -0.62, -0.96, -0.62))
    cyl("kturm", (*q, P - 0.13), 0.165, 1.6, wallmat("stone", TOWER_PAT), n=22); cyl("kturm_band", (*q, P + 0.6), 0.18, 0.08, "gold", n=22, olw=OLW_S)
    cyl("kturm_rand", (*q, P + 1.42), 0.205, 0.09, "gold", n=22, olw=OLW_S)
    crown("krone", (*q, P + 1.5), 0.17)
    for i, q in enumerate(((0.77, -0.77), (-0.77, 0.77))):      # Ecktuerme mit blauen Daechern
        rd_tower(f"et{i}", q, 0.155, P - 0.13, 0.86, "stone", roof="roof", roof_h=0.44, over=0.06, rows=2, band="gold", tip="gold", n=18)
    cyl("scheibe", (0, 0, z - 0.01), 0.62, 0.06, "gold", n=32, olw=OLW_S)
    z += 0.05
    with waffe((0, 0, z)):
        a = lafette("laf", (0.08, 0.0, z), s=1.1, m="stone", metal="gold", hub="gold", R=0.28, hinten=0.15, reif="gold")
        with gezielt(a, pitch=15):
            rohr("rohr", 1.24, 0.225, "roof", band="gold", bell="gold", knob="gold", rings=(-0.25, -0.04, 0.16, 0.34))
            for k in range(6):
                t = 2 * math.pi * k / 6 + 0.3
                sphere(f"stein{k}", (0.23 * math.cos(t), 0.23 * math.sin(t), 0.04), 0.045, ("rot", "crystal")[k % 2], seg=10, olw=OLW_S * 0.8, shadow=False)
    schuss("kugel", vorn(a, 15, 1.24 * 0.46 + 0.2), "#F0BE4E", kern="#FFF3C4", r=0.12); WAFFE["frei"] = ("scheibe",)
    kugeln("kugel", (0.76, 0.76, P), r=0.085, m="gold")
    PARTS.append(dict(at=Vector((-0.76, -0.76, P + 1.7)), w=1.2, h=1.0, n=5, period=4.2, kind="star", color="#FFE08A"))
    flag("fahne", (-0.9, -0.42, P - 0.13), 1.75, L=0.46, H=0.28, pole="gold")
    garden(P - 0.13, [(0.88, 0.42, 0.36, "white"), (0.42, 0.88, 0.36, "white")])


def kan_6():
    """Himmel: Marmorbastion ueber den Wolken; das weisse Geschuetz ruht auf einer Wolke statt auf Raedern."""
    PAL["stone"] = ("#F4F2F8", (0.70, 0.70, 0.94), 0, False); PAL["stone_d"] = ("#C9CDE6", (0.70, 0.72, 0.94), 0, False)
    P = plinth(s=1.8, h=0.13, tiers=1, trim="gold", side="stone_d", curb="marble", steps=None, path=None)
    lathe("kelch", (0, 0, P), [(0.62, 0), (0.42, 0.16), (0.4, 0.42), (0.78, 0.66), (0.8, 0.78)], "marble", n=36)
    cyl("kelchband", (0, 0, P + 0.24), 0.44, 0.08, "gold", n=30, olw=OLW_S)
    cyl("kelchrand", (0, 0, P + 0.74), 0.84, 0.09, "gold", n=36, olw=OLW_S)
    cyl("boden", (0, 0, P + 0.8), 0.74, 0.05, "pave", n=36, olw=OLW_S)
    z = P + 0.85
    for i, (du, dv, zz, s_) in enumerate(((-0.2, 0.34, 0.16, 0.42), (0.3, 0.2, 0.18, 0.44), (0.0, -0.1, 0.2, 0.5))):   # Wolkenlafette
        cloud(f"wolke{i}", Vector((0, 0, z + zz)) + R_SCR * du + TO_CAM * dv, s_, seed=21 + i, puffs=6, flat=0.32)
    a = Vector((0, 0, z + 0.62))
    dreh = waffe((0, 0, z)); dreh.__enter__(); WAFFE["frei"] = ("wolke",)       # das Rohr ruht in den Wolken
    with gezielt(a, pitch=17):
        rohr("rohr", 1.42, 0.225, "marble", band="gold", bell="roof", knob="gold", rings=(-0.25, 0.0, 0.42))
        for t0 in (0.1, 0.24):
            cyl(f"streif{t0}", (0, 0, 1.42 * t0), 0.245, 0.1, "roof", n=28, olw=OLW_S, shadow=False)
        for sg in (-1, 1):                           # Leitfluegel am Verschluss
            prism(f"flosse{sg}", (0, sg * 0.2, -0.5), (0, sg, 0), (0, 0, 1), (1, 0, 0), [(0, 0), (0.3, -0.14), (0.34, 0.06), (0, 0.4)], 0.05, "roof", olw=OLW_S, smooth=False)
        prism("flosse_o", (-0.2, -0.025, -0.5), (-1, 0, 0), (0, 0, 1), (0, 1, 0), [(0, 0), (0.34, -0.16), (0.36, 0.06), (0, 0.42)], 0.05, "roof", olw=OLW_S, smooth=False)
    dreh.__exit__()
    schuss("kugel", vorn(a, 17, 1.42 * 0.46 + 0.2), "#F4F2F8", kern="#FFFFFF", r=0.13)
    for i, (du, dz, s_, mv) in enumerate(((-0.92, 0.36, 0.34, 6), (0.86, 0.52, 0.3, -6), (0.1, 0.2, 0.36, 5))):
        with fx_layer(f"zug{i}", "front", move=(mv, 0), period=8.0 + 1.4 * i, phase=0.3 * i):
            cloud(f"zug{i}", Vector((0, 0, P + dz)) + R_SCR * du + TO_CAM * (1.0 if i == 2 else 0.5), s_, seed=31 + i, puffs=6)
    with fx_layer("insel", "back", move=(0, -4), period=5.0, phase=0.2):
        c = Vector((0, 0, z + 1.2)) - R_SCR * 0.62 - TO_CAM * 0.5
        island("insel", c, r=0.26, depth=0.34); sphere("inselbaum", c + Vector((0, 0, 0.2)), 0.16, "leaf", seg=14, olw=OLW_S, fx=True); sphere("inselbaum2", c + Vector((0, 0, 0.3)) + R_SCR * 0.06, 0.11, "leaf_l", seg=12, olw=OLW_S, fx=True)
    ORBITS.append(dict(c=Vector((0, 0, z + 1.0)), u=R_SCR * 0.95, v=TO_CAM * 0.7, n=2, period=9.0, r=0.09, color="#FFFFFF", kind="bird"))
    flag("fahne", (-0.8, -0.8, P), 2.3, L=0.52, H=0.3, pole="gold")
    garden(P, [(0.76, -0.76, 0.4, "white"), (-0.76, 0.76, 0.4, "white")])


def kan_7():
    """Sturm: Schieferbastion, Blitzgeschuetz aus Stahlschienen und Spulenringen, Blitzspulen, Gewitterwolke."""
    sturm_pal()
    P = plinth(s=1.82, h=0.15, tiers=2, side="stone_d", curb="stone", shrink=0.22, steps=None, path=None)
    z = rondell(P, r=0.74, h=0.3, wall="stone", rand="steel", zinnen="stone")
    cyl("drehkranz", (0, 0, z - 0.01), 0.46, 0.1, "steel", n=30, olw=OLW_S)
    a = Vector((-0.06, 0, z + 0.56))
    dreh = waffe((0, 0, z)); dreh.__enter__()
    lathe("fuss", (-0.04, 0, z + 0.08), [(0.32, 0), (0.24, 0.12), (0.2, 0.3)], "iron", n=20, olw=OLW_S)
    with gezielt(a, pitch=17):
        cyl("kammer", (0, 0, -0.56), 0.27, 0.5, "roof", n=28)
        cyl("kammerdeckel", (0, 0, -0.62), 0.22, 0.08, "steel", n=28, olw=OLW_S)
        for t0 in (-0.5, -0.14):
            cyl(f"kammerring{t0}", (0, 0, t0), 0.3, 0.09, "steel", n=28, olw=OLW_S)
        for k in range(3):                           # drei Leuchtfenster in der Kammer
            t = math.pi + (k - 1) * 0.7
            box(f"kfenster{k}", (0.265 * math.cos(t), 0.265 * math.sin(t), -0.31), (0.04, 0.1, 0.18), "glass_m", rz=math.degrees(t), olw=OLW_S * 0.7, shadow=False)
        cyl("kern", (0, 0, -0.06), 0.09, 0.84, "glass_m", n=16, olw=OLW_S * 0.7, shadow=False)
        for k in range(4):                           # Stahlschienen
            t = math.pi * k / 2 + math.pi / 4
            rod(f"schiene{k}", (0.17 * math.cos(t), 0.17 * math.sin(t), -0.08), (0.17 * math.cos(t), 0.17 * math.sin(t), 0.94), 0.045, "iron", n=10, olw=OLW_S)
        for k in range(4):                           # Spulenringe
            torus(f"spule{k}", (0, 0, 0.1 + 0.2 * k), 0.235, 0.048, "steel", n=32, k=8, olw=OLW_S, shadow=False)
        torus("muendung", (0, 0, 0.93), 0.21, 0.062, "steel", n=32, k=10, olw=OLW_S * 1.2)
        sphere("ladung", (0, 0, 0.95), 0.15, "glass_m", seg=18, olw=OLW_S, shadow=False)
        GLOWS.append(dict(at=Vector((0, 0, 0.98)), r=0.62, color="#8DEBFF"))
        rod("fanger", (-0.3, 0, -0.3), (-0.72, 0, -0.42), 0.034, "steel", n=8, olw=OLW_S); sphere("fangerk", (-0.76, 0, -0.43), 0.085, "glass_m", seg=14, olw=OLW_S, shadow=False)
    dreh.__exit__()
    schuss("blitz", vorn(a, 17, 1.0), "#8DEBFF", kern="#FFFFFF", r=0.16)
    for i, q in enumerate(((0.76, -0.76), (-0.76, 0.76))):
        cyl(f"spulensockel{i}", (*q, P - 0.13), 0.13, 0.36, "stone_d", n=16, olw=OLW_S)
        POINTS[f"ecke{i}"] = coil(f"ecke{i}", (*q, P + 0.2), 0.66, r=0.13)
        ARCS.append(dict(at=POINTS[f"ecke{i}"], r=0.3, color="#C9F6FF"))
    cz = 3.42
    for i, du in enumerate((-0.42, 0.42)):
        p = Vector((-0.15, -0.15, cz + 0.05 * i)) + R_SCR * du
        with fx_layer(f"gewitter{i}", "back", move=(4 if i == 0 else -4, 0), period=9.0 + 1.3 * i, phase=0.3 * i):
            bot = cloud(f"gewitter{i}", p, 0.42, seed=11 + i, puffs=8)
        POINTS[f"w{i}"] = bot + R_SCR * (0.16 if i == 0 else -0.16)
    LIGHTNING.update(every=3.4, color="#C9F6FF", bolts=[
        dict(a="w0", b="ecke0", layer="gewitter0"), dict(a="w1", b="ecke1", layer="gewitter1")])
    PARTS.append(dict(at=Vector((0, 0, cz - 1.3)), w=1.5, h=2.3, n=12, period=1.1, kind="rain", color="#BFD9FF"))
    kugeln("kugel", (0.74, 0.74, P), r=0.08, m="glass_m")


def kan_8():
    """Sonne: Sandsteinbastion mit Goldband; das Sonnengeschuetz mit Strahlenkranz steht vor der Sonnenscheibe."""
    sonne_pal()
    P = plinth(s=1.82, h=0.15, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.22, steps=None, path=None)
    z = rondell(P, r=0.72, h=0.28, wall="stone", rand="gold", zinnen="stone")
    for k in range(9):                               # blaue Rautenfliesen am Rund
        t = math.radians(45 + (k - 4) * 21)
        sphere(f"fliese{k}", (0.715 * math.cos(t), 0.715 * math.sin(t), P + 0.12), 0.06, "roof_l", sz=1.3, seg=8, olw=OLW_S * 0.8, shadow=False)
    dreh = waffe((0, 0, z)); dreh.__enter__()
    a = gabel("gabel", (0, 0, z), 0.36, 0.66, sockel=0.32, r=0.06)
    with gezielt(a, pitch=18):
        rohr("rohr", 1.4, 0.23, "gold", band="roof", bell="gold", knob="roof", bore="sun_l", rings=(-0.25, -0.02, 0.2), flare=1.36, rw=0.09)
        prism("strahlenkranz", (0, 0, 0.66), (0, 1, 0), (-1, 0, 0), (0, 0, 1), star_pts(0.47, 0.31, k=12, rot=90), 0.045, "sun", olw=OLW_S, shadow=False, smooth=False)
        cyl("kranzring", (0, 0, 0.68), 0.33, 0.06, "gold", n=30, olw=OLW_S, shadow=False)
    dreh.__exit__()
    schuss("strahl", vorn(a, 18, 0.88), "#FFB02E", kern="#FFF6CF", r=0.13)
    sc = Vector((0, 0, z + 1.3)) - TO_CAM * 1.12
    sun_disc("sonne", sc, 0.42, spin=8.0)
    rod("sonnenstab", (sc.x, sc.y, P - 0.13), (sc.x, sc.y, sc.z - 0.3), 0.05, "gold", n=10, olw=OLW_S)
    for i, q in enumerate(((0.79, -0.79), (-0.79, 0.79))):
        cyl(f"tuermchen{i}", (*q, P - 0.13), 0.15, 0.62, wallmat("stone", TOWER_PAT), n=18); cyl(f"tkranz{i}", (*q, P + 0.47), 0.18, 0.07, "gold", n=18, olw=OLW_S)
        onion_k(f"tkuppel{i}", (*q, P + 0.52), 0.18, 0.4, m="roof")
    PARTS.append(dict(at=a + Vector((0, 0, 0.5)), w=1.6, h=1.6, n=6, period=4.2, kind="star", color="#FFE38C"))
    kugeln("kugel", (0.74, 0.74, P), r=0.08, m="gold")


def kan_9():
    """Kosmos: Sternengeschuetz unter drehbarer Sternenkuppel, Planetenring um das Rohr, Ringplanet und Mondsichel."""
    kosmos_pal()
    P = plinth(s=1.82, h=0.15, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.22, steps=None, path=None)
    cyl("trommel", (0, 0, P), 0.66, 0.42, wallmat("stone", TOWER_PAT), n=36)
    cyl("trommelband", (0, 0, P + 0.14), 0.68, 0.07, "gold", n=36, olw=OLW_S)
    cyl("trommelkranz", (0, 0, P + 0.4), 0.72, 0.09, "gold", n=36, olw=OLW_S)
    window('y', 0.66, 0.0, P + 0.28, 0.16, 0.18, frame="gold", glass="glass_m", cross=False, name="fy")
    kb = (0, 0, P + 0.48)
    dreh = waffe(kb); dreh.__enter__()
    dome("kuppel", kb, 0.64, 0.74, "dome")
    sterne_rund("kuppelstern", kb, 0.64, 0.74)
    a = Vector((-0.1, 0, P + 0.82)); pitch = 18
    with gezielt(a, pitch=pitch):
        cyl("schlitz", (0, 0, 0.36), 0.32, 0.24, "gold", n=28, olw=OLW_S * 1.2)
        lathe("rohr", (0, 0, 0.5), [(0.22, 0), (0.2, 0.42)], "roof", n=28)
        cyl("rohrband", (0, 0, 0.66), 0.235, 0.06, "gold", n=28, olw=OLW_S, shadow=False)
        lathe("muendung", (0, 0, 0.9), [(0.2, 0), (0.29, 0.06), (0.29, 0.16), (0.25, 0.19)], "gold", n=28)
        cyl("linse", (0, 0, 1.08), 0.2, 0.02, "glass_m", n=26, olw=0, shadow=False)
        GLOWS.append(dict(at=Vector((0, 0, 1.12)), r=0.6, color="#8DEBFF")); twinkle((-0.06, 0.05, 1.12), 0.2, "#E8FCFF")
    d = Vector((math.cos(math.radians(pitch)), 0, math.sin(math.radians(pitch))))
    torus("rohrring", a + d * 0.8, 0.4, 0.03, "gold", rot=(14, 90 - pitch - 10, 0), n=44, k=8, olw=OLW_S, shadow=False)
    dreh.__exit__(); WAFFE["frei"] = ("dorn", "stab")          # sitzen auf der Drehachse
    schuss("licht", vorn(a, pitch, 1.14), "#A78BFA", kern="#F3EDFF", r=0.15)
    cyl("dorn", (0, 0, kb[2] + 0.72), 0.08, 0.1, "gold", n=14, olw=OLW_S); cyl("stab", (0, 0, kb[2] + 0.8), 0.028, 0.34, "gold", n=8, olw=OLW_S)
    pc = Vector((0, 0, kb[2] + 1.36))
    with fx_layer("planet", "front", move=(0, -3), period=4.6, phase=0.0):
        sphere("planet", pc, 0.22, "planet", seg=20, olw=OLW, fx=True); torus("ring1", pc, 0.38, 0.032, "gold", rot=(20, -14, 0), olw=OLW_S, fx=True, shadow=False)
    with fx_layer("mond", "back", move=(0, -4), period=6.0, phase=0.5):
        crescent("mond", pc - TO_CAM * 0.6 + R_SCR * 0.62 + Vector((0, 0, 0.1)), 0.3)
    ORBITS.append(dict(c=pc, u=R_SCR * 0.6, v=TO_CAM * 0.5 + Vector((0, 0, 0.16)), n=1, period=6.5, r=0.08, color="#FFE9A6", kind="ball"))
    ORBITS.append(dict(c=pc, u=R_SCR * 0.74, v=TO_CAM * -0.62 + Vector((0, 0, 0.22)), n=3, period=9.0, r=0.08, color="#BFE3FF", kind="star"))
    PARTS.append(dict(at=pc, w=1.8, h=1.0, n=1, period=7.0, kind="meteor", color="#EAF6FF"))
    kugeln("kugel", (0.74, 0.7, P), r=0.082, m="planet")
    flag("fahne", (-0.76, 0.76, P - 0.13), 1.3, L=0.44, H=0.27, pole="gold")
    garden(P - 0.13, [(0.78, -0.78, 0.4, "white")])


def kan_10():
    """Goettlich: Lichtkanone im Strahlenkranz aus Marmor und Gold, Kristallrohr, Kristallkrone und Heiligenschein."""
    PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)
    PAL["stone"] = ("#F4F2F8", (0.70, 0.70, 0.94), 0, False)
    P = plinth(s=1.84, h=0.16, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.22, steps=None, path=None)
    z = rondell(P, r=0.72, h=0.3, wall="marble", rand="gold", trim="gold", zinnen="marble")
    for k in range(7):
        t = math.radians(45 + (k - 3) * 25)
        crystal(f"einlage{k}", (0.72 * math.cos(t), 0.72 * math.sin(t), P + 0.15), 0.05, 0.08, 0.1, shadow=False)
    dreh = waffe((0, 0, z)); dreh.__enter__()
    a = gabel("gabel", (0, 0, z), 0.38, 0.74, sockel=0.34, r=0.062)
    with gezielt(a, pitch=18):
        rohr("rohr", 1.46, 0.235, "marble", band="gold", bell="gold", knob="crystal", bore="glass_m", rings=(-0.25, 0.0, 0.4), flare=1.36, rw=0.08)
        for t0 in (0.12, 0.27):
            cyl(f"kristallband{t0}", (0, 0, 1.46 * t0), 0.262 - 0.05 * t0, 0.13, "roof" if t0 < 0.2 else "crystal", n=10, olw=OLW_S, shadow=False, smooth=False)
        for k in range(6):
            t = 2 * math.pi * k / 6
            crystal(f"mk{k}", (0.33 * math.cos(t), 0.33 * math.sin(t), 0.76), 0.06, 0.1, 0.22, shadow=False)
        GLOWS.append(dict(at=Vector((0, 0, 0.92)), r=0.75, color="#BFF4FF")); twinkle((-0.05, 0.05, 0.94), 0.22, "#E8FCFF")
    kc = Vector((0, 0, a.z + 0.2))
    cyl("kronfuss", kc, 0.2, 0.12, "gold", n=20, olw=OLW_S)
    top = crystal_crown("krone", (kc.x, kc.y, kc.z + 0.08), k=0.62, main=0.8)
    dreh.__exit__()
    schuss("strahl", vorn(a, 18, 0.98), "#7FE3FF", kern="#FFFFFF", r=0.15)
    halo((kc.x, kc.y, top + 0.2), 0.42, r=0.04)
    strahlenkranz((-0.12, 0.0, a.z + 0.14), 0.52)
    PARTS.append(dict(at=a + Vector((0, 0, 0.3)), w=2.0, h=2.0, n=4, period=5.0, kind="mote", color="#FFF3C4"))
    PARTS.append(dict(at=kc + Vector((0, 0, 0.6)), w=1.2, h=1.4, n=5, period=3.6, kind="star", color="#E8FCFF"))
    kugeln("kugel", (0.74, 0.74, P), r=0.082, m="crystal")
    garden(P - 0.14, [(0.8, -0.8, 0.38, "white"), (-0.8, 0.8, 0.38, "white")])


BUILD = {"cannon": dict(slug="cannon", half=1.0, h=lambda L: 2.3 + 0.27 * (L - 1),   # Rathaus 4,0 .. 7,8 / Goldtresor 2,5 .. 4,9
                        fn={1: kan_1, 2: kan_2, 3: kan_3, 4: kan_4, 5: kan_5, 6: kan_6, 7: kan_7, 8: kan_8, 9: kan_9, 10: kan_10})}

if __name__ == "__main__":
    bauen(BUILD)
