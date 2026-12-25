"""Menschen-Handelsposten im Anime-Look, 10 Stufen wie das Rathaus (Blender 5.2, EEVEE).

  blender -b --factory-startup --python handelsposten_anime.py -- trade_post <stufen> <out_dir> [res] [tag] [nur_ebene]

Erkennungszeichen: grosse Balkenwaage (links Holz, rechts Stein: genau das tauscht der Handelsposten), dazu
blau-weiss gestreifte Markisen, Planwagen und Waren. Je Stufe eine eigene Bauform und ein anderer Traeger der Waage.
Regeln: ART_STYLE 2.3 (Cel-Look), 2.7 (kleiner als das Rathaus), 2.8 (Thema der Rathausstufe).
"""
import math, os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import town_hall_anime as T
from wirtschaft_teile import *

S3 = 2.72
PX = 484 / 10.7                                            # Weltpixel je Kachel bei Zoom 1 (wie der Export)
HX = (-1.12, 0.22, -1.12, 0.24)                            # Haus (x0, x1, y0, y1), hinten im Grundriss
HC = ((HX[0] + HX[1]) / 2, (HX[2] + HX[3]) / 2)


# ---------------------------------------------------------------- Waage
def last_holz(s=1.0, band=None):
    def bau(p):
        r = 0.082 * s
        for i, (dy, dz) in enumerate(((-1.02, 0), (1.02, 0), (0, 1.74))):
            stamm(f"wh{i}", p + Vector((-0.2 * s, dy * r, r + dz * r)), p + Vector((0.2 * s, dy * r, r + dz * r)), r, enden=(1,), band=band)
    return bau


def last_stein(s=1.0, kante=None):
    def bau(p):
        for i, (x, y, z, q, rz) in enumerate(((-0.09, 0.1, 0, 0.21, 6), (0.1, -0.1, 0, 0.21, -8), (0.0, 0.0, 0.17, 0.2, 20))):
            c = p + Vector((x, y, z + 0.085)) * s
            box(f"ws{i}", c, (q * s, q * s, 0.17 * s), ("block", "block_l", "block_l")[i], bev=0.02, rz=rz, olw=OLW_S)
            if kante:
                box(f"ws{i}g", c, (q * s + 0.012, q * s + 0.012, 0.045 * s), kante, rz=rz, olw=0, shadow=False)
    return bau


def waage(p, b=0.84, tief=0.62, m="wood", seil="seil", schale="wood", nabe="gold", knauf="gold", R=0.29, links=None, rechts=None,
          grad=4.0, period=4.4, hub=0.0, dicke=1.0, stern=None, zeiger="gold"):
    """Balkenwaage im Drehpunkt p, Balken laengs der Bildbreite. Balken schwingt, die Schalen heben und senken sich im selben
    Takt (gleiche Sinuskurve in der App), hub = gemeinsames Schweben in px."""
    p = Vector(p); dz = b * PX * math.sin(math.radians(grad))
    for sg, name, last in ((-1, "schale_l", links), (1, "schale_r", rechts)):
        e = p + R_SCR * sg * b; s = e - Vector((0, 0, tief))
        with fx_layer(name, "front", move=(0, round(hub + sg * dz, 2)), period=period, phase=0.0):
            for i, d in enumerate((R_SCR * R * 0.93, -R_SCR * R * 0.93, -TO_CAM * R * 0.93)):
                rod(f"{name}_seil{i}", e, s + d, 0.02, seil, n=6, olw=OLW_S * 0.8)
            lathe(name, s, [(R * 0.3, -0.13), (R * 0.78, -0.09), (R, 0.0), (R * 0.93, 0.025), (R * 0.72, -0.02)], schale, n=26, olw=OLW_S * 1.2)
            if last:
                last(s - Vector((0, 0, 0.03)))
    n = 12; ob, un = [], []
    for i in range(n + 1):
        t = -1 + 2 * i / n; h = 0.10 * (1 - t * t)
        ob.append((b * t, (0.035 + h) * dicke)); un.append((b * t, (-0.035 + h * 0.25) * dicke))
    with fx_layer("waagbalken", "front", swing=grad, period=period, phase=0.0, pivot=p, **({"move": (0, hub)} if hub else {})):
        cam_prism("wbalken", p, un + ob[::-1], 0.08, m, olw=OLW_S * 1.3)
        for sg in (-1, 1):
            sphere(f"wend{sg}", p + R_SCR * sg * b, 0.062, knauf, seg=14, olw=OLW_S)
        if zeiger:
            cam_prism("wzeiger", p + TO_CAM * 0.05, [(-0.045, 0.06), (0.045, 0.06), (0, 0.36)], 0.03, zeiger, olw=OLW_S)
        kam_prism("wnabe", p + CAMD * 0.1, circle(0, 0, 0.115 * dicke, 22), 0.05, nabe, olw=OLW_S)
        if stern:
            kam_prism("wstern", p + CAMD * 0.14, star_pts(0.095 * dicke, 0.036 * dicke, 4, 90), 0.02, stern, olw=0)
    twinkle(p + CAMD * 0.2 + R_SCR * 0.05, 0.14)


def mast(c, h, m="wood_d", r=0.06, fuss="iron", kragen=None):
    """Traeger der Waage, gibt den Drehpunkt zurueck."""
    c = Vector(c)
    if fuss:
        cyl("mast_f", c, r * 2.3, 0.1, fuss, n=18, olw=OLW_S)
    rod("mast", c, c + Vector((0, 0, h)), r, m, n=12, olw=OLW_S * 1.2)
    if kragen:
        cyl("mast_k", c + Vector((0, 0, h * 0.42)), r * 1.5, 0.07, kragen, n=16, olw=OLW_S)
    return c + Vector((0, 0, h)) + TO_CAM * 0.02


# ---------------------------------------------------------------- Markt
def markise(name, face, plane, u0, u1, z, t=0.5, fall=0.2, n=6, farben=("flag", "white"), stange="wood_d", P=None, saum=None, weht=True):
    """Gestreiftes Vordach an einer Wand mit Bogensaum; mit P stehen vorn zwei Stuetzen."""
    w = (u1 - u0) / n; U = (1, 0, 0) if face == 'x' else (0, 1, 0); N = (0, 1, 0) if face == 'x' else (1, 0, 0)
    vorn_z = z - fall
    if P is not None:
        for i, u in enumerate((u0 + 0.05, u1 - 0.05)):
            q = fp(face, plane, u, 0, t - 0.05)
            rod(f"{name}_st{i}", (q[0], q[1], P), (q[0], q[1], vorn_z), 0.032, stange, n=8, olw=OLW_S)
    for k in range(n):
        o = fp(face, plane, u0 + k * w, z, 0)
        prism(f"{name}{k}", o, U, (0, 0, 1), N, [(0, 0), (t, -fall), (t, -fall - 0.035), (0, -0.05)], w, farben[k % 2], olw=OLW_S * 1.1, smooth=False)
    with (fx_layer(name + "_saum", "front_cut", cloth="banner", amp=0.9) if weht else T._nolayer()):
        for k in range(n):
            a, e = u0 + k * w, u0 + (k + 1) * w
            fprism(f"{name}_b{k}", face, plane + t, [(a, vorn_z + 0.005)] + [(a, vorn_z - 0.06)] + arc((a + e) / 2, vorn_z - 0.06, w / 2, 180, 360, 8)[1:-1] + [(e, vorn_z - 0.06), (e, vorn_z + 0.005)],
                   0.025, farben[k % 2], olw=OLW_S * 0.9)
    if saum:
        box(name + "_kante", fp(face, plane, (u0 + u1) / 2, vorn_z, t + 0.012), fs(face, u1 - u0 + 0.03, 0.05, 0.05), saum, olw=OLW_S, shadow=False)


def fuellung(name, z, b, inhalt, seed=1):
    """Ware in einer Kiste der halben Breite b (Oberkante z), im placed-Block."""
    rnd = random.Random(seed)
    if inhalt in ("apfel", "kohl", "orange", "gold"):
        m = {"apfel": ("rot",), "kohl": ("leaf", "leaf_l"), "orange": ("orange",), "gold": ("coin", "gold_l")}[inhalt]
        for i in range(3):
            for j in range(3):
                sphere(f"{name}_{i}{j}", ((i - 1) * b * 0.62, (j - 1) * b * 0.62, z + (0.035 if i == j == 1 else 0) + rnd.uniform(-0.01, 0.01)), b * 0.37, m[(i + j) % len(m)], seg=12, olw=OLW_S * 0.8, shadow=False)
    elif inhalt == "stein":
        for i, (x, y, q) in enumerate(((-0.4, -0.35, 0.9), (0.4, -0.3, 0.8), (0.0, 0.42, 0.85))):
            box(f"{name}_{i}", (x * b, y * b, z + 0.03), (b * q, b * q, b * 0.7), ("block", "block_l", "block_l")[i], bev=0.015, rz=(8, -14, 24)[i], olw=OLW_S * 0.9)
    elif inhalt == "holz":
        for i, (y, dz) in enumerate(((-0.5, 0), (0.5, 0), (0, 0.8))):
            stamm(f"{name}_{i}", (-b * 0.8, y * b, z + dz * b * 0.9), (b * 1.0, y * b, z + dz * b * 0.9), b * 0.44, enden=(1,))
    elif inhalt == "kristall":
        for i, (x, y, q) in enumerate(((0, 0, 1.0), (-0.5, 0.35, 0.7), (0.5, -0.35, 0.75), (0.35, 0.5, 0.6))):
            crystal(f"{name}_{i}", (x * b, y * b, z), b * 0.42 * q, b * 0.3, b * 1.7 * q, tilt=(-y * 26, x * 26, 0), shadow=False)
        GLOWS.append(dict(at=Vector((0, 0, z + b * 0.7)), r=b * 2.2, color="#8DEBFF"))


def kiste(name, c, s=0.26, h=0.18, inhalt="apfel", rz=0.0, m="wood", rand="wood_d", seed=1):
    """Offene Warenkiste."""
    with placed(c, rz):
        box(name, (0, 0, h / 2), (s, s, h), f"{m}:planken" if m == "wood" else m, bev=0.01, olw=OLW_S)
        for sg in (-1, 1):
            box(f"{name}_rx{sg}", (sg * s / 2, 0, h), (0.035, s + 0.035, 0.05), rand, olw=OLW_S * 0.8); box(f"{name}_ry{sg}", (0, sg * s / 2, h), (s + 0.035, 0.035, 0.05), rand, olw=OLW_S * 0.8)
        fuellung(name, h + 0.01, s / 2 - 0.01, inhalt, seed)


def paket(name, c, s=(0.3, 0.3, 0.26), rz=0.0, m="wood:planken", band="iron"):
    """Geschlossene Frachtkiste mit Baendern."""
    with placed(c, rz):
        box(name, (0, 0, s[2] / 2), s, m, bev=0.012, olw=OLW_S * 1.1)
        for z in (0.03, s[2] - 0.03):
            box(f"{name}_b{z:.2f}", (0, 0, z), (s[0] + 0.025, s[1] + 0.025, 0.05), band, olw=OLW_S * 0.7, shadow=False)


def ballen(name, c, rz=0.0, L=0.42, r=0.075, farben=("flag", "rot", "gold")):
    """Drei Stoffrollen, Stirnseiten zur Kamera."""
    c = Vector(c); d = Vector((math.cos(math.radians(rz)), math.sin(math.radians(rz)), 0)); q = Vector((-d.y, d.x, 0))
    for i, (a, z) in enumerate(((-1.02, 1), (1.02, 1), (0, 2.74))):
        p = c + q * a * r + Vector((0, 0, z * r))
        rod(f"{name}{i}", p - d * L / 2, p + d * L / 2, r, farben[i % len(farben)], n=14, olw=OLW_S)
        rod(f"{name}{i}_s", p + d * L / 2, p + d * (L / 2 + 0.012), r * 0.62, "white", n=12, olw=0, shadow=False); rod(f"{name}{i}_k", p + d * L / 2, p + d * (L / 2 + 0.018), r * 0.24, "wood_d", n=8, olw=0, shadow=False)


def krug(name, c, s=1.0, m="ton", band="flag"):
    """Amphore."""
    c = Vector(c)
    lathe(name, c, [(0.055 * s, 0), (0.12 * s, 0.12 * s), (0.13 * s, 0.2 * s), (0.06 * s, 0.31 * s), (0.055 * s, 0.35 * s), (0.08 * s, 0.38 * s)], m, n=18, olw=OLW_S)
    if band:
        cyl(name + "_band", c + Vector((0, 0, 0.17 * s)), 0.134 * s, 0.05 * s, band, n=18, olw=0, shadow=False)


def stand(name, face, plane, u0, u1, P, z=0.86, t=0.52, fall=0.2, n=7, farben=("flag", "white"), holz="wood", dunkel="wood_d", saum=None, ware=("apfel", "holz", "stein"), stuetzen=True, kistenholz=None, blende=None):
    """Verkaufsstand: Theke mit Warenkisten unter einer Markise."""
    markise(name + "_mk", face, plane, u0, u1, P + z + 0.06, t, fall, n, farben, stange=dunkel, P=P if stuetzen else None, saum=saum)
    m = (u0 + u1) / 2; L = u1 - u0 - 0.16
    box(name + "_theke", fp(face, plane, m, P + 0.13, t * 0.5), fs(face, L, 0.26, t * 0.52), f"{holz}:planken" if holz == "wood" else holz, bev=0.012, olw=OLW_S * 1.1)
    box(name + "_platte", fp(face, plane, m, P + 0.275, t * 0.5), fs(face, L + 0.08, 0.05, t * 0.52 + 0.08), dunkel, bev=0.01, olw=OLW_S)
    if blende:
        for i in (-1, 0, 1):
            fprism(f"{name}_bl{i}", face, plane + t * 0.76, [(m + i * L * 0.32 + a, P + 0.13 + b) for a, b in star_pts(0.075, 0.03, 4, 90)], 0.012, blende, olw=0, shadow=False)
    k = len(ware); s = min(0.26, L / k - 0.05)
    for i, w in enumerate(ware):
        u = m - L / 2 + L * (i + 0.5) / k
        kiste(f"{name}_w{i}", fp(face, plane, u, P + 0.3, t * 0.6), s=s, h=0.1, inhalt=w, m=kistenholz or holz, rand=dunkel, seed=i + 2)


def planwagen(name, c, rz=0.0, s=1.0, kasten="wood:planken", plane="white", reif="flag", rad="wood_d", nabe="iron", rahmen="wood_d", ladung=True):
    """Handelswagen mit gespannter Plane, faehrt nach +X (im Bild nach links unten)."""
    with placed(c, rz, s):
        box(name, (0, 0, 0.27), (0.92, 0.46, 0.2), kasten, bev=0.015, olw=OLW_S * 1.2)
        box(name + "_rand", (0, 0, 0.375), (0.98, 0.52, 0.045), rahmen, bev=0.01, olw=OLW_S)
        w, h = 0.25, 0.44
        quer = lambda k: [(w * k * math.cos(math.pi * i / 16), h * k * math.sin(math.pi * i / 16)) for i in range(17)]
        prism(name + "_plane", (-0.44, 0, 0.39), (0, 1, 0), Z, X, quer(1.0), 0.86, plane, olw=OLW_S * 1.3, sharp=50)
        prism(name + "_innen", (0.42, 0, 0.39), (0, 1, 0), Z, X, quer(0.82), 0.012, "dark", olw=0, shadow=False)
        for i, x in enumerate((-0.45, -0.17, 0.11, 0.38)):
            prism(f"{name}_reif{i}", (x, 0, 0.385), (0, 1, 0), Z, X, quer(1.035), 0.075, reif, olw=OLW_S * 0.7, sharp=50, shadow=False)
        prism(name + "_innen2", (0.455, 0, 0.39), (0, 1, 0), Z, X, quer(0.8), 0.006, "dark", olw=0, shadow=False)
        if ladung:
            sack(name + "_sack", (0.47, -0.08, 0.37), 0.62, coin=False); box(name + "_k", (0.46, 0.12, 0.46), (0.16, 0.16, 0.15), "wood", bev=0.01, olw=OLW_S)
        for sx in (-1, 1):
            for sy in (-1, 1):
                wagenrad(f"{name}_r{sx}{sy}", (sx * 0.29, sy * 0.26, 0.165), 0.165, rad, nabe=nabe)
                if sy > 0:
                    for k in range(3):
                        a = math.pi * k / 3 + 0.3; e = Vector((math.cos(a), 0, math.sin(a))) * 0.13
                        o = Vector((sx * 0.29, 0.297, 0.165)); rod(f"{name}_sp{sx}{k}", o - e, o + e, 0.016, "schnitt" if rad == "wood_d" else "gold_l", n=6, olw=0, shadow=False)
        for sy in (-1, 1):
            rod(f"{name}_deichsel{sy}", (0.46, sy * 0.13, 0.22), (0.8, sy * 0.1, 0.07), 0.024, rahmen, n=8, olw=OLW_S)


def fachwerk(face, plane, u0, u1, z0, z1, felder=3, m="wood_d", schraeg=(0, -1), name="fw"):
    """Balkengeruest auf einer Putzwand."""
    q = [u0 + (u1 - u0) * i / felder for i in range(felder + 1)]
    for i, u in enumerate(q):
        beam(face, plane, (u, z0), (u, z1), 0.085, m, name=f"{name}_p{i}")
    for i, z in enumerate((z0 + 0.03, z1 - 0.04)):
        beam(face, plane, (u0, z), (u1, z), 0.085, m, name=f"{name}_r{i}")
    for i in schraeg:
        i %= felder
        a, b = (q[i], q[i + 1]) if i < felder / 2 else (q[i + 1], q[i])
        beam(face, plane, (a, z1 - 0.05), (b, z0 + 0.05), 0.065, m, name=f"{name}_d{i}")


def schild_waage(face, plane, u, z, r=0.17, feld="flag", rand="gold", motiv="gold_l"):
    """Rundes Hausschild mit Waagen-Zeichen."""
    fprism("hs_r", face, plane, circle(u, z, r, 26), 0.05, rand, olw=OLW_S); fprism("hs_f", face, plane, circle(u, z, r * 0.8, 26), 0.065, feld, olw=0, shadow=False)
    k = r / 0.17
    teil = lambda n_, pts: fprism(n_, face, plane, [(u + a * k, z + b * k) for a, b in pts], 0.078, motiv, olw=0, shadow=False)
    teil("hs_m", [(-0.014, -0.085), (0.014, -0.085), (0.014, 0.1), (-0.014, 0.1)]); teil("hs_f2", [(-0.05, -0.1), (0.05, -0.1), (0.05, -0.075), (-0.05, -0.075)]); teil("hs_b", [(-0.1, 0.055), (0.1, 0.055), (0.1, 0.082), (-0.1, 0.082)])
    for sg in (-1, 1):
        m = sg * 0.078
        teil(f"hs_s{sg}", [(m - 0.048, -0.005)] + [(m + a, b) for a, b in arc(0, -0.005, 0.048, 180, 360, 8)[1:-1]] + [(m + 0.048, -0.005)]); teil(f"hs_k{sg}", [(m - 0.007, 0.0), (m + 0.007, 0.0), (m + 0.007, 0.06), (m - 0.007, 0.06)])


def ballon(name, c, R, farben=("roof", "white"), ring="gold", n=48, streifen=12):
    """Ballonhuelle mit Streifen; c = untere Oeffnung. Gibt die Oberkante zurueck."""
    H = R * 2.15
    prof = [(R * 0.24, 0.0), (R * 0.42, H * 0.1), (R * 0.62, H * 0.2), (R * 0.82, H * 0.32), (R * 0.94, H * 0.43), (R, H * 0.55), (R * 0.985, H * 0.65), (R * 0.9, H * 0.76), (R * 0.74, H * 0.86), (R * 0.5, H * 0.94), (R * 0.25, H * 0.985), (0.0, H)]
    ob = lathe(name, c, prof, farben[0], n=n, olw=OLW, sharp=60, a0=math.pi / 4 + math.pi / streifen)
    ob.data.materials.append(mat(farben[1]))
    for p in ob.data.polygons:
        a = (math.atan2(p.center.y - c[1], p.center.x - c[0]) - math.pi / 4) % (2 * math.pi)
        p.material_index = int(a / (2 * math.pi) * streifen + 0.5) % 2
    cyl(name + "_ring", c, R * 0.29, 0.07, ring, n=20, olw=OLW_S)
    return c[2] + H


def palme(name, c, s=1.0):
    """Palme mit gebogenem Stamm; der Wedelkranz bewegt sich im Wind."""
    c = Vector(c); q = [c + (R_SCR * 0.05 * k * k * 0.32 + Vector((0, 0, 0.27 * k))) * s for k in range(5)]
    for k in range(4):
        rod(f"{name}_st{k}", q[k], q[k + 1], (0.075 - 0.009 * k) * s, "rinde" if k % 2 else "wood", n=10, olw=OLW_S)
    o = q[4]
    with fx_layer(name, "front_cut", cloth="bush", amp=1.5):
        for k, (a, L) in enumerate(((172, 0.56), (138, 0.5), (104, 0.4), (72, 0.42), (38, 0.52), (6, 0.56), (-24, 0.42), (204, 0.42))):
            r = math.radians(a); pts = [(0, 0)]
            for t, w in ((0.35, 0.085), (0.7, 0.08), (1.0, 0.0), (0.7, -0.03), (0.35, -0.045)):
                u = L * t * math.cos(r); v = L * t * math.sin(r) * 0.7 - 0.3 * t * t * L
                pts.append((u - w * math.sin(r) * (1 if math.cos(r) >= 0 else -1), v + w * abs(math.cos(r)) + w * 0.3))
            cam_prism(f"{name}_w{k}", o + TO_CAM * (0.012 * k), [(a_ * s, b_ * s) for a_, b_ in pts], 0.02, ("leaf", "leaf_l", "leaf_d")[k % 3], olw=OLW_S)
        for k in (-1, 1):
            sphere(f"{name}_n{k}", o + R_SCR * k * 0.05 * s + TO_CAM * 0.12 * s - Vector((0, 0, 0.03 * s)), 0.05 * s, "wood_d", seg=10, olw=OLW_S * 0.8)


BASE_PAL.update({"orange": ("#F59B3C", (0.78, 0.56, 0.60), 0, False), "portal": ("#8DEBFF", (1.0, 1.0, 1.0), 0, False), "ton": ("#CF7B4E", (0.66, 0.50, 0.62), 0, False)})


# ---------------------------------------------------------------- Stufen
def posten_1():
    """Holz: Fachwerkhaus mit Marktstand, Holzwaage auf dem First, Planwagen."""
    P = thema(1, S3); x0, x1, y0, y1 = HX
    zt = hall("haus", x0, x1, y0, y1, P, 1.0, "plaster", base_h=0.2)
    fachwerk('y', y1, x0 + 0.04, x1 - 0.04, P + 0.2, zt, name="fwy"); fachwerk('x', x1, y0 + 0.04, y1 - 0.04, P + 0.2, zt, name="fwx", schraeg=())
    pl = gable_roof("dach", (*HC, zt - 0.02), x1 - x0, y1 - y0, 0.68, "roof", axis='x', over=0.14, rows=3, gable="plaster", verge="wood_d")
    schild_waage('x', pl, HC[1], zt + 0.24, 0.19)
    window('y', y1, HC[0], P + 0.62, 0.28, 0.32, frame="wood_d", name="wf")
    stand("markt", 'x', x1, y0 + 0.06, y1 - 0.02, P, z=0.92, ware=("apfel", "holz", "stein"))
    box("sattel", (*HC, zt + 0.66), (0.34, 0.24, 0.16), "wood_d", bev=0.03, olw=OLW_S * 1.2); waage(mast((*HC, zt + 0.66), 0.78, fuss=None), links=last_holz(), rechts=last_stein())
    planwagen("wagen", (-0.46, 0.82, P), rz=0, s=0.98)
    paket("kiste0", (1.04, 0.56, P), rz=10); paket("kiste1", (1.03, 0.57, P + 0.26), (0.22, 0.22, 0.2), rz=-14); barrel("fass", (0.68, 0.7, P), r=0.13, h=0.3)
    lantern("laterne", (1.14, 1.08, P), h=0.48); garden(P, [(0.72, 1.16, 0.46, "flower")])


def posten_2():
    """Stein: Uhrturm traegt die Waage, davor zwei Fluegel mit Markisen, rauchender Kamin."""
    P = thema(2, S3)
    zt = hall("fluegel", -1.12, 0.3, -0.3, 0.3, P, 0.86, "stone", base_h=0.2)
    gable_roof("dach", (-0.41, 0.0, zt - 0.02), 1.42, 0.6, 0.44, "roof", axis='x', over=0.1, rows=2, gable="plaster", verge="wood_d")
    z2 = hall("fluegel2", -0.36, 0.3, -1.12, -0.3, P, 0.86, "stone", base_h=0.2)
    hip_roof("dach2", (-0.03, -0.71, z2 - 0.02), 0.66, 0.82, 0.32, "roof", ridge=0.4, over=0.1, rows=2)
    tc = (-0.62, -0.62); h = 1.78
    top = sq_tower("turm", tc, 0.72, P, h, "stone", roof=None, trim="stone_d")
    cone_roof("turm_d", (*tc, top - 0.02), 0.66, 0.42, "roof", rows=2, n=4, a0=math.pi / 4, tip=None)
    small_clock("uhr", 'x', tc[0] + 0.36, tc[1], P + 1.48, 0.2); small_clock("uhr2", 'y', tc[1] + 0.36, tc[0], P + 1.48, 0.2)
    k = (-1.0, 0.72)                                         # Backofen neben dem Haus: der Rauch zieht rechts an der Waage vorbei
    box("ofen", (*k, P + 0.2), (0.44, 0.42, 0.4), wallmat("stone", TOWER_PAT), bev=0.03); box("ofen_k", (*k, P + 0.42), (0.5, 0.48, 0.07), "stone_d", bev=0.015, olw=OLW_S)
    fprism("ofen_r", 'y', k[1] + 0.21, [(k[0] - 0.15, P + 0.08), (k[0] + 0.15, P + 0.08), (k[0] + 0.15, P + 0.2)] + arc(k[0], P + 0.2, 0.15, 0, 180, 12)[1:-1] + [(k[0] - 0.15, P + 0.2)], 0.03, "stone_d", olw=OLW_S, shadow=False)
    fprism("ofen_g", 'y', k[1] + 0.21, [(k[0] - 0.1, P + 0.08), (k[0] + 0.1, P + 0.08), (k[0] + 0.1, P + 0.2)] + arc(k[0], P + 0.2, 0.1, 0, 180, 12)[1:-1] + [(k[0] - 0.1, P + 0.2)], 0.045, "glass", olw=0, shadow=False)
    box("kamin", (k[0] - 0.05, k[1], P + 0.78), (0.2, 0.2, 0.72), wallmat("stone_d", TOWER_PAT), bev=0.02); box("kamin_top", (k[0] - 0.05, k[1], P + 1.15), (0.28, 0.28, 0.07), "stone", olw=OLW_S); SMOKE.append(Vector((k[0] - 0.05, k[1], P + 1.22)))
    stand("markt", 'x', 0.3, -1.08, 0.28, P, z=0.84, t=0.5, n=9, ware=("kohl", "holz", "stein", "apfel"))
    door('y', 0.3, -0.72, P, 0.3, 0.5, wood="wood", frame="stone_d", band="iron", name="tuer"); window('y', 0.3, -0.14, P + 0.52, 0.28, 0.28, frame="wood_d", shutters="flag", name="wf")
    cyl("mastring", (*tc, top + 0.3), 0.13, 0.12, "gold", n=18, olw=OLW_S); waage(mast((*tc, top + 0.36), 0.56, fuss=None), links=last_holz(), rechts=last_stein(), schale="kupfer", b=0.86)
    planwagen("wagen", (0.08, 0.86, P), rz=0, s=0.92)
    blockstapel("bl", (1.12, -0.78, P), 1, 2, 2, s=(0.24, 0.24, 0.17), rz=4); paket("kiste0", (1.04, 0.62, P), rz=8); krug("krug0", (1.14, 0.98, P), 0.86); lantern("laterne", (0.82, 1.18, P), h=0.48); garden(P, [(1.16, -1.16, 0.4, "flower")])


def posten_3():
    """Metall: Speicher mit Tonnendach, stahlbeschlagene Waage am Fachwerkbock mit Zahnraedern, Spitzhelme."""
    P = thema(3, S3); x0, x1, y0, y1 = HX
    zt = hall("haus", x0, x1, y0, y1, P, 0.96, "stone", base_h=0.2, trim="iron")
    for q in ((x1, y1), (x1, y0), (x0, y1)):
        box("ecke", (*q, (P + zt) / 2), (0.14, 0.14, zt - P + 0.02), "steel", bev=0.02, olw=OLW_S)
    barrel_roof("tonne", x0, x1, y0, y1, zt, 0.56, over=0.1, end="stone", hoop="steel", hoops=4, rim="steel", hr=0.05)
    door('y', y1 + 0.0, HC[0], P, 0.44, 0.62, wood="iron", frame="steel", band="gold", studs="gold", name="tor")
    schild_waage('y', y1 + 0.12, HC[0], zt + 0.2, 0.17, rand="steel")
    stand("markt", 'x', x1, y0 + 0.08, y1 - 0.02, P, z=0.88, holz="wood", dunkel="iron", ware=("holz", "stein", "apfel"), saum="steel")
    o = Vector((*HC, zt + 0.42)); p = o + Vector((0, 0, 1.32))
    for sg in (-1, 1):
        rod(f"bock{sg}", o + R_SCR * sg * 0.42, p, 0.052, "iron", n=8, olw=OLW_S * 1.2)
        sphere(f"bockn{sg}", o + R_SCR * sg * 0.42 + Vector((0, 0, 0.03)), 0.085, "steel", seg=12, olw=OLW_S)
    rod("bockq", o + R_SCR * -0.2 + Vector((0, 0, 0.66)), o + R_SCR * 0.2 + Vector((0, 0, 0.66)), 0.036, "steel", n=8, olw=OLW_S)
    zahnrad("rad1", p + CAMD * 0.16 + R_SCR * 0.0 + Vector((0, 0, -0.36)), R=0.17, m="kupfer", nabe="iron", z=8, spin=-24)
    waage(p + TO_CAM * 0.06, m="steel", seil="iron", schale="iron", nabe="gold", knauf="iron", links=last_holz(band=None), rechts=last_stein(kante="steel"), dicke=1.25, zeiger="gold")
    planwagen("wagen", (-0.44, 0.88, P), rz=0, s=0.94, kasten="iron", rahmen="steel", rad="iron", nabe="steel")
    spitzhelm("sp0", (1.16, 1.12, P), 0.34, r=0.09, post="iron"); fire("feuer", (0.68, 1.1, P), s=0.62); paket("kiste0", (1.04, 0.56, P), rz=8, band="steel"); paket("kiste1", (1.04, 0.56, P + 0.26), (0.22, 0.22, 0.18), rz=-12, m="iron", band="steel"); garden(P, [(1.16, -1.16, 0.4, "white")])


def posten_4():
    """Magie: runder Pavillon mit leuchtendem Handelsportal, darueber schwebt die Waage im Zauberring."""
    P = thema(4, S3); c = (-0.4, -0.4); r = 0.76
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    lathe("pav_f", (*c, P), [(r + 0.07, 0), (r + 0.07, 0.18)], "stone_d:mauer_k", n=8, a0=math.pi / 8, smooth=False); lathe("pav", (*c, P), [(r, 0), (r, 0.98)], "stone:mauer_k", n=8, a0=math.pi / 8, smooth=False)
    lathe("pav_s", (*c, P + 0.94), [(r + 0.06, 0), (r + 0.06, 0.1)], "gold", n=8, a0=math.pi / 8, smooth=False, olw=OLW_S)
    cone_roof("pav_d", (*c, P + 1.02), r + 0.24, 0.66, "roof", rows=3, n=8, a0=math.pi / 8, tip=None)
    lathe("pav_k", (*c, P + 1.6), [(0.17, 0), (0.17, 0.1)], "gold", n=16, olw=OLW_S); crystal("firstk", (*c, P + 1.76), 0.13, 0.1, 0.34, shadow=False)
    f = r * math.cos(math.pi / 8)
    with vorn(Vector((*c, P)) + TO_CAM * f):                # Portal zur Kamera
        w = 0.25
        platte("portal_r", [(-w - 0.1, 0.02), (w + 0.1, 0.02), (w + 0.1, 0.46)] + arc(0, 0.46, w + 0.1, 0, 180, 14)[1:-1] + [(-w - 0.1, 0.46)], 0.09, "gold")
        platte("portal", [(-w, 0.02), (w, 0.02), (w, 0.46)] + arc(0, 0.46, w, 0, 180, 14)[1:-1] + [(-w, 0.46)], 0.1, "glass_m", olw=0, shadow=False)
    q = Vector((*c, P + 0.4)) + TO_CAM * (f + 0.14)
    with fx_layer("portal_wirbel", "front_cut", spin=-48, pivot=q):   # drehender Wirbel im Portal
        kam_prism("wirbel_s", q + CAMD * 0.28, circle(0, 0, 0.235, 30), 0.01, "portal", olw=0)
        for k in range(4):
            au, inn = [], []
            for i in range(13):
                t = i / 12; a = math.pi / 2 * k + 2.5 * t; rr = 0.03 + 0.18 * t; d = 0.042 * math.sin(math.pi * min(1.0, 0.12 + 0.88 * t)) ** 0.8
                au.append(((rr + d) * math.cos(a), (rr + d) * math.sin(a))); inn.append(((rr - d) * math.cos(a), (rr - d) * math.sin(a)))
            kam_prism(f"wirbel{k}", q + CAMD * 0.3, au + inn[::-1], 0.01, ("wing", "planet")[k % 2], olw=0)
        kam_prism("wirbel_m", q + CAMD * 0.312, circle(0, 0, 0.06, 16), 0.01, "wing", olw=0)
    GLOWS.append(dict(at=Vector((*c, P + 0.4)) + TO_CAM * (f + 0.15), r=0.62, color="#8DEBFF")); PARTS.append(dict(at=Vector((*c, P + 0.45)) + TO_CAM * (f + 0.1), w=0.6, h=0.8, n=7, period=2.4, kind="mote", color="#A5F3FF"))
    markise("mkx", 'x', c[0] + f, c[1] - 0.3, c[1] + 0.3, P + 0.84, t=0.44, fall=0.17, n=5, stange="gold", P=P); markise("mky", 'y', c[1] + f, c[0] - 0.3, c[0] + 0.3, P + 0.84, t=0.44, fall=0.17, n=5, stange="gold", P=P)
    kiste("wx", (c[0] + f + 0.24, c[1], P), 0.3, 0.2, "kristall", rand="gold", m="roof"); kiste("wy", (c[0], c[1] + f + 0.24, P), 0.3, 0.2, "orange", rand="gold", m="roof")
    p = Vector((*c, P + 2.78))
    zauberring("ring", (*c, P + 1.92), 0.46, 0.036, "gold", n=4, move=-3)
    waage(p, m="gold", seil="gold", schale="roof", nabe="crystal", knauf="crystal", links=last_holz(), rechts=last_stein(), hub=-3.0, period=4.4, zeiger="gold", b=0.88)
    PARTS.append(dict(at=p, w=1.8, h=0.9, n=6, period=3.0, kind="mote", color="#A5F3FF"))
    planwagen("wagen", (-0.62, 0.98, P), rz=0, s=0.82, kasten="roof", rahmen="gold", rad="wood_d", nabe="gold", reif="roof"); kristallbund("kb0", (1.1, 0.96, P), 0.85, seed=3); kristallbund("kb1", (1.12, -1.08, P), 0.7, seed=5)
    paket("kiste0", (0.96, -0.62, P), rz=8, band="gold"); paket("kiste1", (0.72, 0.9, P), (0.26, 0.26, 0.22), rz=-10, band="gold"); ballen("ballen", (1.0, 0.2, P), rz=90, L=0.34, r=0.07, farben=("roof", "gold", "dome")); garden(P, [(0.16, 1.18, 0.42, "white")])


def posten_5():
    """Legendaer: weisser Handelspalast mit Goldkanten und Bannern, Krone auf dem Mast der goldenen Waage, Schatz."""
    P = thema(5, S3); x0, x1, y0, y1 = HX
    zt = hall("haus", x0, x1, y0, y1, P, 1.06, "stone", base_h=0.2, trim="gold")
    for q in ((x1, y1), (x1, y0), (x0, y1)):
        cyl("eck", (*q, P), 0.1, zt - P + 0.02, "stone", n=16); cyl("eck_f", (*q, P), 0.14, 0.12, "gold", n=16, olw=OLW_S); cyl("eck_k", (*q, zt - 0.06), 0.15, 0.13, "gold", n=16, olw=OLW_S); sphere("eck_b", (*q, zt + 0.15), 0.09, "gold_l", seg=12, olw=OLW_S)
    hip_roof("dach", (*HC, zt), x1 - x0 - 0.06, y1 - y0 - 0.06, 0.5, "roof", ridge=0.3, over=0.04, rows=2, cap="gold")
    stand("markt", 'x', x1, y0 + 0.14, y1 - 0.14, P, z=0.88, t=0.5, holz="roof", dunkel="gold", saum="gold", ware=("gold", "holz", "stein"), farben=("roof", "white"), blende="gold_l")
    door('y', y1, HC[0], P, 0.34, 0.6, wood="roof", frame="gold", band="gold", studs="gold_l", name="tuer"); banner_wall('y', y1, HC[0] - 0.42, zt - 0.14, w=0.22, h=0.46, name="ban0"); banner_wall('y', y1, HC[0] + 0.42, zt - 0.14, w=0.22, h=0.46, name="ban1")
    p = mast((*HC, zt + 0.4), 0.96, m="gold", r=0.075, fuss="gold", kragen="roof")
    waage(p, m="gold", seil="gold", schale="gold", nabe="roof", knauf="gold_l", stern="gold_l", links=last_holz(), rechts=last_stein(kante="gold"), dicke=1.15, zeiger=None, b=0.9)
    cyl("kron_f", p + Vector((0, 0, 0.1)), 0.09, 0.26, "gold", n=16, olw=OLW_S); crown("krone", p + Vector((0, 0, 0.35)), 0.31)
    PARTS.append(dict(at=p + Vector((0, 0, 0.2)), w=1.8, h=1.1, n=6, period=4.2, kind="star", color="#FFE08A"))
    planwagen("wagen", (-0.44, 0.9, P), rz=0, s=0.92, kasten="roof", rahmen="gold", rad="gold", nabe="roof", reif="roof")
    chest("truhe", (1.02, 0.5, P), rz=12, s=0.8, wood="roof", metal="gold"); sack("sack0", (1.14, 0.94, P), 0.8); ground_coins("muenze", ((0.84, 0.84), (0.94, 1.12), (0.62, 0.66)), P + 0.03); garden(P, [(0.54, 1.18, 0.46, "white"), (1.16, -1.16, 0.4, "white")])


def posten_6():
    """Himmel: Handelsballon haelt die Waage ueber einem Marmorpavillon, Wolken und Voegel."""
    P = thema(6, S3); c = (-0.34, -0.34)
    FOOT.append((c[0] - 0.78, c[0] + 0.78, c[1] - 0.78, c[1] + 0.78))
    cyl("rund_f", (*c, P), 0.78, 0.12, "gold", n=30, olw=OLW_S * 1.2); cyl("rund", (*c, P + 0.1), 0.5, 0.86, "marble:quader", n=30)
    orte = [(c[0] + 0.68 * math.cos(math.radians(45 + a)), c[1] + 0.68 * math.sin(math.radians(45 + a))) for a in (-126, -90, -54, -22, 22, 54, 90, 126)]
    saeulen("sl", orte, P + 0.12, 0.84, r=0.055, m="white")
    cyl("rund_g", (*c, P + 0.94), 0.8, 0.1, "marble", n=30, olw=OLW_S * 1.2); cyl("rund_k", (*c, P + 1.03), 0.84, 0.05, "gold", n=30, olw=OLW_S)
    dome("kuppel", (*c, P + 1.07), 0.7, 0.36, "roof", n=30, ribs=6, rib="gold", rr=0.028); cyl("kup_k", (*c, P + 1.4), 0.12, 0.08, "gold", n=16, olw=OLW_S)
    with vorn(Vector((*c, P + 0.12)) + TO_CAM * 0.49):
        platte("tor_r", [(-0.2, 0), (0.2, 0), (0.2, 0.42)] + arc(0, 0.42, 0.2, 0, 180, 12)[1:-1] + [(-0.2, 0.42)], 0.05, "gold"); platte("tor", [(-0.14, 0), (0.14, 0), (0.14, 0.42)] + arc(0, 0.42, 0.14, 0, 180, 12)[1:-1] + [(-0.14, 0.42)], 0.06, "glass", olw=0, shadow=False)
    p = Vector((*c, P + 2.34)); kw = dict(period=4.8, phase=0.0); hub = -5.0
    zb = p.z + 0.42
    with fx_layer("ballon", "front", move=(0, hub), **kw):
        ballon("ballon", (p.x, p.y, zb), 0.68)
        for sg in (-1, 1):
            rod(f"bseil{sg}", p + R_SCR * sg * 0.36 + Vector((0, 0, 0.04)), Vector((p.x, p.y, zb + 0.02)) + R_SCR * sg * 0.17, 0.02, "seil", n=6, olw=OLW_S * 0.8)
        rod("bseilm", p, (p.x, p.y, zb), 0.03, "gold", n=8, olw=OLW_S)
    waage(p, m="gold", seil="seil", schale="wood", nabe="roof", stern="gold_l", links=last_holz(), rechts=last_stein(), hub=hub, period=4.8, zeiger=None, b=0.88, grad=3.4)
    wolken((*c, 0), ((-1.12, P + 1.5, 0.3, 5, 9.5, True), (1.16, P + 1.3, 0.32, -5, 11.0, True), (0.98, P + 3.2, 0.32, -6, 12.0, False)))
    ORBITS.append(dict(c=Vector((p.x, p.y, zb + 0.8)), u=Vector((1.15, 0, 0)), v=Vector((0, 1.15, 0.2)), n=2, period=8.5, r=0.16, color="#FFFFFF", kind="bird"))
    stand("markt", 'x', 0.52, -0.96, -0.02, P, z=0.74, t=0.5, fall=0.16, n=5, holz="roof", dunkel="gold", saum="gold", ware=("apfel", "stein"), farben=("roof", "white"), blende="gold_l")
    planwagen("wagen", (-0.56, 0.94, P), rz=0, s=0.88, kasten="roof", rahmen="gold", rad="gold", nabe="roof", reif="roof")
    paket("kiste0", (1.04, 0.44, P), rz=10, band="gold"); paket("kiste1", (1.04, 0.44, P + 0.26), (0.22, 0.22, 0.18), rz=-12, m="roof", band="gold"); krug("krug", (0.92, 0.86, P), 0.9, m="marble", band="gold"); garden(P, [(0.36, 1.16, 0.46, "white"), (1.18, 1.12, 0.42, "white")])


def posten_7():
    """Sturm: Schieferspeicher, Blitzspule traegt die Waage, geladene Schalen, Gewitter."""
    P = thema(7, S3); x0, x1, y0, y1 = HX
    zt = hall("haus", x0, x1, y0, y1, P, 1.02, "stone", base_h=0.2, trim="steel")
    crenels_rect("zinnen", HC, x1 - x0 + 0.08, y1 - y0 + 0.08, zt, "stone", mer=0.16, gap=0.13, h=0.16, d=0.14)
    e = [coil(f"spule{i}", (*q, P), 0.86, r=0.14, rings=3) for i, q in enumerate(((1.1, -1.12), (-1.12, 1.12)))]
    cone_roof("sockel_d", (*HC, zt), 0.66, 0.42, "roof", rows=2, n=4, a0=math.pi / 4, tip=None)
    cyl("spf", (*HC, zt + 0.3), 0.17, 0.14, "steel", n=20, olw=OLW_S)
    for k in range(3):
        torus(f"spr{k}", (*HC, zt + 0.56 + 0.15 * k), 0.15 - 0.022 * k, 0.038, "steel", n=24, k=8, olw=OLW_S * 0.8, shadow=False)
    p = mast((*HC, zt + 0.4), 1.04, m="iron", r=0.055, fuss=None)
    waage(p, m="steel", seil="iron", schale="iron", nabe="glass_m", knauf="steel", links=last_holz(), rechts=last_stein(), dicke=1.2, zeiger=None, b=0.88)
    stab = coil("stab", p + Vector((0, 0, 0.1)), 0.34, r=0.13, rings=1)
    for sg in (-1, 1):
        ARCS.append(dict(at=p + R_SCR * sg * 0.88 - Vector((0, 0, 0.5)) + CAMD * 0.3, r=0.32, color="#C9F6FF"))
    gewitter((*HC, stab.z + 0.4), stab, e, s=0.5, breit=0.54, regen=(2.4, 2.8))
    stand("markt", 'x', x1, y0 + 0.1, y1 - 0.04, P, z=0.86, t=0.5, holz="iron", dunkel="steel", ware=("holz", "stein", "kristall"), farben=("roof", "block_l"), saum="steel")
    door('y', y1, HC[0], P, 0.4, 0.6, wood="iron", frame="steel", band="steel", studs="glass_m", name="tor", vous="stone_d")
    planwagen("wagen", (-0.22, 0.9, P), rz=0, s=0.92, kasten="iron", rahmen="steel", rad="iron", nabe="steel", plane="block_l", reif="roof")
    paket("kiste0", (1.02, 0.56, P), rz=9, m="iron", band="steel"); lantern("laterne", (1.16, 1.1, P), h=0.48, glass="glass_m"); barrel("fass", (0.86, 0.94, P), r=0.12, h=0.28)


def posten_8():
    """Sonne: Sandstein-Basar mit Zwiebelkuppeln, Zelten, Teppich und Palme; goldene Waage vor der Sonnenscheibe."""
    P = thema(8, S3); x0, x1, y0, y1 = HX
    zt = hall("haus", x0, x1, y0, y1, P, 0.98, "stone", base_h=0.2, trim="gold")
    crenels_rect("zinnen", HC, x1 - x0 + 0.06, y1 - y0 + 0.06, zt, "stone", mer=0.14, gap=0.12, h=0.14, d=0.12)
    cyl("trommel", (*HC, zt), 0.42, 0.26, "roof", n=28); cyl("kranz", (*HC, zt + 0.24), 0.47, 0.08, "gold", n=28, olw=OLW_S); onion("kuppel", (*HC, zt + 0.3), 0.44, 0.72, m="roof", tip=False)
    for i, q in enumerate(((x1 - 0.02, y0 + 0.02), (x0 + 0.02, y1 - 0.02))):
        t2 = rd_tower(f"min{i}", q, 0.17, P, 1.12, "stone", roof=None, band="gold", n=18); cyl(f"min{i}_k", (*q, t2), 0.22, 0.07, "gold", n=16, olw=OLW_S); onion_k(f"min{i}_z", (*q, t2 + 0.05), 0.21, 0.42, m="gold")
    p = mast((*HC, zt + 0.92), 1.0, m="gold", r=0.06, fuss="gold", kragen="roof")
    sun_disc("sonne", p - TO_CAM * 0.7 + Vector((0, 0, 0.06)), 0.56, spin=7.0)
    waage(p, m="gold", seil="gold", schale="gold", nabe="roof", stern="gold_l", knauf="gold_l", links=last_holz(), rechts=last_stein(kante="gold"), dicke=1.15, zeiger=None, b=0.94)
    PARTS.append(dict(at=p, w=2.0, h=1.3, n=6, period=4.4, kind="star", color="#FFE38C"))
    stand("markt", 'x', x1, y0 + 0.2, y1 - 0.02, P, z=0.84, t=0.52, fall=0.2, n=7, holz="wood", dunkel="gold", saum="gold", ware=("orange", "holz", "stein"), farben=("roof", "white"))
    u, w = HC[0] + 0.1, 0.17                                 # hohes Bogenfenster, klares Glas
    arch_ring("bf_bogen", 'y', y1, u, P + 0.62, w + 0.06, w + 0.14, "stone_d", key="gold")
    for n_, q, d, m in (("bf_rahmen", w + 0.06, 0.06, "gold"), ("bf_glas", w, 0.08, "glass")):
        fprism(n_, 'y', y1, [(u - q, P + 0.3 - (q - w)), (u + q, P + 0.3 - (q - w)), (u + q, P + 0.62)] + arc(u, P + 0.62, q, 0, 180, 14)[1:-1] + [(u - q, P + 0.62)], d, m, olw=OLW_S, shadow=False)
    box("teppich", (0.1, 0.86, P + 0.035), (0.5, 0.66, 0.025), "roof", olw=OLW_S); box("teppich_r", (0.1, 0.86, P + 0.045), (0.38, 0.54, 0.02), "gold_l", olw=0, shadow=False); box("teppich_i", (0.1, 0.86, P + 0.052), (0.3, 0.46, 0.02), "rot", olw=0, shadow=False)
    kiste("korb", (0.02, 0.7, P + 0.05), 0.24, 0.12, "gold", rand="gold"); krug("krug0", (0.24, 0.98, P + 0.05), 0.84); krug("krug1", (0.0, 1.06, P + 0.05), 0.66, m="gold", band="roof")
    planwagen("wagen", (-0.72, 0.78, P), rz=0, s=0.8, rahmen="gold", rad="gold", nabe="roof", reif="orange", ladung=False)
    palme("palme", (1.06, 0.72, P), 1.05); ballen("ballen", (0.76, 1.08, P), rz=90, L=0.36, r=0.075, farben=("roof", "rot", "gold")); sack("sack", (1.16, 0.32, P), 0.74); garden(P, [(1.18, 1.16, 0.4, "flower")])


def posten_9():
    """Kosmos: Sternwarte der Haendler, die Waage wiegt Planet gegen Stern, Sternenkuppel, Mond, Sternschnuppe."""
    P = thema(9, S3); c = (-0.4, -0.4); r = 0.74
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl("rund_f", (*c, P), r + 0.07, 0.16, "stone_d", n=32, olw=OLW_S * 1.2); cyl("rund", (*c, P), r, 1.0, "stone:mauer_k", n=32); cyl("rund_k", (*c, P + 0.96), r + 0.07, 0.11, "gold", n=32, olw=OLW_S * 1.2)
    dome("kuppel", (*c, P + 1.05), r, 0.66, "dome", n=32); dome_stars("ks", (*c, P + 1.05), r, 0.66, ((-46, 24, 0.09), (-12, 46, 0.11), (24, 22, 0.08), (48, 40, 0.07), (4, 14, 0.06)))
    cyl("lat", (*c, P + 1.66), 0.16, 0.12, "gold", n=18, olw=OLW_S)
    with vorn(Vector((*c, P)) + TO_CAM * (r - 0.03)):
        platte("tor_r", [(-0.25, 0.02), (0.25, 0.02), (0.25, 0.42)] + arc(0, 0.42, 0.25, 0, 180, 14)[1:-1] + [(-0.25, 0.42)], 0.09, "gold"); platte("tor", [(-0.18, 0.02), (0.18, 0.02), (0.18, 0.42)] + arc(0, 0.42, 0.18, 0, 180, 14)[1:-1] + [(-0.18, 0.42)], 0.1, "dome", olw=0, shadow=False)
        platte("tor_s", [(a, 0.4 + b) for a, b in star_pts(0.11, 0.045, 4, 90)], 0.11, "gold_l", olw=0, shadow=False)
    p = mast((*c, P + 1.72), 1.1, m="gold", r=0.055, fuss=None, kragen="dome")

    def welt(q):
        m = q + Vector((0, 0, 0.23))
        sphere("wp", m, 0.21, "planet", seg=24, olw=OLW_S); cyl("wp_b", m + Vector((0, 0, 0.03)), 0.206, 0.05, "wing_s", n=24, olw=0); torus("wp_r", m, 0.31, 0.022, "gold", rot=(20, -14, 0), n=36, k=8, olw=OLW_S * 0.8)

    def stern(q):
        m = q + Vector((0, 0, 0.27)); cam_prism("wst", m, star_pts(0.3, 0.14, 5, 90), 0.1, "gold_l", olw=OLW_S * 1.2); cam_prism("wst2", m + TO_CAM * 0.06, star_pts(0.17, 0.08, 5, 90), 0.02, "sun_l", olw=0)
    waage(p, m="gold", seil="gold", schale="dome", nabe="dome", stern="gold_l", knauf="gold_l", links=welt, rechts=stern, dicke=1.1, zeiger=None, b=0.92, tief=0.68, R=0.27)
    zauberring("ring", p + Vector((0, 0, 0.34)), 0.3, 0.032, "gold", tilt=(20, -14, 0), n=2, farbe="#FFE9A6", move=-3, dot=0.1)
    with fx_layer("mastkristall", "front", move=(0, -3), period=4.4, phase=0.2):
        crystal("mk", p + Vector((0, 0, 0.36)), 0.12, 0.16, 0.26, m="planet")
    mond(p - TO_CAM * 0.6 + R_SCR * 0.92 + Vector((0, 0, 0.62)), 0.27); GLOWS.append(dict(at=p + Vector((0, 0, 0.36)) + TO_CAM * 0.2, r=0.5, color="#B9A6FF"))
    PARTS.append(dict(at=p, w=2.1, h=1.4, n=6, period=4.4, kind="star", color="#E3D8FF")); PARTS.append(dict(at=p + Vector((0, 0, 0.5)), w=2.2, h=1.0, n=1, period=7.5, kind="meteor", color="#EAF6FF"))
    f = r - 0.03
    stand("markt", 'x', c[0] + f + 0.1, -1.06, -0.3, P, z=0.76, t=0.5, fall=0.17, n=5, holz="dome", dunkel="gold", saum="gold", ware=("stein", "holz"), farben=("roof", "white"), blende="gold_l", kistenholz="roof")
    planwagen("wagen", (-0.62, 0.94, P), rz=0, s=0.9, kasten="dome", rahmen="gold", rad="gold", nabe="dome", reif="dome")
    kristallbund("kb", (1.08, 0.3, P), 0.9, m="planet", glow="#B9A6FF", seed=3); paket("kiste0", (0.86, 0.76, P), rz=10, m="roof", band="gold"); krug("krug", (1.14, 0.92, P), 0.82, m="dome", band="gold"); garden(P, [(0.3, 1.16, 0.46, "white")])


def posten_10():
    """Goettlich: Marmortempel des Handels, Kristallwaage mit Strahlenkranz, Heiligenschein und Kristallkrone."""
    P = thema(10, S3); x0, x1, y0, y1 = -1.1, 0.36, -1.1, 0.36; c = ((x0 + x1) / 2, (y0 + y1) / 2)
    FOOT.append((x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1))
    box("stufe", (*c, P + 0.06), (x1 - x0 + 0.26, y1 - y0 + 0.26, 0.12), "gold", bev=0.02, olw=OLW_S); box("cella", (c[0] - 0.12, c[1] - 0.12, P + 0.6), (x1 - x0 - 0.42, y1 - y0 - 0.42, 1.0), "marble:quader", bev=0.02)
    h = 1.02; orte = [(x1, y1), (x1, y0), (x0, y1), (x1, c[1] + 0.24), (x1, c[1] - 0.24), (c[0] + 0.24, y1), (c[0] - 0.24, y1)]
    saeulen("sl", orte, P + 0.12, h, r=0.072, m="white")
    zt = P + 0.12 + h
    box("gebaelk", (*c, zt + 0.07), (x1 - x0 + 0.24, y1 - y0 + 0.24, 0.16), "marble", bev=0.02); box("gebaelk_g", (*c, zt + 0.17), (x1 - x0 + 0.3, y1 - y0 + 0.3, 0.06), "gold", olw=OLW_S)
    hip_roof("dach", (*c, zt + 0.2), x1 - x0 + 0.06, y1 - y0 + 0.06, 0.42, "roof", ridge=0.3, over=0.06, rows=2, cap="gold")
    for face, plane, u in (('x', x1 + 0.12, c[1]), ('y', y1 + 0.12, c[0])):
        fprism(f"tafel{face}", face, plane, [(u + a, zt + 0.07 + b) for a, b in star_pts(0.1, 0.045, 4, 90)], 0.02, "gold_l", olw=0, shadow=False)
    fprism("tor_x", 'x', x1 - 0.33, [(c[1] - 0.16, P + 0.12), (c[1] + 0.16, P + 0.12), (c[1] + 0.16, P + 0.62)] + arc(c[1], P + 0.62, 0.16, 0, 180, 12)[1:-1] + [(c[1] - 0.16, P + 0.62)], 0.03, "glass_m", olw=OLW_S, shadow=False); fprism("tor_y", 'y', y1 - 0.33, [(c[0] - 0.16, P + 0.12), (c[0] + 0.16, P + 0.12), (c[0] + 0.16, P + 0.62)] + arc(c[0], P + 0.62, 0.16, 0, 180, 12)[1:-1] + [(c[0] - 0.16, P + 0.62)], 0.03, "glass_m", olw=OLW_S, shadow=False)
    z2 = zt + 0.44
    cyl("rt_f", (*c, z2), 0.45, 0.16, "gold", n=30, olw=OLW_S * 1.2); cyl("rt_licht", (*c, z2 + 0.14), 0.2, 0.46, "glass_m", n=20, olw=OLW_S, shadow=False); GLOWS.append(dict(at=Vector((*c, z2 + 0.36)) + TO_CAM * 0.3, r=0.5, color="#BFF4FF"))
    saeulen("rt", [(c[0] + 0.35 * math.cos(math.radians(45 + a)), c[1] + 0.35 * math.sin(math.radians(45 + a))) for a in (-150, -90, -30, 30, 90, 150)], z2 + 0.14, 0.5, r=0.042, m="white")
    cyl("rt_g", (*c, z2 + 0.63), 0.45, 0.09, "marble", n=30, olw=OLW_S * 1.2); cyl("rt_k", (*c, z2 + 0.71), 0.47, 0.045, "gold", n=30, olw=OLW_S); dome("rt_d", (*c, z2 + 0.75), 0.41, 0.3, "roof", n=30, ribs=6, rib="gold", rr=0.024)
    p = mast((*c, z2 + 1.0), 0.84, m="gold", r=0.06, fuss=None, kragen="gold_l")
    cyl("kron_f", p + Vector((0, 0, 0.1)), 0.13, 0.14, "gold", r2=0.19, n=20, olw=OLW_S)
    crystal_crown("krone", (p.x, p.y, p.z + 0.18), k=0.62, main=0.74)
    halo((p.x, p.y, p.z + 0.18 + 0.78 * 0.62), 0.38, r=0.034)
    strahlenkranz((p.x, p.y, p.z + 0.04), 0.55)
    waage(p, m="gold", seil="gold", schale="gold", nabe="crystal", stern=None, knauf="crystal", links=last_holz(), rechts=last_stein(kante="gold"), dicke=1.15, zeiger=None, b=0.92)
    PARTS.append(dict(at=p, w=2.2, h=1.8, n=4, period=5.0, kind="mote", color="#FFF3C4")); PARTS.append(dict(at=p + Vector((0, 0, 0.3)), w=1.1, h=1.2, n=5, period=3.6, kind="star", color="#E8FCFF"))
    planwagen("wagen", (-0.54, 0.98, P), rz=0, s=0.8, kasten="marble", rahmen="gold", rad="gold", nabe="roof", reif="roof")
    markise("zelt", 'x', 0.62, -1.0, -0.36, P + 0.72, t=0.46, fall=0.12, n=5, stange="gold", P=P, saum="gold", farben=("roof", "white"))
    for i, y in enumerate((-0.98, -0.38)):
        rod(f"zeltst{i}", (0.65, y, P), (0.65, y, P + 0.72), 0.03, "gold", n=8, olw=OLW_S)
    kiste("w0", (0.86, -0.82, P), 0.26, 0.2, "kristall", m="roof", rand="gold"); kiste("w1", (0.86, -0.52, P), 0.26, 0.2, "stein", m="roof", rand="gold")
    chest("truhe", (1.02, 0.28, P), rz=12, s=0.76, wood="roof", metal="gold"); kristallbund("kb", (1.12, 0.84, P), 0.8, glow="#BFF4FF", seed=5); garden(P, [(0.3, 1.2, 0.42, "white"), (0.78, 1.14, 0.46, "white")])


BUILD = {
    "trade_post": dict(slug="trade-post", half=1.5, h=lambda L: 3.3 + 0.3 * (L - 1),   # Rathaus 4,0 .. 7,8
                       fn={1: posten_1, 2: posten_2, 3: posten_3, 4: posten_4, 5: posten_5, 6: posten_6, 7: posten_7, 8: posten_8, 9: posten_9, 10: posten_10}),
}

if __name__ == "__main__":
    bauen(BUILD)
