"""Symbole der Oberflaeche (Rohstoffe, Menue, Aktionen) im Anime-Look der Gebaeude: gleicher Baukasten, gleicher
Cel-Shader, gleiche farbige Umrisslinien, transparenter Hintergrund.

  blender --background --python ui_symbole.py -- <alle|name,name> <ausgabeordner> [aufloesung]

Jedes Symbol entsteht im vorn-Block (+X rechts, +Z oben, -Y zum Betrachter) und passt in ein Quadrat von -0,5 bis 0,5.
tools/build_ui_icons.py schneidet zu und baut die App-Bilder daraus.
"""
import math, os, random, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Matrix, Vector
import town_hall_anime as T

# Licht fuer frontale Symbole: von links oben und deutlich von vorn, damit die Vorderseiten hell sind.
T.LIGHT = (T.R_SCR * -0.52 + T.TO_CAM * 0.78 + Vector((0, 0, 0.74))).normalized()

from town_hall_anime import *
from militaer_teile import *
from militaer_teile import kolben as _kolben

ARG = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["alle", "."]
NAMEN, ZIEL = ARG[0], ARG[1]
PX = int(ARG[2]) if len(ARG) > 2 else 512
KAM = 13.0            # Kamera ueber Horizont: fast frontal, die Oberkanten bleiben sichtbar
OL = 0.016            # Umrisslinie
OD = 0.010            # Innenlinien

T.BASE_PAL.update({
    "gruen":   ("#5CC24A", (0.52, 0.72, 0.72), 0, False),
    "gruen_l": ("#A6EA74", (0.62, 0.80, 0.70), 0, False),
    "rot":     ("#DE4A48", (0.66, 0.46, 0.62), 0, False),
    "rot_l":   ("#FF8A78", (0.76, 0.56, 0.62), 0, False),
    "orange":  ("#FF9A2E", (0.86, 0.60, 0.52), 0, False),
    "lila":    ("#8B5CE6", (0.56, 0.50, 0.84), 0, False),
    "lila_l":  ("#BFA0FF", (0.66, 0.58, 0.90), 0, False),
    "blau":    ("#2F6BC8", (0.50, 0.55, 0.82), 0, False),
    "blau_l":  ("#6FA8F2", (0.52, 0.60, 0.88), 0, False),
    "eis":     ("#9BE8FF", (0.50, 0.72, 0.96), 0, False),
    "eis_l":   ("#E2FAFF", (0.66, 0.84, 1.00), 0, False),
    "eis_d":   ("#4FB4E8", (0.50, 0.62, 0.92), 0, False),
    "papier":  ("#F7E9C8", (0.80, 0.70, 0.74), 0, False),
    "papier_d": ("#DDBF87", (0.76, 0.64, 0.70), 0, False),
    "tinte":   ("#7A5A3C", (0.80, 0.80, 0.90), 0, False),
    "gold_d":  ("#C98A2B", (0.80, 0.62, 0.60), 0, False),
    "gold_m":  ("#F3BE48", (0.82, 0.62, 0.52), 0, False),       # Gold ohne Glanzfleck, fuer Flaechen
    "stahl_l": ("#DCE3EC", (0.66, 0.70, 0.88), 0, False),
    "stahl_d": ("#7C8698", (0.64, 0.66, 0.86), 0, False),
    "stein_l": ("#D9DDE4", (0.66, 0.68, 0.88), 0, False),
    "stein_m": ("#AEB4C0", (0.64, 0.66, 0.88), 0, False),
    "stein_x": ("#868E9E", (0.64, 0.66, 0.88), 0, False),
    "rinde2":  ("#8E5A33", (0.60, 0.50, 0.62), 0, False),
    "schnitt2": ("#F0CD94", (0.78, 0.64, 0.66), 0, False),
    "kern2":   ("#CF9A5C", (0.78, 0.64, 0.66), 0, False),
    "knochen": ("#F4EEDF", (0.72, 0.70, 0.88), 0, False),
    "nacht":   ("#2B2440", (0.80, 0.80, 0.95), 0, False),
    "glut":    ("#FF6A2B", None, 0, True),
    "glut_m":  ("#FFA62E", None, 0, True),
    "glut_l":  ("#FFE27A", None, 0, True),
    "weiss_x": ("#FFFFFF", None, 0, True),
    "haut":    ("#F3C49A", (0.86, 0.62, 0.66), 0, False),
})


# ---------------------------------------------------------------- Bausteine
def form(name, pts, d, m, y=0.0, bev=0.03, olw=OL, loch=None, **kw):
    """Dicke Platte mit abgeschraegter Vorderkante (gibt den Symbolen Plastik); Vorderseite bei y - d."""
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1]))
    if a > 0:
        pts = pts[::-1]
    bm = bmesh.new()
    vs = [bm.verts.new((p[0], y, p[1])) for p in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, -d, 0), verts=nv)
    if bev:
        ns = set(nv)
        ed = [e for e in bm.edges if e.verts[0] in ns and e.verts[1] in ns]
        bmesh.ops.bevel(bm, geom=ed, offset=bev, segments=1, affect='EDGES', profile=0.5, clamp_overlap=True)
    return mk(name, bm, m, olw=olw, sharp=20.0, **kw)


def ring(name, c, R, r, m, tief=0.06, olw=OL, n=40):
    """Flacher Ring zum Betrachter (Rahmen, Reif)."""
    return torus(name, c, R, r, m, n=n, k=10, rot=(90, 0, 0), olw=olw)


def glanz(name, pts, y):
    platte(name, pts, 0.004, "weiss_x", y=y, olw=0, shadow=False)


def rund(w, h, r, n=5, cx=0.0, cz=0.0):
    """Rechteck mit runden Ecken."""
    pts = []
    for sx, sz, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            pts.append((cx + sx * (w / 2 - r) + r * math.cos(t), cz + sz * (h / 2 - r) + r * math.sin(t)))
    return pts


def dreh(pts, grad, cx=0.0, cz=0.0):
    c, s = math.cos(math.radians(grad)), math.sin(math.radians(grad))
    return [(cx + (x - cx) * c - (z - cz) * s, cz + (x - cx) * s + (z - cz) * c) for x, z in pts]


def stern5(R, r=None, cx=0.0, cz=0.0, k=5):
    return [(x + cx, z + cz) for x, z in star_pts(R, r or R * 0.5, k, 90)]


def muenze(name, c, r=0.2, d=0.07, m="gold_m", rand="gold_d", zeichen="stern"):
    """Stehende Muenze zum Betrachter."""
    x, y, z = c
    form(name, circle(x, z, r, 30), d, m, y=y, bev=r * 0.12)
    torus(name + "_r", (x, y - d - 0.001, z), r * 0.74, r * 0.055, rand, n=34, k=6, rot=(90, 0, 0), olw=0, shadow=False)
    if zeichen:
        form(name + "_z", stern5(r * 0.52, r * 0.25, x, z), 0.02, "gold_l", y=y - d, bev=0.0, olw=OD * 0.7, shadow=False)


# ---------------------------------------------------------------- Rohstoffe
def holz():
    def st(n, a, b, r):
        a, b = Vector(a), Vector(b); v = (b - a).normalized()
        rod(n, a, b, r, "rinde2", n=18, olw=OL)
        rod(n + "s", b, b + v * 0.012, r * 0.88, "schnitt2", n=22, olw=0, shadow=False)
        rod(n + "k", b, b + v * 0.018, r * 0.56, "kern2", n=20, olw=0, shadow=False)
        rod(n + "l", b, b + v * 0.024, r * 0.36, "schnitt2", n=18, olw=0, shadow=False)
        rod(n + "m", b, b + v * 0.030, r * 0.13, "kern2", n=12, olw=0, shadow=False)
    d = Vector((0.40, -0.52, 0.05))
    for i, (x, z) in enumerate(((-0.17, -0.25), (0.15, -0.25), (-0.01, 0.04))):
        p = Vector((x, 0.12, z)); st(f"st{i}", p - d * 0.42, p + d * 0.42, 0.162)


def stein():
    def brocken(n, c, r, seed, m, sx=1.0, sz=0.84):
        rnd = random.Random(seed); bm = bmesh.new()
        for k in range(46):
            v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * r * rnd.uniform(0.93, 1.0)
            bm.verts.new((c[0] + v.x * sx, c[1] + v.y, c[2] + v.z * sz))
        bmesh.ops.convex_hull(bm, input=bm.verts[:])
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(24), verts=bm.verts[:], edges=bm.edges[:])
        ob = mk(n, bm, m, smooth=False, olw=OL)
        ob.data.materials.append(mat("stein_l")); ob.data.materials.append(mat("stein_x"))
        for p in ob.data.polygons:
            q = p.normal
            p.material_index = 1 if q.z > 0.45 or (q.x < -0.35 and q.z > 0.1) else (2 if q.x > 0.55 or q.z < -0.35 else 0)
    brocken("a", (0.02, 0.10, 0.06), 0.36, 4, "stein_m", 1.0, 0.92)
    brocken("b", (-0.26, -0.18, -0.24), 0.225, 9, "stein_m", 1.05)
    brocken("c", (0.25, -0.20, -0.23), 0.235, 14, "stein_m", 1.05)


def gold():
    for i, (x, y, k) in enumerate(((-0.19, 0.0, 4), (0.20, 0.05, 3))):
        for j in range(k):
            z = -0.44 + j * 0.105
            dx = 0.014 * ((j * 3 + i) % 3 - 1)
            lathe(f"m{i}{j}", (x + dx, y, z), [(0.205, 0.0), (0.225, 0.018), (0.225, 0.080), (0.205, 0.098)], "gold_m", n=34, olw=OL)
            torus(f"r{i}{j}", (x + dx, y, z + 0.049), 0.226, 0.009, "gold_d", n=34, k=5, olw=0, shadow=False)
    muenze("vorn", (0.05, -0.26, 0.10), 0.285, 0.075)
    funkel((0, 0, 0))


def juwel():
    R, h0, h1 = 0.44, 0.20, -0.46
    oben = [(R * 0.60 * math.cos(math.radians(a)), R * 0.60 * math.sin(math.radians(a))) for a in range(0, 360, 45)]
    bm = bmesh.new()
    tisch = [bm.verts.new((x, y, h0 + 0.17)) for x, y in oben]
    gurt = [bm.verts.new((R * math.cos(math.radians(a + 22.5)), R * math.sin(math.radians(a + 22.5)), h0)) for a in range(0, 360, 45)]
    sp = bm.verts.new((0, 0, h1))
    bm.faces.new(tisch)
    for i in range(8):
        j = (i + 1) % 8
        bm.faces.new((tisch[i], gurt[i], tisch[j])); bm.faces.new((tisch[j], gurt[i], gurt[j])); bm.faces.new((gurt[i], sp, gurt[j]))
    ob = mk("juwel", bm, "eis", smooth=False, olw=OL * 1.1)
    for k in ("eis_l", "eis_d", "blau_l"):
        ob.data.materials.append(mat(k))
    for p in ob.data.polygons:
        n = p.normal
        if n.z > 0.9: i = 1
        elif n.z > 0: i = 1 if n.x < -0.2 else (2 if n.x > 0.5 else 0)
        else: i = 0 if n.x < -0.3 else (3 if n.x > 0.45 else (1 if n.x < 0.1 else 2))
        p.material_index = i
    glanz("g", [(-0.27, 0.10), (-0.21, 0.13), (-0.13, -0.09), (-0.17, -0.10)], -0.42)


def barren():
    def b(n, c, s=1.0, rz=0.0):
        bm = bmesh.new()
        L, B, H, k = 0.30 * s, 0.17 * s, 0.17 * s, 0.70
        u = [bm.verts.new((sx * L, sy * B, 0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        o = [bm.verts.new((sx * L * 0.84, sy * B * k, H)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        bm.faces.new(u[::-1]); bm.faces.new(o)
        for i in range(4):
            j = (i + 1) % 4; bm.faces.new((u[i], u[j], o[j], o[i]))
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.016 * s, segments=1, affect='EDGES', profile=0.5)
        T._xf(bm, c, None, rz)
        ob = mk(n, bm, "gold_m", smooth=False, olw=OL)
        ob.data.materials.append(mat("gold_l")); ob.data.materials.append(mat("gold_d"))
        for p in ob.data.polygons:
            p.material_index = 1 if p.normal.z > 0.75 else (2 if p.normal.x > 0.55 else 0)
    b("u1", (-0.235, 0.02, -0.36), 0.80, -16); b("u2", (0.235, 0.02, -0.36), 0.80, -16); b("o", (0.0, -0.06, -0.09), 0.92, -16)
    funkel((0, 0, 0))


# ---------------------------------------------------------------- Kampf und Armee
def _schwert(n, L=0.86, w=0.064, griff="blau"):
    form(n + "kl", [(-w, 0), (w, 0), (w * 0.92, L * 0.80), (0, L), (-w * 0.92, L * 0.80)], 0.05, "stahl_l", bev=0.018)
    form(n + "kr", [(0.0, 0.03), (w * 0.70, 0.03), (w * 0.62, L * 0.78), (0.0, L * 0.92)], 0.004, "stein_m", y=-0.05, bev=0, olw=0, shadow=False)
    form(n + "pa", rund(w * 5.4, w * 1.6, w * 0.6, cz=-0.02), 0.09, "gold_m", y=0.02, bev=0.02)
    form(n + "gr", rund(w * 1.35, 0.20, 0.02, cz=-0.14), 0.07, griff, y=0.01, bev=0.018)
    form(n + "kn", circle(0, -0.265, w * 1.15, 18), 0.09, "gold_m", y=0.02, bev=0.02)


def angriff():
    for sg, y in ((1, 0.05), (-1, -0.07)):
        with lokal((-sg * 0.285, y, -0.265), kipp=sg * 43):
            _schwert(f"s{sg}", 0.80, 0.075, "rot")


def armee():
    form("rand", [(a * 1.0, b) for a, b in schild_pts(0.92)], 0.10, "gold_m", bev=0.035, olw=OL * 1.1)
    form("feld", schild_pts(0.72), 0.03, "blau", y=-0.10, bev=0.0, olw=OD)
    form("stern", stern5(0.215, 0.10, 0, 0.02), 0.04, "gold_l", y=-0.13, bev=0.018, olw=OD)


def schwert_einzel():
    with lokal((-0.24, 0, -0.24), kipp=45):
        _schwert("s", 0.86, 0.09, "blau")


def held():
    r = 0.31
    c = Vector((0, 0.02, -0.12))
    busch = [(-0.06, 0.16), (-0.16, 0.30), (-0.14, 0.44), (0.02, 0.52), (0.22, 0.47), (0.38, 0.30), (0.44, 0.08), (0.36, 0.14), (0.28, 0.20), (0.18, 0.22), (0.08, 0.18)]
    form("busch", busch, 0.12, "rot", y=0.10, bev=0.03)
    form("busch_l", [(-0.02, 0.24), (-0.07, 0.34), (0.03, 0.44), (0.17, 0.41), (0.10, 0.34), (0.05, 0.25)], 0.01, "rot_l", y=-0.02, bev=0, olw=0, shadow=False)
    helm = [(-0.33, -0.44), (-0.36, 0.02)] + arc(0, 0.02, 0.36, 180, 0, 16)[1:-1] + [(0.36, 0.02), (0.33, -0.44), (0.12, -0.50), (0.0, -0.40), (-0.12, -0.50)]
    form("helm", helm, 0.20, "stahl", y=0.08, bev=0.07, olw=OL * 1.1)
    form("schlitz", [(-0.25, 0.03), (-0.25, -0.10), (-0.075, -0.14), (-0.06, -0.38), (0.06, -0.38), (0.075, -0.14), (0.25, -0.10), (0.25, 0.03)], 0.012, "nacht", y=-0.12, bev=0, olw=OD, shadow=False)
    form("reif", rund(0.74, 0.11, 0.04, cz=0.08), 0.05, "gold_m", y=-0.115, bev=0.02, olw=OD * 1.3)
    form("nase", [(-0.05, 0.05), (0.05, 0.05), (0.04, -0.18), (0, -0.24), (-0.04, -0.18)], 0.05, "gold_m", y=-0.125, bev=0.016, olw=OD)
    glanz("g", [(-0.27, 0.17), (-0.20, 0.25), (-0.10, 0.31), (-0.13, 0.24), (-0.20, 0.17)], -0.125)


def herz():
    pts = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        pts.append((0.0285 * 16 * math.sin(t) ** 3, 0.0285 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + 0.05))
    form("herz", pts, 0.16, "rot", y=0.05, bev=0.07, olw=OL * 1.1)
    glanz("g", [(-0.30, 0.18), (-0.24, 0.28), (-0.15, 0.31), (-0.17, 0.25), (-0.23, 0.20), (-0.25, 0.12)], -0.115)


def totenkopf():
    k = arc(0, 0.10, 0.37, -28, 208, 26)
    form("schaedel", k + [(-0.22, -0.16), (-0.20, -0.40), (0.20, -0.40), (0.22, -0.16)], 0.20, "knochen", y=0.06, bev=0.06, olw=OL * 1.1)
    for sg in (-1, 1):
        form(f"auge{sg}", [(x * 1.0 + sg * 0.155, z * 1.12 + 0.05) for x, z in circle(0, 0, 0.105, 20)], 0.012, "nacht", y=-0.14, bev=0, olw=0, shadow=False)
        form(f"glut{sg}", circle(sg * 0.15, 0.05, 0.038, 14), 0.012, "glut", y=-0.152, bev=0, olw=0, shadow=False)
    form("nase", [(0, -0.05), (0.05, -0.15), (-0.05, -0.15)], 0.012, "nacht", y=-0.14, bev=0, olw=0, shadow=False)
    for x in (-0.10, 0.0, 0.10):
        form(f"zahn{x}", rund(0.022, 0.13, 0.01, cx=x, cz=-0.325), 0.012, "nacht", y=-0.14, bev=0, olw=0, shadow=False)


def zerstoerung():
    form("a", dreh(star_pts(0.52, 0.29, 9, 90), 8), 0.05, "rot", y=0.08, bev=0.02, olw=OL)
    form("b", dreh(star_pts(0.39, 0.22, 9, 90), 26), 0.05, "orange", y=0.02, bev=0.02, olw=OD)
    form("c", dreh(star_pts(0.25, 0.14, 8, 90), 10), 0.05, "glut_l", y=-0.03, bev=0.0, olw=0)
    form("d", circle(0, 0, 0.09, 18), 0.03, "weiss_x", y=-0.08, bev=0, olw=0)


def fahne():
    rod("stange", (-0.30, 0, -0.50), (-0.30, 0, 0.46), 0.034, "rinde2", n=12, olw=OL)
    sphere("knauf", (-0.30, 0, 0.47), 0.055, "gold_m", seg=16, olw=OL)
    n = 14; o = [(-0.27 + 0.70 * i / n, 0.40 + 0.045 * math.sin(i / n * 2 * math.pi)) for i in range(n + 1)]
    u = [(-0.27 + 0.70 * i / n, -0.06 + 0.045 * math.sin(i / n * 2 * math.pi)) for i in range(n + 1)]
    form("tuch", o + u[::-1], 0.05, "white", y=0.02, bev=0.012)
    form("falte", o[8:12] + u[8:12][::-1], 0.004, "stein_l", y=-0.03, bev=0, olw=0, shadow=False)


def krone():
    pts = [(-0.40, -0.26), (0.40, -0.26), (0.46, 0.20), (0.22, -0.02), (0.0, 0.34), (-0.22, -0.02), (-0.46, 0.20)]
    form("krone", pts, 0.14, "gold_m", y=0.05, bev=0.03, olw=OL * 1.1)
    form("band", rund(0.86, 0.15, 0.04, cz=-0.30), 0.19, "gold_d", y=0.07, bev=0.03)
    for x, z in ((-0.46, 0.24), (0.0, 0.38), (0.46, 0.24)):
        sphere(f"k{x}", (x, 0, z), 0.062, "gold_l", seg=16, olw=OL)
    form("j", dreh(rund(0.15, 0.15, 0.02), 45, 0, 0), 0.03, "rot", y=-0.09, bev=0.02, olw=OD)
    for sg in (-1, 1):
        form(f"j{sg}", circle(sg * 0.25, -0.30, 0.042, 14), 0.02, "eis", y=-0.12, bev=0.01, olw=OD)


def stern():
    form("stern", stern5(0.50, 0.235, 0, -0.03), 0.14, "gold_m", y=0.05, bev=0.05, olw=OL * 1.1)
    glanz("g", [(-0.05, 0.27), (0.0, 0.35), (0.0, 0.20), (-0.09, 0.10), (-0.14, 0.10)], -0.095)


# ---------------------------------------------------------------- Dorf und Menue
def bauen():
    """Hammer mit Stahlkopf und Goldring (auch als Clan-Symbol)."""
    with lokal((-0.03, 0, -0.07), kipp=38, s=0.92):
        form("stiel", rund(0.115, 0.86, 0.04, cz=-0.10), 0.09, "rinde2", y=0.03, bev=0.025)
        form("griff", rund(0.145, 0.22, 0.04, cz=-0.42), 0.11, "blau", y=0.04, bev=0.025)
        form("kopf", [(-0.36, 0.14), (-0.31, 0.10), (0.20, 0.10), (0.36, 0.17), (0.36, 0.41), (0.20, 0.48), (-0.31, 0.48), (-0.36, 0.44)], 0.24, "stahl", y=0.10, bev=0.045, olw=OL * 1.1)
        form("bahn", rund(0.10, 0.44, 0.03, cx=-0.35, cz=0.29), 0.27, "stahl_l", y=0.115, bev=0.035)
        form("ring", rund(0.16, 0.42, 0.02, cz=0.29), 0.02, "gold_m", y=-0.14, bev=0.012, olw=OD)


def inventar():
    """Truhe."""
    box("kasten", (0, 0.03, -0.24), (0.84, 0.46, 0.42), "rinde2", bev=0.02, olw=OL * 1.1)
    bm = bmesh.new(); n = 12; pr = [(0.24 * math.cos(math.pi * i / n), 0.22 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    a = [bm.verts.new((-0.43, 0.03 - y, -0.01 + z)) for y, z in pr]; b = [bm.verts.new((0.43, 0.03 - y, -0.01 + z)) for y, z in pr]
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n + 1):
        j = (i + 1) % (n + 1); bm.faces.new((a[i], b[i], b[j], a[j]))
    mk("deckel", bm, "rinde2", olw=OL * 1.1)
    for x in (-0.33, 0.33):
        box(f"bd{x}", (x, 0.02, -0.24), (0.10, 0.50, 0.43), "gold_m", bev=0.012, olw=OD * 1.2)
        q = [(0.255 * math.cos(math.pi * i / n), 0.235 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        bm = bmesh.new(); a = [bm.verts.new((x - 0.05, 0.03 - y, -0.01 + z)) for y, z in q]; b = [bm.verts.new((x + 0.05, 0.03 - y, -0.01 + z)) for y, z in q]
        bm.faces.new(a); bm.faces.new(b[::-1])
        for i in range(n + 1):
            j = (i + 1) % (n + 1); bm.faces.new((a[i], b[i], b[j], a[j]))
        mk(f"db{x}", bm, "gold_m", olw=OD * 1.2)
    box("leiste", (0, 0.02, -0.02), (0.90, 0.51, 0.07), "gold_m", bev=0.015, olw=OD * 1.2)
    form("schloss", rund(0.20, 0.23, 0.04, cz=-0.06), 0.05, "stahl_l", y=-0.23, bev=0.02, olw=OD * 1.3)
    form("loch", circle(0, -0.04, 0.032, 14), 0.006, "nacht", y=-0.28, bev=0, olw=0, shadow=False)
    form("loch2", rund(0.028, 0.08, 0.006, cz=-0.09), 0.006, "nacht", y=-0.28, bev=0, olw=0, shadow=False)


def einstellungen():
    form("rad", rad_pts(0.49, 8, 0.24), 0.14, "stahl", y=0.05, bev=0.035, olw=OL * 1.1)
    form("ring", circle(0, 0, 0.29, 30), 0.03, "blau", y=-0.09, bev=0.015, olw=OD * 1.2)
    form("nabe", circle(0, 0, 0.17, 26), 0.04, "gold_m", y=-0.12, bev=0.03, olw=OD * 1.2)
    form("loch", circle(0, 0, 0.065, 18), 0.006, "nacht", y=-0.16, bev=0, olw=0, shadow=False)


def clan():
    """Burg mit Banner."""
    for sg in (-1, 1):
        x = sg * 0.32
        form(f"t{sg}", rund(0.27, 0.72, 0.02, cx=x, cz=-0.13), 0.14, "stein_l", y=0.06, bev=0.02)
        for k in (-1, 0, 1):
            form(f"z{sg}{k}", rund(0.085, 0.10, 0.01, cx=x + k * 0.115, cz=0.26), 0.17, "stein_l", y=0.075, bev=0.012, olw=OD * 1.3)
        form(f"kr{sg}", rund(0.33, 0.09, 0.02, cx=x, cz=0.18), 0.17, "stein_m", y=0.075, bev=0.015, olw=OD * 1.3)
        form(f"f{sg}", [(x - 0.035, -0.10), (x + 0.035, -0.10)] + arc(x, 0.0, 0.035, 0, 180, 6), 0.006, "nacht", y=-0.08, bev=0, olw=0, shadow=False)
    form("mauer", rund(0.44, 0.52, 0.01, cz=-0.23), 0.10, "stein_m", y=0.08, bev=0.015)
    for k in (-1, 0, 1):
        form(f"mz{k}", rund(0.09, 0.09, 0.01, cx=k * 0.14, cz=0.06), 0.12, "stein_m", y=0.09, bev=0.012, olw=OD * 1.3)
    form("tor", [(-0.13, -0.49), (0.13, -0.49)] + arc(0, -0.28, 0.13, 0, 180, 10), 0.02, "rinde2", y=-0.02, bev=0.01, olw=OD * 1.3)
    rod("st", (0, 0.06, 0.08), (0, 0.06, 0.50), 0.018, "rinde2", n=8, olw=OD * 1.2)
    form("fa", [(0.015, 0.50), (0.30, 0.41), (0.015, 0.30)], 0.03, "blau", y=0.075, bev=0.008, olw=OD * 1.4)


def rangliste():
    """Pokal."""
    for sg in (-1, 1):
        torus(f"h{sg}", (sg * 0.31, 0.03, 0.20), 0.135, 0.036, "gold_d", n=30, k=8, rot=(90, 0, 0), olw=OL)
    lathe("kelch", (0, 0, 0), [(0.07, -0.20), (0.10, -0.14), (0.24, -0.02), (0.31, 0.16), (0.325, 0.40), (0.35, 0.42), (0.35, 0.47), (0.31, 0.47)], "gold_m", n=36, olw=OL * 1.1)
    lathe("fuss", (0, 0, 0), [(0.21, -0.33), (0.20, -0.27), (0.07, -0.23), (0.06, -0.17)], "gold_m", n=30, olw=OL)
    lathe("sockel", (0, 0, 0), [(0.27, -0.49), (0.27, -0.34), (0.24, -0.33)], "blau", n=30, olw=OL)
    form("stern", stern5(0.135, 0.062, 0, 0.20), 0.03, "gold_l", y=-0.31, bev=0.01, olw=OD)
    glanz("g", [(-0.25, 0.37), (-0.20, 0.37), (-0.17, 0.10), (-0.205, 0.10)], -0.33)


def erfolge():
    """Medaille am Band."""
    form("b1", [(-0.30, 0.50), (-0.06, 0.50), (0.10, 0.06), (-0.12, 0.06)], 0.05, "blau", y=0.06, bev=0.012)
    form("b2", [(0.30, 0.50), (0.06, 0.50), (-0.10, 0.06), (0.12, 0.06)], 0.05, "blau_l", y=0.02, bev=0.012)
    form("m", star_pts(0.335, 0.285, 14, 90), 0.09, "gold_d", y=0.0, bev=0.02, olw=OL)
    for o in [bpy.data.objects["m"]]:
        o.data.transform(Matrix.Translation((0, 0, -0.17)))
    form("m2", circle(0, -0.17, 0.25, 32), 0.03, "gold_m", y=-0.09, bev=0.02, olw=OD * 1.2)
    form("st", stern5(0.155, 0.072, 0, -0.175), 0.03, "gold_l", y=-0.12, bev=0.012, olw=OD)


def labor():
    """Rundkolben mit lila Trank."""
    k = 0.36
    form("glas", arc(0, -0.14, k, 118, 422, 34) + [(0.13, 0.38), (-0.13, 0.38)], 0.16, "eis_l", y=0.05, bev=0.05, olw=OL * 1.1)
    form("saft", [(-0.285, -0.08), (-0.12, -0.045), (0.06, -0.10), (0.285, -0.06)] + arc(0, -0.14, 0.292, 12, -192, 26)[1:], 0.02, "lila", y=-0.11, bev=0.0, olw=OD * 0.9)
    form("saft_l", [(-0.27, -0.10), (-0.12, -0.07), (0.06, -0.125), (0.27, -0.08), (0.26, -0.13), (0.06, -0.175), (-0.12, -0.12), (-0.27, -0.15)], 0.006, "lila_l", y=-0.13, bev=0, olw=0, shadow=False)
    for i, (x, z, r) in enumerate(((-0.10, -0.26, 0.045), (0.09, -0.32, 0.032), (0.13, -0.20, 0.025))):
        form(f"bl{i}", circle(x, z, r, 14), 0.006, "lila_l", y=-0.13, bev=0, olw=0, shadow=False)
    form("rand", rund(0.36, 0.09, 0.035, cz=0.37), 0.19, "gold_m", y=0.065, bev=0.02)
    form("kork", rund(0.20, 0.13, 0.03, cz=0.45), 0.13, "rinde2", y=0.04, bev=0.02)
    glanz("g", arc(0, -0.14, 0.27, 125, 165, 8) + arc(0, -0.14, 0.225, 160, 130, 8), -0.115)


def quests():
    """Schriftrolle mit Haken."""
    form("blatt", rund(0.62, 0.78, 0.02), 0.05, "papier", y=0.04, bev=0.01)
    for z in (0.40, -0.40):
        rod(f"r{z}", (-0.37, 0.0, z), (0.37, 0.0, z), 0.085, "papier_d", n=20, olw=OL)
        for sg in (-1, 1):
            rod(f"k{z}{sg}", (sg * 0.37, 0, z), (sg * 0.43, 0, z), 0.055, "gold_m", n=16, olw=OL)
    for i, z in enumerate((0.20, 0.0, -0.20)):
        form(f"h{i}", [(x - 0.19, zz + z) for x, zz in ((-0.065, 0.01), (-0.035, 0.04), (-0.012, 0.012), (0.045, 0.075), (0.078, 0.045), (-0.012, -0.05))], 0.016, "gruen" if i < 2 else "papier_d", y=-0.01, bev=0, olw=0, shadow=False)
        form(f"l{i}", rund(0.27, 0.05, 0.02, cx=0.08, cz=z), 0.01, "tinte", y=-0.01, bev=0, olw=0, shadow=False)


def season():
    """Eintrittskarte mit Stern."""
    def karte(w, h, r=0.07):
        p = [(-w, h), (w, h), (w, r)] + [(w - r * math.sin(math.radians(a)), r * math.cos(math.radians(a))) for a in range(15, 180, 15)] + [(w, -r), (w, -h), (-w, -h), (-w, -r)]
        return p + [(-w + r * math.sin(math.radians(a)), -r * math.cos(math.radians(a))) for a in range(15, 180, 15)] + [(-w, r)]
    with lokal((0, 0, 0), kipp=-18):
        form("k", karte(0.47, 0.29, 0.075), 0.08, "lila", y=0.03, bev=0.025, olw=OL * 1.1)
        form("i", rund(0.70, 0.42, 0.03), 0.012, "lila_l", y=-0.05, bev=0, olw=0, shadow=False)
        form("i2", rund(0.65, 0.37, 0.025), 0.014, "lila", y=-0.055, bev=0, olw=0, shadow=False)
        form("s", stern5(0.165, 0.078, 0, -0.005), 0.05, "gold_m", y=-0.065, bev=0.02, olw=OD * 1.2)


def dungeon():
    """Schluessel mit Totenkopf-Griff."""
    with lokal((0, 0, 0), kipp=-40):
        ob = torus("griff", (0, 0, 0.27), 0.165, 0.052, "gold_m", n=36, k=10, rot=(90, 0, 0), olw=OL * 1.1)
        form("j", dreh(rund(0.13, 0.13, 0.015, cz=0.27), 45, 0, 0.27), 0.05, "lila", y=0.025, bev=0.025, olw=OD * 1.2)
        form("schaft", rund(0.095, 0.60, 0.03, cz=-0.21), 0.09, "gold_m", y=0.045, bev=0.025)
        form("bund", rund(0.18, 0.08, 0.03, cz=0.055), 0.12, "gold_d", y=0.06, bev=0.02)
        form("b1", rund(0.20, 0.085, 0.015, cx=0.11, cz=-0.44), 0.08, "gold_m", y=0.04, bev=0.02)
        form("b2", rund(0.15, 0.085, 0.015, cx=0.09, cz=-0.29), 0.08, "gold_m", y=0.04, bev=0.02)


def shop():
    """Marktstand."""
    for x in (-0.36, 0.36):
        rod(f"p{x}", (x, 0.02, -0.48), (x, 0.02, 0.18), 0.032, "rinde2", n=10, olw=OL)
    form("rueck", rund(0.70, 0.40, 0.01, cz=-0.02), 0.02, "tinte", y=0.12, bev=0, olw=OD)
    form("theke", rund(0.90, 0.27, 0.02, cz=-0.345), 0.16, "rinde2", y=0.05, bev=0.02, olw=OL * 1.1)
    form("platte", rund(0.98, 0.08, 0.025, cz=-0.19), 0.22, "schnitt2", y=0.08, bev=0.02)
    muenze("m", (0.0, -0.11, -0.345), 0.095, 0.02, zeichen=None)
    n = 6; w = 1.02 / n
    for i in range(n):
        x0 = -0.51 + i * w; o0 = -0.42 + i * 0.84 / n
        pts = [(o0, 0.48), (o0 + 0.84 / n, 0.48), (x0 + w, 0.17)] + arc(x0 + w / 2, 0.17, w / 2, 0, -180, 8)[1:-1] + [(x0, 0.17)]
        form(f"d{i}", pts, 0.10, "rot" if i % 2 == 0 else "white", y=-0.02, bev=0.012, olw=OD * 1.4)
    for i, (x, m) in enumerate(((-0.22, "eis_d"), (0.0, "gold_m"), (0.22, "gruen"))):
        sphere(f"w{i}", (x, -0.02, -0.085), 0.078, m, seg=16, olw=OD * 1.4)


def event():
    """Flamme."""
    a = [(0.0, -0.48), (0.24, -0.42), (0.37, -0.22), (0.36, 0.0), (0.24, 0.17), (0.24, 0.04), (0.17, -0.02), (0.13, 0.20), (0.0, 0.36), (-0.06, 0.52),
         (-0.17, 0.30), (-0.28, 0.12), (-0.37, -0.10), (-0.35, -0.30), (-0.20, -0.44)]
    form("a", a, 0.12, "glut", y=0.05, bev=0.0, olw=OL * 1.1)
    form("b", [(x * 0.68, (z + 0.48) * 0.66 - 0.46) for x, z in a], 0.02, "glut_m", y=-0.07, bev=0, olw=0)
    form("c", [(x * 0.38, (z + 0.48) * 0.38 - 0.44) for x, z in a], 0.02, "glut_l", y=-0.09, bev=0, olw=0)


def schritte():
    """Aufgeschlagenes Buch."""
    for sg in (-1, 1):
        q = [(0, -0.34), (sg * 0.48, -0.26), (sg * 0.48, 0.30), (0, 0.20)]
        form(f"d{sg}", [(x * 1.04, z - 0.02) for x, z in q], 0.05, "blau", y=0.10, bev=0.015, olw=OL * 1.1)
        s = [(0, -0.29), (sg * 0.14, -0.235), (sg * 0.30, -0.235), (sg * 0.44, -0.21), (sg * 0.44, 0.33), (sg * 0.30, 0.31), (sg * 0.14, 0.30), (0, 0.23)]
        form(f"s{sg}", s, 0.09, "papier", y=0.05, bev=0.015, olw=OD * 1.4)
        for i in range(3):
            z = 0.17 - i * 0.13
            form(f"l{sg}{i}", [(sg * 0.09, z), (sg * 0.36, z + 0.022), (sg * 0.36, z - 0.022), (sg * 0.09, z - 0.045)], 0.006, "papier_d", y=-0.04, bev=0, olw=0, shadow=False)
    form("lese", [(0.15, 0.32), (0.25, 0.335), (0.25, 0.02), (0.20, 0.075), (0.15, 0.01)], 0.02, "rot", y=-0.045, bev=0, olw=OD)


def geschenk():
    box("k", (0, 0.03, -0.22), (0.72, 0.50, 0.50), "rot", bev=0.02, olw=OL * 1.1)
    box("d", (0, 0.03, 0.08), (0.84, 0.60, 0.16), "rot_l", bev=0.025, olw=OL * 1.1)
    box("b", (0, 0.02, -0.22), (0.15, 0.525, 0.505), "gold_m", bev=0.01, olw=OD * 1.2)
    box("b2", (0, 0.02, 0.08), (0.17, 0.625, 0.17), "gold_m", bev=0.01, olw=OD * 1.2)
    for sg in (-1, 1):
        form(f"sl{sg}", [(sg * x, z + 0.17) for x, z in ((0.0, 0.0), (0.10, 0.20), (0.27, 0.27), (0.35, 0.16), (0.24, 0.03))], 0.10, "gold_m", y=0.0, bev=0.03)
        form(f"sm{sg}", [(sg * x, z + 0.17) for x, z in ((0.07, 0.04), (0.13, 0.15), (0.24, 0.19), (0.26, 0.13), (0.19, 0.06))], 0.006, "gold_d", y=-0.10, bev=0, olw=0, shadow=False)
    form("kn", rund(0.13, 0.13, 0.04, cz=0.20), 0.13, "gold_l", y=0.0, bev=0.03, olw=OD * 1.3)


def zeit():
    """Taschenuhr."""
    form("gr", rund(0.14, 0.12, 0.03, cz=0.42), 0.09, "gold_d", y=0.02, bev=0.02)
    form("g", circle(0, -0.05, 0.43, 40), 0.14, "gold_m", y=0.05, bev=0.045, olw=OL * 1.1)
    form("z", circle(0, -0.05, 0.325, 36), 0.012, "white", y=-0.09, bev=0, olw=OD * 1.3)
    for k in range(4):
        a = math.radians(90 * k); x, z = 0.26 * math.sin(a), 0.26 * math.cos(a) - 0.05
        form(f"s{k}", circle(x, z, 0.028, 10), 0.006, "tinte", y=-0.102, bev=0, olw=0, shadow=False)
    form("z1", rund(0.055, 0.25, 0.02, cz=0.055), 0.016, "nacht", y=-0.104, bev=0, olw=0, shadow=False)
    form("z2", dreh(rund(0.055, 0.20, 0.02, cz=0.025), -115, 0, -0.05), 0.016, "rot", y=-0.108, bev=0, olw=0, shadow=False)
    form("n", circle(0, -0.05, 0.045, 14), 0.02, "gold_d", y=-0.112, bev=0, olw=0, shadow=False)


def schloss():
    torus("b", (0, 0.02, 0.10), 0.225, 0.062, "stahl", n=36, k=10, rot=(90, 0, 0), olw=OL)
    form("k", rund(0.70, 0.56, 0.10, cz=-0.20), 0.20, "gold_m", y=0.10, bev=0.05, olw=OL * 1.1)
    form("l", circle(0, -0.15, 0.078, 18), 0.008, "nacht", y=-0.10, bev=0, olw=0, shadow=False)
    form("l2", [(-0.032, -0.18), (0.032, -0.18), (0.055, -0.36), (-0.055, -0.36)], 0.008, "nacht", y=-0.10, bev=0, olw=0, shadow=False)


def platz():
    """Belegte Plaetze: Helm-Figur als Brustbild."""
    form("sch", [(-0.42, -0.48), (0.42, -0.48), (0.40, -0.26), (0.24, -0.12), (-0.24, -0.12), (-0.40, -0.26)], 0.14, "blau", y=0.06, bev=0.04, olw=OL * 1.1)
    form("kopf", circle(0, 0.12, 0.27, 32), 0.16, "haut", y=0.05, bev=0.05, olw=OL * 1.1)
    form("helm", arc(0, 0.12, 0.31, 0, 180, 20) + [(-0.31, 0.02), (-0.20, 0.09), (0.20, 0.09), (0.31, 0.02)], 0.20, "stahl", y=0.06, bev=0.04, olw=OL * 1.1)
    form("rand", rund(0.10, 0.36, 0.02, cz=0.30), 0.03, "gold_m", y=-0.13, bev=0.015, olw=OD * 1.2)
    for sg in (-1, 1):
        form(f"a{sg}", [(sg * 0.105 + x, 0.0 + z * 1.4) for x, z in circle(0, 0, 0.036, 12)], 0.008, "nacht", y=-0.105, bev=0, olw=0, shadow=False)


def blitz():
    form("b", [(0.10, 0.50), (-0.30, -0.06), (-0.05, -0.06), (-0.14, -0.50), (0.30, 0.10), (0.05, 0.10), (0.26, 0.50)], 0.12, "gold_m", y=0.04, bev=0.03, olw=OL * 1.1)


def hoch():
    form("p", [(0, 0.48), (0.42, 0.04), (0.18, 0.04), (0.18, -0.44), (-0.18, -0.44), (-0.18, 0.04), (-0.42, 0.04)], 0.14, "gruen", y=0.05, bev=0.05, olw=OL * 1.1)


def bewegen():
    p = []
    for k in range(4):
        p += dreh([(-0.085, 0.085), (-0.085, 0.29), (-0.175, 0.29), (0.0, 0.50), (0.175, 0.29), (0.085, 0.29)], -90 * k)
    form("p", p, 0.12, "blau_l", y=0.04, bev=0.03, olw=OL * 1.1)


def abriss():
    """Tonne."""
    form("t", [(-0.30, 0.20), (0.30, 0.20), (0.24, -0.48), (-0.24, -0.48)], 0.16, "rot", y=0.06, bev=0.035, olw=OL * 1.1)
    for x in (-0.13, 0.0, 0.13):
        form(f"r{x}", rund(0.05, 0.42, 0.02, cx=x * 0.92, cz=-0.14), 0.01, "rot_l", y=-0.10, bev=0, olw=0, shadow=False)
    form("g", rund(0.24, 0.15, 0.05, cz=0.41), 0.07, "stahl_d", y=0.02, bev=0.02)
    form("d", rund(0.78, 0.13, 0.05, cz=0.29), 0.21, "stahl_l", y=0.085, bev=0.03, olw=OL * 1.1)


def karte():
    """Landkarte mit Weg."""
    for i, (x, sg) in enumerate(((-0.31, 1), (0.0, -1), (0.31, 1))):
        q = [(x - 0.155, -0.36 - sg * 0.05), (x + 0.155, -0.36 + sg * 0.05), (x + 0.155, 0.36 + sg * 0.05), (x - 0.155, 0.36 - sg * 0.05)]
        form(f"f{i}", q, 0.06, "papier" if i != 1 else "papier_d", y=0.02, bev=0.01, olw=OL)
    form("gr", [(-0.42, -0.28), (-0.20, -0.22), (-0.22, 0.05), (-0.36, 0.10), (-0.43, -0.02)], 0.01, "gruen", y=-0.04, bev=0, olw=0, shadow=False)
    form("me", [(0.20, 0.10), (0.42, 0.06), (0.43, 0.30), (0.26, 0.28)], 0.01, "blau_l", y=-0.04, bev=0, olw=0, shadow=False)
    for i, (x, z) in enumerate(((-0.24, 0.20), (-0.12, 0.14), (-0.01, 0.03), (0.10, -0.08))):
        form(f"p{i}", circle(x, z, 0.03, 10), 0.012, "tinte", y=-0.045, bev=0, olw=0, shadow=False)
    for sg in (-1, 1):
        form(f"x{sg}", dreh(rund(0.25, 0.07, 0.02, cx=0.25, cz=-0.18), sg * 45, 0.25, -0.18), 0.02, "rot", y=-0.045 - 0.002 * sg, bev=0, olw=0, shadow=False)


def haus():
    form("k", rund(0.62, 0.50, 0.01, cz=-0.24), 0.16, "papier", y=0.06, bev=0.02, olw=OL * 1.1)
    form("t", [(-0.10, -0.485), (0.10, -0.485), (0.10, -0.24)] + arc(0, -0.24, 0.10, 0, 180, 8)[1:], 0.02, "rinde2", y=-0.10, bev=0.01, olw=OD * 1.2)
    form("s", rund(0.12, 0.26, 0.01, cx=0.25, cz=0.26), 0.12, "stein_m", y=0.08, bev=0.012)
    form("d", [(0, 0.48), (0.50, 0.02), (0.42, -0.07), (0, 0.29), (-0.42, -0.07), (-0.50, 0.02)], 0.24, "blau", y=0.10, bev=0.03, olw=OL * 1.1)
    form("g", [(0, 0.29), (0.31, 0.025), (-0.31, 0.025)], 0.14, "papier", y=0.055, bev=0, olw=0)
    form("f", circle(0, 0.11, 0.06, 16), 0.012, "glass", y=-0.088, bev=0, olw=OD * 1.2)


def suche():
    with lokal((0.0, 0, 0.0), kipp=-45):
        form("st", rund(0.13, 0.42, 0.05, cz=-0.35), 0.11, "rinde2", y=0.05, bev=0.03)
        form("bu", rund(0.16, 0.09, 0.03, cz=-0.155), 0.13, "gold_d", y=0.06, bev=0.02)
        form("gl", circle(0, 0.14, 0.23, 32), 0.03, "eis_l", y=0.02, bev=0, olw=0)
        torus("ra", (0, 0, 0.14), 0.245, 0.055, "gold_m", n=40, k=10, rot=(90, 0, 0), olw=OL * 1.1)
    glanz("g", [(-0.02, 0.27), (0.05, 0.29), (-0.07, 0.17), (-0.09, 0.21)], -0.03)


def chat():
    p = rund(0.92, 0.62, 0.16, cz=0.08)
    form("sp", [(-0.28, -0.12), (0.02, -0.18), (-0.30, -0.46)], 0.10, "white", y=0.05, bev=0.02, olw=OL * 1.1)
    form("b", p, 0.12, "white", y=0.05, bev=0.04, olw=OL * 1.1)
    form("n", [(-0.22, -0.16), (-0.03, -0.16), (-0.24, -0.34)], 0.004, "white", y=-0.052, bev=0, olw=0, shadow=False)
    for x in (-0.22, 0.0, 0.22):
        form(f"p{x}", circle(x, 0.08, 0.065, 16), 0.015, "blau", y=-0.07, bev=0, olw=0, shadow=False)


def horn():
    """Hilferuf: Signalhorn."""
    pts = arc(0.02, 0.10, 0.44, 200, 318, 16); inn = []
    n = len(pts)
    for i, a in enumerate([200 + 118 * k / (n - 1) for k in range(n)]):
        w = 0.10 + 0.24 * (i / (n - 1)) ** 1.2
        r = 0.44 - w; inn.append((0.02 + r * math.cos(math.radians(a)), 0.10 + r * math.sin(math.radians(a))))
    form("h", pts + inn[::-1], 0.14, "papier", y=0.05, bev=0.045, olw=OL * 1.1)
    form("ri", dreh(rund(0.08, 0.44, 0.03, cx=0.235, cz=-0.10), 45, 0.235, -0.10), 0.19, "gold_m", y=0.075, bev=0.025)
    form("mu", dreh(rund(0.13, 0.15, 0.03, cx=-0.375, cz=-0.03), -70, -0.375, -0.03), 0.16, "gold_m", y=0.06, bev=0.02)
    for i, (a, l) in enumerate(((78, 0.17), (48, 0.20), (18, 0.17))):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); x, z = 0.20 + 0.17 * c, 0.06 + 0.17 * s
        form(f"s{i}", dreh(rund(l, 0.055, 0.025, cx=x + l / 2, cz=z), a, x, z), 0.04, "rot", y=0.0, bev=0.012, olw=OD * 1.3)


def mond():
    a = math.radians(50); R = 0.46
    ex, ey = R * math.cos(a), R * math.sin(a); cx = 0.17; ri = math.hypot(ex - cx, ey)
    o = [(R * math.cos(t), R * math.sin(t)) for t in [a + (2 * math.pi - 2 * a) * i / 34 for i in range(35)]]
    b0, b1 = math.atan2(-ey, ex - cx) + 2 * math.pi, math.atan2(ey, ex - cx)
    i_ = [(cx + ri * math.cos(t), ri * math.sin(t)) for t in [b0 + (b1 - b0) * i / 26 for i in range(1, 26)]]
    form("m", [(x, z) for x, z in o + i_], 0.12, "gold_l", y=0.04, bev=0.035, olw=OL * 1.1)
    form("s", stern5(0.12, 0.05, 0.27, 0.10, 4), 0.06, "gold_m", y=0.02, bev=0.012, olw=OD * 1.3)


def schnee():
    p = []
    for k in range(6):
        with lokal((0, 0, 0), kipp=60 * k):
            form(f"a{k}", rund(0.085, 0.47, 0.02, cz=0.255), 0.08, "eis", y=0.04, bev=0.02)
            for sg in (-1, 1):
                form(f"z{k}{sg}", dreh(rund(0.07, 0.20, 0.02, cx=0, cz=0.39), sg * -52, 0, 0.29), 0.07, "eis", y=0.035, bev=0.018)
    form("m", [(0.16 * math.cos(math.radians(a)), 0.16 * math.sin(math.radians(a))) for a in range(0, 360, 60)], 0.12, "eis_l", y=0.06, bev=0.03)


def mauer():
    h = 0.225
    for r in range(4):
        z = -0.36 + r * h
        x = -0.48
        breiten = (0.32, 0.32, 0.32) if r % 2 == 0 else (0.16, 0.32, 0.32, 0.16)
        for i, w in enumerate(breiten):
            m = ("stein_m", "stein_l", "stein_m", "stein_x")[(r * 2 + i) % 4]
            form(f"q{r}{i}", rund(w - 0.012, h - 0.012, 0.025, cx=x + w / 2, cz=z), 0.16, m, y=0.06, bev=0.028, olw=OL * 0.9)
            x += w


def fragezeichen():
    p = arc(0, 0.20, 0.27, 175, -50, 18); r = arc(0, 0.20, 0.12, -40, 175, 14)
    form("f", p + [(0.085, -0.10), (0.085, -0.19), (-0.085, -0.19), (-0.085, -0.02), (0.03, 0.08)] + r[2:], 0.12, "gold_m", y=0.04, bev=0.03, olw=OL * 1.1)
    form("p", circle(0, -0.36, 0.105, 22), 0.12, "gold_m", y=0.04, bev=0.03, olw=OL * 1.1)


# ---------------------------------------------------------------- Zeichen (Knoepfe)
def haken():
    form("h", [(-0.46, 0.02), (-0.28, 0.20), (-0.12, 0.03), (0.28, 0.40), (0.46, 0.21), (-0.12, -0.36)], 0.13, "gruen", y=0.05, bev=0.045, olw=OL * 1.1)


def kreuz():
    a, b = 0.13, 0.42
    form("k", dreh([(-a, b), (a, b), (a, a), (b, a), (b, -a), (a, -a), (a, -b), (-a, -b), (-a, -a), (-b, -a), (-b, a), (-a, a)], 45), 0.12, "white", y=0.05, bev=0.035, olw=OL * 1.1)


def zurueck():
    form("p", [(-0.46, 0), (-0.02, 0.42), (-0.02, 0.18), (0.44, 0.18), (0.44, -0.18), (-0.02, -0.18), (-0.02, -0.42)], 0.13, "white", y=0.05, bev=0.045, olw=OL * 1.1)


def tausch():
    for sg, m in ((1, "gruen"), (-1, "blau_l")):
        q = [(0.46, 0.21), (0.16, 0.46), (0.16, 0.30), (-0.42, 0.30), (-0.42, 0.12), (0.16, 0.12), (0.16, -0.04)]
        form(f"p{sg}", [(x * sg, z * sg) for x, z in q], 0.12, m, y=0.05, bev=0.035, olw=OL * 1.1)


def menue():
    for z in (0.28, 0.0, -0.28):
        form(f"b{z}", rund(0.84, 0.17, 0.07, cz=z), 0.13, "white", y=0.05, bev=0.04, olw=OL * 1.1)


def plus():
    a, b = 0.125, 0.42
    form("k", [(-a, b), (a, b), (a, a), (b, a), (b, -a), (a, -a), (a, -b), (-a, -b), (-a, -a), (-b, -a), (-b, a), (-a, a)], 0.12, "white", y=0.05, bev=0.035, olw=OL * 1.1)


def minus():
    form("k", rund(0.84, 0.25, 0.03), 0.12, "white", y=0.05, bev=0.035, olw=OL * 1.1)


# ---------------------------------------------------------------- nur Clan-Banner
def axt_symbol():
    with lokal((-0.03, 0, -0.03), kipp=24, s=0.88):
        form("st", rund(0.10, 0.98, 0.04), 0.08, "rinde2", y=0.04, bev=0.025)
        for sg in (-1, 1):
            form(f"bl{sg}", [(sg * x, z) for x, z in ((0.03, 0.17), (0.03, 0.37), (0.17, 0.40), (0.33, 0.50), (0.41, 0.28), (0.33, 0.05), (0.17, 0.14))], 0.09, "stahl_l", y=0.05, bev=0.035, olw=OL * 1.1)
        form("ba", rund(0.16, 0.24, 0.03, cz=0.27), 0.12, "gold_m", y=0.06, bev=0.02)


def baum():
    rod("st", (0, 0, -0.50), (0, 0, -0.24), 0.075, "rinde2", n=14, olw=OL)
    for i, (z, w, h) in enumerate(((-0.30, 0.44, 0.42), (-0.06, 0.35, 0.36), (0.16, 0.25, 0.34))):
        form(f"l{i}", [(-w, z), (-w * 0.5, z - 0.05), (0, z), (w * 0.5, z - 0.05), (w, z), (0, z + h)], 0.12, "leaf" if i else "leaf_d", y=0.05 - i * 0.03, bev=0.03, olw=OL)


def anker():
    torus("ri", (0, 0.0, 0.40), 0.085, 0.034, "stahl", n=26, k=8, rot=(90, 0, 0), olw=OL)
    form("sch", rund(0.105, 0.74, 0.03, cz=-0.06), 0.10, "stahl", y=0.05, bev=0.03)
    form("qu", rund(0.44, 0.095, 0.04, cz=0.20), 0.12, "stahl", y=0.06, bev=0.025)
    p = arc(0, -0.02, 0.44, 205, 335, 20) + arc(0, 0.05, 0.37, 325, 215, 18)
    form("bo", p, 0.10, "stahl", y=0.05, bev=0.03, olw=OL * 1.1)
    for sg in (-1, 1):
        form(f"sp{sg}", [(sg * 0.48, -0.04), (sg * 0.47, -0.30), (sg * 0.27, -0.16)], 0.12, "stahl_l", y=0.06, bev=0.025)


def wolf():
    k = [(-0.42, 0.50), (-0.16, 0.30), (0.16, 0.30), (0.42, 0.50), (0.44, 0.06), (0.36, -0.10), (0.20, -0.22), (0.10, -0.46), (-0.10, -0.46), (-0.20, -0.22), (-0.36, -0.10), (-0.44, 0.06)]
    form("k", k, 0.14, "stein_x", y=0.05, bev=0.04, olw=OL * 1.1)
    form("s", [(-0.36, -0.06), (-0.13, 0.04), (0, 0.20), (0.13, 0.04), (0.36, -0.06), (0.18, -0.20), (0.085, -0.42), (-0.085, -0.42), (-0.18, -0.20)], 0.02, "stein_l", y=-0.09, bev=0, olw=OD)
    for sg in (-1, 1):
        form(f"o{sg}", [(sg * 0.36, 0.39), (sg * 0.22, 0.28), (sg * 0.36, 0.20)], 0.01, "nacht", y=-0.09, bev=0, olw=0, shadow=False)
        form(f"a{sg}", [(sg * 0.27, 0.10), (sg * 0.09, 0.0), (sg * 0.22, -0.01)], 0.016, "glut_l", y=-0.105, bev=0, olw=OD * 0.8, shadow=False)
    form("n", [(-0.075, -0.30), (0.075, -0.30), (0, -0.40)], 0.02, "nacht", y=-0.11, bev=0, olw=0, shadow=False)


def drache():
    k = [(-0.10, 0.40), (-0.28, 0.50), (-0.20, 0.27), (-0.46, 0.34), (-0.31, 0.12), (-0.46, 0.02), (-0.26, -0.08), (-0.30, -0.42), (0.02, -0.32), (0.20, -0.27), (0.42, -0.30), (0.47, -0.16),
         (0.34, -0.10), (0.49, -0.02), (0.44, 0.10), (0.18, 0.28)]
    form("k", k, 0.14, "rot", y=0.05, bev=0.035, olw=OL * 1.1)
    form("a", [(0.02, 0.17), (0.20, 0.10), (0.05, 0.06)], 0.02, "glut_l", y=-0.09, bev=0, olw=OD, shadow=False)
    form("nl", circle(0.38, 0.03, 0.028, 10), 0.012, "nacht", y=-0.09, bev=0, olw=0, shadow=False)
    form("ma", [(0.06, -0.12), (0.34, -0.10), (0.46, -0.14), (0.20, -0.19)], 0.012, "nacht", y=-0.09, bev=0, olw=0, shadow=False)
    for i, x in enumerate((0.16, 0.26, 0.36)):
        form(f"z{i}", [(x - 0.03, -0.105), (x + 0.03, -0.10), (x, -0.165)], 0.02, "knochen", y=-0.09, bev=0, olw=0, shadow=False)
    form("s", [(-0.24, -0.14), (-0.06, -0.16), (0.02, -0.28), (-0.25, -0.35)], 0.012, "orange", y=-0.09, bev=0, olw=0, shadow=False)


# ---------------------------------------------------------------- Waffengattungen (Einheiten ohne eigene Grafik)
def bogen():
    with lokal((-0.02, 0, 0), kipp=-45):
        p = [(0.36 * math.cos(math.radians(a)) - 0.10, 0.46 * math.sin(math.radians(a))) for a in range(-80, 81, 8)]
        i = [(0.265 * math.cos(math.radians(a)) - 0.10, 0.42 * math.sin(math.radians(a))) for a in range(80, -81, -8)]
        form("bo", p + i, 0.08, "rinde2", y=0.04, bev=0.025, olw=OL * 1.1)
        form("gr", rund(0.12, 0.17, 0.03, cx=0.215, cz=0), 0.11, "blau", y=0.055, bev=0.025)
        rod("se", (-0.05, 0.0, 0.44), (-0.05, 0.0, -0.44), 0.011, "white", n=8, olw=OD)
        form("pf", rund(0.72, 0.05, 0.015, cx=0.06), 0.04, "schnitt2", y=-0.05, bev=0.008, olw=OD * 1.3)
        form("sp", [(0.56, 0), (0.37, 0.10), (0.41, 0), (0.37, -0.10)], 0.05, "stahl_l", y=-0.045, bev=0.012, olw=OD * 1.3)
        for sg in (-1, 1):
            form(f"fe{sg}", [(-0.33, sg * 0.02), (-0.18, sg * 0.02), (-0.25, sg * 0.105), (-0.40, sg * 0.105)], 0.03, "rot", y=-0.05, bev=0, olw=OD * 1.2)


def hufeisen():
    a = arc(0, 0.06, 0.42, 235, -55, 30); b = arc(0, 0.06, 0.235, -62, 242, 26)
    form("h", a + [(0.25, -0.44), (0.105, -0.40)] + b + [(-0.105, -0.40), (-0.25, -0.44)], 0.13, "stahl", y=0.05, bev=0.04, olw=OL * 1.1)
    for g in (200, 150, 110, 70, 30, -20):
        x, z = 0.328 * math.cos(math.radians(g)), 0.06 + 0.328 * math.sin(math.radians(g))
        form(f"n{g}", circle(x, z, 0.036, 12), 0.012, "nacht", y=-0.08, bev=0, olw=0, shadow=False)


def katapult():
    for x in (-0.27, 0.27):
        form(f"r{x}", circle(x, -0.33, 0.165, 26), 0.10, "rinde2", y=-0.06, bev=0.02)
        form(f"n{x}", circle(x, -0.33, 0.06, 14), 0.03, "gold_m", y=-0.16, bev=0.012, olw=OD * 1.2)
    form("bal", rund(0.92, 0.115, 0.03, cz=-0.21), 0.12, "schnitt2", y=0.02, bev=0.025)
    form("st", [(-0.02, -0.18), (0.09, -0.18), (0.17, 0.12), (0.08, 0.12)], 0.08, "rinde2", y=0.10, bev=0.015)
    with lokal((-0.18, 0, -0.18), kipp=28):
        form("arm", rund(0.085, 0.66, 0.03, cz=0.29), 0.09, "schnitt2", y=0.03, bev=0.02)
    form("sch", arc(0.17, 0.33, 0.185, 175, 365, 14), 0.14, "rinde2", y=0.06, bev=0.025)
    sphere("stein", (0.17, -0.01, 0.37), 0.155, "stein_m", seg=18, olw=OL)


def zauberstab():
    with lokal((-0.02, 0, -0.02), kipp=40):
        form("stab", rund(0.085, 0.72, 0.035, cz=-0.13), 0.08, "rinde2", y=0.04, bev=0.025)
        form("bund", rund(0.14, 0.075, 0.03, cz=0.19), 0.11, "gold_m", y=0.055, bev=0.02)
        form("kr", [(0, 0.55), (0.135, 0.38), (0.075, 0.21), (-0.075, 0.21), (-0.135, 0.38)], 0.14, "lila", y=0.07, bev=0.045, olw=OL * 1.1)
    for i, (x, z, rr) in enumerate(((-0.17, 0.34, 0.11), (0.03, 0.03, 0.0), (0.42, 0.02, 0.085), (0.06, 0.47, 0.06))):
        if rr:
            form(f"s{i}", stern5(rr, rr * 0.4, x, z, 4), 0.04, "gold_l", y=0.0, bev=0.008, olw=OD * 1.3)


SYMBOLE = dict(
    bogen=bogen, hufeisen=hufeisen, katapult=katapult, zauberstab=zauberstab,
    holz=holz, stein=stein, gold=gold, juwel=juwel, barren=barren,
    angriff=angriff, armee=armee, held=held, herz=herz, totenkopf=totenkopf, zerstoerung=zerstoerung, fahne=fahne, krone=krone, stern=stern,
    bauen=bauen, inventar=inventar, einstellungen=einstellungen, clan=clan, rangliste=rangliste, erfolge=erfolge, labor=labor, quests=quests,
    season=season, dungeon=dungeon, shop=shop, event=event, schritte=schritte, geschenk=geschenk, zeit=zeit, schloss=schloss, platz=platz,
    blitz=blitz, hoch=hoch, bewegen=bewegen, abriss=abriss, karte=karte, haus=haus, suche=suche, chat=chat, horn=horn, mond=mond, schnee=schnee,
    mauer=mauer, frage=fragezeichen, haken=haken, kreuz=kreuz, zurueck=zurueck, tausch=tausch, menue=menue, plus=plus, minus=minus,
    schwert=schwert_einzel, axt=axt_symbol, baum=baum, anker=anker, wolf=wolf, drache=drache,
)


def szene():
    sc = T.setup_scene()
    sc.render.resolution_x = sc.render.resolution_y = PX
    sc.eevee.taa_render_samples = 32
    e = math.radians(KAM)
    d = T.TO_CAM * math.cos(e) + Vector((0, 0, math.sin(e)))
    co = sc.camera; co.data.ortho_scale = 1.24
    co.location = Vector((0, 0, 10)) + d * 20; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    T.PAL.clear(); T.PAL.update(T.BASE_PAL); T.reset_registers()
    T.CUR_H[0] = 1.0                          # Symbole stehen auf z = 10, also ueber dem Hoehenverlauf: volle, warme Farbe
    return sc


if __name__ == "__main__":
    os.makedirs(ZIEL, exist_ok=True)
    namen = list(SYMBOLE) if NAMEN == "alle" else NAMEN.split(",")
    for n in namen:
        sc = szene()
        with vorn((0, 0, 10), "cam"):
            SYMBOLE[n]()
        T.add_outlines()
        sc.render.filepath = os.path.join(ZIEL, f"ui_symbol_{n}_v01.png")
        bpy.ops.render.render(write_still=True)
    print("FERTIG", len(namen))
