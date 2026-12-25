"""Menschen-Heldenhalle im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python heldenhalle_anime.py -- hero_hall <stufen> <out_dir> [res] [tag] [nur_ebene]

Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
Erkennungszeichen auf jeder Stufe: die grosse Heldenstatue mit Schwert, Schild und wehendem Umhang (3 x 3 Kacheln).
Stufe 1-6 und 9 steht sie vor der Halle, auf 7, 8 und 10 kroent sie das Dach.
"""
import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from militaer_teile import *


def rundbau(name, c, r, P, h, wall, sockel="stone_d", kranz="gold"):
    """Runder Bau mit Sockel und Kranzgesims; gibt die Oberkante zurueck."""
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl(name + "_fuss", (*c, P), r + 0.08, 0.17, wallmat(sockel, TOWER_PAT), n=40)
    cyl(name, (*c, P), r, h, wallmat(wall, TOWER_PAT), n=40)
    cyl(name + "_kranz", (*c, P + h - 0.06), r + 0.1, 0.11, kranz, n=40, olw=OLW_S)
    return P + h


def held_1():
    """Holz: Methalle mit gekreuzten Giebelbrettern und Rundschilden, geschnitzter Holzheld, Feuerschalen."""
    P = plinth(s=2.7, h=0.14, steps=None, path=None)
    x0, x1, y0, y1 = -1.18, -0.04, -1.14, 0.9
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 0.84, "wood:planken")
    for k, y in enumerate((y0, -0.63, -0.12, 0.39, y1)):
        box(f"pfosten{k}", (x1, y, (P + zt) / 2), (0.12, 0.13, zt - P), "wood_d", bev=0.02, olw=OLW_S)
    box("pfosten_l", (x0, y1, (P + zt) / 2), (0.13, 0.13, zt - P), "wood_d", bev=0.02, olw=OLW_S)
    H = 1.04
    yb = gable_roof("dach", (cx, cy, zt), x1 - x0, y1 - y0, H, "roof", axis='y', rows=4, gable="plaster", verge="wood_d", cap="wood_d")
    beam('y', yb - 0.2, (x0 + 0.05, zt + 0.05), (x1 - 0.05, zt + 0.05), 0.09, "wood_d", d=0.06)
    for sg in (-1, 1):                             # gekreuzte Giebelbretter
        a, b = fp('y', yb + 0.05 + 0.04 * sg, cx + sg * 0.1, zt + H - 0.1), fp('y', yb + 0.05 + 0.04 * sg, cx - sg * 0.24, zt + H + 0.3)
        rod(f"kreuz{sg}", a, b, 0.052, "wood_d", n=6, olw=OLW_S); sphere(f"kreuzknauf{sg}", b, 0.06, "gold", seg=12, olw=OLW_S)
    with vorn(fp('y', yb, cx, zt + 0.36, 0.03), 'y'):
        schild("giebelschild", 0.42)
    door('y', y1, cx, P, 0.46, 0.66, wood="wood", frame="wood_d", studs="gold")
    for k, (y, f, st) in enumerate(((-0.885, "flag", "white"), (-0.375, "white", "flag"), (0.135, "flag", "gold_l"), (0.645, "white", "flag"))):
        with vorn(fp('x', x1, y, P + 0.46, 0.03), 'x'):
            rundschild(f"wandschild{k}", 0.19, feld=f, streifen=st)
    q = (0.72, 0.16)
    top = podest("podest", (*q, P), r=0.4, h=0.32, m="stone", rand="wood_d")
    held("held", (*q, top), s=1.0, koerper="wood", metall="wood", stoff="wood_d", zier="gold", klinge_m="steel", kopf="busch")
    for i, f in enumerate(((0.16, 1.14), (-1.12, 1.16))):
        cyl(f"feuerstein{i}", (*f, P), 0.13, 0.2, "stone_d", n=10, smooth=False, olw=OLW_S); fire(f"feuer{i}", (*f, P + 0.18), 0.74)
    barrel("fass0", (0.98, -1.06, P), r=0.15, h=0.33); barrel("fass1", (0.66, -1.12, P), r=0.13, h=0.28)
    flag("fahne", (0.24, -1.16, P), 1.75, L=0.5, H=0.3)
    garden(P, [(1.1, 0.96, 0.46, "flower"), (0.62, 1.12, 0.4, "white")])


def held_2():
    """Stein: Steintempel mit Saeulenvorhalle, Uhr im Giebel und Kamin, gemeisselter Steinheld."""
    P = plinth(s=2.7, h=0.17, steps=None, path=None)
    x0, x1, y0, y1 = -1.18, -0.02, -1.16, 0.5
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 0.98, "stone")
    quoins(x1, y0, P, zt); quoins(x1, y1, P, zt)
    box("vorstufe", (cx, 0.78, P + 0.04), (1.3, 0.62, 0.08), "stone_d", bev=0.02, olw=OLW_S)
    saeulen("sl", [(cx + d, 0.94) for d in (-0.52, -0.27, 0.27, 0.52)], P + 0.07, 0.91, r=0.065, m="stone", kopf="stone_d")
    box("gebaelk", (cx, (y0 + 1.04) / 2, zt + 0.05), (x1 - x0 + 0.08, 1.04 - y0 + 0.04, 0.12), "stone_d", bev=0.02, olw=OLW_S * 1.2)
    yb = gable_roof("dach", (cx, (y0 + 1.04) / 2, zt + 0.11), x1 - x0, 1.04 - y0, 0.72, "roof", axis='y', over=0.12, rows=3, gable="plaster", verge="wood_d", cap="roof_l")
    small_clock("uhr", 'y', yb, cx, zt + 0.36, 0.2)
    sphere("firstkugel", (cx, yb - 0.02, zt + 0.92), 0.075, "gold", seg=14, olw=OLW_S)
    door('y', y1, cx, P, 0.44, 0.7, wood="wood_d", frame="stone_d", vous="stone_d", key="gold")
    for k, y in enumerate((-0.78, -0.1)):
        window('x', x1, y, P + 0.58, 0.26, 0.42, arch=True, name=f"fx{k}", vous="stone_d", key="gold")
    banner_wall('x', x1, -0.44, zt - 0.1, w=0.28, h=0.5, name="ban0")
    k = (-0.86, -0.72)
    box("kamin", (*k, zt + 0.5), (0.28, 0.28, 1.0), wallmat("stone_d"), bev=0.03); box("kamin_top", (*k, zt + 1.02), (0.37, 0.37, 0.09), "stone", bev=0.02); SMOKE.append(Vector((*k, zt + 1.12)))
    q = (0.72, 0.28)
    top = podest("podest", (*q, P), r=0.42, h=0.38, m="stone", rand="stone_d")
    held("held", (*q, top), s=1.0, koerper="stone", metall="stone", stoff="stone_d", zier="gold", klinge_m="steel", kopf="busch")
    lantern("laterne0", (1.14, -0.54, P), h=0.66); lantern("laterne1", (0.36, 1.18, P), h=0.66)
    garden(P, [(0.62, -1.02, 0.5, "flower"), (1.12, 1.1, 0.5, "white"), (1.06, -1.1, 0.42, "white")])


def held_3():
    """Metall: Tonnenhalle mit Stahlrippen und rundem Panzerfenster, Stahlritter stuetzt sich auf sein Schwert, Feuersaeulen."""
    P = plinth(s=2.7, h=0.18, steps=None, path=None)
    x0, x1, y0, y1 = -1.16, -0.02, -1.12, 0.84
    cx = (x0 + x1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 0.78, "stone", trim="steel")
    yb = barrel_roof("tonne", x0, x1, y0, y1, zt, 0.86, "roof", over=0.12, end="iron", hoop="steel", hoops=4, rim="steel", hr=0.062)
    z = zt + 0.36
    fprism("rund_ring", 'y', yb, circle(cx, z, 0.3, 32), 0.06, "steel", olw=OLW_S); fprism("rund_glas", 'y', yb, circle(cx, z, 0.23, 32), 0.07, "glass", olw=0, shadow=False)
    platte_pts = star_pts(0.23, 0.08, 4, 90)
    fprism("rund_stern", 'y', yb, [(cx + a, z + b) for a, b in platte_pts], 0.09, "iron", olw=OLW_S * 0.6, shadow=False)
    for k in range(9):
        a = math.pi * k / 8
        sphere(f"niet{k}", fp('y', yb, cx + 0.58 * math.cos(a), zt + 0.08 + 0.62 * math.sin(a), 0.03), 0.034, "steel", seg=8, olw=OLW_S * 0.6, shadow=False)
    door('y', y1, cx, P, 0.48, 0.66, wood="iron", frame="steel", band="steel", studs="gold")
    for k, y in enumerate((y0 + 0.02, -0.46, 0.18, y1 - 0.02)):   # Strebepfeiler mit Spitzen
        box(f"strebe{k}", (x1 + 0.08, y, P + 0.4), (0.18, 0.16, 0.8), "stone_d", bev=0.02, olw=OLW_S); box(f"strebe_k{k}", (x1 + 0.08, y, P + 0.8), (0.23, 0.21, 0.07), "steel", olw=OLW_S)
        lathe(f"strebe_s{k}", (x1 + 0.08, y, P + 0.83), [(0.09, 0), (0.04, 0.08), (0, 0.26)], "stahl", n=10, olw=OLW_S)
    for k, y in enumerate((-0.8, -0.14, 0.5)):
        window('x', x1, y, P + 0.44, 0.24, 0.32, frame="steel", name=f"fx{k}")
    q = (0.74, 0.2)
    top = podest("podest", (*q, P), r=0.44, h=0.42, m="iron", rand="steel")
    held("held", (*q, top), s=1.12, koerper="steel", metall="steel", stoff="iron", zier="gold", klinge_m="steel", kopf="spitz", pose="boden", dreh=-8)
    for i, f in enumerate(((1.1, -0.76), (0.3, 1.14))):
        cyl(f"feuersaeule{i}", (*f, P), 0.13, 0.42, "iron", r2=0.1, n=12, olw=OLW_S); cyl(f"feuersaeule_k{i}", (*f, P + 0.4), 0.15, 0.06, "steel", n=12, olw=OLW_S); fire(f"feuer{i}", (*f, P + 0.45), 0.82)
    spitzhelm("spitz0", (1.2, 1.2, P), 0.3, r=0.09, post="iron"); spitzhelm("spitz1", (1.2, -1.2, P), 0.3, r=0.09, post="iron"); spitzhelm("spitz2", (-1.2, 1.2, P), 0.3, r=0.09, post="iron")
    flag("fahne", (0.62, -1.14, P), 1.7, L=0.5, H=0.3, pole="steel")


def held_4():
    """Magie: achteckige Ruhmeshalle, schwebender Dachkristall, Held mit Kristallschwert auf leuchtendem Runenkreis."""
    P = plinth(s=2.72, h=0.14, tiers=2, shrink=0.24, steps=None, path=None)
    c = (-0.4, -0.4); r = 0.78; a0 = math.pi / 8
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    lathe("okt_fuss", (*c, P), [(r + 0.08, 0), (r + 0.08, 0.16)], "stone_d", n=8, a0=a0, smooth=False)
    lathe("okt", (*c, P), [(r, 0), (r * 0.95, 1.1)], wallmat("stone"), n=8, a0=a0, smooth=False, uv=("planar", P))
    zt = P + 1.1
    lathe("okt_kranz", (*c, zt - 0.05), [(r + 0.02, 0), (r + 0.02, 0.1)], "gold", n=8, a0=a0, smooth=False, olw=OLW_S)
    cone_roof("dach", (*c, zt + 0.03), r + 0.16, 0.74, "roof", rows=3, n=8, a0=a0)
    cyl("fassung", (*c, zt + 0.68), 0.15, 0.1, "gold", n=16, olw=OLW_S)
    with fx_layer("dachkristall", "front", move=(0, -5), period=3.4, phase=0.0):
        crystal("dachkristall", (*c, zt + 1.18), 0.19, 0.24, 0.36, shadow=False)
    GLOWS.append(dict(at=Vector((*c, zt + 1.2)) + TO_CAM * 0.2, r=0.42, color="#8DEBFF")); twinkle((*c, zt + 1.4), 0.18, "#E8FCFF")
    f = r * math.cos(math.pi / 8) * 0.98
    door('x', c[0] + f, c[1], P, 0.42, 0.66, wood="roof", frame="stone_d", band="gold", vous="stone", key="crystal")
    window('y', c[1] + f, c[0], P + 0.62, 0.3, 0.56, frame="stone_d", glass="glass_m", arch=True, cross=False, name="fy", vous="stone", key="crystal")
    q = (0.62, 0.62)
    cyl("kreis_o", (*q, P + 0.02), 0.66, 0.035, "stone", n=40, olw=OLW_S); torus("kreis", (*q, P + 0.06), 0.57, 0.026, "glass_m", n=44, k=6, olw=OLW_S * 0.6, shadow=False)
    for k in range(8):
        a = 2 * math.pi * k / 8
        box(f"rune{k}", (q[0] + 0.57 * math.cos(a), q[1] + 0.57 * math.sin(a), P + 0.07), (0.13, 0.05, 0.03), "glass_m", rz=math.degrees(a), olw=0, shadow=False)
    top = podest("podest", (*q, P + 0.03), r=0.38, h=0.34, m="stone", rand="gold")
    held("held", (*q, top), s=1.02, koerper="stone", metall="stone", stoff="roof", zier="gold", klinge_m="crystal", kopf="kristall")
    PARTS.append(dict(at=Vector((*q, P + 0.4)), w=1.1, h=0.9, n=7, period=2.6, kind="mote", color="#8DEBFF"))
    ORBITS.append(dict(c=Vector((*q, top + 0.56)), u=Vector((0.66, 0, 0.1)), v=Vector((0, 0.66, -0.1)), n=3, period=6.0, r=0.12, color="#C8FAFF", kind="star"))
    schweb_kristalle([(Vector((1.06, -1.06, P + 0.72)), 1.25), (Vector((-1.06, 1.06, P + 0.66)), 1.15)])
    for i, k in enumerate(((1.06, -1.06), (-1.06, 1.06))):
        cyl(f"ks{i}", (*k, P), 0.16, 0.24, "stone_d", r2=0.12, n=8, smooth=False, olw=OLW_S); cyl(f"kr{i}", (*k, P + 0.23), 0.14, 0.06, "gold", n=14, olw=OLW_S)
    garden(P, [(1.06, -0.36, 0.44, "white"), (-0.36, 1.06, 0.44, "white")])


def held_5():
    """Legendaer: weisse Koenigshalle mit Goldpfeilern, Walmdach und Krone, goldener Koenigsheld."""
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", shrink=0.24, steps=None, path=None)
    x0, x1, y0, y1 = -1.12, 0.16, -1.12, 0.16
    cx = cy = (x0 + x1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 1.26, "stone", trim="gold")
    for px, py in ((x1, y1), (x1, y0), (x0, y1)):
        box("pfeiler", (px, py, P + 0.72), (0.2, 0.2, 1.44), "stone", bev=0.02, olw=OLW_S); box("pfeiler_g", (px, py, P + 1.44), (0.26, 0.26, 0.08), "gold", olw=OLW_S)
        if (px, py) != (x1, y1):                   # vorn keine Spitze: sie staende genau hinter der Heldenkrone
            lathe("pfeiler_s", (px, py, P + 1.47), [(0.13, 0), (0.05, 0.1), (0, 0.36)], "gold", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S)
    hip_roof("dach", (cx, cy, zt), x1 - x0, y1 - y0, 0.62, "roof", ridge=0.3, over=0.04, rows=2)
    cyl("trommel", (cx, cy, zt + 0.3), 0.42, 0.2, "stone", n=28)
    crown("krone", (cx, cy, zt + 0.48), 0.44)
    door('x', x1, cy, P, 0.46, 0.74, wood="roof", frame="gold", band="gold", studs="gold_l")
    window('y', y1, cx, P + 0.62, 0.34, 0.66, frame="gold", arch=True, cross=True, name="fy")
    banner_wall('x', x1, cy - 0.42, zt - 0.13, w=0.24, h=0.62, name="banx")   # die inneren Plaetze verdeckt der Held
    banner_wall('y', y1, cx - 0.42, zt - 0.13, w=0.24, h=0.62, name="bany")
    q = (0.7, 0.7)
    top = podest("podest", (*q, P), r=0.44, h=0.42, m="stone", rand="roof")
    held("held", (*q, top), s=1.06, koerper="gold", metall="gold", stoff="flag", zier="gold_l", klinge_m="steel", kopf="krone")
    PARTS.append(dict(at=Vector((*q, top + 0.8)), w=1.2, h=1.4, n=5, period=4.2, kind="star", color="#FFE08A"))
    for i, k in enumerate(((1.1, -0.7), (-0.7, 1.1))):
        cyl(f"feuersaeule{i}", (*k, P), 0.12, 0.34, "stone", n=16, olw=OLW_S); cyl(f"feuersaeule_k{i}", (*k, P + 0.32), 0.15, 0.06, "gold", n=16, olw=OLW_S); fire(f"feuer{i}", (*k, P + 0.37), 0.74, bowl="gold")
    garden(P, [(1.08, -1.1, 0.44, "white"), (-1.1, 1.08, 0.44, "white")])


def held_6():
    """Himmel: Marmorrotunde mit Himmelskuppel, der Held mit Strahlendiadem steht auf Wolken, zwei kleine schwebende Saeuleninseln."""
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.24, steps=None, path=None)
    c = (-0.36, -0.36); r = 0.66
    zt = rundbau("rotunde", c, r, P, 1.12, "marble")
    saeulen("sl", [(c[0] + (r + 0.14) * math.cos(math.radians(45 + 18 + 36 * k)), c[1] + (r + 0.14) * math.sin(math.radians(45 + 18 + 36 * k))) for k in range(10)], P + 0.02, 1.08, r=0.055, m="marble")
    cyl("gebaelk", (*c, zt), r + 0.24, 0.1, "marble", n=44, olw=OLW_S * 1.2); cyl("gebaelk_g", (*c, zt + 0.09), r + 0.2, 0.05, "gold", n=44, olw=OLW_S)
    cyl("tambour", (*c, zt + 0.12), r - 0.02, 0.2, "marble", n=40)
    for k in range(7):
        a = math.radians(45 + (k - 3) * 28)
        sphere(f"tambour_l{k}", (c[0] + (r - 0.02) * math.cos(a), c[1] + (r - 0.02) * math.sin(a), zt + 0.22), 0.062, "glass_m", seg=12, olw=OLW_S, shadow=False)
    dome("kuppel", (*c, zt + 0.31), r + 0.02, 0.6, "roof", ribs=8, rib="gold", rr=0.026)
    cyl("laterne_f", (*c, zt + 0.86), 0.16, 0.09, "gold", n=18, olw=OLW_S); sphere("laterne_k", (*c, zt + 1.04), 0.13, "glass_m", seg=16, olw=OLW_S, shadow=False)
    GLOWS.append(dict(at=Vector((*c, zt + 1.04)) + TO_CAM * 0.2, r=0.4, color="#8DEBFF"))
    door('x', c[0] + r - 0.01, c[1], P, 0.4, 0.7, wood="roof", frame="gold", band="gold"); window('y', c[1] + r - 0.02, c[0], P + 0.6, 0.26, 0.52, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    q = (0.68, 0.68)
    top = podest("podest", (*q, P), r=0.42, h=0.46, m="marble", rand="gold", tafel=False)
    held("held", (*q, top), s=1.04, koerper="marble", metall="marble", stoff="roof", zier="gold", klinge_m="steel", kopf="strahlen")
    for i, sg in enumerate((-1, 1)):               # schwebende Saeuleninseln
        p = Vector((*c, zt + (0.72 if i else 0.9))) + R_SCR * sg * 1.12 + TO_CAM * 0.2
        with fx_layer(f"insel{i}", "front", move=(0, -5 if i else 5), period=4.2 + 0.7 * i, phase=0.3 * i):
            island(f"insel{i}", p, r=0.23, depth=0.34)
            cyl(f"inselsaeule{i}_b", p + Vector((0, 0, 0.05)), 0.085, 0.05, "gold", n=14, olw=OLW_S); cyl(f"inselsaeule{i}", p + Vector((0, 0, 0.09)), 0.055, 0.28, "marble", n=14, olw=OLW_S)
            cyl(f"inselsaeule{i}_k", p + Vector((0, 0, 0.36)), 0.085, 0.05, "gold", n=14, olw=OLW_S); crystal(f"inselkristall{i}", p + Vector((0, 0, 0.5)), 0.065, 0.07, 0.13, shadow=False)
    wolken((*q, 0), ((-0.5, P + 0.12, 0.34, 4, 8.5, True), (0.5, P + 0.08, 0.34, -4, 9.5, True), (0.0, P - 0.02, 0.32, 3, 10.5, True)))
    with fx_layer("wolke_h", "back", move=(-7, 0), period=12.0, phase=0.4):
        cloud("wolke_h", Vector((*c, zt + 1.24)) + R_SCR * 0.62 - TO_CAM * 0.8, 0.34, seed=9)
    ORBITS.append(dict(c=Vector((*c, zt + 0.95)), u=Vector((1.2, 0, 0)), v=Vector((0, 1.2, 0.2)), n=2, period=9.0, r=0.17, color="#FFFFFF", kind="bird"))
    garden(P, [(1.08, -0.98, 0.46, "white"), (-0.98, 1.08, 0.46, "white")])


def held_7():
    """Sturm: Schieferfestung, der Stahlheld auf dem Dach faengt mit erhobenem Schwert die Blitze, zwei Spulen, Regen."""
    sturm_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, side="stone_d", curb="stone", shrink=0.24, steps=None, path=None)
    c = (-0.12, -0.12); a = 0.74
    x0, x1, y0, y1 = c[0] - a, c[0] + a, c[1] - a, c[1] + a
    zt = hall("feste", x0, x1, y0, y1, P, 1.04, "stone", trim="steel"); dachplatte(x0, x1, y0, y1, zt, "pave")
    crenels_rect("zinne", c, 2 * a + 0.12, 2 * a + 0.12, zt, "stone", mer=0.22, gap=0.17, h=0.2, d=0.16)
    z2 = hall("oben", c[0] - 0.46, c[0] + 0.46, c[1] - 0.46, c[1] + 0.46, zt, 0.42, "stone_d", base=None, trim="steel")
    for k, d in enumerate((-0.2, 0.2)):
        box(f"licht_x{k}", fp('x', c[0] + 0.46, c[1] + d, zt + 0.2, 0.015), fs('x', 0.13, 0.2, 0.03), "glass_m", olw=OLW_S, shadow=False)
        box(f"licht_y{k}", fp('y', c[1] + 0.46, c[0] + d, zt + 0.2, 0.015), fs('y', 0.13, 0.2, 0.03), "glass_m", olw=OLW_S, shadow=False)
    top = podest("podest", (*c, z2), r=0.4, h=0.26, m="steel", rand="iron", tafel=False)
    stab = held("held", (*c, top), s=1.0, koerper="steel", metall="steel", stoff="roof", zier="gold", klinge_m="steel", kopf="spitz")
    ARCS.append(dict(at=Vector(stab) - Vector((0, 0, 0.3)), r=0.42, color="#C9F6FF")); GLOWS.append(dict(at=Vector(stab), r=0.4, color="#8DEBFF"))
    door('x', x1, c[1], P, 0.48, 0.72, wood="iron", frame="steel", band="steel", studs="glass_m", vous="stone_d")
    for k, d in enumerate((-0.44, 0.44)):
        window('y', y1, c[0] + d, P + 0.6, 0.24, 0.5, frame="steel", glass="glass_m", arch=True, cross=False, name=f"fy{k}", vous="stone_d", key="glass_m")
    banner_wall('y', y1, c[0], zt - 0.12, w=0.28, h=0.6, trim="steel", name="bany")
    for i, d in enumerate((-0.5, 0.5)):
        with vorn(fp('x', x1, c[1] + d, P + 0.62, 0.02), 'x'):
            schild(f"wandschild{i}", 0.34, rand="steel", motiv="glass_m")
    ecken = []
    for i, q in enumerate(((1.02, -1.02), (-1.02, 1.02))):
        cyl(f"spulensockel{i}", (*q, P), 0.21, 0.5, wallmat("stone_d", TOWER_PAT), r2=0.16, n=18); ecken.append(coil(f"spule{i}", (*q, P + 0.48), 0.94, r=0.18, rings=3))
    gewitter((*c, stab.z + 0.34), stab, ecken, s=0.5, breit=0.52, regen=(2.2, 2.8))
    lantern("laterne0", (1.12, -0.5, P), h=0.62, glass="glass_m"); lantern("laterne1", (-0.5, 1.12, P), h=0.62, glass="glass_m")
    with vorn((0.92, 0.92, P)):
        scheibe("ehrenstein", (0, 0.02, 0.2), 0.24, 0.12, "stone_d"); platte("ehrenstern", [(u, v + 0.2) for u, v in star_pts(0.15, 0.06, 4, 90)], 0.03, "glass_m", y=-0.1, shadow=False)


def held_8():
    """Sonne: Sandsteinpalast mit Zwiebelminaretten, der Sonnenheld steht auf dem Dach vor der drehenden Sonnenscheibe."""
    sonne_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.24, steps=None, path=None)
    c = (-0.12, -0.12); a = 0.72
    x0, x1, y0, y1 = c[0] - a, c[0] + a, c[1] - a, c[1] + a
    zt = hall("palast", x0, x1, y0, y1, P, 1.16, "stone", trim="gold"); dachplatte(x0, x1, y0, y1, zt, "pave")
    crenels_rect("brustwehr", c, 2 * a + 0.12, 2 * a + 0.12, zt, "stone", mer=0.15, gap=0.13, h=0.17, d=0.13)
    cyl("trommel", (*c, zt), 0.54, 0.3, "roof", n=32); cyl("kranz", (*c, zt + 0.28), 0.6, 0.09, "gold", n=32, olw=OLW_S)
    for k in range(9):
        t = math.radians(45 + (k - 4) * 21)
        rod(f"lisene{k}", (c[0] + 0.545 * math.cos(t), c[1] + 0.545 * math.sin(t), zt), (c[0] + 0.545 * math.cos(t), c[1] + 0.545 * math.sin(t), zt + 0.28), 0.028, "gold", n=8, olw=OLW_S, shadow=False)
    top = podest("podest", (*c, zt + 0.36), r=0.38, h=0.24, m="stone", rand="gold", tafel=False)
    sun_disc("sonne", Vector((*c, top + 0.82)) - TO_CAM * 0.8, 0.66, spin=7.0)
    held("held", (*c, top), s=1.02, koerper="stone", metall="gold", stoff="flag", zier="gold_l", klinge_m="gold_l", kopf="busch")
    for i, q in enumerate(((x1 + 0.04, y0 - 0.04), (x0 - 0.04, y1 + 0.04))):
        t2 = rd_tower(f"minarett{i}", q, 0.2, P, 1.6, "stone", roof=None, band="gold", n=20)
        cyl(f"minarett{i}_kranz", (*q, t2), 0.255, 0.07, "gold", n=18, olw=OLW_S); onion_k(f"minarett{i}_kuppel", (*q, t2 + 0.05), 0.25, 0.54, m="roof")
    door('x', x1, c[1], P, 0.48, 0.74, wood="roof", frame="gold", band="gold", studs="gold_l", vous="stone_d", key="gold")
    for k, d in enumerate((-0.42, 0.42)):
        window('y', y1, c[0] + d, P + 0.62, 0.24, 0.5, frame="gold", arch=True, cross=False, name=f"fy{k}", vous="stone_d", key="gold")
    banner_wall('y', y1, c[0], zt - 0.12, w=0.28, h=0.62, name="bany")
    for i, k in enumerate(((1.1, -0.46), (-0.46, 1.1))):
        cyl(f"feuersaeule{i}", (*k, P), 0.12, 0.3, "stone", n=16, olw=OLW_S); cyl(f"feuersaeule_k{i}", (*k, P + 0.28), 0.15, 0.06, "gold", n=16, olw=OLW_S); fire(f"feuer{i}", (*k, P + 0.33), 0.74, bowl="gold")
    PARTS.append(dict(at=Vector((*c, top + 0.8)), w=2.0, h=1.5, n=6, period=4.4, kind="star", color="#FFE38C"))
    garden(P, [(1.02, 1.02, 0.5, "flower")])


def held_9():
    """Kosmos: Sternenkuppel mit Goldkranz, der Sternenheld traegt einen Ringplaneten, Mondsichel, Sternschnuppen."""
    kosmos_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.24, steps=None, path=None)
    c = (-0.36, -0.36); r = 0.8
    zt = rundbau("sternhalle", c, r, P, 1.16, "stone")
    cyl("sternband", (*c, P + 0.86), r + 0.025, 0.24, "dome", n=44, olw=OLW_S)
    dome_stars("bandstern", (*c, P + 0.98), r + 0.02, 0.01, tuple((az, 0, 0.085) for az in (-66, -44, -22, 0, 22, 44, 66)))
    dome("kuppel", (*c, zt + 0.05), r - 0.02, 0.78, "dome", n=40)
    torus("kuppelring", (*c, zt + 0.08), r - 0.01, 0.05, "gold", n=48, k=8, olw=OLW_S)
    dome_stars("stern", (*c, zt + 0.05), r - 0.02, 0.78, ((-46, 26, 0.12), (-16, 48, 0.16), (12, 22, 0.13), (38, 42, 0.12), (62, 22, 0.1), (-70, 48, 0.1)))
    cyl("spitze_f", (*c, zt + 0.79), 0.15, 0.09, "gold", n=18, olw=OLW_S)
    cam_prism("kuppelstern", (*c, zt + 1.1), star_pts(0.26, 0.1, 4, 90), 0.05, "gold", olw=OLW_S, shadow=False); twinkle((*c, zt + 1.1), 0.24, "#FFF6D0")
    door('x', c[0] + r - 0.01, c[1], P, 0.44, 0.7, wood="dome", frame="gold", band="gold", studs="gold_l")
    window('y', c[1] + r - 0.02, c[0], P + 0.48, 0.28, 0.46, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    q = (0.72, 0.72)
    top = podest("podest", (*q, P), r=0.42, h=0.4, m="stone", rand="gold")
    hand = held("held", (*q, top), s=1.08, koerper="stone", metall="gold", stoff="dome", zier="gold_l", kopf="busch", busch="dome", schild_f="dome", umhang="dome", pose="reich", waffe=False)
    m = Vector(hand) + Vector((0, 0, 0.26))
    with fx_layer("planet", "front", move=(0, -4), period=3.8, phase=0.0):
        sphere("planet", m, 0.22, "planet", seg=26, olw=OLW_S * 1.2)
        torus("planetring", m, 0.35, 0.034, "gold", rot=(22, -16, 0), n=44, olw=OLW_S)
    GLOWS.append(dict(at=m + TO_CAM * 0.2, r=0.5, color="#B9A6FF")); twinkle(m + CAMD * 0.24 + R_SCR * -0.08 + Vector((0, 0, 0.1)), 0.16)
    ORBITS.append(dict(c=m, u=Vector((0.46, 0, 0.1)), v=Vector((0, 0.46, -0.1)), n=2, period=5.0, r=0.1, color="#FFE9A6", kind="star"))
    with fx_layer("mond", "back", move=(0, -4), period=6.0, phase=0.5):
        crescent("mond", Vector((*c, zt + 1.16)) + R_SCR * 0.86 - TO_CAM * 0.8, 0.34)
    PARTS.append(dict(at=Vector((*c, zt + 1.0)), w=2.4, h=1.2, n=1, period=7.0, kind="meteor", color="#EAF6FF"))
    for i, k in enumerate(((1.04, -0.92), (-0.92, 1.04))):
        cyl(f"pf{i}_f", (*k, P), 0.14, 0.08, "gold", n=16, olw=OLW_S); cyl(f"pf{i}", (*k, P + 0.06), 0.09, 0.56, "stone", n=16); cyl(f"pf{i}_k", (*k, P + 0.6), 0.13, 0.07, "gold", n=16, olw=OLW_S)
        cam_prism(f"pf{i}_stern", Vector((*k, P + 0.86)), star_pts(0.19, 0.075, 4, 90), 0.05, "gold_l", olw=OLW_S, shadow=False); twinkle((*k, P + 0.86), 0.18, "#FFF6D0")
    garden(P, [(1.06, -0.3, 0.44, "white"), (-0.3, 1.06, 0.44, "white")])


def held_10():
    """Goettlich: Marmor-Rundtempel, darauf der Lichtheld im Strahlenkranz mit Kristallschwert, Kristallkrone und Heiligenschein."""
    PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)
    P = plinth(s=2.74, h=0.17, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.24, steps=None, path=None)
    c = (-0.1, -0.1); r = 0.62
    cyl("stufe0", (*c, P), r + 0.4, 0.08, "marble", n=48, olw=OLW_S * 1.2); cyl("stufe1", (*c, P + 0.07), r + 0.28, 0.08, "marble", n=48, olw=OLW_S * 1.2)
    FOOT.append((c[0] - r - 0.4, c[0] + r + 0.4, c[1] - r - 0.4, c[1] + r + 0.4))
    z0 = P + 0.14
    cyl("kern", (*c, z0), r, 1.1, wallmat("marble", TOWER_PAT), n=40)
    saeulen("sl", [(c[0] + (r + 0.18) * math.cos(math.radians(45 + 18 + 36 * k)), c[1] + (r + 0.18) * math.sin(math.radians(45 + 18 + 36 * k))) for k in range(10)], z0, 1.08, r=0.062, m="marble")
    zt = z0 + 1.08
    cyl("gebaelk", (*c, zt), r + 0.3, 0.12, "marble", n=48, olw=OLW_S * 1.2); cyl("gebaelk_g", (*c, zt + 0.11), r + 0.34, 0.06, "gold", n=48, olw=OLW_S)
    lathe("dach", (*c, zt + 0.17), [(r + 0.24, 0), (0.44, 0.3)], "roof:ziegel", n=40, uv=("slope", zt + 0.17, zt + 0.47, 0.15, (*c, 0.65)))
    for k in range(9):
        t = math.radians(45 + (k - 4) * 22)
        crystal(f"dachkristall{k}", (c[0] + (r + 0.26) * math.cos(t), c[1] + (r + 0.26) * math.sin(t), zt + 0.23), 0.06, 0.05, 0.18, shadow=False)
    top = podest("podest", (*c, zt + 0.44), r=0.42, h=0.28, m="marble", rand="gold", tafel=False)
    held("held", (*c, top), s=1.06, koerper="marble", metall="gold", stoff="roof", zier="gold_l", klinge_m="crystal", kopf="kristall")
    strahlenkranz((*c, top + 0.72), 0.55)
    halo((*c, top + 1.66), 0.34, r=0.04)
    GLOWS.append(dict(at=Vector((*c, top + 0.9)) - TO_CAM * 0.1, r=0.9, color="#FFF3C4"))
    PARTS.append(dict(at=Vector((*c, top + 0.7)), w=2.4, h=2.0, n=5, period=5.0, kind="mote", color="#FFF3C4"))
    PARTS.append(dict(at=Vector((*c, top + 1.0)), w=1.4, h=1.4, n=5, period=3.6, kind="star", color="#E8FCFF"))
    door('x', c[0] + r - 0.01, c[1], z0, 0.44, 0.7, wood="roof", frame="gold", band="gold", studs="crystal")
    window('y', c[1] + r - 0.02, c[0], z0 + 0.6, 0.21, 0.62, frame="gold", glass="glass_m", arch=True, cross=False, name="fy")
    for i, q in enumerate(((1.06, -1.0), (-1.0, 1.06), (1.0, 1.0))):
        cyl(f"pf{i}_f", (*q, P), 0.15, 0.08, "gold", n=16, olw=OLW_S); cyl(f"pf{i}", (*q, P + 0.06), 0.1, 0.5 if i < 2 else 0.2, "marble", n=16)
        zk = P + (0.54 if i < 2 else 0.24)
        cyl(f"pf{i}_k", (*q, zk), 0.145, 0.07, "gold", n=16, olw=OLW_S); crystal(f"pf{i}_kr", (*q, zk + 0.2), 0.1, 0.12, 0.3, shadow=False)
        GLOWS.append(dict(at=Vector((*q, zk + 0.26)) + TO_CAM * 0.1, r=0.26, color="#BFF4FF"))
    garden(P, [(1.06, 0.0, 0.44, "white"), (0.0, 1.06, 0.44, "white")])


BUILD = {"hero_hall": dict(slug="hero-hall", half=1.5, h=lambda L: 3.1 + 0.29 * (L - 1),   # Rathaus 4,0 .. 7,8 / Kaserne 3,0 .. 5,5
                           fn={1: held_1, 2: held_2, 3: held_3, 4: held_4, 5: held_5, 6: held_6, 7: held_7, 8: held_8, 9: held_9, 10: held_10})}

if __name__ == "__main__":
    bauen(BUILD)
