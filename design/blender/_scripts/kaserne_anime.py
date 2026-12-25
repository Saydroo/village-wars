"""Menschen-Kaserne im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python kaserne_anime.py -- barracks <stufen> <out_dir> [res] [tag] [nur_ebene]

Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
Erkennungszeichen auf jeder Stufe: Wappen mit gekreuzten Schwertern und der Uebungshof mit Puppen und Waffen.
"""
import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from militaer_teile import *


def hof(P, x0, x1, y0, y1, m="sand"):
    """Sandplatz des Uebungshofs auf dem Sockel."""
    box("hof", ((x0 + x1) / 2, (y0 + y1) / 2, P + 0.03), (x1 - x0, y1 - y0, 0.02), m, olw=OLW_S)


def palisade(name, a, b, n, h=0.46, m="wood"):
    """Reihe angespitzter Pfaehle von a nach b."""
    for k in range(n):
        t = k / (n - 1)
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        hk = h * (1.0 + 0.08 * ((k * 7) % 3 - 1))
        lathe(f"{name}{k}", (x, y, a[2]), [(0.066, 0), (0.066, hk), (0.0, hk + 0.13)], m if k % 2 else "wood_d", n=8, olw=OLW_S)


def kas_1():
    """Holz: Langhaus aus Bohlen mit Schindeldach und Vorbau, Zelt, Uebungspuppen, Lagerfeuer."""
    P = plinth(s=2.7, h=0.14, steps=None, path=None)
    hof(P, 0.2, 1.22, -1.2, 1.2)
    x0, x1, y0, y1 = -1.16, 0.04, -1.12, 1.0
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 0.86, "wood:planken")
    for px, py in ((x1, y1), (x1, y0), (x0, y1)):
        box("eckpfosten", (px, py, (P + zt) / 2), (0.14, 0.14, zt - P), "wood_d", bev=0.02, olw=OLW_S)
    yb = gable_roof("dach", (cx, cy, zt), x1 - x0, y1 - y0, 0.92, "roof", axis='y', rows=4, gable="plaster", verge="wood_d", cap="wood_d")
    beam('y', yb - 0.2, (x0 + 0.05, zt + 0.05), (x1 - 0.05, zt + 0.05), 0.09, "wood_d", d=0.06)
    wappen("wappen", fp('y', yb, cx, zt + 0.3, 0.03), 'y', s=0.52)
    window('y', y1, cx - 0.3, P + 0.5, 0.26, 0.28, shutters="flag", name="fy1")
    window('y', y1, cx + 0.3, P + 0.5, 0.26, 0.28, shutters="flag", name="fy2")
    # Vorbau mit Tor
    vy = -0.2
    for sg in (-1, 1):
        box(f"vorbau{sg}", (0.42, vy + sg * 0.4, P + 0.42), (0.1, 0.1, 0.84), "wood_d", bev=0.02, olw=OLW_S)
    xb = gable_roof("vordach", (0.18, vy, P + 0.84), 0.5, 0.8, 0.44, "roof", axis='x', rows=2, over=0.12, gable="wood:planken", verge="wood_d", cap="wood_d")
    door('x', x1, vy, P, 0.5, 0.72, wood="wood_d", frame="stone_d", studs="gold")
    with vorn(fp('x', xb, vy, P + 0.99, 0.02), 'x'):
        rundschild("torschild", 0.13, streifen="white")
    window('x', x1, 0.56, P + 0.5, 0.28, 0.28, shutters="flag", name="fx")
    # Uebungshof
    puppe("puppe0", (0.86, 0.5, P + 0.04), s=0.86, dreh=-8)
    puppe("puppe1", (0.74, 1.02, P + 0.04), s=0.74, dreh=10, helm="leder")
    staender("staender", (0.5, 1.2, P + 0.04), 'y', s=0.66, b=0.34, waffen=("speer", "schwert", "speer"))
    # Zelt
    zc = (0.86, -0.86, P + 0.03)
    lathe("zelt", zc, [(0.46, 0), (0.42, 0.16), (0.0, 0.7)], "sack", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S * 1.3)
    lathe("zeltkante", zc, [(0.475, 0.0), (0.468, 0.07)], "flag", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S)
    fprism("zelteingang", 'x', zc[0] + 0.28, [(-0.86 - 0.13, P + 0.05), (-0.86 + 0.13, P + 0.05), (-0.86, P + 0.42)], 0.03, "dark", olw=OLW_S)
    sphere("zeltknauf", (zc[0], zc[1], zc[2] + 0.71), 0.05, "gold", seg=10, olw=OLW_S)
    fire("feuer", (1.12, 1.12, P + 0.02), 0.72, bowl="stone_d")
    palisade("pal", (-1.24, 1.2, P), (-0.36, 1.2, P), 7, h=0.3)
    barrel("fass", (1.16, -0.32, P + 0.02), r=0.12, h=0.26)
    lantern("laterne", (0.6, -0.62 + 0.86, P), h=0.62)
    fz = zt + 0.92
    flag("fahne", (cx, y0 + 0.12, fz), T.HMAX[1] - fz - 0.09, L=0.56, H=0.32)


def fachwerk(face, plane, u0, u1, z0, z1, n=3, m="wood_d", kreuz=True):
    """Fachwerk-Wandfeld: Rahmen, Staender und Streben."""
    for z in (z0 + 0.04, z1 - 0.04):
        beam(face, plane, (u0, z), (u1, z), 0.08, m)
    for k in range(n + 1):
        u = u0 + (u1 - u0) * k / n
        beam(face, plane, (u, z0), (u, z1), 0.075, m)
    if kreuz:
        for k in (0, n - 1):
            a, b = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            beam(face, plane, (a, z0 + 0.05), (b, z1 - 0.05), 0.055, m, d=0.04) if k == 0 else beam(face, plane, (b, z0 + 0.05), (a, z1 - 0.05), 0.055, m, d=0.04)


def kas_2():
    """Stein: zweigeschossiges Wachhaus, unten Naturstein, oben Fachwerk, Uhrturm und Kamin, Bogenscheibe im Hof."""
    P = plinth(s=2.72, h=0.18, steps=('x', -0.35, 0.8))
    hof(P, 0.3, 1.2, 0.12, 1.2)
    x0, x1, y0, y1 = -1.16, 0.1, -1.14, 0.42
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    z1 = hall("unten", x0, x1, y0, y1, P, 0.76, "stone")
    quoins(x1, y1, P + 0.2, z1, "stone_d", name="eck1"); quoins(x1, y0 + 0.31, P + 0.2, z1, "stone_d", name="eck2")
    a = 0.07
    zt = hall("oben", x0 - a, x1 + a, y0 - a, y1 + a, z1, 0.56, "plaster", base=None)
    fachwerk('x', x1 + a, y0 - a, y1 + a, z1, zt, n=4)
    fachwerk('y', y1 + a, x0 - a, x1 + a, z1, zt, n=3)
    hip_roof("dach", (cx, cy, zt), x1 - x0 + 2 * a, y1 - y0 + 2 * a, 0.78, "roof", rows=3, over=0.16)
    door('x', x1, -0.35, P, 0.52, 0.66, vous="stone_d", key="gold", lamps="glass", studs="gold")
    wappen("wappen", fp('x', x1 + a, -0.35, z1 + 0.2, 0.05), 'x', s=0.46)
    window('x', x1 + a, 0.24, z1 + 0.28, 0.2, 0.26, name="fx1"); window('x', x1 + a, -0.98, z1 + 0.28, 0.2, 0.26, name="fx2")
    # Uhrturm
    tc = (-0.72, 0.84)
    tz = sq_tower("turm", tc, 0.66, P, 1.62, "stone", roof="roof", roof_h=0.74, rows=3, over=0.12, trim="wood_d")
    quoins(tc[0] + 0.33, tc[1] + 0.33, P + 0.1, tz - 0.15, "stone_d", name="eck3")
    small_clock("uhr", 'y', tc[1] + 0.33, tc[0], tz - 0.42, 0.23)
    window('y', tc[1] + 0.33, tc[0], P + 0.52, 0.2, 0.34, arch=True, cross=False, frame="stone_d", vous="stone", name="fy")
    k = (-0.86, -0.72)
    box("kamin", (*k, zt + 0.56), (0.28, 0.28, 0.76), wallmat("stone_d"), bev=0.03); box("kamin_top", (*k, zt + 0.96), (0.36, 0.36, 0.08), "stone", bev=0.02)
    SMOKE.append(Vector((*k, zt + 1.04)))
    # Hof
    puppe("puppe0", (0.94, 0.42, P + 0.04), s=0.84, dreh=-6)
    zielscheibe("ziel", (0.46, 0.98, P + 0.04), s=0.86, dreh=6)
    staender("staender", (0.32, -1.02, P + 0.02), 'x', s=0.62, b=0.26, waffen=("speer", "schwert"))
    lantern("laterne", (1.18, 1.18, P), h=0.62)
    barrel("fass", (1.14, -0.98, P + 0.02), r=0.13, h=0.28); woodpile("holz", (1.0, 0.98, P + 0.03), rz=0)
    flag("fahne", (0.0, -1.02, zt + 0.2), T.HMAX[2] - zt - 0.29, L=0.54, H=0.31)
    garden(P, [(-0.2, 1.2, 0.5, "flower")])


def kas_3():
    """Metall: runder Wehrturm mit riesigem Ritterhelm als Dach, Schmiede mit Esse, Stahlspitzen."""
    PAL["stone"] = ("#D9D4CC", (0.62, 0.62, 0.86), 0, False)
    P = plinth(s=2.74, h=0.2, steps=('x', -0.42, 0.84))
    c = (-0.42, -0.42); r = 0.8
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("turm_fuss", (*c, P), r + 0.07, 0.18, wallmat("stone_d", TOWER_PAT), n=40)
    cyl("turm", (*c, P), r, 1.12, wallmat("stone", TOWER_PAT), n=40)
    zt = P + 1.12
    for z in (P + 0.3, zt - 0.12):
        cyl(f"band{z:.1f}", (*c, z), r + 0.03, 0.11, "steel", n=40, olw=OLW_S)
        for k in range(24):
            a = 2 * math.pi * k / 24
            sphere(f"niet{z:.1f}{k}", (c[0] + (r + 0.035) * math.cos(a), c[1] + (r + 0.035) * math.sin(a), z + 0.055), 0.028, "iron", seg=8, olw=0, shadow=False)
    # Helm als Dach
    R = 0.76
    lathe("helm", (*c, zt), [(R * 1.06, 0), (R * 1.06, 0.08), (R, 0.1), (R * 0.99, 0.42), (R * 0.9, 0.66), (R * 0.66, 0.88), (R * 0.3, 1.0), (0, 1.03)], "stahl", n=44)
    for k in range(13):                            # Sehschlitz, zur Kamera
        a = math.radians(45 + (k - 6) * 9)
        box(f"schlitz{k}", (c[0] + R * 0.995 * math.cos(a), c[1] + R * 0.995 * math.sin(a), zt + 0.33), (0.05, 0.13, 0.13), "dark", rz=math.degrees(a), olw=0, shadow=False)
    torus("helmreif", (*c, zt + 0.46), R * 0.985, 0.045, "gold", n=48, k=8, olw=OLW_S, shadow=False)
    d = Vector((*c, 0)) + TO_CAM * R
    with vorn((d.x, d.y, zt + 0.28)):
        box("nase", (0, -0.02, 0.04), (0.13, 0.08, 0.5), "gold", bev=0.02, olw=OLW_S)
    for k in range(6):                             # Atemschlitze im Visier
        a = math.radians(45 + (-24, -17, -10, 10, 17, 24)[k])
        box(f"atem{k}", (c[0] + R * 1.0 * math.cos(a), c[1] + R * 1.0 * math.sin(a), zt + 0.16), (0.05, 0.035, 0.12), "dark", rz=math.degrees(a), olw=0, shadow=False)
    cyl("buschhalter", (*c, zt + 0.98), 0.12, 0.16, "gold", n=18, olw=OLW_S)
    with fx_layer("busch", "front", cloth="bush", amp=1.6):
        busch_feder("busch", (*c, zt + 1.12), 1.15)
    twinkle(Vector((*c, zt + 0.8)) - R_SCR * 0.4 + TO_CAM * 0.4, 0.2)
    # Torhaus
    px = c[0] + r
    box("torhaus", (px - 0.06, c[1], P + 0.5), (0.34, 0.92, 1.0), wallmat("stone"), bev=0.03)
    box("torhaus_sims", (px - 0.06, c[1], P + 1.0), (0.42, 1.0, 0.09), "steel", bev=0.02, olw=OLW_S)
    door('x', px + 0.11, c[1], P, 0.5, 0.66, wood="iron", frame="steel", band="steel", studs="gold")
    crenels_rect("torzinne", (px - 0.06, c[1]), 0.42, 1.0, P + 1.04, "steel", mer=0.16, gap=0.12, h=0.14, d=0.12)
    bars_window('y', c[1] + r - 0.02, c[0], P + 0.68, 0.36, 0.3, "steel", "iron")
    # Schmiede (rechts)
    q = (-0.62, 1.0)
    box("esse", (q[0], q[1], P + 0.24), (0.46, 0.42, 0.48), wallmat("stone_d"), bev=0.03)
    fire("essenfeuer", (q[0], q[1] + 0.02, P + 0.46), 0.9)
    with vorn((0.3, 1.0, P)):                      # Amboss
        cyl("klotz", (0, 0, 0), 0.13, 0.2, "wood", n=14, olw=OLW_S)
        box("amboss_fuss", (0, 0, 0.23), (0.16, 0.13, 0.08), "iron", olw=OLW_S); box("amboss", (0, 0, 0.31), (0.32, 0.15, 0.1), "iron", bev=0.02, olw=OLW_S)
        with lokal((0.17, 0, 0.31), kipp=90):
            lathe("amboss_horn", (0, 0, 0), [(0.06, 0), (0, 0.17)], "iron", n=10, olw=OLW_S)
        with lokal((-0.02, 0, 0.39), kipp=72):
            schwert("rohling", 0.34, 0.036, m="flamme")
    PARTS.append(dict(at=Vector((0.3, 1.0, P + 0.55)), w=0.5, h=0.5, n=4, period=1.2, kind="ember", color="#FFB347"))
    k = (-1.12, 0.86)
    cyl("schlot", (*k, P), 0.14, 1.7, "iron", n=16); cyl("schlot_top", (*k, P + 1.66), 0.19, 0.09, "steel", n=16, olw=OLW_S)
    cyl("schlot_band", (*k, P + 0.9), 0.155, 0.07, "steel", n=16, olw=OLW_S)
    rod("schlot_rohr", (k[0], k[1], P + 0.6), (q[0], q[1], P + 0.36), 0.08, "iron", n=12, olw=OLW_S)
    SMOKE.append(Vector((*k, P + 1.8)))
    flag("fahne", (1.16, -1.16, P), 1.5, L=0.5, H=0.29, pole="steel")
    puppe("puppe0", (0.98, 0.62, P + 0.03), s=0.86, dreh=-6, helm="steel", schild_="flag")
    staender("staender", (0.98, -1.1, P + 0.02), 'x', s=0.66, b=0.24, waffen=("speer", "axt"), holz="iron")
    for i, qq in enumerate(((1.2, 1.2), (1.2, -0.02))):
        spitzhelm(f"spitz{i}", (*qq, P), 0.34, r=0.085, post="iron")
    wappen("wappen", fp('x', px + 0.11, c[1], P + 0.88, 0.03), 'x', s=0.4)
    garden(P, [(-1.2, 1.22, 0.44, "white")])


def kas_4():
    """Magie: achteckiger Klingenturm, davor die Zauber-Arena mit schwebenden Schwertern um den Kristall."""
    P = plinth(s=2.72, h=0.15, tiers=2, shrink=0.22, steps=None, path=None)
    c = (-0.52, -0.52); r = 0.7; a0 = math.pi / 8
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    lathe("okt_fuss", (*c, P), [(r + 0.08, 0), (r + 0.08, 0.16)], "stone_d", n=8, a0=a0, smooth=False)
    lathe("okt", (*c, P), [(r, 0), (r, 1.36)], wallmat("stone"), n=8, a0=a0, smooth=False, uv=("planar", P))
    zt = P + 1.36
    lathe("okt_rand", (*c, zt - 0.1), [(r + 0.02, 0), (r + 0.09, 0.06), (r + 0.09, 0.15)], "gold", n=8, a0=a0, smooth=False, olw=OLW_S)
    cone_roof("dach", (*c, zt + 0.03), r + 0.16, 0.86, "roof", rows=3, n=8, a0=a0, tip=None)
    with fx_layer("dachkristall", "front", move=(0, -3), period=3.2, phase=0.0):
        crystal("dachkristall", (*c, zt + 1.16), 0.13, 0.2, 0.32, fx=True, shadow=False)
    GLOWS.append(dict(at=Vector((*c, zt + 1.2)), r=0.42, color="#8DEBFF"))
    f = r * math.cos(math.pi / 8)
    door('x', c[0] + f, c[1], P, 0.4, 0.62, wood="roof", frame="stone_d", band="gold", vous="stone", key="crystal")
    wappen("wappen", fp('x', c[0] + f, c[1], P + 1.0, 0.03), 'x', s=0.46, klingen="crystal")
    window('y', c[1] + f, c[0], P + 0.86, 0.26, 0.44, frame="stone_d", glass="glass_m", arch=True, cross=False, name="fy", vous="stone", key="crystal")
    # Arena
    q = Vector((0.5, 0.5, P))
    cyl("arena", q, 0.7, 0.12, "stone", n=44); cyl("arena_rand", q + Vector((0, 0, 0.1)), 0.72, 0.05, "gold", n=44, olw=OLW_S)
    cyl("arena_sand", q + Vector((0, 0, 0.13)), 0.62, 0.03, "sand", n=44, olw=OLW_S)
    torus("bannkreis", q + Vector((0, 0, 0.17)), 0.5, 0.022, "glass_m", n=48, k=6, olw=0, shadow=False)
    for k in range(8):
        t = 2 * math.pi * k / 8
        box(f"rune{k}", q + Vector((0.41 * math.cos(t), 0.41 * math.sin(t), 0.17)), (0.09, 0.035, 0.015), "glass_m", rz=math.degrees(t), olw=0, shadow=False)
    GLOWS.append(dict(at=q + Vector((0, 0, 0.2)), r=0.75, color="#8DEBFF"))
    kz = q + Vector((0, 0, 0.72))
    with fx_layer("kristall", "front", move=(0, -4), period=3.4, phase=0.0):
        crystal("kristall", kz, 0.17, 0.26, 0.4, fx=True, shadow=False)
    for i, (du, dv, k_) in enumerate(((-0.6, 0.12, -13), (0.6, 0.12, 13))):
        with fx_layer(f"schwert{i}", "front", move=(0, 4 if i % 2 else -4), period=2.8 + 0.4 * i, phase=0.3 * i):
            with vorn(kz + R_SCR * du + TO_CAM * dv + Vector((0, 0, -0.06)), kipp=k_):
                schwert(f"schwebeschwert{i}", 0.66, 0.066, griff="flag")
    ORBITS.append(dict(c=kz, u=Vector((0.62, 0, 0)), v=Vector((0, 0.62, 0)), n=4, period=5.0, r=0.11, color="#FFFFFF", kind="star"))
    PARTS.append(dict(at=kz + Vector((0, 0, 0.3)), w=1.3, h=1.1, n=7, period=4.0, kind="mote", color="#A5F3FF"))
    puppe("puppe0", (0.98, -0.72, P + 0.02), s=0.82, dreh=-10, helm="steel", kern="crystal")
    puppe("puppe1", (-0.76, 0.86, P + 0.02), s=0.82, dreh=10, helm="steel", kern="crystal")
    for i, qq in enumerate(((1.08, -1.1), (-1.1, 1.08))):
        cyl(f"ks{i}", (*qq, P), 0.13, 0.3, "stone_d", r2=0.1, n=8, smooth=False, olw=OLW_S); cyl(f"kr{i}", (*qq, P + 0.3), 0.12, 0.05, "gold", n=12, olw=OLW_S)
        crystal(f"kk{i}", (*qq, P + 0.44), 0.085, 0.1, 0.26, shadow=False); GLOWS.append(dict(at=Vector((*qq, P + 0.5)), r=0.24, color="#8DEBFF"))
    flag("fahne", (-1.12, -0.1, P), 2.0, L=0.5, H=0.29, pole="gold")
    garden(P, [(-0.24, 1.12, 0.46, "white")])


def kas_5():
    """Legendaer: weisse Ordensburg mit vier Tuermen, Krone auf dem Dach, Goldwappen, Ruestungen als Torwache."""
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", shrink=0.22, steps=('x', 0.0, 0.8))
    x0, x1, y0, y1 = -0.98, 0.42, -0.86, 0.78
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("burg", x0, x1, y0, y1, P, 1.32, "stone", trim="gold")
    crenels_rect("zinne", (cx, cy), x1 - x0 + 0.08, y1 - y0 + 0.08, zt, "stone", mer=0.18, gap=0.14, h=0.17, d=0.14)
    for i, q in enumerate(((x1, y1), (x1, y0), (x0, y1), (x0, y0))):
        rd_tower(f"turm{i}", q, 0.25, P, 1.58 + (0.22 if i == 3 else 0), "stone", roof="roof", roof_h=0.68, over=0.09, rows=2, band="gold", tip="gold", n=22)
    door('x', x1, cy, P, 0.54, 0.74, wood="roof", frame="gold", band="gold", vous="stone_d", key="gold", studs="gold_l")
    wappen("wappen", fp('x', x1, cy, P + 1.05, 0.04), 'x', s=0.56, klingen="gold_l", rand="gold", griff="roof")
    for u in (cx - 0.26, cx + 0.26):
        window('y', y1, u, P + 0.66, 0.18, 0.42, frame="gold", arch=True, cross=False, name=f"fy{u:.1f}")
    banner_wall('y', y1, cx, zt - 0.14, w=0.26, h=0.56, name="ban0")
    hip_roof("dach", (cx, cy, zt + 0.02), 0.94, 1.1, 0.5, "roof", rows=2, over=0.02, ridge=0.5)
    cyl("kronsockel", (cx, cy, zt + 0.36), 0.42, 0.18, "stone", n=24, olw=OLW_S)
    crown("krone", (cx, cy, zt + 0.52), 0.42)
    PARTS.append(dict(at=Vector((cx, cy, zt + 0.9)), w=1.7, h=1.4, n=6, period=4.2, kind="star", color="#FFE08A"))
    ruestung("wache0", (0.86, cy - 0.5, P), s=0.74, m="steel", zier="gold", dreh=-6)
    ruestung("wache1", (0.86, cy + 0.5, P), s=0.74, m="steel", zier="gold", dreh=-6)
    puppe("puppe0", (0.62, 1.04, P + 0.02), s=0.8, dreh=6, helm="gold")
    staender("staender", (-0.3, 1.16, P + 0.02), 'y', s=0.66, b=0.36, waffen=("schwert", "axt", "speer"), metall="gold")
    garden(P, [(1.1, -1.08, 0.46, "white"), (1.08, 1.1, 0.42, "white")])


def kas_6():
    """Himmel: Marmorhalle mit Saeulenfront, darueber schwebt der Uebungsplatz auf einer Insel, Fluegelschild."""
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.22, steps=('x', -0.1, 1.0))
    x0, x1, y0, y1 = -1.02, 0.34, -0.98, 0.78
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 0.98, "marble", base="stone_d", trim="gold")
    saeulen("front", [(0.62, cy + d) for d in (-0.72, -0.36, 0.36, 0.72)], P, 0.98, r=0.06)
    box("gebaelk", (0.48, cy, zt + 0.04), (0.5, 1.72, 0.12), "marble", bev=0.02, olw=OLW_S * 1.2); box("gebaelk_g", (0.48, cy, zt + 0.12), (0.54, 1.76, 0.05), "gold", olw=OLW_S)
    gable_roof("giebeldach", (0.4, cy, zt + 0.14), 0.66, 1.62, 0.42, "roof", axis='x', rows=2, over=0.06, gable="marble", verge="gold", cap="gold")
    wappen("wappen", fp('x', 0.82, cy, zt + 0.3, 0.02), 'x', s=0.36)
    hip_roof("dach", (cx - 0.12, cy, zt + 0.02), 1.0, 1.66, 0.36, "roof", rows=2, over=0.08, ridge=0.6)
    door('x', x1, cy, P, 0.46, 0.7, wood="roof", frame="gold", band="gold")
    for u in (cx - 0.36, cx + 0.36):
        window('y', y1, u, P + 0.56, 0.2, 0.46, frame="gold", glass="glass_m", arch=True, cross=False, name=f"fy{u:.1f}")
    banner_wall('y', y1, cx, zt - 0.14, w=0.24, h=0.5, name="ban0")
    c = Vector((cx, cy, zt + 1.16))
    cyl("lichtquelle", (cx, cy, zt + 0.3), 0.24, 0.12, "gold", n=22, olw=OLW_S); cyl("lichtsaeule", (cx, cy, zt + 0.42), 0.13, 0.3, "glass_m", n=16, olw=OLW_S, shadow=False)
    with fx_layer("insel", "front", move=(0, -4), period=4.4, phase=0.0):
        lathe("insel_fels", c, [(0.0, -0.62), (0.16, -0.46), (0.36, -0.28), (0.66, -0.08), (0.7, 0.0)], "stone_d", n=11, smooth=False, olw=OLW, fx=True)
        cyl("insel_gras", c - Vector((0, 0, 0.04)), 0.72, 0.1, "leaf", n=26, olw=OLW_S, fx=True)
        cyl("insel_sand", c + Vector((0, 0, 0.05)), 0.54, 0.02, "sand", n=26, olw=OLW_S, fx=True)
        puppe("inselpuppe", c + R_SCR * 0.0 + Vector((0, 0, 0.06)), s=0.84, helm="gold", pfahl="gold")
        with vorn(c + R_SCR * -0.42 + TO_CAM * 0.1 + Vector((0, 0, 0.34)), kipp=186):
            schwert("inselschwert", 0.32, 0.042)
        q = c + R_SCR * 0.5 + Vector((0, 0, 0.05))
        cyl("baumstamm", q, 0.03, 0.12, "wood_d", n=8, olw=OLW_S); lathe("baum", q + Vector((0, 0, 0.1)), [(0.13, 0), (0.14, 0.06), (0.0, 0.4)], "leaf_d", n=12, olw=OLW_S)
    PARTS.append(dict(at=Vector((cx, cy, zt + 0.55)), w=0.5, h=0.6, n=5, period=2.4, kind="mote", color="#C8FAFF"))
    wolken((cx, cy, 0), ((-0.98, zt + 0.72, 0.42, 6, 9.5, True), (0.98, zt + 0.56, 0.4, -6, 11.0, True), (0.7, zt + 1.62, 0.34, -7, 12.0, False)))
    ORBITS.append(dict(c=c + Vector((0, 0, 0.4)), u=Vector((1.1, 0, 0)), v=Vector((0, 1.1, 0.2)), n=2, period=9.0, r=0.17, color="#FFFFFF", kind="bird"))
    puppe("puppe0", (0.72, 1.06, P + 0.02), s=0.78, dreh=6, helm="gold")
    staender("staender", (-0.42, 1.14, P + 0.02), 'y', s=0.62, b=0.3, waffen=("speer", "schwert"), holz="gold")
    flag("fahne", (1.12, -1.1, P), 1.1, L=0.46, H=0.27, pole="gold")
    garden(P, [(1.12, 1.12, 0.46, "white")])


def kas_7():
    """Sturm: Schieferfestung, ein riesiges Schwert im Dach faengt die Blitze ein, Spulen an den Ecken, Regen."""
    sturm_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, side="stone_d", curb="stone", shrink=0.22, steps=('x', -0.1, 0.8))
    x0, x1, y0, y1 = -1.02, 0.42, -0.94, 0.72
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("feste", x0, x1, y0, y1, P, 1.08, "stone", trim="steel")
    dachplatte(x0, x1, y0, y1, zt, "pave")
    crenels_rect("zinne", (cx, cy), x1 - x0 + 0.1, y1 - y0 + 0.1, zt, "stone", mer=0.2, gap=0.15, h=0.19, d=0.15)
    zk = sq_tower("kern", (cx, cy), 0.86, zt - 0.02, 0.48, "stone", roof=None, trim="steel")
    crenels_rect("kernzinne", (cx, cy), 0.94, 0.94, zk, "stone_d", mer=0.17, gap=0.13, h=0.16, d=0.13)
    for sg in (-1, 1):
        window('x', cx + 0.43, cy + sg * 0.22, zt + 0.22, 0.12, 0.24, frame="steel", glass="glass_m", cross=False, name=f"kx{sg}")
        window('y', cy + 0.43, cx + sg * 0.22, zt + 0.22, 0.12, 0.24, frame="steel", glass="glass_m", cross=False, name=f"ky{sg}")
    cyl("schwertsockel", (cx, cy, zk), 0.3, 0.12, "steel", n=22, olw=OLW_S)
    L = 1.3
    with vorn((cx, cy, zk + 0.66)):                # Schwert, Spitze nach oben
        schwert("blitzschwert", L, 0.15, m="steel", parier="gold", griff="roof_l", knauf="gold")
        for k in range(3):
            torus(f"spulring{k}", (0, 0, 0.28 + 0.24 * k), 0.24 - 0.02 * k, 0.03, "glass_m", n=28, k=8, olw=OLW_S, shadow=False)
        sphere("schwertstein", (0, -0.13, 0), 0.09, "glass_m", seg=14, olw=OLW_S, shadow=False)
    spitze = Vector((cx, cy, zk + 0.66 + L))
    ARCS.append(dict(at=spitze - Vector((0, 0, 0.25)), r=0.3, color="#C9F6FF")); GLOWS.append(dict(at=spitze - Vector((0, 0, 0.4)), r=0.5, color="#8DEBFF"))
    door('x', x1, cy, P, 0.52, 0.7, wood="iron", frame="steel", band="steel", studs="glass_m")
    wappen("wappen", fp('x', x1, cy, P + 0.9, 0.04), 'x', s=0.46, feld="roof", rand="steel", klingen="steel")
    for u in (cx - 0.42, cx + 0.42):
        window('y', y1, u, P + 0.56, 0.2, 0.42, frame="steel", glass="glass_m", arch=True, cross=False, name=f"fy{u:.1f}", vous="stone_d")
    banner_wall('y', y1, cx, zt - 0.12, w=0.26, h=0.54, m="roof", trim="steel", name="ban0")
    ecken = []
    for i, q in enumerate(((1.02, -1.02), (-1.02, 1.02))):
        cyl(f"spulensockel{i}", (*q, P), 0.18, 0.4, wallmat("stone_d", TOWER_PAT), r2=0.14, n=16)
        ecken.append(coil(f"spule{i}", (*q, P + 0.38), 0.72, r=0.14))
    gewitter((cx, cy, spitze.z + 0.36), spitze, ecken)
    puppe("puppe0", (0.92, 0.6, P + 0.02), s=0.82, dreh=-6, helm="steel", kern="glass_m")
    staender("staender", (0.36, 1.12, P + 0.02), 'y', s=0.66, b=0.34, waffen=("speer", "axt", "schwert"), holz="iron")
    lantern("laterne", (1.14, 1.14, P), h=0.55, glass="glass_m")


def kas_8():
    """Sonne: Sandstein-Garnison mit Zwiebelkuppeln, grosser Sonnenschild mit gekreuzten Goldspeeren ueber dem Tor."""
    sonne_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.22, steps=('x', -0.1, 0.9))
    x0, x1, y0, y1 = -1.0, 0.44, -0.94, 0.74
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("garnison", x0, x1, y0, y1, P, 1.3, "stone", trim="gold")
    dachplatte(x0, x1, y0, y1, zt, "pave")
    crenels_rect("brustwehr", (cx, cy), x1 - x0 + 0.1, y1 - y0 + 0.1, zt, "stone", mer=0.14, gap=0.12, h=0.16, d=0.13)
    # Torbau
    box("torbau", (x1 + 0.05, cy, P + 0.82), (0.26, 0.98, 1.64), wallmat("stone"), bev=0.03); box("torbau_sims", (x1 + 0.05, cy, P + 1.64), (0.34, 1.06, 0.1), "gold", bev=0.02, olw=OLW_S)
    px = x1 + 0.18
    door('x', px, cy, P, 0.5, 0.72, wood="roof", frame="gold", band="gold", vous="stone_d", key="gold", studs="gold_l")
    with vorn(fp('x', px, cy, P + 1.26, 0.02), 'x'):
        for sg in (-1, 1):
            with lokal((-sg * 0.46, -0.05 - 0.03 * sg, -0.46), kipp=sg * 45):
                speer(f"torspeer{sg}", 1.42, "wood_d", "gold", r=0.032)
        platte("strahlen", star_pts(0.4, 0.29, 12, 90), 0.05, "sun_l", y=-0.13, shadow=False)
        rundschild("sonnenschild", 0.28, feld="flag", rand="gold", buckel="gold_l", y=-0.18)
        platte("schildstern", star_pts(0.21, 0.09, 8, 90), 0.075, "gold_l", y=-0.18, olw=0, shadow=False)
        funkel((-0.14, -0.26, 0.14), 0.18, "#FFF3C4")
    for u in (cx - 0.42, cx + 0.42):
        window('y', y1, u, P + 0.6, 0.23, 0.46, frame="gold", arch=True, cross=False, name=f"fy{u:.1f}", vous="stone_d", key="gold")
    banner_wall('y', y1, cx, zt - 0.12, w=0.27, h=0.54, name="ban0")
    cyl("trommel", (cx, cy, zt - 0.02), 0.5, 0.34, "roof", n=28); cyl("kranz", (cx, cy, zt + 0.3), 0.56, 0.09, "gold", n=28, olw=OLW_S)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        rod(f"lisene{k}", (cx + 0.505 * math.cos(a), cy + 0.505 * math.sin(a), zt), (cx + 0.505 * math.cos(a), cy + 0.505 * math.sin(a), zt + 0.3), 0.028, "gold", n=8, olw=OLW_S, shadow=False)
    sun_disc("sonne", Vector((cx, cy, zt + 1.0)) - TO_CAM * 0.8, 0.58, spin=7.0)
    onion_k("kuppel", (cx, cy, zt + 0.38), 0.53, 1.06)
    for i, q in enumerate(((x1 - 0.02, y0), (x0, y1 - 0.02))):
        t2 = rd_tower(f"minarett{i}", q, 0.18, P, 1.72, "stone", roof=None, band="gold", n=18)
        cyl(f"minarett{i}_kranz", (*q, t2), 0.22, 0.07, "gold", n=16, olw=OLW_S); onion_k(f"minarett{i}_kuppel", (*q, t2 + 0.05), 0.21, 0.46, m="roof")
    PARTS.append(dict(at=Vector((cx, cy, zt + 0.9)), w=2.0, h=1.5, n=6, period=4.4, kind="star", color="#FFE38C"))
    puppe("puppe0", (0.98, 0.66, P + 0.02), s=0.84, dreh=-6, helm="gold", schild_="flag")
    zielscheibe("ziel", (0.46, 1.06, P + 0.02), s=0.76, dreh=6, bein="wood", ringe=("white", "flag", "gold_l", "sun"))
    staender("staender", (-0.42, 1.16, P + 0.02), 'y', s=0.62, b=0.3, waffen=("speer", "speer", "schwert"), metall="gold")
    fire("feuer", (1.12, -1.1, P), 0.72, bowl="gold")
    garden(P, [(1.14, 1.14, 0.42, "flower")])


def kas_9():
    """Kosmos: Sternenakademie mit violetter Kuppel, darueber schwebt das Sternenschwert im Planetenring, Mondsichel."""
    kosmos_pal()
    P = plinth(s=2.74, h=0.16, tiers=2, trim="gold", side="stone_d", curb="stone", shrink=0.22, steps=('x', -0.1, 0.9))
    x0, x1, y0, y1 = -1.0, 0.44, -0.94, 0.74
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("akademie", x0, x1, y0, y1, P, 1.32, "stone", trim="gold")
    dachplatte(x0, x1, y0, y1, zt)
    for px, py in ((x1, y1), (x1, y0), (x0, y1)):
        box("ecke", (px, py, (P + zt) / 2), (0.13, 0.13, zt - P), "gold", bev=0.02, olw=OLW_S)
    door('x', x1, cy, P, 0.52, 0.72, wood="dome", frame="gold", band="gold", vous="stone_d", key="gold", studs="gold_l")
    wappen("wappen", fp('x', x1, cy, P + 1.06, 0.03), 'x', s=0.54, feld="dome", klingen="steel", griff="dome", stern=5)
    for sg in (-1, 1):
        window('x', x1, cy + sg * 0.56, P + 0.6, 0.17, 0.4, frame="gold", glass="glass_m", arch=True, cross=False, name=f"fx{sg}")
    for u in (cx - 0.42, cx + 0.42):
        window('y', y1, u, P + 0.6, 0.22, 0.46, frame="gold", glass="glass_m", arch=True, cross=False, name=f"fy{u:.1f}", vous="stone_d", key="gold")
    banner_wall('y', y1, cx, zt - 0.12, w=0.26, h=0.54, m="dome", name="ban0")
    cyl("trommel", (cx, cy, zt - 0.02), 0.62, 0.24, "stone", n=32); cyl("kranz", (cx, cy, zt + 0.2), 0.68, 0.08, "gold", n=32, olw=OLW_S)
    kb = (cx, cy, zt + 0.27)
    dome("kuppel", kb, 0.62, 0.6, "dome")
    dome_stars("kuppelstern", kb, 0.62, 0.6, ((-48, 20, 0.1), (-18, 36, 0.09), (-10, 9, 0.1), (14, 24, 0.12), (40, 40, 0.08), (46, 12, 0.1), (68, 28, 0.08)))
    cyl("dorn", (cx, cy, kb[2] + 0.56), 0.14, 0.1, "gold", n=16, olw=OLW_S)
    pc = Vector((cx, cy, kb[2] + 1.5))
    with fx_layer("sternschwert", "front", move=(0, -4), period=4.6, phase=0.0):
        with vorn(pc + Vector((0, 0, 0.34)), kipp=180):
            schwert("sternschwert", 0.98, 0.105, m="steel", parier="gold", griff="dome", knauf="gold")
            sphere("schwertplanet", (0, -0.03, 0), 0.12, "planet", seg=18, olw=OLW_S)
        torus("ring1", pc, 0.46, 0.036, "gold", rot=(20, -14, 0), olw=OLW_S, fx=True, shadow=False)
        torus("ring2", pc, 0.56, 0.026, "dome", rot=(20, -14, 0), olw=OLW_S, fx=True, shadow=False)
    twinkle(pc + CAMD * 0.2 - Vector((0, 0, 0.2)), 0.2, "#FFF6D0"); GLOWS.append(dict(at=pc - Vector((0, 0, 0.3)), r=0.6, color="#B9A6FF"))
    with fx_layer("mond", "back", move=(0, -4), period=6.0, phase=0.5):
        crescent("mond", pc - TO_CAM * 0.7 + R_SCR * 0.86 + Vector((0, 0, 0.02)), 0.36)
    ORBITS.append(dict(c=pc, u=R_SCR * 0.72, v=TO_CAM * 0.6 + Vector((0, 0, 0.2)), n=1, period=6.5, r=0.1, color="#FFE9A6", kind="ball"))
    ORBITS.append(dict(c=pc, u=R_SCR * 0.9, v=TO_CAM * -0.75 + Vector((0, 0, 0.26)), n=3, period=9.0, r=0.09, color="#BFE3FF", kind="star"))
    PARTS.append(dict(at=pc, w=2.4, h=1.1, n=1, period=7.5, kind="meteor", color="#EAF6FF"))
    for i, q in enumerate(((x1 + 0.02, y0 - 0.02), (x0 - 0.02, y1 + 0.02))):
        t2 = rd_tower(f"sternturm{i}", q, 0.21, P, 1.66, "stone", roof="dome", roof_h=0.7, over=0.08, rows=2, band="gold", tip=None, n=18)
        sp = Vector((*q, t2 + 0.76)); cam_prism(f"turmstern{i}", sp, star_pts(0.14, 0.05, 4, 90), 0.05, "gold", olw=OLW_S, shadow=False)
        GLOWS.append(dict(at=sp + TO_CAM * 0.05, r=0.24, color="#FFF0B8"))
    puppe("puppe0", (0.94, 0.62, P + 0.02), s=0.84, dreh=-6, helm="gold", kern="dome", schild_="dome")
    staender("staender", (0.3, 1.12, P + 0.02), 'y', s=0.66, b=0.34, waffen=("speer", "schwert", "axt"), holz="gold")
    garden(P, [(1.12, 1.12, 0.46, "white"), (1.12, -1.12, 0.42, "white")])


def kas_10():
    """Goettlich: Marmor-Arena mit Saeulen, darueber das Kristallschwert im Strahlenkranz im Heiligenschein."""
    PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)
    P = plinth(s=2.74, h=0.17, tiers=2, trim="gold", side="stone_d", curb="marble", shrink=0.22, steps=('x', -0.1, 0.9))
    x0, x1, y0, y1 = -1.0, 0.44, -0.94, 0.74
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("tempel", x0, x1, y0, y1, P, 1.24, "marble", trim="gold")
    door('x', x1, cy, P, 0.52, 0.72, wood="roof", frame="gold", band="gold", vous="stone", key="crystal", studs="crystal")
    saeulen("front", [(x1 + 0.2, cy + d) for d in (-0.76, -0.42, 0.42, 0.76)], P, 1.24, r=0.055)
    box("gebaelk", (x1 + 0.1, cy, zt + 0.05), (0.36, 1.82, 0.11), "marble", bev=0.02, olw=OLW_S * 1.2); box("gebaelk_g", (x1 + 0.1, cy, zt + 0.12), (0.4, 1.86, 0.05), "gold", olw=OLW_S); box("gebaelk_t", (x1 + 0.1, cy, zt + 0.15), (0.32, 1.78, 0.03), "marble", olw=OLW_S)
    dachplatte(x0, x1, y0, y1, zt, "marble")
    wappen("wappen", fp('x', x1 + 0.28, cy, zt + 0.12, 0.05), 'x', s=0.56, klingen="crystal", rand="gold", griff="gold")
    for u in (cx - 0.42, cx + 0.42):
        window('y', y1, u, P + 0.56, 0.22, 0.46, frame="gold", glass="glass_m", arch=True, cross=False, name=f"fy{u:.1f}", vous="stone", key="gold")
    banner_wall('y', y1, cx, zt - 0.14, w=0.26, h=0.52, name="ban0")
    cyl("ring0", (cx, cy, zt), 0.68, 0.1, "marble", n=36, olw=OLW_S * 1.2); cyl("ring1", (cx, cy, zt + 0.09), 0.62, 0.06, "gold", n=36, olw=OLW_S)
    zb = zt + 0.14
    saeulen("rund", [(cx + 0.5 * math.cos(math.radians(45) + 2 * math.pi * (k + 0.5) / 8), cy + 0.5 * math.sin(math.radians(45) + 2 * math.pi * (k + 0.5) / 8)) for k in range(8)], zb, 0.5, r=0.045)
    torus("saeulenring", (cx, cy, zb + 0.54), 0.5, 0.07, "gold", n=40, k=8, olw=OLW_S)
    cyl("altar", (cx, cy, zb), 0.2, 0.2, "marble", n=20, olw=OLW_S); cyl("altar_g", (cx, cy, zb + 0.19), 0.23, 0.05, "gold", n=20, olw=OLW_S)
    GLOWS.append(dict(at=Vector((cx, cy, zb + 0.4)) + TO_CAM * 0.3, r=0.6, color="#FFE7A0"))
    pc = Vector((cx, cy, zb + 1.34))
    with fx_layer("lichtschwert", "front_cut", move=(0, -3), period=4.0, phase=0.0):
        with vorn(pc, kipp=180):
            schwert("lichtschwert", 1.02, 0.13, m="crystal", parier="gold", griff="roof", knauf="gold")
            sphere("lichtstein", (0, -0.08, 0), 0.085, "crystal", seg=16, olw=OLW_S)
    GLOWS.append(dict(at=pc - Vector((0, 0, 0.4)), r=0.7, color="#BFF4FF")); twinkle(pc + CAMD * 0.1 - Vector((0, 0, 0.35)), 0.24, "#E8FCFF")
    halo((cx, cy, pc.z + 0.62), 0.44)
    strahlenkranz((cx, cy, pc.z - 0.18), 0.55)
    PARTS.append(dict(at=Vector((cx, cy, zt + 0.9)), w=2.6, h=2.2, n=4, period=5.0, kind="mote", color="#FFF3C4"))
    PARTS.append(dict(at=pc, w=1.3, h=1.5, n=5, period=3.6, kind="star", color="#E8FCFF"))
    ruestung("wache0", (1.0, cy - 0.62, P), s=0.72, m="white", zier="gold", dreh=-6, busch="flag")
    ruestung("wache1", (1.0, cy + 0.62, P), s=0.72, m="white", zier="gold", dreh=-6, busch="flag")
    puppe("puppe0", (0.5, 1.08, P + 0.02), s=0.8, dreh=6, helm="gold", kern="crystal")
    staender("staender", (-0.36, 1.16, P + 0.02), 'y', s=0.62, b=0.3, waffen=("speer", "schwert"), holz="gold", metall="crystal")
    garden(P, [(1.12, 1.12, 0.46, "white"), (1.12, -1.12, 0.42, "white")])


BUILD = {"barracks": dict(slug="barracks", half=1.5, h=lambda L: 3.0 + 0.28 * (L - 1),   # Rathaus 4,0 .. 7,8
                          fn={1: kas_1, 2: kas_2, 3: kas_3, 4: kas_4, 5: kas_5, 6: kas_6, 7: kas_7, 8: kas_8, 9: kas_9, 10: kas_10})}

if __name__ == "__main__":
    bauen(BUILD)
