"""Gemeinsame Bauteile fuer Kaserne, Labor und Heldenhalle (Menschen, Anime-Look).

Baut auf town_hall_anime.py / gebaeude_anime.py / kanone_anime.py auf und wird von kaserne_anime.py,
labor_anime.py und heldenhalle_anime.py importiert. Enthaelt nur Bausteine, rendert selbst nichts.
"""
import math, os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector
import town_hall_anime as T
from town_hall_anime import *
from gebaeude_anime import *
from kanone_anime import gezielt, kugeln, schweb_kristalle, spitzhelm

BASE_PAL.update({
    "stroh":  ("#E6C26E", (0.78, 0.62, 0.62), 0, False),
    "sand":   ("#DCC79A", (0.70, 0.64, 0.82), 0, False),
    "kupfer": ("#C97C46", (0.66, 0.50, 0.60), 0.9, False),
    "glas":   ("#DDF3FA", (0.72, 0.82, 0.98), 0, False),
    "saft":   ("#F2A63B", (0.86, 0.60, 0.56), 0, False),
    "saft_l": ("#FFD98C", None, 0, True),
    "stahl":  ("#B4BAC4", (0.60, 0.64, 0.84), 0, False),   # Stahl ohne Glanzfleck, fuer grosse Woelbungen (ART_STYLE 2.3)
    "leder":  ("#8A5A34", (0.62, 0.52, 0.64), 0, False),
})

X, Z, VORN = (1, 0, 0), (0, 0, 1), (0, -1, 0)


class vorn(placed):
    """Teile im Block von vorn gesehen bauen: +X = Bild-rechts, -Y = zum Betrachter, +Z = oben.
    ansicht 'cam' (zur Kamera), 'x' oder 'y' (auf der Wandflaeche); dreh um die Hochachse, kipp nach rechts (Grad)."""

    def __init__(self, c, ansicht="cam", s=1.0, dreh=0.0, kipp=0.0):
        super().__init__(c, 0.0, s)
        r, v = {"cam": (R_SCR, -TO_CAM), "x": (Vector((0, 1, 0)), Vector((-1, 0, 0))), "y": (Vector((-1, 0, 0)), Vector((0, -1, 0)))}[ansicht]
        B = Matrix((r, v, Vector(Z))).transposed().to_4x4()
        self.M = Matrix.Translation(Vector(c)) @ B @ Matrix.Rotation(math.radians(dreh), 4, 'Z') @ \
            Matrix.Rotation(math.radians(kipp), 4, 'Y') @ Matrix.Scale(s, 4)


class lokal(placed):
    """Wie placed, zusaetzlich um die Y-Achse gekippt (im vorn-Block: Drehung in der Bildebene, + = nach rechts)."""

    def __init__(self, c, kipp=0.0, dreh=0.0, s=1.0):
        super().__init__(c, 0.0, s)
        self.M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(dreh), 4, 'Z') @ \
            Matrix.Rotation(math.radians(kipp), 4, 'Y') @ Matrix.Scale(s, 4)


def funkel(p, r=0.13, color="#FFFFFF"):
    """Glanzstern innerhalb eines vorn-Blocks."""
    TWINKLES.append(dict(at=Vector(p) + Vector((0, -0.12, 0)), r=r, color=color))


def platte(name, pts, d, m, y=0.0, **kw):
    """Flache Form im vorn-Block, Vorderseite bei y - d."""
    kw.setdefault("olw", OLW_S)
    return prism(name, (0, y, 0), X, Z, VORN, pts, d, m, **kw)


def scheibe(name, c, r, d, m, n=26, **kw):
    """Runde Scheibe im vorn-Block, Achse zum Betrachter."""
    kw.setdefault("olw", OLW_S)
    c = Vector(c)
    return rod(name, c, c + Vector((0, -d, 0)), r, m, n=n, **kw)


# ---------------------------------------------------------------- Waffen (Spitze +Z, im vorn-Block)
def klinge(name, L, w, m="steel", flach=0.75, spitz=0.8, **kw):
    kw.setdefault("olw", OLW_S)
    ob = lathe(name, (0, 0, 0), [(w * 0.86, 0), (w, L * 0.12), (w * 0.88, L * spitz), (0, L)], m, n=4, smooth=False, **kw)
    ob.data.transform(Matrix.Diagonal((1, flach, 1, 1)))
    return ob


def schwert(name, L=0.7, w=0.06, m="steel", parier="gold", griff="wood_d", knauf="gold"):
    """Schwert, Parierstange im Ursprung."""
    klinge(name + "_klinge", L, w, m)
    box(name + "_parier", (0, 0, 0), (w * 5.2, w * 1.5, w * 1.0), parier, bev=0.012, olw=OLW_S)
    cyl(name + "_griff", (0, 0, -w * 3.4), w * 0.44, w * 3.2, griff, n=10, olw=OLW_S * 0.8)
    sphere(name + "_knauf", (0, 0, -w * 3.7), w * 0.68, knauf, seg=12, olw=OLW_S * 0.8)


def speer(name, L=0.95, m="wood", spitze="steel", r=0.024):
    cyl(name + "_schaft", (0, 0, 0), r, L * 0.84, m, n=8, olw=OLW_S * 0.8)
    with lokal((0, 0, L * 0.82)):
        klinge(name + "_spitze", L * 0.2, 0.062, spitze, spitz=0.3)
        cyl(name + "_huelse", (0, 0, -0.05), r * 1.6, 0.06, "gold", n=10, olw=OLW_S * 0.7)


def axt(name, L=0.7, m="wood", blatt="steel"):
    cyl(name + "_schaft", (0, 0, 0), 0.028, L, m, n=8, olw=OLW_S * 0.8)
    pts = [(0.02, 0.1), (0.1, 0.16), (0.2, 0.2), (0.24, 0.02), (0.2, -0.16), (0.1, -0.1), (0.02, -0.06)]
    for sg in (-1, 1):
        q = [(sg * a, L - 0.14 + b) for a, b in pts]
        platte(f"{name}_blatt{sg}", q if sg > 0 else q[::-1], 0.035, blatt, y=0.018)
    sphere(name + "_knauf", (0, 0, L + 0.01), 0.04, "gold", seg=10, olw=OLW_S * 0.8)


def schild_pts(s):
    re = [(0.42 * max(0.0, math.cos(math.radians(a))) ** 0.7, 0.14 - 0.70 * math.sin(math.radians(a))) for a in range(0, 90, 11)]
    pts = [(-0.42, 0.42), (-0.2, 0.44), (0.0, 0.5), (0.2, 0.44), (0.42, 0.42)] + re + [(0.0, -0.58)] + [(-a, b) for a, b in reversed(re)]
    return [(a * s, b * s) for a, b in pts][::-1]


def schild(name, s=0.5, feld="flag", rand="gold", motiv="gold_l", y=0.0, stern=4):
    """Wappenschild im vorn-Block, Mitte im Ursprung."""
    platte(name + "_rand", schild_pts(s), 0.055, rand, y=y, olw=OLW_S * 1.2)
    platte(name + "_feld", schild_pts(s * 0.8), 0.075, feld, y=y, olw=OLW_S * 0.7, shadow=False)
    platte(name + "_motiv", star_pts(s * 0.27, s * 0.1, stern, 90), 0.095, motiv, y=y, olw=OLW_S * 0.6, shadow=False)
    funkel((-s * 0.22, y - 0.1, s * 0.3), 0.12)


def rundschild(name, r=0.2, feld="flag", rand="iron", buckel="gold", y=0.0, streifen=None):
    scheibe(name + "_rand", (0, y, 0), r, 0.045, rand)
    scheibe(name + "_feld", (0, y, 0), r * 0.84, 0.06, feld, olw=OLW_S * 0.6, shadow=False)
    if streifen:
        for sg in (0, 90):
            with lokal((0, y, 0), kipp=sg):
                box(f"{name}_str{sg}", (0, -0.062, 0), (r * 0.34, 0.012, r * 1.62), streifen, olw=0, shadow=False)
    sphere(name + "_buckel", (0, y - 0.06, 0), r * 0.3, buckel, seg=12, olw=OLW_S * 0.8, shadow=False)


def wappen(name, c, ansicht="x", s=0.6, feld="flag", rand="gold", klingen="steel", griff="wood_d", stern=4):
    """Erkennungszeichen der Kaserne: Schild vor zwei gekreuzten Schwertern."""
    with vorn(c, ansicht):
        for sg in (-1, 1):
            with lokal((-sg * 0.40 * s, -0.05 - 0.03 * sg, -0.44 * s), kipp=sg * 42):
                schwert(f"{name}_s{sg}", L=1.42 * s, w=0.075 * s, m=klingen, parier=rand, knauf=rand, griff=griff)
        schild(name, s * 0.8, feld=feld, rand=rand, y=-0.13, stern=stern)


# ---------------------------------------------------------------- Uebungshof
def puppe(name, c, s=0.8, dreh=0.0, helm="iron", stoff="stroh", kern="rot", pfahl="wood_d", schild_=None):
    """Uebungspuppe aus Stroh mit Zielscheibe auf der Brust und Helm (Hoehe rund 1,12 * s)."""
    with vorn(c, "cam", s=s, dreh=dreh):
        for sz in ((0.4, 0.08, 0.06), (0.08, 0.4, 0.06)):
            box(f"{name}_fuss{sz[0]}", (0, 0, 0.03), sz, pfahl, bev=0.01, olw=OLW_S)
        cyl(name + "_pfahl", (0, 0, 0.02), 0.05, 0.42, pfahl, n=10, olw=OLW_S)
        rod(name + "_arme", (-0.36, 0, 0.66), (0.36, 0, 0.66), 0.036, pfahl, n=8, olw=OLW_S)
        for sg in (-1, 1):
            rod(f"{name}_aermel{sg}", (sg * 0.1, 0, 0.66), (sg * 0.29, 0, 0.66), 0.088, stoff, n=12, olw=OLW_S)
        lathe(name + "_rumpf", (0, 0, 0.3), [(0.11, 0), (0.19, 0.08), (0.2, 0.26), (0.17, 0.42), (0.08, 0.5)], stoff, n=18, olw=OLW_S * 1.2)
        cyl(name + "_gurt", (0, 0, 0.42), 0.205, 0.05, "leder", n=18, olw=OLW_S * 0.7, shadow=False)
        sphere(name + "_kopf", (0, 0, 0.93), 0.145, "sack", seg=16, olw=OLW_S)
        lathe(name + "_helm", (0, 0, 0.95), [(0.178, 0), (0.172, 0.05), (0.13, 0.13), (0.04, 0.18), (0, 0.22)], helm, n=16, olw=OLW_S)
        for k, (r, m) in enumerate(((0.125, "white"), (0.085, kern), (0.04, "white"))):
            scheibe(f"{name}_ziel{k}", (0, -0.15, 0.6), r, 0.055 + 0.014 * k, m, n=18, olw=OLW_S * 0.7 if k == 0 else None, shadow=False)
        if schild_:
            with lokal((0.34, -0.1, 0.62)):
                rundschild(name + "_schild", 0.17, feld=schild_)


def zielscheibe(name, c, s=0.8, dreh=0.0, bein="wood_d", ringe=("white", "flag", "white", "rot"), pfeile=2, feder="flag"):
    """Bogenscheibe auf Dreibein (Hoehe rund 0,95 * s)."""
    with vorn(c, "cam", s=s, dreh=dreh):
        for sg in (-1, 1):
            rod(f"{name}_bein{sg}", (sg * 0.24, 0.02, 0.02), (sg * 0.06, 0.05, 0.92), 0.034, bein, n=8, olw=OLW_S)
        rod(name + "_stuetze", (0, 0.36, 0.02), (0, 0.06, 0.86), 0.03, bein, n=8, olw=OLW_S)
        scheibe(name + "_stroh", (0, 0.0, 0.54), 0.33, 0.09, "stroh")
        for k, m in enumerate(ringe):
            scheibe(f"{name}_ring{k}", (0, 0.0, 0.54), 0.28 - 0.068 * k, 0.1 + 0.008 * k, m, olw=0, shadow=False)
        for k in range(pfeile):
            a, b = Vector((-0.06 + 0.17 * k, -0.1, 0.5 + 0.13 * k)), Vector((-0.16 + 0.2 * k, -0.42, 0.62 + 0.12 * k))
            rod(f"{name}_pfeil{k}", a, b, 0.016, "wood", n=6, olw=OLW_S * 0.7, shadow=False)
            rod(f"{name}_feder{k}", b - (b - a) * 0.22, b, 0.036, feder, n=4, olw=OLW_S * 0.7, shadow=False)


def staender(name, c, ansicht="y", s=0.8, waffen=("speer", "schwert", "axt", "speer"), holz="wood_d", metall="steel", b=0.42):
    """Waffenstaender: zwei Pfosten, zwei Querbalken, Waffen angelehnt."""
    with vorn(c, ansicht, s=s):
        for sg in (-1, 1):
            box(f"{name}_pf{sg}", (sg * b, 0, 0.3), (0.075, 0.09, 0.6), holz, bev=0.012, olw=OLW_S)
            sphere(f"{name}_kopf{sg}", (sg * b, 0, 0.63), 0.052, "gold", seg=10, olw=OLW_S * 0.8)
        for z in (0.14, 0.48):
            box(f"{name}_quer{z}", (0, 0, z), (2 * b, 0.06, 0.065), holz, olw=OLW_S)
        n = len(waffen)
        for i, w in enumerate(waffen):
            x = -b + 2 * b * (i + 0.5) / n
            with lokal((x, -0.075, 0.03), kipp=(3, -4, 2, -2)[i % 4]):
                if w == "speer":
                    speer(f"{name}_w{i}", 0.98, "wood" if holz != "gold" else "white", metall)
                elif w == "axt":
                    axt(f"{name}_w{i}", 0.74, blatt=metall)
                else:
                    with lokal((0, 0, 0.72), kipp=180):
                        schwert(f"{name}_w{i}", 0.62, 0.055, m=metall)


def ruestung(name, c, s=0.7, m="steel", zier="gold", dreh=0.0, waffe="speer", busch="flag"):
    """Ruestung als Torwache (Harnisch, Helm mit Busch, Speer)."""
    with vorn(c, "cam", s=s, dreh=dreh):
        cyl(name + "_sockel", (0, 0, 0), 0.2, 0.1, zier, n=18, olw=OLW_S)
        for sg in (-1, 1):
            lathe(f"{name}_bein{sg}", (sg * 0.09, 0, 0.1), [(0.09, 0), (0.08, 0.06), (0.075, 0.26)], m, n=12, olw=OLW_S)
            sphere(f"{name}_schulter{sg}", (sg * 0.215, 0, 0.74), 0.1, m, sz=0.85, seg=12, olw=OLW_S)
            rod(f"{name}_arm{sg}", (sg * 0.22, 0, 0.72), (sg * 0.25, -0.08, 0.5), 0.055, m, n=10, olw=OLW_S)
        lathe(name + "_schurz", (0, 0, 0.32), [(0.2, 0), (0.16, 0.16)], "flag", n=16, olw=OLW_S)
        lathe(name + "_brust", (0, 0, 0.46), [(0.155, 0), (0.2, 0.18), (0.18, 0.28), (0.08, 0.33)], m, n=16, olw=OLW_S)
        cyl(name + "_gurt", (0, 0, 0.45), 0.17, 0.05, zier, n=16, olw=OLW_S * 0.7)
        helm_kopf(name + "_helm", (0, 0, 0.93), 0.155, m, zier)
        for k in range(4):
            sphere(f"{name}_busch{k}", (0, 0.02 + 0.055 * k, 1.13 + (0.03, 0.05, 0.03, -0.04)[k]), 0.065, busch, seg=10, olw=OLW_S * 0.8)
        if waffe:
            with lokal((-0.27, -0.12, 0.0)):
                speer(name + "_speer", 1.25, "wood_d", m)


def helm_kopf(name, c, r, m="steel", zier="gold", schlitz="dark"):
    """Geschlossener Helm mit Augenschlitz, Stirnreif und Nasenschutz; c = Kopfmitte."""
    c = Vector(c)
    sphere(name, c, r, m, sz=1.06, seg=22, olw=OLW_S * 1.2)
    for k in range(9):
        a = math.radians(-90 + (k - 4) * 14)
        box(f"{name}_schlitz{k}", c + Vector((math.cos(a) * r * 0.985, math.sin(a) * r * 0.985, 0.0)), (0.05 * r / 0.2, r * 0.3, r * 0.24), schlitz,
            rz=math.degrees(a), olw=0, shadow=False)
    torus(name + "_reif", c + Vector((0, 0, r * 0.3)), r * 0.985, r * 0.09, zier, n=30, k=8, olw=OLW_S * 0.7, shadow=False)
    box(name + "_nase", c + Vector((0, -r * 1.0, -r * 0.16)), (r * 0.2, r * 0.16, r * 0.92), zier, bev=0.01, olw=OLW_S * 0.7, shadow=False)


def dachplatte(x0, x1, y0, y1, zt, m="stone"):
    """Flache Dachflaeche innerhalb des Gesimses (sonst flimmern Wand- und Gesimsoberkante)."""
    box("dachplatte", ((x0 + x1) / 2, (y0 + y1) / 2, zt + 0.012), (x1 - x0 - 0.02, y1 - y0 - 0.02, 0.03), m, olw=OLW_S)


def busch_feder(name, c, s=1.0, farben=("roof_l", "flag", "flag")):
    """Wehender Helmbusch aus drei gezackten Federn, vom Punkt c nach Bild-rechts."""
    for j, (len_, hoch, br) in enumerate(((0.62, 0.42, 0.12), (0.86, 0.34, 0.14), (0.74, 0.16, 0.12))):
        n = 12; mitte = []
        for i in range(n + 1):
            t = i / n
            mitte.append((len_ * t, hoch * math.sin(math.pi * min(1.0, 0.72 * t + 0.02)) * 1.25 - 0.34 * t * t))
        ob, un = [], []
        for i, (u, v) in enumerate(mitte):
            a, b = mitte[max(0, i - 1)], mitte[min(n, i + 1)]
            L = math.hypot(b[0] - a[0], b[1] - a[1]); nu, nv = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
            w = br * math.sin(math.pi * (0.16 + 0.84 * i / n)) ** 0.8 * (1.0 if i % 2 else 0.8)
            ob.append((s * (u + nu * w), s * (v + nv * w))); un.append((s * (u - nu * w * 0.8), s * (v - nv * w * 0.8)))
        cam_prism(f"{name}{j}", Vector(c) + TO_CAM * 0.05 * (1 - j), un + ob[::-1], 0.03, farben[j], olw=OLW_S * 1.1)


def banner_wall(face, plane, u, z_top, w=0.34, h=0.7, m="flag", trim="gold", name="banner"):
    """Wie town_hall_anime.banner_wall, aber Saum und Stern ohne eigene Umrisslinie (die ragte ueber das Tuch hinaus)."""
    zu = z_top - h
    pts = [(u - w / 2, z_top), (u + w / 2, z_top), (u + w / 2, zu), (u, zu - 0.16), (u - w / 2, zu)]
    T.OPEN.append((face, plane, u - w / 2 - 0.08, u + w / 2 + 0.08, zu - 0.2, z_top + 0.08))
    with fx_layer(name, "front_cut", cloth="banner", amp=1.7):
        fprism(name, face, plane, pts, 0.04, m, off=0.03, olw=OLW_S)
        fprism(name + "_saum", face, plane, [(u - w / 2, zu), (u, zu - 0.16), (u + w / 2, zu), (u + w / 2, zu + 0.06), (u, zu - 0.1), (u - w / 2, zu + 0.06)],
               0.012, trim, off=0.07, olw=0, shadow=False)
        fprism(name + "_wappen", face, plane, [(u + px, z_top - h * 0.45 + pz) for px, pz in star_pts(0.115, 0.048, 4, 90)], 0.012, trim, off=0.07, olw=0, shadow=False)
    box(name + "_stange", fp(face, plane, u, z_top + 0.02, 0.08), fs(face, w + 0.12, 0.05, 0.05), trim, olw=OLW_S)


# ---------------------------------------------------------------- Heldenstatue
def held(name, c, s=1.0, koerper="stone", metall="stone", stoff="stone", zier="gold", klinge_m="steel", schild_f="flag", umhang="flag", kopf="busch",
         pose="hoch", dreh=-14.0, L=0.86, busch="flag", waffe=True):
    """Der Held: grosser Helmkopf, Harnisch, Schild links, Schwert rechts, wehender Umhang.
    pose 'hoch' (Schwert gereckt) | 'boden' (Schwert vor sich aufgesetzt) | 'reich' (offene Hand oben, fuer Planet/Licht).
    Gibt den Weltpunkt der Schwertspitze bzw. der erhobenen Hand zurueck. Hoehe Helm rund 1,2 * s."""
    block = vorn(c, "cam", s=s, dreh=dreh)
    with block:
        for sg in (-1, 1):
            lathe(f"{name}_bein{sg}", (sg * 0.115, 0, 0), [(0.105, 0), (0.115, 0.05), (0.09, 0.12), (0.1, 0.3)], koerper, n=14, olw=OLW_S * 1.2)
            sphere(f"{name}_fuss{sg}", (sg * 0.125, -0.075, 0.05), 0.105, koerper, sz=0.6, seg=14, olw=OLW_S * 1.2)
        lathe(name + "_rock", (0, 0, 0.23), [(0.27, 0), (0.25, 0.05), (0.19, 0.22)], stoff, n=20, olw=OLW_S * 1.2)
        torus(name + "_saum", (0, 0, 0.25), 0.262, 0.022, zier, n=28, k=8, olw=OLW_S * 0.7, shadow=False)
        lathe(name + "_brust", (0, 0, 0.43), [(0.18, 0), (0.185, 0.06), (0.245, 0.22), (0.23, 0.31), (0.1, 0.37)], metall, n=20, olw=OLW_S * 1.2)
        cyl(name + "_gurt", (0, 0, 0.42), 0.2, 0.07, zier, n=20, olw=OLW_S * 0.7)
        platte(name + "_stern", [(a, 0.63 + b) for a, b in star_pts(0.1, 0.04, 4, 90)], 0.03, zier, y=-0.225, olw=OLW_S * 0.6, shadow=False)
        for sg in (-1, 1):
            sphere(f"{name}_schulter{sg}", (sg * 0.265, 0, 0.73), 0.125, metall, sz=0.86, seg=16, olw=OLW_S * 1.2)
            torus(f"{name}_schulterband{sg}", (sg * 0.265, 0, 0.69), 0.118, 0.02, zier, n=22, k=6, olw=OLW_S * 0.6, shadow=False)
        helm_kopf(name + "_helm", (0, 0, 0.99), 0.205, metall, zier)
        if kopf == "krone":
            cyl(name + "_krone", (0, 0, 1.1), 0.178, 0.07, "gold", n=20, olw=OLW_S)
            for k in range(7):
                a = 2 * math.pi * k / 7 - math.pi / 2
                lathe(f"{name}_zacke{k}", (0.165 * math.cos(a), 0.165 * math.sin(a), 1.16), [(0.045, 0), (0, 0.13)], "gold", n=5, smooth=False, olw=OLW_S * 0.8)
            sphere(name + "_kronstein", (0, -0.185, 1.135), 0.032, "rot", seg=10, olw=OLW_S * 0.6, shadow=False)
        elif kopf == "spitz":
            lathe(name + "_spitze", (0, 0, 1.17), [(0.1, 0), (0.05, 0.08), (0, 0.32)], zier, n=12, olw=OLW_S)
        elif kopf == "strahlen":                      # goldenes Strahlendiadem
            for k in range(5):
                w = math.radians(-56 + 28 * k); h = 0.20 if k % 2 else 0.27; u, v = math.sin(w), math.cos(w)
                platte(f"{name}_sd{k}", [(0.19 * u - 0.036 * v, 1.0 + 0.19 * v + 0.036 * u), (0.19 * u + 0.036 * v, 1.0 + 0.19 * v - 0.036 * u), ((0.19 + h) * u, 1.0 + (0.19 + h) * v)], 0.03, "gold_l" if k % 2 else "gold", y=0.02)
        elif kopf == "kristall":
            for k, (x, h) in enumerate(((-0.11, 0.18), (0.0, 0.28), (0.11, 0.18))):
                crystal(f"{name}_kk{k}", (x, -0.02, 1.2), 0.05, 0.06, h, tilt=(0, x * 130, 0), shadow=False)
        else:
            for k in range(5):
                sphere(f"{name}_busch{k}", (0, -0.02 + 0.075 * k, 1.22 + (0.02, 0.06, 0.06, 0.02, -0.07)[k]), 0.08 - 0.006 * k, busch, seg=12, olw=OLW_S)
        # Schildarm (Bild rechts)
        rod(name + "_arm_l1", (0.28, 0, 0.7), (0.36, -0.06, 0.55), 0.068, koerper, n=12, olw=OLW_S * 1.1)
        with lokal((0.36, -0.2, 0.5), dreh=16):
            schild(name + "_schild", 0.56, feld=schild_f, rand=zier)
        # Schwertarm (Bild links)
        if pose == "boden":
            hand = Vector((-0.06, -0.3, 0.66))
            rod(name + "_arm_r1", (-0.28, 0, 0.7), (-0.32, -0.14, 0.55), 0.068, koerper, n=12, olw=OLW_S * 1.1)
            rod(name + "_arm_r2", (-0.32, -0.14, 0.55), hand, 0.062, koerper, n=12, olw=OLW_S * 1.1)
            sphere(name + "_ell", (-0.32, -0.14, 0.55), 0.072, metall, seg=12, olw=OLW_S)
            sphere(name + "_hand", hand, 0.078, metall, seg=14, olw=OLW_S * 1.1)
            with lokal((-0.06, -0.33, 0.52), kipp=180):
                schwert(name + "_schwert", 0.52, 0.066, m=klinge_m, parier=zier, knauf=zier)
            spitze = hand
        else:
            ell, hand = Vector((-0.45, -0.05, 0.76)), Vector((-0.47, -0.1, 1.02))
            rod(name + "_arm_r1", (-0.28, 0, 0.72), ell, 0.068, koerper, n=12, olw=OLW_S * 1.1)
            rod(name + "_arm_r2", ell, hand, 0.062, koerper, n=12, olw=OLW_S * 1.1)
            sphere(name + "_ell", ell, 0.074, metall, seg=12, olw=OLW_S)
            sphere(name + "_hand", hand, 0.08, metall, seg=14, olw=OLW_S * 1.1)
            spitze = hand + Vector((0, 0, 0.12))
            if waffe:
                with lokal(hand + Vector((0, -0.02, 0.13)), kipp=-7):
                    schwert(name + "_schwert", L, 0.07, m=klinge_m, parier=zier, knauf=zier)
                spitze = hand + Vector((-math.sin(math.radians(7)) * L, 0, 0.13 + math.cos(math.radians(7)) * L))
                funkel(hand + Vector((-0.06, 0, 0.55)), 0.17)
        if umhang:
            with fx_layer(name + "_umhang", "front_cut", cloth="banner", amp=1.5):
                pts = [(-0.24, 0.8), (0.24, 0.8), (0.34, 0.46), (0.42, 0.14), (0.27, 0.06), (0.13, 0.13), (0.0, 0.05), (-0.13, 0.13), (-0.27, 0.06), (-0.42, 0.14), (-0.34, 0.46)]
                platte(name + "_umhang", pts[::-1], 0.04, umhang, y=0.2)
                platte(name + "_umhangsaum", [(0.42, 0.14), (0.27, 0.06), (0.13, 0.13), (0.0, 0.05), (-0.13, 0.13), (-0.27, 0.06), (-0.42, 0.14),
                       (-0.405, 0.2), (-0.27, 0.12), (-0.13, 0.19), (0.0, 0.11), (0.13, 0.19), (0.27, 0.12), (0.405, 0.2)], 0.05, zier, y=0.2, olw=0)
    return block.M @ spitze


def podest(name, c, r=0.42, h=0.36, m="stone", rand="gold", n=8, tafel=True):
    """Statuensockel mit Stufe, Gesims und Wappentafel; gibt die Oberkante zurueck."""
    a0 = math.pi / n
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    lathe(name + "_stufe", c, [(r + 0.1, 0), (r + 0.1, 0.09)], "stone_d", n=n, a0=a0, smooth=False, olw=OLW_S * 1.2)
    lathe(name + "_block", (c[0], c[1], c[2] + 0.09), [(r * 0.94, 0), (r * 0.86, h - 0.16)], m, n=n, a0=a0, smooth=False)
    lathe(name + "_gesims", (c[0], c[1], c[2] + h - 0.08), [(r * 0.9, 0), (r, 0.05), (r, 0.09)], rand, n=n, a0=a0, smooth=False, olw=OLW_S * 1.2)
    if tafel:
        with vorn(Vector(c) + TO_CAM * (r * 0.9) + Vector((0, 0, h * 0.47))):
            platte(name + "_tafel", star_pts(0.1, 0.042, 4, 90), 0.03, rand if rand != m else "gold", y=0.04, shadow=False)
    return c[2] + h + 0.01


# ---------------------------------------------------------------- Labor
def kolben(name, c, r=0.45, hals=0.42, fuell=0.6, metall="gold", korken="wood", blasen=5, seed=1, glow="#FFD98C", dampf=True):
    """Grosser Rundkolben: Saft (PAL 'saft'), darueber helles Glas, Hals mit Metallring und Korken. c = tiefster Punkt.
    Gibt die Oberkante zurueck."""
    c = Vector(c); m = c + Vector((0, 0, r))
    rn = r * 0.3
    zs = 2 * fuell - 1
    a_s, a_n = math.degrees(math.asin(zs)), math.degrees(math.acos(rn / r))
    P = lambda a: (r * math.cos(math.radians(a)), r + r * math.sin(math.radians(a)))
    steps = lambda a, b, n: [a + (b - a) * i / n for i in range(n + 1)]
    lathe(name + "_saft", c, [(0, 0)] + [P(a) for a in steps(-80, a_s, 12)], "saft", n=36)
    lathe(name + "_glas", c, [P(a) for a in steps(a_s, a_n, 7)] + [(rn, r + r * math.sin(math.radians(a_n)) + hals)], "glas", n=36)
    torus(name + "_spiegel", c + Vector((0, 0, r + r * zs)), r * math.cos(math.radians(a_s)) + 0.004, 0.02, "saft_l", n=40, k=6, olw=0, shadow=False)
    zt = c.z + r + r * math.sin(math.radians(a_n)) + hals
    for k, dz in enumerate((-hals * 0.86, -0.05)):
        cyl(f"{name}_ring{k}", (c.x, c.y, zt + dz), rn * (1.16 if k == 0 else 1.32), 0.075, metall, n=22, olw=OLW_S)
    if korken:
        cyl(name + "_korken", (c.x, c.y, zt + 0.02), rn * 0.94, rn * 0.75, korken, r2=rn * 1.1, n=18, olw=OLW_S)
        zt += rn * 0.75
    q = m + CAMD * (r + 0.03)                      # Glanzbogen links oben, Blasen im Saft
    cr = arc(0, 0, r * 0.8, 112, 168, 10) + arc(0.0, 0, r * 0.66, 162, 118, 10)
    cam_prism(name + "_glanz", q, cr[::-1], 0.01, "wing", olw=0, shadow=False)
    cam_prism(name + "_glanz2", q, circle(-r * 0.6, -r * 0.02, r * 0.065, 12), 0.01, "wing", olw=0, shadow=False)
    rnd = random.Random(seed)
    for k in range(blasen):
        a = rnd.uniform(200, 340); d = r * rnd.uniform(0.15, 0.68)
        u, v = d * math.cos(math.radians(a)), d * math.sin(math.radians(a)) * 0.9 + r * max(0.0, zs) * 0.4
        cam_prism(f"{name}_blase{k}", q + CAMD * 0.01, circle(u, v, r * rnd.uniform(0.06, 0.12), 14), 0.01, "saft_l", olw=OLW_S * 0.5, shadow=False)
    GLOWS.append(dict(at=m + TO_CAM * r * 0.6, r=r * 1.5, color=glow))
    PARTS.append(dict(at=m + CAMD * r + Vector((0, 0, -r * 0.1)), w=r * 1.1, h=r * 1.1, n=5, period=2.6, kind="mote", color=glow))
    if dampf:
        PARTS.append(dict(at=Vector((c.x, c.y, zt + 0.25)), w=r * 0.6, h=0.6, n=3, period=2.8, kind="mote", color=glow))
    return zt


def rohrzug(name, pts, r=0.05, m="kupfer", flansch="gold"):
    """Rohrleitung ueber Eckpunkte mit runden Boegen und Flanschen an den Enden."""
    q = [Vector(p) for p in pts]
    for i in range(len(q) - 1):
        rod(f"{name}_{i}", q[i], q[i + 1], r, m, n=14, olw=OLW_S)
        if 0 < i:
            sphere(f"{name}_bogen{i}", q[i], r * 1.02, m, seg=14, olw=OLW_S)
    if flansch:
        for k, (a, b) in enumerate(((q[0], q[1]), (q[-1], q[-2]))):
            d = (b - a).normalized()
            rod(f"{name}_fl{k}", a, a + d * r * 0.9, r * 1.5, flansch, n=16, olw=OLW_S)


def kessel(name, c, r=0.2, h=0.36, m="kupfer", ring="gold", uhr=True, feuer=False):
    """Destillierkessel mit Haube und Druckanzeige; gibt den Punkt der Haubenspitze zurueck."""
    c = Vector(c)
    lathe(name, c, [(r * 0.7, 0), (r, h * 0.18), (r * 1.02, h * 0.7), (r * 0.9, h * 0.86)], m, n=24)
    lathe(name + "_haube", c + Vector((0, 0, h * 0.84)), [(r * 0.94, 0), (r * 0.8, r * 0.36), (r * 0.4, r * 0.7), (r * 0.24, r * 0.95), (r * 0.22, r * 1.3)], m, n=24, olw=OLW_S * 1.2)
    for z in (h * 0.2, h * 0.8):
        cyl(f"{name}_reif{z:.2f}", c + Vector((0, 0, z)), r * 1.05, 0.045, ring, n=24, olw=OLW_S * 0.8, shadow=False)
    if uhr:
        with vorn(c + TO_CAM * r * 0.96 + Vector((0, 0, h * 0.52))):
            scheibe(name + "_uhr", (0, 0, 0), r * 0.42, 0.04, ring, n=18)
            scheibe(name + "_uhrblatt", (0, 0, 0), r * 0.3, 0.05, "clockf", n=18, olw=0, shadow=False)
            box(name + "_zeiger", (r * 0.07, -0.056, r * 0.07), (r * 0.08, 0.01, r * 0.32), "rot", rot=(0, 40, 0), olw=0, shadow=False)
    return c + Vector((0, 0, h * 0.84 + r * 1.3))


def rad_pts(R, z=10, t=0.2):
    pts = []
    for k in range(z):
        for d, rr in ((-0.32, 1 - t), (-0.2, 1.0), (0.2, 1.0), (0.32, 1 - t)):
            a = 2 * math.pi * (k + d) / z
            pts.append((R * rr * math.cos(a), R * rr * math.sin(a)))
    return pts


def zahnrad(name, c, R=0.24, m="gold", nabe="iron", z=10, spin=16.0, lage="front"):
    """Drehendes Zahnrad, zur Kamera gerichtet (eigene Ebene)."""
    c = Vector(c)
    with fx_layer(name, lage, spin=spin, pivot=c):
        cam_prism(name, c, rad_pts(R, z), 0.06, m, olw=OLW_S * 1.2)
        cam_prism(name + "_ring", c + TO_CAM * 0.035, circle(0, 0, R * 0.6, 24), 0.03, nabe, olw=OLW_S * 0.7)
        for k in range(3):
            a = math.pi * k / 3
            p = [(math.cos(a) * R * 0.58, math.sin(a) * R * 0.58), (math.cos(a) * -R * 0.58, math.sin(a) * -R * 0.58)]
            n_ = (-math.sin(a) * R * 0.09, math.cos(a) * R * 0.09)
            cam_prism(f"{name}_sp{k}", c + TO_CAM * 0.06, [(p[0][0] - n_[0], p[0][1] - n_[1]), (p[0][0] + n_[0], p[0][1] + n_[1]),
                      (p[1][0] + n_[0], p[1][1] + n_[1]), (p[1][0] - n_[0], p[1][1] - n_[1])], 0.02, m, olw=0)
        cam_prism(name + "_nabe", c + TO_CAM * 0.08, circle(0, 0, R * 0.2, 16), 0.03, m, olw=OLW_S * 0.7)


def buecher(name, c, n=3, s=1.0, farben=("roof", "rot", "gold", "dome")):
    """Buecherstapel, leicht verdreht."""
    c = Vector(c)
    for k in range(n):
        z = c.z + (0.04 + 0.075 * k) * s
        rz = (8, -14, 22, -6)[k % 4]
        w = (0.27 - 0.02 * k) * s
        box(f"{name}_seiten{k}", (c.x, c.y, z), (w * 0.96, w * 0.72, 0.05 * s), "white", rz=rz, olw=0)
        for dz in (-0.029, 0.029):
            box(f"{name}_deckel{k}{dz}", (c.x, c.y, z + dz * s), (w, w * 0.78, 0.014 * s), farben[k % len(farben)], rz=rz, olw=OLW_S * 0.8, shadow=False)


def flaeschchen(name, c, s=1.0, m="crystal"):
    """Kleine Phiole."""
    c = Vector(c)
    lathe(name, c, [(0.05 * s, 0), (0.085 * s, 0.05 * s), (0.075 * s, 0.12 * s), (0.03 * s, 0.17 * s)], m, n=14, olw=OLW_S * 0.9)
    cyl(name + "_hals", c + Vector((0, 0, 0.16 * s)), 0.032 * s, 0.07 * s, "glas", n=10, olw=OLW_S * 0.7)
    cyl(name + "_korken", c + Vector((0, 0, 0.22 * s)), 0.035 * s, 0.04 * s, "wood", n=10, olw=OLW_S * 0.6)


def fernrohr(name, c, rz=-8.0, pitch=34.0, s=1.0, m="roof", band="gold", linse="glass_m"):
    """Teleskop auf Gabel, zielt nach +X (im Bild links) und nach oben."""
    with gezielt(c, rz=rz, pitch=pitch, s=s):
        lathe(name + "_rohr", (0, 0, -0.42), [(0.1, 0), (0.1, 0.3), (0.135, 0.31), (0.135, 0.66), (0.17, 0.67), (0.18, 1.0)], m, n=22)
        for z, r in ((-0.44, 0.12), (-0.13, 0.15), (0.24, 0.185), (0.55, 0.2)):
            cyl(f"{name}_band{z}", (0, 0, z), r, 0.055, band, n=22, olw=OLW_S, shadow=False)
        cyl(name + "_linse", (0, 0, 0.6), 0.155, 0.02, linse, n=22, olw=0, shadow=False)


def saeulen(name, orte, z, h, r=0.065, m="white", kopf="gold"):
    """Saeulen mit Basis und Kapitell an den Grundpunkten orte."""
    for k, q in enumerate(orte):
        cyl(f"{name}{k}_basis", (*q, z), r * 1.55, 0.07, kopf, n=14, olw=OLW_S)
        cyl(f"{name}{k}", (*q, z + 0.05), r, h - 0.12, m, n=14, r2=r * 0.9, olw=OLW_S * 1.1)
        cyl(f"{name}{k}_kopf", (*q, z + h - 0.09), r * 1.5, 0.09, kopf, n=14, olw=OLW_S)


def wolken(c, orte, back=True):
    """Ziehende Wolken als eigene Ebenen: orte = (rechts, hoch, Groesse, Weg px, Zeit s, davor?)."""
    for i, (du, dz, s_, mv, per, vor) in enumerate(orte):
        with fx_layer(f"wolke{i}", "front" if vor else "back", move=(mv, 0), period=per, phase=0.27 * i):
            cloud(f"wolke{i}", Vector(c) + R_SCR * du + Vector((0, 0, dz)) + TO_CAM * (0.55 if vor else -0.7), s_, seed=3 + i)


def gewitter(c, stab, ecken=(), s=0.5, breit=0.55, regen=(2.0, 2.4)):
    """Zwei Gewitterwolken ueber c, Blitze auf stab und die Ecken (Weltpunkte), Regen."""
    c = Vector(c)
    POINTS["stab"] = Vector(stab)
    bolts = []
    for i, du in enumerate((-breit, breit)):
        p = c + Vector((0, 0, 0.06 * i)) + R_SCR * du - TO_CAM * 0.2
        with fx_layer(f"gewitter{i}", "back", move=(5 if i == 0 else -5, 0), period=9.0 + 1.3 * i, phase=0.3 * i):
            bot = cloud(f"gewitter{i}", p, s, seed=11 + i, puffs=8)
        POINTS[f"w{i}"] = bot + R_SCR * (0.2 if i == 0 else -0.2) + TO_CAM * 0.1
        bolts.append(dict(a=f"w{i}", b="stab", layer=f"gewitter{i}"))
    for i, e in enumerate(ecken):
        POINTS[f"ecke{i}"] = Vector(e)
        bolts.append(dict(a=f"w{i % 2}", b=f"ecke{i}", layer=f"gewitter{i % 2}"))
    LIGHTNING.update(every=3.8, color="#C9F6FF", bolts=bolts)
    PARTS.append(dict(at=c - Vector((0, 0, regen[1] / 2)), w=regen[0], h=regen[1], n=14, period=1.1, kind="rain", color="#BFD9FF"))
