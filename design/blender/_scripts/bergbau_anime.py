"""Menschen-Goldmine und -Steinbruch im Anime-Look, je 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python bergbau_anime.py -- gold_mine|quarry <stufen> <out_dir> [res] [tag] [nur_ebene]

Goldmine: Felsberg mit Goldadern, Stolleneingang, Gleis mit Lore und Foerderturm mit drehendem Rad.
Steinbruch: Abbauterrassen mit Schnittkanten, Drehkran mit pendelndem Block, behauene Steinbloecke.
Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
"""
import os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import town_hall_anime as T
from wirtschaft_teile import *

S3 = 2.72                                                  # Sockel der 3 x 3-Gebaeude
BERG = ((-0.55, -0.52, 0.74, 1.9, 3), (0.12, -0.74, 0.56, 1.25, 5), (-0.82, 0.2, 0.54, 1.3, 8), (-0.2, -0.12, 0.58, 1.3, 11), (0.66, -0.98, 0.34, 0.62, 14), (-1.02, 0.78, 0.3, 0.5, 17))
ADERN = ((-0.62, 0.86, 1.0), (0.12, 1.42, 1.25), (0.5, 1.02, 1.0), (-0.24, 1.7, 0.9), (-0.9, 0.42, 0.8))
UY = -0.05                                                 # Stollenachse
PX = 0.42                                                  # Vorderkante des Eingangs


def berge(P, k):
    """Der Berg waechst mit der Stufe (k = Hoehenfaktor); gibt (Gipfelhoehe, Adern) zurueck."""
    berg("berg", [(x, y, r, h * k, sd) for x, y, r, h, sd in BERG], P)
    return P + 1.9 * k * 0.88, tuple((du, z * k, q) for du, z, q in ADERN)


# ---------------------------------------------------------------- Goldmine
def vorbau(P, m, b=0.94, h=0.98, dach=None, sims=None):
    """Eingangsbau vor dem Berg (Flaeche x = PX)."""
    box("vorbau", (PX - 0.3, UY, P + h / 2), (0.6, b, h), m, bev=0.03)
    if sims:
        box("vorbau_sims", (PX - 0.3, UY, P + h), (0.68, b + 0.1, 0.1), sims, bev=0.02, olw=OLW_S)
    if dach:
        gable_roof("vordach", (PX - 0.3, UY, P + h - 0.02), 0.6, b, 0.42, dach, axis='x', over=0.1, rows=2, gable="plaster", verge="wood_d")
    FOOT.append((PX - 0.6, PX, UY - b / 2, UY + b / 2))


def abraum(P, rz=0, stein=False):
    """Goldhaufen und Saecke rechts vorn."""
    heap("haufen", (0.5, 0.98, P), 0.3, 0.3, seed=4, n=18, gems=2, bars=1, tw=2)


def mine_1():
    """Holz: brauner Fels, Bohlenvorbau mit Holzausbau, Foerdergeruest mit Dach, Holzlore."""
    P = thema(1, S3); farbe("fels", "#A08C7A", (0.62, 0.56, 0.78))
    gz, ad = berge(P, 1.1); ader("ader", ad)
    vorbau(P, "wood:planken", h=1.1)
    for u in (-0.47, 0.37):
        box("eckb", (PX - 0.02, UY + u + 0.05, P + 0.55), (0.12, 0.12, 1.1), "wood_d", bev=0.02, olw=OLW_S)
    stollen("st", PX, UY, P, 0.58, 0.84)
    box("dachbr", (PX - 0.28, UY, P + 1.13), (0.72, 1.1, 0.09), "wood_d", bev=0.02)
    gleis("gl", PX, 1.3, UY, P); lore("lore", (1.08, UY, P + 0.05), s=0.86, seed=2)
    top = foerderturm("ft", (-0.28, 0.72, P), 1.42, R=0.27)
    abraum(P); spitzhacke("hacke", (0.86, 0.5, P + 0.02), kipp=-16)
    lantern("laterne", (0.92, -0.72, P), h=0.5); barrel("fass", (0.1, 1.14, P), r=0.12, h=0.27); sack("sack", (0.9, 0.98, P), 0.72)
    ground_coins("muenze", ((1.1, 0.42), (0.84, 1.18), (1.16, 0.62)), P + 0.03)
    tanne("tanne", (-1.06, 1.1, P), 0.62)
    garden(P, [(1.1, -1.08, 0.5, "flower")])


def mine_2():
    """Stein: gemauertes Mundloch, Maschinenhaus mit Uhr und Kamin, daneben das Foerdergeruest."""
    P = thema(2, S3); farbe("fels", "#A7A19A")
    gz, ad = berge(P, 1.14); ader("ader", ad)
    vorbau(P, wallmat("stone"), sims="stone_d", h=1.24); mundloch("ml", PX, UY, P, 0.6, 0.92, schluss="gold")
    gleis("gl", PX, 1.3, UY, P); lore("lore", (1.08, UY, P + 0.05), s=0.86, seed=3)
    zt = hall("haus", -0.62, 0.02, 0.5, 1.12, P, 0.78, "plaster", base_h=0.26)
    pl = gable_roof("hausdach", (-0.3, 0.81, zt - 0.02), 0.64, 0.62, 0.5, "roof", axis='y', over=0.1, rows=2, gable="plaster", verge="wood_d", cap="roof_l")
    small_clock("uhr", 'y', pl, -0.3, zt + 0.12, 0.13); window('y', 1.12, -0.3, P + 0.5, 0.24, 0.24, frame="wood_d", name="hf")
    door('x', 0.02, 0.82, P, 0.26, 0.46, wood="wood", frame="wood_d")
    k = (-0.5, 0.66)
    box("kamin", (*k, zt + 0.42), (0.19, 0.19, 0.86), wallmat("stone_d", TOWER_PAT), bev=0.02); box("kamin_top", (*k, zt + 0.86), (0.26, 0.26, 0.07), "stone", olw=OLW_S); SMOKE.append(Vector((*k, zt + 0.95)))
    foerderturm("ft", (-0.42, 0.1, P + 0.85), 1.22, b=0.24, R=0.3)
    heap("haufen", (0.62, 0.9, P), 0.3, 0.3, seed=4, n=18, gems=2, bars=1, tw=2)
    spitzhacke("hacke", (1.12, 0.62, P + 0.02), kipp=-16); lantern("laterne", (0.94, -0.72, P), h=0.55); sack("sack", (0.34, 1.16, P), 0.72)
    ground_coins("muenze", ((1.12, 0.4), (0.9, 1.14), (1.14, 0.86)), P + 0.03)
    garden(P, [(1.1, -1.08, 0.5, "flower"), (-1.0, 1.14, 0.46, "white")])


def mine_3():
    """Metall: stahlverkleideter Eingang, hoher Stahlturm mit zwei Raedern, Schmelzofen mit Glut, Eisenloren."""
    P = thema(3, S3)
    gz, ad = berge(P, 1.18); ader("ader", ad)
    vorbau(P, "steel", sims="iron", h=1.24)
    for z in (0.14, 1.1):
        for u in (-0.38, 0.38):
            sphere(f"vniet{z}{u}", (PX + 0.01, UY + u, P + z), 0.035, "gold", seg=8, olw=0, shadow=False)
    mundloch("ml", PX, UY, P, 0.6, 0.92, stein="iron", schluss="gold")
    for sg in (-1, 1):
        lathe(f"spitz{sg}", (PX - 0.1, UY + sg * 0.42, P + 1.28), [(0.08, 0), (0.06, 0.06), (0, 0.3)], "steel", n=10, olw=OLW_S)
    gleis("gl", PX, 1.3, UY, P); lore("lore", (1.08, UY, P + 0.05), s=0.86, kasten="iron", rand="steel", seed=3)
    top = foerderturm("ft", (-0.3, 0.68, P), 1.9, b=0.3, holz="iron", rad="steel", nabe="gold", R=0.34, dach=None)
    seilrad("ft_rad2", Vector((-0.3, 0.68, P + 1.9 + 0.05 + 0.07)) + R_SCR * 0.42 + TO_CAM * 0.16 - Vector((0, 0, 0.16)), 0.2, "steel", "gold", spin=-40.0)
    lathe("ft_helm", (-0.3, 0.68, P + 2.24), [(0.2, 0), (0.18, 0.05), (0.08, 0.18), (0, 0.42)], "stahl", n=16, olw=OLW_S * 1.2); rod("ft_mast", (-0.3, 0.68, P + 1.9), (-0.3, 0.68, P + 2.26), 0.05, "iron", olw=OLW_S)
    o = (0.52, 0.92)
    cyl("ofen", (*o, P), 0.28, 0.62, wallmat("stone_d", TOWER_PAT), r2=0.24, n=24); cyl("ofen_b", (*o, P + 0.52), 0.275, 0.09, "steel", n=24, olw=OLW_S); lathe("ofen_h", (*o, P + 0.6), [(0.25, 0), (0.12, 0.24), (0.1, 0.62)], "iron", n=20, olw=OLW_S)
    with vorn(Vector((*o, P + 0.22)) + TO_CAM * 0.26):
        platte("glut_r", [(-0.13, -0.14), (0.13, -0.14)] + arc(0, 0, 0.13, 0, 180, 10), 0.05, "iron"); platte("glut", [(-0.09, -0.11), (0.09, -0.11)] + arc(0, 0, 0.09, 0, 180, 10), 0.06, "flamme", olw=0, shadow=False)
    GLOWS.append(dict(at=Vector((*o, P + 0.22)) + TO_CAM * 0.34, r=0.42, color="#FFB347")); SMOKE.append(Vector((*o, P + 1.24)))
    PARTS.append(dict(at=Vector((*o, P + 1.5)), w=0.3, h=0.8, n=5, period=1.6, kind="ember", color="#FF9A3C"))
    bar_stack("barren", (1.06, 0.6, P + 0.02), rz=0, rows=3, s=0.86); bar_stack("barren2", (0.98, 1.04, P + 0.02), rz=0, rows=2, s=0.8)
    lantern("laterne", (0.94, -0.72, P), h=0.55); ground_coins("muenze", ((0.82, 1.2), (1.18, 0.34)), P + 0.03)
    garden(P, [(1.1, -1.08, 0.5, "white")])


def mine_4():
    """Magie: blaugrauer Fels voller Kristalle, Runentor, ueber dem Gipfel ein Goldkristall im Zauberring."""
    P = thema(4, S3)
    gz, ad = berge(P, 1.2); ader("ader", ad[:3])
    ader("kr", ((-0.42, 1.24, 1.5), (0.34, 1.62, 1.6), (0.78, 0.76, 1.3), (-0.98, 0.7, 1.2), (0.02, 1.98, 1.3)), m="crystal", r=0.09, h=0.24, glow="#8DEBFF")
    vorbau(P, wallmat("stone"), sims="gold", h=1.24); mundloch("ml", PX, UY, P, 0.6, 0.92, schluss="crystal", innen="roof", licht=False)
    with vorn((PX + 0.05, UY, P + 0.5), 'x'):
        platte("portal", star_pts(0.2, 0.08, 4, 90), 0.02, "glass_m", olw=0, shadow=False)
    GLOWS.append(dict(at=Vector((PX + 0.1, UY, P + 0.5)), r=0.5, color="#8DEBFF"))
    gleis("gl", PX, 1.3, UY, P); lore("lore", (1.08, UY, P + 0.05), s=0.86, kasten="roof", rand="gold", inhalt="kristall")
    m = Vector((-0.5, -0.5, gz + 0.86))
    with fx_layer("goldkristall", "front", move=(0, -4), period=3.4, phase=0.0):
        crystal("goldkristall", m, 0.24, 0.3, 0.46, m="gold", fx=True, shadow=False)
    twinkle(m + Vector((0, 0, 0.3)), 0.2, "#FFF3C4")
    zauberring("ring", m, 0.52, 0.036, "glass_m", n=4)
    PARTS.append(dict(at=m, w=1.6, h=1.4, n=7, period=4.0, kind="mote", color="#A5F3FF"))
    foerderturm("ft", (-0.28, 0.74, P), 1.42, holz="wood_d", rad="gold", nabe="crystal", R=0.28, tip="crystal")
    heap("haufen", (0.52, 0.98, P), 0.3, 0.3, seed=4, n=18, gems=4, bars=1, tw=2)
    schweb_kristalle([(Vector((1.08, -1.06, P + 0.6)), 1.1), (Vector((1.08, 0.76, P + 0.52)), 0.9)])
    for i, q in enumerate(((1.08, -1.06), (1.08, 0.76))):
        cyl(f"ks{i}", (*q, P), 0.13, 0.22, "stone_d", r2=0.1, n=8, smooth=False, olw=OLW_S); cyl(f"kr_{i}", (*q, P + 0.21), 0.11, 0.05, "gold", n=12, olw=OLW_S)
    ground_coins("muenze", ((0.86, 1.18), (1.18, 0.36)), P + 0.03); garden(P, [(-0.94, 1.12, 0.5, "white")])


def mine_5():
    """Legendaer: weisser Fels mit breiten Goldadern, Goldportal, Koenigskrone auf dem Gipfel, Banner."""
    P = thema(5, S3)
    gz, ad = berge(P, 1.24); ader("ader", ad + ((0.72, 0.62, 1.1), (-0.44, 1.26, 1.2), (0.34, 1.7, 1.1)), gross=1.25)
    vorbau(P, wallmat("stone"), sims="gold", h=1.24); mundloch("ml", PX, UY, P, 0.6, 0.92, stein="gold", schluss="rot")
    for sg in (-1, 1):
        box(f"vecke{sg}", (PX, UY + sg * 0.47, P + 0.62), (0.12, 0.12, 1.24), "gold", bev=0.02, olw=OLW_S); sphere(f"vkugel{sg}", (PX, UY + sg * 0.47, P + 1.36), 0.07, "gold_l", seg=12, olw=OLW_S)
    gleis("gl", PX, 1.3, UY, P, eisen="gold"); lore("lore", (1.08, UY, P + 0.05), s=0.86, kasten="roof", rand="gold", rad="gold", seed=5)
    cyl("gipfel", (-0.52, -0.5, gz - 0.06), 0.46, 0.2, "roof", n=24); crown("krone", (-0.52, -0.5, gz + 0.12), 0.46)
    PARTS.append(dict(at=Vector((-0.5, -0.5, gz + 0.6)), w=1.5, h=1.2, n=6, period=4.2, kind="star", color="#FFE08A"))
    foerderturm("ft", (-0.28, 0.76, P), 1.5, holz="gold", rad="gold_l", nabe="roof", R=0.3)
    heap("haufen", (0.54, 0.98, P), 0.36, 0.38, seed=4, n=22, gems=4, bars=2, tw=3)
    flag("fahne", (0.98, -1.06, P), 1.4, L=0.44, H=0.27, pole="gold"); bar_stack("barren", (1.12, 0.62, P + 0.02), rows=3, s=0.8)
    ground_coins("muenze", ((0.94, 1.16), (1.18, 0.34)), P + 0.03); garden(P, [(-0.94, 1.12, 0.5, "white"), (0.62, -1.14, 0.5, "white")])


def mine_6():
    """Himmel: der Goldgipfel schwebt als Insel ueber dem Berg, Lichtsaeule, Wasserfall, Wolken."""
    P = thema(6, S3)
    berg("berg", ((-0.55, -0.5, 0.78, 1.2, 3), (0.14, -0.74, 0.56, 1.0, 5), (-0.8, 0.22, 0.56, 0.95, 8), (-0.2, -0.12, 0.58, 1.1, 11), (0.66, -0.98, 0.34, 0.6, 14)), P); ader("ader", ((-0.62, 0.72, 1.0), (0.4, 0.86, 1.1), (-0.95, 0.42, 0.8)))
    vorbau(P, wallmat("marble"), sims="gold", h=1.24, dach=None); mundloch("ml", PX, UY, P, 0.6, 0.92, stein="marble", schluss="gold")
    gleis("gl", PX, 1.3, UY, P, eisen="gold"); lore("lore", (1.08, UY, P + 0.05), s=0.86, kasten="roof", rand="gold", seed=5)
    c = (-0.42, -0.42)
    cyl("strahlring", (*c, P + 1.14), 0.3, 0.08, "gold", n=26, olw=OLW_S); cyl("lichtsaeule", (*c, P + 1.2), 0.15, 0.8, "glass_m", n=16, olw=OLW_S, shadow=False)
    iz = P + 2.6; n0 = len(FELSEN)
    with fx_layer("insel", "front", move=(0, -5), period=4.8, phase=0.0):
        schwebefels("insel", (*c, iz), 0.74, 0.76)
        fels("gipfel", (c[0] - 0.1, c[1] - 0.1, iz + 0.02), 0.42, 0.86, seed=3, fx=True); fels("gipfel2", (c[0] + 0.24, c[1] - 0.24, iz + 0.02), 0.26, 0.5, seed=6, fx=True)
        ader("iader", ((0.0, iz + 0.5, 1.3), (-0.22, iz + 0.28, 1.1), (0.16, iz + 0.4, 1.0)), obs=FELSEN[n0:])
        heap("ihaufen", (c[0] + 0.26, c[1] + 0.3, iz + 0.04), 0.24, 0.24, seed=6, n=12, gems=2, bars=0, tw=1)
        lathe("ibaum", (c[0] - 0.36, c[1] + 0.4, iz + 0.04), [(0.12, 0), (0.13, 0.06), (0, 0.42)], "leaf", n=12, olw=OLW_S)
    PARTS.append(dict(at=Vector((*c, P + 1.5)), w=0.5, h=0.7, n=6, period=2.4, kind="mote", color="#FFF0B0"))
    wolken((*c, 0), ((-0.94, P + 1.72, 0.36, 5, 9.5, True), (0.92, P + 1.6, 0.36, -5, 11.0, True), (0.8, iz + 0.8, 0.32, -6, 12.0, False)))
    ORBITS.append(dict(c=Vector((*c, iz + 0.6)), u=Vector((1.0, 0, 0)), v=Vector((0, 1.0, 0.2)), n=2, period=8.5, r=0.16, color="#FFFFFF", kind="bird"))
    foerderturm("ft", (-0.24, 0.84, P), 1.06, b=0.24, holz="white", rad="gold", nabe="roof", R=0.25)
    heap("haufen", (0.56, 1.0, P), 0.3, 0.3, seed=4, n=18, gems=3, bars=1, tw=2)
    ground_coins("muenze", ((0.94, 1.14), (1.18, 0.34)), P + 0.03); garden(P, [(-0.96, 1.12, 0.5, "white"), (1.1, -1.06, 0.5, "white")])


def mine_7():
    """Sturm: Schieferberg mit leuchtenden Rissen, Blitzspulen auf Gipfel und Turm, Gewitterwolken."""
    P = thema(7, S3)
    gz, ad = berge(P, 1.3); ader("ader", ad[:4])
    ader("riss", ((-0.36, 1.2, 1.3), (0.36, 1.5, 1.2), (0.82, 0.72, 1.1), (-0.96, 0.66, 1.0)), m="glass_m", r=0.07, h=0.2, glow="#8DEBFF")
    vorbau(P, wallmat("stone"), sims="steel", h=1.24); mundloch("ml", PX, UY, P, 0.6, 0.92, stein="steel", schluss="glass_m")
    gleis("gl", PX, 1.3, UY, P); lore("lore", (1.08, UY, P + 0.05), s=0.86, kasten="iron", rand="steel", seed=5)
    cyl("gipfel", (-0.52, -0.5, gz - 0.06), 0.36, 0.22, "steel", n=20)
    stab = coil("stab", (-0.52, -0.5, gz + 0.14), 0.8, r=0.18, rings=3)
    foerderturm("ft", (-0.28, 0.74, P), 1.36, holz="iron", rad="steel", nabe="glass_m", R=0.3, dach=None)
    e1 = coil("spule1", (-0.28, 0.74, P + 1.4), 0.66, r=0.12, rings=2); e2 = coil("spule2", (0.86, -1.02, P), 1.1, r=0.16, rings=4)
    gewitter((-0.42, -0.42, stab.z + 0.44), stab, (e2, e1), s=0.5, breit=0.52, regen=(2.4, 2.8))
    heap("haufen", (0.54, 0.98, P), 0.32, 0.32, seed=4, n=18, gems=3, bars=1, tw=2)
    lantern("laterne", (1.12, 0.66, P), h=0.5, glass="glass_m"); ground_coins("muenze", ((0.9, 1.18), (1.2, 0.34)), P + 0.03)


def mine_8():
    """Sonne: Tafelberg aus Sandsteinschichten, Saeulentor, Goldpavillon mit Zwiebelkuppel vor der Sonnenscheibe."""
    P = thema(8, S3)
    z = P
    for i, (r, h) in enumerate(((0.92, 0.56), (0.84, 0.5), (0.74, 0.5), (0.6, 0.44))):
        fels(f"schicht{i}", (-0.5, -0.5, z), r, h, seed=20 + i, oben=1.08, ton="fels" if i % 2 == 0 else "block"); z += h * 0.88
    ader("ader", ((-0.56, 0.7, 1.1), (0.1, 1.5, 1.2), (0.5, 0.96, 1.1), (-0.3, 1.24, 1.0), (0.56, 0.5, 0.9)))
    vorbau(P, wallmat("stone"), sims="gold", h=1.24); mundloch("ml", PX, UY, P, 0.6, 0.92, stein="stone_d", schluss="gold")
    saeulen("sl", ((PX + 0.09, UY - 0.44), (PX + 0.09, UY + 0.44)), P, 1.2, r=0.065)
    prism("giebel", (PX + 0.16, UY, P + 1.26), (0, -1, 0), (0, 0, 1), (-1, 0, 0), [(-0.6, 0), (0.6, 0), (0, 0.34)], 0.62, "roof", olw=OLW); prism("giebelf", (PX + 0.18, UY, P + 1.29), (0, -1, 0), (0, 0, 1), (-1, 0, 0), [(-0.47, 0), (0.47, 0), (0, 0.26)], 0.1, "stone", olw=OLW_S)
    with vorn((PX + 0.19, UY, P + 1.38), 'x'):
        platte("giebelsonne", star_pts(0.11, 0.075, 10, 90), 0.03, "sun", shadow=False)
    gleis("gl", PX, 1.3, UY, P, eisen="gold"); lore("lore", (1.08, UY, P + 0.05), s=0.86, kasten="roof", rand="gold", seed=5)
    c = (-0.5, -0.5)
    cyl("pav", (*c, z - 0.02), 0.42, 0.1, "stone", n=24, olw=OLW_S); saeulen("pavs", [(c[0] + 0.32 * math.cos(math.radians(22.5 + 45 * k)), c[1] + 0.32 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)], z + 0.06, 0.4, r=0.036)
    cyl("pavd", (*c, z + 0.44), 0.42, 0.08, "gold", n=24, olw=OLW_S); onion_k("kuppel", (*c, z + 0.5), 0.38, 0.62); heap("pavg", (*c, z + 0.07), 0.2, 0.22, seed=3, n=10, gems=1, bars=0, tw=1)
    sun_disc("sonne", Vector((*c, z + 0.78)) - TO_CAM * 0.7, 0.5, spin=7.0)
    PARTS.append(dict(at=Vector((*c, z + 0.6)), w=1.8, h=1.3, n=6, period=4.4, kind="star", color="#FFE38C"))
    foerderturm("ft", (-0.24, 0.84, P), 1.3, b=0.25, holz="wood_d", rad="gold", nabe="roof", R=0.28)
    heap("haufen", (0.54, 0.98, P), 0.34, 0.34, seed=4, n=20, gems=4, bars=2, tw=3); ground_coins("muenze", ((0.92, 1.16), (1.2, 0.36)), P + 0.03)
    garden(P, [(-0.96, 1.12, 0.5, "flower"), (1.1, -1.06, 0.5, "flower")])


def mine_9():
    """Kosmos: violetter Krater, darueber schwebt ein goldener Asteroid im Planetenring, Mond, Sternenkuppel."""
    P = thema(9, S3)
    c = (-0.4, -0.4)
    berg("berg", ((-0.98, -0.5, 0.42, 1.36, 3), (-0.5, -1.0, 0.42, 1.3, 5), (0.24, -0.82, 0.44, 1.0, 9), (-0.86, 0.16, 0.44, 1.02, 8), (-0.16, -0.12, 0.56, 1.14, 11), (-0.4, -0.4, 0.7, 0.9, 12), (0.72, -1.02, 0.28, 0.5, 14)), P)
    ader("ader", ((-0.62, 0.74, 1.0), (0.5, 0.8, 1.1), (-0.94, 0.42, 0.9))); ader("kr", ((-0.28, 0.98, 1.1), (0.84, 0.62, 1.0)), m="planet", h=0.22)
    vorbau(P, wallmat("stone"), sims="gold", h=1.24); mundloch("ml", PX, UY, P, 0.6, 0.92, stein="dome", schluss="gold")
    dome("vkuppel", (PX - 0.3, UY, P + 1.27), 0.34, 0.3, "dome", n=26); dome_stars("vstern", (PX - 0.3, UY, P + 1.27), 0.32, 0.28, ((-34, 26, 0.06), (0, 46, 0.07), (34, 24, 0.06)))
    gleis("gl", PX, 1.3, UY, P, eisen="gold"); lore("lore", (1.08, UY, P + 0.05), s=0.86, kasten="dome", rand="gold", seed=5)
    cyl("kraterlicht", (*c, P + 0.98), 0.34, 0.04, "glass_m", n=24, olw=OLW_S, shadow=False); GLOWS.append(dict(at=Vector((*c, P + 1.1)), r=0.6, color="#B9A6FF"))
    PARTS.append(dict(at=Vector((*c, P + 1.4)), w=0.7, h=0.7, n=6, period=2.6, kind="mote", color="#D9CCFF"))
    m = Vector((*c, P + 2.16)); n0 = len(FELSEN)
    farbe("erz", "#EDB944", (0.84, 0.62, 0.56), hell=0.3)
    with fx_layer("asteroid", "front", move=(0, -4), period=5.0, phase=0.1):
        fels("asteroid", (m.x, m.y, m.z - 0.44), 0.48, 0.9, seed=31, oben=0.9, unten=0.55, ton="erz", fx=True)
        ader("akr", ((-0.2, m.z + 0.1 + 0.33, 1.2), (0.16, m.z + 0.33, 1.1)), m="planet", h=0.2, obs=FELSEN[n0:])
    zauberring("ring", m, 0.74, 0.045, "gold", tilt=(20, -14, 0), n=3, farbe="#FFE9A6", move=-3)
    ORBITS.append(dict(c=m, u=Vector((0.92, 0, 0.1)), v=Vector((0, 0.92, -0.1)), n=1, period=8.0, r=0.11, color="#5DA8FF", kind="ball"))
    mond(m - TO_CAM * 0.6 + R_SCR * 0.78 + Vector((0, 0, 0.74)), 0.28)
    PARTS.append(dict(at=m + Vector((0, 0, 0.3)), w=2.2, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF")); twinkle(m + CAMD * 0.5 + Vector((0, 0, 0.2)), 0.2, "#FFF6D0")
    foerderturm("ft", (-0.24, 0.84, P), 1.16, b=0.25, holz="dome", rad="gold", nabe="planet", R=0.27)
    heap("haufen", (0.54, 0.98, P), 0.32, 0.32, seed=4, n=18, gems=4, bars=2, tw=2); ground_coins("muenze", ((0.92, 1.16), (1.2, 0.36)), P + 0.03)
    garden(P, [(-0.96, 1.12, 0.5, "white"), (1.1, -1.06, 0.5, "white")])


def mine_10():
    """Goettlich: Marmorberg mit Kristallgipfel, Fluegeln, Heiligenschein; Goldtempel als Eingang."""
    P = thema(10, S3)
    gz, ad = berge(P, 1.42); ader("ader", ad + ((0.72, 0.62, 1.1), (0.34, 1.62, 1.1)), gross=1.2)
    ader("kr", ((-0.42, 1.28, 1.4), (0.62, 1.2, 1.3), (-0.98, 0.62, 1.2)), m="crystal", h=0.26, glow="#BFF4FF")
    vorbau(P, wallmat("marble"), sims="gold", h=1.24); mundloch("ml", PX, UY, P, 0.6, 0.92, stein="gold", schluss="crystal")
    saeulen("sl", ((PX + 0.09, UY - 0.45), (PX + 0.09, UY + 0.45)), P, 1.22, r=0.07)
    prism("giebel", (PX + 0.17, UY, P + 1.3), (0, -1, 0), (0, 0, 1), (-1, 0, 0), [(-0.62, 0), (0.62, 0), (0, 0.34)], 0.64, "roof", olw=OLW); prism("giebelf", (PX + 0.19, UY, P + 1.33), (0, -1, 0), (0, 0, 1), (-1, 0, 0), [(-0.48, 0), (0.48, 0), (0, 0.25)], 0.1, "marble", olw=OLW_S)
    crystal("giebelk", (PX + 0.2, UY, P + 1.42), 0.07, 0.06, 0.12, shadow=False)
    gleis("gl", PX, 1.3, UY, P, eisen="gold"); lore("lore", (1.08, UY, P + 0.05), s=0.86, kasten="marble", rand="gold", rad="gold", seed=5)
    cyl("gipfel", (-0.54, -0.52, gz - 0.02), 0.42, 0.14, "gold", n=26)
    goettlich((-0.54, -0.52), gz + 0.1, gz + 0.12, off=0.46, span=1.12, k=0.95, schein=0.5)
    foerderturm("ft", (-0.26, 0.78, P), 1.42, b=0.26, holz="gold", rad="white", nabe="crystal", R=0.3, tip="crystal")
    heap("haufen", (0.54, 0.98, P), 0.36, 0.38, seed=4, n=22, gems=5, bars=2, tw=3); ground_coins("muenze", ((0.94, 1.16), (1.2, 0.36)), P + 0.03)
    kristallbund("kb", (1.08, -1.04, P), 0.8, glow="#BFF4FF"); garden(P, [(-0.96, 1.12, 0.5, "white")])


# ---------------------------------------------------------------- Steinbruch
TERR = ((-1.22, -0.36, -1.22, 0.3, 1.46), (-0.4, 0.42, -1.22, -0.56, 1.04), (-1.22, -0.62, 0.26, 0.96, 0.8), (-0.4, 0.14, -0.6, 0.12, 0.52), (0.38, 0.98, -1.22, -0.76, 0.5))


def terrassen(P, spec=TERR, ton="fels", kante=None, muster="quader"):
    """Abbauterrassen mit gesaegten Flaechen; heller Belag, optional Goldkante."""
    for i, (x0, x1, y0, y1, h) in enumerate(spec):
        c = ((x0 + x1) / 2, (y0 + y1) / 2); g = (x1 - x0, y1 - y0)
        t = ton + ("", "_d", "", "_l", "")[i % 5]
        box(f"terr{i}", (*c, P + h / 2), (*g, h), f"{t}:{muster}", bev=0.035)
        box(f"terr{i}_o", (*c, P + h), (g[0] - 0.02, g[1] - 0.02, 0.05), kante or ton + "_l", bev=0.015, olw=OLW_S)
        if kante:
            box(f"terr{i}_p", (*c, P + h + 0.015), (g[0] - 0.12, g[1] - 0.12, 0.05), ton + "_l", olw=OLW_S)
        FOOT.append((x0, x1, y0, y1))


def bruch_deko(P, wagen=None, rand="iron", kasten="wood:planken", kante=None):
    """Bloecke und Wagen vorn, in jeder Stufe etwas anders bestueckt."""
    blockstapel("st0", (0.42, 0.96, P), 3, 2, 2, s=(0.26, 0.26, 0.19), rz=4, kante=kante)
    lore("lore", (0.98, 0.1, P + 0.02), rz=-6, kasten=kasten, rand=rand, inhalt="stein")


def bruch_1():
    """Holz: heller Fels in Stufen, Holzkran mit Laufrad, Leitern, Holzzaun."""
    P = thema(1, S3); farbe("fels", "#D3BE9C", (0.66, 0.60, 0.82))
    terrassen(P); fels("rest", (-0.98, -0.98, P + 1.4), 0.34, 0.5, seed=4); fels("rest2", (1.1, -0.52, P), 0.18, 0.24, seed=6)
    kran("kran", (-0.72, -0.12, P + 1.48), 1.06, (-0.1, 1), 0.98, blocklast(0.3), tief=0.62)
    seilrad("laufrad", Vector((-0.5, -0.2, P + 1.74)) + TO_CAM * 0.3 - R_SCR * 0.34, 0.24, "wood", "iron", spin=20)
    ladder("leiter", 'x', -0.36 + 0.02, -0.28, P + 0.55, P + 1.5); ladder("leiter2", 'y', -0.56 + 0.02, 0.0, P + 0.55, P + 1.06)
    bruch_deko(P); spitzhacke("hacke", (0.98, 0.72, P), kipp=-18); zaun("zaun", (-1.18, 1.18), (0.0, 1.22), P)
    fels("schutt", (1.14, 0.96, P), 0.13, 0.15, seed=9); fels("schutt2", (0.92, 1.16, P), 0.1, 0.11, seed=12)
    lantern("laterne", (0.36, 0.42, P), h=0.45); tanne("tanne", (-0.96, 0.62, P + 0.8), 0.66); garden(P, [(1.14, -1.08, 0.46, "flower")])


def bruch_2():
    """Stein: Steinmetzhuette mit Uhr und Kamin, gemauerter Kransockel, halbfertige Saeule."""
    P = thema(2, S3); farbe("fels", "#C6C0B6")
    terrassen(P); fels("rest", (-0.98, -0.98, P + 1.4), 0.34, 0.5, seed=4)
    cyl("kransockel", (-0.74, -0.14, P + 1.46), 0.26, 0.24, wallmat("stone_d", TOWER_PAT), n=22)
    kran("kran", (-0.74, -0.14, P + 1.68), 1.06, (-0.1, 1), 1.02, blocklast(0.32), tief=0.74)
    zt = hall("huette", -0.1, 0.5, 0.42, 1.12, P, 0.62, "stone", base_h=0.14)
    pl = gable_roof("hdach", (0.2, 0.77, zt - 0.02), 0.6, 0.7, 0.44, "roof", axis='x', over=0.09, rows=2, gable="plaster", verge="wood_d", cap="roof_l")
    small_clock("uhr", 'x', pl, 0.77, zt + 0.11, 0.12); door('x', 0.5, 0.77, P, 0.26, 0.44, wood="wood", frame="wood_d"); window('y', 1.12, 0.2, P + 0.4, 0.22, 0.2, frame="wood_d", name="hf")
    box("kamin", (-0.0, 0.56, zt + 0.32), (0.16, 0.16, 0.6), wallmat("stone_d", TOWER_PAT), bev=0.02); SMOKE.append(Vector((0.0, 0.56, zt + 0.66)))
    lore("lore", (0.96, 0.06, P + 0.02), rz=-6, inhalt="stein"); blockstapel("st0", (0.98, 0.94, P), 2, 2, 2, s=(0.25, 0.25, 0.18), rz=6)
    c = (-0.92, 0.6)
    cyl("saeule", (*c, P + 0.82), 0.13, 0.62, "block_l", n=16); cyl("saeule_f", (*c, P + 0.8), 0.19, 0.09, "block", n=16, olw=OLW_S); fels("saeule_r", (*c, P + 1.4), 0.15, 0.2, seed=5, ton="block")
    ladder("leiter", 'x', -0.34, -0.28, P + 0.55, P + 1.5); garden(P, [(1.14, -1.08, 0.46, "flower"), (-0.9, 1.14, 0.46, "white")])


def bruch_3():
    """Metall: Stahlkran mit Zahnraedern, grosse Steinsaege mit Funken, Stahlkanten, Eisenwagen."""
    P = thema(3, S3); farbe("fels", "#B9B8BC")
    terrassen(P, kante="steel"); fels("rest", (-0.98, -0.98, P + 1.4), 0.32, 0.46, seed=4)
    kran("kran", (-0.74, -0.14, P + 1.5), 1.24, (-0.1, 1), 1.06, blocklast(0.34, seil="iron"), m="iron", seil="steel", eisen="steel", tief=0.74, gewicht="iron")
    lathe("kranhelm", (-0.74, -0.14, P + 2.74), [(0.13, 0), (0.1, 0.08), (0, 0.32)], "steel", n=12, olw=OLW_S)
    zahnrad("rad0", Vector((-0.74, -0.14, P + 1.8)) + TO_CAM * 0.28 - R_SCR * 0.2, R=0.24, m="gold", nabe="iron", z=10, spin=20); zahnrad("rad1", Vector((-0.74, -0.14, P + 1.64)) + TO_CAM * 0.3 + R_SCR * 0.16, R=0.16, m="kupfer", nabe="iron", z=8, spin=-27)
    box("saegeblock", (0.42, 0.72, P + 0.24), (0.62, 0.42, 0.42), "block_l", bev=0.03); box("saegeschnitt", (0.42, 0.72, P + 0.46), (0.05, 0.44, 0.03), "dark", olw=0, shadow=False)
    for sg in (-1, 1):
        box(f"saegest{sg}", (0.42 + sg * 0.4, 0.72, P + 0.42), (0.1, 0.16, 0.84), "iron", bev=0.015, olw=OLW_S)
    box("saegebalken", (0.42, 0.72, P + 0.86), (1.0, 0.18, 0.12), "steel", bev=0.02, olw=OLW_S)
    saege("saege", Vector((0.42, 0.72, P + 0.56)) + CAMD * 0.36, R=0.33, spin=80)
    PARTS.append(dict(at=Vector((0.6, 0.9, P + 0.7)), w=0.5, h=0.5, n=6, period=0.9, kind="ember", color="#FFC85A"))
    lore("lore", (1.0, 0.02, P + 0.02), rz=-6, kasten="iron", rand="steel", inhalt="stein"); blockstapel("st0", (-0.3, 1.0, P), 3, 2, 2, s=(0.25, 0.25, 0.19), rz=3)
    ladder("leiter", 'x', -0.34, -0.28, P + 0.55, P + 1.5, m="steel"); spitzhelm("sp0", (1.18, -0.6, P), 0.3, r=0.08, post="iron"); spitzhelm("sp1", (-1.14, 1.16, P), 0.34, r=0.08, post="iron")
    fire("feuer", (1.1, 1.08, P), s=0.7)


def bruch_4():
    """Magie: Kristalle wachsen aus den Terrassen, Bloecke schweben im Zauberring nach oben."""
    P = thema(4, S3)
    terrassen(P); fels("rest", (-0.98, -0.98, P + 1.4), 0.32, 0.4, seed=4)
    kristallbund("k0", (-0.98, -0.62, P + 1.46), 1.3, seed=2); kristallbund("k1", (0.22, -1.0, P + 1.06), 1.1, seed=3); kristallbund("k2", (-1.0, 0.66, P + 0.82), 1.1, seed=4); kristallbund("k3", (0.8, -1.0, P + 0.52), 0.8, seed=6)
    c = (0.28, 0.42)
    lathe("kreis", (*c, P), [(0.52, 0), (0.52, 0.09)], "stone_d", n=8, a0=math.pi / 8, smooth=False); torus("kreis_l", (*c, P + 0.1), 0.38, 0.03, "glass_m", n=36, k=6, olw=OLW_S, shadow=False)
    m = Vector((*c, P + 1.12))
    with fx_layer("schwebeblock", "front", move=(0, -6), period=3.8, phase=0.0):
        box("sb", m, (0.42, 0.42, 0.34), "block_l", bev=0.03, rz=12)
        with vorn(m + CAMD * 0.36):
            platte("sbrune", star_pts(0.1, 0.04, 4, 90), 0.02, "glass_m", olw=0, shadow=False)
    zauberring("ring", m, 0.52, 0.036, "gold", n=4)
    for i, (p, s_, rz) in enumerate(((Vector((-0.74, -0.34, P + 2.56)), 0.42, 20), (Vector((0.5, -0.86, P + 1.72)), 0.24, -14), (Vector((-0.62, 0.62, P + 1.62)), 0.26, 34))):
        with fx_layer(f"block{i}", "front_cut", move=(0, 5 if i % 2 else -5), period=3.2 + 0.5 * i, phase=0.3 * i):
            box(f"fb{i}", p, (s_, s_, s_ * 0.8), "block" if i else "block_l", bev=0.025, rz=rz)
            crystal(f"fk{i}", p - Vector((0, 0, s_ * 0.52)), 0.08, 0.14, 0.05, shadow=False)
        GLOWS.append(dict(at=p - Vector((0, 0, 0.24)), r=0.3, color="#8DEBFF"))
    zauberring("ring2", (-0.74, -0.34, P + 2.56), 0.46, 0.034, "glass_m", n=3)
    PARTS.append(dict(at=Vector((*c, P + 0.7)), w=0.8, h=0.9, n=7, period=2.6, kind="mote", color="#A5F3FF"))
    lore("lore", (1.02, 0.1, P + 0.02), rz=-6, kasten="roof", rand="gold", inhalt="stein"); blockstapel("st0", (-0.32, 1.02, P), 3, 2, 2, s=(0.25, 0.25, 0.19), rz=3); garden(P, [(1.08, 1.06, 0.5, "white")])


def bruch_5():
    """Legendaer: weisse Marmorterrassen mit Goldkanten, Goldkran, gekroente Prunksaeule, Banner."""
    P = thema(5, S3); farbe("fels", "#E6E0D8", (0.66, 0.66, 0.90))
    terrassen(P, kante="gold")
    kran("kran", (-0.8, 0.02, P + 1.5), 1.16, (-0.1, 1), 0.92, blocklast(0.34, seil="gold"), m="roof", seil="gold", eisen="gold", tief=0.7, gewicht="gold")
    c = (-0.84, -0.84)
    cyl("ps_f", (*c, P + 1.5), 0.3, 0.12, "gold", n=20, olw=OLW_S); cyl("ps", (*c, P + 1.6), 0.2, 0.78, "block_l", n=20); cyl("ps_k", (*c, P + 2.36), 0.29, 0.09, "gold", n=20, olw=OLW_S)
    crown("krone", (*c, P + 2.44), 0.3); PARTS.append(dict(at=Vector((*c, P + 2.7)), w=1.2, h=1.0, n=5, period=4.2, kind="star", color="#FFE08A"))
    banner_wall('y', -0.56 + 0.01, 0.12, P + 0.98, w=0.26, h=0.28, name="ban0"); banner_wall('x', -0.36 + 0.01, -0.22, P + 1.4, w=0.28, h=0.5, name="ban1")
    lore("lore", (0.98, 0.1, P + 0.02), rz=-6, kasten="roof", rand="gold", rad="gold", inhalt="stein"); blockstapel("st0", (0.36, 0.86, P), 3, 3, 3, s=(0.26, 0.26, 0.19), rz=4, kante="gold")
    flag("fahne", (0.7, -0.98, P + 0.52), 1.1, L=0.42, H=0.26, pole="gold"); garden(P, [(1.12, 0.92, 0.5, "white"), (-0.72, 1.14, 0.5, "white")])


def bruch_6():
    """Himmel: schwebender Steinbruch, der Kran laesst Bloecke von der Insel herab, Marmorbogen, Wolken."""
    P = thema(6, S3)
    spec = ((-1.22, -0.5, -1.22, 0.2, 0.96), (-0.54, 0.4, -1.22, -0.62, 0.7), (-1.22, -0.7, 0.16, 0.9, 0.52), (0.36, 0.96, -1.22, -0.8, 0.36))
    terrassen(P, spec, kante="gold")
    c = (-0.5, -0.5); iz = P + 2.3
    cyl("strahlring", (*c, P + 0.96), 0.3, 0.08, "gold", n=26, olw=OLW_S); cyl("lichtsaeule", (*c, P + 1.02), 0.15, 0.62, "glass_m", n=16, olw=OLW_S, shadow=False)
    with fx_layer("insel", "front", move=(0, -5), period=4.8, phase=0.0):
        schwebefels("insel", (*c, iz), 0.72, 0.72)
        for i, (x0, x1, y0, y1, h) in enumerate(((-0.5, 0.04, -0.5, 0.2, 0.56), (0.0, 0.44, -0.46, -0.06, 0.34), (-0.42, -0.06, 0.16, 0.48, 0.24))):
            box(f"it{i}", (c[0] + (x0 + x1) / 2, c[1] + (y0 + y1) / 2, iz + h / 2), (x1 - x0, y1 - y0, h), ("fels", "fels_d", "fels_l")[i] + ":quader", bev=0.03, fx=True)
            box(f"ito{i}", (c[0] + (x0 + x1) / 2, c[1] + (y0 + y1) / 2, iz + h), (x1 - x0 + 0.02, y1 - y0 + 0.02, 0.05), "gold", olw=OLW_S)
        b = Vector((c[0] - 0.2, c[1] - 0.1, iz + 0.56)); tip = b + Vector((-0.1, 1.0, 0)).normalized() * 0.86 + Vector((0, 0, 0.74))
        rod("imast", b, b + Vector((0, 0, 0.9)), 0.05, "roof", n=10, olw=OLW_S); rod("iarm", b + Vector((0.03, -0.3, 0.34)), tip, 0.045, "roof", n=10, olw=OLW_S); rod("ispann", b + Vector((0, 0, 0.9)), tip, 0.02, "gold", n=6, olw=OLW_S * 0.8); sphere("ikn", b + Vector((0, 0, 0.92)), 0.07, "gold", seg=12, olw=OLW_S); sphere("irolle", tip, 0.07, "gold", seg=12, olw=OLW_S)
        rod("iseil", tip, tip - Vector((0, 0, 1.1)), 0.02, "gold", n=6, olw=OLW_S * 0.8); blocklast(0.32, seil="gold", haken="gold")(tip - Vector((0, 0, 1.1)))
    PARTS.append(dict(at=Vector((*c, P + 1.4)), w=0.5, h=0.7, n=6, period=2.4, kind="mote", color="#C8FAFF"))
    wolken((*c, 0), ((-0.94, P + 1.62, 0.36, 5, 9.5, True), (0.5, P + 1.44, 0.3, -5, 11.0, True), (-0.7, iz + 0.86, 0.3, 6, 12.0, False)))
    ORBITS.append(dict(c=Vector((*c, iz + 0.7)), u=Vector((1.0, 0, 0)), v=Vector((0, 1.0, 0.2)), n=2, period=8.5, r=0.16, color="#FFFFFF", kind="bird"))
    for sg in (-1, 1):
        cyl(f"bogen_p{sg}", (0.3, 0.42 + sg * 0.3, P), 0.09, 0.7, "marble", n=14); cyl(f"bogen_k{sg}", (0.3, 0.42 + sg * 0.3, P + 0.68), 0.13, 0.08, "gold", n=14, olw=OLW_S)
    arch_ring("bogen", 'x', 0.22, 0.42, P + 0.76, 0.2, 0.4, "marble", n=7, key="gold", d=0.17)
    lore("lore", (1.0, 0.02, P + 0.02), rz=-6, kasten="roof", rand="gold", inhalt="stein"); blockstapel("st0", (0.86, 0.94, P), 2, 2, 2, s=(0.26, 0.26, 0.19), rz=4); garden(P, [(-0.6, 1.14, 0.5, "white"), (1.14, -1.08, 0.46, "white")])


def bruch_7():
    """Sturm: Schieferterrassen, Blitze spalten den grossen Block, Blitzspulen, Gewitter."""
    P = thema(7, S3)
    terrassen(P, kante="steel")
    c = (0.2, 0.46)
    lathe("tisch", (*c, P), [(0.56, 0), (0.52, 0.14)], "steel", n=8, a0=math.pi / 8, smooth=False)
    for sg in (-1, 1):                             # gespaltener Block mit leuchtendem Riss
        q = Vector((c[0], c[1], P + 0.46)) + R_SCR * sg * 0.24
        fels(f"spalt{sg}", (q.x, q.y, P + 0.13), 0.33, 0.72, seed=40 + sg, oben=0.9, ton="block", sx=0.86, sy=0.86)
    with vorn(Vector((*c, P + 0.52)) + TO_CAM * 0.3):
        platte("riss", [(0.05, 0.42), (-0.07, 0.12), (0.01, 0.1), (-0.05, -0.32), (0.08, 0.02), (0.0, 0.05)], 0.02, "glass_m", olw=0, shadow=False)
    ziel = Vector((*c, P + 0.98)); GLOWS.append(dict(at=ziel, r=0.7, color="#8DEBFF")); ARCS.append(dict(at=ziel, r=0.42, color="#E2FBFF"))
    e0 = coil("spule0", (-0.86, -0.86, P + 1.48), 0.96, r=0.18, rings=4); e1 = coil("spule1", (-0.94, 0.62, P + 0.82), 0.8, r=0.14, rings=3); e2 = coil("spule2", (0.72, -1.0, P + 0.52), 0.8, r=0.14, rings=3)
    gewitter((-0.4, -0.4, e0.z + 0.42), e0, (e2, e1), s=0.5, breit=0.52, regen=(2.4, 2.8))
    POINTS["block"] = ziel; LIGHTNING["bolts"].append(dict(a="w1", b="block", layer="gewitter1"))
    kran("kran", (-0.66, 0.04, P + 1.5), 0.9, (-0.1, 1), 0.86, blocklast(0.28, seil="steel"), m="iron", seil="steel", eisen="steel", tief=0.6, gewicht="iron")
    lore("lore", (1.04, -0.1, P + 0.02), rz=-6, kasten="iron", rand="steel", inhalt="stein"); blockstapel("st0", (1.02, 0.9, P), 2, 2, 2, s=(0.25, 0.25, 0.18), rz=4); lantern("laterne", (-0.6, 1.12, P), h=0.5, glass="glass_m")


def bruch_8():
    """Sonne: Sandsteinterrassen, goldener Obelisk vor der Sonnenscheibe, Stufenpyramide, Goldkran."""
    P = thema(8, S3)
    terrassen(P, kante="gold")
    c = (-0.82, -0.82); z = P + 1.5
    box("ob_f", (*c, z + 0.08), (0.56, 0.56, 0.16), "stone", bev=0.02); box("ob_f2", (*c, z + 0.2), (0.44, 0.44, 0.1), "gold", bev=0.02, olw=OLW_S)
    lathe("obelisk", (*c, z + 0.24), [(0.25, 0), (0.17, 1.02)], "stone", n=4, a0=math.pi / 4, smooth=False); lathe("ob_s", (*c, z + 1.26), [(0.18, 0), (0, 0.26)], "gold", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S * 1.2); twinkle((*c, z + 1.46), 0.2, "#FFF3C4")
    for face in ('x', 'y'):
        for k in range(3):
            fprism(f"ob_z{face}{k}", face, c[0] + 0.145 - 0.012 * k, circle(c[1], z + 0.48 + 0.24 * k, 0.055, 14), 0.02, "roof", olw=0, shadow=False)
    sun_disc("sonne", Vector((*c, z + 1.06)) - TO_CAM * 0.4, 0.5, spin=7.0); PARTS.append(dict(at=Vector((*c, z + 0.9)), w=1.7, h=1.3, n=6, period=4.4, kind="star", color="#FFE38C"))
    kran("kran", (-0.7, 0.06, P + 1.5), 1.04, (-0.1, 1), 0.94, blocklast(0.32, seil="gold"), m="wood", seil="gold", eisen="gold", tief=0.66, gewicht="stone_d")
    blockstapel("pyr", (0.26, 0.6, P), 5, 5, 4, s=(0.22, 0.22, 0.17)); lathe("pyrs", (0.26, 0.6, P + 0.72), [(0.2, 0), (0, 0.22)], "gold", n=4, a0=math.pi / 4, smooth=False, olw=OLW_S)
    lore("lore", (1.06, -0.24, P + 0.02), rz=-4, kasten="roof", rand="gold", inhalt="stein"); fire("feuer", (1.1, 0.98, P), s=0.72, bowl="gold"); garden(P, [(-0.66, 1.14, 0.5, "flower")])


def bruch_9():
    """Kosmos: Steinkreis aus Monolithen mit Sternzeichen, Bloecke umkreisen einen Planeten, Mond."""
    P = thema(9, S3)
    terrassen(P, kante="gold")
    c = (0.3, 0.42)
    cyl("kreis", (*c, P), 0.74, 0.07, "stone_d", n=32, olw=OLW_S); cyl("kreis_f", (*c, P + 0.06), 0.62, 0.03, "dome", n=32, olw=OLW_S)
    for k in range(7):
        a = math.radians(45 + 90 + 45 * k * 0.5 * 1.15 + 12); q = (c[0] + 0.62 * math.cos(a), c[1] + 0.62 * math.sin(a))
        box(f"mono{k}", (*q, P + 0.4), (0.13, 0.24, 0.72 + 0.06 * (k % 2)), "block", rz=math.degrees(a), bev=0.03)
    for k, (du, dv, q) in enumerate(((0, 0.0, 0.1), (-0.3, 0.12, 0.06), (0.3, 0.1, 0.07), (0.1, 0.3, 0.06))):
        v = Vector((*c, P + 0.1)) + R_SCR * du + TO_CAM * dv
        prism(f"kstern{k}", v, R_SCR, TO_CAM, (0, 0, 1), star_pts(q, q * 0.4, 4, 90), 0.01, "gold_l", olw=0, shadow=False)
    m = Vector((*c, P + 0.86)); planet("planet", m, 0.26)
    e = (-0.8, -0.8); z = P + 1.5
    cyl("obs_f", (*e, z), 0.38, 0.34, wallmat("stone", TOWER_PAT), n=28); cyl("obs_g", (*e, z + 0.33), 0.43, 0.08, "gold", n=28, olw=OLW_S); dome("obs_k", (*e, z + 0.4), 0.38, 0.42, "dome", n=28); dome_stars("obs_s", (*e, z + 0.4), 0.36, 0.4, ((-40, 22, 0.075), (-6, 48, 0.085), (34, 26, 0.08)))
    cyl("obs_d", (*e, z + 0.8), 0.025, 0.24, "gold", n=8, olw=OLW_S); sphere("obs_kn", (*e, z + 1.08), 0.07, "gold_l", seg=12, olw=OLW_S)
    ORBITS.append(dict(c=Vector((*e, z + 0.7)), u=Vector((0.74, 0, 0.1)), v=Vector((0, 0.74, -0.1)), n=3, period=8.0, r=0.12, color="#FFE9A6", kind="star"))
    for i, (p, s_, rz) in enumerate(((Vector((-0.72, 0.5, P + 1.66)), 0.3, 24), (Vector((0.56, -0.92, P + 1.4)), 0.26, -14))):
        with fx_layer(f"block{i}", "front_cut", move=(0, 5 if i % 2 else -5), period=3.4 + 0.5 * i, phase=0.3 * i):
            box(f"fb{i}", p, (s_, s_, s_ * 0.8), "block_l", bev=0.025, rz=rz); box(f"fbg{i}", p, (s_ + 0.02, s_ + 0.02, 0.05), "gold", rz=rz, olw=0)
    mond(Vector((*e, z + 1.3)) - TO_CAM * 0.5 + R_SCR * 0.7, 0.26); PARTS.append(dict(at=Vector((-0.4, -0.4, P + 2.6)), w=2.2, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF"))
    lore("lore", (1.06, -0.36, P + 0.02), rz=-4, kasten="dome", rand="gold", inhalt="stein"); blockstapel("st0", (-0.56, 1.06, P), 3, 2, 2, s=(0.24, 0.24, 0.18), rz=3); garden(P, [(1.14, 1.1, 0.46, "white")])


def bruch_10():
    """Goettlich: Marmorterrassen mit Tempeltor, der gefluegelte Grundstein traegt Kristallkrone und Heiligenschein."""
    P = thema(10, S3)
    terrassen(P, kante="gold")
    c = (-0.8, -0.8); z = P + 1.5
    saeulen("tempel", [(c[0] + sx * 0.3, c[1] + sy * 0.3) for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1))], z, 0.62, r=0.065, m="white")
    box("tempel_d", (*c, z + 0.66), (0.86, 0.86, 0.12), "marble", bev=0.02); box("tempel_g", (*c, z + 0.74), (0.92, 0.92, 0.06), "gold", olw=OLW_S); box("grundstein", (*c, z + 0.94), (0.5, 0.5, 0.36), "block_l", bev=0.03); box("grundstein_g", (*c, z + 0.94), (0.53, 0.53, 0.07), "gold", olw=OLW_S)
    crystal("tempelk", (*c, z + 0.26), 0.15, 0.2, 0.3, shadow=False); GLOWS.append(dict(at=Vector((*c, z + 0.3)) + TO_CAM * 0.3, r=0.5, color="#BFF4FF"))
    goettlich(c, z + 0.86, z + 1.1, off=0.4, span=1.0, k=0.7, schein=0.42)
    kran("kran", (-0.66, 0.1, P + 1.5), 0.96, (-0.1, 1), 0.9, blocklast(0.32, seil="gold"), m="gold", seil="gold_l", eisen="gold", tief=0.62, gewicht="crystal")
    kristallbund("k1", (0.24, -1.0, P + 1.06), 1.0, seed=3, glow="#BFF4FF"); kristallbund("k3", (0.78, -1.0, P + 0.52), 0.8, seed=6, glow="#BFF4FF")
    lore("lore", (1.02, 0.02, P + 0.02), rz=-6, kasten="marble", rand="gold", rad="gold", inhalt="stein"); blockstapel("st0", (0.34, 0.86, P), 3, 3, 3, s=(0.26, 0.26, 0.19), rz=4, kante="gold"); crystal("stk", (0.34, 0.86, P + 0.7), 0.1, 0.08, 0.26, shadow=False)
    garden(P, [(1.12, 0.96, 0.5, "white"), (-0.72, 1.14, 0.5, "white")])


BUILD = {
    "gold_mine": dict(slug="gold-mine", half=1.5, h=lambda L: 3.05 + 0.29 * (L - 1),   # Rathaus 4,0 .. 7,8
                      fn={1: mine_1, 2: mine_2, 3: mine_3, 4: mine_4, 5: mine_5, 6: mine_6, 7: mine_7, 8: mine_8, 9: mine_9, 10: mine_10}),
    "quarry": dict(slug="quarry", half=1.5, h=lambda L: 3.0 + 0.28 * (L - 1),
                   fn={1: bruch_1, 2: bruch_2, 3: bruch_3, 4: bruch_4, 5: bruch_5, 6: bruch_6, 7: bruch_7, 8: bruch_8, 9: bruch_9, 10: bruch_10}),
}

if __name__ == "__main__":
    bauen(BUILD)
