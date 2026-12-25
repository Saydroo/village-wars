"""Kampfplatz im Dungeon: langer Steinplatz in einer Hoehle, Runentor der Gegner hinten rechts, Treppe der eigenen Armee vorn links.

  blender -b --factory-startup --python dungeon_arena.py -- arena <ausgabedatei> <pixel je weltpixel>

Gleiche Kamera und gleicher Massstab wie die Dorfkarte. Mitte des Bodens = Bildmitte + MITTE_Y (Weltpixel).
Schirm-x = (y - x) * 32, Schirm-y = (x + y) * 16 - z * 39.2. Die Achse Treppe -> Tor ist um DREH Grad gedreht und LANG-mal
laenger als breit: So laeuft der Kampf auf dem hohen Handyschirm steil nach oben und die Truppen haben Platz nebeneinander
(dieselbe Achse steht in dungeonScene.ts, toArena). FEUER und TOR uebernimmt tools/build_ui_szenen.py.
"""
import os, sys
from contextlib import nullcontext

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from boden_anime import *
import town_hall_anime as T
from wirtschaft_teile import farbe, fels, zacke, kristallbund
import portal_anime as P

BREITE, HOEHE = 800, 1240                          # Weltpixel
MITTE_Y = 60                                       # Boden sitzt unter der Bildmitte, oben ist Platz fuer die Hoehle
R = 6.2
DREH, LANG = 15.85, 1.5                            # Achse Treppe -> Tor
# x, y, z der Flammen auf den vier Saeulen (schon gedreht); das Tor leuchtet selbst (TOR).
FEUER = [(-3.88, -6.09, 2.62), (-6.51, 3.14, 2.62), (6.67, -2.99, 1.32), (4.10, 6.05, 1.32)]
TOR = (-9.55, -2.71, 1.62)                         # Fuss des Runentors und Massstab gegenueber dem Dorftor
WIRBEL = (219, -300, 58)                           # Mitte und Radius des Wirbels in Weltpixeln ab Bodenmitte (die App dreht dort die Spirale)
M_ACHSE = Matrix.Rotation(math.radians(DREH), 4, 'Z')


def achse(u, v, z=0.0):
    """Punkt auf dem Platz: u laengs (Tor bei -LANG * R), v quer."""
    return M_ACHSE @ Vector((u, v, z))


def rand(a, weg=0.0):
    """Punkt am Rand des Platzes beim Winkel a, um weg nach aussen versetzt."""
    n = Vector((math.cos(a) / LANG, math.sin(a), 0)).normalized()
    return achse(LANG * R * math.cos(a) + n.x * weg, R * math.sin(a) + n.y * weg)


def gedreht(bauen, m=None):
    """Alles, was bauen() neu anlegt, um die Platzmitte drehen (oder mit m verschieben)."""
    vorher = set(bpy.context.scene.objects); bauen()
    for ob in set(bpy.context.scene.objects) - vorher:
        ob.data.transform((m or M_ACHSE) @ ob.matrix_basis); ob.matrix_basis = Matrix.Identity(4)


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


def tor():
    """Runentor wie im Dorf (portal_anime.py), dunkel und offen. Die Spiralarme dreht die App (dungeonScene.ts)."""
    x, y, k = TOR
    PAL.update({n: P.BASE_PAL[n] for n in ("w0", "w1", "w2", "w3", "w4", "arm", "arm_l", "rune0", "rune1", "auge", "seele", "seele_l", "horn", "horn_d", "siegel_d")})
    farbe("block", "#6E659A", (0.60, 0.56, 0.90), 0.20, 0.18)
    P.CUR_L[0] = 6; P.RUNEN.clear(); P.fx_layer = lambda *a, **kw: nullcontext(); P.arme = lambda *a, **kw: None

    def bauen():
        u = P.platz(6, borte="gold"); zc = u + P.S * P.RO + 0.08
        P.fuss(zc); P.ring(zc, ("block", "block_l"), n=14, versatz=0.07, runen=(1, 3, 5, 9, 11, 13)); P.goldrand(zc)
        c = P.pt(0, zc, 0.035)
        cam_prism("w_grund", c, P.rund(P.RI + 0.01, n=64), 0.01, "w0", olw=0, shadow=False, smooth=False)
        cam_prism("w_band", c + TO_CAM * 0.012, [(a * q, b * q) for i, (a, b) in enumerate(P.rund(P.RI * 0.88, n=60)) for q in (1 + 0.035 * math.sin(math.radians(42 * i)),)], 0.01, "w1", olw=0, shadow=False, smooth=False)
        for sg in (-1, 1):
            P.horn(f"horn{sg}", sg, zc, lang=1.35, r=0.17)
            z = P.pfeiler(sg, u, 0.95, kopf="gold", band="gold", n=6); P.seelenfeuer(f"sf{sg}", (*P.ort(sg), z - 0.01), 1.1)
        P.schaedel(zc, s=1.15); P.runenlicht()
        m = Vector((x, y, 0)) + P.pt(0, zc - 0.055 * P.S) * k; ist = ((m.y - m.x) * 32, (m.x + m.y) * 16 - m.z * 39.2, (P.RI - 0.07) * k * PX)
        print("WIRBEL", [round(q) for q in ist]); assert all(abs(a - b) < 1.5 for a, b in zip(ist, WIRBEL)) or len(ARGV) > 3, "WIRBEL oben nachtragen"
    gedreht(bauen, Matrix.Translation((x, y, 0.0)) @ Matrix.Scale(k, 4))
    q = Vector((-1, 0, 0)); q.rotate(M_ACHSE)
    for i, (hinten, seite, breit, h) in enumerate(((1.7, -2.6, 1.7, 5.2), (1.9, 2.6, 1.7, 5.6), (3.0, 0.2, 2.0, 7.4), (2.6, -4.6, 1.5, 4.2), (2.5, 4.7, 1.5, 4.4))):   # Felswand hinter dem Tor
        p = Vector((x, y, -0.6)) - TO_CAM * hinten + R_SCR * seite; fels(f"tw{i}", p, breit, h, 40 + i, oben=0.7, ton="hoehle" if i % 2 else "klippe")
    for sg in (-1, 1):                             # rote Banner der Gegner
        c = Vector((x, y, 0)) + R_SCR * sg * 3.25 + TO_CAM * 0.5; b, l, zt = 0.40, 1.6, 3.3
        cyl(f"bm{sg}", c - TO_CAM * 0.08, 0.07, zt + 0.2, "iron", n=10, olw=OLW_S); c = c + Vector((0, 0, zt))
        T.cam_prism(f"b{sg}", c, [(-b, 0), (-b, -l), (0, -l - 0.36), (b, -l), (b, 0)], 0.05, "tuch")
        T.cam_prism(f"bs{sg}", c + TO_CAM * 0.05, [(-b, -l + 0.13), (-b, -l), (0, -l - 0.36), (b, -l), (b, -l + 0.13), (0, -l - 0.23)], 0.02, "gold", olw=0, smooth=False)
        T.cam_prism(f"bt{sg}", c + TO_CAM * 0.05 + Vector((0, 0, -0.78)), T.star_pts(0.28, 0.11, 4, 90), 0.02, "gold", olw=OLW_S, smooth=False)
        T.rod(f"bq{sg}", c - R_SCR * (b + 0.12), c + R_SCR * (b + 0.12), 0.05, "gold", n=8, olw=OLW_S)


def treppe():
    E = LANG * R
    def stufen():
        for i in range(6):
            box(f"st{i}", (E + 0.15 + 0.42 * i, 0, -0.18 - 0.24 * i), (0.46, 3.6, 0.30), "rand_l" if i % 2 else "boden_l", bev=0.03)
    gedreht(stufen)
    for i in range(6):
        for sg in (-1, 1):
            fels(f"stf{sg}{i}", achse(E + 0.15 + 0.42 * i, sg * 2.05, -1.6 - 0.24 * i), 0.45, 1.5, 310 + 10 * sg + i, ton="klippe")
    for sg in (-1, 1):                             # blaue Fahnen der eigenen Armee
        q = achse(E - 0.35, sg * 2.25); cyl(f"fp{sg}", q, 0.06, 2.3, "gold", n=10, olw=OLW_S); sphere(f"fk{sg}", q + Vector((0, 0, 2.38)), 0.13, "gold_l", seg=12, olw=OLW_S)
        T.cam_prism(f"ft{sg}", q + Vector((0, 0, 2.18)), [(0.05, 0.0), (1.02, -0.10), (0.78, -0.36), (1.02, -0.66), (0.05, -0.62)], 0.05, "tuch_b")


def boden():
    gedreht(platten, M_ACHSE @ Matrix.Diagonal((LANG, 1.0, 1.0, 1.0))); gedreht(runen)


def platten():
    rnd = random.Random(4); ringe = ((0.0, 0.95, 1), (0.95, 2.05, 8), (2.05, 3.2, 13), (3.2, 4.4, 18), (4.4, 5.6, 24))
    for j, (r0, r1, n) in enumerate(ringe):
        for i in range(n):
            a0 = 2 * math.pi * (i + 0.5 * (j % 2)) / n
            m = "boden_l" if (i * 7 + j * 3) % 5 == 0 else ("boden_d" if (i * 5 + j) % 6 == 0 else "boden")
            stein(f"p{j}_{i}", r0, r1, a0, a0 + 2 * math.pi / n, -0.25, 0.0 - 0.012 * rnd.random(), m, n=30 if n == 1 else 5, olw=OLW_S)
    for i in range(30):                            # Rand aus hellen Steinen
        a0 = 2 * math.pi * i / 30; stein(f"r{i}", 5.6, R, a0 + 0.004, a0 + 2 * math.pi / 30 - 0.004, -0.4, 0.10, "rand" if i % 2 else "rand_l", olw=OLW_S * 1.3)


def runen():
    for r0, r1, m in ((2.56, 2.70, "rune"), (3.62, 3.70, "rune_d")):
        flammring(f"ru{r0}", r0, r1, 0.022, m)
    for i in range(8):
        a = 2 * math.pi * i / 8; c = Vector((3.16 * math.cos(a), 3.16 * math.sin(a), 0.022)); q = 0.24 if i % 2 else 0.34
        T.prism(f"rz{i}", c, (math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0), (0, 0, 1), T.star_pts(q, q * 0.36, 4, 0), 0.004, "rune", olw=0, shadow=False)
    T.prism("rm", (0, 0, 0.022), (1, 0, 0), (0, 1, 0), (0, 0, 1), T.star_pts(1.9, 0.62, 4, 45), 0.004, "rune_d", olw=0, shadow=False)


def fels_ring():
    rnd = random.Random(9); n = 88; frei = [Vector((f[0], f[1], 0)) for f in FEUER] ; ab = Vector((0, 0, 1))
    for i in range(n):                             # Klippe unter dem Rand (vorn) und Felswand (hinten)
        a = 2 * math.pi * i / n; p = rand(a); vorn = (p.x + p.y) / math.sqrt(2) / (R * 1.25); treppe_hier = math.cos(a) > 0.93; tor_hier = math.cos(a) < -0.86
        if vorn > -0.42 and i % 2 == 0 and not treppe_hier:
            fels(f"k{i}", rand(a, -0.35) - ab * 3.2, 0.85, 3.0 + rnd.uniform(-0.1, 0.12), 500 + i, oben=1.15, ton="klippe", unten=0.8)
            fels(f"kk{i}", rand(a, 0.05) - ab * 4.4, 0.8, rnd.uniform(1.6, 2.8), 560 + i, oben=0.8, ton="klippe", unten=0.7)
        rechts = math.radians(112) < a < math.pi   # neben dem Tor rechts bleibt es offen: Saeule und Banner sollen frei stehen
        if vorn < 0.06 and i % 3 == 0 and not tor_hier and not rechts and all((p - f).length > 1.6 for f in frei):
            h = 1.5 + 3.0 * min(1, max(0, 0.15 - vorn)) + rnd.uniform(-0.5, 0.7)
            fels(f"w{i}", rand(a, 0.75) - ab * 0.6, rnd.uniform(0.95, 1.25), h, 700 + i, oben=0.7, ton="hoehle")
            fels(f"ww{i}", rand(a, 2.2) - ab * 0.6, 1.5, h * 1.35 + 0.6, 790 + i, oben=0.65, ton="klippe")
        if vorn < 0.30 and i % 5 == 2 and not tor_hier:
            fels(f"v{i}", rand(a, -0.02), rnd.uniform(0.24, 0.42), rnd.uniform(0.3, 0.6), 880 + i, ton="hoehle")
    for i, (g, weg, br, h) in enumerate(((152, 3.0, 1.2, 1.8), (143, 2.9, 1.2, 0.9), (133, 2.4, 1.1, 0.8), (124, 2.0, 1.0, 0.7), (150, 5.6, 1.7, 3.2), (131, 4.6, 1.6, 1.6), (118, 3.6, 1.4, 2.2))):
        fels(f"re{i}", rand(math.radians(g), weg) - ab * 1.2, br, h + 1.2, 930 + i, oben=0.7, ton="hoehle" if i < 4 else "klippe")
    for j, (g, s, m) in enumerate(((252, 1.9, "lila"), (104, 1.7, "crystal"), (284, 1.3, "crystal"), (80, 1.5, "lila"), (28, 0.9, "crystal"), (331, 0.9, "lila"), (223, 1.2, "crystal"))):
        kristallbund(f"kr{j}", rand(math.radians(g), -0.45) + ab * 0.05, s=s, m=m, n=6, seed=j + 2)


def hoehle():
    """Ferne Felssaeulen und Zapfen als ruhige dunkle Flaechen."""
    rnd = random.Random(21)
    for i in range(11):
        u = -9.5 + 1.9 * i + rnd.uniform(-0.4, 0.4); b = rnd.uniform(0.7, 1.25); o = -TO_CAM * 14 + R_SCR * u
        T.cam_prism(f"fs{i}", o + Vector((0, 0, 0)), [(-b * 1.6, -24), (-b * 0.8, 6), (-b * 0.55, 10), (-b * 0.9, 14), (-b * 1.7, 30), (b * 1.7, 30), (b * 0.8, 14), (b * 0.5, 10), (b * 0.8, 6), (b * 1.6, -24)], 0.1, "fern1" if i % 2 else "fern0", olw=0, smooth=False, shadow=False)
    for i in range(15):
        u = -9.4 + 1.35 * i + rnd.uniform(-0.3, 0.3); l = rnd.uniform(1.6, 4.4); b = 0.30 + l * 0.12
        o = -TO_CAM * 8 + R_SCR * u + Vector((0, 0, 14.6))
        T.cam_prism(f"za{i}", o, [(-b * 1.6, 4), (-b, 0.4), (-b * 0.45, -l * 0.55), (0.05, -l), (b * 0.45, -l * 0.5), (b, 0.4), (b * 1.6, 4)], 0.1, "klippe" if i % 2 else "hoehle", smooth=False, shadow=False)


if __name__ == "__main__":
    ziel, k = os.path.abspath(ARGV[1]), float(ARGV[2]); os.makedirs(os.path.dirname(ziel), exist_ok=True)
    # Bei Hochformat gilt ortho_scale fuer die laengere Seite, also die Hoehe.
    sc = szene(HOEHE / PX, round(BREITE * k), MITTE_Y / PX / math.cos(math.radians(EL)), hoehe=6.0, res_y=round(HOEHE * k))
    farben(); hoehle(); boden(); fels_ring(); tor(); treppe()
    for i, (x, y, z) in enumerate(FEUER[:4]):
        saeule(f"s{i}", x, y, z - 0.70)
    add_outlines(); bpy.context.view_layer.update()
    sc.render.filepath = ziel; bpy.ops.render.render(write_still=True)
    print("ARENA", ziel)
