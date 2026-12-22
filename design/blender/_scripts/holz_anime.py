"""Menschen-Holzfaellerlager und -Holzlager im Anime-Look, je 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python holz_anime.py -- lumber_camp|storage_wood <stufen> <out_dir> [res] [tag] [nur_ebene]

Holzfaellerlager: offenes Saegewerk mit drehendem Saegeblatt, Baum, Stammstapel, Hackklotz mit Axt.
Holzlager: hohes Regal voller Staemme mit sichtbaren Schnittflaechen, je Stufe ein anderer Oberbau.
Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
"""
import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import town_hall_anime as T
from wirtschaft_teile import *

S3 = 2.72


# ---------------------------------------------------------------- Holzfaellerlager
HX = (-1.12, 0.3, -1.12, 0.24)                             # Saegewerk (x0, x1, y0, y1)


def werk(P, h=1.0, post="wood_d", wand="wood:planken", dach="roof", rh=0.62, giebel="wood:planken", kante="wood_d", sims=None, massiv=False, rows=3, saeule=False, cap="roof_l", fuss=None):
    """Offenes Saegewerk: Rueckwaende, Pfosten, Satteldach mit Giebel nach links; gibt (Traufe, Giebelebene, First) zurueck."""
    x0, x1, y0, y1 = HX; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; zt = P + h
    FOOT.append((x0, x1, y0, y1))
    box("rueck_x", (x0 + 0.05, cy, P + h / 2), (0.1, y1 - y0, h), wand); box("rueck_y", (cx, y0 + 0.05, P + h / 2), (x1 - x0, 0.1, h), wand)
    box("boden", (cx, cy, P + 0.03), (x1 - x0, y1 - y0, 0.06), "erde", olw=OLW_S)
    if massiv:                                     # hintere Haelfte als geschlossener Raum mit Fenster zur rechten Bildseite
        box("raum", (x0 + 0.36, cy, P + h / 2), (0.72, y1 - y0, h), wand, bev=0.02)
    for i, q in enumerate(((x1, y1), (x1, y0), (x0, y1), ((x0 + x1) / 2, y1))):
        if saeule:
            cyl(f"pf{i}_b", (*q, P), 0.105, 0.09, kante, n=14, olw=OLW_S); cyl(f"pf{i}", (*q, P + 0.06), 0.07, h - 0.1, post, n=14, olw=OLW_S * 1.1); cyl(f"pf{i}_k", (*q, zt - 0.1), 0.11, 0.09, kante, n=14, olw=OLW_S)
        else:
            box(f"pf{i}", (*q, P + h / 2), (0.12, 0.12, h), post, bev=0.02, olw=OLW_S * 1.2)
            if fuss:
                box(f"pf{i}_f", (*q, P + 0.09), (0.18, 0.18, 0.18), fuss, bev=0.02, olw=OLW_S)
    box("rahm_x", (x1, cy, zt - 0.02), (0.13, y1 - y0 + 0.16, 0.12), sims or kante, bev=0.02, olw=OLW_S); box("rahm_y", (cx, y1, zt - 0.02), (x1 - x0 + 0.16, 0.13, 0.12), sims or kante, bev=0.02, olw=OLW_S)
    if not dach:
        return zt, x1 + 0.08, zt
    pl = gable_roof("dach", (cx, cy, zt + 0.03), x1 - x0, y1 - y0, rh, dach, axis='x', over=0.15, rows=rows, gable=giebel, verge=kante, cap=cap)
    return zt, pl, zt + 0.03 + rh


def saegebank(P, R=0.34, m="steel", nabe="gold", ring="iron", spin=75.0, holz="wood_d", eisen="iron", c=(0.56, 0.42), stern=None):
    """Saegetisch mit Stamm und drehendem Blatt vor dem Werk."""
    x, y = c
    box("tisch", (x, y, P + 0.3), (0.34, 0.98, 0.08), holz, bev=0.015, olw=OLW_S * 1.1)
    for sy in (-1, 1):
        for sx in (-1, 1):
            box(f"tischb{sx}{sy}", (x + sx * 0.12, y + sy * 0.4, P + 0.14), (0.07, 0.07, 0.28), holz, olw=OLW_S)
    box("tischk", (x, y, P + 0.27), (0.38, 0.12, 0.12), eisen, olw=OLW_S)
    stamm("saegestamm", (x - 0.02, y - 0.56, P + 0.45), (x - 0.02, y + 0.56, P + 0.45), 0.105, enden=(1,))
    saege("saege", Vector((x, y, P + 0.5)) + CAMD * 0.34, R=R, m=m, nabe=nabe, ring=ring, spin=spin, stern=stern)
    for i, (dx, dy) in enumerate(((0.26, -0.1), (0.3, 0.14), (0.2, 0.3))):    # Saegespaene
        lathe(f"span{i}", (x + dx, y + dy, P), [(0.09 - 0.015 * i, 0), (0, 0.05)], "schnitt", n=8, olw=OLW_S * 0.8, shadow=False)
    PARTS.append(dict(at=Vector((x + 0.2, y + 0.1, P + 0.5)), w=0.5, h=0.5, n=5, period=1.0, kind="mote", color="#FFE2A8"))


def vorrat(P, band=None, r=0.105, stiel="wood", blatt="steel", n=3):
    """Stammstapel rechts vorn und Hackklotz."""
    stammstapel("stapel", (-0.52, 0.86, P), rz=90, n=n, L=0.72, r=r, band=band)
    stumpf("klotz", (1.02, -0.36, P), r=0.15, h=0.2, stiel=stiel, blatt=blatt)


def camp_1():
    """Holz: offener Bretterschuppen mit blauen Schindeln, Holzstapel, Tannen, Hackklotz."""
    P = thema(1, S3)
    werk(P, h=0.98); saegebank(P, R=0.32); vorrat(P)
    stammstapel("innen", (-0.62, -0.42, P + 0.05), rz=0, n=3, L=0.9, r=0.1)
    tanne("tanne0", (1.0, -1.02, P), 1.0, wind=True); tanne("tanne1", (-1.16, 1.12, P), 0.86); tanne("tanne2", (0.62, -1.14, P), 0.7)
    lantern("laterne", (1.12, 0.92, P), h=0.46); garden(P, [(0.2, 1.18, 0.46, "flower")])


def camp_2():
    """Stein: Wassermuehle mit Steinsockel, Muehlrad, Uhr im Giebel und rauchendem Kamin."""
    P = thema(2, S3)
    zt, pl, fz = werk(P, h=1.06, wand="stone:mauer", giebel="plaster", massiv=True, fuss="stone_d")
    small_clock("uhr", 'x', pl, -0.44, zt + 0.24, 0.16)
    window('y', HX[3], -0.8, P + 0.58, 0.26, 0.3, frame="wood_d", shutters="flag", name="wf")
    k = (-0.86, -0.7)
    box("kamin", (*k, fz - 0.02), (0.2, 0.2, 0.7), wallmat("stone_d", TOWER_PAT), bev=0.02); box("kamin_top", (*k, fz + 0.34), (0.28, 0.28, 0.07), "stone", olw=OLW_S); SMOKE.append(Vector((*k, fz + 0.42)))
    box("rinne", (-0.98, 0.78, P + 0.04), (0.62, 1.02, 0.08), "stone_d", bev=0.02); box("wasser", (-0.98, 0.78, P + 0.09), (0.46, 0.86, 0.03), "wasser", olw=OLW_S, shadow=False)
    wasserrad("muehlrad", (-0.86, 0.62, P + 0.56), R=0.44); box("radlager", (-0.72, 0.62, P + 0.28), (0.12, 0.16, 0.56), "wood_d", olw=OLW_S)
    PARTS.append(dict(at=Vector((-0.8, 0.9, P + 0.2)), w=0.6, h=0.3, n=5, period=1.3, kind="mote", color="#E9F8FF"))
    saegebank(P, R=0.33); stammstapel("stapel", (0.22, 1.06, P), rz=0, n=3, L=0.62, r=0.095); stumpf("klotz", (1.02, -0.36, P))
    tanne("tanne0", (1.0, -1.02, P), 1.05, wind=True); tanne("tanne2", (0.62, -1.14, P), 0.74); garden(P, [(1.14, 1.12, 0.46, "flower")])


def camp_3():
    """Metall: Dampfsaege mit Kessel, Zahnraedern und Schornstein, Stahltraeger, Spitzhelme."""
    P = thema(3, S3)
    zt, pl, fz = werk(P, h=1.06, post="iron", wand="stone:mauer", giebel="steel", kante="steel", cap="steel")
    with vorn((pl, -0.44, zt + 0.24), 'x'):
        for sg in (-1, 1):
            with lokal((-sg * 0.17, -0.03 - 0.02 * sg, -0.18), kipp=sg * 40, s=0.6):
                axt(f"wappenaxt{sg}", L=0.72)
    c = (-0.9, 0.78)
    cyl("kessel", (*c, P), 0.3, 0.86, "stahl", n=28)
    for z in (0.1, 0.68):
        cyl(f"kesselb{z}", (*c, P + z), 0.325, 0.09, "iron", n=28, olw=OLW_S)
    lathe("kesselh", (*c, P + 0.84), [(0.3, 0), (0.24, 0.14), (0.1, 0.22)], "roof", n=26); cyl("schlot", (*c, P + 1.02), 0.085, 0.86, "iron", n=14); cyl("schlot_t", (*c, P + 1.84), 0.125, 0.08, "steel", n=14, olw=OLW_S); SMOKE.append(Vector((*c, P + 1.94)))
    with vorn(Vector((*c, P + 0.26)) + TO_CAM * 0.3):
        platte("glut_r", [(-0.12, -0.12), (0.12, -0.12)] + arc(0, 0, 0.12, 0, 180, 10), 0.05, "iron"); platte("glut", [(-0.08, -0.09), (0.08, -0.09)] + arc(0, 0, 0.08, 0, 180, 10), 0.06, "flamme", olw=0, shadow=False)
    GLOWS.append(dict(at=Vector((*c, P + 0.26)) + TO_CAM * 0.4, r=0.4, color="#FFB347")); PARTS.append(dict(at=Vector((*c, P + 2.2)), w=0.3, h=0.6, n=4, period=1.6, kind="ember", color="#FF9A3C"))
    q = Vector((-0.3, 0.46, P + 0.66)); zahnrad("rad0", q, R=0.25, m="gold", nabe="iron", z=10, spin=22); zahnrad("rad1", q + R_SCR * -0.28 + Vector((0, 0, -0.24)), R=0.16, m="kupfer", nabe="iron", z=8, spin=-30)
    saegebank(P, R=0.4, holz="iron", eisen="steel", spin=95); PARTS.append(dict(at=Vector((0.8, 0.6, P + 0.5)), w=0.5, h=0.5, n=5, period=0.9, kind="ember", color="#FFC85A"))
    band_m[0] = "steel"; stammstapel("stapel", (0.06, 1.08, P), rz=0, n=3, L=0.66, r=0.1, band=(0.72,)); stammstapel("innen", (-0.62, -0.42, P + 0.05), rz=0, n=3, L=0.9, r=0.1)
    stumpf("klotz", (1.02, -0.36, P)); tanne("tanne0", (1.0, -1.02, P), 1.1, wind=True); spitzhelm("sp0", (1.16, 1.12, P), 0.3, r=0.08, post="iron"); garden(P, [(0.56, -1.14, 0.46, "white")])


def camp_4():
    """Magie: Kristallbaum mit tuerkisem Laub, Staemme schweben im Zauberring, Kristallsaege."""
    P = thema(4, S3); farbe("laub", "#4FC9DE", (0.50, 0.66, 0.94), hell=0.45, dunkel=0.25)
    zt, pl, fz = werk(P, h=1.0, wand="stone:mauer", giebel="plaster", kante="wood_d", fuss="stone_d")
    crystal("firstk", (pl - 0.02, -0.44, fz + 0.12), 0.1, 0.12, 0.3, shadow=False); crystal("giebelk", (pl + 0.05, -0.44, zt + 0.26), 0.09, 0.1, 0.16, shadow=False); GLOWS.append(dict(at=Vector((pl + 0.1, -0.44, zt + 0.28)), r=0.36, color="#8DEBFF"))
    m = laubbaum("kbaum", (-0.9, 0.78, P), 1.35, tone=("laub_d", "laub", "laub_l"), wind=True, h=0.62)
    for i, (du, dz) in enumerate(((-0.3, 0.18), (0.32, 0.26), (0.04, 0.52))):
        crystal(f"kfrucht{i}", m + R_SCR * du + TO_CAM * 0.46 + Vector((0, 0, dz)), 0.06, 0.08, 0.13, shadow=False)
    PARTS.append(dict(at=m, w=1.2, h=1.0, n=7, period=4.0, kind="mote", color="#A5F3FF"))
    saegebank(P, R=0.35, m="crystal", nabe="gold", ring="roof", spin=60)
    r = Vector((0.24, -0.44, P + 2.18))
    with fx_layer("schwebestamm", "front", move=(0, -5), period=3.8, phase=0.0):
        for i, (dy, dz) in enumerate(((-0.12, 0), (0.12, 0), (0, 0.2))):
            stamm(f"ss{i}", r + Vector((-0.3, dy, dz)), r + Vector((0.3, dy, dz)), 0.105, enden=(1,))
    zauberring("ring", r + Vector((0, 0, 0.06)), 0.5, 0.034, "gold", n=4)
    stammstapel("stapel", (0.1, 1.08, P), rz=0, n=3, L=0.62, r=0.1); stumpf("klotz", (1.02, -0.36, P), blatt="crystal", stiel="gold")
    kristallbund("kb0", (1.02, -1.04, P), 1.0, seed=2); kristallbund("kb1", (1.12, 1.1, P), 0.7, seed=5); tanne("tanne2", (0.58, -1.14, P), 0.8)


def camp_5():
    """Legendaer: weisse Saegehalle mit Goldgiebel, Krone auf dem First, goldenes Saegeblatt, Baum mit Goldfruechten."""
    P = thema(5, S3)
    zt, pl, fz = werk(P, h=1.08, post="stone", wand="stone:mauer", giebel="stone", kante="gold", saeule=True, cap="gold")
    with vorn((pl, -0.44, zt + 0.26), 'x'):
        for sg in (-1, 1):
            with lokal((-sg * 0.18, -0.03 - 0.02 * sg, -0.2), kipp=sg * 40, s=0.64):
                axt(f"wappenaxt{sg}", L=0.72, m="gold", blatt="gold_l")
    cyl("kronsockel", (-0.41, -0.44, fz - 0.12), 0.32, 0.18, "gold", n=22, olw=OLW_S); crown("krone", (-0.41, -0.44, fz + 0.05), 0.36)
    PARTS.append(dict(at=Vector((-0.41, -0.44, fz + 0.5)), w=1.4, h=1.0, n=5, period=4.2, kind="star", color="#FFE08A"))
    laubbaum("baum", (-0.92, 0.8, P), 1.25, wind=True, h=0.6, frucht="gold", holz="wood")
    saegebank(P, R=0.4, m="gold_l", nabe="roof", ring="roof", holz="roof", eisen="gold", stern=4)
    band_m[0] = "gold"; stammstapel("stapel", (0.06, 1.08, P), rz=0, n=3, L=0.66, r=0.1, band=(0.72,)); stammstapel("innen", (-0.62, -0.42, P + 0.05), rz=0, n=3, L=0.9, r=0.1, band=(0.85,))
    stumpf("klotz", (1.02, -0.36, P), blatt="gold_l", stiel="roof"); flag("fahne", (0.98, -1.06, P), 1.5, L=0.44, H=0.27, pole="gold"); garden(P, [(1.14, 1.12, 0.5, "white"), (0.56, -1.14, 0.5, "white")])


def camp_6():
    """Himmel: der Mammutbaum waechst auf einer schwebenden Insel ueber dem Marmor-Saegewerk, Wolken."""
    P = thema(6, S3)
    zt, pl, fz = werk(P, h=1.0, post="marble", wand="marble:quader", giebel="marble", kante="gold", saeule=True, rh=0.5, rows=2, cap="gold")
    c = (-0.5, -0.44)
    cyl("strahlring", (*c, fz - 0.1), 0.27, 0.12, "gold", n=26, olw=OLW_S); cyl("lichtsaeule", (*c, fz), 0.13, 0.62, "glass_m", n=16, olw=OLW_S, shadow=False)
    iz = fz + 1.02
    with fx_layer("insel", "front", move=(0, -5), period=4.8, phase=0.0):
        schwebefels("insel", (*c, iz), 0.66, 0.62)
        laubbaum("ibaum", (c[0] - 0.05, c[1] - 0.05, iz + 0.04), 1.2, h=0.4, holz="rinde")
        for i, du in enumerate((-0.46, 0.48)):
            tanne(f"itanne{i}", Vector((*c, iz + 0.04)) + R_SCR * du + TO_CAM * 0.12, 0.5 - 0.08 * i)
        stamm("istamm", (c[0] + 0.16, c[1] + 0.42, iz + 0.12), (c[0] + 0.5, c[1] + 0.24, iz + 0.12), 0.07)
    PARTS.append(dict(at=Vector((*c, fz + 0.4)), w=0.5, h=0.7, n=6, period=2.4, kind="mote", color="#C8FAFF"))
    wolken((*c, 0), ((-0.86, fz + 0.32, 0.34, 5, 9.5, True), (0.9, fz + 0.22, 0.34, -5, 11.0, True), (0.86, iz + 1.0, 0.3, -6, 12.0, False)))
    ORBITS.append(dict(c=Vector((*c, iz + 0.6)), u=Vector((1.0, 0, 0)), v=Vector((0, 1.0, 0.2)), n=2, period=8.5, r=0.16, color="#FFFFFF", kind="bird"))
    saegebank(P, R=0.38, m="steel", nabe="gold", ring="roof", holz="roof", eisen="gold"); band_m[0] = "gold"
    vorrat(P, band=(0.7,), stiel="roof", blatt="steel"); stammstapel("st2", (0.28, 1.12, P), rz=0, n=2, L=0.5, r=0.095)
    tanne("tanne0", (1.02, -1.04, P), 0.84, wind=True); garden(P, [(1.14, 1.12, 0.5, "white"), (-1.12, 1.12, 0.5, "white")])


def camp_7():
    """Sturm: Schieferhalle, Blitzspulen treiben die Saege an, windgebeugte dunkle Tannen, Gewitter."""
    P = thema(7, S3); farbe("laub", "#3E6E86", (0.56, 0.64, 0.90), hell=0.25, dunkel=0.3)
    zt, pl, fz = werk(P, h=1.08, post="steel", wand="stone:mauer", giebel="stone", kante="steel", cap="steel")
    with vorn((pl, -0.44, zt + 0.26), 'x'):
        platte("blitz", [(0.05, 0.2), (-0.13, -0.04), (-0.02, -0.02), (-0.06, -0.22), (0.13, 0.05), (0.02, 0.03)], 0.03, "glass_m", olw=OLW_S * 0.7, shadow=False)
    GLOWS.append(dict(at=Vector((pl + 0.1, -0.44, zt + 0.26)), r=0.4, color="#8DEBFF"))
    cyl("spsockel", (-0.6, -0.44, fz - 0.1), 0.24, 0.18, "steel", n=20, olw=OLW_S); stab = coil("stab", (-0.6, -0.44, fz + 0.06), 0.8, r=0.17, rings=3)
    e1 = coil("spule1", (-0.9, 0.8, P), 1.3, r=0.17, rings=4); e2 = coil("spule2", (1.04, -1.04, P), 1.1, r=0.16, rings=4)
    rohrzug("kabel", (Vector((-0.9, 0.8, P + 0.1)), Vector((-0.2, 0.8, P + 0.1)), Vector((0.4, 0.62, P + 0.16))), r=0.034, m="iron", flansch="steel")
    gewitter((-0.42, -0.42, stab.z + 0.44), stab, (e2, e1), s=0.5, breit=0.52, regen=(2.4, 2.8))
    saegebank(P, R=0.4, m="steel", nabe="glass_m", ring="iron", holz="iron", eisen="steel", spin=120); ARCS.append(dict(at=Vector((0.56, 0.42, P + 0.5)) + CAMD * 0.4, r=0.46, color="#C9F6FF"))
    band_m[0] = "steel"; stammstapel("stapel", (0.0, 1.1, P), rz=0, n=3, L=0.62, r=0.095, band=(0.7,)); stammstapel("innen", (-0.62, -0.42, P + 0.05), rz=0, n=3, L=0.9, r=0.1)
    stumpf("klotz", (1.02, -0.36, P)); tanne("tanne0", (0.52, -1.12, P), 0.9, dunkel="laub_d", hell="laub"); tanne("tanne1", (-1.14, 1.16, P), 0.62, dunkel="laub_d", hell="laub"); lantern("laterne", (1.16, 1.08, P), h=0.46, glass="glass_m")


def camp_8():
    """Sonne: Sandsteinhalle mit Zwiebelkuppel vor der Sonnenscheibe, Sonnensaege, Baum in Herbstgold."""
    P = thema(8, S3); farbe("laub", "#F2A23C", (0.84, 0.58, 0.58), hell=0.4, dunkel=0.2)
    zt, _, _ = werk(P, h=1.12, post="stone", wand="stone:mauer", kante="gold", saeule=True, dach=None)
    x0, x1, y0, y1 = HX; c = ((x0 + x1) / 2, (y0 + y1) / 2)
    box("flachdach", (*c, zt + 0.06), (x1 - x0 + 0.24, y1 - y0 + 0.24, 0.12), "stone", bev=0.02); box("flachdach_g", (*c, zt + 0.13), (x1 - x0 + 0.3, y1 - y0 + 0.3, 0.07), "gold", bev=0.02, olw=OLW_S); crenels_rect("brust", c, x1 - x0 + 0.24, y1 - y0 + 0.24, zt + 0.15, "stone", mer=0.14, gap=0.12, h=0.14, d=0.12)
    cyl("trommel", (*c, zt + 0.16), 0.46, 0.3, "roof", n=28); cyl("kranz", (*c, zt + 0.44), 0.52, 0.08, "gold", n=28, olw=OLW_S); onion_k("kuppel", (*c, zt + 0.5), 0.5, 0.92)
    sun_disc("sonne", Vector((*c, zt + 0.98)) - TO_CAM * 0.7, 0.6, spin=7.0); PARTS.append(dict(at=Vector((*c, zt + 0.9)), w=1.9, h=1.4, n=6, period=4.4, kind="star", color="#FFE38C"))
    laubbaum("baum", (-0.94, 0.8, P), 1.2, tone=("laub_d", "laub", "laub_l"), wind=True, h=0.6)
    saegebank(P, R=0.42, m="gold", nabe="sun_l", ring="roof", holz="wood_d", eisen="gold", stern=8, spin=50); GLOWS.append(dict(at=Vector((0.56, 0.42, P + 0.5)) + CAMD * 0.4, r=0.6, color="#FFD978"))
    band_m[0] = "gold"; stammstapel("stapel", (0.06, 1.08, P), rz=0, n=3, L=0.66, r=0.1, band=(0.72,)); stammstapel("innen", (-0.62, -0.42, P + 0.05), rz=0, n=3, L=0.9, r=0.1, band=(0.85,))
    stumpf("klotz", (1.02, -0.36, P), blatt="gold_l", stiel="roof"); fire("feuer", (1.04, -1.04, P), s=0.8, bowl="gold"); garden(P, [(1.14, 1.12, 0.5, "flower"), (0.56, -1.14, 0.5, "flower")])


def camp_9():
    """Kosmos: Sternenbaum mit violettem Laub im Planetenring, Kuppelhalle, Mondsichel."""
    P = thema(9, S3); farbe("laub", "#8A62D8", (0.60, 0.54, 0.88), hell=0.36, dunkel=0.25)
    zt, _, _ = werk(P, h=1.06, post="stone", wand="stone:mauer", kante="gold", saeule=True, dach=None)
    x0, x1, y0, y1 = HX; c = ((x0 + x1) / 2, (y0 + y1) / 2)
    box("flachdach", (*c, zt + 0.06), (x1 - x0 + 0.24, y1 - y0 + 0.24, 0.12), "stone", bev=0.02); box("flachdach_g", (*c, zt + 0.13), (x1 - x0 + 0.3, y1 - y0 + 0.3, 0.07), "gold", bev=0.02, olw=OLW_S)
    dome("kuppel", (*c, zt + 0.15), 0.62, 0.56, "dome", n=32); dome_stars("kstern", (*c, zt + 0.15), 0.6, 0.54, ((-50, 24, 0.09), (-22, 46, 0.1), (8, 24, 0.085), (30, 50, 0.09), (52, 22, 0.08)))
    cyl("kdorn", (*c, zt + 0.7), 0.03, 0.26, "gold", n=8, olw=OLW_S); sphere("kknauf", (*c, zt + 1.0), 0.08, "gold_l", seg=12, olw=OLW_S)
    m = laubbaum("baum", (-0.9, 0.78, P), 1.42, tone=("laub_d", "laub", "laub_l"), wind=True, h=0.72, holz="rinde")
    for i, (du, dz) in enumerate(((-0.32, 0.12), (0.34, 0.2), (0.04, 0.56), (0.02, 0.1))):
        cam_prism(f"frucht{i}", m + R_SCR * du + TO_CAM * 0.5 + Vector((0, 0, dz)), star_pts(0.1, 0.042, 4, 90), 0.03, "gold_l", olw=OLW_S, shadow=False)
    zauberring("ring", m + Vector((0, 0, 0.16)), 0.76, 0.042, "gold", tilt=(20, -14, 0), n=3, farbe="#FFE9A6", move=-2)
    mond(Vector((*c, zt + 1.5)) - TO_CAM * 0.5 + R_SCR * -0.36, 0.28); PARTS.append(dict(at=Vector((-0.4, -0.3, zt + 1.3)), w=2.4, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF")); PARTS.append(dict(at=m, w=1.4, h=1.2, n=6, period=4.4, kind="star", color="#E3D8FF"))
    saegebank(P, R=0.4, m="planet", nabe="gold", ring="dome", holz="dome", eisen="gold", stern=4, spin=55)
    band_m[0] = "gold"; stammstapel("stapel", (0.08, 1.08, P), rz=0, n=3, L=0.62, r=0.1, band=(0.72,)); stammstapel("innen", (-0.62, -0.42, P + 0.05), rz=0, n=3, L=0.9, r=0.1)
    stumpf("klotz", (1.02, -0.36, P), blatt="planet", stiel="gold"); kristallbund("kb", (1.02, -1.04, P), 0.9, m="planet", glow="#B9A6FF", seed=2); garden(P, [(1.14, 1.12, 0.5, "white"), (0.56, -1.14, 0.5, "white")])


def camp_10():
    """Goettlich: Weltenbaum mit Kristalllaub auf dem Marmortempel, Fluegel, Heiligenschein, Kristallkrone."""
    P = thema(10, S3); farbe("laub", "#9FE4F6", (0.56, 0.74, 0.96), hell=0.55, dunkel=0.16)
    zt, pl, fz = werk(P, h=1.12, post="white", wand="marble:quader", giebel="marble", kante="gold", saeule=True, rh=0.52, rows=2, cap="gold")
    crystal("giebelk", (pl + 0.05, -0.44, zt + 0.24), 0.1, 0.1, 0.18, shadow=False); GLOWS.append(dict(at=Vector((pl + 0.1, -0.44, zt + 0.26)), r=0.4, color="#BFF4FF"))
    c = (-0.5, -0.44)
    cyl("schale", (*c, fz - 0.14), 0.42, 0.2, "gold", n=26, olw=OLW_S * 1.2); cyl("schale_e", (*c, fz + 0.05), 0.36, 0.03, "leaf", n=26, olw=OLW_S)
    m = laubbaum("weltenbaum", (*c, fz + 0.04), 1.3, tone=("laub_d", "laub", "laub_l"), holz="rinde", h=0.42, wind=True)
    for i, (du, dz) in enumerate(((-0.3, 0.1), (0.34, 0.16), (0.02, 0.0))):
        crystal(f"frucht{i}", m + R_SCR * du + TO_CAM * 0.46 + Vector((0, 0, dz)), 0.065, 0.09, 0.14, m="gold_l", shadow=False)
    wings((*c, m.z - 0.12), 0.5, 1.05); halo((*c, m.z + 0.78), 0.44, r=0.038)
    crystal_crown("krone", (*c, m.z + 0.5), k=0.5, main=0.7)
    PARTS.append(dict(at=m, w=2.2, h=2.0, n=4, period=7.0, kind="feather", color="#FFFFFF")); PARTS.append(dict(at=m + Vector((0, 0, 0.3)), w=1.3, h=1.2, n=6, period=3.6, kind="star", color="#E8FCFF"))
    saegebank(P, R=0.42, m="gold_l", nabe="crystal", ring="white", holz="white", eisen="gold", stern=4, spin=55)
    band_m[0] = "gold"; vorrat(P, band=(0.72,), stiel="gold", blatt="crystal"); stammstapel("st2", (0.28, 1.12, P), rz=0, n=2, L=0.5, r=0.095, band=(0.7,))
    kristallbund("kb", (1.02, -1.04, P), 1.0, glow="#BFF4FF", seed=2); garden(P, [(1.14, 1.12, 0.5, "white"), (-1.12, 1.12, 0.5, "white")])


# ---------------------------------------------------------------- Holzlager
RX = (-1.08, 0.34, -1.02, 0.86)                            # Regal (x0, x1, y0, y1)


def regal(P, spalten=7, reihen=5, post="wood_d", seite="wood:planken", boden="wood_d", band=None, breite=0.12, riegel=None, luecken=(), extra=0.12, rund=False, fuss=None):
    """Stammregal, Schnittflaechen zur Lichtseite; gibt die Oberkante der Pfosten zurueck."""
    x0, x1, y0, y1 = RX; r = (y1 - y0 - 0.1) / spalten / 2.04; cy = (y0 + y1) / 2; cx = (x0 + x1) / 2
    FOOT.append((x0, x1, y0, y1))
    box("rboden", (cx, cy, P + 0.05), (x1 - x0 + 0.1, y1 - y0 + 0.16, 0.1), boden, bev=0.02)
    zt = holzregal("h", x0 + 0.05, x1 + 0.03, y0 + 0.05, y1 - 0.05, P + 0.1, spalten, reihen, r, band=band, luecken=luecken) + extra
    h = zt - P
    box("rrueck", (x0 + 0.04, cy, P + h / 2), (0.08, y1 - y0, h), seite); box("rseite", (cx, y1 + 0.0, P + h / 2), (x1 - x0, 0.08, h), seite)
    for i, (x, y) in enumerate(((x1, y0 - 0.03), (x1, cy), (x1, y1 + 0.03), (x0, y1 + 0.03), (cx, y1 + 0.03))):
        if rund:
            cyl(f"rp{i}_b", (x + 0.06, y, P), breite * 0.95, 0.1, rund, n=14, olw=OLW_S); cyl(f"rp{i}", (x + 0.06, y, P + 0.08), breite * 0.62, h - 0.12, post, n=14, olw=OLW_S * 1.2); cyl(f"rp{i}_k", (x + 0.06, y, zt - 0.11), breite * 0.98, 0.11, rund, n=14, olw=OLW_S)
        else:
            box(f"rp{i}", (x + 0.05, y, P + h / 2), (breite, breite, h), post, bev=0.02, olw=OLW_S * 1.2)
            if fuss:
                box(f"rp{i}_f", (x + 0.05, y, P + 0.1), (breite + 0.08, breite + 0.08, 0.2), fuss, bev=0.02, olw=OLW_S)
    box("rr_x", (x1 + 0.05, cy, zt), (0.14, y1 - y0 + 0.2, 0.12), riegel or post, bev=0.02, olw=OLW_S); box("rr_y", (cx, y1 + 0.03, zt), (x1 - x0 + 0.2, 0.14, 0.12), riegel or post, bev=0.02, olw=OLW_S)
    return zt + 0.06


def hof(P, band=None, last="holz", stiel="wood", blatt="steel", kasten="wood:planken", rand="iron"):
    """Vorplatz: Stapel, Hackklotz, Wagen."""
    stammstapel("vor", (0.92, 0.72, P), rz=0, n=3, L=0.62, r=0.1, band=band)
    stumpf("klotz", (1.04, 0.02, P), r=0.14, h=0.19, stiel=stiel, blatt=blatt)
    lore("wagen", (0.98, -0.7, P), rz=-4, s=0.94, kasten=kasten, rand=rand, inhalt=last)


RC = ((RX[0] + RX[1]) / 2 + 0.03, (RX[2] + RX[3]) / 2)


def lager_1():
    """Holz: Balkenregal mit blauem Schindeldach, Leiter, Hackklotz, Handwagen."""
    P = thema(1, S3)
    z = regal(P, 7, 4)
    pl = gable_roof("dach", (*RC, z), 1.42, 1.9, 0.62, "roof", axis='y', over=0.17, rows=3, gable="wood:planken", verge="wood_d", cap="roof_l")
    window('y', pl, RC[0], z + 0.2, 0.2, 0.18, frame="wood_d", name="gf")
    ladder("leiter", 'y', 0.94, -0.5, P, z - 0.1); hof(P)
    woodpile("scheite", (-0.2, 1.14, P), rz=0); lantern("laterne", (0.42, 1.14, P), h=0.46); tanne("tanne", (-1.12, 1.16, P), 0.56)
    garden(P, [(1.16, 1.16, 0.46, "flower")])


def lager_2():
    """Stein: gemauerte Seitenwaende, Dachgaube mit Uhr und Lastenzug, Waechterstube mit Kamin."""
    P = thema(2, S3)
    z = regal(P, 7, 5, seite="stone:mauer", boden="stone_d", fuss="stone_d")
    gable_roof("dach", (*RC, z), 1.42, 1.9, 0.6, "roof", axis='y', over=0.17, rows=3, gable="plaster", verge="wood_d", cap="roof_l")
    box("gaube", (RC[0] + 0.5, RC[1], z + 0.24), (0.62, 0.56, 0.5), "plaster", bev=0.02); pg = gable_roof("gaubed", (RC[0] + 0.5, RC[1], z + 0.48), 0.62, 0.56, 0.32, "roof", axis='x', over=0.08, rows=1, verge="wood_d")
    small_clock("uhr", 'x', RC[0] + 0.82, RC[1], z + 0.28, 0.17)
    k = (RC[0] - 0.3, RC[1] + 0.5)
    box("kamin", (*k, z + 0.56), (0.2, 0.2, 0.8), wallmat("stone_d", TOWER_PAT), bev=0.02); box("kamin_top", (*k, z + 0.96), (0.28, 0.28, 0.07), "stone", olw=OLW_S); SMOKE.append(Vector((*k, z + 1.04)))
    window('y', 0.9, -0.36, P + 0.72, 0.28, 0.32, frame="stone_d", shutters="flag", name="sf"); door('y', 0.9, -0.82, P, 0.3, 0.56, wood="wood", frame="wood_d")
    hof(P); barrel("fass", (0.2, 1.14, P), r=0.11, h=0.26); lantern("laterne", (0.5, 1.16, P), h=0.5); garden(P, [(-0.36, 1.18, 0.46, "flower"), (1.16, 1.16, 0.46, "white")])


def lager_3():
    """Metall: Stahlregal mit Spannbaendern, Tonnendach, Spitzhelme, Kran mit Stammbuendel."""
    P = thema(3, S3); band_m[0] = "steel"
    z = regal(P, 6, 4, post="iron", seite="steel", boden="iron", band=(0.93,), riegel="steel")
    for k in range(4):
        for zz in (0.2, 0.62, 1.04):
            sphere(f"niet{k}{zz}", (RX[0] + 0.2 + 0.36 * k, RX[3] + 0.05, P + zz), 0.032, "gold", seg=8, olw=0, shadow=False)
    barrel_roof("dach", RX[0], RX[1] + 0.06, RX[2], RX[3], z - 0.02, 0.56, end="steel", hoop="steel", rim="iron", hr=0.05)
    for i, q in enumerate(((RX[1] + 0.05, RX[2] - 0.03), (RX[1] + 0.05, RX[3] + 0.03), (RX[0], RX[3] + 0.03))):
        lathe(f"helm{i}", (*q, z), [(0.13, 0), (0.12, 0.05), (0.07, 0.16), (0.02, 0.26), (0, 0.42)], "steel", n=14, olw=OLW_S * 1.1)
    kran("kran", (-0.92, 1.14, P), 2.2, (1, 0.12), 0.86, stammlast(0.5, 0.08), m="iron", seil="steel", eisen="steel", tief=0.62, gewicht="iron", steig=0.2)
    hof(P, band=(0.7,), kasten="iron", rand="steel"); fire("feuer", (0.36, 1.12, P), s=0.72); garden(P, [(1.16, 1.18, 0.46, "white")])


def lager_4():
    """Magie: Kristallpfosten, tuerkis leuchtende Kerne, ein Stammbuendel schwebt im Zauberring ueber dem Dach."""
    P = thema(4, S3); PAL["kern"] = ("#5FD6EE", (0.56, 0.74, 0.96), 0, False)
    z = regal(P, 7, 4, seite="stone:mauer", boden="stone_d", fuss="stone_d", riegel="gold")
    lathe("dach", (*RC, z), [(1.32, 0), (0.72, 0.36)], "roof:ziegel", n=4, a0=math.pi / 4, smooth=False, uv=("slope", z, z + 0.36, 0.15, None)); box("plattform", (*RC, z + 0.38), (1.1, 1.1, 0.09), "gold", bev=0.02, olw=OLW_S); torus("runenring", (*RC, z + 0.44), 0.36, 0.03, "glass_m", n=36, k=6, olw=OLW_S, shadow=False)
    m = Vector((*RC, z + 0.96))
    with fx_layer("buendel", "front", move=(0, -5), period=3.8, phase=0.0):
        for i, (dy, dz) in enumerate(((-0.24, -0.1), (0, -0.1), (0.24, -0.1), (-0.12, 0.1), (0.12, 0.1))):
            stamm(f"bs{i}", m + Vector((-0.36, dy, dz)), m + Vector((0.36, dy, dz)), 0.115, enden=(1,))
    zauberring("ring", m, 0.62, 0.036, "gold", n=4); PARTS.append(dict(at=m - Vector((0, 0, 0.2)), w=1.2, h=1.0, n=7, period=3.4, kind="mote", color="#A5F3FF"))
    spots = [(Vector((RX[1] + 0.05, RX[2] - 0.03, z + 0.34)), 1.1), (Vector((RX[1] + 0.05, RX[3] + 0.03, z + 0.34)), 1.1), (Vector((RX[0], RX[3] + 0.03, z + 0.34)), 1.0)]
    for i, (p, k) in enumerate(spots):
        cyl(f"ksockel{i}", (p.x, p.y, z), 0.11, 0.08, "gold", n=14, olw=OLW_S)
    schweb_kristalle(spots); hof(P, kasten="roof", rand="gold", stiel="gold", blatt="crystal")
    kristallbund("kb", (0.1, 1.14, P), 0.8, seed=3); kristallbund("kb2", (-0.86, 1.16, P), 0.6, seed=5); garden(P, [(1.16, 1.18, 0.46, "white")])


def lager_5():
    """Legendaer: weisse Saeulen mit Goldkapitellen, Walmdach mit Krone, Goldbaender, Banner."""
    P = thema(5, S3); band_m[0] = "gold"
    z = regal(P, 7, 5, post="stone", seite="stone:mauer", boden="gold", band=(0.93,), riegel="gold", rund="gold")
    hip_roof("dach", (*RC, z), 1.44, 1.94, 0.46, "roof", ridge=0.42, over=0.14, rows=2, cap="gold")
    cyl("kronsockel", (*RC, z + 0.32), 0.42, 0.18, "gold", n=26, olw=OLW_S); crown("krone", (*RC, z + 0.48), 0.42)
    PARTS.append(dict(at=Vector((*RC, z + 0.9)), w=1.5, h=1.1, n=6, period=4.2, kind="star", color="#FFE08A"))
    for i, u in enumerate((-0.68, -0.06)):
        banner_wall('y', RX[3] + 0.04, u, z - 0.26, w=0.3, h=0.62, name=f"ban{i}")
    hof(P, band=(0.7,), kasten="roof", rand="gold", stiel="roof", blatt="gold_l"); flag("fahne", (1.18, -1.14, P), 1.4, L=0.42, H=0.26, pole="gold"); garden(P, [(0.3, 1.16, 0.5, "white"), (-0.8, 1.16, 0.5, "white"), (1.18, 1.18, 0.42, "white")])


def lager_6():
    """Himmel: Marmorregal, ein Ballon hebt ein Stammbuendel auf die schwebende Vorratsinsel, Wolken."""
    P = thema(6, S3); band_m[0] = "gold"
    z = regal(P, 7, 4, post="white", seite="marble:quader", boden="gold", riegel="marble", rund="gold")
    box("deck", (*RC, z + 0.03), (1.6, 2.06, 0.08), "gold", bev=0.02, olw=OLW_S); hip_roof("dach", (*RC, z + 0.06), 1.36, 1.86, 0.3, "roof", ridge=0.5, over=0.08, rows=1, cap="gold")
    c = (RC[0], RC[1] - 0.2)
    cyl("strahlring", (*c, z + 0.3), 0.27, 0.1, "gold", n=26, olw=OLW_S); cyl("lichtsaeule", (*c, z + 0.38), 0.13, 0.5, "glass_m", n=16, olw=OLW_S, shadow=False)
    iz = z + 1.28
    with fx_layer("insel", "front", move=(0, -5), period=4.8, phase=0.0):
        schwebefels("insel", (*c, iz), 0.62, 0.6)
        stammstapel("ist", (c[0] + 0.08, c[1] + 0.06, iz + 0.05), rz=0, n=4, L=0.6, r=0.1, band=(0.75,)); tanne("itanne", (c[0] - 0.4, c[1] + 0.1, iz + 0.04), 0.66)
    b = Vector((-0.62, 1.0, z + 0.86))
    with fx_layer("ballon", "front", move=(0, -7), period=5.4, phase=0.4):
        lathe("huelle", b, [(0.06, -0.06), (0.2, 0.12), (0.3, 0.34), (0.27, 0.54), (0.14, 0.68), (0, 0.72)], "roof", n=24, fx=True); torus("huelle_g", b + Vector((0, 0, 0.34)), 0.302, 0.03, "gold", n=32, k=6, olw=OLW_S, fx=True)
        for i, (x, y) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
            rod(f"bseil{i}", b + Vector((x * 0.09, y * 0.09, 0.0)), b + Vector((x * 0.2, y * 0.08, -0.34)), 0.016, "seil", n=6, olw=OLW_S * 0.7)
        for i, (dy, dz) in enumerate(((-0.08, 0), (0.08, 0), (0, 0.13))):
            stamm(f"bstamm{i}", b + Vector((-0.27, dy, -0.46 + dz)), b + Vector((0.27, dy, -0.46 + dz)), 0.075, enden=(1,))
    PARTS.append(dict(at=Vector((*c, z + 0.6)), w=0.5, h=0.7, n=6, period=2.4, kind="mote", color="#C8FAFF"))
    wolken((*c, 0), ((-0.86, z + 0.62, 0.34, 5, 9.5, True), (-0.7, iz + 0.72, 0.3, 6, 12.0, False)))
    ORBITS.append(dict(c=Vector((*c, iz + 0.5)), u=Vector((1.0, 0, 0)), v=Vector((0, 1.0, 0.2)), n=2, period=8.5, r=0.16, color="#FFFFFF", kind="bird"))
    hof(P, band=(0.7,), kasten="roof", rand="gold", stiel="roof"); garden(P, [(0.2, 1.16, 0.5, "white"), (1.18, 1.18, 0.42, "white")])


def lager_7():
    """Sturm: wehrhafte Schieferscheune mit Zinnen, drei Blitzspulen, Gewitterwolken, Regen."""
    P = thema(7, S3); band_m[0] = "steel"
    z = regal(P, 7, 5, post="steel", seite="stone:mauer", boden="iron", band=(0.93,), riegel="steel", breite=0.15)
    box("deck", (*RC, z + 0.05), (1.62, 2.08, 0.12), "stone_d", bev=0.02); crenels_rect("zinne", RC, 1.62, 2.08, z + 0.1, "stone", mer=0.2, gap=0.15, h=0.18, d=0.15)
    box("sockel", (*RC, z + 0.2), (0.5, 0.5, 0.24), "steel", bev=0.03, olw=OLW_S); stab = coil("stab", (*RC, z + 0.3), 0.82, r=0.19, rings=3)
    e1 = coil("spule1", (RX[0] + 0.06, RX[3] - 0.04, z + 0.1), 0.56, r=0.13, rings=2); e2 = coil("spule2", (RX[1], RX[2] + 0.04, z + 0.1), 0.56, r=0.13, rings=2)
    gewitter((*RC, stab.z + 0.44), stab, (e2, e1), s=0.5, breit=0.52, regen=(2.4, 2.8))
    for i, u in enumerate((-0.76, -0.02)):
        window('y', RX[3] + 0.04, u, P + 0.86, 0.22, 0.42, frame="steel", glass="glass_m", arch=True, cross=False, name=f"sf{i}", vous="stone_d", key="glass_m")
    hof(P, band=(0.7,), kasten="iron", rand="steel"); lantern("laterne", (0.3, 1.16, P), h=0.5, glass="glass_m"); lantern("laterne2", (-0.9, 1.16, P), h=0.5, glass="glass_m")


def lager_8():
    """Sonne: Sandsteinhalle mit vier Zwiebeltuermchen, grosse Sonnenscheibe hinter dem Goldgiebel."""
    P = thema(8, S3); band_m[0] = "gold"
    z = regal(P, 7, 5, post="stone", seite="stone:mauer", boden="gold", band=(0.93,), riegel="gold", rund="gold")
    box("deck", (*RC, z + 0.05), (1.6, 2.06, 0.12), "stone", bev=0.02); crenels_rect("brust", RC, 1.6, 2.06, z + 0.1, "stone", mer=0.14, gap=0.12, h=0.14, d=0.12)
    for i, q in enumerate(((RX[1] + 0.05, RX[2] - 0.03), (RX[1] + 0.05, RX[3] + 0.03), (RX[0], RX[3] + 0.03), (RX[0], RX[2] - 0.03))):
        cyl(f"tt{i}", (*q, z + 0.08), 0.15, 0.26, "stone", n=18); cyl(f"ttk{i}", (*q, z + 0.32), 0.19, 0.06, "gold", n=18, olw=OLW_S); onion_k(f"ttz{i}", (*q, z + 0.36), 0.18, 0.4, m="roof")
    cyl("trommel", (*RC, z + 0.1), 0.46, 0.24, "roof", n=28); cyl("kranz", (*RC, z + 0.32), 0.52, 0.08, "gold", n=28, olw=OLW_S); dome("kuppel", (*RC, z + 0.38), 0.48, 0.5, "gold", n=32); cyl("kdorn", (*RC, z + 0.86), 0.03, 0.2, "gold", n=8, olw=OLW_S); sphere("kknauf", (*RC, z + 1.1), 0.07, "gold_l", seg=12, olw=OLW_S)
    sun_disc("sonne", Vector((*RC, z + 0.8)) - TO_CAM * 0.7, 0.62, spin=7.0); PARTS.append(dict(at=Vector((*RC, z + 0.8)), w=1.9, h=1.4, n=6, period=4.4, kind="star", color="#FFE38C"))
    for i, u in enumerate((-0.68, -0.06)):
        banner_wall('y', RX[3] + 0.04, u, z - 0.26, w=0.3, h=0.62, name=f"ban{i}")
    hof(P, band=(0.7,), kasten="roof", rand="gold", stiel="roof", blatt="gold_l"); fire("feuer", (0.32, 1.14, P), s=0.72, bowl="gold"); garden(P, [(-0.8, 1.16, 0.5, "flower"), (1.18, 1.18, 0.42, "flower")])


def lager_9():
    """Kosmos: rundes Sternentor voller Staemme, Goldring, Sternenkuppel, schwebender Planet, Mond."""
    P = thema(9, S3); band_m[0] = "gold"
    x0, x1 = -0.86, 0.3; cy = -0.08; R = 0.92; r = 0.118; zc = P + 0.16 + R
    FOOT.append((x0 - 0.1, x1 + 0.1, cy - R, cy + R))
    box("wiege", ((x0 + x1) / 2, cy, P + 0.14), (x1 - x0 + 0.24, 1.36, 0.28), "stone:mauer", bev=0.03); box("wiege_g", ((x0 + x1) / 2, cy, P + 0.29), (x1 - x0 + 0.3, 1.42, 0.07), "gold", bev=0.02, olw=OLW_S)
    rod("trommel", (x0, cy, zc), (x1 - 0.04, cy, zc), R, "dome", n=44)
    k = 0
    for ring, n in ((0, 1), (1, 6), (2, 12), (3, 18)):
        for i in range(n):
            a = 2 * math.pi * i / max(1, n) + 0.26 * ring; d = ring * r * 2.06
            y, zz = cy + d * math.cos(a), zc + d * math.sin(a); v = 0.03 * (k % 3); k += 1
            stamm(f"h{ring}{i}", (x1 - 0.3, y, zz), (x1 + 0.02 + v, y, zz), r, enden=(1,))
    torus("tor", (x1, cy, zc), R * 0.99, 0.1, "gold", n=48, k=10, rot=(0, 90, 0), olw=OLW)
    for i in range(8):
        a = math.pi * i / 4 + math.pi / 8
        sphere(f"torstein{i}", (x1 + 0.09, cy + R * math.cos(a), zc + R * math.sin(a)), 0.065, "crystal" if i % 2 else "planet", seg=12, olw=OLW_S, shadow=False)
    for i, (az, zz, q) in enumerate(((0.3, 0.6, 0.12), (0.62, 0.86, 0.09), (0.1, 0.96, 0.08), (0.5, 0.3, 0.08), (0.84, 0.5, 0.07))):    # Goldsterne auf der Trommel
        a = math.radians(18 + 62 * zz)
        p = Vector((x0 + (x1 - x0) * (1 - az) - 0.04, cy + R * math.cos(a), zc + R * math.sin(a))); n_ = Vector((0, math.cos(a), math.sin(a))); u = Vector((-1, 0, 0))
        prism(f"tstern{i}", p, u, n_.cross(u) * -1, n_, star_pts(q, q * 0.38, 4, 90), 0.02, "gold_l", olw=0, shadow=False)
    zt = zc + R; m = Vector((-0.3, cy, zt + 0.52)); cyl("psockel", (-0.3, cy, zt - 0.06), 0.24, 0.12, "gold", n=22, olw=OLW_S)
    planet("planet", m, 0.33); mond(m - TO_CAM * 0.6 + R_SCR * 0.66 + Vector((0, 0, 0.48)), 0.27)
    PARTS.append(dict(at=m, w=2.0, h=1.4, n=6, period=4.4, kind="star", color="#E3D8FF")); PARTS.append(dict(at=m + Vector((0, 0, 0.3)), w=2.2, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF"))
    hof(P, band=(0.7,), kasten="dome", rand="gold", stiel="gold", blatt="planet"); kristallbund("kb", (-0.5, 1.12, P), 0.8, m="planet", glow="#B9A6FF", seed=3); garden(P, [(0.2, 1.16, 0.5, "white"), (1.18, 1.18, 0.42, "white")])


def lager_10():
    """Goettlich: Marmortempel, weisse Staemme mit Goldkern, Giebel mit Kristall, Fluegel, Heiligenschein, Kristallkrone."""
    P = thema(10, S3); band_m[0] = "gold"
    z = regal(P, 7, 5, post="white", seite="marble:quader", boden="gold", band=(0.93,), riegel="gold", rund="gold", breite=0.14)
    cx, cy = RC
    prism("giebel", (RX[0] - 0.06, cy, z), (0, 1, 0), (0, 0, 1), (1, 0, 0), [(-1.12, 0), (1.12, 0), (0, 0.56)], RX[1] - RX[0] + 0.28, "roof", olw=OLW)
    prism("giebelf", (RX[1] + 0.2, cy, z + 0.05), (0, 1, 0), (0, 0, 1), (1, 0, 0), [(-0.9, 0), (0.9, 0), (0, 0.42)], 0.05, "marble", olw=OLW_S)
    for sg in (-1, 1):
        rod(f"ortgang{sg}", (RX[1] + 0.24, cy + sg * 1.12, z + 0.02), (RX[1] + 0.24, cy, z + 0.58), 0.05, "gold", n=8, olw=OLW_S)
    crystal("giebelk", (RX[1] + 0.27, cy, z + 0.17), 0.11, 0.1, 0.2, shadow=False); GLOWS.append(dict(at=Vector((RX[1] + 0.36, cy, z + 0.2)), r=0.42, color="#BFF4FF"))
    c = (cx, cy); cyl("ksockel", (*c, z + 0.36), 0.36, 0.26, "gold", n=26, olw=OLW_S * 1.2)
    goettlich(c, z + 0.62, z + 0.6, off=0.44, span=1.06, k=0.8, schein=0.44)
    for i, u in enumerate((-0.68, -0.06)):
        window('y', RX[3] + 0.04, u, P + 0.72, 0.21, 0.6, frame="gold", glass="glass_m", arch=True, cross=False, name=f"sf{i}")
    hof(P, band=(0.7,), kasten="marble", rand="gold", stiel="gold", blatt="crystal"); kristallbund("kb", (0.3, 1.14, P), 0.7, glow="#BFF4FF", seed=3); garden(P, [(-0.8, 1.16, 0.5, "white"), (1.18, 1.18, 0.42, "white")])


BUILD = {
    "lumber_camp": dict(slug="lumber-camp", half=1.5, h=lambda L: 2.9 + 0.28 * (L - 1),   # Rathaus 4,0 .. 7,8
                        fn={1: camp_1, 2: camp_2, 3: camp_3, 4: camp_4, 5: camp_5, 6: camp_6, 7: camp_7, 8: camp_8, 9: camp_9, 10: camp_10}),
    "storage_wood": dict(slug="storage-wood", half=1.5, h=lambda L: 2.9 + 0.27 * (L - 1),
                         fn={1: lager_1, 2: lager_2, 3: lager_3, 4: lager_4, 5: lager_5, 6: lager_6, 7: lager_7, 8: lager_8, 9: lager_9, 10: lager_10}),
}

if __name__ == "__main__":
    bauen(BUILD)
