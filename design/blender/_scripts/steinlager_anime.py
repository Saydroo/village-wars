"""Menschen-Steinlager im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python steinlager_anime.py -- storage_stone <stufen> <out_dir> [res] [tag] [nur_ebene]

Erkennungszeichen: ummauerter Hof mit vier Eckpfeilern, darin sauber geschichtete Steinbloecke, Portalkran mit
pendelndem Block. Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
"""
import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import town_hall_anime as T
from wirtschaft_teile import *

S3 = 2.72
HF = (-1.12, 0.52, -1.12, 1.0)                             # Hof (x0, x1, y0, y1)
HC = ((HF[0] + HF[1]) / 2, (HF[2] + HF[3]) / 2)
ECKEN = ((HF[0], HF[2]), (HF[1], HF[2]), (HF[1], HF[3]), (HF[0], HF[3]))   # hinten, links, vorn, rechts
BS = (0.34, 0.355, 0.25)


def hof(P, h=0.8, wand="stone:mauer", kante="stone_d", boden="stone_d", rand=0.16):
    """Zwei hohe Rueckwaende, vorn nur eine niedrige Schwelle: so bleiben die Bloecke sichtbar."""
    x0, x1, y0, y1 = HF
    FOOT.append(HF)
    box("hboden", (*HC, P + 0.03), (x1 - x0, y1 - y0, 0.06), boden, bev=0.01, olw=OLW_S)
    box("hw_x", (x0, HC[1], P + h / 2), (0.14, y1 - y0, h), wand, bev=0.02); box("hw_y", (HC[0], y0, P + h / 2), (x1 - x0, 0.14, h), wand, bev=0.02)
    box("hk_x", (x0, HC[1], P + h), (0.2, y1 - y0, 0.08), kante, bev=0.015, olw=OLW_S); box("hk_y", (HC[0], y0, P + h), (x1 - x0, 0.2, 0.08), kante, bev=0.015, olw=OLW_S)
    if rand:
        box("hs_x", (x1, HC[1], P + rand / 2), (0.12, y1 - y0, rand), kante, bev=0.015, olw=OLW_S); box("hs_y", (HC[0], y1, P + rand / 2), (x1 - x0, 0.12, rand), kante, bev=0.015, olw=OLW_S)


def pfeiler(P, h, m, b=0.26, kapp="roof", kh=0.3, band="stone_d", rund=False, nur=(0, 1, 2, 3), knauf="gold", art="zelt"):
    """Eckpfeiler mit blauer Haube; gibt die Haubenspitzen zurueck."""
    spitzen = []
    for i in nur:
        q = ECKEN[i]
        FOOT.append((q[0] - b / 2, q[0] + b / 2, q[1] - b / 2, q[1] + b / 2))
        if rund:
            cyl(f"pf{i}", (*q, P), b * 0.56, h, m, n=20); cyl(f"pfb{i}", (*q, P + h - 0.06), b * 0.68, 0.09, band, n=20, olw=OLW_S)
        else:
            box(f"pf{i}", (*q, P + h / 2), (b, b, h), m, bev=0.02); box(f"pfb{i}", (*q, P + h - 0.02), (b + 0.08, b + 0.08, 0.09), band, bev=0.015, olw=OLW_S)
        if kapp and art == "zelt":
            n = 20 if rund else 4
            lathe(f"pfk{i}", (*q, P + h + 0.02), [(b * (0.8 if rund else 0.96), 0), (0, kh)], kapp, n=n, a0=0 if rund else math.pi / 4, smooth=rund, olw=OLW)
            if knauf:
                sphere(f"pfn{i}", (*q, P + h + 0.02 + kh), 0.05, knauf, seg=10, olw=OLW_S)
        spitzen.append(Vector((*q, P + h + 0.04 + (kh if kapp else 0))))
    return spitzen


def stapel(P, nz=3, kante=None, weg=None, name="lager"):
    """Blockreihen im Hof, nach vorn stufenweise abgebaut."""
    if weg is None:
        weg = [(3, j, nz - 1) for j in range(5)] + [(2, j, nz - 1) for j in (3, 4)] + [(3, j, nz - 2) for j in (3, 4)] + [(i, 4, nz - 1) for i in range(4)]
    return blockstapel(name, (HC[0] + 0.02, HC[1] + 0.02, P + 0.06), 4, 5, nz, s=BS, pyr=False, kante=kante, weg=weg)


def portalkran(P, h, m="wood_d", eisen="iron", seil="seil", last=None, tief=0.62, x=-0.42, streben=True, dicke=0.12, balken=None, u=0.28):
    """Portalkran quer ueber dem Hof: zwei Stuetzen, Balken, Laufkatze, pendelnder Block; gibt die Katze zurueck."""
    ya, yb = HF[2] - 0.02, HF[3] + 0.14
    for i, y in enumerate((ya, yb)):
        box(f"kst{i}", (x, y, P + h / 2), (dicke, dicke, h), m, bev=0.02, olw=OLW_S * 1.2); box(f"ksf{i}", (x, y, P + 0.05), (dicke + 0.12, dicke + 0.1, 0.1), eisen, bev=0.015, olw=OLW_S)
        if streben:
            s_ = 1 if i == 0 else -1
            rod(f"kss{i}", (x, y, P + h * 0.72), (x, y + s_ * 0.36, P + h), dicke * 0.36, m, n=8, olw=OLW_S)
    box("kbalken", (x, (ya + yb) / 2, P + h + 0.05), (dicke + 0.03, yb - ya + 0.24, 0.14), balken or m, bev=0.02, olw=OLW_S * 1.2)
    k = Vector((x, HC[1] + u, P + h - 0.02))
    box("katze", k + Vector((0, 0, 0.07)), (dicke + 0.12, 0.26, 0.2), eisen, bev=0.02, olw=OLW_S)
    p = k - Vector((0, 0, tief))
    with fx_layer("kran_last", "front_cut", swing=3.0, period=3.6, pivot=k):
        rod("kran_seil", k, p, 0.022, seil, n=6, olw=OLW_S * 0.8)
        (last or blocklast(0.32, seil=seil, haken=eisen))(p)
    return k


def hammer(name, c, kipp=18, stiel="wood", kopf="steel", s=1.0):
    """Schwerer Steinmetzhammer, lehnt am Block."""
    with vorn(c, "cam", s=s, kipp=kipp):
        cyl(name + "_stiel", (0, 0, 0), 0.03, 0.5, stiel, n=8, olw=OLW_S * 0.8); box(name + "_kopf", (0, 0, 0.5), (0.3, 0.13, 0.15), kopf, bev=0.02, olw=OLW_S)


def vorplatz(P, kasten="wood:planken", rand="iron", kante=None, rad="iron", kopf="steel", stiel="wood", ny=2):
    lore("lore", (1.02, -0.62, P + 0.02), rz=-4, s=0.94, kasten=kasten, rand=rand, rad=rad, inhalt="stein")
    blockstapel("vor", (1.02, 0.5, P), 1, ny, 2, s=(0.28, 0.28, 0.2), rz=5, kante=kante); hammer("hammer", (1.16, 0.06, P), stiel=stiel, kopf=kopf)


def stein_1():
    """Holz: Bretterhof mit blauen Schindelhauben auf den Pfosten, hoelzerner Portalkran, Laterne."""
    P = thema(1, S3)
    hof(P, h=0.72, wand="wood:planken", kante="wood_d", boden="erde", rand=0.12); pfeiler(P, 0.96, "wood_d", b=0.2, band="wood", knauf=None, kh=0.24)
    stapel(P, 2); portalkran(P, 1.72, tief=0.52); vorplatz(P)
    lantern("laterne", (0.46, 1.2, P), h=0.5); barrel("fass", (-0.02, 1.2, P), r=0.1, h=0.25); tanne("tanne", (-1.14, 1.2, P), 0.5); garden(P, [(1.18, 1.16, 0.46, "flower")])


def stein_2():
    """Stein: gemauerter Hof mit Rundtuermchen, Wiegehaus mit Uhr und rauchendem Kamin."""
    P = thema(2, S3)
    hof(P, h=0.86); pfeiler(P, 1.06, wallmat("stone", TOWER_PAT), b=0.3, rund=True, kh=0.4, nur=(1, 2, 3), knauf="gold")
    stapel(P, 3, weg=[(i, j, k) for i in range(4) for j in range(5) for k in range(3) if (i < 2 and j > 1) or (k == 2 and (i == 3 or j > 3)) or (k == 1 and i == 3 and j > 2)])
    zt = hall("haus", -1.08, -0.4, 0.04, 0.92, P + 0.04, 1.02, "plaster", base_h=0.3)
    pl = gable_roof("hdach", (-0.74, 0.48, zt - 0.02), 0.68, 0.88, 0.56, "roof", axis='y', over=0.12, rows=2, gable="plaster", verge="wood_d", cap="roof_l")
    small_clock("uhr", 'y', pl, -0.74, zt + 0.16, 0.16); window('y', 0.92, -0.74, P + 0.62, 0.28, 0.3, frame="wood_d", shutters="flag", name="hf")
    k = (-0.92, 0.24); box("kamin", (*k, zt + 0.5), (0.19, 0.19, 0.8), wallmat("stone_d", TOWER_PAT), bev=0.02); box("kamin_top", (*k, zt + 0.9), (0.27, 0.27, 0.07), "stone", olw=OLW_S); SMOKE.append(Vector((*k, zt + 0.98)))
    kran("kran", (-0.92, -0.86, P + 0.06), 2.1, (1, 0.05), 0.92, blocklast(0.32), tief=0.6, steig=0.22)
    vorplatz(P); lantern("laterne", (0.1, 1.2, P), h=0.5); garden(P, [(1.18, 1.16, 0.46, "flower"), (-0.62, 1.2, 0.46, "white")])


def stein_3():
    """Metall: Stahlpfeiler mit Spitzhelmen, schwerer Stahlkran mit Zahnraedern, Bloecke mit Stahlbaendern."""
    P = thema(3, S3)
    hof(P, h=0.86, kante="steel"); sp = pfeiler(P, 1.06, "stone:mauer", b=0.28, band="iron", kapp=None)
    for i, q in enumerate(sp):
        lathe(f"helm{i}", q, [(0.2, 0), (0.19, 0.06), (0.12, 0.2), (0.03, 0.3), (0, 0.48)], "steel", n=16, olw=OLW_S * 1.2)
    stapel(P, 3, kante="steel")
    k = portalkran(P, 2.1, m="iron", eisen="steel", seil="steel", balken="steel", dicke=0.15, last=blocklast(0.36, seil="iron", haken="iron"), tief=0.56)
    zahnrad("rad0", k + CAMD * 0.3 + Vector((0, 0, 0.2)) - R_SCR * 0.36, R=0.25, m="gold", nabe="iron", z=10, spin=20); zahnrad("rad1", k + CAMD * 0.32 + Vector((0, 0, 0.02)) + R_SCR * 0.02, R=0.16, m="kupfer", nabe="iron", z=8, spin=-28)
    vorplatz(P, kasten="iron", rand="steel", kante="steel"); fire("feuer", (0.1, 1.22, P), s=0.66); garden(P, [(1.18, 1.16, 0.46, "white")])


def stein_4():
    """Magie: Runensaeule hebt Bloecke im Zauberring, Kristalle schweben ueber den Eckpfeilern."""
    P = thema(4, S3)
    hof(P, h=0.8); sp = pfeiler(P, 1.0, "stone:mauer", b=0.27, band="gold", kapp=None)
    schweb_kristalle([(q + Vector((0, 0, 0.32)), 1.15) for q in sp[1:]])
    zt = stapel(P, 2); c = (-0.42, -0.2)
    torus("runenring", (*c, zt + 0.02), 0.42, 0.035, "glass_m", n=36, k=6, olw=OLW_S, shadow=False); GLOWS.append(dict(at=Vector((*c, zt + 0.1)), r=0.7, color="#8DEBFF"))
    for i, (dz, s_, rz, dx) in enumerate(((0.5, 0.46, 14, 0.0), (1.08, 0.38, -20, 0.05), (1.56, 0.28, 32, -0.03))):
        p = Vector((c[0] + dx, c[1], zt + dz))
        with fx_layer(f"heb{i}", "front", move=(0, -4 - i), period=3.4 + 0.4 * i, phase=0.22 * i):
            box(f"hb{i}", p, (s_, s_, s_ * 0.78), ("block_l", "block", "block_l")[i], bev=0.03, rz=rz)
            with vorn(p + CAMD * s_ * 0.86):
                platte(f"hbr{i}", star_pts(s_ * 0.26, s_ * 0.1, 4, 90), 0.02, "glass_m", olw=0, shadow=False)
    zauberring("ring", (*c, zt + 1.08), 0.56, 0.038, "gold", n=4)
    PARTS.append(dict(at=Vector((*c, zt + 0.7)), w=1.0, h=1.3, n=8, period=2.8, kind="mote", color="#A5F3FF"))
    vorplatz(P, kasten="roof", rand="gold", kopf="crystal", stiel="gold"); kristallbund("kb0", (-0.1, 1.2, P), 0.8, seed=3); kristallbund("kb1", (1.16, 1.14, P), 0.7, seed=5); garden(P, [(-0.74, 1.2, 0.46, "white")])


def stein_5():
    """Legendaer: weisse Pfeiler mit Goldhauben und Bannern, Bloecke mit Goldkanten, Krone auf dem blauen Prunkpodest."""
    P = thema(5, S3)
    hof(P, h=0.9, kante="gold", boden="stone"); pfeiler(P, 1.24, "stone:mauer", b=0.3, band="gold", kh=0.34, nur=(1, 2, 3))
    zt = stapel(P, 3, kante="gold"); c = (-0.52, -0.3)
    cyl("podest_f", (*c, zt - 0.02), 0.46, 0.1, "gold", n=26, olw=OLW_S); cyl("podest", (*c, zt + 0.06), 0.38, 0.3, "roof", n=26); cyl("podest_k", (*c, zt + 0.34), 0.44, 0.08, "gold", n=26, olw=OLW_S); crown("krone", (*c, zt + 0.42), 0.44)
    PARTS.append(dict(at=Vector((*c, zt + 0.8)), w=1.5, h=1.1, n=6, period=4.2, kind="star", color="#FFE08A"))
    b = 0.15
    for i in (1, 2):
        q = ECKEN[i]; banner_wall('x', q[0] + b, q[1], P + 1.08, w=0.24, h=0.62, name=f"banx{i}")
    for i in (2, 3):
        q = ECKEN[i]; banner_wall('y', q[1] + b, q[0], P + 1.08, w=0.24, h=0.62, name=f"bany{i}")
    vorplatz(P, kasten="roof", rand="gold", rad="gold", kante="gold", kopf="gold_l", stiel="roof"); garden(P, [(-0.32, 1.2, 0.5, "white"), (1.18, 1.16, 0.46, "white")])


def stein_6():
    """Himmel: die Blockpyramide schwebt auf einer Insel ueber dem Marmorhof, Lichtsaeule, Wolken, Voegel."""
    P = thema(6, S3)
    hof(P, h=0.72, wand="marble:quader", kante="gold", boden="marble"); pfeiler(P, 1.02, "marble", b=0.28, band="gold", rund=True, kh=0.38)
    zt = stapel(P, 2); c = (-0.42, -0.3)
    cyl("strahlring", (*c, zt - 0.02), 0.32, 0.1, "gold", n=26, olw=OLW_S); cyl("lichtsaeule", (*c, zt + 0.06), 0.16, 0.82, "glass_m", n=16, olw=OLW_S, shadow=False)
    iz = zt + 1.38
    with fx_layer("insel", "front", move=(0, -5), period=4.8, phase=0.0):
        schwebefels("insel", (*c, iz), 0.74, 0.72)
        z2 = blockstapel("ist", (c[0], c[1], iz + 0.05), 3, 3, 3, s=(0.27, 0.27, 0.2)); lathe("ispitze", (*c, z2), [(0.17, 0), (0, 0.2)], "gold", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S)
    PARTS.append(dict(at=Vector((*c, zt + 0.4)), w=0.5, h=0.8, n=6, period=2.4, kind="mote", color="#C8FAFF"))
    wolken((*c, 0), ((-0.9, zt + 1.22, 0.34, 5, 9.5, True), (0.92, zt + 1.08, 0.34, -5, 11.0, True), (0.8, iz + 0.72, 0.32, -6, 12.0, False)))
    ORBITS.append(dict(c=Vector((*c, iz + 0.6)), u=Vector((1.0, 0, 0)), v=Vector((0, 1.0, 0.2)), n=2, period=8.5, r=0.16, color="#FFFFFF", kind="bird"))
    vorplatz(P, kasten="roof", rand="gold", kopf="gold_l", stiel="roof"); garden(P, [(-0.32, 1.2, 0.5, "white"), (1.18, 1.16, 0.46, "white")])


def stein_7():
    """Sturm: Schieferbastion, Blitzspulen auf allen Pfeilern laden den grossen Runenblock, Gewitter."""
    P = thema(7, S3)
    hof(P, h=0.9, kante="steel", boden="iron"); sp = pfeiler(P, 1.08, "stone:mauer", b=0.3, band="steel", kapp=None)
    e = [coil(f"spule{i}", q, 0.62, r=0.14, rings=3) for i, q in enumerate(sp) if i]
    zt = stapel(P, 3); c = (-0.5, -0.36)
    box("sockel", (*c, zt + 0.07), (0.62, 0.62, 0.14), "steel", bev=0.03); fels("runenblock", (*c, zt + 0.12), 0.34, 0.62, seed=44, oben=0.86, ton="block")
    with vorn(Vector((*c, zt + 0.44)) + CAMD * 0.36):
        platte("blitz", [(0.07, 0.22), (-0.13, -0.04), (-0.02, -0.02), (-0.07, -0.24), (0.14, 0.05), (0.02, 0.03)], 0.03, "glass_m", olw=OLW_S * 0.7, shadow=False)
    stab = coil("stab", (*c, zt + 0.7), 0.66, r=0.16, rings=2)
    ARCS.append(dict(at=Vector((*c, zt + 0.5)) + CAMD * 0.4, r=0.5, color="#C9F6FF")); GLOWS.append(dict(at=Vector((*c, zt + 0.46)) + CAMD * 0.4, r=0.6, color="#8DEBFF"))
    gewitter((*c, stab.z + 0.44), stab, (e[0], e[2]), s=0.5, breit=0.52, regen=(2.4, 2.8))
    vorplatz(P, kasten="iron", rand="steel"); lantern("laterne", (-0.1, 1.22, P), h=0.48, glass="glass_m"); lantern("laterne2", (1.18, 1.12, P), h=0.46, glass="glass_m")


def stein_8():
    """Sonne: Stufenpyramide mit Goldtempel und Zwiebelkuppel vor der Sonnenscheibe, vier Obelisken."""
    P = thema(8, S3)
    x0, x1, y0, y1 = HF; FOOT.append(HF)
    box("hboden", (*HC, P + 0.03), (x1 - x0 + 0.1, y1 - y0 + 0.1, 0.06), "stone_d", bev=0.01, olw=OLW_S)
    for i, q in enumerate(ECKEN):
        FOOT.append((q[0] - 0.15, q[0] + 0.15, q[1] - 0.15, q[1] + 0.15))
        box(f"obf{i}", (*q, P + 0.1), (0.3, 0.3, 0.2), "roof", bev=0.02, olw=OLW_S); box(f"obg{i}", (*q, P + 0.22), (0.34, 0.34, 0.06), "gold", olw=OLW_S)
        lathe(f"ob{i}", (*q, P + 0.25), [(0.16, 0), (0.105, 0.86)], "stone", n=4, a0=math.pi / 4, smooth=False); lathe(f"obs{i}", (*q, P + 1.11), [(0.12, 0), (0, 0.2)], "gold", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S)
    c = (HC[0], HC[1]); z = blockstapel("pyr", (*c, P + 0.06), 5, 5, 4, s=(0.27, 0.32, 0.24))
    box("tpl_b", (*c, z + 0.03), (0.66, 0.76, 0.1), "gold", bev=0.02, olw=OLW_S); saeulen("tpl", [(c[0] + sx * 0.23, c[1] + sy * 0.27) for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1))], z + 0.07, 0.42, r=0.05, m="stone")
    crystal("tpl_k", (*c, z + 0.26), 0.12, 0.14, 0.2, m="sun_l", shadow=False); GLOWS.append(dict(at=Vector((*c, z + 0.28)) + TO_CAM * 0.3, r=0.5, color="#FFD978"))
    box("tpl_d", (*c, z + 0.52), (0.68, 0.76, 0.09), "gold", bev=0.02, olw=OLW_S); onion_k("tpl_z", (*c, z + 0.57), 0.31, 0.56, m="roof")
    sun_disc("sonne", Vector((*c, z + 0.66)) - TO_CAM * 0.7, 0.6, spin=7.0); PARTS.append(dict(at=Vector((*c, z + 0.6)), w=1.9, h=1.4, n=6, period=4.4, kind="star", color="#FFE38C"))
    vorplatz(P, kasten="roof", rand="gold", rad="gold", kopf="gold_l", stiel="roof"); fire("feuer", (-0.3, 1.22, P), s=0.66, bowl="gold"); garden(P, [(1.18, 1.16, 0.46, "flower")])


def stein_9():
    """Kosmos: hoher Monolith mit Sternbild im goldenen Planetenring, Sternenkuppeln auf den Pfeilern, Mond."""
    P = thema(9, S3)
    hof(P, h=0.84, kante="gold", boden="dome"); sp = pfeiler(P, 1.06, "stone:mauer", b=0.3, band="gold", kapp=None, rund=True)
    for i, q in enumerate(sp):
        dome(f"pk{i}", q, 0.2, 0.22, "dome", n=20); cyl(f"pkd{i}", q + Vector((0, 0, 0.18)), 0.02, 0.12, "gold", n=8, olw=OLW_S); sphere(f"pkn{i}", q + Vector((0, 0, 0.34)), 0.055, "gold_l", seg=10, olw=OLW_S)
    zt = stapel(P, 2); c = (-0.46, -0.3)
    box("ms", (*c, zt + 0.06), (0.62, 0.7, 0.14), "gold", bev=0.02, olw=OLW_S)
    m = Vector((*c, zt + 0.98))
    with fx_layer("monolith", "front", move=(0, -4), period=5.0, phase=0.1):
        lathe("mono", (*c, zt + 0.3), [(0.0, -0.1), (0.3, 0.1), (0.34, 1.02), (0.0, 1.36)], "dome", n=6, a0=math.pi / 6, smooth=False)
        for i, (du, dv, q) in enumerate(((-0.1, 0.34, 0.09), (0.08, 0.12, 0.12), (-0.08, -0.16, 0.08), (0.1, -0.36, 0.07))):
            with vorn(m + CAMD * 0.36 + R_SCR * du + Vector((0, 0, dv))):
                platte(f"mst{i}", star_pts(q, q * 0.4, 4, 90), 0.02, "gold_l", olw=0, shadow=False)
    zauberring("ring", m, 0.66, 0.045, "gold", tilt=(20, -14, 0), n=3, farbe="#FFE9A6", move=-3)
    ORBITS.append(dict(c=m, u=Vector((0.86, 0, 0.1)), v=Vector((0, 0.86, -0.1)), n=1, period=8.0, r=0.11, color="#5DA8FF", kind="ball"))
    mond(m - TO_CAM * 0.6 + R_SCR * 0.72 + Vector((0, 0, 0.6)), 0.27); GLOWS.append(dict(at=Vector((*c, zt + 0.2)), r=0.6, color="#B9A6FF"))
    PARTS.append(dict(at=m, w=1.9, h=1.4, n=6, period=4.4, kind="star", color="#E3D8FF")); PARTS.append(dict(at=m + Vector((0, 0, 0.5)), w=2.2, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF"))
    vorplatz(P, kasten="dome", rand="gold", kopf="planet", stiel="gold"); kristallbund("kb", (-0.2, 1.2, P), 0.75, m="planet", glow="#B9A6FF", seed=3); garden(P, [(1.18, 1.16, 0.46, "white")])


def stein_10():
    """Goettlich: Marmortempel ueber goldgefassten Bloecken, blaues Dach, Fluegel, Heiligenschein, Kristallkrone."""
    P = thema(10, S3)
    x0, x1, y0, y1 = HF; FOOT.append(HF)
    box("hboden", (*HC, P + 0.05), (x1 - x0 + 0.24, y1 - y0 + 0.24, 0.1), "gold", bev=0.02, olw=OLW_S)
    stapel(P + 0.06, 3, kante="gold")
    h = 1.36; orte = list(ECKEN) + [(HC[0], y1), (x1, HC[1]), (x0, HC[1]), (HC[0], y0)]
    saeulen("sl", orte, P + 0.1, h, r=0.085, m="white")
    zt = P + 0.1 + h
    box("gebaelk", (*HC, zt + 0.07), (x1 - x0 + 0.28, y1 - y0 + 0.28, 0.16), "marble", bev=0.02); box("gebaelk_g", (*HC, zt + 0.17), (x1 - x0 + 0.34, y1 - y0 + 0.34, 0.06), "gold", olw=OLW_S)
    hip_roof("dach", (*HC, zt + 0.2), x1 - x0 + 0.1, y1 - y0 + 0.1, 0.4, "roof", ridge=0.42, over=0.08, rows=2, cap="gold")
    for face, plane, u in (('x', x1 + 0.15, HC[1]), ('y', y1 + 0.15, HC[0])):
        fprism(f"tafel{face}", face, plane, [(u + a, zt + 0.07 + b) for a, b in star_pts(0.1, 0.045, 4, 90)], 0.02, "gold_l", olw=0, shadow=False)
    cyl("ksockel", (*HC, zt + 0.46), 0.36, 0.24, "gold", n=26, olw=OLW_S * 1.2)
    goettlich(HC, zt + 0.7, zt + 0.68, off=0.44, span=1.06, k=0.8, schein=0.44)
    vorplatz(P, kasten="marble", rand="gold", rad="gold", kante="gold", kopf="crystal", stiel="gold"); kristallbund("kb", (1.16, 1.14, P), 0.7, glow="#BFF4FF", seed=5); garden(P, [(-0.4, 1.24, 0.42, "white")])


BUILD = {
    "storage_stone": dict(slug="storage-stone", half=1.5, h=lambda L: 2.85 + 0.27 * (L - 1),   # Rathaus 4,0 .. 7,8
                          fn={1: stein_1, 2: stein_2, 3: stein_3, 4: stein_4, 5: stein_5, 6: stein_6, 7: stein_7, 8: stein_8, 9: stein_9, 10: stein_10}),
}

if __name__ == "__main__":
    bauen(BUILD)
