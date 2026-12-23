"""Menschen-Gebaeude im Anime-Look (Goldtresor, Wachturm), je 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python gebaeude_anime.py -- <typ> <stufen> <out_dir> [res] [tag] [nur_ebene]
  z. B.  ... -- storage_gold 1,2,3 C:/tmp/geb 2560 v01

Bausteine, Kamera, Massstab, Farben und Effekt-Ebenen kommen aus town_hall_anime.py (gleiche Leinwand,
45,25 px je Kachel). Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (immer kleiner als das Rathaus derselben Stufe),
2.8 (jede Stufe im Thema der Rathausstufe).

Goldtresor (3 x 3 Kacheln): Schatztruhe / Tresorraum mit runder Stahltuer, das Gold ist immer zu sehen.
Wachturm (2 x 2 Kacheln): schlanker Turm, oben Ausguck mit Waffe (Balliste, Kristall, Blitzspule, Sonnenspiegel).
"""
import math, os, random, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Euler, Matrix, Vector
import town_hall_anime as T
from town_hall_anime import *

ARGV = sys.argv[sys.argv.index("--") + 1:]
TYP = ARGV[0]
T.OUT = ARGV[2]
T.RES = int(ARGV[3]) if len(ARGV) > 3 else 1024
T.TAG = ARGV[4] if len(ARGV) > 4 else "v01"
T.ONLY = ARGV[5] if len(ARGV) > 5 else ""

BASE_PAL.update({
    "sack":   ("#D8B98C", (0.70, 0.58, 0.72), 0, False),
    "coin":   ("#FFD257", (0.88, 0.64, 0.46), 1.0, False),
    "rot":    ("#E2574C", (0.66, 0.48, 0.70), 0, False),
    "flamme": ("#FF9A2E", None, 0, True),
    "flamme_l": ("#FFE07A", None, 0, True),
})
T.SHINY = T.SHINY + ("coin",)


# ---------------------------------------------------------------- Helfer
class placed:
    """Baut die Teile im with-Block um den Ursprung und setzt sie danach an ihren Platz (Drehung rz, Massstab s)."""

    def __init__(self, c, rz=0.0, s=1.0):
        self.M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Scale(s, 4)

    def __enter__(self):
        self.old = set(bpy.data.objects.keys()); self.n = (len(TWINKLES), len(GLOWS))
        return self

    def __exit__(self, *a):
        for ob in bpy.data.objects:
            if ob.name not in self.old and ob.type == 'MESH':
                ob.data.transform(self.M)
        for reg, k in ((TWINKLES, self.n[0]), (GLOWS, self.n[1])):
            for e in reg[k:]:
                e["at"] = self.M @ e["at"]


def disc(name, p, n, r, h, m, **kw):
    n = Vector(n).normalized()
    kw.setdefault("olw", OLW_S * 0.8)
    return rod(name, Vector(p), Vector(p) + n * h, r, m, n=14, **kw)


def ground_coins(name, spots, z, r=0.075):
    for i, (x, y) in enumerate(spots):
        disc(f"{name}{i}", (x, y, z), (0.1 * (i % 3 - 1), 0.12 * (i % 2), 1), r, 0.03, "coin" if i % 2 else "gold", shadow=False)


def heap(name, c, R, h, seed=1, n=20, gems=2, bars=2, tw=2, sy=1.0):
    """Goldberg: gewoelbter Koerper, darauf einzelne Muenzen, Barren und Edelsteine (nur zur Kamera hin)."""
    rnd = random.Random(seed)
    prof = [(1.0, 0.0), (0.95, 0.2), (0.76, 0.52), (0.48, 0.8), (0.2, 0.95), (0.0, 1.0)]
    ob = lathe(name, (0, 0, 0), [(r * R, z * h) for r, z in prof], "gold", n=20, olw=OLW_S * 1.3)
    ob.data.transform(Matrix.Translation(Vector(c)) @ Matrix.Diagonal((1.0, sy, 1.0, 1.0)))

    def at(a, t):
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            if r1 <= t <= r0:
                f = (r0 - t) / max(1e-6, r0 - r1); z = z0 + (z1 - z0) * f
                nrm = Vector((math.cos(a) * (z1 - z0) * h, math.sin(a) * (z1 - z0) * h, (r0 - r1) * R)).normalized()
                return Vector((c[0] + t * R * math.cos(a), c[1] + t * R * sy * math.sin(a), c[2] + z * h)), nrm
        return Vector((c[0], c[1], c[2] + h)), Vector((0, 0, 1))
    for i in range(n):
        a = math.radians(45 + (i * 137.5 % 230) - 115); t = 0.12 + 0.84 * ((i + 0.5) / n) ** 0.7
        p, nrm = at(a, t)
        nrm = (nrm + Vector((rnd.uniform(-.35, .35), rnd.uniform(-.35, .35), rnd.uniform(0, .3)))).normalized()
        disc(f"{name}_m{i}", p - nrm * 0.012, nrm, rnd.uniform(0.066, 0.082), 0.04, ("coin", "gold_l", "gold")[i % 3], shadow=False)
    for i in range(bars):
        a = math.radians(45 + (-38, 40, 4)[i % 3]); p, nrm = at(a, 0.5 + 0.1 * (i % 2))
        with placed(p + nrm * 0.03, rz=(-30, 55, 10)[i % 3]):
            bar(f"{name}_b{i}", (0, 0, 0))
    for i in range(gems):
        a = math.radians(45 + (14, -58, 62, -20)[i % 4]); p, nrm = at(a, (0.42, 0.66, 0.7, 0.25)[i % 4])
        lathe(f"{name}_j{i}", p - nrm * 0.02, [(0.0, -0.04), (0.07, 0.03), (0.045, 0.085), (0.0, 0.09)],
              ("crystal", "rot", "roof_l", "crystal")[i % 4], n=6, smooth=False, olw=OLW_S * 0.8, shadow=False)
    for i in range(tw):
        a = math.radians(45 + (-30, 35, 0)[i % 3]); p, _ = at(a, (0.35, 0.6, 0.1)[i % 3])
        twinkle(p, 0.15, "#FFF3C4")


def bar(name, c, m="gold_l"):
    """Goldbarren (Trapez), Mitte unten = c."""
    pts = [(-0.085, 0), (0.085, 0), (0.055, 0.09), (-0.055, 0.09)]
    prism(name, (c[0] - 0.15, c[1], c[2]), (0, 1, 0), (0, 0, 1), (1, 0, 0), pts, 0.30, m, olw=OLW_S * 0.9, smooth=False)


def bar_stack(name, c, rz=0.0, rows=3, s=1.0):
    with placed(c, rz, s):
        for r in range(rows):
            for k in range(rows - r):
                bar(f"{name}{r}{k}", (0, (k - (rows - r - 1) / 2) * 0.185, r * 0.095), "gold_l" if (r + k) % 2 else "gold")
        twinkle((0.1, 0.0, rows * 0.095), 0.13, "#FFF3C4")


def sack(name, c, s=1.0, coin=True):
    """Geldsack mit Schnur und Muenzzeichen."""
    with placed(c, 0, s):
        lathe(name, (0, 0, 0), [(0.10, 0), (0.17, 0.05), (0.18, 0.13), (0.12, 0.23), (0.05, 0.27), (0.09, 0.34), (0.0, 0.335)], "sack",
              n=16, olw=OLW_S)
        torus(name + "_schnur", (0, 0, 0.268), 0.052, 0.018, "gold", n=16, k=6, olw=None, shadow=False)
        if coin:
            d = Vector((0.7, 0.7, 0.1)).normalized()
            disc(name + "_zeichen", d * 0.165 + Vector((0, 0, 0.12)), d, 0.07, 0.025, "coin", shadow=False)


def chest(name, c, rz=0.0, s=1.0, wood="wood", metal="iron", seed=3):
    """Offene Schatztruhe voller Gold; Vorderseite zeigt nach +X."""
    with placed(c, rz, s):
        box(name, (0, 0, 0.14), (0.36, 0.58, 0.28), wood + ":planken", bev=0.015, olw=OLW_S)
        for y in (-0.2, 0.2):
            box(f"{name}_band{y}", (0, y, 0.14), (0.385, 0.06, 0.29), metal, olw=OLW_S * 0.7, shadow=False)
        box(name + "_schloss", (0.19, 0, 0.2), (0.04, 0.12, 0.12), "gold", bev=0.01, olw=OLW_S)
        # Deckel, nach hinten aufgeklappt
        pts = [(-0.18, 0.0)] + [(-0.18 * math.cos(math.pi * i / 8), 0.17 * math.sin(math.pi * i / 8)) for i in range(1, 8)] + [(0.18, 0.0)]
        t = math.radians(68); U = Vector((math.cos(t), 0, math.sin(t))); V = Vector((-math.sin(t), 0, math.cos(t)))
        O = Vector((-0.17, -0.29, 0.28)) + U * 0.18
        prism(name + "_deckel", O, U, V, (0, 1, 0), pts, 0.58, wood, olw=OLW_S)
        for y in (-0.2, 0.2):
            prism(f"{name}_dband{y}", O + Vector((0, 0.26 + y, 0)) - V * 0.005, U, V, (0, 1, 0), [(u * 1.06, v * 1.07) for u, v in pts], 0.06, metal,
                  olw=OLW_S * 0.7, shadow=False)
        heap(name + "_gold", (0.0, 0, 0.25), 0.2, 0.17, seed=seed, n=9, gems=1, bars=0, tw=1, sy=1.4)


def vault(name, face, plane, u, z, r, ring="steel", leaf="iron", hub="gold", bolts=10, bolt="gold", frame=None):
    """Runde Tresortuer mit Riegelkranz und Drehrad auf einer Wand."""
    OPEN.append((face, plane, u - r - 0.12, u + r + 0.12, z - r - 0.12, z + r + 0.12))
    if frame:
        fprism(name + "_rahmen", face, plane, circle(u, z, r + 0.09, 36), 0.05, frame, olw=OLW)
    fprism(name + "_ring", face, plane, circle(u, z, r, 36), 0.10, ring, olw=OLW)
    fprism(name + "_blatt", face, plane, circle(u, z, r * 0.78, 32), 0.14, leaf, olw=OLW_S, shadow=False)
    fprism(name + "_ring2", face, plane, circle(u, z, r * 0.56, 28), 0.17, ring, olw=OLW_S, shadow=False)
    for k in range(bolts):
        a = 2 * math.pi * k / bolts + 0.2
        sphere(f"{name}_niet{k}", fp(face, plane, u + r * 0.89 * math.cos(a), z + r * 0.89 * math.sin(a), 0.10), 0.038, bolt, seg=8, olw=None,
               shadow=False)
    rot = (0, 90, 0) if face == 'x' else (90, 0, 0)
    c = Vector(fp(face, plane, u, z, 0.27))
    for k in range(3):                             # Speichen des Drehrads
        a = math.pi * k / 3 + 0.26
        e = Vector(fp(face, plane, u + r * 0.52 * math.cos(a), z + r * 0.52 * math.sin(a), 0.27)) - c
        rod(f"{name}_speiche{k}", c - e, c + e, 0.028, hub, n=8, olw=OLW_S * 0.8, shadow=False)
    torus(name + "_rad", c, r * 0.36, 0.034, hub, n=28, k=8, rot=rot, olw=OLW_S * 0.8, shadow=False)
    sphere(name + "_nabe", c, 0.065, hub, seg=12, olw=OLW_S * 0.8, shadow=False)
    for dz in (-0.45, 0.45):                       # Scharniere
        s_ = -1 if face == 'x' else 1
        box(f"{name}_scharnier{dz}", fp(face, plane, u + s_ * r * 1.0, z + r * dz, 0.07), fs(face, 0.2, 0.11, 0.12), ring, bev=0.02, olw=OLW_S)
    twinkle(fp(face, plane, u - (0.45 if face == 'x' else -0.45) * r, z + r * 0.55, 0.2), 0.16)


def barrel_roof(name, x0, x1, y0, y1, z, h, m="roof", over=0.12, end="wood", hoop="iron", hoops=3, rim="wood_d", hr=0.045):
    """Tonnendach wie ein Truhendeckel, Achse entlang Y; Stirnseite (+Y) mit Fuellung und Randbogen."""
    cx, a = (x0 + x1) / 2, (x1 - x0) / 2 + over
    n = 24
    curve = [(cx + a * math.cos(math.pi * i / n), z + h * math.sin(math.pi * i / n)) for i in range(n + 1)]
    al = [0.0]
    for p, q in zip(curve, curve[1:]):
        al.append(al[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))

    def uv(f, p):
        if abs(f.normal.y) > 0.7:
            return (p.x, p.z)
        t = math.atan2(max(0.0, p.z - z) / h, (p.x - cx) / a) / math.pi * n
        k = min(n - 1, int(t)); s = al[k] + (al[k + 1] - al[k]) * (t - k)
        return (p.y, s if s < al[-1] / 2 else al[-1] - s)
    ya, yb = y0 - over, y1 + over
    fprism(name, 'y', ya, curve, yb - ya, f"{m}:ziegel", uv=uv, sharp=50)
    inner = [(cx + (a - 0.13) * math.cos(math.pi * i / n), z + (h - 0.12) * math.sin(math.pi * i / n)) for i in range(n + 1)]
    fprism(name + "_stirn", 'y', yb, inner, 0.02, end, olw=OLW_S)
    for k in range(hoops):
        y = ya + 0.07 + (yb - ya - 0.14) * k / (hoops - 1)
        mm = rim if k == hoops - 1 and rim else hoop
        for i in range(n):
            p, q = curve[i], curve[i + 1]
            rod(f"{name}_reif{k}_{i}", (p[0], y, p[1]), (q[0], y, q[1]), hr, mm, n=8, olw=OLW_S, shadow=False)
    return yb + 0.02


def dome(name, c, r, h, m="roof", n=28, ribs=0, rib="steel", rr=0.03):
    prof = [(r, 0.0)] + [(r * math.cos(math.radians(a)), h * math.sin(math.radians(a))) for a in range(12, 90, 13)] + [(0.0, h)]
    lathe(name, c, prof, m, n=n, olw=OLW)
    for k in range(ribs):
        a = 2 * math.pi * k / ribs + math.pi / 4
        q = [Vector((c[0] + (pr + 0.01) * math.cos(a), c[1] + (pr + 0.01) * math.sin(a), c[2] + pz)) for pr, pz in prof]
        for i in range(len(q) - 1):
            rod(f"{name}_rippe{k}{i}", q[i], q[i + 1], rr, rib, n=6, olw=OLW_S * 0.7, shadow=False)


def onion_k(name, c, r, h, m="gold"):
    onion(name, c, r, h, m=m, tip=True)
    sphere(name + "_knauf", (c[0], c[1], c[2] + h * 1.27), 0.05 + 0.03 * r, "gold", seg=14, olw=OLW_S)


def small_clock(name, face, plane, u, z, r):
    """Kleine Uhr: Goldring, helles Blatt, vier Stundenstriche; die Zeiger zeichnet die App (echte Uhrzeit)."""
    fprism(name + "_ring", face, plane, circle(u, z, r, 32), 0.06, "gold", olw=OLW_S)
    fprism(name + "_blatt", face, plane, circle(u, z, r * 0.8, 32), 0.08, "clockf", olw=0, shadow=False)   # olw=0: keine Umrisslinie (None waere die Standardbreite)
    for k in range(4):
        du, dz = ((0, 1), (1, 0), (0, -1), (-1, 0))[k]
        box(f"{name}_strich{k}", fp(face, plane, u + du * r * 0.64, z + dz * r * 0.64, 0.082), fs(face, r * (0.26 if du else 0.13), r * (0.13 if du else 0.26), 0.01),
            "dark", olw=0, shadow=False)
    sg = -1 if face == 'x' else 1
    c = Vector(fp(face, plane, u, z, 0.10))
    CLOCKS.append(dict(c=c, u=Vector(fp(face, plane, u - sg * r * 0.6, z, 0.10)) - c, v=Vector(fp(face, plane, u, z + r * 0.6, 0.10)) - c))


def fire(name, c, s=1.0, bowl="iron"):
    """Feuerschale: flackernde Flamme als eigene Ebene, Funken und Lichtschein."""
    lathe(name + "_schale", c, [(0.05 * s, 0), (0.17 * s, 0.09 * s), (0.2 * s, 0.17 * s), (0.17 * s, 0.17 * s)], bowl, n=12, olw=OLW_S)
    p = Vector(c) + Vector((0, 0, 0.15 * s))
    with fx_layer(name + "_flamme", "front_cut", swing=5.0, period=0.85, pivot=p):
        for i, (du, k) in enumerate(((0, 1.0), (-0.09, 0.62), (0.09, 0.7))):
            lathe(f"{name}_fl{i}", p + R_SCR * du * s, [(0.075 * s * k, 0), (0.115 * s * k, 0.1 * s * k), (0.06 * s * k, 0.27 * s * k), (0, 0.44 * s * k)],
                  "flamme", n=12, olw=OLW_S * 0.7)
        lathe(name + "_kern", p + TO_CAM * 0.11 * s, [(0.03 * s, 0.0), (0.06 * s, 0.08 * s), (0, 0.24 * s)], "flamme_l", n=10, olw=None)
    GLOWS.append(dict(at=p + Vector((0, 0, 0.14 * s)), r=0.42 * s, color="#FFB347"))
    PARTS.append(dict(at=p + Vector((0, 0, 0.55 * s)), w=0.3 * s, h=0.8 * s, n=5, period=1.5, kind="ember", color="#FF9A3C"))


def ballista(name, c, rz=-8.0, s=1.0, wood="wood", metal="steel", tip="steel", string="white"):
    """Balliste auf Drehfuss, zielt nach +X (im Bild nach links unten)."""
    with placed(c, rz, s):
        cyl(name + "_fuss", (0, 0, 0), 0.15, 0.08, metal, n=14, olw=OLW_S)
        cyl(name + "_saeule", (0, 0, 0.06), 0.07, 0.2, wood, n=10, olw=OLW_S)
        box(name + "_lade", (0.02, 0, 0.31), (0.8, 0.13, 0.11), wood, bev=0.015, olw=OLW_S)
        box(name + "_rinne", (0.06, 0, 0.375), (0.72, 0.05, 0.03), metal, olw=None, shadow=False)
        box(name + "_bock", (0.3, 0, 0.33), (0.12, 0.26, 0.2), metal, bev=0.02, olw=OLW_S)
        hinten = Vector((-0.2, 0, 0.4))
        for sg in (-1, 1):                         # Bogenarme, nach hinten gebogen, und Sehne
            q = [Vector((0.33, sg * 0.1, 0.36)), Vector((0.31, sg * 0.28, 0.38)), Vector((0.2, sg * 0.45, 0.4)), Vector((0.06, sg * 0.54, 0.41))]
            for i in range(3):
                rod(f"{name}_arm{sg}{i}", q[i], q[i + 1], 0.045 - 0.008 * i, wood, n=8, olw=OLW_S)
            sphere(f"{name}_ende{sg}", q[3], 0.045, metal, seg=10, olw=OLW_S * 0.8)
            rod(f"{name}_sehne{sg}", q[3], hinten, 0.016, string, n=6, olw=OLW_S * 0.5, shadow=False)
        with laden():
            rod(name + "_bolzen", (-0.2, 0, 0.42), (0.52, 0, 0.42), 0.026, "wood_d" if wood == "wood" else "white", n=8, olw=OLW_S * 0.7)
            q = lathe(name + "_spitze", (0, 0, 0), [(0.07, 0.0), (0.0, 0.2)], tip, n=4, smooth=False, olw=OLW_S * 0.8)
            q.data.transform(Matrix.Translation((0.5, 0, 0.42)) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
        twinkle((0.58, 0, 0.44), 0.13)


def dreh_balliste(c, s, traeger=None, **kw):
    """Balliste als drehbare Waffe; der Bolzen ist die Ladung."""
    with waffe(c, traeger):
        ballista("balliste", c, rz=0, s=s, **kw)
    schuss("bolzen", (c[0] + 0.7 * s, c[1], c[2] + 0.42 * s), {"wood": "#8A5A34", "iron": "#7E8696", "roof": "#F0BE4E", "white": "#8DEBFF"}[kw.get("wood", "wood")], r=0.3 * s)


# (Azimut, Hoehe, Groesse) rund um eine Kuppel, die sich dreht; vorn (0 Grad) sitzt das Rohr
KUPPELSTERNE = tuple((az, el, g) for az, el, g in ((32, 20, 0.1), (62, 40, 0.08), (74, 10, 0.08), (106, 28, 0.1), (138, 12, 0.07), (146, 46, 0.08), (176, 24, 0.1),
                                                   (206, 42, 0.07), (222, 12, 0.08), (250, 30, 0.1), (286, 14, 0.08), (298, 44, 0.08), (328, 22, 0.09)))


def sterne_rund(name, c, r, h):
    """Goldsterne, die auf der Kuppelflaeche liegen (dome_stars schaut zur Kamera und taugt nur fuer feste Kuppeln)."""
    for k, (az, el, q) in enumerate(KUPPELSTERNE):
        a, e = math.radians(az), math.radians(el)
        n = Vector((h * math.cos(e) * math.cos(a), h * math.cos(e) * math.sin(a), r * math.sin(e))).normalized()
        U = Vector((-math.sin(a), math.cos(a), 0)); V = n.cross(U)
        p = Vector(c) + Vector((r * math.cos(e) * math.cos(a), r * math.cos(e) * math.sin(a), h * math.sin(e))) + n * 0.012
        prism(f"{name}{k}", p, U, V, n, star_pts(q * 1.15, q * 0.42, 4, 90), 0.02, "gold_l", olw=None, shadow=False)


def rail(name, s, z, h, m="wood", post="wood_d", n=3):
    """Gelaender um eine quadratische Plattform (halbe Kante s)."""
    for face in ('x', 'y'):
        for sg in (1, -1):
            for zz in (h * 0.5, h):
                box(f"{name}_{face}{sg}{zz:.2f}", fp(face, sg * s, 0, z + zz, 0), fs(face, 2 * s, 0.06, 0.05), m, olw=OLW_S, shadow=False)
            for k in range(n + 1):
                box(f"{name}_p{face}{sg}{k}", fp(face, sg * s, -s + 2 * s * k / n, z + h * 0.52, 0), fs(face, 0.07, h * 1.08, 0.07), post, olw=OLW_S,
                    shadow=False)


def posts_roof(name, s, z, h, post="wood_d", r=0.05, roof_h=0.8, over=0.2, tip="gold", roof="roof", rows=2, beam_m=None):
    """Vier Pfosten und Pyramidendach ueber der Plattform; gibt die Dachspitze zurueck."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f"{name}_pf{sx}{sy}", (sx * s, sy * s, z + h / 2), (2 * r, 2 * r, h), post, olw=OLW_S)
    if beam_m:
        box(name + "_rahm", (0, 0, z + h - 0.04), (2 * s + 0.14, 2 * s + 0.14, 0.09), beam_m, olw=OLW_S)
    cone_roof(name, (0, 0, z + h), (s + over) * math.sqrt(2), roof_h, roof, rows=rows, n=4, a0=math.pi / 4, tip=tip)
    return z + h + roof_h


# ---------------------------------------------------------------- Goldtresor
def body(x0, x1, y0, y1, P, h, wall, base="stone_d", trim=None, corner=None):
    zt = hall("tresor", x0, x1, y0, y1, P, h, wall, base=base, base_h=0.18, trim=trim)
    if corner:
        for px, py in ((x1, y1), (x1, y0), (x0, y1)):
            box("ecke", (px, py, (P + zt) / 2), (0.13, 0.13, zt - P), corner, bev=0.02, olw=OLW_S)
    return zt


def bars_window(face, plane, u, z, w, h, frame, grid, glass="glass", name="gitter"):
    """Vergittertes Fenster (leuchtet)."""
    window(face, plane, u, z, w, h, frame=frame, glass=glass, cross=False, name=name)
    n = max(2, round(w / 0.15))
    for k in range(1, n):
        box(f"{name}_stab{k}", fp(face, plane, u - w / 2 + w * k / n, z, 0.10), fs(face, 0.04, h + 0.04, 0.04), grid, olw=OLW_S * 0.5, shadow=False)


def gold_1():
    """Holz: Schatzhaus in Truhenform, Bohlenwaende, Tonnendach mit blauen Schindeln, Laterne."""
    P = plinth(s=2.66, h=0.16, steps=('x', 0.0, 0.8))
    x0, x1, y0, y1 = -0.95, 0.62, -0.92, 0.88
    zt = body(x0, x1, y0, y1, P, 0.98, "wood:planken", corner="wood_d")
    for u in (-0.58, 0.54):
        box("eisenband", fp('x', x1, u, (P + zt) / 2, 0.02), fs('x', 0.1, zt - P - 0.1, 0.05), "iron", olw=OLW_S)
    for u in (-0.62, 0.3):
        box("eisenband_y", fp('y', y1, u, (P + zt) / 2, 0.02), fs('y', 0.1, zt - P - 0.1, 0.05), "iron", olw=OLW_S)
    door('x', x1, -0.02, P + 0.14, 0.62, 0.74, wood="wood_d", frame="wood_d", studs="gold", band="iron")
    bars_window('y', y1, -0.16, P + 0.58, 0.42, 0.3, "wood_d", "iron")
    yb = barrel_roof("deckel", x0, x1, y0, y1, zt - 0.02, 0.66, end="wood:planken", hoop="iron", rim="wood_d")
    fprism("schloss", 'x', x1 + 0.1, [(-0.17, zt - 0.2), (0.13, zt - 0.2), (0.13, zt + 0.08), (-0.17, zt + 0.08)], 0.07, "gold", olw=OLW_S)
    fprism("schloss_loch", 'x', x1 + 0.17, circle(-0.02, zt - 0.04, 0.045, 12), 0.012, "dark", olw=None, shadow=False)
    window('y', yb, -0.165, zt + 0.26, 0.26, 0.24, frame="wood_d", name="stirnfenster")
    chest("truhe", (0.98, 0.78, P), rz=22, s=0.98)
    sack("sack0", (1.02, -0.72, P)); sack("sack1", (0.84, -1.0, P), 0.86); sack("sack2", (0.42, 1.1, P), 0.9)
    ground_coins("muenze", ((1.16, 0.34), (1.2, 0.46), (0.72, 1.14), (1.18, -0.46)), P + 0.03)
    lantern("laterne", (-0.72, 1.12, P), h=0.62)
    fz = zt + 0.64
    flag("fahne", (-0.165, -0.82, fz), T.HMAX[1] - fz - 0.09, L=0.5, H=0.28)
    garden(P, [(-0.2, 1.16, 0.6, "flower")])


def gold_2():
    """Stein: gemauerte Schatzkammer mit runder Tresortuer, Praegestube mit Kamin, Uhr im Giebelbogen."""
    PAL["plaster"] = ("#F7EEDB", (0.70, 0.64, 0.86), 0, False)
    P = plinth(s=2.7, h=0.18, steps=('x', 0.0, 0.9))
    x0, x1, y0, y1 = -0.98, 0.7, -0.98, 0.92
    zt = body(x0, x1, y0, y1, P, 1.08, "stone")
    quoins(x1, y1, P + 0.18, zt, "stone_d", name="eck1"); quoins(x1, y0 + 0.31, P + 0.18, zt, "stone_d", name="eck2")
    vault("tuer", 'x', x1, -0.02, P + 0.6, 0.42, frame="stone_d")
    for u in (-0.5, 0.26):
        bars_window('y', y1, u, P + 0.62, 0.32, 0.3, "stone_d", "iron", name=f"gitter{u}")
    yb = barrel_roof("deckel", x0, x1, y0, y1, zt - 0.02, 0.7, end="plaster", hoop="stone_d", rim="wood_d", hr=0.055)
    small_clock("uhr", 'y', yb, -0.14, zt + 0.33, 0.24)
    for a, b in (((-0.92, zt + 0.03), (0.64, zt + 0.03)),):
        beam('y', yb, a, b, 0.09, "wood_d")
    k = (-0.62, -0.62)
    box("kamin", (*k, zt + 0.62), (0.32, 0.32, 0.8), wallmat("stone_d"), bev=0.03)
    box("kamin_top", (*k, zt + 1.04), (0.4, 0.4, 0.08), "stone", bev=0.02)
    SMOKE.append(Vector((*k, zt + 1.12)))
    # Vordach der Praegestube mit Muenzstapeln
    box("tisch", (0.36, 1.12, P + 0.17), (0.66, 0.24, 0.06), "wood", bev=0.01, olw=OLW_S)
    for x in (0.1, 0.62):
        box("tischbein", (x, 1.12, P + 0.08), (0.07, 0.2, 0.16), "wood_d", olw=OLW_S)
    for i, (x, n) in enumerate(((0.14, 3), (0.32, 5), (0.5, 2), (0.6, 4))):
        for j in range(n):
            disc(f"stapel{i}{j}", (x, 1.12, P + 0.2 + j * 0.042), (0, 0, 1), 0.07, 0.036, "coin" if j % 2 else "gold", shadow=False)
    twinkle((0.32, 1.12, P + 0.42), 0.14, "#FFF3C4")
    bar_stack("barren", (1.0, 0.78, P + 0.02), rz=0)
    sack("sack0", (1.0, -0.78, P)); sack("sack1", (0.98, -1.06, P), 0.8)
    lantern("laterne", (1.18, -0.56, P), h=0.6)
    ground_coins("muenze", ((1.2, -0.5), (0.86, 1.12), (1.2, 0.98)), P + 0.03)
    flag("fahne", (0.5, -0.92, zt + 0.32), 0.72, L=0.5, H=0.28, pole="iron")
    garden(P, [(-0.62, 1.16, 0.6, "flower")])


def gold_3():
    """Metall: runder Panzertresor mit Stahlbaendern und Nieten, Kuppel mit Stahlrippen, Spitzhelm-Tuermchen."""
    PAL["stone"] = ("#D9D4CC", (0.62, 0.62, 0.86), 0, False)
    P = plinth(s=2.72, h=0.2, steps=('x', -0.1, 0.9))
    c = (-0.12, -0.12); r = 0.9
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("rund_fuss", (*c, P), r + 0.07, 0.18, wallmat("stone_d", TOWER_PAT), n=36)
    cyl("rund", (*c, P), r, 1.12, wallmat("stone", TOWER_PAT), n=36)
    for z in (0.24, 0.98):
        cyl(f"stahlband{z}", (*c, P + z), r + 0.035, 0.13, "steel", n=36, olw=OLW_S)
        for k in range(26):
            a = 2 * math.pi * k / 26
            sphere(f"niet{z}{k}", (c[0] + (r + 0.04) * math.cos(a), c[1] + (r + 0.04) * math.sin(a), P + z + 0.065), 0.03, "iron", seg=8, olw=None, shadow=False)
    # Tuerhaus aus Stahl
    px = c[0] + r + 0.02
    box("tuerhaus", (px - 0.14, c[1], P + 0.6), (0.36, 1.0, 1.08), "steel", bev=0.04)
    vault("tuer", 'x', px + 0.04, c[1], P + 0.6, 0.42, ring="iron", leaf="steel")
    bars_window('y', c[1] + r - 0.02, c[0], P + 0.62, 0.42, 0.34, "steel", "iron")
    zt = P + 1.12
    cyl("kranz", (*c, zt - 0.02), r + 0.08, 0.12, "steel", n=36, olw=OLW_S)
    dome("kuppel", (*c, zt + 0.1), r - 0.02, 0.66, "roof", ribs=8, rib="steel")
    lathe("helmspitze", (*c, zt + 0.7), [(0.2, 0), (0.13, 0.12), (0.05, 0.2), (0.0, 0.62)], "steel", n=16, olw=OLW_S)
    twinkle((*c, zt + 1.28), 0.18)
    for sx, sy in ((1, -1), (-1, 1)):
        q = (c[0] + sx * 0.88, c[1] + sy * 0.88)
        rd_tower(f"wache{sx}", q, 0.21, P, 1.3, "stone", roof="roof", roof_h=0.58, over=0.08, rows=2, band="steel", tip="steel", n=18)
    bar_stack("barren", (0.5, 1.06, P + 0.02), rz=90, s=1.0)
    bar_stack("barren2", (0.12, 1.14, P + 0.02), rz=90, s=0.8, rows=2)
    chest("truhe", (1.06, 0.66, P), rz=18, s=0.86, wood="iron", metal="steel")
    sack("sack0", (1.12, -0.92, P), 0.9)
    ground_coins("muenze", ((1.2, 0.26), (0.84, 1.16), (1.02, 1.14), (1.2, -0.66)), P + 0.03)
    k = (-0.62, -0.62)
    cyl("esse", (*k, zt + 0.2), 0.13, 0.78, "iron", n=14); cyl("esse_top", (*k, zt + 0.94), 0.17, 0.08, "steel", n=14, olw=OLW_S)
    SMOKE.append(Vector((*k, zt + 1.04)))
    PARTS.append(dict(at=Vector((*k, zt + 1.4)), w=0.3, h=0.8, n=5, period=1.7, kind="ember", color="#FF9A3C"))
    garden(P, [(-0.3, 1.14, 0.55, "white")])


def gold_4():
    """Magie: achteckige Schatzkammer, offen; ueber dem Goldberg schwebt ein Kristall im Zauberring."""
    P = plinth(s=2.7, h=0.15, tiers=2, shrink=0.24)
    c = (-0.08, -0.08); r = 0.94
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    a0 = math.pi / 8
    lathe("okt_fuss", (*c, P), [(r + 0.08, 0), (r + 0.08, 0.16)], "stone_d", n=8, a0=a0, smooth=False)
    lathe("okt", (*c, P), [(r, 0), (r, 1.0)], wallmat("stone"), n=8, a0=a0, smooth=False, uv=("planar", P))
    lathe("okt_rand", (*c, P + 0.94), [(r + 0.02, 0), (r + 0.1, 0.07), (r + 0.1, 0.17), (r - 0.1, 0.17)], "stone_d", n=8, a0=a0, smooth=False)
    zt = P + 1.1
    for k in range(8):                             # Kristallfassungen an den Ecken
        a = a0 + 2 * math.pi * k / 8
        q = (c[0] + (r + 0.02) * math.cos(a), c[1] + (r + 0.02) * math.sin(a))
        lathe(f"fassung{k}", (*q, zt - 0.02), [(0.11, 0), (0.08, 0.1), (0.1, 0.14)], "gold", n=8, olw=OLW_S)
        crystal(f"eckkristall{k}", (*q, zt + 0.16), 0.085, 0.05, 0.3, shadow=False)
        if math.cos(a - math.pi / 4) > -0.2:
            GLOWS.append(dict(at=Vector((*q, zt + 0.26)), r=0.2, color="#8DEBFF"))
    fx_ = r * math.cos(math.pi / 8)
    vault("tuer", 'x', c[0] + fx_, c[1], P + 0.53, 0.35, ring="gold", leaf="roof", hub="glass_m", bolt="glass_m", bolts=8)
    window('y', c[1] + fx_, c[0], P + 0.58, 0.3, 0.46, frame="stone_d", glass="glass_m", arch=True, cross=False, name="fy", vous="stone", key="crystal")
    heap("schatz", (*c, zt - 0.02), 0.74, 0.5, seed=4, n=30, gems=4, bars=3, tw=3)
    kz = zt + 0.98
    with fx_layer("kristall", "front", move=(0, -4), period=3.4, phase=0.0):
        crystal("kristall", (*c, kz), 0.24, 0.3, 0.52, fx=True, shadow=False)
    tilt = (12, -9, 0)
    torus("ring", (*c, kz), 0.62, 0.042, "glass_m", rot=tilt, olw=OLW_S, fx=True, shadow=False)
    rm = Euler([math.radians(x) for x in tilt]).to_matrix()
    ORBITS.append(dict(c=Vector((*c, kz)), u=rm @ Vector((0.62, 0, 0)), v=rm @ Vector((0, 0.62, 0)), n=4, period=6.0, r=0.12, color="#FFFFFF", kind="star"))
    PARTS.append(dict(at=Vector((*c, zt + 0.7)), w=1.7, h=1.5, n=8, period=4.2, kind="mote", color="#A5F3FF"))
    twinkle((*c, kz + 0.4), 0.2, "#D9FBFF")
    for i, (x, y, dz) in enumerate(((0.95, -1.0, 0.8), (-1.0, 0.95, 0.88))):
        with fx_layer(f"schwebe{i}", "front", move=(0, -5), period=2.8 + 0.5 * i, phase=0.35 * i):
            crystal(f"schwebe{i}", (x, y, P + dz), 0.1, 0.16, 0.27, tilt=(0, 16 - 32 * i, 0), fx=True, shadow=False)
        cyl(f"sockel_k{i}", (x, y, P), 0.15, 0.34, "stone_d", r2=0.11, n=8, smooth=False, olw=OLW_S)
        cyl(f"sockel_kr{i}", (x, y, P + 0.34), 0.13, 0.06, "gold", n=12, olw=OLW_S)
        GLOWS.append(dict(at=Vector((x, y, P + 0.44)), r=0.2, color="#8DEBFF"))
    chest("truhe", (0.95, 0.72, P), rz=18, s=0.86, wood="roof", metal="gold")
    ground_coins("muenze", ((1.12, 0.32), (0.66, 1.06), (1.1, -0.5)), P + 0.03)
    garden(P, [(-0.46, 1.08, 0.5, "white")])


def crown(name, c, r, cap="roof", n=8):
    """Koenigskrone mit Zacken, Perlen, Edelsteinen und Kuppel; gibt die Oberkante zurueck."""
    k = r / 0.66
    lathe(name + "_reif", c, [(r, 0), (r * 1.09, 0.1 * k), (r * 1.09, 0.3 * k), (r * 0.97, 0.34 * k)], "gold", n=n, a0=math.pi / n, smooth=False, olw=OLW)
    for i in range(n):
        a = 2 * math.pi * i / n + math.pi / n
        px, py = c[0] + r * math.cos(a), c[1] + r * math.sin(a)
        lathe(f"{name}_zacke{i}", (px, py, c[2] + 0.3 * k), [(0.12 * k, 0), (0.0, 0.36 * k)], "gold", n=6, smooth=False, olw=OLW_S)
        sphere(f"{name}_perle{i}", (px, py, c[2] + 0.68 * k), 0.06 * k, "gold", seg=10, olw=OLW_S)
        sphere(f"{name}_stein{i}", (c[0] + r * 1.1 * math.cos(a), c[1] + r * 1.1 * math.sin(a), c[2] + 0.19 * k), 0.065 * k,
               ("rot", "crystal")[i % 2], seg=10, olw=OLW_S, shadow=False)
        if math.cos(a - math.pi / 4) > 0.3:
            twinkle((c[0] + r * 1.12 * math.cos(a), c[1] + r * 1.12 * math.sin(a), c[2] + 0.19 * k), 0.13)
    dome(name + "_kuppel", (c[0], c[1], c[2] + 0.24 * k), r * 0.9, 0.62 * k, cap, ribs=4, rib="gold", rr=0.035 * k)
    top = c[2] + 0.86 * k
    sphere(name + "_apfel", (c[0], c[1], top + 0.07 * k), 0.1 * k, "gold", seg=14, olw=OLW_S)
    cam_prism(name + "_stern", (c[0], c[1], top + 0.32 * k), star_pts(0.2 * k, 0.08 * k, 4, 90), 0.05, "gold", olw=OLW_S, shadow=False)
    twinkle((c[0], c[1], top + 0.32 * k), 0.2, "#FFF3C4")
    return top + 0.52 * k


def gold_5():
    """Legendaer: weisse Truhe mit Goldbeschlag und blauem Tonnendach, davor quillt der Goldberg, oben die Krone."""
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", shrink=0.24)
    x0, x1, y0, y1 = -0.98, 0.62, -0.96, 0.9
    zt = body(x0, x1, y0, y1, P, 1.12, "stone", trim="gold", corner="gold")
    vault("tuer", 'x', x1, -0.03, P + 0.58, 0.43, ring="gold", leaf="roof", hub="gold_l", bolt="crystal", frame="stone_d")
    for u in (-0.62, 0.26):
        bars_window('y', y1, u, P + 0.6, 0.26, 0.4, "gold", "gold", name=f"gitter{u}")
    banner_wall('y', y1, -0.18, zt - 0.14, w=0.28, h=0.5, name="ban1")
    yb = barrel_roof("deckel", x0, x1, y0, y1, zt - 0.02, 0.62, end="stone", hoop="gold", hoops=4, rim="gold", hr=0.05)
    fprism("wappen", 'y', yb, star_pts(0.24, 0.1, 4, 90) and [(-0.18 + a, zt + 0.26 + b) for a, b in star_pts(0.24, 0.1, 4, 90)], 0.05, "gold", olw=OLW_S)
    twinkle(fp('y', yb, -0.18, zt + 0.26, 0.1), 0.17, "#FFF3C4")
    kc = (-0.18, -0.06)
    cyl("kronsockel", (*kc, zt + 0.5), 0.52, 0.2, "stone", n=24, olw=OLW_S)
    crown("krone", (*kc, zt + 0.68), 0.5)
    for sx, q in ((-1, (0.62, -1.02)), (1, (-1.02, 0.9))):
        rd_tower(f"et{sx}", q, 0.2, P, 1.42, "stone", roof="roof", roof_h=0.62, over=0.08, rows=2, band="gold", tip="gold", n=18)
    heap("schatz", (0.92, 0.9, P), 0.29, 0.3, seed=7, n=16, gems=3, bars=2, tw=2)
    bar_stack("barren", (0.42, 1.08, P + 0.02), rz=90, s=0.86)
    ground_coins("muenze", ((1.12, 0.42), (1.14, -0.44), (0.02, 1.12)), P + 0.03)
    PARTS.append(dict(at=Vector((*kc, zt + 0.9)), w=1.7, h=1.4, n=6, period=4.2, kind="star", color="#FFE08A"))
    garden(P, [(-0.42, 1.08, 0.5, "white")])


def gold_6():
    """Himmel: runde Marmorkammer, darueber schwebt eine Insel mit Goldberg auf einer Lichtsaeule, Wolkenkranz."""
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.24)
    c = (-0.1, -0.1); r = 0.88
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("rund_fuss", (*c, P), r + 0.08, 0.16, "gold", n=36, olw=OLW_S)
    cyl("rund", (*c, P + 0.1), r, 0.92, wallmat("marble", TOWER_PAT), n=36)
    for k in range(10):                            # Halbsaeulen gliedern die Rotunde
        a = 2 * math.pi * (k + 0.5) / 10 + math.pi / 4 + math.pi / 10
        q = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        cyl(f"saeule{k}", (*q, P + 0.14), 0.07, 0.8, "white", n=12, olw=OLW_S)
        cyl(f"kapitell{k}", (*q, P + 0.9), 0.1, 0.09, "gold", n=12, olw=OLW_S)
    zt = P + 1.0
    cyl("gesims", (*c, zt - 0.02), r + 0.1, 0.12, "marble", n=36, olw=OLW_S)
    cyl("gesims_g", (*c, zt + 0.1), r + 0.05, 0.06, "gold", n=36, olw=OLW_S)
    lathe("dachring", (*c, zt + 0.14), [(r, 0), (0.42, 0.36), (0.36, 0.36)], "roof:ziegel", n=32, uv=("slope", zt + 0.14, zt + 0.5, 0.15, (*c, 0.65)))
    cyl("kranz", (*c, zt + 0.48), 0.42, 0.08, "gold", n=24, olw=OLW_S)
    cyl("lichtsaeule", (*c, zt + 0.54), 0.2, 0.44, "glass_m", n=16, olw=OLW_S, shadow=False)
    px = c[0] + r
    box("tuerhaus", (px - 0.1, c[1], P + 0.5), (0.3, 0.9, 0.98), "marble", bev=0.04)
    vault("tuer", 'x', px + 0.05, c[1], P + 0.54, 0.37, ring="gold", leaf="roof", hub="gold_l", bolt="glass_m", bolts=8)
    window('y', c[1] + r - 0.02, c[0], P + 0.56, 0.26, 0.44, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    iz = zt + 1.44
    with fx_layer("insel", "front", move=(0, -4), period=4.4, phase=0.0):
        lathe("insel_fels", (*c, iz), [(0.0, -0.78), (0.14, -0.6), (0.3, -0.36), (0.55, -0.1), (0.58, 0.0)], "stone_d", n=11, smooth=False, olw=OLW, fx=True)
        cyl("insel_gras", (*c, iz - 0.04), 0.6, 0.1, "leaf", n=22, olw=OLW_S, fx=True)
        heap("schatz", (c[0] + 0.03, c[1] + 0.03, iz + 0.05), 0.38, 0.4, seed=5, n=18, gems=3, bars=2, tw=3)
        for i, du in enumerate((-0.45, 0.46)):
            q = Vector((*c, iz + 0.05)) + R_SCR * du
            cyl(f"baum{i}", q, 0.03, 0.12, "wood_d", n=8, olw=OLW_S)
            lathe(f"krone{i}", q + Vector((0, 0, 0.1)), [(0.11, 0), (0.12, 0.05), (0.0, 0.32)], "leaf_d" if i else "leaf", n=12, olw=OLW_S)
    with fx_layer("wolke_h", "back", move=(-7, 0), period=12.0, phase=0.4):
        cloud("wolke_h", Vector((*c, iz + 0.12)) + R_SCR * 0.62 - TO_CAM * 0.7, 0.34, seed=9)
    for i, (du, dz, s_, mv, per) in enumerate(((-0.82, zt + 0.72, 0.42, 6, 9.5), (0.84, zt + 0.62, 0.4, -6, 11.0))):
        with fx_layer(f"wolke{i}", "front", move=(mv, 0), period=per, phase=0.3 * i):
            cloud(f"wolke{i}", Vector((*c, dz)) + R_SCR * du + TO_CAM * 0.5, s_, seed=i + 3)
    ORBITS.append(dict(c=Vector((*c, iz + 0.35)), u=Vector((1.05, 0, 0)), v=Vector((0, 1.05, 0.2)), n=2, period=9.0, r=0.17, color="#FFFFFF", kind="bird"))
    PARTS.append(dict(at=Vector((*c, zt + 0.7)), w=0.6, h=0.7, n=5, period=2.4, kind="mote", color="#C8FAFF"))
    chest("truhe", (0.95, 0.72, P), rz=18, s=0.84, wood="roof", metal="gold")
    ground_coins("muenze", ((1.12, 0.32), (0.66, 1.06)), P + 0.03)
    flag("fahne", (1.05, -1.0, P), 0.98, L=0.46, H=0.27, pole="gold")
    garden(P, [(-0.36, 1.08, 0.5, "white")])


def coil(name, c, h, r=0.13, m="iron", rings=3):
    """Blitzspule: Mast mit Stahlringen und Leuchtkugel; gibt den Kugelmittelpunkt zurueck."""
    cyl(name + "_mast", c, r * 0.42, h, m, n=12, olw=OLW_S)
    for k in range(rings):
        torus(f"{name}_ring{k}", (c[0], c[1], c[2] + h * (0.42 + 0.2 * k)), r * (1.0 - 0.16 * k), 0.036, "steel", n=24, k=8, olw=OLW_S * 0.8, shadow=False)
    p = Vector((c[0], c[1], c[2] + h + r * 0.55))
    sphere(name + "_kugel", p, r * 0.75, "glass_m", seg=16, olw=OLW_S, shadow=False)
    ARCS.append(dict(at=p, r=r * 2.2, color="#C9F6FF"))
    GLOWS.append(dict(at=p, r=r * 2.0, color="#8DEBFF"))
    return p


def sturm_pal():
    PAL["stone"] = ("#8E97B5", (0.60, 0.62, 0.86), 0, False)
    PAL["stone_d"] = ("#5E6684", (0.62, 0.62, 0.86), 0, False)
    PAL["pave"] = ("#9AA0B2", (0.62, 0.62, 0.86), 0, False)
    PAL["roof"] = ("#24448E", (0.50, 0.55, 0.82), 0, False)
    PAL["roof_l"] = ("#3D66B8", (0.50, 0.55, 0.82), 0, False)
    PAL["cloud"] = ("#A9B2CC", (0.62, 0.66, 0.90), 0, False)


def gold_7():
    """Sturm: Schieferfestung, Gold im Blitzkaefig unter der Gewitterwolke, Blitzspulen an den Ecken."""
    sturm_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, side="stone_d", curb="stone", shrink=0.24)
    x0, x1, y0, y1 = -0.95, 0.8, -0.95, 0.8
    cx = cy = (x0 + x1) / 2
    zt = body(x0, x1, y0, y1, P, 1.06, "stone", trim="steel", corner="steel")
    crenels_rect("zinne", (cx, cy), x1 - x0 + 0.1, y1 - y0 + 0.1, zt, "stone", mer=0.2, gap=0.16, h=0.18, d=0.15)
    vault("tuer", 'x', x1, cy, P + 0.55, 0.4, ring="steel", leaf="roof", hub="glass_m", bolt="glass_m")
    for u in (cx - 0.42, cx + 0.42):
        window('y', y1, u, P + 0.58, 0.24, 0.44, frame="steel", glass="glass_m", arch=True, cross=False, name=f"fy{u:.1f}", vous="stone_d", key="glass_m")
    banner_wall('y', y1, cx, zt - 0.12, w=0.26, h=0.5, m="roof", trim="steel", name="ban1")
    heap("schatz", (cx, cy, zt - 0.02), 0.58, 0.44, seed=6, n=24, gems=3, bars=2, tw=3)
    # Kaefig aus Stahlbuegeln ueber dem Gold
    R = 0.66; H = 0.86
    for k in range(4):
        a = math.pi * k / 4 + math.pi / 8
        pts = [Vector((cx + R * math.cos(t) * math.cos(a), cy + R * math.cos(t) * math.sin(a), zt + H * math.sin(t))) for t in [math.pi * i / 16 for i in range(17)]]
        for i in range(16):
            rod(f"buegel{k}{i}", pts[i], pts[i + 1], 0.03, "steel", n=8, olw=OLW_S * 0.8, shadow=False)
    torus("kaefigring", (cx, cy, zt + 0.03), R, 0.045, "steel", olw=OLW_S)
    stab = coil("stab", (cx, cy, zt + H - 0.04), 0.3, r=0.12, rings=2)
    POINTS["stab"] = stab
    ecken = []
    for i, q in enumerate(((x1 + 0.16, y0 - 0.12), (x0 - 0.12, y1 + 0.16))):
        cyl(f"spulensockel{i}", (*q, P), 0.2, 0.42, wallmat("stone_d", TOWER_PAT), r2=0.16, n=16)
        POINTS[f"ecke{i}"] = coil(f"spule{i}", (*q, P + 0.4), 0.78, r=0.15)
    cz = stab.z + 0.42
    for i, du in enumerate((-0.55, 0.55)):
        p = Vector((cx, cy, cz + 0.06 * i)) + R_SCR * du - TO_CAM * 0.2
        with fx_layer(f"gewitter{i}", "back", move=(5 if i == 0 else -5, 0), period=9.0 + 1.3 * i, phase=0.3 * i):
            bot = cloud(f"gewitter{i}", p, 0.5, seed=11 + i, puffs=8)
        POINTS[f"w{i}"] = bot + R_SCR * (0.2 if i == 0 else -0.2) + TO_CAM * 0.1
    LIGHTNING.update(every=3.8, color="#C9F6FF", bolts=[
        dict(a="w0", b="stab", layer="gewitter0"), dict(a="w1", b="stab", layer="gewitter1"),
        dict(a="w0", b="ecke0", layer="gewitter0"), dict(a="w1", b="ecke1", layer="gewitter1")])
    PARTS.append(dict(at=Vector((cx, cy, cz - 1.2)), w=2.0, h=2.4, n=16, period=1.1, kind="rain", color="#BFD9FF"))
    chest("truhe", (1.0, 0.86, P), rz=18, s=0.8, wood="roof", metal="steel")
    lantern("laterne", (1.14, -0.52, P), h=0.55, glass="glass_m")
    ground_coins("muenze", ((1.14, 0.46), (0.7, 1.1), (0.4, 1.12)), P + 0.03)


def sonne_pal():
    PAL["stone"] = ("#F3E3C4", (0.70, 0.62, 0.84), 0, False)
    PAL["pave"] = ("#E2CFA8", (0.66, 0.60, 0.84), 0, False)


def gold_8():
    """Sonne: Sandstein-Schatzpalast mit goldener Zwiebelkuppel vor der Sonnenscheibe, ueberquellendes Gold."""
    sonne_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.24)
    x0, x1, y0, y1 = -0.95, 0.78, -0.95, 0.78
    cx = cy = (x0 + x1) / 2
    zt = body(x0, x1, y0, y1, P, 1.1, "stone", trim="gold")
    crenels_rect("brustwehr", (cx, cy), x1 - x0 + 0.1, y1 - y0 + 0.1, zt, "stone", mer=0.14, gap=0.12, h=0.16, d=0.13)
    vault("tuer", 'x', x1, cy, P + 0.58, 0.42, ring="gold", leaf="roof", hub="gold_l", bolt="crystal", frame="stone_d")
    for u in (cx - 0.44, cx + 0.44):
        window('y', y1, u, P + 0.6, 0.25, 0.48, frame="gold", arch=True, cross=False, name=f"fy{u:.1f}", vous="stone_d", key="gold")
    banner_wall('y', y1, cx, zt - 0.12, w=0.28, h=0.5, name="ban1")
    cyl("trommel", (cx, cy, zt - 0.02), 0.6, 0.36, "roof", n=28)
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        rod(f"lisene{k}", (cx + 0.605 * math.cos(a), cy + 0.605 * math.sin(a), zt), (cx + 0.605 * math.cos(a), cy + 0.605 * math.sin(a), zt + 0.32), 0.03, "gold",
            n=8, olw=OLW_S, shadow=False)
    cyl("kranz", (cx, cy, zt + 0.32), 0.66, 0.09, "gold", n=28, olw=OLW_S)
    sun_disc("sonne", Vector((cx, cy, zt + 1.0)) - TO_CAM * 0.8, 0.66, spin=7.0)
    onion_k("kuppel", (cx, cy, zt + 0.4), 0.62, 1.2)
    for i, q in enumerate(((x1 + 0.02, y0 - 0.02), (x0 - 0.02, y1 + 0.02))):
        t2 = rd_tower(f"minarett{i}", q, 0.18, P, 1.5, "stone", roof=None, band="gold", n=18)
        cyl(f"minarett{i}_kranz", (*q, t2), 0.23, 0.07, "gold", n=16, olw=OLW_S)
        onion_k(f"minarett{i}_kuppel", (*q, t2 + 0.05), 0.23, 0.5, m="roof")
    heap("schatz", (0.94, 0.94, P), 0.28, 0.34, seed=8, n=18, gems=4, bars=2, tw=2)
    bar_stack("barren", (0.36, 1.06, P + 0.02), rz=90, s=0.84)
    sack("sack0", (1.08, -0.72, P), 0.84)
    ground_coins("muenze", ((1.14, 0.5), (1.12, -0.44), (0.02, 1.1)), P + 0.03)
    PARTS.append(dict(at=Vector((cx, cy, zt + 0.9)), w=2.0, h=1.6, n=7, period=4.4, kind="star", color="#FFE38C"))
    garden(P, [(-0.4, 1.08, 0.5, "flower")])


def kosmos_pal():
    PAL["stone"] = ("#ECE7F6", (0.68, 0.64, 0.92), 0, False)
    PAL["stone_d"] = ("#9C93B8", (0.66, 0.62, 0.90), 0, False)
    PAL["pave"] = ("#D3CBE6", (0.66, 0.62, 0.90), 0, False)
    PAL["roof"] = ("#2F5BC0", (0.50, 0.55, 0.84), 0, False)


def dome_stars(name, c, r, h, spots):
    """Goldsterne auf einer Kuppel (Winkel ab Kamerarichtung, Hoehenwinkel, Groesse); jeder dritte funkelt."""
    for k, (az, el, q) in enumerate(spots):
        a, e = math.radians(45 + az), math.radians(el)
        p = Vector((c[0] + r * math.cos(e) * math.cos(a), c[1] + r * math.cos(e) * math.sin(a), c[2] + h * math.sin(e))) + CAMD * 0.11
        cam_prism(f"{name}{k}", p, star_pts(q, q * 0.36, 4, 90), 0.02, "gold_l", olw=None, shadow=False)
        if k % 3 == 0:
            TWINKLES.append(dict(at=p, r=0.12, color="#FFF6D0"))


def crystal_crown(name, c, k=1.0, main=0.72):
    """Kristallkrone (sechs Zacken, grosser Mittelkristall); gibt die Spitze zurueck."""
    for i in range(6):
        a = 2 * math.pi * i / 6
        crystal(f"{name}{i}", (c[0] + 0.24 * k * math.cos(a), c[1] + 0.24 * k * math.sin(a), c[2] + 0.12 * k), 0.11 * k, 0.1 * k, 0.5 * k,
                tilt=(18 * math.sin(a), -18 * math.cos(a), 0), shadow=False)
    crystal(name + "_mitte", (c[0], c[1], c[2] + 0.28 * k), 0.24 * k, 0.22 * k, main * k, shadow=False)
    top = c[2] + (0.28 + main) * k
    twinkle((c[0], c[1], top - 0.1 * k), 0.22, "#E8FCFF")
    GLOWS.append(dict(at=Vector((c[0], c[1], c[2] + 0.6 * k)) + TO_CAM * 0.25, r=0.45 * k, color="#BFF4FF"))
    return top


def halo(c, R, r=0.045):
    """Schwebender Heiligenschein (vorn und hinten um das Bauteil) mit wandernden Sternen."""
    for part in ("back", "front"):
        with fx_layer(f"schein_{part}", part, move=(0, -3), period=4.0, phase=0.0):
            torus(f"heiligenschein_{part}", c, R, r, "gold", rot=(18, -12, 0), olw=OLW_S, shadow=False, fx=True, part=part)
    hm = Euler((math.radians(18), math.radians(-12), 0)).to_matrix()
    ORBITS.append(dict(c=Vector(c), u=hm @ Vector((R, 0, 0)), v=hm @ Vector((0, R, 0)), n=3, period=5.5, r=0.11, color="#FFF6D0", kind="star"))


def wings(c, off, span, n=7):
    for side in (-1, 1):
        p = Vector(c) + R_SCR * (side * off) - TO_CAM * 0.5
        with fx_layer(f"fluegel{side}", "back", swing=-7.0 * side, period=3.2, phase=0.0, pivot=p):
            wing(f"fluegel{side}", p, side, span=span, n=n, m="wing", edge="gold")


def gold_9():
    """Kosmos: Flieder-Tresor mit Sternenkuppel, darueber schwebt ein Goldplanet mit Ringen, dahinter die Mondsichel."""
    kosmos_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.24)
    x0, x1, y0, y1 = -0.95, 0.78, -0.95, 0.78
    cx = cy = (x0 + x1) / 2
    zt = body(x0, x1, y0, y1, P, 1.12, "stone", trim="gold", corner="gold")
    vault("tuer", 'x', x1, cy, P + 0.58, 0.42, ring="gold", leaf="dome", hub="gold_l", bolt="glass_m", frame="stone_d")
    for u in (cx - 0.46, cx + 0.46):
        window('y', y1, u, P + 0.6, 0.25, 0.48, frame="gold", glass="glass_m", arch=True, cross=False, name=f"fy{u:.1f}", vous="stone_d", key="gold")
    banner_wall('y', y1, cx, zt - 0.12, w=0.28, h=0.5, m="dome", name="ban1")
    cyl("trommel", (cx, cy, zt - 0.02), 0.68, 0.3, "stone", n=32)
    for k in range(14):                            # leuchtende Bullaugen rund um die Trommel
        a = 2 * math.pi * (k + 0.5) / 14
        disc(f"auge{k}", (cx + 0.67 * math.cos(a), cy + 0.67 * math.sin(a), zt + 0.13), (math.cos(a), math.sin(a), 0), 0.055, 0.03, "glass_m", shadow=False)
    cyl("kranz", (cx, cy, zt + 0.26), 0.74, 0.08, "gold", n=32, olw=OLW_S)
    kb = (cx, cy, zt + 0.33)
    dome("kuppel", kb, 0.68, 0.72, "dome")
    dome_stars("kuppelstern", kb, 0.68, 0.72, ((-50, 20, 0.11), (-22, 38, 0.09), (-14, 9, 0.11), (10, 26, 0.13), (34, 44, 0.08), (42, 13, 0.11), (66, 28, 0.08)))
    cyl("dorn", (cx, cy, kb[2] + 0.68), 0.12, 0.12, "gold", n=14, olw=OLW_S)
    cyl("stab", (cx, cy, kb[2] + 0.78), 0.03, 0.5, "gold", n=8, olw=OLW_S)
    pc = Vector((cx, cy, kb[2] + 1.42))
    with fx_layer("planet", "front", move=(0, -3), period=4.6, phase=0.0):
        sphere("planet", pc, 0.34, "gold", seg=24, olw=OLW, fx=True)
        for k, (dz, m) in enumerate(((0.12, "gold_l"), (-0.1, "gold_l"))):
            rr = math.sqrt(0.34 ** 2 - dz ** 2)
            torus(f"planetband{k}", pc + Vector((0, 0, dz)), rr - 0.012, 0.028, m, olw=None, fx=True, shadow=False)
        torus("ring1", pc, 0.56, 0.04, "dome", rot=(20, -14, 0), olw=OLW_S, fx=True, shadow=False)
        torus("ring2", pc, 0.66, 0.028, "gold", rot=(20, -14, 0), olw=OLW_S, fx=True, shadow=False)
    twinkle(pc + CAMD * 0.36 + Vector((0, 0, 0.12)) - R_SCR * 0.1, 0.2, "#FFF6D0")
    with fx_layer("mond", "back", move=(0, -4), period=6.0, phase=0.5):
        crescent("mond", pc - TO_CAM * 0.7 + R_SCR * 0.86 + Vector((0, 0, 0.02)), 0.44)
    for i, q in enumerate(((x1 + 0.02, y0 - 0.02), (x0 - 0.02, y1 + 0.02))):
        t2 = rd_tower(f"sternturm{i}", q, 0.2, P, 1.5, "stone", roof="dome", roof_h=0.66, over=0.08, rows=2, band="gold", tip=None, n=18)
        sp = Vector((*q, t2 + 0.74))
        cam_prism(f"turmstern{i}", sp, star_pts(0.15, 0.055, 4, 90), 0.05, "gold", olw=OLW_S, shadow=False)
        GLOWS.append(dict(at=sp + TO_CAM * 0.05, r=0.24, color="#FFF0B8"))
    ORBITS.append(dict(c=pc, u=R_SCR * 0.86, v=TO_CAM * 0.7 + Vector((0, 0, 0.2)), n=1, period=6.5, r=0.1, color="#BFE3FF", kind="ball"))
    ORBITS.append(dict(c=pc, u=R_SCR * 1.0, v=TO_CAM * -0.85 + Vector((0, 0, 0.28)), n=3, period=9.0, r=0.09, color="#FFE9A6", kind="star"))
    for du, dz_, rr in ((-1.05, 0.12, 0.15), (-0.8, 0.5, 0.11), (-1.2, -0.45, 0.11), (1.25, -0.5, 0.13)):
        TWINKLES.append(dict(at=pc + R_SCR * du + Vector((0, 0, dz_)), r=rr, color="#FFF6D0"))
    PARTS.append(dict(at=pc + Vector((0, 0, -0.2)), w=2.6, h=1.1, n=1, period=7.5, kind="meteor", color="#EAF6FF"))
    heap("schatz", (0.94, 0.94, P), 0.28, 0.34, seed=9, n=18, gems=4, bars=2, tw=2)
    bar_stack("barren", (0.36, 1.06, P + 0.02), rz=90, s=0.84)
    chest("truhe", (1.04, -0.62, P), rz=10, s=0.66, wood="dome", metal="gold")
    ground_coins("muenze", ((1.14, 0.5), (0.02, 1.1)), P + 0.03)
    garden(P, [(-0.42, 1.08, 0.5, "white")])


def gold_10():
    """Goettlich: Marmorschrein, der Goldberg liegt offen im Saeulentempel, darueber Kristallkrone und Heiligenschein, Fluegel."""
    PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)
    P = plinth(s=2.74, h=0.17, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.24)
    x0, x1, y0, y1 = -0.95, 0.78, -0.95, 0.78
    cx = cy = (x0 + x1) / 2
    zt = body(x0, x1, y0, y1, P, 1.08, "marble", trim="gold", corner="gold")
    vault("tuer", 'x', x1, cy, P + 0.57, 0.42, ring="gold", leaf="roof", hub="crystal", bolt="crystal", frame="stone")
    for u in (cx - 0.46, cx + 0.46):
        window('y', y1, u, P + 0.6, 0.25, 0.48, frame="gold", glass="glass_m", arch=True, cross=False, name=f"fy{u:.1f}", vous="stone", key="gold")
    banner_wall('y', y1, cx, zt - 0.12, w=0.28, h=0.5, name="ban1")
    for k, (r, h) in enumerate(((0.78, 0.09), (0.7, 0.09))):
        cyl(f"stufenring{k}", (cx, cy, zt - 0.01 + 0.08 * k), r, h, "marble" if k == 0 else "gold", n=32, olw=OLW_S)
    zb = zt + 0.15
    heap("tempelschatz", (cx, cy, zb), 0.54, 0.5, seed=12, n=26, gems=4, bars=3, tw=3)
    for k in range(8):                             # Saeulen, zur Kamera bleibt die Mitte frei
        a = math.radians(45) + 2 * math.pi * (k + 0.5) / 8
        q = (cx + 0.6 * math.cos(a), cy + 0.6 * math.sin(a))
        cyl(f"saeule{k}", (*q, zb), 0.052, 0.82, "white", n=12, olw=OLW_S)
        cyl(f"basis{k}", (*q, zb - 0.01), 0.085, 0.07, "gold", n=12, olw=OLW_S)
        cyl(f"kapitell{k}", (*q, zb + 0.76), 0.085, 0.08, "gold", n=12, olw=OLW_S)
    zk = zb + 0.83
    cyl("architrav", (cx, cy, zk), 0.72, 0.1, "marble", n=32, olw=OLW_S)
    cyl("architrav_g", (cx, cy, zk + 0.09), 0.76, 0.06, "gold", n=32, olw=OLW_S)
    dome("kuppel", (cx, cy, zk + 0.14), 0.68, 0.46, "roof", ribs=5, rib="gold", rr=0.028)
    kc = (cx, cy, zk + 0.54)
    cyl("kronreif", (cx, cy, kc[2]), 0.3, 0.1, "gold", n=20, olw=OLW_S)
    top = crystal_crown("krone", (cx, cy, kc[2] + 0.04), k=0.95, main=0.66)
    halo((cx, cy, kc[2] + 0.66), 0.54)
    wings((cx, cy, zb + 0.5), 0.56, 1.3)
    for i, q in enumerate(((x1 + 0.06, y0 - 0.06), (x0 - 0.06, y1 + 0.06))):
        cyl(f"pfeiler{i}_fuss", (*q, P), 0.2, 0.14, "gold", n=16, olw=OLW_S)
        cyl(f"pfeiler{i}", (*q, P + 0.1), 0.14, 1.2, "marble", n=16)
        cyl(f"pfeiler{i}_kopf", (*q, P + 1.28), 0.19, 0.09, "gold", n=16, olw=OLW_S)
        crystal(f"pfeiler{i}_kristall", (*q, P + 1.56), 0.13, 0.17, 0.42, shadow=False)
        GLOWS.append(dict(at=Vector((*q, P + 1.66)) + TO_CAM * 0.1, r=0.26, color="#BFF4FF"))
        twinkle((*q, P + 1.86), 0.14, "#E8FCFF")
    GLOWS.append(dict(at=Vector((cx, cy, zb + 0.4)) + TO_CAM * 0.4, r=0.6, color="#FFE7A0"))
    PARTS.append(dict(at=Vector((cx, cy, zt + 0.9)), w=2.6, h=2.2, n=4, period=7.0, kind="feather", color="#FFFFFF"))
    PARTS.append(dict(at=Vector((cx, cy, kc[2] + 0.4)), w=1.3, h=1.5, n=5, period=3.6, kind="star", color="#E8FCFF"))
    heap("schatz", (0.96, 0.94, P), 0.26, 0.3, seed=10, n=16, gems=4, bars=2, tw=2)
    bar_stack("barren", (0.36, 1.06, P + 0.02), rz=90, s=0.84)
    chest("truhe", (1.04, -0.62, P), rz=10, s=0.66, wood="roof", metal="gold")
    ground_coins("muenze", ((1.14, 0.5), (0.02, 1.1)), P + 0.03)
    garden(P, [(-0.42, 1.08, 0.5, "white")])


# ---------------------------------------------------------------- Wachturm
def ladder(name, face, plane, u, z0, z1, w=0.26, m="wood"):
    for sg in (-1, 1):
        box(f"{name}_h{sg}", fp(face, plane, u + sg * w / 2, (z0 + z1) / 2, 0.05), fs(face, 0.05, z1 - z0, 0.05), m, olw=OLW_S, shadow=False)
    n = int((z1 - z0) / 0.2)
    for k in range(n):
        box(f"{name}_s{k}", fp(face, plane, u, z0 + 0.12 + k * 0.2, 0.05), fs(face, w, 0.05, 0.04), m, olw=OLW_S * 0.7, shadow=False)


def turm_1():
    """Holz: Hochstand auf vier Stelzen mit Kreuzstreben, Leiter, Schindeldach, Alarmglocke und Laterne."""
    P = plinth(s=1.74, h=0.14, steps=None, path=None)
    zp = P + 1.55; b, t = 0.62, 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            rod(f"stelze{sx}{sy}", (sx * b, sy * b, P), (sx * t, sy * t, zp), 0.075, "wood_d", n=8)
            box(f"fuss{sx}{sy}", (sx * b, sy * b, P + 0.07), (0.24, 0.24, 0.14), "stone_d", bev=0.03, olw=OLW_S)
    zm = P + 0.86; k_ = (b + t) / 2 + 0.01
    for face in ('x', 'y'):
        box("riegel" + face, fp(face, k_, 0, zm, 0), fs(face, 2 * k_, 0.1, 0.09), "wood", olw=OLW_S)
        for za, zb, w in ((P + 0.16, zm - 0.04, b), (zm + 0.06, zp - 0.06, k_ - 0.03)):
            beam(face, k_ - 0.03, (-w, za), (w, zb), 0.08, "wood"); beam(face, k_ - 0.05, (w, za), (-w, zb), 0.08, "wood")
    ladder("leiter", 'x', b + 0.08, 0.0, P, zp + 0.06)
    box("plattform", (0, 0, zp + 0.05), (1.44, 1.44, 0.12), "wood:planken", bev=0.02)
    for u in (-0.5, 0.0, 0.5):
        box("traeger", (u, 0, zp - 0.05), (0.09, 1.5, 0.09), "wood_d", olw=OLW_S)
    rail("gelaender", 0.66, zp + 0.1, 0.32)
    top = posts_roof("dach", 0.58, zp + 0.1, 1.14, roof_h=0.62, over=0.12, beam_m="wood_d")
    dreh_balliste((0, 0, zp + 0.11), 0.92)
    with fx_layer("glocke", "front_cut", swing=11, period=0.9, ring=9.0, pivot=Vector((0.62, 0.62, zp + 1.18))):
        lathe("glocke", (0.62, 0.62, zp + 0.98), [(0.1, 0), (0.075, 0.05), (0.06, 0.14), (0.0, 0.18)], "gold", n=14, olw=OLW_S)
        sphere("kloeppel", (0.62, 0.62, zp + 0.975), 0.028, "iron", seg=8, olw=None)
    box("lat_arm", (0.62, -0.78, zp + 1.06), (0.05, 0.3, 0.05), "wood_d", olw=OLW_S)
    with fx_layer("haengelampe", "front_cut", swing=7, period=2.6, pivot=Vector((0.62, -0.88, zp + 1.06))):
        cyl("hl_kette", (0.62, -0.88, zp + 0.92), 0.015, 0.14, "iron", n=6, olw=None)
        box("hl_glas", (0.62, -0.88, zp + 0.83), (0.13, 0.13, 0.15), "glass", olw=OLW_S)
        lathe("hl_dach", (0.62, -0.88, zp + 0.91), [(0.11, 0), (0, 0.08)], "iron", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S)
    GLOWS.append(dict(at=Vector((0.62, -0.88, zp + 0.83)), r=0.24, color="#FFD36E"))
    flag("fahne", (0, 0, top - 0.05), T.HMAX[1] - top + 0.05 - 0.09, L=0.46, H=0.27)
    barrel("fass", (-0.1, 0.7, P), r=0.13, h=0.28)
    rod("ersatz1", (0.2, 0.7, P + 0.05), (0.62, 0.84, P + 0.05), 0.03, "wood", olw=OLW_S); rod("ersatz2", (0.18, 0.8, P + 0.05), (0.56, 0.72, P + 0.09), 0.03, "wood", olw=OLW_S)
    garden(P, [(-0.62, 0.72, 0.5, "flower")])


def turm_2():
    """Stein: Quaderturm mit auskragendem Fachwerk-Wehrgang, Uhr, Pyramidendach und Feuerschale."""
    PAL["plaster"] = ("#F7EEDB", (0.70, 0.64, 0.86), 0, False)
    P = plinth(s=1.76, h=0.16, steps=('x', 0.0, 0.6))
    s = 0.94; h = 1.72
    FOOT.append((-s / 2, s / 2, -s / 2, s / 2))
    box("fuss", (0, 0, P + 0.12), (s + 0.16, s + 0.16, 0.24), wallmat("stone_d", TOWER_PAT), bev=0.04)
    box("turm", (0, 0, P + h / 2), (s, s, h), wallmat("stone", TOWER_PAT), bev=0.03)
    quoins(s / 2, s / 2, P + 0.24, P + h - 0.1, "stone_d", name="eck")
    door('x', s / 2, -0.04, P + 0.18, 0.4, 0.62, wood="wood", frame="stone_d", studs="iron")
    window('x', s / 2, -0.04, P + 1.22, 0.18, 0.34, frame="stone_d", arch=True, cross=False, name="fx", vous="stone_d")
    window('y', s / 2, -0.06, P + 0.86, 0.18, 0.34, frame="stone_d", arch=True, cross=False, name="fy", vous="stone_d")
    zw = P + h; w = 1.3
    for face in ('x', 'y'):                        # Kragbalken
        for u in (-0.42, 0.0, 0.42):
            box("krag" + face, fp(face, s / 2 + 0.06, u, zw - 0.09, 0), fs(face, 0.11, 0.16, 0.2), "wood_d", olw=OLW_S)
    box("boden", (0, 0, zw + 0.04), (w + 0.08, w + 0.08, 0.1), "wood_d", bev=0.02)
    box("gang", (0, 0, zw + 0.36), (w, w, 0.58), "plaster", bev=0.02)
    e = w / 2
    for face in ('x', 'y'):
        for u in (-e + 0.05, -0.28, 0.28, e - 0.05):
            box("pf" + face, fp(face, e, u, zw + 0.36, 0.01), fs(face, 0.1, 0.6, 0.05), "wood_d", olw=OLW_S)
        beam(face, e + 0.01, (-0.58, zw + 0.1), (-0.3, zw + 0.6), 0.07, "wood_d"); beam(face, e + 0.01, (0.58, zw + 0.1), (0.3, zw + 0.6), 0.07, "wood_d")
        box("schwelle" + face, fp(face, e, 0, zw + 0.64, 0.01), fs(face, w + 0.06, 0.1, 0.08), "wood_d", olw=OLW_S)
    window('x', e, 0.0, zw + 0.38, 0.3, 0.28, frame="wood_d", name="gx")
    small_clock("uhr", 'y', e + 0.02, 0.0, zw + 0.35, 0.25)
    # offener Ausguck mit Balliste
    zo = zw + 0.68
    box("deck", (0, 0, zo), (w + 0.06, w + 0.06, 0.08), "wood", bev=0.02)
    rail("gelaender", e - 0.02, zo + 0.03, 0.24, n=4)
    dreh_balliste((0, 0, zo + 0.04), 0.92)
    fire("feuer", (-0.52, 0.52, zo + 0.04), 0.66)
    flag("fahne", (-0.55, -0.55, zo), 1.12, L=0.5, H=0.29, pole="wood_d")
    lantern("laterne", (0.7, 0.56, P), h=0.5)
    barrel("fass", (0.1, 0.72, P), r=0.12, h=0.26)
    garden(P, [(-0.5, 0.7, 0.48, "flower")])


def turm_3():
    """Metall: runder Turm mit Stahlbaendern, genietete Plattform, Stahlballiste unter dem Spitzhelm."""
    PAL["stone"] = ("#D9D4CC", (0.62, 0.62, 0.86), 0, False)
    P = plinth(s=1.78, h=0.18, steps=('x', 0.0, 0.62))
    r = 0.52; h = 1.95
    FOOT.append((-r, r, -r, r))
    lathe("fuss", (0, 0, P), [(r + 0.16, 0), (r + 0.05, 0.3)], wallmat("stone_d", TOWER_PAT), n=28)
    lathe("turm", (0, 0, P), [(r + 0.02, 0), (r - 0.03, h)], wallmat("stone", TOWER_PAT), n=28)
    for z in (0.62, 1.32):
        cyl(f"band{z}", (0, 0, P + z), r + 0.03, 0.12, "steel", n=28, olw=OLW_S)
        for k in range(18):
            a = 2 * math.pi * k / 18
            sphere(f"niet{z}{k}", ((r + 0.035) * math.cos(a), (r + 0.035) * math.sin(a), P + z + 0.06), 0.027, "iron", seg=8, olw=None, shadow=False)
    door('x', r - 0.02, 0.0, P + 0.14, 0.38, 0.56, wood="wood_d", frame="steel", band="steel", studs="steel")
    window('x', r - 0.03, 0.0, P + 1.02, 0.18, 0.34, frame="steel", arch=True, cross=False, name="fx")
    window('y', r - 0.03, 0.0, P + 1.02, 0.18, 0.34, frame="steel", arch=True, cross=False, name="fy")
    zp = P + h
    lathe("krag", (0, 0, zp - 0.28), [(r, 0), (0.78, 0.28), (0.78, 0.4)], "iron", n=28)
    cyl("platte", (0, 0, zp + 0.1), 0.8, 0.06, "steel", n=28, olw=OLW_S)
    crenels_round("zinne", (0, 0), 0.8, zp + 0.15, "steel", n=11, mer=0.2, h=0.2, d=0.12)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2 + math.pi / 4
        rod(f"pfosten{k}", (0.68 * math.cos(a), 0.68 * math.sin(a), zp + 0.14), (0.68 * math.cos(a), 0.68 * math.sin(a), zp + 1.2), 0.045, "steel", n=10, olw=OLW_S)
    dreh_balliste((0, 0, zp + 0.15), 0.86, wood="iron", metal="steel", tip="gold")
    cyl("helmring", (0, 0, zp + 1.16), 0.74, 0.09, "steel", n=28, olw=OLW_S)
    cone_roof("helm", (0, 0, zp + 1.22), 0.75, 0.66, "roof", rows=2, n=24)
    lathe("helmspitze", (0, 0, zp + 1.72), [(0.17, 0), (0.1, 0.1), (0.035, 0.18), (0.0, 0.52)], "steel", n=14, olw=OLW_S)
    twinkle((0, 0, zp + 2.16), 0.17)
    fire("feuer", (0.68, 0.64, P + 0.3), 0.72, bowl="steel")
    cyl("feuer_fuss", (0.68, 0.64, P), 0.045, 0.32, "iron", n=8, olw=OLW_S)
    garden(P, [(-0.45, 0.72, 0.48, "white")])
    barrel("fass", (0.7, -0.62, P), r=0.12, h=0.26)


def turm_4():
    """Magie: Rundturm, auf der offenen Krone schwebt ein grosser Angriffskristall im Zauberring."""
    P = plinth(s=1.78, h=0.13, tiers=2, shrink=0.22, steps=('x', 0.0, 0.56))
    r = 0.5; h = 2.3
    FOOT.append((-r, r, -r, r))
    lathe("fuss", (0, 0, P), [(r + 0.14, 0), (r + 0.04, 0.26)], wallmat("stone_d", TOWER_PAT), n=28)
    lathe("turm", (0, 0, P), [(r, 0), (r - 0.05, h)], wallmat("stone", TOWER_PAT), n=28)
    door('x', r - 0.02, 0.0, P + 0.12, 0.36, 0.56, wood="roof", frame="stone_d", band="gold", studs="gold")
    for face in ('x', 'y'):
        window(face, r - 0.05, 0.0, P + 1.22, 0.2, 0.42, frame="gold", glass="glass_m", arch=True, cross=False, name="f" + face)
    for k in range(5):                             # Kristallrunen, zur Kamera hin senkrecht uebereinander
        z = P + 0.62 + 0.32 * k; d = Vector((1, 1, 0)).normalized(); g = 0.075 - 0.007 * abs(k - 2)
        lathe(f"rune{k}", d * (r - 0.035) + Vector((0, 0, z)), [(0, -1.5 * g), (g, 0), (0, 1.7 * g)], "glass_m", n=6, smooth=False, olw=OLW_S, shadow=False)
        if k % 2 == 0:
            GLOWS.append(dict(at=d * (r + 0.05) + Vector((0, 0, z)), r=0.2, color="#8DEBFF"))
    zp = P + h
    lathe("krag", (0, 0, zp - 0.24), [(r - 0.05, 0), (0.7, 0.24), (0.7, 0.36)], "stone_d", n=28)
    cone = 0.7
    crenels_round("zinne", (0, 0), 0.72, zp + 0.11, "stone", n=10, mer=0.2, h=0.24, d=0.14)
    lathe("fassung", (0, 0, zp + 0.1), [(0.34, 0), (0.26, 0.12), (0.3, 0.2), (0.2, 0.2)], "gold", n=16, olw=OLW_S)
    for k in range(4):                             # Goldklauen
        a = math.pi / 4 + k * math.pi / 2 + math.pi / 4
        q = [Vector((0.28 * math.cos(a), 0.28 * math.sin(a), zp + 0.24)), Vector((0.44 * math.cos(a), 0.44 * math.sin(a), zp + 0.52)),
             Vector((0.34 * math.cos(a), 0.34 * math.sin(a), zp + 0.82))]
        rod(f"klaue{k}a", q[0], q[1], 0.042, "gold", olw=OLW_S); rod(f"klaue{k}b", q[1], q[2], 0.032, "gold", olw=OLW_S)
    kz = zp + 0.92
    with fx_layer("kristall", "front", move=(0, -4), period=3.2, phase=0.0):
        crystal("kristall", (0, 0, kz), 0.27, 0.46, 0.8, fx=True, shadow=False)
    GLOWS.append(dict(at=Vector((0, 0, kz + 0.1)), r=0.6, color="#8DEBFF"))
    schuss("licht", (0, 0, kz + 0.15), "#5AD8FF", kern="#E8FCFF", r=0.13)
    tilt = (13, -10, 0); rm = Euler([math.radians(x) for x in tilt]).to_matrix()
    torus("ring", (0, 0, kz), 0.66, 0.042, "glass_m", rot=tilt, olw=OLW_S, fx=True, shadow=False)
    ORBITS.append(dict(c=Vector((0, 0, kz)), u=rm @ Vector((0.66, 0, 0)), v=rm @ Vector((0, 0.66, 0)), n=5, period=5.5, r=0.12, color="#FFFFFF", kind="star"))
    PARTS.append(dict(at=Vector((0, 0, kz)), w=1.6, h=1.8, n=8, period=4.0, kind="mote", color="#A5F3FF"))
    twinkle((0, 0, kz + 0.62), 0.2, "#D9FBFF")
    for i, (du, dz, sc_) in enumerate(((-0.86, kz - 0.75, 0.9), (0.88, kz - 0.5, 0.75))):
        q = R_SCR * du
        with fx_layer(f"schwebe{i}", "front", move=(0, -5), period=2.7 + 0.6 * i, phase=0.35 * i):
            crystal(f"schwebe{i}", (q.x, q.y, dz), 0.1 * sc_, 0.17 * sc_, 0.28 * sc_, tilt=(0, 16 - 32 * i, 0), fx=True, shadow=False)
    crystal("bodenkristall0", (0.62, 0.6, P + 0.06), 0.09, 0.06, 0.32, tilt=(8, 14, 0)); crystal("bodenkristall1", (0.48, 0.68, P + 0.05), 0.065, 0.05, 0.2, tilt=(-16, 0, 0))
    GLOWS.append(dict(at=Vector((0.6, 0.62, P + 0.2)), r=0.24, color="#8DEBFF"))
    garden(P, [(-0.42, 0.68, 0.45, "white")])


def turm_5():
    """Legendaer: weisser Turm mit Goldkanten, Goldballiste im offenen Saeulenpavillon, Krone als Dach."""
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)
    P = plinth(s=1.8, h=0.14, tiers=2, trim="gold", side="stone_d", shrink=0.22, steps=('x', 0.0, 0.56))
    s = 0.9; h = 2.22
    FOOT.append((-s / 2, s / 2, -s / 2, s / 2))
    box("fuss", (0, 0, P + 0.1), (s + 0.14, s + 0.14, 0.2), "stone_d", bev=0.04)
    box("turm", (0, 0, P + h / 2), (s, s, h), wallmat("stone", TOWER_PAT), bev=0.03)
    for px, py in ((s / 2, s / 2), (s / 2, -s / 2), (-s / 2, s / 2)):
        box("goldecke", (px, py, P + h / 2 + 0.1), (0.09, 0.09, h - 0.2), "gold", olw=OLW_S)
    box("sims", (0, 0, P + 1.0), (s + 0.08, s + 0.08, 0.09), "gold", olw=OLW_S)
    door('x', s / 2, 0.0, P + 0.14, 0.38, 0.64, wood="roof", frame="gold", band="gold", studs="gold")
    window('x', s / 2, 0.0, P + 1.52, 0.2, 0.42, frame="gold", arch=True, cross=False, name="fx")
    banner_wall('y', s / 2, 0.0, P + h - 0.18, w=0.34, h=0.72, name="ban1")
    window('y', s / 2, 0.0, P + 0.58, 0.18, 0.34, frame="gold", arch=True, cross=False, name="fy")
    zp = P + h; w = 1.26
    lathe("krag", (0, 0, zp - 0.2), [(s / 2 * math.sqrt(2), 0), (w / 2 * math.sqrt(2), 0.2), (w / 2 * math.sqrt(2), 0.32)], "stone_d", n=4, a0=math.pi / 4, smooth=False)
    box("platte", (0, 0, zp + 0.14), (w + 0.06, w + 0.06, 0.07), "gold", olw=OLW_S)
    crenels_rect("zinne", (0, 0), w + 0.02, w + 0.02, zp + 0.17, "stone", mer=0.2, gap=0.16, h=0.2, d=0.13)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(f"saeule{sx}{sy}", (sx * 0.5, sy * 0.5, zp + 0.16), 0.05, 0.98, "gold", n=12, olw=OLW_S)
    dreh_balliste((0, 0, zp + 0.17), 0.88, wood="roof", metal="gold", tip="gold_l")
    box("pavillon", (0, 0, zp + 1.16), (1.18, 1.18, 0.1), "stone", bev=0.02)
    box("pavillon_g", (0, 0, zp + 1.23), (1.1, 1.1, 0.07), "gold", olw=OLW_S)
    top = crown("krone", (0, 0, zp + 1.25), 0.44)
    PARTS.append(dict(at=Vector((0, 0, zp + 1.2)), w=1.5, h=1.6, n=6, period=4.2, kind="star", color="#FFE08A"))
    flag("fahne", (0.7, -0.7, P), 0.98, L=0.42, H=0.26, pole="gold")
    garden(P, [(0.64, 0.66, 0.45, "flower"), (-0.42, 0.7, 0.42, "white")])


def turm_6():
    """Himmel: Marmorturm, die obere Haelfte schwebt mit Balliste und Fluegeldach ueber einem Wolkenkranz."""
    P = plinth(s=1.8, h=0.14, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.22, steps=('x', 0.0, 0.56))
    r = 0.46; h = 1.55
    FOOT.append((-r, r, -r, r))
    cyl("fuss", (0, 0, P), r + 0.1, 0.2, "gold", n=28, olw=OLW_S)
    lathe("turm", (0, 0, P), [(r, 0), (r - 0.04, h)], wallmat("marble", TOWER_PAT), n=28)
    door('x', r - 0.02, 0.0, P + 0.14, 0.36, 0.58, wood="roof", frame="gold", band="gold", studs="gold")
    window('y', r - 0.04, 0.0, P + 0.86, 0.2, 0.4, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    window('x', r - 0.04, 0.0, P + 1.1, 0.18, 0.32, frame="gold", glass="glass_m", arch=True, cross=False, name="fx")
    zp = P + h
    lathe("kranz", (0, 0, zp - 0.06), [(r, 0), (r + 0.14, 0.1), (r + 0.14, 0.2), (r - 0.06, 0.2)], "gold", n=28, olw=OLW_S)
    cyl("lichtsaeule", (0, 0, zp + 0.1), 0.19, 0.62, "glass_m", n=16, olw=OLW_S, shadow=False)
    zf = zp + 0.72
    with fx_layer("schwebeteil", "front", move=(0, -3), period=4.2, phase=0.0):
        lathe("schale", (0, 0, zf - 0.22), [(0.0, 0), (0.3, 0.06), (0.62, 0.24), (0.66, 0.36)], "marble", n=28, olw=OLW)
        cyl("schale_g", (0, 0, zf + 0.1), 0.69, 0.08, "gold", n=28, olw=OLW_S)
        crenels_round("zinne", (0, 0), 0.69, zf + 0.17, "marble", n=10, mer=0.18, h=0.16, d=0.11)
        for k in range(4):
            a = k * math.pi / 2
            cyl(f"saeule{k}", (0.6 * math.cos(a), 0.6 * math.sin(a), zf + 0.17), 0.045, 0.94, "white", n=12, olw=OLW_S)
        dreh_balliste((0, 0, zf + 0.18), 0.76, wood="white", metal="gold", tip="glass_m", traeger="schwebeteil")
        cyl("dachkranz", (0, 0, zf + 1.1), 0.66, 0.09, "gold", n=28, olw=OLW_S)
        cone_roof("dach", (0, 0, zf + 1.17), 0.68, 0.86, "roof", rows=3, n=24, tip="gold")
    for i, (du, dz, s_, mv, per) in enumerate(((-0.52, zp + 0.36, 0.36, 5, 9.5), (0.54, zp + 0.28, 0.35, -5, 11.0))):
        with fx_layer(f"wolke{i}", "front", move=(mv, 0), period=per, phase=0.3 * i):
            cloud(f"wolke{i}", Vector((0, 0, dz)) + R_SCR * du + TO_CAM * 0.4, s_, seed=i + 3)
    with fx_layer("wolke_h", "back", move=(-6, 0), period=12.0, phase=0.4):
        cloud("wolke_h", Vector((0, 0, zf + 1.1)) + R_SCR * 0.55 - TO_CAM * 0.6, 0.3, seed=9)
    ORBITS.append(dict(c=Vector((0, 0, zf + 0.9)), u=Vector((0.95, 0, 0)), v=Vector((0, 0.95, 0.2)), n=2, period=8.5, r=0.16, color="#FFFFFF", kind="bird"))
    PARTS.append(dict(at=Vector((0, 0, zp + 0.4)), w=0.6, h=0.8, n=5, period=2.4, kind="mote", color="#C8FAFF"))
    flag("fahne", (0.7, -0.7, P), 0.98, L=0.42, H=0.26, pole="gold")
    garden(P, [(0.64, 0.64, 0.45, "white"), (-0.42, 0.7, 0.42, "flower")])


def turm_7():
    """Sturm: Schieferturm mit grosser Blitzspule statt Dach, Gewitterwolke, Funken, Regen."""
    sturm_pal()
    P = plinth(s=1.8, h=0.14, tiers=2, side="stone_d", curb="stone", shrink=0.22, steps=('x', 0.0, 0.56))
    s = 0.92; h = 2.3
    FOOT.append((-s / 2, s / 2, -s / 2, s / 2))
    box("fuss", (0, 0, P + 0.12), (s + 0.16, s + 0.16, 0.24), wallmat("stone_d", TOWER_PAT), bev=0.04)
    box("turm", (0, 0, P + h / 2), (s, s, h), wallmat("stone", TOWER_PAT), bev=0.03)
    for px, py in ((s / 2, s / 2), (s / 2, -s / 2), (-s / 2, s / 2)):
        box("stahlecke", (px, py, P + h / 2 + 0.1), (0.1, 0.1, h - 0.24), "steel", olw=OLW_S)
    door('x', s / 2, 0.0, P + 0.16, 0.38, 0.6, wood="iron", frame="steel", band="steel", studs="glass_m")
    for face in ('x', 'y'):
        window(face, s / 2, 0.0, P + 1.42, 0.2, 0.46, frame="steel", glass="glass_m", arch=True, cross=False, name="f" + face, vous="stone_d", key="glass_m")
    banner_wall('y', s / 2, 0.0, P + 0.98, w=0.28, h=0.44, m="roof", trim="steel", name="ban1")
    zp = P + h; w = 1.24
    lathe("krag", (0, 0, zp - 0.2), [(s / 2 * math.sqrt(2), 0), (w / 2 * math.sqrt(2), 0.2), (w / 2 * math.sqrt(2), 0.32)], "stone_d", n=4, a0=math.pi / 4, smooth=False)
    crenels_rect("zinne", (0, 0), w + 0.04, w + 0.04, zp + 0.11, "stone", mer=0.2, gap=0.16, h=0.22, d=0.14)
    lathe("spulenfuss", (0, 0, zp + 0.1), [(0.42, 0), (0.36, 0.16), (0.2, 0.26)], "iron", n=16, olw=OLW_S)
    cyl("spulenkern", (0, 0, zp + 0.3), 0.12, 1.0, "roof", n=16, olw=OLW_S)
    for k in range(4):
        torus(f"spulenring{k}", (0, 0, zp + 0.46 + 0.22 * k), 0.32 - 0.05 * k, 0.052, "steel", n=32, k=10, olw=OLW_S, shadow=False)
    kp = Vector((0, 0, zp + 1.46))
    sphere("spulenkugel", kp, 0.21, "glass_m", seg=22, olw=OLW_S, shadow=False)
    torus("kugelring", kp, 0.27, 0.035, "steel", rot=(20, -14, 0), n=32, k=8, olw=OLW_S, shadow=False)
    ARCS.append(dict(at=kp, r=0.52, color="#C9F6FF")); ARCS.append(dict(at=Vector((0, 0, zp + 0.8)), r=0.4, color="#C9F6FF"))
    GLOWS.append(dict(at=kp, r=0.6, color="#8DEBFF"))
    POINTS["kugel"] = kp
    schuss("blitz", kp, "#8DEBFF", kern="#FFFFFF", r=0.14)
    for i, (sx, sy) in enumerate(((1, -1), (-1, 1))):
        q = (sx * 0.56, sy * 0.56, zp + 0.3)
        cyl(f"stab{i}", q, 0.03, 0.5, "steel", n=8, olw=OLW_S); sphere(f"stabk{i}", (q[0], q[1], q[2] + 0.53), 0.06, "glass_m", seg=12, olw=OLW_S, shadow=False)
        POINTS[f"stab{i}"] = Vector((q[0], q[1], q[2] + 0.55))
    cz = kp.z + 0.62
    for i, du in enumerate((-0.42, 0.42)):
        p = Vector((0, 0, cz + 0.05 * i)) + R_SCR * du - TO_CAM * 0.2
        with fx_layer(f"gewitter{i}", "back", move=(4 if i == 0 else -4, 0), period=9.0 + 1.3 * i, phase=0.3 * i):
            bot = cloud(f"gewitter{i}", p, 0.42, seed=11 + i, puffs=8)
        POINTS[f"w{i}"] = bot + R_SCR * (0.16 if i == 0 else -0.16) + TO_CAM * 0.1
    LIGHTNING.update(every=3.6, color="#C9F6FF", bolts=[
        dict(a="w0", b="kugel", layer="gewitter0"), dict(a="w1", b="kugel", layer="gewitter1"),
        dict(a="w0", b="stab0", layer="gewitter0"), dict(a="w1", b="stab1", layer="gewitter1")])
    PARTS.append(dict(at=Vector((0, 0, cz - 1.6)), w=1.5, h=3.0, n=13, period=1.1, kind="rain", color="#BFD9FF"))
    lantern("laterne", (0.7, 0.6, P), h=0.5, glass="glass_m")


def turm_8():
    """Sonne: Sandstein-Minarett, in der goldenen Laternenkammer brennt der Sonnenspiegel, Zwiebelkuppel."""
    sonne_pal()
    P = plinth(s=1.8, h=0.14, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.22, steps=('x', 0.0, 0.56))
    r = 0.48; h = 2.3
    FOOT.append((-r, r, -r, r))
    lathe("fuss", (0, 0, P), [(r + 0.13, 0), (r + 0.03, 0.26)], "stone_d", n=8, a0=math.pi / 8, smooth=False)
    lathe("turm", (0, 0, P), [(r, 0), (r - 0.05, h)], wallmat("stone"), n=8, a0=math.pi / 8, smooth=False, uv=("planar", P))
    ap = r * math.cos(math.pi / 8)
    for z in (0.86, 1.62):
        lathe(f"goldband{z}", (0, 0, P + z), [(r + 0.02, 0), (r + 0.02, 0.09)], "gold", n=8, a0=math.pi / 8, smooth=False, olw=OLW_S)
    door('x', ap, 0.0, P + 0.14, 0.32, 0.56, wood="roof", frame="gold", band="gold", studs="gold")
    window('y', ap, 0.0, P + 0.5, 0.17, 0.34, frame="gold", arch=True, cross=False, name="fy0")
    for face in ('x', 'y'):
        window(face, ap - 0.03, 0.0, P + 1.28, 0.18, 0.4, frame="gold", arch=True, cross=False, name="f" + face)
    for k in range(8):                             # blaue Rautenfliesen unter dem Balkon
        a = 2 * math.pi * k / 8
        d = Vector((math.cos(a), math.sin(a), 0))
        sphere(f"fliese{k}", d * (ap - 0.03) + Vector((0, 0, P + 1.9)), 0.085, "roof_l", sz=1.25, seg=8, olw=OLW_S, shadow=False)
    zp = P + h
    lathe("krag", (0, 0, zp - 0.24), [(r - 0.05, 0), (0.6, 0.14), (0.7, 0.24), (0.7, 0.34)], "stone", n=28)
    cyl("balkon", (0, 0, zp + 0.1), 0.74, 0.07, "gold", n=28, olw=OLW_S)
    crenels_round("bruestung", (0, 0), 0.73, zp + 0.16, "stone", n=14, mer=0.15, h=0.17, d=0.1)
    # Laternenkammer: Sonnenspiegel zwischen Goldsaeulen
    for k in range(4):
        a = math.pi * k / 2
        cyl(f"saeule{k}", (0.42 * math.cos(a), 0.42 * math.sin(a), zp + 0.16), 0.05, 0.92, "gold", n=12, olw=OLW_S)
    n = Vector((1, 0, 0.12)); m = Vector((0, 0, zp + 0.62))          # drehbarer Brennspiegel: goldene Schale, davor die Glut
    with waffe((0, 0, zp + 0.16)):
        cyl("spiegelfuss", (0, 0, zp + 0.16), 0.13, 0.07, "gold", n=16, olw=OLW_S); cyl("spiegelstab", (0, 0, zp + 0.2), 0.05, 0.14, "gold", n=10, olw=OLW_S)
        disc("spiegel_r", m - n * 0.1, n, 0.33, 0.07, "gold", olw=OLW_S)
        disc("spiegel", m - n * 0.03, n, 0.27, 0.03, "sun", olw=OLW_S * 0.7, shadow=False)
        disc("spiegel_h", m - n * 0.15, n, 0.15, 0.06, "roof", olw=OLW_S, shadow=False)
        sphere("glut", m + n * 0.07, 0.17, "sun_l", seg=22, olw=OLW_S, shadow=False)
    schuss("strahl", m + n * 0.24, "#FFB02E", kern="#FFF6CF", r=0.12)
    GLOWS.append(dict(at=Vector((0, 0, zp + 0.58)), r=0.75, color="#FFC04A"))
    cyl("kammerkranz", (0, 0, zp + 1.05), 0.53, 0.09, "gold", n=28, olw=OLW_S)
    sun_disc("sonne", Vector((0, 0, zp + 1.52)) - TO_CAM * 0.6, 0.44, spin=8.0)
    onion_k("kuppel", (0, 0, zp + 1.12), 0.46, 0.94, m="roof")
    PARTS.append(dict(at=Vector((0, 0, zp + 0.9)), w=1.6, h=1.8, n=7, period=4.2, kind="star", color="#FFE38C"))
    flag("fahne", (0.7, -0.7, P), 1.0, L=0.42, H=0.26, pole="gold")
    garden(P, [(0.64, 0.64, 0.45, "flower"), (-0.42, 0.7, 0.42, "flower")])


def turm_9():
    """Kosmos: Sternwarte; aus der geteilten Sternenkuppel ragt das grosse Teleskop, darueber Ringplanet und Mondsichel."""
    kosmos_pal()
    P = plinth(s=1.8, h=0.14, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.22, steps=('x', 0.0, 0.56))
    r = 0.47; h = 2.42
    FOOT.append((-r, r, -r, r))
    cyl("fuss", (0, 0, P), r + 0.1, 0.22, wallmat("stone_d", TOWER_PAT), n=28)
    lathe("turm", (0, 0, P), [(r, 0), (r - 0.05, h)], wallmat("stone", TOWER_PAT), n=28)
    for z in (0.94, 1.98):
        cyl(f"goldband{z}", (0, 0, P + z), r + 0.01, 0.08, "gold", n=28, olw=OLW_S)
    door('x', r - 0.02, 0.0, P + 0.16, 0.36, 0.58, wood="dome", frame="gold", band="gold", studs="gold")
    window('y', r - 0.02, 0.0, P + 0.52, 0.17, 0.32, frame="gold", glass="glass_m", arch=True, cross=False, name="fy0")
    for face in ('x', 'y'):
        window(face, r - 0.05, 0.0, P + 1.5, 0.2, 0.46, frame="gold", glass="glass_m", arch=True, cross=False, name="f" + face)
    zp = P + h
    lathe("krag", (0, 0, zp - 0.24), [(r - 0.05, 0), (0.56, 0.14), (0.68, 0.24), (0.68, 0.34)], "stone_d", n=28)
    cyl("balkon", (0, 0, zp + 0.1), 0.72, 0.07, "gold", n=28, olw=OLW_S)
    crenels_round("bruestung", (0, 0), 0.7, zp + 0.16, "stone", n=12, mer=0.16, h=0.15, d=0.1)
    cyl("trommel", (0, 0, zp + 0.14), 0.52, 0.34, "stone", n=28)
    cyl("kranz", (0, 0, zp + 0.46), 0.57, 0.07, "gold", n=28, olw=OLW_S)
    kb = (0, 0, zp + 0.52)
    # Die ganze Kuppel dreht sich mit dem Teleskop (es ist die Waffe), Sterne rundum
    dreh = waffe(kb); dreh.__enter__(); WAFFE["frei"] = ("dorn", "stab")
    dome("kuppel", kb, 0.53, 0.6, "dome")
    sterne_rund("kuppelstern", kb, 0.53, 0.6)
    d = Vector((math.cos(math.radians(30)), 0, math.sin(math.radians(30))))
    a = Vector((0.12, 0, zp + 0.74))
    rod("tele_schlitz", a + d * 0.2, a + d * 0.42, 0.2, "gold", n=20, olw=OLW_S)
    rod("tele_rohr", a + d * 0.3, a + d * 0.86, 0.14, "roof", n=20)
    rod("tele_band", a + d * 0.60, a + d * 0.66, 0.16, "gold", n=20, olw=OLW_S, shadow=False)
    rod("tele_kopf", a + d * 0.84, a + d * 1.04, 0.185, "gold", n=20)
    rod("tele_linse", a + d * 1.03, a + d * 1.06, 0.135, "glass_m", n=20, olw=OLW_S, shadow=False)
    dreh.__exit__()
    schuss("licht", a + d * 1.12, "#A78BFA", kern="#F3EDFF", r=0.13)
    cyl("dorn", (0, 0, kb[2] + 0.56), 0.09, 0.1, "gold", n=14, olw=OLW_S)
    cyl("stab", (0, 0, kb[2] + 0.64), 0.028, 0.4, "gold", n=8, olw=OLW_S)
    pc = Vector((0, 0, kb[2] + 1.18))
    with fx_layer("planet", "front", move=(0, -3), period=4.6, phase=0.0):
        sphere("planet", pc, 0.23, "planet", seg=20, olw=OLW, fx=True)
        torus("ring1", pc, 0.4, 0.032, "gold", rot=(20, -14, 0), olw=OLW_S, fx=True, shadow=False)
    with fx_layer("mond", "back", move=(0, -4), period=6.0, phase=0.5):
        crescent("mond", pc - TO_CAM * 0.6 + R_SCR * 0.6 + Vector((0, 0, 0.0)), 0.34)
    ORBITS.append(dict(c=pc, u=R_SCR * 0.6, v=TO_CAM * 0.5 + Vector((0, 0, 0.16)), n=1, period=6.5, r=0.09, color="#FFE9A6", kind="ball"))
    ORBITS.append(dict(c=pc, u=R_SCR * 0.74, v=TO_CAM * -0.62 + Vector((0, 0, 0.22)), n=3, period=9.0, r=0.08, color="#BFE3FF", kind="star"))
    for du, dz_, rr in ((-0.72, 0.18, 0.13), (-0.5, 0.46, 0.1), (0.86, -0.62, 0.12)):
        TWINKLES.append(dict(at=pc + R_SCR * du + Vector((0, 0, dz_)), r=rr, color="#FFF6D0"))
    PARTS.append(dict(at=pc + Vector((0, 0, -0.2)), w=1.8, h=1.0, n=1, period=7.0, kind="meteor", color="#EAF6FF"))
    flag("fahne", (0.7, -0.7, P), 1.0, L=0.42, H=0.26, pole="gold")
    garden(P, [(0.64, 0.64, 0.45, "white"), (-0.42, 0.7, 0.42, None)])


def turm_10():
    """Goettlich: Marmorturm mit Fluegeln, im Goldpavillon schwebt der Lichtkristall, oben Kristallkrone und Heiligenschein."""
    PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)
    P = plinth(s=1.8, h=0.15, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.22, steps=('x', 0.0, 0.56))
    r = 0.47; h = 2.36
    FOOT.append((-r, r, -r, r))
    cyl("fuss", (0, 0, P), r + 0.1, 0.2, "gold", n=28, olw=OLW_S)
    lathe("turm", (0, 0, P), [(r, 0), (r - 0.05, h)], wallmat("marble", TOWER_PAT), n=28)
    for k in range(8):                             # goldene Lisenen betonen die Hoehe
        a = 2 * math.pi * (k + 0.5) / 8
        rod(f"lisene{k}", (r * math.cos(a), r * math.sin(a), P + 0.2), ((r - 0.05) * math.cos(a), (r - 0.05) * math.sin(a), P + h - 0.1), 0.034, "gold",
            n=8, olw=OLW_S, shadow=False)
    cyl("goldband", (0, 0, P + 1.02), r + 0.03, 0.09, "gold", n=28, olw=OLW_S)
    door('x', r - 0.02, 0.0, P + 0.16, 0.36, 0.6, wood="roof", frame="gold", band="gold", studs="gold")
    window('x', r - 0.05, 0.0, P + 1.54, 0.2, 0.44, frame="gold", glass="glass_m", arch=True, cross=False, name="fx")
    window('y', r - 0.03, 0.0, P + 0.56, 0.18, 0.36, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    banner_wall('y', r - 0.06, 0.0, P + 1.98, w=0.3, h=0.56, name="ban1")
    zp = P + h
    lathe("krag", (0, 0, zp - 0.24), [(r - 0.05, 0), (0.56, 0.14), (0.68, 0.24), (0.68, 0.34)], "marble", n=28)
    cyl("balkon", (0, 0, zp + 0.1), 0.72, 0.07, "gold", n=28, olw=OLW_S)
    crenels_round("bruestung", (0, 0), 0.7, zp + 0.16, "marble", n=12, mer=0.16, h=0.15, d=0.1)
    for k in range(4):
        a = math.pi * k / 2
        cyl(f"saeule{k}", (0.46 * math.cos(a), 0.46 * math.sin(a), zp + 0.16), 0.05, 1.12, "gold", n=12, olw=OLW_S)
    with fx_layer("kristall", "front_cut", move=(0, -3), period=3.6, phase=0.0):
        crystal("lichtkristall", (0, 0, zp + 0.5), 0.24, 0.3, 0.44, fx=True, shadow=False)
    GLOWS.append(dict(at=Vector((0, 0, zp + 0.62)) + TO_CAM * 0.2, r=0.7, color="#BFF4FF"))
    schuss("strahl", (0, 0, zp + 0.62), "#7FE3FF", kern="#FFFFFF", r=0.13)
    twinkle(Vector((0, 0, zp + 0.8)) + TO_CAM * 0.3, 0.2, "#E8FCFF")
    cyl("dachkranz", (0, 0, zp + 1.26), 0.54, 0.1, "gold", n=28, olw=OLW_S)
    cone_roof("dach", (0, 0, zp + 1.33), 0.58, 0.68, "roof", rows=3, n=24)
    kz = zp + 1.88
    crystal_crown("krone", (0, 0, kz), k=0.8, main=0.7)
    halo((0, 0, kz + 0.58), 0.44, r=0.04)
    wings((0, 0, zp + 0.72), 0.42, 1.12)
    PARTS.append(dict(at=Vector((0, 0, zp + 0.5)), w=2.0, h=2.4, n=4, period=7.0, kind="feather", color="#FFFFFF"))
    PARTS.append(dict(at=Vector((0, 0, kz + 0.3)), w=1.1, h=1.4, n=5, period=3.6, kind="star", color="#E8FCFF"))
    flag("fahne", (0.7, -0.7, P), 1.0, L=0.42, H=0.26, pole="gold")
    garden(P, [(0.64, 0.64, 0.45, "white"), (-0.42, 0.7, 0.42, "white")])


BUILD = {
    # Hoehenbudget (Kacheln, Rathaus zum Vergleich 4,0 .. 6,94) und halber Grundriss
    "storage_gold": dict(slug="storage-gold", half=1.5, h=lambda L: 2.5 + 0.27 * (L - 1),
                         fn={1: gold_1, 2: gold_2, 3: gold_3, 4: gold_4, 5: gold_5, 6: gold_6, 7: gold_7, 8: gold_8,
                             9: gold_9, 10: gold_10}),
    "watchtower": dict(slug="watchtower", half=1.0, h=lambda L: 4.05 + 0.28 * (L - 1),
                       fn={1: turm_1, 2: turm_2, 3: turm_3, 4: turm_4, 5: turm_5, 6: turm_6, 7: turm_7, 8: turm_8,
                           9: turm_9, 10: turm_10}),
}


def bauen(build):
    """Rendert die auf der Kommandozeile gewaehlten Stufen des Gebaeudes TYP aus der Tabelle build."""
    b = build[TYP]
    T.HALF = b["half"]
    T.HMAX = {L: round(b["h"](L), 2) for L in range(1, 11)}
    T.run(b["slug"], b["fn"], [int(x) for x in ARGV[1].split(",")])


if __name__ == "__main__":
    bauen(BUILD)
