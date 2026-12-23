"""Gemeinsame Bauteile fuer Clanburg, Goldmine, Steinbruch, Holzfaellerlager, Holzlager und Steinlager
(Menschen, Anime-Look): Felsen, Staemme, Steinbloecke, Lore, Kran, Saege, Foerderrad, Baeume.

Baut auf militaer_teile.py (und damit town_hall_anime.py / gebaeude_anime.py) auf. Rendert selbst nichts.
"""
import math, os, random, sys

import bmesh
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from militaer_teile import *

BASE_PAL.update({
    "fels":      ("#A2978E", (0.60, 0.58, 0.82), 0, False),
    "rinde":     ("#8C5835", (0.60, 0.50, 0.64), 0, False),
    "schnitt":   ("#F0CB94", (0.74, 0.60, 0.70), 0, False),
    "kern":      ("#D29A5E", (0.72, 0.58, 0.68), 0, False),
    "block":     ("#DDD6CA", (0.64, 0.64, 0.88), 0, False),
    "block_l":   ("#EFEAE0", (0.68, 0.68, 0.90), 0, False),
    "seil":      ("#D9BE8E", (0.70, 0.60, 0.72), 0, False),
    "erde":      ("#B08A5E", (0.64, 0.56, 0.70), 0, False),
    "wasser":    ("#5FB8F0", (0.60, 0.72, 0.94), 0, False),
    "gischt":    ("#E9F8FF", None, 0, True),
})
UP = Vector((-0.5 / math.sqrt(2), -0.5 / math.sqrt(2), math.cos(math.radians(30))))   # Bild-oben senkrecht zur Blickrichtung
FELSEN = []           # Felsen der Stufe, fuer Adern und Kristalle auf der Oberflaeche


def misch(hexcol, ziel, t):
    a, b = (tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for h in (hexcol, ziel))
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def farbe(key, hexcol, tint=(0.62, 0.60, 0.84), hell=0.24, dunkel=0.16):
    """Grundton mit heller (key_l) und dunkler (key_d) Nebenfarbe."""
    PAL[key] = (hexcol, tint, 0, False)
    PAL[key + "_l"] = (misch(hexcol, "#FFFFFF", hell), tint, 0, False)
    PAL[key + "_d"] = (misch(hexcol, "#3A3048", dunkel), tint, 0, False)


def holzfarbe(rinde, schnitt, kern):
    for k, h in (("rinde", rinde), ("schnitt", schnitt), ("kern", kern)):
        PAL[k] = (h, PAL[k][1], 0, False)


def thema_farben(L):
    """Farben der Stufe (ART_STYLE 2.8)."""
    FELSEN.clear()
    farbe("fels", "#A2978E"); farbe("block", "#D6CEC1", (0.64, 0.64, 0.88))
    if L == 3:
        PAL["stone"] = ("#D9D4CC", (0.62, 0.62, 0.86), 0, False); farbe("fels", "#8F9099")
    elif L == 4:
        farbe("fels", "#8C94AE"); farbe("block", "#CFD5DE", (0.60, 0.68, 0.92))
    elif L == 5:
        PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False); farbe("fels", "#D8D1C8", (0.66, 0.64, 0.88)); farbe("block", "#ECE8E1", (0.68, 0.68, 0.90))
    elif L == 6:
        farbe("fels", "#C9CCDA", (0.66, 0.68, 0.92)); farbe("block", "#F0EEF6", (0.70, 0.72, 0.95))
    elif L == 7:
        sturm_pal(); farbe("fels", "#6F7899", (0.58, 0.60, 0.86)); farbe("block", "#8E97B5", (0.60, 0.62, 0.86)); holzfarbe("#5B5470", "#C9BEDC", "#9A8DB8")
    elif L == 8:
        sonne_pal(); farbe("fels", "#E0BC86", (0.72, 0.58, 0.74)); farbe("block", "#F0DDB6", (0.72, 0.62, 0.82)); holzfarbe("#B06E3A", "#FFE0A0", "#F0B04E")
    elif L == 9:
        kosmos_pal(); farbe("fels", "#7D70B4", (0.60, 0.56, 0.88)); farbe("block", "#DCD4F0", (0.66, 0.62, 0.92)); holzfarbe("#5A4A9C", "#E3D8FA", "#A78FE0")
    elif L == 10:
        PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False); farbe("fels", "#E9E6F1", (0.70, 0.70, 0.94)); farbe("block", "#F6F4FA", (0.72, 0.74, 0.96))
        holzfarbe("#E3DBCB", "#FFE9B4", "#F0BE4E")


def thema(L, s):
    """Farben und Sockel der Stufe; gibt die Oberkante des Sockels zurueck."""
    thema_farben(L)
    kw = {1: dict(h=0.13), 2: dict(h=0.16), 3: dict(h=0.17), 4: dict(h=0.13, tiers=2), 5: dict(h=0.14, tiers=2, trim="gold"),
          6: dict(h=0.14, tiers=2, trim="gold", curb="marble"), 7: dict(h=0.14, tiers=2), 8: dict(h=0.14, tiers=2, trim="gold"),
          9: dict(h=0.14, tiers=2, trim="gold"), 10: dict(h=0.15, tiers=2, trim="gold", curb="marble")}[L]
    return plinth(s=s, steps=None, path=None, shrink=0.18, **kw)


# ---------------------------------------------------------------- Fels
def fels(name, c, r, h, seed=1, oben=0.6, sx=1.0, sy=1.0, ton="fels", fx=False, unten=1.0, **kw):
    """Felsbrocken mit grossen ebenen Facetten in drei Toenen; c = Mitte unten."""
    rnd = random.Random(seed); bm = bmesh.new()
    for j, (z, q, k) in enumerate(((0.0, unten, 9), (0.34, 1.03, 8), (0.72, 0.5 + 0.5 * oben, 7), (1.0, oben * 0.72, 5))):
        for i in range(k):
            a = 2 * math.pi * (i + 0.5 * (j % 2) + rnd.uniform(-0.25, 0.25)) / k
            rr = r * q * rnd.uniform(0.88, 1.03)
            zz = 0.0 if j == 0 else h * (z + rnd.uniform(-0.09, 0.0 if j == 3 else 0.05))
            bm.verts.new((c[0] + rr * math.cos(a) * sx, c[1] + rr * math.sin(a) * sy, c[2] + zz))
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(15), verts=bm.verts[:], edges=bm.edges[:])
    ob = mk(name, bm, ton, smooth=False, fx=fx, **kw)
    for k in ("_l", "_d"):
        ob.data.materials.append(mat(ton + k))
    for p in ob.data.polygons:
        p.material_index = 1 if p.normal.z > 0.62 else (2 if rnd.random() < 0.34 else 0)
    FELSEN.append(ob)
    return ob


def berg(name, teile, z, **kw):
    """Mehrere Felsen: (x, y, Radius, Hoehe, seed[, Fusshoehe])."""
    return [fels(f"{name}{i}", (t[0], t[1], z + (t[5] if len(t) > 5 else 0.0)), t[2], t[3], seed=t[4], **kw) for i, t in enumerate(teile)]


def treffer(du, hoch, obs=None):
    """Punkt und Normale auf dem Fels, den man im Bild bei (du rechts, hoch ueber der Mitte) sieht; None = daneben."""
    best = None
    o = R_SCR * du + Vector((0, 0, hoch)) + CAMD * 20
    for ob in (obs or FELSEN):
        bv = BVHTree.FromPolygons([v.co.copy() for v in ob.data.vertices], [list(p.vertices) for p in ob.data.polygons])
        h = bv.ray_cast(o, -CAMD)
        if h[0] is not None and (best is None or h[3] < best[2]):
            best = (h[0], h[1], h[3])
    return best[:2] if best else None


def zacke(name, p, n, r, h, m, sides=5, **kw):
    """Spitzer Kristall oder Erzbrocken, waechst am Punkt p in Richtung n."""
    ob = lathe(name, (0, 0, 0), [(r * 0.8, -h * 0.15), (r, h * 0.3), (0, h)], m, n=sides, smooth=False, olw=OLW_S, **kw)
    ob.data.transform(Matrix.Translation(Vector(p)) @ Vector((0, 0, 1)).rotation_difference(Vector(n).normalized()).to_matrix().to_4x4())
    return ob


def ader(name, spots, m="gold", r=0.085, h=0.13, obs=None, glow=None, gross=1.0):
    """Erzadern oder Kristalle auf dem Fels: spots = (rechts, hoch, Groesse) in Bildlage."""
    for i, (du, hoch, k) in enumerate(spots):
        t = treffer(du, hoch, obs)
        if t is None:
            print(f"ADER {name}{i} trifft keinen Fels ({du}, {hoch})"); continue
        p, n = t; k *= gross
        seit = n.cross(UP).normalized() if abs(n.dot(UP)) < 0.95 else R_SCR
        for j, (a, b, q) in enumerate(((0, 0, 1.0), (0.13, 0.05, 0.68), (-0.11, -0.07, 0.6))):
            richt = (n + seit * a * 4 + UP * (0.35 + b * 2)).normalized()
            zacke(f"{name}{i}{j}", p + seit * a * k + n.cross(seit) * b * k, richt, r * k * q, h * k * q, m, shadow=False)
        if i % 2 == 0:
            twinkle(p + n * 0.1, 0.13, "#FFF3C4" if m.startswith("gold") else "#D9FBFF")
        if glow:
            GLOWS.append(dict(at=p + n * 0.1, r=0.26 * k, color=glow))


def kristallbund(name, c, s=1.0, m="crystal", n=5, glow="#8DEBFF", seed=1):
    """Kristallgruppe am Boden."""
    rnd = random.Random(seed); c = Vector(c)
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-0.3, 0.3); q = 0.0 if i == 0 else 1.0
        d = Vector((math.cos(a) * 0.55 * q, math.sin(a) * 0.55 * q, 1))
        zacke(f"{name}{i}", c + Vector((math.cos(a), math.sin(a), 0)) * 0.09 * s * q, d, 0.075 * s * (1.25 if i == 0 else 1), (0.42 if i == 0 else rnd.uniform(0.2, 0.3)) * s, m, sides=6, shadow=False)
    if glow:
        GLOWS.append(dict(at=c + Vector((0, 0, 0.2 * s)), r=0.36 * s, color=glow))
    twinkle(c + Vector((0, 0, 0.36 * s)), 0.14, "#D9FBFF")


# ---------------------------------------------------------------- Stollen, Gleis, Lore
def mundloch(name, plane, u, z, w, h, stein="stone_d", schluss=None, innen="dark", d=0.12, licht=True):
    """Gemauertes Mundloch (Rundbogen) auf der Flaeche x = plane."""
    r = w / 2; zc = z + h - r
    fprism(name + "_loch", 'x', plane, [(u - r, z), (u + r, z)] + arc(u, zc, r, 0, 180, 14), 0.03, innen, olw=0, shadow=False)
    for sg in (-1, 1):
        box(f"{name}_pf{sg}", fp('x', plane, u + sg * (r + 0.08), (z + zc) / 2, 0.06), fs('x', 0.17, zc - z, 0.16), stein, bev=0.02, olw=OLW_S * 1.2)
    arch_ring(name + "_bogen", 'x', plane, u, zc, r - 0.005, r + 0.17, stein, n=7, key=schluss, d=d + 0.02)
    if licht:
        grubenlicht(name, plane, u, z + h * 0.62)


def grubenlicht(name, plane, u, z):
    sphere(name + "_licht", fp('x', plane, u, z, 0.05), 0.055, "glass", seg=12, olw=OLW_S, shadow=False)
    GLOWS.append(dict(at=Vector(fp('x', plane, u, z, 0.1)), r=0.34, color="#FFC46B"))


def stollen(name, plane, u, z, w=0.6, h=0.7, holz="wood_d", beschlag=None):
    """Stolleneingang mit Holzausbau auf der Flaeche x = plane."""
    fprism(name + "_loch", 'x', plane, [(u - w / 2, z), (u + w / 2, z), (u + w / 2, z + h), (u - w / 2, z + h)], 0.02, "dark", olw=0, shadow=False)
    for sg in (-1, 1):
        box(f"{name}_innen{sg}", fp('x', plane, u + sg * w * 0.3, z + h * 0.42, 0.03), fs('x', 0.06, h * 0.84, 0.03), "leder", olw=0, shadow=False)
        box(f"{name}_st{sg}", fp('x', plane, u + sg * (w / 2 + 0.02), z + h / 2, 0.08), fs('x', 0.14, h, 0.2), holz, bev=0.02, olw=OLW_S * 1.2)
        rod(f"{name}_kopfband{sg}", fp('x', plane, u + sg * (w / 2 + 0.0), z + h * 0.66, 0.14), fp('x', plane, u + sg * w * 0.18, z + h, 0.14), 0.04, holz, n=6, olw=OLW_S)
        if beschlag:
            box(f"{name}_beschl{sg}", fp('x', plane, u + sg * (w / 2 + 0.02), z + h * 0.12, 0.085), fs('x', 0.17, 0.1, 0.22), beschlag, bev=0.01, olw=OLW_S)
    box(name + "_innen_o", fp('x', plane, u, z + h * 0.84, 0.03), fs('x', w * 0.62, 0.07, 0.03), "leder", olw=0, shadow=False)
    box(name + "_sturz", fp('x', plane, u, z + h + 0.06, 0.1), fs('x', w + 0.38, 0.16, 0.26), holz, bev=0.025, olw=OLW_S * 1.2)
    grubenlicht(name, plane, u, z + h * 0.6)


def gleis(name, x0, x1, y, z, spur=0.3, holz="wood_d", eisen="iron"):
    n = max(2, round((x1 - x0) / 0.17))
    for k in range(n):
        box(f"{name}_schw{k}", (x0 + (x1 - x0) * (k + 0.5) / n, y, z + 0.02), (0.08, spur + 0.16, 0.05), holz, olw=OLW_S * 0.8, shadow=False)
    for sg in (-1, 1):
        box(f"{name}_sch{sg}", ((x0 + x1) / 2, y + sg * spur / 2, z + 0.06), (x1 - x0, 0.045, 0.05), eisen, olw=OLW_S * 0.7, shadow=False)


def wagenrad(name, c, R, m="iron", nabe="gold", achse=(0, 1, 0), speichen=None):
    """Rad mit Achse entlang achse (+ = sichtbare Seite)."""
    c, a = Vector(c), Vector(achse).normalized()
    rod(name, c - a * 0.03, c + a * 0.03, R, m, n=16, olw=OLW_S)
    if speichen:
        rod(name + "_f", c + a * 0.03, c + a * 0.036, R * 0.76, speichen, n=16, olw=0, shadow=False)
    rod(name + "_n", c + a * 0.03, c + a * 0.055, R * 0.36, nabe, n=12, olw=OLW_S * 0.6, shadow=False)


def lore(name, c, rz=0.0, s=1.0, kasten="wood:planken", rand="iron", inhalt="gold", seed=1, rad="iron"):
    """Grubenwagen, faehrt entlang X; inhalt = 'gold', 'stein', 'holz', 'kristall' oder None."""
    with placed(c, rz, s):
        prism(name, (0, -0.21, 0), X, Z, (0, 1, 0), [(-0.22, 0.14), (0.22, 0.14), (0.31, 0.44), (-0.31, 0.44)], 0.42, kasten, olw=OLW_S * 1.2)
        box(name + "_rand", (0, 0, 0.44), (0.68, 0.48, 0.055), rand, bev=0.01, olw=OLW_S)
        box(name + "_rahmen", (0, 0, 0.13), (0.5, 0.36, 0.05), rand, olw=OLW_S)
        for sx in (-1, 1):
            for sy in (-1, 1):
                wagenrad(f"{name}_r{sx}{sy}", (sx * 0.16, sy * 0.21, 0.085), 0.085, rad)
        if inhalt == "gold":
            heap(name + "_gold", (0, 0, 0.45), 0.28, 0.24, seed=seed, n=13, gems=2, bars=0, tw=1, sy=0.72)
        elif inhalt == "stein":
            for i, (x, y, z, q, r_) in enumerate(((-0.13, -0.06, 0.5, 0.22, 8), (0.13, 0.05, 0.5, 0.2, -14), (0.0, 0.02, 0.66, 0.18, 24))):
                box(f"{name}_b{i}", (x, y, z), (q, q * 1.2, q * 0.8), ("block", "block_l", "block")[i], bev=0.02, rz=r_, olw=OLW_S)
        elif inhalt == "holz":
            for i, (y, z) in enumerate(((-0.12, 0.52), (0.0, 0.52), (0.12, 0.52), (-0.06, 0.62), (0.06, 0.62))):
                stamm(f"{name}_h{i}", (-0.34, y, z), (0.34, y, z), 0.062, enden=(1,))
        elif inhalt == "kristall":
            for i, (x, y, q) in enumerate(((0, 0, 1.0), (-0.15, 0.05, 0.75), (0.15, -0.03, 0.8), (0.02, 0.1, 0.7))):
                crystal(f"{name}_k{i}", (x, y, 0.5), 0.085 * q, 0.08, 0.3 * q, tilt=(0, x * 130, 0), shadow=False)
            GLOWS.append(dict(at=Vector((0, 0, 0.6)), r=0.34, color="#8DEBFF")); twinkle((0, 0, 0.78), 0.14, "#D9FBFF")


# ---------------------------------------------------------------- Holz
def stamm(name, a, b, r, enden=None, rinde="rinde", band=None):
    """Baumstamm mit heller Schnittflaeche an den sichtbaren Enden (enden: 1 = b, -1 = a; None = automatisch zur Kamera)."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    rod(name, a, b, r, rinde, n=12, olw=OLW_S * 1.1)
    for sg, e in ((1, b), (-1, a)):
        if (sg in enden) if enden is not None else (d * sg).dot(CAMD) > 0.12:
            v = d * sg
            rod(f"{name}_s{sg}", e, e + v * 0.012, r * 0.86, "schnitt", n=14, olw=0, shadow=False)
            rod(f"{name}_k{sg}", e, e + v * 0.018, r * 0.42, "kern", n=12, olw=0, shadow=False)
    for t in (band or ()):
        q = a + (b - a) * t
        rod(f"{name}_b{t}", q - d * 0.03, q + d * 0.03, r * 1.08, band_m[0], n=14, olw=OLW_S * 0.7, shadow=False)


band_m = ["iron"]     # Material der Stammbaender der Stufe


def stammstapel(name, c, rz=0.0, n=3, L=0.8, r=0.1, band=None, lagen=None):
    """Liegende Staemme, Laengsachse nach rz (0 = X), pyramidenfoermig gestapelt."""
    c = Vector(c); d = Vector((math.cos(math.radians(rz)), math.sin(math.radians(rz)), 0)); q = Vector((-d.y, d.x, 0))
    for lage in range(lagen or n):
        for i in range(n - lage):
            p = c + q * (i - (n - lage - 1) / 2) * r * 2.04 + Vector((0, 0, r + lage * r * 1.76))
            v = 0.05 * ((i * 7 + lage * 5) % 3 - 1)
            stamm(f"{name}{lage}{i}", p - d * (L / 2 + v), p + d * (L / 2 + v), r, band=band)
    return c.z + r * 2 + ((lagen or n) - 1) * r * 1.76


def holzregal(name, x0, x1, y0, y1, z0, spalten, reihen, r, band=None, luecken=()):
    """Regalfuellung: Staemme entlang X, Schnittflaechen nach +X (Lichtseite)."""
    dy = (y1 - y0) / spalten
    for j in range(reihen):
        for i in range(spalten):
            if (i, j) in luecken:
                continue
            y = y0 + dy * (i + 0.5); z = z0 + r + j * r * 2.03
            v = 0.045 * ((i * 5 + j * 3) % 4 - 1.5)
            stamm(f"{name}{j}_{i}", (x0, y, z), (x1 + v, y, z), r * (1.0 if (i + j) % 3 else 0.94), enden=(1,), band=band)
    return z0 + reihen * r * 2.03


def stumpf(name, c, r=0.16, h=0.2, beil=True, blatt="steel", stiel="wood"):
    """Baumstumpf mit Wurzeln, darin eine Axt."""
    c = Vector(c)
    lathe(name, c, [(r * 1.3, 0), (r * 1.02, h * 0.35), (r, h)], "rinde", n=12, olw=OLW_S * 1.2)
    cyl(name + "_s", c + Vector((0, 0, h)), r * 0.88, 0.012, "schnitt", n=16, olw=0, shadow=False); cyl(name + "_k", c + Vector((0, 0, h)), r * 0.42, 0.018, "kern", n=14, olw=0, shadow=False)
    if beil:
        with vorn(c + Vector((0, 0, h + 0.5)), kipp=180 - 28, s=0.72):
            with lokal((0, -0.03, 0)):
                axt(name + "_axt", L=0.68, m=stiel, blatt=blatt)


def tanne(name, c, s=1.0, dunkel="leaf_d", hell="leaf", lagen=3, wind=False, holz="rinde"):
    """Nadelbaum aus drei Kegeln; wind = eigene Ebene, bewegt sich."""
    c = Vector(c)
    cyl(name + "_stamm", c, 0.06 * s, 0.26 * s, holz, n=8, olw=OLW_S)
    with (fx_layer(name, "front_cut", cloth="bush", amp=1.4) if wind else T._nolayer()):
        for k in range(lagen):
            z = (0.18 + 0.3 * k) * s; r = (0.34 - 0.075 * k) * s
            lathe(f"{name}_{k}", c + Vector((0, 0, z)), [(r * 0.86, 0), (r, 0.05 * s), (r * 0.42, 0.3 * s), (0, 0.5 * s)], hell if k == lagen - 1 else dunkel, n=9, a0=0.3 * k, smooth=False, olw=OLW_S * 1.3)
    return c.z + (0.18 + 0.3 * (lagen - 1) + 0.5) * s


def laubbaum(name, c, s=1.0, tone=("leaf_d", "leaf", "leaf_l"), holz="rinde", h=0.5, wind=False, seed=2, frucht=None):
    """Baum mit Krone aus grossen Laubbaellen."""
    c = Vector(c); rnd = random.Random(seed); m = c + Vector((0, 0, (h + 0.24) * s))
    lathe(name + "_stamm", c, [(0.13 * s, 0), (0.075 * s, 0.14 * s), (0.065 * s, (h + 0.1) * s)], holz, n=10, olw=OLW_S * 1.2)
    for sg in (-1, 1):
        rod(f"{name}_ast{sg}", c + Vector((0, 0, h * 0.6 * s)), m + R_SCR * 0.2 * sg * s, 0.035 * s, holz, n=8, olw=OLW_S)
    with (fx_layer(name, "front_cut", cloth="bush", amp=1.6) if wind else T._nolayer()):
        for i, (du, dv, dz, r, t) in enumerate(((0, -0.12, 0.05, 0.3, 0), (-0.26, 0.0, -0.04, 0.22, 0), (0.27, 0.0, -0.05, 0.22, 0), (-0.13, 0.12, 0.08, 0.23, 1), (0.16, 0.1, 0.09, 0.22, 1),
                                               (0.0, 0.0, 0.26, 0.24, 1), (-0.05, 0.18, 0.27, 0.13, 2), (-0.22, 0.12, 0.14, 0.1, 2))):
            sphere(f"{name}_k{i}", m + (R_SCR * du + TO_CAM * dv + Vector((0, 0, dz))) * s, r * s * rnd.uniform(0.95, 1.06), tone[t], sz=0.92, seg=16, olw=OLW_S * 1.2, shadow=False)
        for i, (du, dz) in enumerate(((-0.2, 0.02), (0.08, 0.02), (0.26, 0.08), (0.02, 0.3)) if frucht else ()):
            sphere(f"{name}_f{i}", m + (R_SCR * du + TO_CAM * 0.32 + Vector((0, 0, dz))) * s, 0.05 * s, frucht, seg=10, olw=OLW_S, shadow=False)
    return m


# ---------------------------------------------------------------- Stein
def blockstapel(name, c, nx, ny, nz, s=(0.3, 0.3, 0.2), rz=0.0, pyr=True, kante=None, weg=()):
    """Behauene Steinbloecke, Lage fuer Lage; pyr = jede Lage einen Block schmaler. Gibt die Oberkante zurueck."""
    with placed(c, rz):
        for k in range(nz):
            ax, ay = (nx - k, ny - k) if pyr else (nx, ny)
            for i in range(max(1, ax)):
                for j in range(max(1, ay)):
                    if (i, j, k) in weg:
                        continue
                    q = ((i - (max(1, ax) - 1) / 2) * (s[0] + 0.02), (j - (max(1, ay) - 1) / 2) * (s[1] + 0.02), s[2] * (k + 0.5) + 0.012 * k)
                    box(f"{name}{k}{i}{j}", q, s, ("block", "block_l", "block", "block_d")[(i * 3 + j * 5 + k * 2) % 4], bev=0.022, olw=OLW_S * 1.1)
                    if kante:
                        box(f"{name}{k}{i}{j}g", (q[0], q[1], q[2]), (s[0] + 0.012, s[1] + 0.012, 0.045), kante, olw=0, shadow=False)
    return c[2] + nz * (s[2] + 0.012)


# ---------------------------------------------------------------- Maschinen
def kam_prism(name, c, pts, d, m, **kw):
    """Flache Form genau senkrecht zur Blickrichtung: Kreise bleiben im Bild rund (fuer drehende Teile)."""
    return prism(name, Vector(c) - CAMD * (d / 2), R_SCR, UP, CAMD, pts, d, m, **kw)


def saege(name, c, R=0.36, m="steel", nabe="gold", ring="iron", spin=70.0, z=18, stern=None):
    """Kreissaegeblatt, dreht sich (eigene Ebene)."""
    c = Vector(c); pts = []
    for k in range(z):
        for t, q in ((0.0, 0.86), (0.55, 1.0), (0.62, 0.86)):
            a = 2 * math.pi * (k + t) / z
            pts.append((R * q * math.cos(a), R * q * math.sin(a)))
    with fx_layer(name, "front", spin=spin, pivot=c):
        kam_prism(name, c, pts, 0.04, m, olw=OLW_S * 1.2)
        kam_prism(name + "_ring", c + CAMD * 0.03, circle(0, 0, R * 0.44, 26), 0.03, ring, olw=OLW_S * 0.8)
        for k in range(3):
            a = 2 * math.pi * k / 3
            kam_prism(f"{name}_loch{k}", c + CAMD * 0.03, circle(R * 0.65 * math.cos(a), R * 0.65 * math.sin(a), R * 0.08, 14), 0.012, ring, olw=0)
        kam_prism(name + "_nabe", c + CAMD * 0.06, star_pts(R * 0.34, R * 0.15, stern, 90) if stern else circle(0, 0, R * 0.2, 16), 0.03, nabe, olw=OLW_S * 0.7)
    twinkle(c + CAMD * 0.1 + R_SCR * R * -0.6 + UP * R * 0.5, 0.15)


def seilrad(name, c, R=0.3, m="wood", nabe="iron", spin=26.0, speichen=3, lage="front"):
    """Speichenrad (Foerderrad), dreht sich."""
    c = Vector(c)
    with fx_layer(name, lage, spin=spin, pivot=c):
        for k in range(speichen):
            a = math.pi * k / speichen; e = R_SCR * math.cos(a) * R + UP * math.sin(a) * R
            rod(f"{name}_sp{k}", c - e, c + e, R * 0.085, m, n=8, olw=OLW_S * 0.9)
        n = 28
        q = [c + R_SCR * R * math.cos(2 * math.pi * i / n) + UP * R * math.sin(2 * math.pi * i / n) for i in range(n)]
        for i in range(n):
            rod(f"{name}_kr{i}", q[i], q[(i + 1) % n], R * 0.13, m, n=8, olw=OLW_S * 1.1)
        kam_prism(name + "_nabe", c + CAMD * R * 0.12, circle(0, 0, R * 0.25, 18), 0.05, nabe, olw=OLW_S * 0.8)


def wasserrad(name, c, R=0.42, m="wood", nabe="iron", spin=-22.0, z=10):
    """Muehlrad mit Schaufeln."""
    c = Vector(c)
    with fx_layer(name, "front", spin=spin, pivot=c):
        for k in range(z):
            a = 2 * math.pi * k / z; e = R_SCR * math.cos(a) + UP * math.sin(a); t = UP * math.cos(a) - R_SCR * math.sin(a)
            q = [e * R * 0.7 - t * 0.02, e * R * 0.7 + t * 0.02, e * R * 1.12 + t * 0.035, e * R * 1.12 - t * 0.035]
            kam_prism(f"{name}_sf{k}", c, [(p.dot(R_SCR), p.dot(UP)) for p in q], 0.1, "wood_d", olw=OLW_S)
        n = 30
        q = [c + (R_SCR * math.cos(2 * math.pi * i / n) + UP * math.sin(2 * math.pi * i / n)) * R * 0.86 for i in range(n)]
        for i in range(n):
            rod(f"{name}_kr{i}", q[i], q[(i + 1) % n], 0.045, m, n=8, olw=OLW_S)
        for k in range(z // 2):
            a = 2 * math.pi * k / z; e = (R_SCR * math.cos(a) + UP * math.sin(a)) * R * 0.84
            rod(f"{name}_sp{k}", c - e, c + e, 0.03, m, n=8, olw=OLW_S * 0.8)
        kam_prism(name + "_nabe", c + CAMD * 0.08, circle(0, 0, R * 0.2, 18), 0.06, nabe, olw=OLW_S)


def foerderturm(name, c, h, b=0.26, holz="wood_d", rad="wood", nabe="iron", R=0.3, dach="roof", spin=26.0, tip="gold"):
    """Foerdergeruest: vier schraege Beine, Verstrebung, grosses Rad; gibt die Oberkante zurueck."""
    c = Vector(c); o = c + Vector((0, 0, h))
    ecken = [Vector((sx, sy, 0)) for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    for i, e in enumerate(ecken):
        rod(f"{name}_bein{i}", c + e * b, o + e * b * 0.42, 0.045, holz, n=8, olw=OLW_S * 1.1)
    for zt in (0.36, 0.7):
        q = [c + e * b * (1 - 0.58 * zt) + Vector((0, 0, h * zt)) for e in ecken]
        for i in range(4):
            rod(f"{name}_r{zt}{i}", q[i], q[(i + 1) % 4], 0.03, holz, n=6, olw=OLW_S)
    for i, j in ((0, 1), (3, 0)):
        rod(f"{name}_kreuz{i}", c + ecken[i] * b * 0.98, c + ecken[j] * b * 0.8 + Vector((0, 0, h * 0.36)), 0.026, holz, n=6, olw=OLW_S)
    box(name + "_kopf", o + Vector((0, 0, 0.03)), (b * 1.3, b * 1.3, 0.08), holz, bev=0.02, olw=OLW_S)
    m = o + Vector((0, 0, 0.05 + R * 0.2)) + TO_CAM * 0.24
    seilrad(name + "_rad", m, R, rad, nabe, spin)
    if dach:
        for sg in (-1, 1):
            box(f"{name}_dst{sg}", o + R_SCR * sg * 0.12 + Vector((0, 0, R * 0.6)), (0.05, 0.05, R * 1.2), holz, olw=OLW_S)
        cone_roof(name + "_dach", (o.x, o.y, o.z + R * 1.12), 0.34, 0.3, dach, rows=1, n=4, a0=math.pi / 4, tip=tip)
        return o.z + R * 1.12 + 0.36
    return m.z + R


def kran(name, c, h, d, L, last, m="wood_d", seil="seil", eisen="iron", steig=0.3, r=0.06, tief=0.7, gewicht="stone_d", period=3.6):
    """Drehkran: Mast, Ausleger in Richtung d (waagrecht), Seil; last(p) baut die pendelnde Last unter p. Gibt die Mastspitze zurueck."""
    c = Vector(c); d = Vector((d[0], d[1], 0)).normalized(); top = c + Vector((0, 0, h)); k = c + Vector((0, 0, h * 0.68))
    tip = k + d * L + Vector((0, 0, L * steig)); heck = k - d * L * 0.36 - Vector((0, 0, L * steig * 0.36))
    cyl(name + "_fuss", c, r * 2.6, 0.1, eisen, n=16, olw=OLW_S)
    rod(name + "_mast", c, top, r, m, n=10, olw=OLW_S * 1.2); sphere(name + "_knauf", top, r * 1.3, eisen, seg=12, olw=OLW_S)
    rod(name + "_arm", heck, tip, r * 0.86, m, n=10, olw=OLW_S * 1.2)
    rod(name + "_strebe", c + Vector((0, 0, h * 0.3)), k + d * L * 0.46 + Vector((0, 0, L * steig * 0.46)), r * 0.7, m, n=8, olw=OLW_S)
    for i, e in enumerate((tip, heck)):
        rod(f"{name}_spann{i}", top, e, 0.022, seil, n=6, olw=OLW_S * 0.8, shadow=False)
    if gewicht:
        box(name + "_gewicht", heck - Vector((0, 0, 0.12)), (0.2, 0.2, 0.22), gewicht, bev=0.02, olw=OLW_S)
    cyl(name + "_ring", k - Vector((0, 0, 0.06)), r * 1.6, 0.12, eisen, n=14, olw=OLW_S)
    sphere(name + "_rolle", tip, r * 1.25, eisen, seg=12, olw=OLW_S)
    p = tip - Vector((0, 0, tief))
    with fx_layer(name + "_last", "front_cut", swing=3.0, period=period, pivot=tip):
        rod(name + "_seil", tip, p, 0.022, seil, n=6, olw=OLW_S * 0.8)
        last(p)
    return top


def blocklast(s=0.3, m="block_l", seil="seil", haken="iron"):
    """Steinblock im Seilgeschirr (fuer kran)."""
    def bau(p):
        z = p.z - 0.2 - s * 0.4
        sphere("haken", p, 0.045, haken, seg=10, olw=OLW_S)
        for i, (x, y) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            rod(f"geschirr{i}", p, (p.x + x * s * 0.42, p.y + y * s * 0.42, z + s * 0.4), 0.018, seil, n=6, olw=OLW_S * 0.7)
        box("last", (p.x, p.y, z), (s, s, s * 0.8), m, bev=0.025, olw=OLW_S * 1.2)
        for a in ("x", "y"):
            box("lastband" + a, (p.x, p.y, z), (s + 0.02, 0.05, s * 0.8 + 0.02) if a == "x" else (0.05, s + 0.02, s * 0.8 + 0.02), seil, olw=0, shadow=False)
    return bau


def stammlast(L=0.5, r=0.075, n=3, seil="seil"):
    """Bund Staemme im Seil (fuer kran)."""
    def bau(p):
        z = p.z - 0.24
        for i, (dy, dz) in enumerate(((-0.5, 0), (0.5, 0), (0, 0.88))[:n]):
            q = Vector((p.x, p.y + dy * r * 2, z - r + dz * r * 2))
            stamm(f"laststamm{i}", q - Vector((L / 2, 0, 0)), q + Vector((L / 2, 0, 0)), r, enden=(1,))
        for sg in (-1, 1):
            rod(f"lastseil{sg}", p, (p.x + sg * L * 0.28, p.y, z + r * 1.6), 0.018, seil, n=6, olw=OLW_S * 0.7)
    return bau


# ---------------------------------------------------------------- Themen-Bausteine
def zauberring(name, m, R, r=0.036, stoff="gold", tilt=(16, -11, 0), n=4, farbe="#FFFFFF", kind="star", period=6.0, dot=0.12, move=-2, lagen="front"):
    """Schwebender Ring um m (vorn und hinten als Ebene) mit kreisenden Lichtern."""
    m = Vector(m)
    for part in ("back", "front"):
        with fx_layer(f"{name}_{part}", part, move=(0, move), period=4.4, phase=0.2):
            torus(f"{name}_{part}", m, R, r, stoff, rot=tilt, olw=OLW_S, fx=True, shadow=False, part=part)
    rm = Euler([math.radians(x) for x in tilt]).to_matrix()
    if n:
        ORBITS.append(dict(c=m, u=rm @ Vector((R, 0, 0)), v=rm @ Vector((0, R, 0)), n=n, period=period, r=dot, color=farbe, kind=kind))


def mond(p, R=0.3):
    with fx_layer("mond", "back", move=(0, -4), period=6.0, phase=0.5):
        crescent("mond", p, R)


def planet(name, m, R, stoff="planet", ring="gold", sterne=2):
    """Schwebender Planet mit Ring."""
    m = Vector(m)
    with fx_layer(name, "front", move=(0, -3), period=5.0, phase=0.1):
        sphere(name, m, R, stoff, seg=28, olw=OLW_S * 1.2, fx=True)
        for k, (dz, q) in enumerate(((0.32, 0.95), (-0.28, 0.965))):
            cyl(f"{name}_band{k}", m + Vector((0, 0, dz * R - 0.03)), R * q, R * 0.16, "wing_s" if k else "roof_l", n=30, olw=0, fx=True)
    zauberring(name + "_ring", m, R * 1.65, R * 0.09, ring, tilt=(20, -14, 0), n=sterne, farbe="#FFE9A6", move=-3)


def schwebefels(name, c, r, tiefe, seed=5, gras="leaf"):
    """Fels einer schwebenden Insel (im fx_layer-Block); c = Oberkante Mitte."""
    ob = lathe(name + "_fels", c, [(0.0, -tiefe), (r * 0.24, -tiefe * 0.76), (r * 0.55, -tiefe * 0.42), (r * 0.96, -0.1), (r, 0.0)], "fels", n=10, smooth=False, olw=OLW, fx=True)
    rnd = random.Random(seed)
    for k in ("fels_l", "fels_d"):
        ob.data.materials.append(mat(k))
    for p in ob.data.polygons:
        p.material_index = 2 if rnd.random() < 0.35 else 0
    if gras:
        cyl(name + "_gras", (c[0], c[1], c[2] - 0.03), r * 1.04, 0.09, gras, n=20, olw=OLW_S, fx=True)


def goettlich(c, z_fluegel, z_krone, off=0.4, span=1.0, k=0.62, schein=0.42):
    """Kristallkrone, Heiligenschein und Fluegel (Stufe 10)."""
    top = crystal_crown("krone", (c[0], c[1], z_krone), k=k, main=0.72)
    halo((c[0], c[1], z_krone + 0.78 * k), schein, r=0.036)
    wings((c[0], c[1], z_fluegel), off, span)
    PARTS.append(dict(at=Vector((c[0], c[1], z_fluegel + 0.1)), w=2.2, h=2.0, n=4, period=7.0, kind="feather", color="#FFFFFF"))
    PARTS.append(dict(at=Vector((c[0], c[1], z_krone + 0.3)), w=1.1, h=1.2, n=5, period=3.6, kind="star", color="#E8FCFF"))
    return top


def zaun(name, a, b, z, n=4, h=0.26, m="wood", post="wood_d"):
    a, b = Vector((*a, z)), Vector((*b, z))
    for k in range(n):
        q = a + (b - a) * k / (n - 1)
        rod(f"{name}_p{k}", q, q + Vector((0, 0, h)), 0.035, post, n=8, olw=OLW_S)
    for t in (0.45, 0.82):
        rod(f"{name}_l{t}", a + Vector((0, 0, h * t)), b + Vector((0, 0, h * t)), 0.024, m, n=6, olw=OLW_S, shadow=False)


def spitzhacke(name, c, kipp=20, s=1.0, ansicht="cam", stiel="wood", kopf="steel"):
    with vorn(c, ansicht, s=s, kipp=kipp):
        cyl(name + "_stiel", (0, 0, 0), 0.028, 0.5, stiel, n=8, olw=OLW_S)
        pts = [(-0.25, 0.4), (-0.12, 0.5), (0.0, 0.53), (0.12, 0.5), (0.25, 0.4), (0.1, 0.44), (0.0, 0.455), (-0.1, 0.44)]
        platte(name + "_kopf", pts[::-1], 0.055, kopf, y=0.027)
