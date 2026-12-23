"""Schmuckteile der Oberflaeche (Schriftbaender, Goldecke, Truhe, Lorbeerkranz, Podest, Dungeon-Tor) im Look der Symbole.

  blender --background --python ui_schmuck.py -- <alle|name,name> <ausgabeordner> <aufloesung>
tools/build_ui_kopfbilder.py baut daraus und aus den abgenommenen Gebaeuden und Figuren die App-Bilder.
"""
import math, os, random, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import bpy
import town_hall_anime as T
import ui_symbole as U
from ui_symbole import *

G, K = 0.0068, 0.0044          # Umriss grosse und kleine Teile (die Bilder stehen gross auf dem Bildschirm)
BASE_PAL.update({
    "band_b":  ("#2F6BC8", (0.50, 0.55, 0.82), 0, False), "band_bd": ("#1D4690", (0.50, 0.55, 0.84), 0, False), "band_bl": ("#5C97EA", (0.52, 0.60, 0.88), 0, False),
    "band_r":  ("#CF3F3B", (0.64, 0.45, 0.62), 0, False), "band_rd": ("#8E2523", (0.62, 0.44, 0.64), 0, False), "band_rl": ("#EE6E5E", (0.70, 0.52, 0.62), 0, False),
    "band_g":  ("#77859E", (0.62, 0.64, 0.86), 0, False), "band_gd": ("#4C5870", (0.62, 0.64, 0.86), 0, False), "band_gl": ("#9DAAC0", (0.66, 0.68, 0.88), 0, False),
    "silber":  ("#C6CEDA", (0.66, 0.70, 0.88), 0, False), "bronze": ("#C97F45", (0.70, 0.54, 0.62), 0, False),
    "fels": ("#7C7F95", (0.62, 0.62, 0.86), 0, False), "fels_l": ("#A3A7BA", (0.66, 0.66, 0.88), 0, False), "fels_d": ("#5B5D74", (0.60, 0.60, 0.86), 0, False),
    "portal":  ("#7B3FD6", None, 0, True), "portal_l": ("#B98CFF", None, 0, True), "portal_d": ("#3A1C78", None, 0, True),
})


def bogenband(x0, x1, z0, z1, wölbung, n=28):
    """Band zwischen x0 und x1, das in der Mitte um `wölbung` hoeher steht."""
    f = lambda x: wölbung * math.cos(math.pi * x / 1.0)
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    return [(x, z0 + f(x)) for x in xs] + [(x, z1 + f(x)) for x in reversed(xs)]


def schriftband(art):
    m, d, l = f"band_{art}", f"band_{art}d", f"band_{art}l"
    w, h, b = 0.385, 0.092, 0.030
    f = lambda x: b * math.cos(math.pi * x)
    for sg in (-1, 1):                                                  # Enden mit Schwalbenschwanz, liegen dahinter und tiefer
        e = [(sg * 0.30, -h * 0.96 - 0.036), (sg * 0.492, -h * 0.90 - 0.050), (sg * 0.440, 0.0 - 0.044), (sg * 0.492, h * 0.86 - 0.040), (sg * 0.30, h * 0.92 - 0.036)]
        form(f"ende{sg}", e, 0.020, m, y=0.060, bev=0.004, olw=G)
        for zz in (-h * 0.70 - 0.041, h * 0.62 - 0.037):
            form(f"endstr{sg}{zz}", [(sg * 0.31, zz - 0.006), (sg * 0.474, zz - 0.012), (sg * 0.474, zz + 0.000), (sg * 0.31, zz + 0.006)], 0.003, "gold_m", y=0.038, bev=0, olw=0, shadow=False)
        form(f"falz{sg}", [(sg * w, -h + f(w)), (sg * 0.315, -h + f(w) - 0.050), (sg * 0.315, -h + 0.02), (sg * w, -h + f(w) + 0.02)], 0.012, d, y=0.030, bev=0, olw=G)
    form("band", bogenband(-w, w, -h, h, b), 0.030, m, y=0.020, bev=0.006, olw=G)
    form("licht", bogenband(-w + 0.012, w - 0.012, 0.028, h - 0.024, b), 0.002, l, y=-0.012, bev=0, olw=0, shadow=False)
    for z in (-h + 0.013, h - 0.013):
        form(f"streif{z}", bogenband(-w + 0.004, w - 0.004, z - 0.0055, z + 0.0055, b), 0.005, "gold_m", y=-0.012, bev=0, olw=K * 0.7, shadow=False)
    for sg in (-1, 1):
        form(f"niet{sg}", dreh(rund(0.030, 0.030, 0.004, cx=sg * (w - 0.034), cz=f(w - 0.034)), 45, sg * (w - 0.034), f(w - 0.034)), 0.010, "gold_l", y=-0.012, bev=0.004, olw=K)


def ecke():
    """Goldbeschlag fuer die obere linke Ecke eines Fensters."""
    R, t = 0.46, 0.115
    aussen = [(-0.5, -0.46)] + [(-0.5 + 0.16 - 0.16 * math.cos(math.radians(a)), 0.5 - 0.16 + 0.16 * math.sin(math.radians(a))) for a in range(0, 91, 10)] + [(0.46, 0.5)]
    innen = [(0.36, 0.5 - t), (0.02, 0.5 - t), (-0.13, 0.36), (-0.36, 0.13), (-0.5 + t, -0.02), (-0.5 + t, -0.36)]
    form("winkel", aussen + innen, 0.05, "gold_m", y=0.03, bev=0.022, olw=G * 2)
    form("raute", dreh(rund(0.17, 0.17, 0.02, cx=-0.29, cz=0.29), 45, -0.29, 0.29), 0.04, "gold_l", y=-0.02, bev=0.014, olw=K * 2)
    form("stein", circle(-0.29, 0.29, 0.052, 20), 0.03, "blau", y=-0.055, bev=0.014, olw=K * 2)
    for x, z in ((0.27, 0.443), (-0.443, -0.27)):
        sphere(f"niet{x}", (x, -0.02, z), 0.030, "gold_l", seg=14, olw=K * 1.6)


def _kasten():
    box("korpus", (0, 0.05, -0.27), (0.80, 0.50, 0.34), "rinde2", bev=0.02, olw=G * 1.3)
    for i in range(3):
        box(f"fuge{i}", (0, -0.205, -0.36 + 0.09 * i), (0.78, 0.004, 0.010), "wood_dd" if "wood_dd" in BASE_PAL else "nacht", olw=0, shadow=False)
    for x in (-0.335, 0.335):
        box(f"band{x}", (x, 0.045, -0.27), (0.085, 0.53, 0.355), "gold_m", bev=0.012, olw=K * 1.4)
    box("sockel", (0, 0.045, -0.43), (0.84, 0.54, 0.05), "gold_d", bev=0.012, olw=K * 1.4)
    box("kante", (0, 0.045, -0.105), (0.84, 0.54, 0.045), "gold_m", bev=0.012, olw=K * 1.4)
    for x in (-0.335, 0.335):
        for z in (-0.35, -0.19):
            sphere(f"n{x}{z}", (x, -0.222, z), 0.017, "gold_l", seg=12, olw=K * 0.9)


def _deckel():
    pts = [(-0.27, 0.0)] + [(-0.27 * math.cos(math.radians(a)), 0.02 + 0.20 * math.sin(math.radians(a))) for a in range(0, 181, 12)] + [(0.27, 0.0)]
    def tonne(n, x0, x1, k, m, olw):
        bm = bmesh.new(); A = [bm.verts.new((x0, y * k, z * k)) for y, z in pts]; B = [bm.verts.new((x1, y * k, z * k)) for y, z in pts]
        bm.faces.new(A); bm.faces.new(B[::-1])
        for i in range(len(pts)):
            j = (i + 1) % len(pts); bm.faces.new((A[i], B[i], B[j], A[j]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return mk(n, bm, m, smooth=True, sharp=35, olw=olw)
    return [tonne("deckel", -0.40, 0.40, 1.0, "rinde2", G * 1.3), tonne("db1", -0.378, -0.293, 1.055, "gold_m", K * 1.4), tonne("db2", 0.293, 0.378, 1.055, "gold_m", K * 1.4),
            tonne("db3", -0.075, 0.075, 1.05, "gold_m", K * 1.4)]


def truhe_zu():
    _kasten()
    for ob in _deckel():
        ob.data.transform(Matrix.Translation((0, 0.045, -0.08)))
    form("schloss", rund(0.17, 0.20, 0.03, cz=-0.13), 0.04, "gold_l", y=-0.225, bev=0.014, olw=K * 1.6)
    form("loch", circle(0, -0.115, 0.026, 16) , 0.004, "nacht", y=-0.268, bev=0, olw=0, shadow=False)
    form("loch2", [(-0.012, -0.12), (0.012, -0.12), (0.020, -0.185), (-0.020, -0.185)], 0.004, "nacht", y=-0.268, bev=0, olw=0, shadow=False)


def truhe_auf():
    _kasten()
    for ob in _deckel():
        ob.data.transform(Matrix.Translation((0, 0.31, -0.06)) @ Matrix.Rotation(math.radians(-74), 4, 'X') @ Matrix.Translation((0, -0.27, 0.0)))
    rnd = random.Random(5)
    lathe("berg", (0, 0.05, -0.12), [(0.355, 0.0), (0.33, 0.07), (0.23, 0.15), (0.11, 0.195), (0.0, 0.205)], "gold_m", n=30, olw=G)
    for i in range(30):
        a, q = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.uniform(0, 1)); x, y = 0.32 * q * math.cos(a), 0.24 * q * math.sin(a)
        if y > 0.12: continue
        z = 0.205 * (1 - q ** 2.2) - 0.10
        rod(f"mz{i}", (x, y + 0.05, z), (x + rnd.uniform(-0.012, 0.012), y + 0.05 - 0.018, z + 0.020), 0.052, "gold_l" if i % 3 else "gold_m", n=18, olw=K * 1.2)
    for x, z, m, r in ((-0.20, 0.03, "eis", 0.062), (0.17, 0.05, "rot_l", 0.052), (0.01, 0.12, "lila_l", 0.050)):
        form(f"st{x}", [(x + r * math.cos(math.radians(t)), z + r * math.sin(math.radians(t))) for t in range(0, 360, 60)], 0.05, m, y=-0.17, bev=0.018, olw=K * 1.4)
    form("schloss", rund(0.15, 0.13, 0.03, cz=-0.20), 0.03, "gold_l", y=-0.225, bev=0.012, olw=K * 1.6)
    form("loch", circle(0, -0.20, 0.022, 16), 0.004, "nacht", y=-0.258, bev=0, olw=0, shadow=False)


def lorbeer():
    """Goldener Kranz, oben offen."""
    for sg in (-1, 1):
        rod_pts = [(sg * 0.385 * math.sin(math.radians(a)), -0.02 - 0.385 * math.cos(math.radians(a))) for a in range(4, 152, 6)]
        for p, q in zip(rod_pts, rod_pts[1:]):
            rod(f"ast{sg}{p}", (p[0], 0.02, p[1]), (q[0], 0.02, q[1]), 0.010, "gold_d", n=8, olw=K)
        for i, a in enumerate(range(12, 156, 13)):
            x, z = sg * 0.385 * math.sin(math.radians(a)), -0.02 - 0.385 * math.cos(math.radians(a))
            for k, (kipp, gr) in enumerate(((34, 1.0), (-38, 0.92))):
                L, B = 0.150 * gr, 0.034 * gr; richt = math.radians(a - 90 + 90 + kipp)
                ux, uz = sg * math.cos(richt - 0.0), math.sin(richt)
                nx, nz = -uz, ux
                blatt = [(0, 0), (0.30, 0.86), (0.62, 0.92), (1.0, 0.0), (0.62, -0.92), (0.30, -0.86)]
                pts = [(x + ux * L * s + nx * B * t, z + uz * L * s + nz * B * t) for s, t in blatt]
                form(f"b{sg}{i}{k}", pts, 0.02, "gold_l" if k else "gold_m", y=-0.01 - 0.008 * i - 0.004 * k, bev=0.005, olw=K * 1.4)
    form("schl1", [(0, -0.40), (-0.13, -0.34), (-0.15, -0.46)], 0.03, "rot", y=-0.04, bev=0.008, olw=K * 1.4)
    form("schl2", [(0, -0.40), (0.13, -0.34), (0.15, -0.46)], 0.03, "rot", y=-0.04, bev=0.008, olw=K * 1.4)
    form("knoten", rund(0.07, 0.075, 0.02, cz=-0.402), 0.04, "rot_l", y=-0.045, bev=0.01, olw=K * 1.4)


def podest():
    for x, h, m, w in ((-0.31, 0.20, "silber", 0.31), (0.31, 0.14, "bronze", 0.31), (0.0, 0.30, "gold_m", 0.33)):
        y = 0.0 if x else -0.03
        box(f"s{x}", (x, y, -0.45 + h / 2), (w, 0.34, h), "stein_l", bev=0.012, olw=G)
        box(f"d{x}", (x, y, -0.45 + h), (w + 0.03, 0.37, 0.035), m, bev=0.010, olw=K * 1.3)
        form(f"m{x}", circle(x, -0.45 + h * 0.52, min(0.055, h * 0.30), 26), 0.02, m, y=y - 0.17, bev=0.008, olw=K * 1.3)
        form(f"st{x}", stern5(min(0.034, h * 0.19), None, x, -0.45 + h * 0.52), 0.008, "weiss_x", y=y - 0.19, bev=0, olw=0, shadow=False)


def dungeontor():
    """Felsentor mit leuchtendem Portal und Fackeln."""
    from wirtschaft_teile import fels
    for i, (x, z, r, h) in enumerate(((-0.36, -0.46, 0.17, 0.50), (0.36, -0.46, 0.17, 0.46), (-0.27, -0.10, 0.16, 0.36), (0.27, -0.12, 0.16, 0.38), (0.0, 0.10, 0.27, 0.32), (-0.45, -0.47, 0.10, 0.24), (0.46, -0.47, 0.10, 0.20))):
        fels(f"f{i}", (x, 0.16, z), r, h, seed=20 + i, olw=G)
    bogen = [(0.20 * math.cos(math.radians(a)), 0.02 + 0.20 * math.sin(math.radians(a))) for a in range(0, 181, 10)]
    form("nacht", [(0.20, -0.44)] + bogen + [(-0.20, -0.44)], 0.004, "portal_d", y=-0.02, bev=0, olw=0, shadow=False)
    for k, (s, m) in enumerate(((0.80, "portal"), (0.46, "portal_l"))):
        pts = [(x * s * (1 + 0.10 * math.sin(i * 1.9 + k)), (z + 0.16) * s - 0.16) for i, (x, z) in enumerate([(0.20, -0.40)] + bogen + [(-0.20, -0.40)])]
        form(f"glut{k}", pts, 0.004, m, y=-0.03 - 0.01 * k, bev=0, olw=0, shadow=False)
    n = 9
    for i in range(n):                                              # Bogensteine
        a0, a1 = 180 * i / n, 180 * (i + 1) / n
        p = [(r * math.cos(math.radians(a)), 0.02 + r * math.sin(math.radians(a))) for r, a in ((0.20, a0 + 1), (0.30, a0 + 1), (0.30, a1 - 1), (0.20, a1 - 1))]
        form(f"bs{i}", p, 0.08, "stein_l" if i % 2 else "stein_m", y=0.0, bev=0.010, olw=K * 1.5)
    for sg in (-1, 1):
        for j in range(4):
            form(f"ps{sg}{j}", rund(0.105, 0.108, 0.008, cx=sg * 0.25, cz=-0.385 + 0.113 * j), 0.08, "stein_m" if (j + (sg > 0)) % 2 else "stein_l", y=0.0, bev=0.010, olw=K * 1.5)
        rod(f"fk{sg}", (sg * 0.385, -0.06, -0.20), (sg * 0.385, -0.06, -0.03), 0.016, "rinde2", n=10, olw=K * 1.2)
        for q, m, y in ((1.0, "glut", -0.08), (0.62, "glut_l", -0.09)):
            form(f"fl{sg}{m}", [(sg * 0.385 + x * q, -0.03 + z * q) for x, z in ((-0.045, 0.0), (-0.052, 0.05), (-0.018, 0.09), (0.004, 0.15), (0.022, 0.08), (0.052, 0.05), (0.045, 0.0))], 0.004, m, y=y, bev=0, olw=K if m == "glut" else 0, shadow=False)
    for i, (w, z) in enumerate(((0.56, -0.455), (0.66, -0.485))):
        box(f"stufe{i}", (0, -0.10 - 0.05 * i, z), (w, 0.16, 0.035), "stein_l", bev=0.008, olw=K * 1.4)
    form("schaedel", circle(0, 0.285, 0.062, 22), 0.05, "knochen", y=-0.075, bev=0.018, olw=K * 1.5)
    form("kiefer", rund(0.070, 0.045, 0.010, cz=0.226), 0.045, "knochen", y=-0.075, bev=0.010, olw=K * 1.5)
    for sg in (-1, 1):
        form(f"auge{sg}", circle(sg * 0.024, 0.280, 0.0165, 14), 0.004, "nacht", y=-0.127, bev=0, olw=0, shadow=False)


TEILE = dict(band_blau=lambda: schriftband("b"), band_rot=lambda: schriftband("r"), band_grau=lambda: schriftband("g"), ecke=ecke,
             truhe_zu=truhe_zu, truhe_auf=truhe_auf, lorbeer=lorbeer, podest=podest, dungeontor=dungeontor)

if __name__ == "__main__":
    U.ZIEL = os.path.abspath(U.ZIEL)                                # Blender loest relative Pfade sonst gegen C:/ auf
    os.makedirs(U.ZIEL, exist_ok=True)
    for n in (list(TEILE) if U.NAMEN == "alle" else U.NAMEN.split(",")):
        sc = U.szene()
        with vorn((0, 0, 10), "cam"):
            TEILE[n]()
        T.add_outlines()
        sc.render.filepath = os.path.join(U.ZIEL, f"ui_schmuck_{n}_v01.png")
        bpy.ops.render.render(write_still=True)
    print("FERTIG")
