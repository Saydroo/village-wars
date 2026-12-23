"""Kampfplatz im Dungeon: runder Steinboden in einer Hoehle, Portal der Gegner hinten rechts, Treppe der eigenen Armee vorn links.

  blender -b --factory-startup --python dungeon_arena.py -- arena <ausgabedatei> <pixel je weltpixel>

Gleiche Kamera und gleicher Massstab wie die Dorfkarte. Mitte des Bodens = Bildmitte + MITTE_Y (Weltpixel).
Schirm-x = (y - x) * 32, Schirm-y = (x + y) * 16 - z * 39.2; die Feuer stehen danach in FEUER (tools/build_ui_szenen.py uebernimmt sie).
"""
import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from boden_anime import *
import town_hall_anime as T
from wirtschaft_teile import farbe, fels, zacke, kristallbund

BREITE, HOEHE = 660, 1240                          # Weltpixel
MITTE_Y = 90                                       # Boden sitzt unter der Bildmitte, oben ist Platz fuer die Hoehle
R = 6.2
# x, y, z der Flammen; die letzten beiden leuchten vor dem Tor (dort steht keine Schale).
FEUER = [(-3.2, -4.75, 2.62), (-4.75, 3.2, 2.62), (4.6, -4.4, 1.32), (4.6, 4.4, 1.32), (-6.5, -2.15, 2.5), (-6.5, 2.15, 2.5)]


def farben():
    farbe("boden", "#A29BB8", (0.62, 0.60, 0.88), 0.18, 0.13); farbe("rand", "#8078A0", (0.60, 0.58, 0.88)); farbe("saeule", "#B4ADC8", (0.62, 0.60, 0.90))
    farbe("hoehle", "#5B5283", (0.58, 0.54, 0.88), 0.20, 0.16); farbe("klippe", "#4A4272", (0.56, 0.52, 0.88), 0.18, 0.18)
    PAL.update({"rune": ("#B795FF", None, 0, True), "rune_d": ("#8D7BC4", None, 0, True), "p0": ("#331A6E", None, 0, True), "p1": ("#6A35C9", None, 0, True), "p2": ("#A871FF", None, 0, True), "p3": ("#E6D2FF", None, 0, True),
                "fern0": ("#2C2557", None, 0, True), "fern1": ("#383069", None, 0, True), "lila": ("#B07BFF", (0.52, 0.44, 0.94), 1.0, False), "glut": ("#FF8A2B", None, 0, True), "glut_l": ("#FFE27A", None, 0, True),
                "tuch": ("#B8323A", (0.60, 0.42, 0.64), 0, False), "tuch_b": ("#2A5AA0", (0.46, 0.52, 0.84), 0, False)})


def stein(name, r0, r1, a0, a1, z0, z1, m, n=5, **kw):
    """Ringstueck als Steinplatte."""
    p = [(r * math.cos(a0 + (a1 - a0) * i / n), r * math.sin(a0 + (a1 - a0) * i / n)) for r, ks in ((r1, range(n + 1)), (r0, range(n, -1, -1))) for i in ks]
    if r0 < 0.01:
        p = p[:n + 1] + [(0, 0)]
    return T.prism(name, (0, 0, z0), (1, 0, 0), (0, 1, 0), (0, 0, 1), p, z1 - z0, m, smooth=False, **kw)


def flammring(name, r0, r1, z, m, n=72):
    bm = bmesh.new(); A, B = ([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r in (r0, r1))
    for i in range(n):
        bm.faces.new((A[i], B[i], B[(i + 1) % n], A[(i + 1) % n]))
    mk(name, bm, m, smooth=False, olw=0, shadow=False)


def flamme(name, x, y, z, s=1.0):
    for q, m, v in ((1.0, "glut", 0.0), (0.58, "glut_l", 0.10)):
        pts = [(u * q * s, w * q * s) for u, w in ((-0.17, 0.0), (-0.23, 0.18), (-0.15, 0.36), (-0.10, 0.30), (-0.02, 0.66), (0.07, 0.36), (0.13, 0.44), (0.23, 0.18), (0.17, 0.0))]
        T.cam_prism(f"{name}{m}", Vector((x, y, z)) + TO_CAM * (0.1 + v), pts, 0.02, m, olw=OLW_S if m == "glut" else 0, smooth=False, shadow=False)


def saeule(name, x, y, h):
    box(name + "_fuss", (x, y, 0.14), (0.92, 0.92, 0.28), "rand_l", bev=0.05)
    k = max(2, round(h / 0.62))
    for i in range(k):
        cyl(f"{name}_t{i}", (x, y, 0.28 + h * i / k), 0.33 - 0.015 * i, h / k - 0.02, "saeule" if i % 2 else "saeule_l", n=12, smooth=False)
    box(name + "_kopf", (x, y, 0.28 + h + 0.09), (0.86, 0.86, 0.18), "rand_l", bev=0.04)
    lathe(name + "_schale", (x, y, 0.28 + h + 0.18), [(0.14, 0.0), (0.36, 0.16), (0.42, 0.30), (0.34, 0.30), (0.0, 0.22)], "iron", n=16)
    flamme(name + "_f", x, y, 0.28 + h + 0.42)


def portal():
    x = -R + 0.10; w, h = 2.7, 3.5; r = w / 2; zc = h - r
    for sg in (-1, 1):                             # Felsen, in die das Tor gemauert ist
        fels(f"tf{sg}", (x - 0.9, sg * 2.35, -0.3), 1.25, 4.9, 40 + sg, ton="hoehle"); fels(f"tg{sg}", (x - 1.3, sg * 1.0, 2.2), 1.35, 3.6, 44 + sg, ton="hoehle")
    T.fprism("t_loch", 'x', x, [(-r, 0), (r, 0)] + arc(0, zc, r, 0, 180, 18), 0.03, "p0", olw=0, shadow=False)
    for k, (s, m) in enumerate(((0.86, "p1"), (0.60, "p2"), (0.30, "p3"))):   # Wirbel
        pts = []
        for i in range(40):
            a = 2 * math.pi * i / 40; q = s * (1 + 0.11 * math.sin(5 * a + k * 1.7)); pts.append((r * q * math.cos(a), h * 0.47 + h * 0.47 * q * math.sin(a)))
        T.fprism(f"t_w{k}", 'x', x, pts, 0.02, m, off=0.03 + 0.025 * k, olw=0, shadow=False, smooth=False)
    for sg in (-1, 1):
        for j in range(4):
            box(f"t_pf{sg}{j}", (x + 0.12, sg * (r + 0.24), zc * (j + 0.5) / 4), (0.46, 0.50, zc / 4 - 0.02), "saeule" if (j + (sg > 0)) % 2 else "saeule_l", bev=0.04)
    T.arch_ring("t_bogen", 'x', x - 0.1, 0, zc, r + 0.0, r + 0.52, "saeule_l", n=9, key="gold", d=0.44)
    for i, d in enumerate((0.0, 0.45)):
        box(f"t_st{i}", (x + 0.45 + d, 0, 0.14 - 0.07 * i), (0.5, 3.6 + 0.5 * i, 0.28 - 0.14 * i), "rand_l", bev=0.03)
    for sg in (-1, 1):                             # rote Banner der Gegner
        u, zt, b, l = sg * 2.62, 3.25, 0.74, 1.55; px = x + 0.42
        T.fprism(f"b{sg}", 'x', px, [(u - b / 2, zt), (u + b / 2, zt), (u + b / 2, zt - l), (u, zt - l - 0.32), (u - b / 2, zt - l)], 0.05, "tuch")
        T.fprism(f"bs{sg}", 'x', px, [(u - b / 2, zt - l), (u, zt - l - 0.32), (u + b / 2, zt - l), (u + b / 2, zt - l + 0.12), (u, zt - l - 0.20), (u - b / 2, zt - l + 0.12)], 0.02, "gold", off=0.05, olw=0)
        T.fprism(f"bt{sg}", 'x', px, [(u + p, zt - 0.72 + q) for p, q in T.star_pts(0.27, 0.11, 4, 90)], 0.02, "gold", off=0.05, olw=OLW_S)
        box(f"bq{sg}", (px + 0.03, u, zt + 0.04), (0.10, b + 0.2, 0.10), "gold", olw=OLW_S)


def treppe():
    for i in range(6):
        box(f"st{i}", (R + 0.15 + 0.42 * i, 0, -0.18 - 0.24 * i), (0.46, 3.0, 0.30), "rand_l" if i % 2 else "boden_l", bev=0.03)
        fels(f"stf{i}", (R + 0.15 + 0.42 * i, 1.75, -1.6 - 0.24 * i), 0.45, 1.5, 300 + i, ton="klippe"); fels(f"stg{i}", (R + 0.15 + 0.42 * i, -1.75, -1.6 - 0.24 * i), 0.45, 1.5, 320 + i, ton="klippe")
    for sg in (-1, 1):                             # blaue Fahnen der eigenen Armee
        cyl(f"fp{sg}", (R - 0.25, sg * 1.95, 0.0), 0.06, 2.3, "gold", n=10, olw=OLW_S); sphere(f"fk{sg}", (R - 0.25, sg * 1.95, 2.38), 0.13, "gold_l", seg=12, olw=OLW_S)
        z = 2.18; T.cam_prism(f"ft{sg}", (R - 0.25, sg * 1.95, z), [(0.05, 0.0), (1.02, -0.10), (0.78, -0.36), (1.02, -0.66), (0.05, -0.62)], 0.05, "tuch_b")


def boden():
    rnd = random.Random(4); ringe = ((0.0, 0.95, 1), (0.95, 2.05, 8), (2.05, 3.2, 13), (3.2, 4.4, 18), (4.4, 5.6, 24))
    for j, (r0, r1, n) in enumerate(ringe):
        for i in range(n):
            a0 = 2 * math.pi * (i + 0.5 * (j % 2)) / n
            m = "boden_l" if (i * 7 + j * 3) % 5 == 0 else ("boden_d" if (i * 5 + j) % 6 == 0 else "boden")
            stein(f"p{j}_{i}", r0, r1, a0, a0 + 2 * math.pi / n, -0.25, 0.0 - 0.012 * rnd.random(), m, n=30 if n == 1 else 5, olw=OLW_S)
    for i in range(30):                            # Rand aus hellen Steinen
        a0 = 2 * math.pi * i / 30; stein(f"r{i}", 5.6, R, a0 + 0.004, a0 + 2 * math.pi / 30 - 0.004, -0.4, 0.10, "rand" if i % 2 else "rand_l", olw=OLW_S * 1.3)
    for r0, r1, m in ((2.56, 2.70, "rune"), (3.62, 3.70, "rune_d")):
        flammring(f"ru{r0}", r0, r1, 0.022, m)
    for i in range(8):
        a = 2 * math.pi * i / 8; c = Vector((3.16 * math.cos(a), 3.16 * math.sin(a), 0.022)); q = 0.24 if i % 2 else 0.34
        T.prism(f"rz{i}", c, (math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1), T.star_pts(q, q * 0.36, 4, 0), 0.004, "rune", olw=0, shadow=False)
    T.prism("rm", (0, 0, 0.022), (1, 0, 0), (0, 1, 0), (0, 0, 1), T.star_pts(1.9, 0.62, 4, 45), 0.004, "rune_d", olw=0, shadow=False)


def fels_ring():
    rnd = random.Random(9); k = 0
    for i in range(64):                            # Klippe unter dem Rand (vorn) und Felswand (hinten)
        a = 2 * math.pi * i / 64; x, y = math.cos(a), math.sin(a); vorn = (x + y) / math.sqrt(2)
        if vorn > -0.35 and i % 2 == 0 and not (x > 0.9 and abs(y) < 0.28):
            fels(f"k{i}", ((R - 0.35) * x, (R - 0.35) * y, -3.2), 0.85, 3.0 + rnd.uniform(-0.1, 0.12), 500 + i, oben=1.15, ton="klippe", unten=0.8)
            fels(f"kk{i}", ((R + 0.05) * x, (R + 0.05) * y, -4.4), 0.8, rnd.uniform(1.6, 2.8), 560 + i, oben=0.8, ton="klippe", unten=0.7)
        if vorn < 0.10 and i % 3 == 0 and not (x < -0.86) and all(math.dist((x * R, y * R), f[:2]) > 1.5 for f in FEUER[:2]):
            h = 1.5 + 3.4 * min(1, max(0, 0.15 - vorn)) + rnd.uniform(-0.5, 0.7)
            fels(f"w{i}", ((R + 0.75) * x, (R + 0.75) * y, -0.6), rnd.uniform(0.95, 1.25), h, 700 + i, oben=0.7, ton="hoehle")
            fels(f"ww{i}", ((R + 2.2) * x, (R + 2.2) * y, -0.6), 1.5, h * 1.35 + 0.6, 760 + i, oben=0.65, ton="klippe")
        if vorn < 0.35 and i % 5 == 2 and not (x < -0.8):
            fels(f"v{i}", ((R - 0.02) * x, (R - 0.02) * y, 0.0), rnd.uniform(0.24, 0.42), rnd.uniform(0.3, 0.6), 820 + i, ton="hoehle")
    for j, (x, y, s, m) in enumerate(((-1.3, -5.65, 1.9, "lila"), (-1.7, 5.75, 1.7, "crystal"), (1.5, -6.2, 1.3, "crystal"), (0.6, 6.25, 1.5, "lila"), (5.7, 2.95, 0.9, "crystal"), (5.75, -2.9, 0.9, "lila"))):
        kristallbund(f"kr{j}", (x, y, 0.05), s=s, m=m, n=6, seed=j + 2)


def hoehle():
    """Ferne Felssaeulen und Zapfen als ruhige dunkle Flaechen."""
    rnd = random.Random(21)
    for i in range(9):
        u = -7.6 + 1.9 * i + rnd.uniform(-0.4, 0.4); b = rnd.uniform(0.7, 1.25); o = -TO_CAM * 14 + R_SCR * u
        T.cam_prism(f"fs{i}", o + Vector((0, 0, 0)), [(-b * 1.6, -24), (-b * 0.8, 6), (-b * 0.55, 10), (-b * 0.9, 14), (-b * 1.7, 30), (b * 1.7, 30), (b * 0.8, 14), (b * 0.5, 10), (b * 0.8, 6), (b * 1.6, -24)], 0.1, "fern1" if i % 2 else "fern0", olw=0, smooth=False, shadow=False)
    for i in range(12):
        u = -7.4 + 1.35 * i + rnd.uniform(-0.3, 0.3); l = rnd.uniform(1.6, 4.4); b = 0.30 + l * 0.12
        o = -TO_CAM * 8 + R_SCR * u + Vector((0, 0, 14.6))
        T.cam_prism(f"za{i}", o, [(-b * 1.6, 4), (-b, 0.4), (-b * 0.45, -l * 0.55), (0.05, -l), (b * 0.45, -l * 0.5), (b, 0.4), (b * 1.6, 4)], 0.1, "klippe" if i % 2 else "hoehle", smooth=False, shadow=False)


if __name__ == "__main__":
    ziel, k = os.path.abspath(ARGV[1]), float(ARGV[2]); os.makedirs(os.path.dirname(ziel), exist_ok=True)
    # Bei Hochformat gilt ortho_scale fuer die laengere Seite, also die Hoehe.
    sc = szene(HOEHE / PX, round(BREITE * k), MITTE_Y / PX / math.cos(math.radians(EL)), hoehe=6.0, res_y=round(HOEHE * k))
    farben(); hoehle(); boden(); fels_ring(); portal(); treppe()
    for i, (x, y, z) in enumerate(FEUER[:4]):
        saeule(f"s{i}", x, y, z - 0.70)
    add_outlines(); bpy.context.view_layer.update()
    sc.render.filepath = ziel; bpy.ops.render.render(write_still=True)
    print("ARENA", ziel)
