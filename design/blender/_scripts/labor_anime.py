"""Menschen-Forschungslabor im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python labor_anime.py -- research_lab <stufen> <out_dir> [res] [tag] [nur_ebene]

Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
Erkennungszeichen auf jeder Stufe: der grosse Rundkolben mit leuchtendem Elixier, dazu Rohre, Kessel, Buecher (2 x 2 Kacheln).
"""
import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from militaer_teile import *


def saft(farbe, hell, schatten=(0.70, 0.60, 0.80)):
    """Farbe des Elixiers dieser Stufe."""
    PAL["saft"] = (farbe, schatten, 0, False)
    PAL["saft_l"] = (hell, None, 0, True)


def kranz(name, c, r, m="wood_d", n=6, h=0.3, oben=1.0):
    """Halterung: Ring mit Stuetzen, in dem der Kolben sitzt."""
    torus(name + "_ring", (c[0], c[1], c[2] + h), r, 0.045, m, n=36, k=8, olw=OLW_S)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n + math.pi / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        rod(f"{name}_st{k}", Vector(c) + d * r * oben, Vector(c) + d * r + Vector((0, 0, h)), 0.04, m, n=8, olw=OLW_S)


def lab_1():
    """Holz: Alchemistenhuette, auf dem Dachpodest der Bernsteinkolben unter einem Schindeldach, krummes Ofenrohr."""
    saft("#F2A63B", "#FFDD98")
    P = plinth(s=1.84, h=0.13, steps=None, path=None)
    c = (-0.12, -0.12); a = 0.56
    zt = hall("huette", c[0] - a, c[0] + a, c[1] - a, c[1] + a, P, 0.72, "wood:planken", base_h=0.16)
    for sx, sy in ((1, 1), (1, -1), (-1, 1)):
        box("eckpfosten", (c[0] + sx * a, c[1] + sy * a, (P + zt) / 2), (0.12, 0.12, zt - P), "wood_d", bev=0.02, olw=OLW_S)
    box("deck", (*c, zt + 0.04), (2 * a + 0.24, 2 * a + 0.24, 0.09), "wood_d", bev=0.02)
    box("deck_o", (*c, zt + 0.09), (2 * a + 0.14, 2 * a + 0.14, 0.03), "wood:planken", olw=OLW_S)
    z = zt + 0.1
    kranz("gestell", (*c, z), 0.27, m="iron", h=0.13)
    kolben("kolben", (*c, z + 0.05), r=0.37, hals=0.2, metall="kupfer", glow="#FFC46B", dampf=False)
    with placed((*c, 0)):
        for k in range(4):                         # Pfosten links und rechts vom Kolben, nie davor
            a_ = math.pi / 2 * k
            box(f"pf{k}", (0.6 * math.cos(a_), 0.6 * math.sin(a_), z + 0.69), (0.09, 0.09, 1.38), "wood_d", olw=OLW_S)
        lathe("rahm", (0, 0, z + 1.32), [(0.7, 0), (0.7, 0.08)], "wood_d", n=8, a0=math.pi / 8, smooth=False, olw=OLW_S)
        cone_roof("dach", (0, 0, z + 1.38), 0.78, 0.48, "roof", rows=2, n=8, a0=math.pi / 8, tip="gold")
    door('x', c[0] + a, c[1], P, 0.36, 0.54, wood="wood_d", frame="stone_d")
    window('y', c[1] + a, c[0] - 0.14, P + 0.42, 0.24, 0.24, shutters="flag", name="fy")
    with vorn(fp('y', c[1] + a, c[0] + 0.36, P + 0.5, 0.05), 'y'):     # Aushaengeschild mit Phiole
        scheibe("schild", (0, 0, 0), 0.12, 0.04, "wood_d"); flaeschchen("schildphiole", (0, -0.06, -0.09), 0.85, "saft")
    rohrzug("ofenrohr", ((-0.72, -0.42, zt - 0.3), (-0.9, -0.42, zt - 0.3), (-0.9, -0.42, zt + 0.5), (-0.84, -0.42, zt + 0.95)), r=0.075, m="iron", flansch="iron")
    lathe("ofenhut", (-0.84, -0.42, zt + 0.98), [(0.14, 0), (0.0, 0.13)], "iron", n=12, olw=OLW_S); SMOKE.append(Vector((-0.84, -0.42, zt + 1.14)))
    s_ = kessel("kessel", (0.68, 0.66, P), r=0.17, h=0.3)
    rohrzug("rohr", (s_ - Vector((0, 0, 0.03)), s_ + Vector((0, 0, 0.12)), (c[0] + a + 0.0, 0.42, s_.z + 0.12), (c[0] + a - 0.02, 0.42, zt + 0.06)), r=0.038)
    barrel("fass", (0.72, -0.72, P), r=0.13, h=0.29); buecher("buch", (0.76, 0.18, P + 0.01), 3, 0.86)
    flaeschchen("ph0", (0.38, 0.8, P), 1.1, "crystal"); flaeschchen("ph1", (0.2, 0.84, P), 0.95, "rot")
    flag("fahne", (-0.78, 0.78, P), 1.9, L=0.44, H=0.26)
    garden(P, [(-0.42, 0.78, 0.42, "flower")])


def lab_2():
    """Stein: runder Steinturm mit Fachwerk-Obergeschoss und Uhr, Rubinkolben auf dem Dach, gemauerter Kamin, Kesselhaus."""
    saft("#E8586E", "#FFC0C6")
    P = plinth(s=1.84, h=0.16, steps=None, path=None)
    c = (-0.16, -0.16); r = 0.58
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("fuss", (*c, P), r + 0.07, 0.16, wallmat("stone_d", TOWER_PAT), n=36); cyl("turm", (*c, P), r, 0.8, wallmat("stone", TOWER_PAT), n=36)
    z1 = P + 0.8; R = 0.7; a0 = math.pi / 8
    lathe("krag", (*c, z1 - 0.1), [(r, 0), (R, 0.12)], "wood_d", n=8, a0=a0, smooth=False, olw=OLW_S)
    lathe("fachwerk", (*c, z1), [(R, 0), (R, 0.52)], "plaster", n=8, a0=a0, smooth=False)
    for k in range(8):
        a = a0 + 2 * math.pi * k / 8; b = a + 2 * math.pi / 8
        p, q = Vector((c[0] + R * math.cos(a), c[1] + R * math.sin(a), 0)), Vector((c[0] + R * math.cos(b), c[1] + R * math.sin(b), 0))
        rod(f"st{k}", p + Vector((0, 0, z1)), p + Vector((0, 0, z1 + 0.52)), 0.045, "wood_d", n=6, olw=OLW_S)
        for zz in (z1 + 0.03, z1 + 0.5):
            rod(f"rg{k}{zz:.1f}", p + Vector((0, 0, zz)), q + Vector((0, 0, zz)), 0.042, "wood_d", n=6, olw=OLW_S)
        rod(f"sb{k}", p + Vector((0, 0, z1 + 0.04)), (p + q) / 2 + Vector((0, 0, z1 + 0.48)), 0.03, "wood_d", n=6, olw=OLW_S * 0.7) if k in (2, 7) else None
    f = R * math.cos(math.pi / 8)
    with vorn(Vector((*c, z1 + 0.27)) + TO_CAM * (f + 0.01)):          # Zunftzeichen mit Phiole
        scheibe("zunft", (0, 0, 0), 0.17, 0.05, "gold"); scheibe("zunft_f", (0, 0, 0), 0.135, 0.06, "roof", olw=0, shadow=False); flaeschchen("zunftphiole", (0, -0.08, -0.11), 0.95, "saft")
    small_clock("uhr", 'y', c[1] + f, c[0], z1 + 0.27, 0.2); window('x', c[0] + f, c[1], z1 + 0.27, 0.26, 0.26, frame="wood_d", name="fx")
    zt = z1 + 0.54
    lathe("dachkranz", (*c, zt), [(R + 0.14, 0), (0.42, 0.24)], "roof:ziegel", n=8, a0=a0, smooth=False, uv=("slope", zt, zt + 0.24, 0.15, None))
    cyl("dachring", (*c, zt + 0.22), 0.4, 0.09, "stone", n=30, olw=OLW_S)
    kranz("gestell", (*c, zt + 0.28), 0.29, m="iron", h=0.14)
    kolben("kolben", (*c, zt + 0.32), r=0.4, hals=0.24, metall="kupfer", glow="#FF9AA8")
    door('x', c[0] + r - 0.01, c[1], P, 0.34, 0.52, vous="stone_d", key="gold", wood="wood_d")
    k = (-0.78, -0.1)
    box("kamin", (*k, P + 0.95), (0.24, 0.24, 1.9), wallmat("stone_d"), bev=0.03); box("kamin_top", (*k, P + 1.92), (0.32, 0.32, 0.08), "stone", bev=0.02); SMOKE.append(Vector((*k, P + 2.0)))
    s_ = kessel("kessel", (0.62, 0.62, P), r=0.2, h=0.36)
    rohrzug("rohr", (s_ - Vector((0, 0, 0.03)), s_ + Vector((0, 0, 0.1)), (0.3, 0.3, s_.z + 0.1), (0.2, 0.2, s_.z + 0.1)), r=0.04)
    woodpile("holz", (0.1, 0.78, P), rz=0); buecher("buch", (0.76, -0.1, P + 0.01), 3, 0.84); flaeschchen("ph0", (0.8, 0.22, P), 1.05, "crystal")
    lantern("laterne", (0.8, -0.8, P), h=0.55); barrel("fass", (-0.62, 0.74, P), r=0.12, h=0.27)
    garden(P, [(-0.24, 0.82, 0.4, "flower")])


def lab_3():
    """Metall: Dampflabor, genieteter Stahlkessel mit drehenden Zahnraedern, Kolben im Stahlkaefig unter dem Spitzhelm."""
    saft("#FF8A3C", "#FFD08A")
    PAL["stone"] = ("#D9D4CC", (0.62, 0.62, 0.86), 0, False)
    P = plinth(s=1.86, h=0.17, steps=None, path=None)
    c = (-0.14, -0.14); r = 0.62
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("fuss", (*c, P), r + 0.08, 0.2, wallmat("stone_d", TOWER_PAT), n=36); cyl("tank", (*c, P + 0.18), r, 1.0, "steel", n=40)
    for z in (0.22, 0.66, 1.08):
        cyl(f"band{z}", (*c, P + z), r + 0.03, 0.1, "iron", n=40, olw=OLW_S)
        for k in range(22):
            a = 2 * math.pi * k / 22
            sphere(f"niet{z}{k}", (c[0] + (r + 0.035) * math.cos(a), c[1] + (r + 0.035) * math.sin(a), P + z + 0.05), 0.026, "gold", seg=8, olw=0, shadow=False)
    zt = P + 1.18
    lathe("schulter", (*c, zt - 0.01), [(r, 0), (r * 0.86, 0.12), (0.4, 0.18)], "roof", n=40)
    kranz("gestell", (*c, zt + 0.15), 0.3, m="iron", h=0.12)
    kolben("kolben", (*c, zt + 0.18), r=0.39, hals=0.16, metall="iron", korken=None, glow="#FFB066", dampf=False)
    for k in range(4):                             # Stahlkaefig
        a = math.pi * k / 2 + math.pi / 4 + math.pi / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        q = [Vector((*c, zt + 0.12)) + d * 0.46, Vector((*c, zt + 0.62)) + d * 0.48, Vector((*c, zt + 0.98)) + d * 0.24]
        for i in range(2):
            rod(f"kaefig{k}{i}", q[i], q[i + 1], 0.034, "steel", n=8, olw=OLW_S)
        sphere(f"kaefigk{k}", q[1], 0.05, "gold", seg=10, olw=OLW_S * 0.8)
    lathe("helm", (*c, zt + 0.96), [(0.32, 0), (0.3, 0.07), (0.17, 0.2), (0.06, 0.3), (0, 0.56)], "stahl", n=20)
    twinkle((*c, zt + 1.4), 0.16)
    px = c[0] + r
    box("tuerhaus", (px - 0.05, c[1], P + 0.38), (0.22, 0.56, 0.76), "iron", bev=0.03); door('x', px + 0.06, c[1], P, 0.32, 0.5, wood="iron", frame="steel", band="steel", studs="gold")
    with vorn(Vector((c[0], c[1], P + 0.92)) + TO_CAM * (r + 0.02)):    # grosse Druckanzeige
        scheibe("uhr", (0, 0, 0), 0.2, 0.06, "gold"); scheibe("uhrblatt", (0, 0, 0), 0.15, 0.075, "clockf", olw=0, shadow=False)
        with lokal((0, -0.085, -0.03), kipp=38):
            box("zeiger", (0, 0, 0.05), (0.03, 0.01, 0.15), "rot", olw=0, shadow=False)
    q = Vector((c[0], c[1], P + 0.62)) + R_SCR * 0.62 + TO_CAM * 0.42
    zahnrad("rad0", q, R=0.25, m="gold", nabe="iron", z=10, spin=20.0); zahnrad("rad1", q + R_SCR * 0.26 + Vector((0, 0, -0.29)), R=0.16, m="kupfer", nabe="iron", z=8, spin=-25.0)
    s_ = kessel("kessel", (0.7, 0.62, P), r=0.18, h=0.34, ring="steel")
    rohrzug("rohr", (s_ - Vector((0, 0, 0.03)), s_ + Vector((0, 0, 0.1)), (0.42, 0.34, s_.z + 0.1)), r=0.04)
    rohrzug("rohr2", ((0.66, -0.66, P + 0.1), (0.66, -0.66, P + 0.8), (0.3, -0.5, P + 0.8)), r=0.055, flansch="steel")
    cyl("schlot", (-0.82, -0.3, P), 0.1, 1.9, "iron", n=16); cyl("schlot_top", (-0.82, -0.3, P + 1.86), 0.14, 0.08, "steel", n=16, olw=OLW_S); SMOKE.append(Vector((-0.82, -0.3, P + 1.96)))
    PARTS.append(dict(at=Vector((-0.82, -0.3, P + 2.2)), w=0.3, h=0.6, n=4, period=1.6, kind="ember", color="#FF9A3C"))
    spitzhelm("spitz0", (0.82, -0.84, P), 0.26, r=0.07, post="iron"); spitzhelm("spitz1", (-0.84, 0.82, P), 0.26, r=0.07, post="iron")
    flaeschchen("ph0", (0.8, 0.22, P), 1.05, "saft"); buecher("buch", (0.8, -0.24, P + 0.01), 2, 0.74, ("roof", "rot"))


def lab_4():
    """Magie: achteckiger Runenturm, der Kristallkolben schwebt im Zauberring, Buecher und Kristalle kreisen."""
    saft("#4CCBEE", "#C8F8FF", (0.50, 0.66, 0.94))
    P = plinth(s=1.86, h=0.13, tiers=2, shrink=0.2, steps=None, path=None)
    c = (-0.1, -0.1); r = 0.6; a0 = math.pi / 8
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    lathe("okt_fuss", (*c, P), [(r + 0.07, 0), (r + 0.07, 0.14)], "stone_d", n=8, a0=a0, smooth=False)
    lathe("okt", (*c, P), [(r, 0), (r * 0.92, 1.06)], wallmat("stone"), n=8, a0=a0, smooth=False, uv=("planar", P))
    zt = P + 1.06
    lathe("okt_dach", (*c, zt), [(r + 0.1, 0), (r + 0.1, 0.06), (0.44, 0.3)], "roof:ziegel", n=8, a0=a0, smooth=False, uv=("slope", zt, zt + 0.3, 0.15, None))
    lathe("okt_gold", (*c, zt + 0.28), [(0.46, 0), (0.5, 0.08), (0.34, 0.12)], "gold", n=8, a0=a0, smooth=False, olw=OLW_S)
    torus("lichtring", (*c, zt + 0.4), 0.28, 0.03, "glass_m", n=36, k=6, olw=OLW_S, shadow=False)
    f = r * math.cos(math.pi / 8) * 0.97
    door('x', c[0] + f, c[1], P, 0.32, 0.5, wood="roof", frame="stone_d", band="gold", vous="stone", key="crystal")
    window('y', c[1] + f, c[0], P + 0.56, 0.22, 0.42, frame="stone_d", glass="glass_m", arch=True, cross=False, name="fy", vous="stone", key="crystal")
    for k in range(3):                             # Runen am Turm
        a = math.radians(45 + (k - 1) * 0)
        with vorn(Vector((c[0], c[1], P + 0.34 + 0.22 * k)) + TO_CAM * (r - 0.005 - 0.018 * k)):
            platte(f"rune{k}", star_pts(0.06, 0.03, (2, 3, 2)[k], 90), 0.02, "glass_m", olw=0, shadow=False)
    kz = zt + 0.62
    with fx_layer("schwebekolben", "front", move=(0, -4), period=3.6, phase=0.0):
        kolben("kolben", (*c, kz), r=0.39, hals=0.24, metall="gold", korken="crystal", glow="#8DEBFF")
        with vorn(Vector((*c, kz + 0.34)) + CAMD * 0.8):
            platte("kolbenkristall", [(-0.09, 0), (0, -0.15), (0.09, 0), (0, 0.17)], 0.02, "wing", olw=OLW_S * 0.6)
    tilt = (14, -10, 0); mc = Vector((*c, kz + 0.4))
    for part in ("back", "front"):
        with fx_layer(f"ring_{part}", part, move=(0, -2), period=4.4, phase=0.2):
            torus(f"ring_{part}", mc, 0.62, 0.036, "gold", rot=tilt, olw=OLW_S, fx=True, shadow=False, part=part)
    rm = Euler([math.radians(x) for x in tilt]).to_matrix()
    ORBITS.append(dict(c=mc, u=rm @ Vector((0.62, 0, 0)), v=rm @ Vector((0, 0.62, 0)), n=4, period=6.0, r=0.12, color="#FFFFFF", kind="star"))
    for i, (du, dz) in enumerate(((-0.86, 0.16), (0.88, -0.02))):
        with fx_layer(f"buch{i}", "front", move=(0, 5 if i else -5), period=3.0 + 0.6 * i, phase=0.4 * i):
            p = mc + R_SCR * du + Vector((0, 0, dz))
            with vorn(p, kipp=-14 + 28 * i):       # offenes Buch
                for sg in (-1, 1):
                    platte(f"seite{i}{sg}", [(0, -0.1), (sg * 0.2, -0.06), (sg * 0.2, 0.13), (0, 0.09)][::sg], 0.03, "white")
                    platte(f"deckel{i}{sg}", [(0, -0.13), (sg * 0.225, -0.09), (sg * 0.225, 0.15), (0, 0.11)][::sg], 0.02, "roof" if i else "rot", y=0.03)
    schweb_kristalle([(Vector((0.78, -0.78, P + 0.72)), 1.0), (Vector((-0.78, 0.78, P + 0.66)), 0.9)])
    for i, q in enumerate(((0.78, -0.78), (-0.78, 0.78))):
        cyl(f"ks{i}", (*q, P - 0.13), 0.12, 0.4, "stone_d", r2=0.09, n=8, smooth=False, olw=OLW_S); cyl(f"kr{i}", (*q, P + 0.26), 0.11, 0.05, "gold", n=12, olw=OLW_S)
    s_ = kessel("kessel", (0.6, 0.6, P), r=0.17, h=0.3, m="roof")
    buecher("buchst", (0.72, 0.1, P + 0.01), 3, 0.8); flaeschchen("ph0", (0.22, 0.72, P), 1.05, "saft"); flaeschchen("ph1", (0.04, 0.74, P), 0.9, "gold")


def lab_5():
    """Legendaer: weisser Gelehrtenturm mit Goldkanten, Violett-Elixier in einer Koenigskrone, zwei Erkertuermchen."""
    saft("#8A55D8", "#DEC6FF", (0.62, 0.52, 0.86))
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)
    P = plinth(s=1.88, h=0.14, tiers=2, trim="gold", side="stone_d", shrink=0.18, steps=None, path=None)
    c = (-0.1, -0.1); a = 0.5
    zt = hall("turm", c[0] - a, c[0] + a, c[1] - a, c[1] + a, P, 1.36, "stone", trim="gold", base_h=0.16)
    for sx, sy in ((1, 1), (1, -1), (-1, 1)):
        box("ecke", (c[0] + sx * a, c[1] + sy * a, (P + zt) / 2), (0.11, 0.11, zt - P), "gold", bev=0.02, olw=OLW_S)
    door('x', c[0] + a, c[1], P, 0.34, 0.54, wood="roof", frame="gold", band="gold", studs="gold_l")
    window('x', c[0] + a, c[1], P + 0.94, 0.24, 0.36, frame="gold", arch=True, cross=False, name="fx")
    banner_wall('y', c[1] + a, c[0], zt - 0.12, w=0.28, h=0.5, name="ban0")
    window('y', c[1] + a, c[0], P + 0.34, 0.24, 0.26, frame="gold", cross=True, name="fy")
    for i, q in enumerate(((c[0] + a + 0.02, c[1] - a - 0.02), (c[0] - a - 0.02, c[1] + a + 0.02))):
        lathe(f"erker{i}_fuss", (*q, P + 0.66), [(0.03, 0), (0.18, 0.24)], "gold", n=18, olw=OLW_S)
        rd_tower(f"erker{i}", q, 0.18, P + 0.88, 0.62, "stone", roof="roof", roof_h=0.58, over=0.08, rows=2, band="gold", tip="gold", n=18)
    kr = 0.44; kc = (*c, zt + 0.02)
    cyl("kronsockel", kc, 0.5, 0.12, "roof", n=28, olw=OLW_S)
    lathe("reif", (*c, zt + 0.12), [(kr, 0), (kr * 1.06, 0.08), (kr * 1.06, 0.24), (kr * 0.98, 0.27)], "gold", n=10, a0=math.pi / 10, smooth=False)
    for k in range(10):
        t = 2 * math.pi * k / 10 + math.pi / 10
        q = (c[0] + kr * math.cos(t), c[1] + kr * math.sin(t))
        lathe(f"zacke{k}", (*q, zt + 0.37), [(0.085, 0), (0, 0.24)], "gold", n=6, smooth=False, olw=OLW_S); sphere(f"perle{k}", (*q, zt + 0.63), 0.045, "gold_l", seg=10, olw=OLW_S)
        t2 = t + math.pi / 10
        sphere(f"stein{k}", (c[0] + kr * 1.04 * math.cos(t2), c[1] + kr * 1.04 * math.sin(t2), zt + 0.28), 0.045, ("rot", "crystal")[k % 2], seg=10, olw=OLW_S, shadow=False)
    top = kolben("kolben", (*c, zt + 0.22), r=0.4, hals=0.26, metall="gold", korken="gold", glow="#C79BFF")
    cam_prism("stern", (*c, top + 0.16), star_pts(0.16, 0.065, 4, 90), 0.05, "gold", olw=OLW_S, shadow=False); twinkle((*c, top + 0.16), 0.18, "#FFF3C4")
    PARTS.append(dict(at=Vector((*c, zt + 0.8)), w=1.4, h=1.2, n=5, period=4.2, kind="star", color="#FFE08A"))
    s_ = kessel("kessel", (0.66, 0.6, P), r=0.17, h=0.3, m="gold", ring="roof")
    rohrzug("rohr", (s_ - Vector((0, 0, 0.03)), s_ + Vector((0, 0, 0.1)), (0.38, 0.38, s_.z + 0.1)), r=0.036, m="gold", flansch="gold_l")
    buecher("buch", (0.74, 0.1, P + 0.01), 3, 0.8); flaeschchen("ph0", (0.26, 0.74, P), 1.05, "saft"); flaeschchen("ph1", (0.08, 0.76, P), 0.9, "crystal")
    garden(P, [(0.74, -0.72, 0.4, "white"), (-0.5, 0.76, 0.38, "white")])


def lab_6():
    """Himmel: Marmorsockel, darueber schwebt die Laborkuppel mit Himmelselixier an einem Ballon-Ring, Propeller, Wolken."""
    saft("#6FBCF6", "#DDF2FF", (0.56, 0.68, 0.96))
    P = plinth(s=1.88, h=0.14, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.18, steps=None, path=None)
    c = (-0.08, -0.08); r = 0.54
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("fuss", (*c, P), r + 0.07, 0.13, "gold", n=36, olw=OLW_S); cyl("rund", (*c, P + 0.08), r, 0.84, wallmat("marble", TOWER_PAT), n=36)
    saeulen("sl", [(c[0] + r * math.cos(math.radians(45 + 22.5 + 45 * k)), c[1] + r * math.sin(math.radians(45 + 22.5 + 45 * k))) for k in range(8)], P + 0.08, 0.84, r=0.05)
    zt = P + 0.92
    cyl("gesims", (*c, zt - 0.02), r + 0.09, 0.09, "marble", n=36, olw=OLW_S); cyl("gesims_g", (*c, zt + 0.07), r + 0.04, 0.05, "gold", n=36, olw=OLW_S)
    lathe("dach", (*c, zt + 0.11), [(r, 0), (0.24, 0.2)], "roof:ziegel", n=32, uv=("slope", zt + 0.11, zt + 0.31, 0.15, (*c, 0.4)))
    cyl("lichtsaeule", (*c, zt + 0.3), 0.12, 0.34, "glass_m", n=16, olw=OLW_S, shadow=False)
    door('x', c[0] + r - 0.01, c[1], P, 0.32, 0.52, wood="roof", frame="gold", band="gold")
    window('y', c[1] + r - 0.02, c[0], P + 0.5, 0.2, 0.36, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    iz = zt + 0.98
    with fx_layer("schwebelabor", "front", move=(0, -5), period=4.6, phase=0.0):
        lathe("schale", (*c, iz), [(0.0, -0.36), (0.12, -0.3), (0.34, -0.14), (0.52, 0.0), (0.54, 0.07)], "gold", n=32, fx=True)
        cyl("schale_o", (*c, iz + 0.06), 0.5, 0.03, "marble", n=32, olw=OLW_S, fx=True)
        for k in range(8):
            t = 2 * math.pi * (k + 0.5) / 8
            sphere(f"schalenstein{k}", (c[0] + 0.52 * math.cos(t), c[1] + 0.52 * math.sin(t), iz + 0.02), 0.045, "crystal", seg=10, olw=OLW_S)
        top = kolben("kolben", (*c, iz + 0.05), r=0.42, hals=0.22, metall="gold", korken=None, glow="#BFE6FF", dampf=False)
        with vorn(Vector((*c, iz + 0.42)) + CAMD * 0.85):    # Woelkchen im Elixier
            for k, (x, z_, q) in enumerate(((-0.1, -0.1, 0.075), (0.0, -0.06, 0.1), (0.11, -0.1, 0.08), (0.0, -0.13, 0.08))):
                platte(f"innenwolke{k}", circle(x, z_, q, 18), 0.01, "wing", olw=0, shadow=False)
        lathe("schirm", (*c, top + 0.0), [(0.36, 0), (0.3, 0.09), (0.0, 0.34)], "roof", n=24, fx=True); sphere("schirmknauf", (*c, top + 0.36), 0.055, "gold", seg=12, olw=OLW_S)
    for i, sg in enumerate((-1, 1)):               # Propeller an den Seiten
        p = Vector((*c, iz + 0.02)) + R_SCR * sg * 0.68
        with fx_layer(f"arm{i}", "front", move=(0, -5), period=4.6, phase=0.0):
            rod(f"arm{i}", Vector((*c, iz + 0.02)) + R_SCR * sg * 0.5, p, 0.03, "gold", n=8, olw=OLW_S)
            for k in range(3):
                t = 2 * math.pi * k / 3 + 0.5
                q = [(0, 0), (0.05 * math.cos(t + 1.2), 0.05 * math.sin(t + 1.2)), (0.2 * math.cos(t + 0.25), 0.2 * math.sin(t + 0.25)), (0.2 * math.cos(t - 0.15), 0.2 * math.sin(t - 0.15))]
                cam_prism(f"blatt{i}{k}", p + TO_CAM * 0.05, q[::-1], 0.02, "roof_l", olw=OLW_S)
            cam_prism(f"nabe{i}", p + TO_CAM * 0.08, circle(0, 0, 0.05, 14), 0.03, "gold", olw=OLW_S)
    PARTS.append(dict(at=Vector((*c, zt + 0.5)), w=0.4, h=0.5, n=5, period=2.4, kind="mote", color="#C8FAFF"))
    wolken((*c, 0), ((-0.72, zt + 0.46, 0.34, 5, 9.5, True), (0.74, zt + 0.32, 0.32, -5, 11.0, True), (0.6, iz + 1.05, 0.28, -6, 12.0, False)))
    ORBITS.append(dict(c=Vector((*c, iz + 0.5)), u=Vector((0.86, 0, 0)), v=Vector((0, 0.86, 0.2)), n=2, period=8.0, r=0.15, color="#FFFFFF", kind="bird"))
    s_ = kessel("kessel", (0.66, 0.62, P), r=0.17, h=0.3, m="roof", ring="gold")
    buecher("buch", (0.76, 0.12, P + 0.01), 3, 0.78); flaeschchen("ph0", (0.24, 0.74, P), 1.05, "saft"); flaeschchen("ph1", (0.06, 0.76, P), 0.9, "gold")
    garden(P, [(0.76, -0.74, 0.4, "white"), (-0.5, 0.78, 0.38, "white")])


def lab_7():
    """Sturm: Schieferlabor, zwei hohe Blitzspulen laden den Kolben auf, Gewitterwolke, Funken, Regen."""
    sturm_pal(); saft("#59D6FF", "#E2FBFF", (0.46, 0.62, 0.95))
    P = plinth(s=1.88, h=0.14, tiers=2, side="stone_d", curb="stone", shrink=0.18, steps=None, path=None)
    c = (-0.08, -0.08); a = 0.5
    zt = hall("labor", c[0] - a, c[0] + a, c[1] - a, c[1] + a, P, 1.0, "stone", trim="steel", base_h=0.16)
    dachplatte(c[0] - a, c[0] + a, c[1] - a, c[1] + a, zt, "pave")
    crenels_rect("zinne", c, 2 * a + 0.1, 2 * a + 0.1, zt, "stone", mer=0.18, gap=0.13, h=0.16, d=0.13)
    door('x', c[0] + a, c[1], P, 0.34, 0.54, wood="iron", frame="steel", band="steel", studs="glass_m")
    window('y', c[1] + a, c[0], P + 0.56, 0.24, 0.42, frame="steel", glass="glass_m", arch=True, cross=False, name="fy", vous="stone_d", key="glass_m")
    cyl("sockel", (*c, zt + 0.02), 0.38, 0.16, "steel", n=28, olw=OLW_S); cyl("sockel_o", (*c, zt + 0.17), 0.33, 0.08, "iron", n=28, olw=OLW_S)
    top = kolben("kolben", (*c, zt + 0.2), r=0.4, hals=0.2, metall="steel", korken=None, glow="#8DEBFF", dampf=False)
    stab = coil("stab", (*c, top - 0.02), 0.34, r=0.12, rings=2)
    with vorn(Vector((*c, zt + 0.56)) + CAMD * 0.8):          # Blitz im Kolben
        platte("blitz", [(0.03, 0.16), (-0.11, -0.03), (-0.02, -0.02), (-0.05, -0.19), (0.11, 0.03), (0.02, 0.02)], 0.015, "wing", olw=OLW_S * 0.6, shadow=False)
    ARCS.append(dict(at=Vector((*c, zt + 0.6)), r=0.5, color="#E2FBFF"))
    ecken = []
    for i, q in enumerate(((0.66, -0.74), (-0.74, 0.66))):
        cyl(f"spulensockel{i}", (*q, P - 0.1), 0.17, 0.5, wallmat("stone_d", TOWER_PAT), r2=0.13, n=16)
        ecken.append(coil(f"spule{i}", (*q, P + 0.38), 1.12, r=0.16, rings=4))
        rohrzug(f"kabel{i}", (Vector((*q, P + 0.34)), Vector((q[0] * 0.75, q[1] * 0.75, P + 0.34)), Vector((c[0] + (a if i == 0 else -a * 0.4), c[1] + (a if i else -a * 0.4), P + 0.34))), r=0.034, m="iron", flansch="steel")
    gewitter((*c, stab.z + 0.36), stab, ecken, s=0.42, breit=0.42, regen=(1.6, 2.2))
    s_ = kessel("kessel", (0.66, 0.64, P), r=0.17, h=0.3, m="steel", ring="iron")
    buecher("buch", (0.76, 0.16, P + 0.01), 2, 0.76, ("roof", "steel")); flaeschchen("ph0", (0.24, 0.74, P), 1.05, "saft")
    lantern("laterne", (0.8, -0.3, P), h=0.5, glass="glass_m")


def lab_8():
    """Sonne: Sandstein-Sternwarte, fluessiges Sonnenlicht im Kolben vor der Sonnenscheibe, Zwiebeltuermchen, Brennspiegel."""
    sonne_pal(); saft("#FFBE2E", "#FFF0B0", (0.92, 0.68, 0.50))
    P = plinth(s=1.88, h=0.14, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.18, steps=None, path=None)
    c = (-0.1, -0.1); a = 0.5
    zt = hall("labor", c[0] - a, c[0] + a, c[1] - a, c[1] + a, P, 1.16, "stone", trim="gold", base_h=0.16)
    dachplatte(c[0] - a, c[0] + a, c[1] - a, c[1] + a, zt, "pave")
    crenels_rect("brustwehr", c, 2 * a + 0.1, 2 * a + 0.1, zt, "stone", mer=0.13, gap=0.11, h=0.14, d=0.11)
    door('x', c[0] + a, c[1], P, 0.34, 0.54, wood="roof", frame="gold", band="gold", studs="gold_l")
    with vorn(fp('x', c[0] + a, c[1], P + 0.9, 0.03), 'x'):
        platte("wandsonne", star_pts(0.2, 0.14, 12, 90), 0.04, "sun", shadow=False); scheibe("wandsonne_k", (0, 0, 0), 0.12, 0.06, "gold_l", shadow=False)
    window('y', c[1] + a, c[0], P + 0.6, 0.21, 0.54, frame="gold", arch=True, cross=False, name="fy", vous="stone_d", key="gold")
    cyl("trommel", (*c, zt), 0.4, 0.24, "roof", n=28); cyl("kranz", (*c, zt + 0.22), 0.45, 0.08, "gold", n=28, olw=OLW_S)
    top = kolben("kolben", (*c, zt + 0.24), r=0.44, hals=0.24, metall="gold", korken="gold", glow="#FFE08A")
    m = Vector((*c, zt + 0.66))
    with vorn(m + CAMD * 0.85):
        platte("innensonne", [(x, z_ - 0.06) for x, z_ in star_pts(0.17, 0.1, 8, 90)], 0.012, "wing", olw=OLW_S * 0.6, shadow=False)
    sun_disc("sonne", m + Vector((0, 0, 0.16)) - TO_CAM * 0.7, 0.58, spin=7.0)
    for i, q in enumerate(((c[0] + a + 0.04, c[1] - a - 0.04), (c[0] - a - 0.04, c[1] + a + 0.04))):
        t2 = rd_tower(f"minarett{i}", q, 0.15, P, 1.42, "stone", roof=None, band="gold", n=18)
        cyl(f"minarett{i}_kranz", (*q, t2), 0.195, 0.06, "gold", n=16, olw=OLW_S); onion_k(f"minarett{i}_kuppel", (*q, t2 + 0.04), 0.185, 0.42, m="roof")
    PARTS.append(dict(at=m + Vector((0, 0, 0.2)), w=1.6, h=1.3, n=6, period=4.4, kind="star", color="#FFE38C"))
    with vorn((0.62, 0.62, P), dreh=-24):          # Brennspiegel
        cyl("spiegelfuss", (0, 0, 0), 0.13, 0.06, "gold", n=16, olw=OLW_S); cyl("spiegelstab", (0, 0, 0.05), 0.035, 0.2, "gold", n=10, olw=OLW_S)
        scheibe("spiegel", (0, 0.03, 0.42), 0.21, 0.05, "gold"); scheibe("spiegelglas", (0, 0.03, 0.42), 0.165, 0.065, "sun_l", olw=0, shadow=False)
        funkel((-0.05, -0.05, 0.48), 0.2, "#FFF6D0")
    buecher("buch", (0.76, 0.12, P + 0.01), 3, 0.78); flaeschchen("ph0", (0.24, 0.74, P), 1.05, "saft"); flaeschchen("ph1", (0.06, 0.76, P), 0.9, "rot")
    garden(P, [(0.76, -0.72, 0.4, "flower"), (-0.46, 0.78, 0.36, "flower")])


def lab_9():
    """Kosmos: Observatorium, im Kolben leuchtet eine Galaxie, Planetenring darum, Teleskop auf der Terrasse, Mondsichel."""
    kosmos_pal(); saft("#4634A6", "#C9B8FF", (0.60, 0.54, 0.88))
    P = plinth(s=1.88, h=0.14, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.18, steps=None, path=None)
    c = (-0.12, -0.12); r = 0.58
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("fuss", (*c, P), r + 0.07, 0.15, wallmat("stone_d", TOWER_PAT), n=36); cyl("rund", (*c, P), r, 1.18, wallmat("stone", TOWER_PAT), n=36)
    zt = P + 1.18
    cyl("band", (*c, P + 0.8), r + 0.025, 0.24, "dome", n=36, olw=OLW_S)
    dome_stars("bandstern", (*c, P + 0.92), r + 0.02, 0.01, tuple((az, 0, 0.075) for az in (-62, -36, -10, 16, 42, 68)))
    cyl("kranz", (*c, zt - 0.04), r + 0.09, 0.1, "gold", n=36, olw=OLW_S); cyl("terrasse", (*c, zt + 0.05), r + 0.02, 0.03, "pave", n=36, olw=OLW_S)
    for k in range(18):
        t = 2 * math.pi * k / 18
        cyl(f"gel{k}", (c[0] + (r + 0.03) * math.cos(t), c[1] + (r + 0.03) * math.sin(t), zt + 0.05), 0.02, 0.14, "gold", n=6, olw=OLW_S * 0.7)
    torus("handlauf", (*c, zt + 0.2), r + 0.03, 0.026, "gold", n=44, k=6, olw=OLW_S * 0.8)
    door('x', c[0] + r - 0.01, c[1], P, 0.34, 0.54, wood="dome", frame="gold", band="gold", studs="gold_l")
    window('y', c[1] + r - 0.02, c[0], P + 0.44, 0.22, 0.36, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    cyl("sockel", (*c, zt + 0.06), 0.3, 0.14, "gold", n=26, olw=OLW_S)
    kz = zt + 0.16; R = 0.44
    top = kolben("kolben", (*c, kz), r=R, hals=0.22, fuell=0.8, metall="gold", korken="dome", blasen=0, glow="#B9A6FF")
    m = Vector((*c, kz + R))
    with vorn(m + CAMD * (R + 0.4)):              # Galaxie im Elixier
        for arm in range(2):
            for k in range(8):
                t = math.pi * arm + 0.42 * k
                d = 0.045 + 0.026 * k
                platte(f"galaxie{arm}{k}", circle(d * math.cos(t), d * math.sin(t) * 0.7 - 0.05, 0.038 - 0.0032 * k, 10), 0.01, "saft_l" if k > 2 else "wing", olw=0, shadow=False)
        for k, (x, z_, q) in enumerate(((0.24, 0.12, 0.05), (-0.17, -0.27, 0.045), (0.2, -0.24, 0.05), (0.06, 0.2, 0.035))):
            platte(f"kolbenstern{k}", [(x + u, z_ + v) for u, v in star_pts(q, q * 0.36, 4, 90)], 0.012, "gold_l", olw=0, shadow=False)
    twinkle(m + CAMD * R + R_SCR * 0.2 + Vector((0, 0, 0.12)), 0.16, "#FFF6D0")
    tilt = (20, -14, 0)
    for part in ("back", "front"):
        with fx_layer(f"ring_{part}", part, move=(0, -2), period=4.6, phase=0.0):
            torus(f"ring_{part}", m, 0.64, 0.036, "gold", rot=tilt, olw=OLW_S, fx=True, shadow=False, part=part)
    rm = Euler([math.radians(x) for x in tilt]).to_matrix()
    for n_, rr, per, col, kind, q in ((1, 0.64, 6.5, "#5DA8FF", "ball", 0.11), (3, 0.78, 9.0, "#FFE9A6", "star", 0.1)):
        ORBITS.append(dict(c=m, u=rm @ Vector((rr, 0, 0)), v=rm @ Vector((0, rr, 0)), n=n_, period=per, r=q, color=col, kind=kind))
    with fx_layer("mond", "back", move=(0, -4), period=6.0, phase=0.5):
        crescent("mond", m - TO_CAM * 0.7 + R_SCR * 0.62 + Vector((0, 0, 0.72)), 0.3)
    PARTS.append(dict(at=m + Vector((0, 0, 0.4)), w=2.0, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF"))
    with vorn((0.6, 0.6, P)):                      # Dreibein des Teleskops
        for k in range(3):
            t = 2 * math.pi * k / 3 + 0.5
            rod(f"dreibein{k}", (0.2 * math.cos(t), 0.2 * math.sin(t), 0), (0, 0, 0.4), 0.026, "gold", n=8, olw=OLW_S)
    fernrohr("fernrohr", (0.6, 0.6, P + 0.5), rz=-10, pitch=36, s=0.62, m="dome")
    buecher("buch", (0.78, 0.06, P + 0.01), 3, 0.76, ("dome", "gold", "roof")); flaeschchen("ph0", (0.2, 0.76, P), 1.0, "planet")
    garden(P, [(0.76, -0.72, 0.4, "white"), (-0.5, 0.78, 0.36, "white")])


def lab_10():
    """Goettlich: Marmortempel des Wissens, Lichtkolben im Strahlenkranz mit Kristallkrone und Heiligenschein."""
    PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)
    saft("#FFD76A", "#FFF7D2", (0.92, 0.74, 0.60))
    P = plinth(s=1.88, h=0.15, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.18, steps=None, path=None)
    c = (-0.08, -0.08); r = 0.5
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("stufe", (*c, P), r + 0.16, 0.08, "marble", n=36, olw=OLW_S * 1.2); cyl("kern", (*c, P + 0.06), r - 0.06, 1.12, wallmat("marble", TOWER_PAT), n=36)
    saeulen("sl", [(c[0] + (r + 0.04) * math.cos(math.radians(45 + 22.5 + 45 * k)), c[1] + (r + 0.04) * math.sin(math.radians(45 + 22.5 + 45 * k))) for k in range(8)], P + 0.08, 1.06, r=0.052)
    zt = P + 1.14
    cyl("gebaelk", (*c, zt), r + 0.14, 0.1, "marble", n=36, olw=OLW_S * 1.2); cyl("gebaelk_g", (*c, zt + 0.09), r + 0.17, 0.05, "gold", n=36, olw=OLW_S)
    lathe("dach", (*c, zt + 0.14), [(r + 0.1, 0), (0.36, 0.22)], "roof:ziegel", n=32, uv=("slope", zt + 0.14, zt + 0.36, 0.15, (*c, 0.45)))
    cyl("schale", (*c, zt + 0.34), 0.37, 0.09, "gold", n=30, olw=OLW_S)
    for k in range(7):
        t = math.radians(45 + (k - 3) * 25)
        crystal(f"einlage{k}", (c[0] + 0.38 * math.cos(t), c[1] + 0.38 * math.sin(t), zt + 0.4), 0.05, 0.07, 0.13, shadow=False)
    door('x', c[0] + r - 0.07, c[1], P + 0.06, 0.34, 0.56, wood="roof", frame="gold", band="gold", studs="crystal")
    window('y', c[1] + r - 0.08, c[0], P + 0.62, 0.21, 0.54, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    top = kolben("kolben", (*c, zt + 0.38), r=0.42, hals=0.2, metall="gold", korken=None, glow="#FFF0B8")
    crystal_crown("krone", (*c, top - 0.04), k=0.62, main=0.7)
    m = Vector((*c, zt + 0.8))
    with vorn(m + CAMD * 0.85):
        platte("lichtstern", [(x, z_ - 0.05) for x, z_ in star_pts(0.2, 0.06, 4, 90)], 0.012, "wing", olw=OLW_S * 0.6, shadow=False)
    twinkle(m + CAMD * 0.42, 0.24, "#FFFFFF")
    halo((*c, top + 0.62), 0.36, r=0.036)
    strahlenkranz((*c, m.z - 0.04), 0.45)
    PARTS.append(dict(at=Vector((*c, zt + 0.7)), w=2.0, h=2.0, n=4, period=5.0, kind="mote", color="#FFF3C4"))
    PARTS.append(dict(at=Vector((*c, top + 0.3)), w=1.1, h=1.2, n=5, period=3.6, kind="star", color="#E8FCFF"))
    for i, q in enumerate(((0.74, -0.74), (-0.74, 0.74))):
        cyl(f"pf{i}_fuss", (*q, P - 0.1), 0.14, 0.18, "gold", n=16, olw=OLW_S); cyl(f"pf{i}", (*q, P + 0.06), 0.095, 0.8, "marble", n=16)
        cyl(f"pf{i}_kopf", (*q, P + 0.84), 0.135, 0.07, "gold", n=16, olw=OLW_S); crystal(f"pf{i}_k", (*q, P + 1.04), 0.09, 0.12, 0.3, shadow=False)
        GLOWS.append(dict(at=Vector((*q, P + 1.1)) + TO_CAM * 0.1, r=0.24, color="#BFF4FF"))
    s_ = kessel("kessel", (0.64, 0.62, P), r=0.17, h=0.3, m="gold", ring="roof")
    buecher("buch", (0.76, 0.12, P + 0.01), 3, 0.78, ("roof", "gold", "crystal")); flaeschchen("ph0", (0.24, 0.74, P), 1.05, "crystal"); flaeschchen("ph1", (0.06, 0.76, P), 0.9, "saft")


BUILD = {"research_lab": dict(slug="research-lab", half=1.0, h=lambda L: 3.1 + 0.28 * (L - 1),   # Rathaus 4,0 .. 7,8 / Wachturm 4,05 .. 6,6
                              fn={1: lab_1, 2: lab_2, 3: lab_3, 4: lab_4, 5: lab_5, 6: lab_6, 7: lab_7, 8: lab_8, 9: lab_9, 10: lab_10})}

if __name__ == "__main__":
    bauen(BUILD)
