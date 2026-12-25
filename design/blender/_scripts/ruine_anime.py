"""Ruinen der Menschen im Anime-Look: liegen im Kampf dort, wo ein Gebaeude zerstoert wurde (Blender 5.2, EEVEE).

  blender -b --factory-startup --python ruine_anime.py -- ruin_3 1,2,3 <out_dir> [res] [tag] [nur_ebene]

ruin_4 = Rathaus (4 x 4), ruin_3 = 3 x 3, ruin_2 = 2 x 2, ruin_1 = Mauerstueck. Je zehn Stufen im Thema der
Rathausstufe (ART_STYLE 2.8): verbrannter Boden, Mauerstuempfe hinten, Schutthaufen mit Balken und Dachstuecken
und ein zerbrochenes Motiv der Stufe. Flach und nach vorn offen, damit Einheiten darauf gut zu sehen sind.
"""
import math, os, random, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import town_hall_anime as T
from wirtschaft_teile import *

N = int(TYP[-1])
S = {4: 3.3, 3: 2.6, 2: 1.72, 1: 0.86}[N]                  # Seitenlaenge des Truemmerfelds
K = S / 2.6                                                # Massstab gegenueber 3 x 3
Q = {4: 1.12, 3: 1.0, 2: 0.8, 1: 0.6}[N]                   # Groesse der Einzelteile
WAND = {1: "plaster", 2: "stone", 3: "stone", 4: "stone", 5: "stone", 6: "marble", 7: "stone", 8: "stone", 9: "stone", 10: "marble"}
KANTE = {1: "wood_d", 2: "stone_d", 3: "steel", 4: "gold", 5: "gold", 6: "gold", 7: "steel", 8: "gold", 9: "gold", 10: "gold"}
BALKEN = {7: "iron", 9: "wood_d", 10: "wood"}


def zackig(rnd, n, r, streu=0.12, eck=0.55):
    """Unregelmaessiger Umriss zwischen Kreis und Quadrat."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a)
        q = r * ((1 - eck) + eck / max(abs(c), abs(s))) * rnd.uniform(1 - streu, 1.0)
        pts.append((q * c, q * s))
    return pts


def boden(rnd):
    """Verbrannte Erde: dunkler Fleck, darauf hellerer Ascherand und Risse."""
    farbe("asche", "#6B5A52", (0.62, 0.58, 0.78), 0.2, 0.3)
    prism("fleck", (0, 0, 0.0), X, (0, 1, 0), Z, zackig(rnd, 22, S * 0.47), 0.024, "asche", olw=0, shadow=False)
    prism("brand", (-0.04 * K, -0.04 * K, 0.02), X, (0, 1, 0), Z, zackig(rnd, 18, S * 0.36), 0.012, "asche_d", olw=0, shadow=False)


def auf(x, y):
    """Hoehe der Schuttoberflaeche an einer Stelle."""
    z = 0.03
    for ob in FELSEN:
        bv = BVHTree.FromPolygons([v.co.copy() for v in ob.data.vertices], [list(p.vertices) for p in ob.data.polygons])
        h = bv.ray_cast(Vector((x, y, 6)), Vector((0, 0, -1)))
        if h[0] is not None:
            z = max(z, h[0].z)
    return z


def stumpf_wand(name, face, plane, u0, u1, h0, h1, m, rnd, kante=None, balken=None):
    """Mauerrest mit gezackter Oberkante, von h0 (bei u0) auf h1 fallend; Innenseite zeigt zur Kamera."""
    n = max(3, round(abs(u1 - u0) / 0.2)); d = 0.15 * Q; oben = []
    for i in range(n + 1):
        t = i / n; h = h0 + (h1 - h0) * t ** 1.5 + rnd.uniform(-0.05, 0.05) * Q; u = u0 + (u1 - u0) * t
        oben.append((u, max(0.06, h)))
        if i < n:
            oben.append((u + (u1 - u0) / n * 0.55, max(0.06, h - rnd.uniform(0.04, 0.17) * Q)))
    pts = [(u0, 0.0)] + oben + [(u1, 0.0)]
    if (u1 - u0 < 0) == (face == 'y'):
        pts = pts[::-1]
    fprism(name, face, plane, pts, d, m, olw=OLW)
    if kante:                                              # Sockelleiste im Metall der Stufe
        fprism(name + "_k", face, plane + d, [(u0, 0.05), (u1, 0.05), (u1, 0.12 * Q + 0.05), (u0, 0.12 * Q + 0.05)][::1 if (u1 > u0) else -1], 0.03, kante, olw=OLW_S)
    if balken:
        for i, t in enumerate((0.06, 0.5)):
            u = u0 + (u1 - u0) * t; box(f"{name}_b{i}", fp(face, plane, u, (h0 + (h1 - h0) * t ** 1.5) / 2 + 0.04, d + 0.02), fs(face, 0.1 * Q, h0 + (h1 - h0) * t ** 1.5 + 0.08, 0.07), balken, bev=0.008, olw=OLW_S)


def balken(name, a, b, r=0.05, m="wood_d", ende="schnitt"):
    """Gebrochener Balken mit heller Bruchstelle."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized()
    rod(name, a, b, r, m, n=6, olw=OLW_S * 1.1)
    if ende:
        rod(name + "_e", b, b + d * 0.02, r * 0.8, ende, n=6, olw=0, shadow=False)


def dachstueck(name, c, l, w, rz, neig, m="roof", rand="roof_l"):
    """Abgerissenes Dachstueck mit Ziegelreihen, liegt schraeg auf dem Schutt."""
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(neig), 4, 'Y')
    alt = set(bpy.data.objects.keys()); reihen = 3
    for i in range(reihen):
        x = -l / 2 + l * (i + 0.5) / reihen; q = w * (1.0, 0.86, 0.94)[i]
        box(f"{name}_r{i}", (x, (w - q) / 2 * (1 if i % 2 else -1), 0.05 + 0.028 * i), (l / reihen + 0.06, q, 0.06), m if i % 2 else rand, bev=0.014, olw=OLW_S * 1.1)
    for i, y in enumerate((-w * 0.3, w * 0.28)):
        box(f"{name}_l{i}", (0.05, y, 0.0), (l + 0.16, 0.06 * Q, 0.06), "wood", bev=0.006, olw=OLW_S)
    for ob in bpy.data.objects:
        if ob.name not in alt and ob.type == 'MESH':
            ob.data.transform(M)


def saeulenrest(name, c, r, h, kopf="gold", m="white", liegend=None):
    """Stehender Saeulenstumpf mit Bruchkante; liegend = Winkel: umgestuerztes Stueck mit Kapitell davor."""
    lathe(name, c, [(r * 1.25, 0), (r * 1.25, 0.07), (r, 0.08), (r * 0.97, h)], m, n=14, olw=OLW_S * 1.2); lathe(name + "_br", (c[0], c[1], c[2] + h), [(r * 0.95, 0), (r * 0.5, 0.09), (0, 0.03)], m, n=5, smooth=False, olw=OLW_S, shadow=False)
    if liegend is not None:
        a = math.radians(liegend); d = Vector((math.cos(a), math.sin(a), 0)); p = Vector(c) + d * (r * 2.6); p.z = r + 0.03
        rod(name + "_l", p, p + d * h * 1.5, r, m, n=14, olw=OLW_S * 1.2); rod(name + "_lk", p + d * h * 1.5, p + d * (h * 1.5 + 0.1), r * 1.35, kopf, n=14, olw=OLW_S)


def fahne(name, c, kipp, L=0.5):
    """Schiefer, abgebrochener Mast mit zerrissenem blauem Tuch, das noch weht."""
    a = math.radians(kipp); c = Vector(c); d = R_SCR * math.sin(a) + Vector((0, 0, math.cos(a))); h = 0.95 * Q
    rod(name + "_mast", c, c + d * h, 0.032 * Q + 0.006, "wood_d", n=8, olw=OLW_S); sphere(name + "_kn", c + d * (h + 0.03), 0.052, "gold", seg=12, olw=OLW_S)
    p = c + d * (h - 0.05); H = 0.3 * Q; L *= Q
    with fx_layer(name + "_tuch", "front_cut", cloth="flag", amp=2.2 * L / 0.6):
        cam_prism(name + "_tuch", p + R_SCR * 0.02, [(0, -H), (L * 0.4, -H * 0.94), (L * 0.52, -H * 0.62), (L * 0.78, -H * 0.9), (L * 0.7, -H * 0.5), (L, -H * 0.4), (L * 0.84, -H * 0.12), (L * 0.6, 0.0), (0, 0)], 0.03, "flag", olw=OLW_S)


def schutt(L, rnd):
    """Haufen, Bloecke, Balken und Dachstuecke der Grundausstattung."""
    farbe("schutt", PAL["block"][0] if L != 1 else "#C9B08C", PAL["block"][1], 0.2, 0.26)
    if L in (6, 10):
        farbe("schutt", "#D9D3E0", (0.68, 0.68, 0.92), 0.4, 0.2)
    for i, (x, y, r, h, o) in enumerate(((-0.24, -0.2, 0.74, 0.42, 0.42), (0.34, -0.42, 0.42, 0.24, 0.5), (-0.44, 0.38, 0.44, 0.26, 0.5), (0.3, 0.26, 0.34, 0.15, 0.6))[: 4 if N > 2 else 3]):
        fels(f"haufen{i}", (x * K, y * K, 0.0), r * K, h * (0.5 + 0.5 * K), seed=11 * L + i, oben=o, ton="schutt", unten=1.05)
    b = BALKEN.get(L, "wood_d"); kante = KANTE[L]
    plaetze = [(0.02, -0.62), (0.62, -0.1), (-0.62, 0.08), (0.14, 0.52), (0.72, 0.52), (-0.1, 0.86), (0.86, -0.62), (-0.66, 0.78), (-0.1, 0.05), (0.46, 0.9), (0.95, 0.2)]
    for i, (x, y) in enumerate(plaetze[: {4: 11, 3: 9, 2: 6}[N]]):
        x, y = x * K + rnd.uniform(-0.05, 0.05), y * K + rnd.uniform(-0.05, 0.05); q = Q * rnd.uniform(0.16, 0.25)
        box(f"block{i}", (x, y, auf(x, y) + q * 0.28), (q * 1.25, q, q * 0.82), ("block", "block_l", "block_d")[i % 3], bev=0.022, olw=OLW_S * 1.1,
            rot=(math.radians(rnd.uniform(-22, 22)), math.radians(rnd.uniform(-22, 22)), math.radians(rnd.uniform(0, 90))))
    r = 0.045 * Q + 0.008; e = "schnitt" if b.startswith("wood") else None
    z = auf(-0.2 * K, -0.2 * K)
    sp = (lambda x, y: (x, y)) if L % 2 else (lambda x, y: (y, x))      # jede zweite Stufe seitenverkehrt
    def ort(x, y, h):
        return (*sp(x * K, y * K), h)
    balken("ba0", ort(-0.74, -0.1, 0.1), ort(-0.02, -0.66, z + 0.3 * Q), r, b, e); balken("ba1", ort(0.24, 0.76, 0.06), ort(-0.42, 0.06, z + 0.26 * Q), r, b, e)
    if N > 2:
        balken("ba2", ort(-0.36, 1.0, 0.07), ort(0.26, 0.9, 0.12), r, b, e); balken("ba3", ort(0.92, -0.98, 0.07), ort(0.72, -0.3, 0.2), r, b, e)
    x, y = sp(-0.46 * K, 0.36 * K); dachstueck("dach0", (x, y, auf(x, y) + 0.1), 0.62 * Q, 0.6 * Q, 62 if L % 2 else 12, 30)
    if N > 2:
        x, y = sp(0.4 * K, -0.56 * K); dachstueck("dach1", (x, y, auf(x, y) + 0.09), 0.52 * Q, 0.48 * Q, 8 if L % 2 else 70, 26)
    return z


def flamme(name, p, s):
    """Kleine flackernde Flamme (eigene Ebene)."""
    with fx_layer(name, "front_cut", swing=6.0, period=0.8, pivot=p):
        for i, (du, k) in enumerate(((0, 1.0), (-0.1, 0.62), (0.1, 0.72))):
            lathe(f"{name}{i}", p + R_SCR * du * s, [(0.075 * s * k, 0), (0.12 * s * k, 0.1 * s * k), (0.065 * s * k, 0.27 * s * k), (0, 0.46 * s * k)], "flamme", n=12, olw=OLW_S * 0.7, shadow=False)
        lathe(name + "_kern", p + TO_CAM * 0.12 * s, [(0.03 * s, 0.0), (0.065 * s, 0.08 * s), (0, 0.25 * s)], "flamme_l", n=10, olw=0, shadow=False)


def glut(orte, rauch=1):
    """Kleine Braende, Funken und Rauch (bewegt die App)."""
    for i, (x, y) in enumerate(orte):
        p = Vector((x * K, y * K, auf(x * K, y * K) + 0.05)); GLOWS.append(dict(at=p, r=0.34 * Q, color="#FF8A3C"))
        flamme(f"flamme{i}", p - Vector((0, 0, 0.05)), (1.0, 0.72, 0.62)[i] * Q)
        if i < rauch:
            SMOKE.append(p + Vector((0, 0, 0.3 * Q)))
    PARTS.append(dict(at=Vector((orte[0][0] * K, orte[0][1] * K, 0.55 * Q)), w=0.9 * K, h=0.9 * Q, n=5, period=2.2, kind="ember", color="#FF9A3C"))


def waende(L, rnd):
    a = -S * 0.42; m = wallmat(WAND[L], T.TOWER_PAT) if WAND[L] != "plaster" else "plaster"; h = {4: 0.95, 3: 0.8, 2: 0.6}[N]
    k = None if L in (1, 2) else KANTE[L]; b = "wood_d" if L == 1 else None
    stumpf_wand("wx", 'x', a, a, a + S * 0.62, h, 0.2, m, rnd, k, b); stumpf_wand("wy", 'y', a, a, a + S * 0.5, h * 0.94, 0.14, m, rnd, k, b)


# ---------------------------------------------------------------- Motive der Stufen (Mitte des Haufens, z = Oberkante)
def motiv(L, z):
    c = Vector((-0.16 * K, -0.16 * K, z)); vx, vy = 0.62 * K, 0.7 * K
    if L == 1:
        barrel("fass", (vx, -0.2 * K, 0.03), 0.13 * Q, 0.28 * Q)
        with vorn((0.02 * K, 0.78 * K, 0.1), kipp=64, s=Q):
            box("lat", (0, 0, 0.1), (0.05, 0.05, 0.5), "wood_d", olw=OLW_S); box("lak", (0, 0, 0.4), (0.2, 0.18, 0.2), "glass", bev=0.01, olw=OLW_S, shadow=False); box("lad", (0, 0, 0.53), (0.26, 0.24, 0.06), "iron", olw=OLW_S)
    elif L == 2:
        with vorn(c + Vector((0.2 * K, 0.2 * K, 0.16 * Q)), kipp=-24, s=Q):
            scheibe("uhr", (0, 0, 0), 0.27, 0.07, "gold"); scheibe("uhr_b", (0, -0.03, 0), 0.215, 0.06, "clockf", olw=0)
            for i, (w, l) in enumerate(((35, 0.17), (150, 0.12))):
                with lokal((0, -0.1, 0), kipp=w):
                    platte(f"zeiger{i}", [(-0.018, -0.02), (0.018, -0.02), (0.012, l), (-0.012, l)], 0.012, "dark", olw=0, shadow=False)
            platte("riss", [(-0.2, 0.09), (-0.06, 0.02), (-0.09, -0.05), (0.03, -0.2), (-0.04, -0.05), (-0.01, 0.03)], 0.012, "stone_d", y=-0.09, olw=0, shadow=False)
        box("kamin", (-0.62 * K, -0.5 * K, 0.42 * Q), (0.24 * Q, 0.24 * Q, 0.84 * Q), wallmat("stone_d", T.TOWER_PAT), bev=0.02)
    elif L == 3:
        with lokal(c + Vector((0.12 * K, 0.18 * K, 0.0)), kipp=-20, dreh=60, s=Q):
            lathe("helm", (0, 0, 0), [(0.3, 0), (0.29, 0.08), (0.19, 0.28), (0.05, 0.44), (0, 0.7)], "stahl", n=16, olw=OLW); torus("helm_r", (0, 0, 0.04), 0.3, 0.035, "gold", n=26, k=6, olw=OLW_S)
        for i, (x, y, r, m) in enumerate(((0.62, 0.3, 0.24, "gold"), (0.18, 0.86, 0.17, "kupfer"))):
            with vorn((x * K, y * K, r * 0.62 * Q), kipp=20 * i - 12, s=Q):
                platte(f"rad{i}", rad_pts(r, 9), 0.07, m); scheibe(f"rad{i}n", (0, -0.06, 0), r * 0.45, 0.03, "iron")
    elif L == 4:
        kristallbund("kb0", (0.5 * K, 0.42 * K, 0.03), 0.95 * Q, seed=3); kristallbund("kb1", (-0.3 * K, 0.95 * K, 0.03), 0.7 * Q, seed=5)
        torus("ring", c + Vector((0, 0, 0.04)), 0.42 * Q, 0.045 * Q, "gold", n=36, k=8, rot=(28, -34, 0), olw=OLW_S, part="back"); torus("ring2", (0.72 * K, -0.44 * K, 0.1), 0.32 * Q, 0.045 * Q, "gold", n=36, k=8, rot=(8, 6, 40), olw=OLW_S, part="front")
        with fx_layer("splitter", "front", move=(0, -4), period=3.0, phase=0.2):
            crystal("schwebe", c + Vector((0, 0, 0.5 * Q)), 0.13 * Q, 0.16 * Q, 0.26 * Q, tilt=(16, -12, 0), shadow=False)
        GLOWS.append(dict(at=c + Vector((0, 0, 0.5 * Q)), r=0.5 * Q, color="#8DEBFF"))
    elif L == 5:
        with lokal(c + Vector((0.14 * K, 0.14 * K, -0.02)), kipp=-24, dreh=48, s=0.72 * Q):
            crown("krone", (0, 0, 0), 0.46)
        saeulenrest("sl", (0.74 * K, -0.5 * K, 0.03), 0.11 * Q, 0.36 * Q, liegend=74)
    elif L == 6:
        saeulenrest("sl", (0.66 * K, -0.46 * K, 0.03), 0.13 * Q, 0.46 * Q, liegend=70, m="marble"); saeulenrest("sl2", (-0.5 * K, 0.74 * K, 0.03), 0.12 * Q, 0.3 * Q, m="marble")
        fels("inselrest", (-0.12 * K, -0.12 * K, z - 0.06), 0.36 * Q, 0.3 * Q, seed=8, oben=0.8, ton="fels"); cyl("gras", (-0.12 * K, -0.12 * K, z + 0.2 * Q), 0.3 * Q, 0.07, "leaf", n=14, olw=OLW_S); tanne("baum", (-0.2 * K, -0.2 * K, z + 0.24 * Q), 0.34 * Q)
        with fx_layer("wolke", "front", move=(4, 0), period=7.0, phase=0.0):
            cloud("wolke", (0.62 * K, 0.62 * K, 0.2 * Q), 0.3 * Q, seed=4, puffs=6)
    elif L == 7:
        with lokal(c + Vector((0.1 * K, 0.1 * K, -0.04)), kipp=-34, dreh=52, s=Q):
            cyl("spule", (0, 0, 0), 0.07, 0.66, "iron", n=12, olw=OLW_S)
            for k in range(3):
                torus(f"spr{k}", (0, 0, 0.26 + 0.14 * k), 0.17 - 0.025 * k, 0.036, "steel", n=24, k=8, olw=OLW_S * 0.8, shadow=False)
            sphere("spk", (0, 0, 0.74), 0.11, "glass_m", seg=16, olw=OLW_S, shadow=False)
        p = Matrix.Translation(c + Vector((0.1 * K, 0.1 * K, -0.04))) @ Matrix.Rotation(math.radians(52), 4, 'Z') @ Matrix.Rotation(math.radians(-34), 4, 'Y') @ Vector((0, 0, 0.74 * Q))
        ARCS.append(dict(at=p, r=0.34 * Q, color="#C9F6FF")); GLOWS.append(dict(at=p, r=0.44 * Q, color="#8DEBFF"))
        with vorn((0.4 * K, 0.98 * K, 0.24 * Q), kipp=18, s=Q):
            platte("blitz", [(0.09, 0.3), (-0.17, -0.05), (-0.02, -0.02), (-0.09, -0.3), (0.19, 0.07), (0.03, 0.04)], 0.05, "glass_m", olw=OLW_S, shadow=False)
    elif L == 8:
        m = c + Vector((0, 0, 0.12 * Q)); r = 0.44 * Q
        cam_prism("strahl", m - TO_CAM * 0.05, [p for p in star_pts(r * 1.42, r * 1.04, k=12, rot=90)], 0.04, "sun", olw=OLW_S, shadow=False); cam_prism("sonne", m, circle(0, 0, r, 30), 0.07, "gold", olw=OLW_S * 1.2); cam_prism("sonne_k", m + TO_CAM * 0.05, circle(0, 0, r * 0.76, 30), 0.04, "sun_l", olw=0, shadow=False)
        cam_prism("sonne_r", m + TO_CAM * 0.09, [(-r * 0.2, r * 0.76), (0.05 * r, r * 0.3), (-0.12 * r, 0.02), (0.14 * r, -r * 0.5), (0.0, 0.05), (0.18 * r, r * 0.34)], 0.02, "gold", olw=0, shadow=False)
        saeulenrest("sl", (0.7 * K, -0.5 * K, 0.03), 0.12 * Q, 0.38 * Q, m="stone", liegend=74)
        with lokal((-0.28 * K, 0.86 * K, 0.08), kipp=66, dreh=80, s=Q):
            onion_k("zw", (0, 0, 0), 0.2, 0.36, m="roof")
    elif L == 9:
        m = c + Vector((0.08 * K, 0.08 * K, 0.14 * Q)); r = 0.32 * Q
        sphere("planet", m, r, "planet", seg=26, olw=OLW * 0.9); torus("ring", m, r * 1.6, 0.036 * Q, "gold", n=44, k=8, rot=(26, -20, 0), olw=OLW_S, shadow=False)
        dome("kuppel", (0.62 * K, -0.4 * K, 0.0), 0.3 * Q, 0.26 * Q, "dome", ribs=4, rib="gold")
        for i, (x, y, q) in enumerate(((0.22, 0.86, 0.17), (0.82, 0.34, 0.13))):
            with vorn((x * K, y * K, q * 0.9 * Q), kipp=16 - 30 * i, s=Q):
                platte(f"stern{i}", star_pts(q, q * 0.42, 5, 90), 0.06, "gold_l")
        PARTS.append(dict(at=m, w=1.4 * K, h=0.9 * Q, n=5, period=4.4, kind="star", color="#E3D8FF")); GLOWS.append(dict(at=m, r=0.6 * Q, color="#B9A6FF"))
    else:
        torus("schein", c + Vector((0.02, 0.02, 0.22 * Q)), 0.42 * Q, 0.045 * Q, "gold", n=40, k=8, rot=(52, -40, 0), olw=OLW_S)
        rm = Euler((math.radians(52), math.radians(-40), 0)).to_matrix(); mr = c + Vector((0.02, 0.02, 0.22 * Q))       # Strahlen am umgestuerzten Ring, einer fehlt
        for k in range(7):
            w = 2 * math.pi * k / 8 + 0.3; n = rm @ Vector((math.cos(w), math.sin(w), 0)); zacke(f"strahl{k}", mr + n * 0.43 * Q, n, (0.085 if k % 2 else 0.055) * Q, (0.36 if k % 2 else 0.2) * Q, "crystal" if k % 2 else "gold_l", sides=4)
        kristallbund("krone", c + Vector((0.34 * K, 0.06 * K, -0.1)), 1.15 * Q, seed=3); kristallbund("kb", (0.2 * K, 0.98 * K, 0.03), 0.8 * Q, seed=5)
        saeulenrest("sl", (0.78 * K, -0.56 * K, 0.03), 0.12 * Q, 0.44 * Q, liegend=76, m="white"); saeulenrest("sl2", (-0.56 * K, 0.8 * K, 0.03), 0.11 * Q, 0.28 * Q)
        PARTS.append(dict(at=c + Vector((0, 0, 0.5 * Q)), w=1.3 * K, h=1.0 * Q, n=3, period=5.0, kind="mote", color="#FFF3C4"))


def gebaeude(L):
    rnd = random.Random(100 * N + L); thema_farben(L); boden(rnd); waende(L, rnd); z = schutt(L, rnd); motiv(L, z)
    if N > 2:
        fahne("fahne", (-0.86 * K, 0.62 * K, 0.0) if L % 2 else (0.5 * K, -0.98 * K, 0.0), 17 if L % 2 else -20)
    orte = ((0.52, 0.04), (-0.14, 0.62), (0.08, 0.98)) if L % 2 else ((0.04, 0.52), (0.62, -0.14), (0.98, 0.08))
    glut(orte[: {4: 3, 3: 2, 2: 1}[N]], rauch=2 if N == 4 else 1)


def mauer(L):
    """Bresche: ein paar flache Brocken, darueber laufen Einheiten hindurch."""
    rnd = random.Random(40 + L); thema_farben(L); farbe("asche", "#6B5A52", (0.62, 0.58, 0.78), 0.2, 0.3)
    prism("fleck", (0, 0, 0.0), X, (0, 1, 0), Z, zackig(rnd, 14, 0.36, 0.22, 0.4), 0.02, "asche", olw=0, shadow=False)
    m = "wood" if L == 1 else "block"
    for i, (x, y, q) in enumerate(((-0.24, -0.1, 0.2), (-0.08, -0.27, 0.16), (0.24, 0.14, 0.15), (0.06, 0.28, 0.17), (0.02, -0.02, 0.1), (0.29, -0.16, 0.1))):
        box(f"brocken{i}", (x, y, q * 0.36 + 0.015), (q * 1.2, q, q * 0.8), (m, m + ("_d" if L == 1 else "_l"), m + "_d")[i % 3], bev=0.018, olw=OLW_S * 1.1,
            rot=(math.radians(rnd.uniform(-18, 18)), math.radians(rnd.uniform(-18, 18)), math.radians(rnd.uniform(0, 90))))
    if L == 1:
        balken("pfahl", (-0.3, 0.2, 0.05), (0.14, 0.02, 0.1), 0.04, "wood_d")
    elif L in (3, 7):
        rod("stange", (-0.3, 0.2, 0.05), (0.16, 0.06, 0.09), 0.03, "steel", n=8, olw=OLW_S)
    elif L in (4, 9, 10):
        for i, (x, y) in enumerate(((-0.02, 0.12), (-0.3, 0.12))):
            zacke(f"kr{i}", Vector((x, y, 0.02)), Vector((0.4 - 0.7 * i, 0.3, 1)), 0.055, 0.2, {4: "crystal", 9: "planet", 10: "crystal"}[L], sides=6, shadow=False)
    if L in (5, 6, 8, 10):
        box("gold", (0.12, 0.05, 0.05), (0.24, 0.1, 0.07), "gold", bev=0.012, rz=34, olw=OLW_S)


FN = {L: (lambda L=L: (mauer if N == 1 else gebaeude)(L)) for L in range(1, 11)}
HOCH = {4: 2.6, 3: 2.2, 2: 1.7, 1: 0.5}[N]
BUILD = {TYP: dict(slug=f"ruin-{N}", half=N / 2, h=lambda L: HOCH, fn=FN)}

if __name__ == "__main__":
    bauen(BUILD)
