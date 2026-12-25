"""Dungeon-Portal im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python portal_anime.py -- dungeon_portal <stufen> <out_dir> [res] [tag] [nur_ebene]

Erkennungszeichen: stehender Runenring mit Drachenhoernern, darin ein violetter Wirbel, links und rechts Pfeiler mit
Seelenfeuer, davor ein runder Platz mit Stufen. Er steht auf der Portalinsel vor der Kueste (boden_anime.py).
Zwei Zustaende: Alle Ebenen, deren Name mit "offen_" beginnt (Wirbel, Feuer, Runenlicht), und Schein/Funken mit offen=True zeigt die App nur, solange der
Dungeon offen ist. Ohne sie ist der Ring mit einer Steinscheibe, Ketten und Schloss versiegelt; das liegt im Grundbild.
Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
"""
import math, os, random, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import town_hall_anime as T
from wirtschaft_teile import *

S = 1 / math.cos(math.radians(EL))                         # so viel hoeher als breit, dann ist der Ring im Bild rund
RI, RO, D = 0.86, 1.15, 0.40                               # Loch, Aussenrand und Tiefe des Rings
VIOLETT = "#B07BFF"

BASE_PAL.update({
    "w0": ("#2A1266", None, 0, True), "w1": ("#4C22A8", None, 0, True), "w2": ("#7A3FE0", None, 0, True), "w3": ("#AE78FF", None, 0, True), "w4": ("#E9D8FF", None, 0, True),
    "arm": ("#AE78FF", None, 0, True), "arm_l": ("#E9D8FF", None, 0, True),
    "siegel": ("#544885", (0.62, 0.58, 0.90), 0, False), "siegel_d": ("#3C3268", (0.62, 0.58, 0.90), 0, False), "siegel_l": ("#7B6DB4", (0.62, 0.58, 0.90), 0, False),
    "rune0": ("#6E5BB0", None, 0, True), "rune1": ("#B14BFF", None, 0, True), "auge": ("#C45CFF", None, 0, True),
    "seele": ("#9A55F5", None, 0, True), "seele_l": ("#F0E2FF", None, 0, True),
    "horn": ("#EADFC8", (0.68, 0.58, 0.76), 0, False), "horn_d": ("#B79F80", (0.66, 0.56, 0.74), 0, False),
    "amethyst": ("#A46BFF", (0.52, 0.44, 0.94), 1.0, False),
})


def pt(x, z, t=0.0):
    """Punkt in der Ebene des Rings: x = Bild-rechts, z = Hoehe, t = zur Kamera."""
    return R_SCR * x + TO_CAM * t + Vector((0, 0, z))


def rund(r, a0=0.0, a1=360.0, n=48):
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), S * r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + (a1 - a0 < 360))]


def bogen(r0, r1, a0, a1, n=5):
    return rund(r1, a0, a1, n) + rund(r0, a0, a1, n)[::-1]


# ---------------------------------------------------------------- Platz
def platz(L, borte=None, rand="block_d", ton="block", n=14):
    """Runder Platz aus zwei Stufen mit Steinplatten und kleiner Treppe zur Kamera; gibt die Oberkante zurueck."""
    z = 0.0
    for t, (r, h) in enumerate(((1.44, 0.13), (1.20, 0.13))):
        lathe(f"platz{t}", (0, 0, z), [(r, 0), (r, h)], "fels_d" if t == 0 else "fels", n=40, smooth=True, sharp=35, olw=OLW)
        lathe(f"platzr{t}", (0, 0, z + h - 0.045), [(r + 0.03, 0), (r + 0.03, 0.05), (r - 0.02, 0.062)], borte or rand, n=40, olw=OLW_S)
        z += h
        r2 = r if t else r + 0.02
        for i in range(n + 6 * (1 - t)):
            m = n + 6 * (1 - t); a0, a1 = (2 * math.pi * (i + q) / m for q in (0.012, 0.988)); r0 = 0.5 if t else 1.16
            p = [(q * math.cos(a), q * math.sin(a)) for q, ws in ((r2 - 0.07, (a0, (a0 + a1) / 2, a1)), (r0, (a1, (a0 + a1) / 2, a0))) for a in ws]
            T.prism(f"pl{t}_{i}", (0, 0, z - 0.02), (1, 0, 0), (0, 1, 0), (0, 0, 1), p, 0.045, (ton, ton + "_l", ton, ton + "_d")[(i * 5 + t) % 4], olw=OLW_S * 0.8, smooth=False)
    cyl("plm", (0, 0, z - 0.02), 0.5, 0.045, ton + "_l", n=30, olw=OLW_S * 0.8)
    for i, (q, h) in enumerate(((1.30, 0.17), (1.52, 0.085))):
        box(f"treppe{i}", TO_CAM * q + Vector((0, 0, h / 2)), (0.24, 0.92 + 0.08 * i, h), ton + "_l" if i == 0 else ton, rz=45, bev=0.02, olw=OLW_S)
    return z + 0.025


# ---------------------------------------------------------------- Ring, Siegel, Wirbel
def ring(zc, mats, n=14, d=D, luecke=1.1, r0=RI, r1=RO, versatz=0.0, runen=(), sharp=0.0):
    """Runenring aus Keilsteinen; versatz = jeder zweite Stein ragt heraus. runen = Nummern der Steine mit Zeichen."""
    for i in range(n):
        a0, a1 = 90 + 360 * (i - 0.5) / n, 90 + 360 * (i + 0.5) / n; v = versatz * (i % 2)
        cam_prism(f"keil{i}", pt(0, zc), bogen(r0, r1 + v, a0 + luecke, a1 - luecke, 4), d + v * 0.8, mats[i % len(mats)], olw=OLW, smooth=False)
        if i in runen:
            rune(f"rune{i}", (r0 + r1) / 2, (a0 + a1) / 2, zc, d / 2 + v * 0.4, i)
    cam_prism("ringinnen", pt(0, zc, -0.02), bogen(r0 - 0.05, r0 + 0.02, 0, 359.9, 60), d * 0.86, "gold" if CUR_L[0] in (5, 6, 8, 10) else ("steel" if CUR_L[0] in (3, 7) else mats[-1]), olw=OLW_S, smooth=False)


GLYPHEN = ([(-0.05, -0.09), (0.05, -0.09), (0.05, 0.09), (-0.05, 0.09)], star_pts(0.105, 0.04, 4, 90), [(-0.085, -0.075), (0.085, -0.075), (0.0, 0.10)], star_pts(0.095, 0.05, 3, 90))


def rune(name, r, a, zc, t, k):
    """Schriftzeichen auf einem Keilstein: matt im Grundbild, leuchtend in der Ebene offen_runen."""
    w = math.radians(a - 90); g = GLYPHEN[k % len(GLYPHEN)]
    p = [(u * math.cos(w) - v * math.sin(w), u * math.sin(w) + v * math.cos(w)) for u, v in g]
    c = pt(r * math.cos(math.radians(a)), zc + S * r * math.sin(math.radians(a)), t)
    cam_prism(name, c + TO_CAM * 0.004, p, 0.02, "rune0", olw=0, shadow=False, smooth=False)
    RUNEN.append((name, c, p))


def runenlicht():
    with fx_layer("offen_runen", "front_cut", move=(0, 0), period=4.0):
        for name, c, p in RUNEN:
            cam_prism(name + "_an", c + TO_CAM * 0.03, p if name.startswith("auge") else [(u * 1.15, v * 1.15) for u, v in p], 0.02, "auge" if name.startswith("auge") else "rune1", olw=0, shadow=False, smooth=False)
    for i, (_, c, _) in enumerate(RUNEN):
        GLOWS.append(dict(at=c + TO_CAM * 0.1, r=0.2, color=VIOLETT, offen=True))


def kette(name, a, b, m="iron", r=0.075):
    """Kette aus ovalen Gliedern zwischen zwei Punkten der Ringebene."""
    a, b = Vector(a), Vector(b); d = (b - a); n = max(2, round(d.length / (r * 1.75))); d.normalize()
    q = Matrix((d, TO_CAM, d.cross(TO_CAM))).transposed().to_4x4()
    for i in range(n):
        ob = torus(f"{name}{i}", (0, 0, 0), r, r * 0.34, m, n=16, k=6, olw=OLW_S * 0.9, shadow=False)
        M = Matrix.Translation(a + (b - a) * (i + 0.5) / n) @ q @ Matrix.Rotation(math.radians(90 if i % 2 == 0 else 25), 4, 'X') @ Matrix.Diagonal((1.35, 0.85, 1.0, 1.0))
        ob.data.transform(M)


def siegel(zc, eisen="iron", schloss="gold"):
    """Verschlossen: Steinscheibe mit mattem Stern, gekreuzte Ketten und Vorhaengeschloss."""
    cam_prism("siegel", pt(0, zc, -0.17), rund(RI + 0.03, n=60), 0.06, "siegel_d", olw=0, smooth=False)
    cam_prism("siegel_r", pt(0, zc, -0.135), bogen(RI * 0.66, RI * 0.76, 0, 359.9, 60), 0.02, "siegel_l", olw=0, shadow=False, smooth=False)
    cam_prism("siegel_s", pt(0, zc, -0.135), [(u, v * S) for u, v in star_pts(RI * 0.62, RI * 0.24, 4, 90)], 0.02, "siegel", olw=0, shadow=False, smooth=False)
    q = RI * 0.72
    for k, sg in enumerate((-1, 1)):
        kette(f"kette{k}_", pt(-q * sg, zc + q * S, -0.10), pt(q * sg, zc - q * S * 0.92, -0.10), eisen)
    c = pt(0, zc - 0.03, -0.085)
    cam_prism("schloss_b", c + Vector((0, 0, 0.13)), bogen(0.085, 0.145, 0, 180, 12), 0.06, "steel", olw=OLW_S, smooth=False)
    cam_prism("schloss", c, [(-0.19, -0.17), (0.19, -0.17), (0.21, 0.06), (0.15, 0.13), (-0.15, 0.13), (-0.21, 0.06)], 0.12, schloss, olw=OLW_S * 1.2, smooth=False)
    cam_prism("schloss_l", c + TO_CAM * 0.065, circle(0, 0.0, 0.05, 14) , 0.02, "dark", olw=0, shadow=False); cam_prism("schloss_k", c + TO_CAM * 0.065, [(-0.022, 0.0), (0.022, 0.0), (0.04, -0.11), (-0.04, -0.11)], 0.02, "dark", olw=0, shadow=False)


def arme(name, c, r0, r1, n, dreh, breit, m, wo=0.0):
    """Spiralarme in der Bildebene."""
    for k in range(n):
        au, inn = [], []
        for i in range(25):
            t = i / 24; a = 2 * math.pi * k / n + wo + math.radians(dreh) * t; r = r0 + (r1 - r0) * t; b = breit * math.sin(math.pi * min(1.0, 0.06 + 0.94 * t) ** 0.8) ** 0.75
            au.append(((r + b) * math.cos(a), (r + b) * math.sin(a))); inn.append(((r - b) * math.cos(a), (r - b) * math.sin(a)))
        kam_prism(f"{name}{k}", c, au + inn[::-1], 0.004, m, olw=0)


def wirbel(zc):
    """Offen: vier Lagen in der Bildebene. Grund steht still und wird vom Ring ausgeschnitten, die Arme drehen sich
    verschieden schnell innerhalb des sichtbaren Lochs (Mitte liegt durch die Ringtiefe etwas tiefer)."""
    c = pt(0, zc, 0.035)                                   # vor Ketten und Schloss
    with fx_layer("offen_grund", "front_cut", move=(0, 0), period=4.0):
        cam_prism("w_grund", c, rund(RI + 0.01, n=64), 0.01, "w0", olw=0, shadow=False, smooth=False)
        cam_prism("w_band", c + TO_CAM * 0.012, [(u * (1 + 0.035 * math.sin(7 * math.radians(6 * i))), v * (1 + 0.035 * math.sin(7 * math.radians(6 * i)))) for i, (u, v) in enumerate(rund(RI * 0.90, n=60))], 0.01, "w1", olw=0, shadow=False, smooth=False)
    m = pt(0, zc - 0.055 * S, 0.0); R = RI - 0.07
    for name, tempo, los in (("offen_arme_a", -24, 0.30), ("offen_arme_b", -52, 0.34), ("offen_arme_c", -92, 0.38)):
        with fx_layer(name, "front", spin=tempo, pivot=m):
            q = m + CAMD * los
            if name[-1] == "a":
                arme("wa", q, 0.10, R - 0.10, 5, 150, 0.10, "w2")
            elif name[-1] == "b":
                arme("wb", q, 0.12, R - 0.05, 4, 205, 0.050, "arm", 0.5)
                for k in range(4):
                    a = 0.5 + math.pi / 2 * k + math.radians(236); kam_prism(f"wbp{k}", q, circle((R - 0.10) * math.cos(a), (R - 0.10) * math.sin(a), 0.032, 12), 0.004, "arm_l", olw=0)
            else:
                kam_prism("wk0", q, circle(0, 0, 0.205, 30), 0.004, "arm", olw=0); arme("wc", q + CAMD * 0.01, 0.05, 0.36, 3, 230, 0.040, "arm_l"); kam_prism("wk1", q + CAMD * 0.02, circle(0, 0, 0.115, 24), 0.004, "w4", olw=0)
    GLOWS.append(dict(at=c + TO_CAM * 0.2, r=1.25, color=VIOLETT, offen=True)); GLOWS.append(dict(at=c + TO_CAM * 0.2, r=0.55, color="#E9D8FF", offen=True))
    PARTS.append(dict(at=pt(0, zc + 0.1, 0.4), w=1.9, h=2.2, n=12, period=3.2, kind="mote", color="#D9B8FF", offen=True))


# ---------------------------------------------------------------- Zierde
def horn(name, sg, zc, m="horn", spitze="horn_d", r=0.15, lang=1.0, wo=52, ringe=3):
    """Gebogenes Drachenhorn, waechst oben aus dem Ring."""
    a = math.radians(wo); q0 = Vector((sg * RO * math.cos(a), S * RO * math.sin(a))); pts = []
    for i in range(15):
        t = i / 14; w = math.radians(12 + 92 * t ** 0.9)          # erst nach aussen, dann nach oben und leicht zurueck
        pts.append((q0.copy(), r * (1 - t) ** 0.62 * (1 + 0.10 * (i % 4 == 1) * (i < 4 * ringe))))
        q0 += Vector((sg * math.cos(w), math.sin(w) * S)) * 0.056 * lang
    bm = bmesh.new(); alle = []
    for i, (p, rr) in enumerate(pts):
        v = (pts[min(i + 1, 14)][0] - pts[max(i - 1, 0)][0]).normalized(); quer = Vector((-v.y, v.x)); R = []
        for k in range(10):
            b = 2 * math.pi * k / 10; o = p + quer * max(rr, 0.004) * math.cos(b); R.append(bm.verts.new(pt(o.x, zc + o.y, max(rr, 0.004) * math.sin(b))))
        alle.append(R)
    for A, B in zip(alle, alle[1:]):
        for k in range(10):
            bm.faces.new((A[k], A[(k + 1) % 10], B[(k + 1) % 10], B[k]))
    bm.faces.new(alle[0][::-1]); bm.faces.new(alle[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = mk(name, bm, m, smooth=True, sharp=50, olw=OLW_S * 1.4); ob.data.materials.append(mat(spitze))
    for p in ob.data.polygons:
        p.material_index = 1 if p.index >= 100 else 0
    return pt(pts[-1][0].x, zc + pts[-1][0].y)


def schaedel(zc, m="horn", auge="rune0", s=1.0, z=None):
    """Drachenschaedel als Schlussstein; die Augen leuchten, wenn das Tor offen ist."""
    c = pt(0, zc + S * (RO - 0.02) if z is None else z, D / 2 + 0.05); k = s
    hell = [(-0.27, 0.10), (-0.20, 0.24), (0.0, 0.29), (0.20, 0.24), (0.27, 0.10), (0.21, -0.04), (0.13, -0.10), (0.11, -0.27), (0.0, -0.33), (-0.11, -0.27), (-0.13, -0.10), (-0.21, -0.04)]
    cam_prism("schaedel", c, [(u * k, v * k) for u, v in hell], 0.17, m, olw=OLW, smooth=False)
    cam_prism("schaedel_s", c + TO_CAM * 0.10, [(u * k, v * k) for u, v in ((-0.075, 0.17), (0.075, 0.17), (0.055, -0.20), (0.0, -0.25), (-0.055, -0.20))], 0.05, m, olw=OLW_S * 0.8, smooth=False)
    for sg in (-1, 1):
        e = [(sg * u * k, v * k) for u, v in ((0.05, 0.0), (0.065, 0.075), (0.225, 0.15), (0.205, -0.01), (0.12, -0.07))]; e = e if sg > 0 else e[::-1]
        cam_prism(f"auge{sg}", c + TO_CAM * 0.10, e, 0.02, "dark", olw=0, shadow=False, smooth=False)
        mx, mz = sg * 0.137 * k, 0.03 * k; RUNEN.append((f"auge{sg}", c + TO_CAM * 0.115, [(mx + (u - mx) * 0.66, mz + (v - mz) * 0.66) for u, v in e])); cam_prism(f"nase{sg}", c + TO_CAM * 0.13, circle(sg * 0.032 * k, -0.17 * k, 0.018 * k, 8), 0.012, "dark", olw=0, shadow=False)


def seelenfeuer(name, c, s=1.0, schale="iron"):
    """Feuerschale; das violette Feuer brennt nur bei offenem Tor."""
    lathe(name + "_schale", c, [(0.05 * s, 0), (0.17 * s, 0.09 * s), (0.215 * s, 0.18 * s), (0.18 * s, 0.18 * s), (0.0, 0.13 * s)], schale, n=14, olw=OLW_S)
    cyl(name + "_kohle", Vector(c) + Vector((0, 0, 0.15 * s)), 0.165 * s, 0.035 * s, "siegel_d", n=14, olw=0, shadow=False)
    p = Vector(c) + Vector((0, 0, 0.15 * s))
    with fx_layer("offen_" + name, "front_cut", swing=5.0, period=0.9, pivot=p):
        for i, (du, k) in enumerate(((0, 1.15), (-0.095, 0.68), (0.095, 0.78))):
            lathe(f"{name}_fl{i}", p + R_SCR * du * s, [(0.075 * s * k, 0), (0.12 * s * k, 0.1 * s * k), (0.06 * s * k, 0.29 * s * k), (0, 0.48 * s * k)], "seele", n=12, olw=OLW_S * 0.7)
        lathe(name + "_kern", p + TO_CAM * 0.12 * s, [(0.035 * s, 0.0), (0.065 * s, 0.09 * s), (0, 0.29 * s)], "seele_l", n=10, olw=None)
    GLOWS.append(dict(at=p + Vector((0, 0, 0.16 * s)), r=0.46 * s, color=VIOLETT, offen=True)); PARTS.append(dict(at=p + Vector((0, 0, 0.6 * s)), w=0.3 * s, h=0.9 * s, n=5, period=1.6, kind="ember", color="#C99BFF", offen=True))


def ort(sg, x=1.33, t=0.42):
    """Standort des linken (-1) bzw. rechten Pfeilers."""
    p = R_SCR * sg * x + TO_CAM * t
    return p.x, p.y


def pfeiler(sg, P, h, m="block", kopf="block_l", fuss="block_d", r=0.19, band=None, n=4):
    """Kantiger Pfeiler mit Fuss und Kopfplatte; gibt die Oberkante zurueck."""
    x, y = ort(sg); a0 = math.pi / 4 if n == 4 else 0; q = math.sqrt(2) if n == 4 else 1.08
    lathe(f"pf{sg}_f", (x, y, P - 0.14), [(r * 1.45 * q, 0), (r * 1.45 * q, 0.22), (r * 1.2 * q, 0.28)], fuss, n=n, a0=a0, smooth=False, olw=OLW_S * 1.2)
    k = max(2, round(h / 0.34))
    for i in range(k):
        s = r * (1.10 - 0.16 * i / k)
        lathe(f"pf{sg}_{i}", (x, y, P + 0.12 + (h - 0.12) * i / k), [(s * q, 0), (s * q * 0.985, (h - 0.12) / k - 0.012)], m if i % 2 else (m + "_l" if m + "_l" in PAL else m), n=n, a0=a0, smooth=False, olw=OLW_S)
    if band:
        for z in (0.30, 0.72):
            lathe(f"pf{sg}_b{z}", (x, y, P + h * z), [(r * 1.16 * q, 0), (r * 1.16 * q, 0.07)], band, n=n, a0=a0, smooth=False, olw=OLW_S)
    lathe(f"pf{sg}_k", (x, y, P + h), [(r * 1.18 * q, 0), (r * 1.42 * q, 0.06), (r * 1.42 * q, 0.13)], kopf, n=n, a0=a0, smooth=False, olw=OLW_S * 1.2)
    return P + h + 0.13


def fuss(zc, m="block_d", d=0.62):
    """Zwei Bloecke, auf denen der Ring liegt."""
    for sg in (-1, 1):
        p = [(sg * 0.26, -0.30), (sg * 0.98, -0.30), (sg * 1.06, 0.02), (sg * 0.93, 0.24), (sg * 0.60, 0.06)]
        cam_prism(f"fuss{sg}", pt(0, zc - S * RO + 0.12), p if sg > 0 else p[::-1], d, m, olw=OLW, smooth=False)


def geroell(L, ton="fels", moos=None):
    for i, (x, t, r, h) in enumerate(((-1.12, -0.52, 0.27, 0.42), (1.18, -0.46, 0.24, 0.34), (-1.28, 0.02, 0.15, 0.2), (1.02, 0.98, 0.13, 0.15), (-0.92, 1.04, 0.15, 0.17))):
        p = R_SCR * x + TO_CAM * t; fels(f"ger{i}", (p.x, p.y, 0.10), r, h, 60 + i + L, ton=ton)
        if moos and i < 3:
            bush(f"moos{i}", tuple(p + TO_CAM * r * 0.7 + Vector((0, 0, 0.14))), 0.5, 3 + i, None)


def ranke(name, sg, a0, a1, zc):
    """Efeu auf dem Ring."""
    rnd = random.Random(name)
    for i in range(9):
        a = math.radians(a0 + (a1 - a0) * i / 8); r = RO - 0.07 + rnd.uniform(-0.09, 0.05); sphere(f"{name}{i}", pt(r * math.cos(a), zc + S * r * math.sin(a), D / 2 + 0.03), rnd.uniform(0.065, 0.105), ("leaf", "leaf_d", "leaf_l")[i % 3], sz=0.8, seg=10, olw=OLW_S * 0.9, shadow=False)


def zackenring(name, grad, zc, r, breit, lang, m, neben=False):
    """Dorn oder Kristall, waechst am Ring nach aussen."""
    a = math.radians(grad); n = pt(math.cos(a), S * math.sin(a)).normalized(); p = pt(r * math.cos(a), zc + S * r * math.sin(a), 0.02)
    zacke(name, p, n, breit, lang, m, sides=6 if neben else 4, shadow=False)
    if neben:
        q = pt(-math.sin(a), S * math.cos(a)).normalized()
        for k, sg in enumerate((-1, 1)):
            zacke(f"{name}n{k}", p + q * 0.10 * sg, (n + q * 0.55 * sg).normalized(), breit * 0.68, lang * 0.6, m, sides=6, shadow=False)
        twinkle(p + n * lang * 0.7, 0.13, "#D9FBFF")


def goldrand(zc, m="gold"):
    cam_prism("rand_a", pt(0, zc, 0.0), bogen(RO - 0.035, RO + 0.045, 0, 359.9, 60), D + 0.05, m, olw=OLW_S * 1.2, smooth=False)


def tuch(sg, z, m="flag"):
    """Blaues Banner vorn am Pfeiler."""
    x, y = ort(sg); c = Vector((x, y, z)) + TO_CAM * 0.29; b, l = 0.15, 0.60
    with fx_layer(f"banner{sg}", "front_cut", cloth="banner", amp=1.5):
        cam_prism(f"bt{sg}", c, [(-b, 0), (-b, -l), (0, -l - 0.14), (b, -l), (b, 0)], 0.03, m, olw=OLW_S, smooth=False)
        cam_prism(f"bs{sg}", c + TO_CAM * 0.025, [(-b, -l + 0.05), (-b, -l), (0, -l - 0.14), (b, -l), (b, -l + 0.05), (0, -l - 0.09)], 0.015, "gold", olw=0, smooth=False)
        cam_prism(f"bw{sg}", c + TO_CAM * 0.025 + Vector((0, 0, -0.30)), star_pts(0.115, 0.045, 4, 90), 0.015, "gold", olw=0, smooth=False)
    rod(f"bq{sg}", c - R_SCR * (b + 0.05), c + R_SCR * (b + 0.05), 0.03, "gold", n=8, olw=OLW_S)


CUR_L = [1]
RUNEN = []
FEUER = {-1: "feuer_l", 1: "feuer_r"}


def start(L, arm=None):
    CUR_L[0] = L; RUNEN.clear(); thema_farben(L)
    if arm:
        PAL["arm"], PAL["arm_l"] = (arm[0], None, 0, True), (arm[1], None, 0, True)


# ---------------------------------------------------------------- Stufen
def tor_1():
    """Holz: Ring aus Baumstaemmen mit Seilen, Tierschaedel, Holzpfaehle mit Feuerschalen, Laterne."""
    start(1); farbe("block", "#B9A78E", (0.64, 0.60, 0.80)); P = platz(1); zc = P + S * RO + 0.03; n = 10
    for i in range(n):                                     # Staemme als Vieleck, die Enden ueberkreuzen sich
        a, b = (math.radians(90 + 360 * (i + q) / n) for q in (-0.62, 0.62)); r = (RI + RO) / 2 + 0.05
        stamm(f"st{i}", pt(r * math.cos(a), zc + S * r * math.sin(a), 0.05 * (-1) ** i), pt(r * math.cos(b), zc + S * r * math.sin(b), 0.05 * (-1) ** i), 0.135, enden=(-1, 1))
    for i in range(n):
        a = math.radians(90 + 360 * (i + 0.5) / n); r = (RI + RO) / 2 + 0.05; q = pt(r * math.cos(a), zc + S * r * math.sin(a), 0.0)
        ob = torus(f"seil{i}", (0, 0, 0), 0.185, 0.034, "seil", n=20, k=6, olw=OLW_S * 0.8); ob.data.transform(Matrix.Translation(q) @ Vector((0, 0, 1)).rotation_difference(pt(-math.sin(a), S * math.cos(a)).normalized()).to_matrix().to_4x4())
    siegel(zc, schloss="kupfer" if "kupfer" in PAL else "gold"); wirbel(zc)
    for sg in (-1, 1):
        x, y = ort(sg); horn(f"horn{sg}", sg, zc, lang=0.92, r=0.13)
        rod(f"pfahl{sg}", (x, y, 0.05), (x, y, P + 0.86), 0.10, "wood_d", n=10, olw=OLW_S * 1.2); torus(f"pfr{sg}", (x, y, P + 0.62), 0.115, 0.03, "seil", n=18, k=6, olw=OLW_S * 0.8)
        seelenfeuer(FEUER[sg], (x, y, P + 0.84), 1.0)
    schaedel(zc, s=0.98); geroell(1, moos=True); fuss(zc, "fels_d"); runenlicht()


def tor_2():
    """Stein: gemauerter Runenring mit Moos, Knochenhoerner, Pfeiler mit Feuerschalen."""
    start(2); farbe("fels", "#8C857F"); P = platz(2); zc = P + S * RO + 0.05
    fuss(zc, "fels"); ring(zc, ("block", "block_l", "block", "block_d"), runen=(2, 4, 6, 8, 10, 12), versatz=0.045); siegel(zc); wirbel(zc)
    for sg in (-1, 1):
        horn(f"horn{sg}", sg, zc, lang=1.08); z = pfeiler(sg, P, 1.0, fuss="fels"); seelenfeuer(FEUER[sg], (*ort(sg), z - 0.01), 1.05)
    schaedel(zc); geroell(2, moos=True); runenlicht()
    ranke("rk0", -1, 150, 205, zc); ranke("rk1", 1, 8, 48, zc)


def tor_3():
    """Metall: Stahlplatten, Nieten und Zacken am Ring, Zahnraeder an den Pfeilern."""
    start(3); P = platz(3, borte="steel"); zc = P + S * RO + 0.05
    fuss(zc, "iron"); ring(zc, ("block", "steel", "block_l", "steel"), n=16, runen=(2, 4, 6, 10, 12, 14), versatz=0.05); siegel(zc, eisen="steel", schloss="iron"); wirbel(zc)
    for i in range(16):
        a = 360 * i / 16 + 90
        if i % 2 and 20 < a % 360 < 340 and not 215 < a % 360 < 325:    # Stahldornen, unten liegt der Ring auf
            zackenring(f"dorn{i}", a, zc, RO + 0.05, 0.085, 0.22, "steel")
        if i % 2:
            for q in (0.25, 0.75):
                w = math.radians(a); r = RI + (RO - RI) * q; sphere(f"niet{i}{q}", pt(r * math.cos(w), zc + S * r * math.sin(w), D / 2 + 0.03), 0.034, "gold", seg=10, olw=OLW_S * 0.8, shadow=False)
    for sg in (-1, 1):
        horn(f"horn{sg}", sg, zc, m="steel", spitze="iron", lang=1.12); z = pfeiler(sg, P, 1.0, fuss="iron", kopf="steel", band="steel"); seelenfeuer(FEUER[sg], (*ort(sg), z - 0.01), 1.05)
        x, y = ort(sg)
        with fx_layer(f"rad{sg}", "front", spin=22 * sg, pivot=Vector((x, y, P + 0.55)) + CAMD * 0.36):
            kam_prism(f"radz{sg}", Vector((x, y, P + 0.55)) + CAMD * 0.36, [q for k in range(9) for q in ((0.215 * math.cos(2 * math.pi * (k + e) / 9), 0.215 * math.sin(2 * math.pi * (k + e) / 9)) if o else (0.16 * math.cos(2 * math.pi * (k + e) / 9), 0.16 * math.sin(2 * math.pi * (k + e) / 9)) for e, o in ((0.0, 0), (0.18, 0), (0.28, 1), (0.72, 1), (0.82, 0)))], 0.04, "gold", olw=OLW_S)
            kam_prism(f"radn{sg}", Vector((x, y, P + 0.55)) + CAMD * 0.40, circle(0, 0, 0.075, 16), 0.03, "iron", olw=OLW_S * 0.8)
    schaedel(zc, m="steel"); geroell(3); runenlicht()


def tor_4():
    """Magie: Ringsteine schweben auseinander, Kristalle wachsen heraus, Zauberring um den Platz."""
    start(4, ("#6FDFFF", "#DDF9FF")); P = platz(4, borte="gold"); zc = P + S * RO + 0.16
    ring(zc, ("block", "block_l"), n=12, luecke=3.2, runen=(1, 3, 5, 7, 9, 11), versatz=0.09); siegel(zc); wirbel(zc)
    for a, h, r in ((16, 0.34, 0.09), (40, 0.26, 0.08), (140, 0.28, 0.08), (166, 0.36, 0.09), (-14, 0.22, 0.07), (194, 0.24, 0.07)):
        zackenring(f"kri{a}", a, zc, RO + 0.02, r, h, "crystal", neben=True)
    for sg in (-1, 1):
        horn(f"horn{sg}", sg, zc, m="crystal", spitze="glass_m", lang=1.1, r=0.13); z = pfeiler(sg, P, 0.92, kopf="gold", band=None, n=6); seelenfeuer(FEUER[sg], (*ort(sg), z - 0.01), 1.05, schale="gold")
        kristallbund(f"kb{sg}", (*ort(sg, 0.92, 0.98), 0.13), 0.9, seed=3 + sg)
    zauberring("zring", pt(0, zc, 0), 1.50, 0.030, "gold", tilt=(-25, 14, 0), n=4, farbe="#BFF4FF", move=-3, period=7.0)
    schaedel(zc, m="block_l"); geroell(4); runenlicht(); PARTS.append(dict(at=pt(0, zc), w=2.9, h=2.4, n=7, period=3.4, kind="mote", color="#A5F3FF"))


def tor_5():
    """Legendaer: weisser Stein mit Goldkanten, Krone auf dem Ring, blaue Banner."""
    start(5, ("#FFCF6B", "#FFF3CF")); P = platz(5, borte="gold"); zc = P + S * RO + 0.05
    fuss(zc, "block_d"); ring(zc, ("block", "block_l"), n=14, runen=(2, 4, 6, 8, 10, 12), versatz=0.0); goldrand(zc); siegel(zc, eisen="gold"); wirbel(zc)
    crown("krone", (0, 0, zc + S * RO + 0.02), 0.37, cap="roof")
    for sg in (-1, 1):
        horn(f"horn{sg}", sg, zc, m="gold", spitze="gold_l", lang=1.12, wo=44); z = pfeiler(sg, P, 1.12, kopf="gold", band="gold"); seelenfeuer(FEUER[sg], (*ort(sg), z - 0.01), 1.05, schale="gold"); tuch(sg, z - 0.16)
    schaedel(zc, m="gold_l", s=0.95); geroell(5); runenlicht()


def tor_6():
    """Himmel: Marmor und Gold, Saeulen statt Pfeiler, Wolken um den Platz, schwebende Felsinseln."""
    start(6, ("#8FD0FF", "#FFFFFF")); P = platz(6, borte="gold"); zc = P + S * RO + 0.06
    fuss(zc, "block"); ring(zc, ("block", "block_l", "block"), n=15, runen=(2, 4, 6, 9, 11, 13), versatz=0.0); goldrand(zc); siegel(zc, eisen="gold"); wirbel(zc)
    for sg in (-1, 1):
        horn(f"horn{sg}", sg, zc, m="gold", spitze="gold_l", lang=1.15); x, y = ort(sg)
        cyl(f"sf{sg}", (x, y, P - 0.12), 0.27, 0.22, "gold", n=20, olw=OLW_S); cyl(f"sl{sg}", (x, y, P + 0.08), 0.18, 1.0, "block_l", r2=0.155, n=20, olw=OLW_S * 1.3)
        for k in range(5):
            a = math.radians(45 - 60 + 30 * k); rod(f"kn{sg}{k}", (x + 0.178 * math.cos(a), y + 0.178 * math.sin(a), P + 0.14), (x + 0.158 * math.cos(a), y + 0.158 * math.sin(a), P + 1.04), 0.014, "block_d", n=6, olw=0, shadow=False)
        cyl(f"sk{sg}", (x, y, P + 1.06), 0.19, 0.12, "gold", r2=0.27, n=20, olw=OLW_S); seelenfeuer(FEUER[sg], (x, y, P + 1.17), 1.05, schale="gold")
        with fx_layer(f"insel{sg}", "back", move=(0, -5), period=5.2, phase=0.25 * (sg + 1)):
            q = pt(sg * 1.62, zc + 0.92 + 0.16 * sg, -0.6); schwebefels(f"insel{sg}", tuple(q), 0.27, 0.42, seed=7 + sg); crystal(f"inselk{sg}", tuple(q + Vector((0, 0, 0.12))), 0.08, 0.05, 0.3, m="crystal", fx=True, shadow=False)
    for i, (x, t, s, lage) in enumerate(((-1.18, -0.62, 0.52, "back"), (1.22, -0.58, 0.50, "back"), (-0.98, 1.02, 0.34, "front"), (1.04, 0.98, 0.36, "front"))):
        with fx_layer(f"wolke{i}", lage, move=(4 if i % 2 else -4, -1), period=7.0 + i, phase=0.2 * i):
            cloud(f"wolke{i}", tuple(R_SCR * x + TO_CAM * t + Vector((0, 0, 0.16 if lage == "front" else 0.42))), s, seed=21 + i, puffs=6)
    schaedel(zc, m="gold_l"); runenlicht(); PARTS.append(dict(at=pt(0, zc + 0.3), w=2.6, h=2.2, n=5, period=5.0, kind="star", color="#FFFFFF"))


def tor_7():
    """Sturm: Schieferring mit Stahl, Blitzspulen statt Feuer, Gewitterwolken darueber."""
    start(7, ("#8FC9FF", "#E6F6FF")); P = platz(7, borte="steel"); zc = P + S * RO + 0.06
    fuss(zc, "stone_d"); ring(zc, ("block", "block_l", "block_d"), n=15, runen=(2, 4, 6, 9, 11, 13), versatz=0.05); siegel(zc, eisen="steel", schloss="steel"); wirbel(zc)
    cam_prism("stahlring", pt(0, zc, 0.02), bogen(RO + 0.03, RO + 0.10, 0, 359.9, 60), 0.24, "steel", olw=OLW_S, smooth=False)
    for sg in (-1, 1):
        q = horn(f"horn{sg}", sg, zc, m="steel", spitze="glass_m", lang=1.25, r=0.15); POINTS[f"horn{sg}"] = q; ARCS.append(dict(at=q, r=0.26, color="#C9F6FF"))
        z = pfeiler(sg, P, 0.78, m="stone_d", kopf="steel", fuss="stone_d", band="steel"); POINTS[f"spule{sg}"] = coil(f"spule{sg}", (*ort(sg), z), 0.62, 0.17)
    schaedel(zc, m="steel", s=1.0)
    for i, du in enumerate((-0.8, 0.8)):
        with fx_layer(f"gewitter{i}", "back", move=(6 if i == 0 else -6, 0), period=9.0 + 1.3 * i, phase=0.3 * i):
            u = cloud(f"gewitter{i}", pt(du, zc + S * RO + 0.52 + 0.1 * i, -0.6), 0.70, seed=11 + i, puffs=8)
        POINTS[f"w{i}"] = u + R_SCR * (0.2 if i == 0 else -0.2) + TO_CAM * 0.1
    LIGHTNING.update(every=3.2, color="#C9F6FF", bolts=[dict(a="w0", b="horn-1", layer="gewitter0"), dict(a="w1", b="horn1", layer="gewitter1"), dict(a="w0", b="spule-1", layer="gewitter0"), dict(a="w1", b="spule1", layer="gewitter1")])
    PARTS.append(dict(at=pt(0, zc + 0.5), w=2.9, h=3.0, n=20, period=1.15, kind="rain", color="#BFD9FF")); kristallbund("kb", (*ort(-1, 0.95, 1.0), 0.13), 0.8, seed=4); geroell(7); runenlicht()


def tor_8():
    """Sonne: Sandstein und Gold, Strahlenkranz hinter dem Ring, Pfeiler mit goldenen Zwiebelhauben."""
    start(8, ("#FFC04D", "#FFF1C2")); P = platz(8, borte="gold"); zc = P + S * RO + 0.06
    fuss(zc, "block_d"); ring(zc, ("block", "block_l", "block"), n=15, runen=(2, 4, 6, 9, 11, 13)); goldrand(zc); siegel(zc, eisen="gold"); wirbel(zc)
    m = pt(0, zc, -0.4)
    for k, (tempo, ra, ri, n, stoff, rot) in enumerate(((5, 1.86, 1.30, 14, "sun", 90), (-4, 1.62, 1.24, 14, "sun_l", 90 + 180 / 14))):
        with fx_layer(f"strahlen{k}", "back", spin=tempo, pivot=m):
            kam_prism(f"strahl{k}", m - CAMD * (0.3 - 0.1 * k), star_pts(ra, ri, n, rot), 0.02, stoff, olw=OLW_S, fx=True, shadow=False)
    for sg in (-1, 1):
        horn(f"horn{sg}", sg, zc, m="gold", spitze="gold_l", lang=1.2); z = pfeiler(sg, P, 1.05, kopf="gold", band="gold"); seelenfeuer(FEUER[sg], (*ort(sg), z - 0.01), 1.05, schale="gold")
        x, y = ort(sg, 1.02, -0.62); cyl(f"mi{sg}", (x, y, 0.1), 0.17, 1.15, "block", n=18, olw=OLW_S * 1.2); cyl(f"mk{sg}", (x, y, 1.22), 0.22, 0.07, "gold", n=18, olw=OLW_S); onion_k(f"mz{sg}", (x, y, 1.27), 0.21, 0.46, m="roof")
    cam_prism("sonne", pt(0, zc + S * RO + 0.34, 0.0), star_pts(0.30, 0.19, 12, 90), 0.10, "gold", olw=OLW_S * 1.2, smooth=False); cam_prism("sonne_k", pt(0, zc + S * RO + 0.34, 0.06), circle(0, 0, 0.145, 24), 0.06, "sun_l", olw=OLW_S * 0.8, smooth=False, shadow=False)
    twinkle(pt(0, zc + S * RO + 0.36, 0.2), 0.2, "#FFF3C4"); schaedel(zc, m="gold_l"); runenlicht(); geroell(8); PARTS.append(dict(at=pt(0, zc + 0.3), w=2.6, h=2.0, n=6, period=4.2, kind="star", color="#FFE38C"))


def tor_9():
    """Kosmos: violetter Ring mit Goldsternen, Planetenring kreist um das Tor, Mond und Planeten."""
    start(9, ("#FF9BE8", "#FFE6FA")); PAL["block_d"] = ("#8C7CC8", (0.60, 0.56, 0.90), 0, False); P = platz(9, borte="gold"); zc = P + S * RO + 0.10
    fuss(zc, "dome"); ring(zc, ("dome", "fels"), n=14, runen=(2, 4, 6, 8, 10, 12)); goldrand(zc); siegel(zc, eisen="gold"); wirbel(zc)
    for i in (1, 3, 5, 9, 11, 13):
        a = math.radians(90 + 360 * i / 14); r = (RI + RO) / 2; q = pt(r * math.cos(a), zc + S * r * math.sin(a), D / 2 + 0.01); cam_prism(f"gst{i}", q, star_pts(0.10, 0.045, 5, 90), 0.02, "gold_l", olw=0, shadow=False, smooth=False)
        if i in (3, 11):
            twinkle(q, 0.13, "#FFF6D0")
    for sg in (-1, 1):
        horn(f"horn{sg}", sg, zc, m="planet", spitze="wing_s", lang=1.2); z = pfeiler(sg, P, 1.0, kopf="gold", band="gold", n=6); seelenfeuer(FEUER[sg], (*ort(sg), z - 0.01), 1.05, schale="gold")
    zauberring("bahn", pt(0, zc, 0), 1.52, 0.036, "gold", tilt=(-14, 25, 0), n=3, farbe="#FFE9A6", move=-2, period=8.0, dot=0.15)
    mond(pt(-1.52, zc + 1.20, -0.5), 0.25); q = pt(0, zc + S * RO + 0.44, 0)
    with fx_layer("planet", "front", move=(0, -3), period=5.0, phase=0.1):
        sphere("planet", q, 0.22, "planet", seg=26, olw=OLW_S * 1.2, fx=True); cyl("planet_b", q + Vector((0, 0, 0.03)), 0.214, 0.05, "wing_s", n=26, olw=0, fx=True); torus("planet_r", q, 0.34, 0.026, "gold", rot=(20, -14, 0), n=36, k=8, olw=OLW_S * 0.8, fx=True)
    schaedel(zc, m="moon"); kristallbund("kb", (*ort(-1, 0.95, 1.0), 0.13), 0.9, m="amethyst", glow="#B9A6FF", seed=4); kristallbund("kc", (*ort(1, 1.0, 0.94), 0.13), 0.75, m="planet", glow="#B9A6FF", seed=6)
    runenlicht(); PARTS.append(dict(at=pt(0, zc + 0.2), w=3.0, h=2.6, n=8, period=4.4, kind="star", color="#E3D8FF")); PARTS.append(dict(at=pt(0, zc + 1.2), w=2.8, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF"))


def tor_10():
    """Goettlich: Marmor, Gold und Eiskristall, Strahlenkranz, Heiligenschein und Kristallkrone."""
    start(10, ("#A9E8FF", "#FFFFFF")); P = platz(10, borte="gold"); zc = P + S * RO + 0.10
    fuss(zc, "block"); ring(zc, ("block", "block_l"), n=14, runen=(2, 4, 6, 8, 10, 12)); goldrand(zc); siegel(zc, eisen="gold"); wirbel(zc)
    for a, h, r in ((8, 0.26, 0.08), (30, 0.30, 0.085), (150, 0.30, 0.085), (172, 0.26, 0.08)):
        zackenring(f"kri{a}", a, zc, RO + 0.05, r, h, "crystal", neben=True)
    for sg in (-1, 1):
        horn(f"horn{sg}", sg, zc, m="gold", spitze="gold_l", lang=1.15, wo=56); x, y = ort(sg)
        cyl(f"sf{sg}", (x, y, P - 0.12), 0.27, 0.22, "gold", n=20, olw=OLW_S); cyl(f"sl{sg}", (x, y, P + 0.08), 0.18, 1.0, "block_l", r2=0.155, n=20, olw=OLW_S * 1.3); torus(f"sr{sg}", (x, y, P + 0.58), 0.175, 0.03, "gold", n=22, k=8, olw=OLW_S * 0.8)
        cyl(f"sk{sg}", (x, y, P + 1.06), 0.19, 0.12, "gold", r2=0.27, n=20, olw=OLW_S); seelenfeuer(FEUER[sg], (x, y, P + 1.17), 1.05, schale="gold")
        kristallbund(f"kb{sg}", (*ort(sg, 0.92, 0.98), 0.13), 0.8, glow="#BFF4FF", seed=3 + sg)
    goettlich((0, 0), zc + 0.02, zc + S * RO + 0.10, R=1.40, k=0.72, schein=0.46, tief=0.6, kristalle=False); schaedel(zc, m="gold_l"); runenlicht()


BUILD = {
    "dungeon_portal": dict(slug="dungeon-portal", half=1.64, h=lambda L: 3.75 + 0.3 * (L - 1),   # Rathaus 4,0 .. 7,8
                           fn={k: v for k, v in ((int(n[4:]), f) for n, f in list(globals().items()) if n.startswith("tor_") and n[4:].isdigit())}),
}

if __name__ == "__main__":
    bauen(BUILD)
