"""Bilder der Gegnersuche (Ballon mit Spaeher, Wolken, Banner, Schwerter, Fernrohr) im Anime-Look der Gebaeude.

  blender --background --python suche_szene.py -- <alle|name,name> <ausgabeordner> <aufloesung>

Gleicher Baukasten und gleiches Licht wie ui_symbole.py; alles passt in ein Quadrat von -0,5 bis 0,5.
Der Ballon besteht aus zwei Bildern mit derselben Kamera: ballon_hinten, dann der Spaeher (abgenommener
Bogenschuetze), dann ballon_vorn. tools/build_ui_szenen.py baut daraus die App-Bilder.
Die Inseln unter dem Ballon kommen aus suche_inseln.py.
"""
import math, os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector
import town_hall_anime as T
import ui_symbole as U
from ui_symbole import *
from ui_symbole import _schwert

OG, OK_ = 0.0062, 0.0042          # Umriss grosse und kleine Teile: die Bilder stehen gross auf dem Bildschirm
BASE_PAL.update({
    "huelle":   ("#2F64B8", (0.50, 0.55, 0.82), 0, False),
    "huelle_l": ("#F6F1E4", (0.70, 0.72, 0.92), 0, False),
    "korb":     ("#C98B4C", (0.66, 0.52, 0.60), 0, False),
    "korb_d":   ("#96602F", (0.62, 0.50, 0.62), 0, False),
    "seil":     ("#8A6238", (0.62, 0.52, 0.66), 0, False),
    "sack":     ("#E2C28A", (0.74, 0.60, 0.66), 0, False),
    "blau_d":   ("#22509C", (0.50, 0.55, 0.84), 0, False),
    "rot_d":    ("#A9312F", (0.62, 0.44, 0.64), 0, False),
    "rot_b":    ("#CF3F3B", (0.64, 0.45, 0.62), 0, False),
    "perga":    ("#FBEFD2", (0.80, 0.70, 0.74), 0, False),
})
RK, ZK, ZR = 0.165, -0.495, -0.320          # Korb: Radius, Boden, Rand


def _huelle(R=0.312, zm=0.186, zk=-0.035, rk=0.092, n=34):
    """Rundes Profil: oben Halbkugel, unten in weichem Schwung zum Kragen."""
    oben = [(R * math.cos(t), zm + R * math.sin(t)) for t in [math.pi / 2 * i / n for i in range(n + 1)]]
    unten = []
    for i in range(n):
        t = i / n                                       # 0 = Kragen, 1 = dickste Stelle
        unten.append((rk + (R - rk) * math.sin(t * math.pi / 2) ** 0.96, zk + (zm - zk) * t ** 1.12))
    return [(rk * 0.86, zk - 0.022)] + unten + oben[:-1] + [(0.0, zm + R)]
HUELLE = _huelle()


def halb(ob):
    """Nur die Haelfte zum Betrachter behalten (y < 0)."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6, plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_outer=True)
    bm.to_mesh(ob.data); bm.free()
    return ob


def radius(z):
    for (r0, z0), (r1, z1) in zip(HUELLE, HUELLE[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return 0.0


def korb(vorn_):
    f = halb if vorn_ else (lambda o: o)
    wand = f(lathe("korb", (0, 0, 0), [(RK * 0.80, ZK), (RK * 0.90, ZK + 0.02), (RK, ZR), (RK * 0.86, ZR), (RK * 0.74, ZK + 0.06)], "korb", n=40, olw=OG))
    for k in range(4):                                          # Flechtreihen
        z = ZK + 0.03 + 0.036 * k; q = RK * (0.90 + 0.10 * (z - ZK) / (ZR - ZK))
        f(torus(f"reihe{k}", (0, 0, z), q, 0.0075, "korb_d", n=44, k=6, olw=0, shadow=False))
    for k in range(18):                                         # senkrechte Ruten
        a = 2 * math.pi * (k + 0.5) / 18
        if vorn_ and math.sin(a) > -0.02:
            continue
        rod(f"rute{k}", (RK * 0.86 * math.cos(a), RK * 0.86 * math.sin(a), ZK + 0.01), (RK * 1.01 * math.cos(a), RK * 1.01 * math.sin(a), ZR), 0.0062, "korb_d", n=6, olw=0, shadow=False)
    f(torus("rand", (0, 0, ZR), RK * 0.965, 0.0175, "rinde2", n=44, k=10, olw=OG))
    f(torus("fuss", (0, 0, ZK + 0.008), RK * 0.83, 0.012, "rinde2", n=44, k=8, olw=OK_))


def seile(vorn_):
    for k, a in enumerate((35, 145, 215, 325)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        if (s < 0) == vorn_:
            rod(f"seil{k}", (RK * 0.97 * c, RK * 0.97 * s, ZR), (0.094 * c, 0.094 * s, -0.036), 0.0062, "seil", n=8, olw=OK_)


def ballon_hinten():
    ob = lathe("huelle", (0, 0, 0), HUELLE, "huelle", n=84, olw=OG * 1.15)
    ob.data.materials.append(mat("huelle_l")); ob.data.materials.append(mat("gold_m")); ob.data.materials.append(mat("blau_d"))
    for p in ob.data.polygons:                                  # Bahnen: blau und creme im Wechsel, unten dunkler Kragen
        a = math.degrees(math.atan2(p.center.y, p.center.x)) + 90 + 180 / 14
        bahn = int((a % 360) // (360 / 14))
        p.material_index = 3 if p.center.z < -0.018 else (1 if bahn % 2 else 0)
    for k in range(14):                                         # Naehte
        a = math.radians(360 / 14 * (k + 0.5) - 90)
        for (r0, z0), (r1, z1) in zip(HUELLE[1:-1], HUELLE[2:]):
            if math.sin(a) < 0.15:
                rod(f"naht{k}{z0}", ((r0 + 0.001) * math.cos(a), (r0 + 0.001) * math.sin(a), z0), ((r1 + 0.001) * math.cos(a), (r1 + 0.001) * math.sin(a), z1), 0.0030, "gold_d", n=5, olw=0, shadow=False)
    z = 0.088; q = radius(z)                                    # goldener Gurt mit Wimpelkante
    torus("gurt", (0, 0, z), q + 0.002, 0.0135, "gold_m", n=72, k=8, olw=OK_)
    for k in range(28):
        a = 2 * math.pi * k / 28 - math.pi / 2
        if math.sin(a) > 0.1:
            continue
        p = lambda da, dz: Vector(((radius(z - dz) + 0.006) * math.cos(a + da), (radius(z - dz) + 0.006) * math.sin(a + da), z - dz))
        bm = bmesh.new(); b = math.pi / 28 * 0.96
        bm.faces.new([bm.verts.new(v) for v in (p(-b, 0.006), p(0, 0.046), p(b, 0.006))])
        w = mk(f"wimpel{k}", bm, "rot" if k % 2 else "gold_m", smooth=False, olw=0, shadow=False)
    with lokal((0, 0, 0)):                                      # grosser Stern vorn auf der Huelle
        zc = 0.262
        for n, R, r, m, dy in (("stern_r", 0.142, 0.066, "gold_d", 0.010), ("stern", 0.123, 0.057, "gold_l", 0.016)):
            bm = bmesh.new(); mitte = None; vs = []
            for x, zz in stern5(R, r):
                rr = radius(zc + zz); y = -math.sqrt(max(0.0, rr * rr - x * x)) - dy
                vs.append(bm.verts.new((x, y, zc + zz)))
            mitte = bm.verts.new((0, -radius(zc) - dy - 0.004, zc))
            for a, b in zip(vs, vs[1:] + vs[:1]):
                bm.faces.new((a, b, mitte))
            mk(n, bm, m, smooth=False, olw=0, shadow=False)
    sphere("krone", (0, 0, 0.497), 0.026, "gold_m", seg=18, olw=OK_)
    lathe("brenner", (0, 0, 0), [(0.028, -0.150), (0.034, -0.138), (0.034, -0.112), (0.022, -0.102)], "stahl_d", n=18, olw=OK_)
    torus("reif", (0, 0, -0.132), 0.112, 0.0065, "stahl", n=40, k=6, olw=OK_)
    korb(False); seile(False)


def ballon_vorn():
    korb(True); seile(True)
    for sg in (-1, 1):                                          # Sandsaecke
        x, y = sg * RK * 0.80, -RK * 0.72
        rod(f"sseil{sg}", (x, y, ZR), (x * 1.04, y * 1.05, ZR - 0.05), 0.0045, "seil", n=6, olw=0)
        sphere(f"sack{sg}", (x * 1.05, y * 1.10, ZR - 0.082), 0.034, "sack", sz=1.12, seg=18, olw=OK_)
        cyl(f"sband{sg}", (x * 1.05, y * 1.10, ZR - 0.053), 0.014, 0.010, "rot", n=12, olw=OK_ * 0.8)
    form("wappen_r", [(a * 0.135, b * 0.135 - 0.405) for a, b in schild_pts(1.0)], 0.012, "gold_m", y=-RK * 0.93, bev=0.004, olw=OK_)
    form("wappen", [(a * 0.100, b * 0.100 - 0.405) for a, b in schild_pts(1.0)], 0.006, "blau", y=-RK * 0.93 - 0.012, bev=0, olw=0)
    form("wstern", stern5(0.030, 0.014, 0, -0.403), 0.004, "gold_l", y=-RK * 0.93 - 0.018, bev=0, olw=0)


def flamme():
    f = lambda s, m, y, z0=-0.42: platte(m, [(x * s, z0 + (z + 0.42) * s) for x, z in FLAMME], 0.02, m, y=y, olw=0.008 if m == "glut" else 0)
    f(1.0, "glut", 0.0); f(0.70, "glut_m", -0.03); f(0.40, "glut_l", -0.06)
FLAMME = [(-0.16, -0.42), (-0.25, -0.28), (-0.27, -0.10), (-0.18, 0.06), (-0.15, -0.04), (-0.09, 0.22), (0.02, 0.46), (0.03, 0.24), (0.11, 0.10), (0.15, 0.20), (0.25, -0.02), (0.27, -0.20), (0.22, -0.34), (0.14, -0.42)]


def banner(tuch, tief, feld):
    """Haengendes Wappentuch an goldener Stange; das Medaillon in der Mitte bleibt frei fuer das Rathausbild."""
    W, O, B = 0.300, 0.430, -0.300
    n = 16
    links = [(-W - 0.010 * math.sin(i / n * 2.4 * math.pi), O + (B - O) * i / n) for i in range(n + 1)]
    unten = [(-W, B - 0.115), (0.0, B - 0.020), (W, B - 0.115)]
    rechts = [(W + 0.010 * math.sin(i / n * 2.4 * math.pi + 0.6), O + (B - O) * i / n) for i in range(n, -1, -1)]
    form("tuch", links + unten + rechts, 0.030, tuch, y=0.03, bev=0.006, olw=OG)
    y = 0.0
    for k, (x, w, z0, z1) in enumerate(((-0.235, 0.050, O - 0.02, B + 0.12), (0.225, 0.058, O - 0.02, B + 0.02), (-0.120, 0.034, O - 0.02, O - 0.19), (0.060, 0.040, O - 0.02, O - 0.15),
                                          (-0.170, 0.056, B - 0.052, B + 0.22), (0.120, 0.046, B - 0.045, B + 0.17))):
        form(f"falte{k}", [(x - w / 2, z0), (x + w / 2, z0), (x + w * 0.30, (z0 + z1) / 2), (x + w * 0.05, z1), (x - w * 0.18, (z0 + z1) / 2)], 0.002, tief, y=y, bev=0, olw=0, shadow=False)
    s = 0.034                                                   # goldener Saum unten
    form("saum", [(-W, B - 0.115), (0, B - 0.020), (W, B - 0.115), (W, B - 0.115 + s), (0, B - 0.020 + s), (-W, B - 0.115 + s)], 0.008, "gold_m", y=y, bev=0.002, olw=OK_)
    for sg in (-1, 1):
        form(f"kante{sg}", rund(0.020, O - B + 0.04, 0.004, cx=sg * (W - 0.018), cz=(O + B) / 2), 0.006, "gold_m", y=y, bev=0, olw=OK_ * 0.8)
        for k, zz in enumerate((B - 0.128,)):
            sphere(f"troddel{sg}", (sg * W, 0.01, zz), 0.024, "gold_l", seg=16, olw=OK_)
    rod("stange", (-0.385, 0.0, 0.445), (0.385, 0.0, 0.445), 0.021, "gold_m", n=18, olw=OG)
    for sg in (-1, 1):
        sphere(f"knauf{sg}", (sg * 0.400, 0.0, 0.445), 0.040, "gold_l", seg=20, olw=OG)
        torus(f"kr{sg}", (sg * 0.352, 0.0, 0.445), 0.024, 0.009, "gold_d", n=20, k=6, rot=(0, 90, 0), olw=OK_)
    form("med_r", circle(0, 0.030, 0.232, 56), 0.026, "gold_m", y=y - 0.002, bev=0.010, olw=OG)
    form("med", circle(0, 0.030, 0.196, 52), 0.004, feld, y=y - 0.028, bev=0, olw=OK_)
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        sphere(f"niete{k}", (0.214 * math.cos(a), y - 0.030, 0.030 + 0.214 * math.sin(a)), 0.0095, "gold_l", seg=12, olw=OK_ * 0.7)


def schwerter():
    """Strahlenkranz mit gekreuzten Schwertern; das dunkle Feld in der Mitte traegt spaeter die Schrift."""
    form("strahl", star_pts(0.46, 0.30, 14, 90), 0.03, "orange", y=0.16, bev=0.006, olw=OG)
    form("strahl2", star_pts(0.385, 0.27, 14, 90 + 90 / 7), 0.02, "gold_l", y=0.12, bev=0.004, olw=OK_)
    for sg, y, g in ((1, 0.08, "blau"), (-1, 0.0, "rot")):
        with lokal((-sg * 0.300, y, -0.300), kipp=sg * 45):
            alt = set(bpy.data.objects.keys()); _schwert(f"s{sg}", 0.87, 0.070, g)
            for ob in bpy.data.objects:
                if ob.name not in alt and ob.get("olw"):
                    ob["olw"] = OG
    form("feld_r", circle(0, 0, 0.225, 56), 0.05, "gold_m", y=-0.09, bev=0.014, olw=OG)
    form("feld", circle(0, 0, 0.185, 52), 0.006, "blau_d", y=-0.14, bev=0, olw=OK_)


def fernrohr():
    """Goldener Ring des Fernrohrs mit Zielmarken; innen durchsichtig."""
    ring("r1", (0, 0.02, 0), 0.430, 0.036, "gold_m", olw=OG, n=80)
    ring("r2", (0, -0.012, 0), 0.396, 0.013, "gold_d", olw=OK_, n=80)
    for k in range(4):
        a = 90 * k
        form(f"marke{k}", dreh([(-0.030, 0.398), (0.030, 0.398), (0.0, 0.300)], a), 0.018, "rot", y=-0.03, bev=0.004, olw=OK_)
        form(f"platte{k}", dreh(rund(0.110, 0.062, 0.016, cz=0.438), a), 0.030, "gold_l", y=-0.03, bev=0.008, olw=OK_)
    for k in range(12):
        if k % 3:
            a = math.radians(30 * k); sphere(f"n{k}", (0.430 * math.cos(a), -0.034, 0.430 * math.sin(a)), 0.011, "gold_l", seg=12, olw=OK_ * 0.8)


def wolke(seed, s, puffs, flat):
    T.OLW_S, alt = 0.0052, T.OLW_S
    T.cloud("w", (0, 0, 0), s, seed=seed, puffs=puffs, flat=flat)
    T.OLW_S = alt


SZENEN = dict(ballon_hinten=ballon_hinten, ballon_vorn=ballon_vorn, flamme=flamme,
              banner_blau=lambda: banner("blau", "blau_d", "perga"), banner_rot=lambda: banner("rot_b", "rot_d", "perga"),
              schwerter=schwerter, fernrohr=fernrohr,
              wolke_a=lambda: wolke(3, 0.43, 7, 0.16), wolke_b=lambda: wolke(11, 0.42, 6, 0.20), wolke_c=lambda: wolke(23, 0.41, 8, 0.12))

if __name__ == "__main__":
    os.makedirs(U.ZIEL, exist_ok=True)
    for n in (list(SZENEN) if U.NAMEN == "alle" else U.NAMEN.split(",")):
        sc = U.szene()
        if n.startswith("wolke"):                               # Wolken liegen in Weltrichtungen, der Baukasten rechnet sie selbst aus
            sc.camera.location = sc.camera.location - Vector((0, 0, 9.93)); CUR_H[0] = 0.4
            SZENEN[n]()
        else:
            with vorn((0, 0, 10), "cam"):
                SZENEN[n]()
        T.add_outlines()
        sc.render.filepath = os.path.join(U.ZIEL, f"ui_szene_{n}_v01.png")
        bpy.ops.render.render(write_still=True)
    print("FERTIG")
