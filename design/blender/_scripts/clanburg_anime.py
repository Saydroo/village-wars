"""Menschen-Clanburg im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python clanburg_anime.py -- clan_castle <stufen> <out_dir> [res] [tag] [nur_ebene]

Erkennungszeichen: Ringmauer mit vier Ecktuermen, in der Mitte der Bergfried mit Clanwappen (Schild vor zwei
gekreuzten Bannern). Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
"""
import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import town_hall_anime as T
from wirtschaft_teile import *

A = 0.64                                                   # halbe Kante der Ringmauer
ECKEN = ((-A, -A), (A, -A), (-A, A), (A, A))               # hinten, links, rechts, vorn
BF = (-0.12, -0.12)                                        # Bergfried


def mauern(P, h, wall, zinne=None, trim=None, d=0.17, mer=0.15, gap=0.12, zh=0.13):
    for s in (-1, 1):
        box(f"mauer_x{s}", (s * A, 0, P + h / 2), (d, 2 * A, h), wallmat(wall, TOWER_PAT), bev=0.02)
        box(f"mauer_y{s}", (0, s * A, P + h / 2), (2 * A, d, h), wallmat(wall, TOWER_PAT), bev=0.02)
        if trim:
            box(f"sims_x{s}", (s * A, 0, P + h - 0.03), (d + 0.06, 2 * A, 0.07), trim, olw=OLW_S); box(f"sims_y{s}", (0, s * A, P + h - 0.03), (2 * A, d + 0.06, 0.07), trim, olw=OLW_S)
    if zinne:
        crenels_rect("zinne", (0, 0), 2 * A + d, 2 * A + d, P + h, zinne, mer=mer, gap=gap, h=zh, d=d - 0.03)


def tor(P, h, wall, dach=None, b=0.52, **kw):
    """Torhaus in der linken Bildseite; gibt die Oberkante zurueck."""
    x = A + 0.08
    box("torhaus", (x - 0.04, 0, P + h / 2), (0.3, b, h), wallmat(wall, TOWER_PAT), bev=0.02)
    door('x', x + 0.11, 0, P, 0.32, 0.48, **kw)
    if dach:
        gable_roof("tordach", (x - 0.04, 0, P + h - 0.02), 0.3, b, 0.26, dach, axis='x', over=0.07, rows=1)
    return P + h


def bergfried(P, h, wall, r=0.41, kopf=0.08, kh=0.24, kopfm=None, zinne=None, trim=None, glas="glass", rahmen="stone_d", fuss="stone_d", zf=None):
    """Achteckiger Hauptturm; gibt (Oberkante, Flaechenabstand) zurueck."""
    a0 = math.pi / 8; f = r * math.cos(a0)
    FOOT.append((BF[0] - r, BF[0] + r, BF[1] - r, BF[1] + r))
    if fuss:
        lathe("bf_fuss", (*BF, P), [(r + 0.06, 0), (r + 0.06, 0.14)], fuss, n=8, a0=a0, smooth=False)
    lathe("bf", (*BF, P), [(r, 0), (r, h)], wallmat(wall), n=8, a0=a0, smooth=False, uv=("planar", P))
    z = P + h
    if kh:
        lathe("bf_kopf", (*BF, z - 0.05), [(r, 0), (r + kopf, 0.09), (r + kopf, kh)], kopfm or wall, n=8, a0=a0, smooth=False)
        z += kh - 0.05
    if trim:
        lathe("bf_sims", (*BF, z - 0.05), [(r + kopf + 0.03, 0), (r + kopf + 0.03, 0.08)], trim, n=8, a0=a0, smooth=False, olw=OLW_S); z += 0.03
    if zinne:
        crenels_round("bf_zinne", BF, (r + kopf) * 0.98, z, zinne, n=8, mer=0.17, h=0.14, d=0.12)
    for face, u in (('x', BF[1]), ('y', BF[0])):
        window(face, (BF[0] if face == 'x' else BF[1]) + f, u, zf or (P + h - 0.3), 0.2, 0.3, frame=rahmen, glass=glas, arch=True, cross=False, name="bf_f" + face)
    return z, f


def clanwappen(z, vor, s=0.42, feld="flag", rand="gold", tuch="roof_l", stern=4):
    """Schild vor zwei gekreuzten Bannern."""
    with vorn(Vector((*BF, z)) + TO_CAM * (vor + 0.02)):
        for sg in (-1, 1):
            with lokal((-sg * 0.42 * s, -0.03 - 0.02 * sg, -0.62 * s), kipp=sg * 40):
                cyl(f"wstange{sg}", (0, 0, 0), 0.02, 1.62 * s, "wood_d" if rand != "gold" else "gold", n=8, olw=OLW_S * 0.8)
                sphere(f"wknauf{sg}", (0, 0, 1.64 * s), 0.036, "gold_l", seg=10, olw=OLW_S * 0.7)
                q = [(0, 1.56 * s), (sg * 0.46 * s, 1.44 * s), (sg * 0.34 * s, 1.3 * s), (sg * 0.46 * s, 1.14 * s), (0, 1.06 * s)]
                platte(f"wtuch{sg}", q if sg < 0 else q[::-1], 0.02, tuch, y=0.01)
        schild("clan", s, feld=feld, rand=rand, y=-0.09, stern=stern)


def tuerme(P, th, wall, r=0.19, dach="roof", dh=0.5, band=None, tip="gold", rows=2, vorn_tiefer=0.32, fuss=None, **kw):
    """Vier runde Ecktuerme; gibt die Oberkanten je Ecke zurueck."""
    zs = []
    for i, q in enumerate(ECKEN):
        h = th - (vorn_tiefer if i == 3 else 0.0)
        if fuss:
            cyl(f"turm{i}_fuss", (*q, P), r + 0.045, 0.13, fuss, n=20, olw=OLW_S)
        zs.append(rd_tower(f"turm{i}", q, r, P, h, wall, roof=dach, roof_h=dh, over=0.075, rows=rows, band=band, tip=tip, n=18, **kw))
    return zs


def burg_1():
    """Holz: Palisadenburg aus angespitzten Staemmen, vier Wachtuerme, Fachwerk-Bergfried mit Schindeldach."""
    P = thema(1, 1.88)
    r = 0.066
    for seite in range(4):
        for k in range(9):
            t = -A + 2 * A * (k + 0.5) / 9
            x, y = ((-A, t), (t, -A), (A, t), (t, A))[seite]
            if seite == 2 and abs(t) < 0.24:
                continue
            h = 0.56 + 0.05 * ((k * 3 + seite) % 3)
            cyl(f"pal{seite}{k}", (x, y, P), r, h, "rinde" if (k + seite) % 3 else "wood", n=10, olw=OLW_S * 1.1)
            lathe(f"pals{seite}{k}", (x, y, P + h), [(r, 0), (0, 0.13)], "schnitt", n=10, olw=OLW_S)
    for z in (0.2, 0.44):
        box(f"querx{z}", (A + 0.07, 0, P + z), (0.05, 2 * A, 0.06), "wood_d", olw=OLW_S); box(f"query{z}", (0, A + 0.07, P + z), (2 * A, 0.05, 0.06), "wood_d", olw=OLW_S)
    door('x', A + 0.06, 0, P, 0.36, 0.52, wood="wood", frame="wood_d", studs="gold", band="iron")
    for sg in (-1, 1):
        box(f"torpf{sg}", (A + 0.06, sg * 0.26, P + 0.42), (0.13, 0.13, 0.84), "wood_d", bev=0.02, olw=OLW_S)
    box("torsturz", (A + 0.06, 0, P + 0.8), (0.12, 0.7, 0.1), "wood_d", bev=0.02, olw=OLW_S)
    for i, q in enumerate(ECKEN):
        h = 1.0 - (0.3 if i == 3 else 0)
        box(f"wt{i}", (*q, P + h / 2), (0.3, 0.3, h), "wood:planken", bev=0.02)
        box(f"wt{i}_b", (*q, P + h), (0.42, 0.42, 0.08), "wood_d", bev=0.02, olw=OLW_S)
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            box(f"wt{i}_p{sx}{sy}", (q[0] + sx * 0.15, q[1] + sy * 0.15, P + h + 0.15), (0.05, 0.05, 0.26), "wood_d", olw=OLW_S)
        cone_roof(f"wt{i}_d", (*q, P + h + 0.27), 0.36, 0.4, "roof", rows=2, n=4, a0=math.pi / 4, tip="gold")
    z, f = bergfried(P, 1.62, "wood:planken", kopfm="plaster", kh=0.4, rahmen="wood_d", zf=P + 1.26)
    R = 0.49
    for k in range(8):
        a, b = (math.pi / 8 + 2 * math.pi * (k + d) / 8 for d in (0, 1))
        p, q = (Vector((BF[0] + R * math.cos(t), BF[1] + R * math.sin(t), 0)) for t in (a, b))
        rod(f"fw{k}", p + Vector((0, 0, z - 0.34)), p + Vector((0, 0, z)), 0.036, "wood_d", n=6, olw=OLW_S)
        for zz in (z - 0.32, z - 0.02):
            rod(f"fr{k}{zz:.2f}", p + Vector((0, 0, zz)), q + Vector((0, 0, zz)), 0.036, "wood_d", n=6, olw=OLW_S)
    clanwappen(P + 1.42, f + 0.06, 0.44, rand="gold", tuch="flag")
    cone_roof("bf_dach", (*BF, z), 0.66, 0.66, "roof", rows=3, n=8, a0=math.pi / 8, tip="gold")
    flag("fahne", (*BF, z + 0.62), T.HMAX[1] - z - 0.72, L=0.4, H=0.24)
    lantern("laterne", (0.84, 0.46, P), h=0.36); woodpile("holz", (0.1, 0.82, P), rz=0)
    garden(P, [(-0.36, 0.83, 0.48, "flower")])


def burg_2():
    """Stein: Zinnenmauer, runde Steintuerme mit Kegeldaechern, Bergfried mit Uhr und Fachwerk-Wehrgang, Kamin."""
    P = thema(2, 1.88)
    mauern(P, 0.6, "stone", zinne="stone", trim="stone_d")
    tor(P, 0.84, "stone", dach="roof", wood="wood", vous="stone_d", key="gold", studs="iron", band="iron")
    zs = tuerme(P, 1.12, "stone", band="stone_d", dh=0.52, fuss="stone_d")
    for i in (1, 2, 3):
        with vorn(Vector((*ECKEN[i], zs[i] - 0.36)) + TO_CAM * 0.19):
            box(f"scharte{i}", (0, 0, 0), (0.05, 0.02, 0.2), "dark", olw=OLW_S)
    z, f = bergfried(P, 1.82, "stone", kopfm="plaster", kh=0.42)
    R = 0.49
    for k in range(8):
        a, b = (math.pi / 8 + 2 * math.pi * (k + d) / 8 for d in (0, 1))
        p, q = (Vector((BF[0] + R * math.cos(t), BF[1] + R * math.sin(t), 0)) for t in (a, b))
        rod(f"fw{k}", p + Vector((0, 0, z - 0.36)), p + Vector((0, 0, z)), 0.036, "wood_d", n=6, olw=OLW_S)
        for zz in (z - 0.34, z - 0.02):
            rod(f"fr{k}{zz:.2f}", p + Vector((0, 0, zz)), q + Vector((0, 0, zz)), 0.036, "wood_d", n=6, olw=OLW_S)
    clanwappen(P + 1.52, f, 0.46)
    fk = R * math.cos(math.pi / 8)
    small_clock("uhr", 'y', BF[1] + fk, BF[0], z - 0.18, 0.15); window('x', BF[0] + fk, BF[1], z - 0.18, 0.17, 0.17, frame="wood_d", cross=False, name="kopff")
    cone_roof("bf_dach", (*BF, z), 0.64, 0.72, "roof", rows=3, n=8, a0=math.pi / 8, tip="gold")
    k = (-0.5, -0.12)
    box("kamin", (*k, z + 0.1), (0.15, 0.15, 0.72), wallmat("stone_d", TOWER_PAT), bev=0.02); box("kamin_top", (*k, z + 0.47), (0.21, 0.21, 0.06), "stone", olw=OLW_S); SMOKE.append(Vector((*k, z + 0.54)))
    flag("fahne", (*ECKEN[2], zs[2] + 0.5), 0.5, L=0.36, H=0.22, pole="iron")
    lantern("laterne", (0.84, 0.46, P), h=0.38); barrel("fass", (0.1, 0.85, P), r=0.085, h=0.2)
    garden(P, [(-0.34, 0.84, 0.48, "flower")])


def burg_3():
    """Metall: Stahlbaender und Nieten, Spitzhelme auf allen Tuermen, Fallgitter, gepanzerter Bergfried."""
    P = thema(3, 1.88)
    mauern(P, 0.62, "stone", zinne="stone", trim="steel")
    tor(P, 0.9, "stone", wood="iron", frame="steel", band="steel", studs="gold")
    box("torblech", (A + 0.05, 0, P + 0.9), (0.38, 0.6, 0.09), "steel", bev=0.02, olw=OLW_S)
    for sg in (-1, 1):
        lathe(f"torspitze{sg}", (A + 0.1, sg * 0.24, P + 0.94), [(0.06, 0), (0, 0.24)], "steel", n=8, olw=OLW_S)
    for i, q in enumerate(ECKEN):
        h = 1.14 - (0.32 if i == 3 else 0)
        rd_tower(f"turm{i}", q, 0.19, P, h, "stone", roof=None, n=18)
        for zz in (0.12, h - 0.14):
            cyl(f"turm{i}_b{zz:.1f}", (*q, P + zz), 0.215, 0.1, "steel", n=20, olw=OLW_S)
        lathe(f"turm{i}_helm", (*q, P + h - 0.02), [(0.27, 0), (0.25, 0.07), (0.17, 0.24), (0.07, 0.38), (0.02, 0.5), (0, 0.68)], "stahl", n=20)
        cyl(f"turm{i}_ring", (*q, P + h - 0.01), 0.275, 0.05, "gold", n=20, olw=OLW_S)
        if i:
            twinkle((*q, P + h + 0.5), 0.12)
    z, f = bergfried(P, 2.0, "stone", kopfm="steel", kh=0.22, zinne="steel", rahmen="steel")
    a0 = math.pi / 8
    for zz in (0.7, 1.84):
        lathe(f"bf_band{zz}", (*BF, P + zz), [(0.44, 0), (0.44, 0.1)], "iron", n=8, a0=a0, smooth=False, olw=OLW_S)
        for k in range(8):
            t = a0 + 2 * math.pi * k / 8
            sphere(f"bf_niet{zz}{k}", (BF[0] + 0.44 * math.cos(t), BF[1] + 0.44 * math.sin(t), P + zz + 0.05), 0.035, "gold", seg=8, olw=0, shadow=False)
    clanwappen(P + 1.5, f + 0.03, 0.5, rand="steel", tuch="flag")
    lathe("haube", (*BF, z), [(0.4, 0), (0.38, 0.12), (0.3, 0.3), (0.16, 0.44), (0.07, 0.5), (0, 0.98)], "roof", n=24)
    cyl("haube_ring", (*BF, z), 0.42, 0.07, "steel", n=24, olw=OLW_S)
    for k in range(4):
        a = math.pi / 2 * k
        q = [Vector((BF[0] + pr * math.cos(a), BF[1] + pr * math.sin(a), z + pz)) for pr, pz in ((0.4, 0.04), (0.39, 0.12), (0.31, 0.3), (0.17, 0.44), (0.07, 0.52))]
        for i in range(4):
            rod(f"rippe{k}{i}", q[i], q[i + 1], 0.024, "steel", n=6, olw=OLW_S * 0.7, shadow=False)
    twinkle((*BF, z + 0.8), 0.17)
    fire("feuer", (0.8, 0.46, P), s=0.62)
    flag("fahne", (-0.84, 0.3, P), 2.15, L=0.38, H=0.24, pole="iron", knob="steel")


def burg_4():
    """Magie: Kristalle schweben ueber den Tuermen, der Bergfried traegt einen grossen Kristall im Zauberring."""
    P = thema(4, 1.88)
    mauern(P, 0.58, "stone", zinne="stone", trim="stone_d")
    tor(P, 0.86, "stone", wood="roof", band="gold", vous="stone_d", key="crystal")
    zs = tuerme(P, 0.98, "stone", dach=None, band="gold", fuss="stone_d")
    for i, q in enumerate(ECKEN):
        lathe(f"schale{i}", (*q, zs[i] - 0.02), [(0.17, 0), (0.25, 0.08), (0.25, 0.14), (0.13, 0.14)], "roof", n=20)
        cyl(f"schalenr{i}", (*q, zs[i] + 0.11), 0.255, 0.045, "gold", n=20, olw=OLW_S)
    schweb_kristalle([(Vector((*ECKEN[i], zs[i] + 0.4)), 1.35) for i in (1, 2, 3)], r=0.095)
    crystal("hinten", (*ECKEN[0], zs[0] + 0.36), 0.12, 0.16, 0.28, shadow=False)
    z, f = bergfried(P, 2.02, "stone", kopfm="stone_d", kh=0.2, trim="gold", glas="glass_m")
    clanwappen(P + 1.6, f, 0.5)
    lathe("krater", (*BF, z), [(0.44, 0), (0.3, 0.2), (0.22, 0.24)], "roof:ziegel", n=8, a0=math.pi / 8, smooth=False, uv=("slope", z, z + 0.24, 0.15, None))
    cyl("krater_g", (*BF, z + 0.22), 0.25, 0.07, "gold", n=20, olw=OLW_S)
    m = Vector((*BF, z + 0.72))
    with fx_layer("kristall", "front", move=(0, -4), period=3.4, phase=0.0):
        crystal("kristall", m, 0.23, 0.32, 0.56, fx=True, shadow=False)
    GLOWS.append(dict(at=m, r=0.6, color="#8DEBFF")); twinkle(m + Vector((0, 0, 0.36)), 0.2, "#D9FBFF")
    zauberring("ring", m, 0.46, 0.034, "gold", n=4, dot=0.11)
    PARTS.append(dict(at=m, w=1.4, h=1.2, n=6, period=4.0, kind="mote", color="#A5F3FF"))
    kristallbund("kb", (0.8, 0.48, P), 0.5); garden(P, [(-0.3, 0.84, 0.48, "white")])


def burg_5():
    """Legendaer: weisse Mauern mit Goldkanten, Goldtuerme, der Bergfried traegt eine Koenigskrone, Banner."""
    P = thema(5, 1.88)
    mauern(P, 0.62, "stone", zinne="stone", trim="gold")
    tor(P, 0.9, "stone", wood="roof", frame="gold", band="gold", studs="gold_l")
    box("torgold", (A + 0.05, 0, P + 0.9), (0.38, 0.6, 0.08), "gold", bev=0.02, olw=OLW_S)
    zs = tuerme(P, 1.14, "stone", band="gold", dh=0.56, fuss="gold")
    for i in (1, 2, 3):
        cyl(f"tkranz{i}", (*ECKEN[i], zs[i] - 0.06), 0.25, 0.05, "gold", n=20, olw=OLW_S)
    z, f = bergfried(P, 2.2, "stone", kh=0.2, trim="gold", rahmen="gold", fuss="gold", zf=P + 1.96)
    a0 = math.pi / 8
    for k in range(8):
        t = a0 + 2 * math.pi * k / 8
        rod(f"kante{k}", (BF[0] + 0.41 * math.cos(t), BF[1] + 0.41 * math.sin(t), P + 0.1), (BF[0] + 0.41 * math.cos(t), BF[1] + 0.41 * math.sin(t), P + 2.18), 0.034, "gold", n=8, olw=OLW_S)
    clanwappen(P + 1.66, f, 0.52)
    top = crown("krone", (*BF, z), 0.48)
    PARTS.append(dict(at=Vector((*BF, z + 0.5)), w=1.4, h=1.2, n=5, period=4.2, kind="star", color="#FFE08A"))
    for sg in (-1, 1):
        flag(f"fahne{sg}", (*ECKEN[2 if sg > 0 else 1], zs[1] + 0.56), 0.42, L=0.36, H=0.22, pole="gold")
    banner_wall('y', A + 0.085, 0.0, P + 0.5, w=0.24, h=0.24, name="ban0")
    garden(P, [(0.8, 0.5, 0.48, "white"), (-0.34, 0.84, 0.48, "white")])


def burg_6():
    """Himmel: Marmorburg, darueber schwebt der Bergfried auf einer eigenen Insel, Wolken ziehen vorbei."""
    P = thema(6, 1.88)
    mauern(P, 0.6, "marble", zinne="marble", trim="gold")
    tor(P, 0.88, "marble", dach="roof", wood="roof", frame="gold", band="gold")
    zs = tuerme(P, 1.08, "marble", band="gold", dh=0.6, fuss="gold")
    r = 0.4
    cyl("stumpf", (*BF, P), r, 0.95, wallmat("marble", TOWER_PAT), n=30); cyl("stumpf_g", (*BF, P + 0.93), r + 0.07, 0.09, "gold", n=30, olw=OLW_S)
    cyl("strahlring", (*BF, P + 1.01), 0.27, 0.05, "glass_m", n=26, olw=OLW_S, shadow=False)
    cyl("lichtsaeule", (*BF, P + 1.04), 0.14, 0.76, "glass_m", n=16, olw=OLW_S, shadow=False)
    iz = P + 2.3
    with fx_layer("insel", "front", move=(0, -5), period=4.6, phase=0.0):
        schwebefels("insel", (*BF, iz), 0.54, 0.6)
        lathe("iburg", (*BF, iz + 0.04), [(0.3, 0), (0.3, 0.74)], "marble", n=8, a0=math.pi / 8, smooth=False, fx=True)
        lathe("iburg_g", (*BF, iz + 0.72), [(0.38, 0), (0.38, 0.08)], "gold", n=8, a0=math.pi / 8, smooth=False, olw=OLW_S)
        cone_roof("iburg_d", (*BF, iz + 0.8), 0.45, 0.66, "roof", rows=3, n=8, a0=math.pi / 8, tip="gold")
        for face, u in (('x', BF[1]), ('y', BF[0])):
            window(face, BF[0] + 0.3 * math.cos(math.pi / 8), u, iz + 0.42, 0.14, 0.26, frame="gold", glass="glass_m", arch=True, cross=False, name="if" + face)
        clanwappen(iz + 0.36, 0.29, 0.42)
        for i, du in enumerate((-0.42, 0.42)):
            q = Vector((*BF, iz + 0.05)) + R_SCR * du
            lathe(f"ibaum{i}", q, [(0.09, 0), (0.1, 0.05), (0, 0.3)], "leaf_d" if i else "leaf", n=12, olw=OLW_S)
    PARTS.append(dict(at=Vector((*BF, P + 1.3)), w=0.4, h=0.6, n=5, period=2.4, kind="mote", color="#C8FAFF"))
    wolken((*BF, 0), ((-0.62, P + 1.62, 0.32, 5, 9.5, True), (0.68, P + 1.42, 0.3, -5, 11.0, True), (0.62, iz + 1.0, 0.27, -6, 12.0, False)))
    ORBITS.append(dict(c=Vector((*BF, iz + 0.6)), u=Vector((0.84, 0, 0)), v=Vector((0, 0.84, 0.2)), n=2, period=8.0, r=0.15, color="#FFFFFF", kind="bird"))
    garden(P, [(0.8, 0.5, 0.48, "white"), (-0.34, 0.84, 0.48, "white")])


def burg_7():
    """Sturm: Schieferburg, Blitzspulen auf den Ecktuermen und dem Bergfried, Gewitterwolken, Regen."""
    P = thema(7, 1.88)
    mauern(P, 0.62, "stone", zinne="stone", trim="steel")
    tor(P, 0.9, "stone", wood="iron", frame="steel", band="steel", studs="glass_m")
    box("torblech", (A + 0.05, 0, P + 0.9), (0.38, 0.6, 0.08), "steel", bev=0.02, olw=OLW_S)
    ecken = []
    for i, q in enumerate(ECKEN):
        h = 1.04 - (0.3 if i == 3 else 0)
        rd_tower(f"turm{i}", q, 0.2, P, h, "stone", roof=None, crenel="stone", band="steel", n=18)
        e = coil(f"spule{i}", (*q, P + h), 0.62, r=0.13, rings=3)
        if i in (1, 2):
            ecken.append(e)
    z, f = bergfried(P, 2.36, "stone", kopfm="stone_d", kh=0.22, trim="steel", zinne="stone", glas="glass_m", rahmen="steel")
    clanwappen(P + 1.8, f, 0.54, rand="steel", tuch="roof_l")
    cyl("helmring", (*BF, z), 0.36, 0.1, "steel", n=24, olw=OLW_S)
    lathe("helm", (*BF, z + 0.08), [(0.34, 0), (0.24, 0.2), (0.12, 0.32)], "roof", n=24)
    stab = coil("stab", (*BF, z + 0.36), 0.5, r=0.14, rings=2)
    gewitter((*BF, stab.z + 0.36), stab, ecken, s=0.42, breit=0.42, regen=(1.8, 2.4))
    lantern("laterne", (0.84, 0.46, P), h=0.36, glass="glass_m")


def burg_8():
    """Sonne: Sandsteinburg mit blauen Zwiebelkuppeln, goldene Hauptkuppel vor der Sonnenscheibe."""
    P = thema(8, 1.88)
    mauern(P, 0.62, "stone", zinne="stone", trim="gold", mer=0.11, gap=0.1)
    tor(P, 0.92, "stone", wood="roof", frame="gold", band="gold", studs="gold_l")
    box("torgold", (A + 0.05, 0, P + 0.92), (0.38, 0.6, 0.08), "gold", bev=0.02, olw=OLW_S)
    zs = tuerme(P, 1.12, "stone", dach=None, band="gold", fuss="stone_d")
    for i, q in enumerate(ECKEN):
        cyl(f"tkranz{i}", (*q, zs[i] - 0.01), 0.24, 0.06, "gold", n=20, olw=OLW_S); onion_k(f"tkuppel{i}", (*q, zs[i] + 0.04), 0.23, 0.46, m="roof")
    z, f = bergfried(P, 2.24, "stone", kh=0.2, trim="gold", rahmen="gold", zf=P + 2.0)
    clanwappen(P + 1.7, f, 0.54)
    cyl("trommel", (*BF, z), 0.36, 0.2, "roof", n=28); cyl("trommel_g", (*BF, z + 0.18), 0.41, 0.07, "gold", n=28, olw=OLW_S)
    onion_k("kuppel", (*BF, z + 0.24), 0.42, 0.86)
    sun_disc("sonne", Vector((*BF, z + 0.62)) - TO_CAM * 0.7, 0.52, spin=7.0)
    PARTS.append(dict(at=Vector((*BF, z + 0.6)), w=1.7, h=1.3, n=6, period=4.4, kind="star", color="#FFE38C"))
    fire("feuer", (0.8, 0.48, P), s=0.6, bowl="gold"); garden(P, [(-0.32, 0.84, 0.48, "flower")])


def burg_9():
    """Kosmos: fliederfarbene Burg mit Sternenkuppeln, ueber dem Bergfried ein Planet mit Ring, Mondsichel."""
    P = thema(9, 1.88)
    mauern(P, 0.62, "stone", zinne="stone", trim="gold")
    tor(P, 0.92, "stone", wood="dome", frame="gold", band="gold", studs="gold_l")
    box("torgold", (A + 0.05, 0, P + 0.92), (0.38, 0.6, 0.08), "gold", bev=0.02, olw=OLW_S)
    zs = tuerme(P, 1.12, "stone", dach=None, band="gold", fuss="stone_d")
    for i, q in enumerate(ECKEN):
        cyl(f"tkranz{i}", (*q, zs[i] - 0.01), 0.24, 0.06, "gold", n=20, olw=OLW_S); dome(f"tkuppel{i}", (*q, zs[i] + 0.04), 0.22, 0.26, "dome", n=22)
        dome_stars(f"tstern{i}", (*q, zs[i] + 0.04), 0.2, 0.24, ((-18, 34, 0.055), (24, 50, 0.045)))
        cyl(f"tdorn{i}", (*q, zs[i] + 0.28), 0.02, 0.16, "gold", n=8, olw=OLW_S); sphere(f"tkugel{i}", (*q, zs[i] + 0.47), 0.045, "gold_l", seg=10, olw=OLW_S)
    z, f = bergfried(P, 2.3, "stone", kopfm="dome", kh=0.26, trim="gold", glas="glass_m", rahmen="gold", zf=P + 2.04)
    clanwappen(P + 1.72, f, 0.54, feld="dome", tuch="roof_l")
    dome("bkuppel", (*BF, z - 0.02), 0.45, 0.34, "dome", n=28); dome_stars("bstern", (*BF, z - 0.02), 0.43, 0.32, ((-40, 26, 0.07), (-8, 46, 0.08), (30, 24, 0.075)))
    cyl("sockelg", (*BF, z + 0.3), 0.13, 0.12, "gold", n=20, olw=OLW_S)
    m = Vector((*BF, z + 0.92))
    planet("planet", m, 0.4)
    twinkle(m + CAMD * 0.36 + R_SCR * -0.14 + Vector((0, 0, 0.16)), 0.16, "#FFF6D0")
    mond(m - TO_CAM * 0.6 + R_SCR * 0.52 + Vector((0, 0, 0.66)), 0.24)
    PARTS.append(dict(at=m + Vector((0, 0, 0.3)), w=1.9, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF")); PARTS.append(dict(at=m, w=1.6, h=1.2, n=5, period=4.6, kind="star", color="#E3D8FF"))
    garden(P, [(0.8, 0.5, 0.48, "white"), (-0.34, 0.84, 0.48, "white")])


def burg_10():
    """Goettlich: Marmorburg mit Kristalltuermen, gefluegelter Bergfried mit Kristallkrone und Heiligenschein."""
    P = thema(10, 1.88)
    mauern(P, 0.62, "marble", zinne="marble", trim="gold")
    tor(P, 0.92, "marble", wood="roof", frame="gold", band="gold", studs="crystal")
    prism("giebel", (A + 0.19, 0, P + 0.92), (0, -1, 0), (0, 0, 1), (-1, 0, 0), [(-0.32, 0), (0.32, 0), (0, 0.24)], 0.3, "gold", olw=OLW_S * 1.2)
    zs = tuerme(P, 1.1, "marble", dach=None, band="gold", fuss="gold")
    for i, q in enumerate(ECKEN):
        lathe(f"tkopf{i}", (*q, zs[i] - 0.02), [(0.19, 0), (0.26, 0.07), (0.26, 0.12)], "gold", n=20, olw=OLW_S)
        for k in range(5):
            a = 2 * math.pi * k / 5
            crystal(f"tk{i}{k}", (q[0] + 0.13 * math.cos(a), q[1] + 0.13 * math.sin(a), zs[i] + 0.13), 0.06, 0.05, 0.24, tilt=(14 * math.sin(a), -14 * math.cos(a), 0), shadow=False)
        crystal(f"tkm{i}", (*q, zs[i] + 0.18), 0.1, 0.1, 0.42, shadow=False)
        if i:
            GLOWS.append(dict(at=Vector((*q, zs[i] + 0.34)) + TO_CAM * 0.12, r=0.3, color="#BFF4FF"))
    z, f = bergfried(P, 2.62, "marble", kh=0.2, trim="gold", glas="glass_m", rahmen="gold", fuss="gold", zf=P + 2.36)
    a0 = math.pi / 8
    for k in range(8):
        t = a0 + 2 * math.pi * k / 8
        cyl(f"ecks{k}", (BF[0] + 0.41 * math.cos(t), BF[1] + 0.41 * math.sin(t), P + 0.1), 0.04, 2.46, "white", n=10, olw=OLW_S)
    clanwappen(P + 1.94, f + 0.02, 0.58)
    lathe("bdach", (*BF, z), [(0.52, 0), (0.3, 0.24)], "roof:ziegel", n=8, a0=a0, smooth=False, uv=("slope", z, z + 0.24, 0.15, None)); cyl("bdach_g", (*BF, z + 0.22), 0.33, 0.08, "gold", n=24, olw=OLW_S)
    goettlich(BF, z - 0.3, z + 0.3, off=0.42, span=1.0, k=0.78, schein=0.42)
    garden(P, [(0.8, 0.5, 0.48, "white"), (-0.34, 0.84, 0.48, "white")])


BUILD = {"clan_castle": dict(slug="clan-castle", half=1.0, h=lambda L: 3.5 + 0.31 * (L - 1),   # Rathaus 4,0 .. 7,8
                             fn={1: burg_1, 2: burg_2, 3: burg_3, 4: burg_4, 5: burg_5, 6: burg_6, 7: burg_7, 8: burg_8, 9: burg_9, 10: burg_10})}

if __name__ == "__main__":
    bauen(BUILD)
