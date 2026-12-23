"""Baustelle der Menschen im Anime-Look: steht dort, wo ein neues Gebaeude noch im Bau ist (Blender 5.2, EEVEE).

  blender -b --factory-startup --python baustelle_anime.py -- site_3 1,2,3 <out_dir> [res] [tag] [nur_ebene]

site_3 = Grundflaeche 3 x 3, site_2 = 2 x 2. Statt Stufen drei Bauabschnitte nach Baufortschritt:
1 Baugrube, 2 Rohbau mit Kran und Geruest, 3 Dachstuhl mit Richtkranz. Gebaut wird immer Stufe 1, also
Thema Holz (ART_STYLE 2.8). Kleiner als das Rathaus Stufe 1 (2.7).
"""
import json, math, os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import town_hall_anime as T
from wirtschaft_teile import *

GROSS = TYP == "site_3"
S = 2.72 if GROSS else 1.8                                 # Seitenlaenge des Bauplatzes
K = 1.0 if GROSS else 0.68                                 # Lage der Teile
P = 0.15                                                   # Oberkante der Erde
HX = (-1.14 * K, 0.42 * K)                                 # Haus: x und y von/bis (hinten im Grundriss)


def o(x, y, z=P):
    return (x * K, y * K, z)


# ---------------------------------------------------------------- Teile
def erdplatz(grube=False):
    """Festgetretene Erde mit Bohlenrand; mit grube = echte Vertiefung unter dem Haus."""
    farbe("erde", "#C19A68", (0.66, 0.56, 0.70), 0.22, 0.24)
    h = S / 2; a, b = HX
    if grube:
        box("grund", (0, 0, 0.012), (S - 0.1, S - 0.1, 0.024), "erde_d", olw=0)
        for n, x0, x1, y0, y1 in (("vorn", b, h, -h, h), ("rechts", -h, b, b, h), ("hinten", -h, a, -h, b), ("links", a, b, -h, a)):
            box(f"erde_{n}", ((x0 + x1) / 2, (y0 + y1) / 2, P / 2), (x1 - x0, y1 - y0, P), "erde", olw=0, bev=0.0)
        m = (a + b) / 2
        box("bohle_x", (a + 0.02, m, P / 2 + 0.05), (0.05, b - a, P + 0.1), "wood:planken", olw=OLW_S); box("bohle_y", (m, a + 0.02, P / 2 + 0.05), (b - a, 0.05, P + 0.1), "wood:planken", olw=OLW_S)
    else:
        box("erde", (0, 0, P / 2), (S, S, P), "erde", olw=0)
    for sg, f in ((1, 'x'), (1, 'y')):                     # Randbohlen vorn, von Pfloecken gehalten
        box(f"rand_{f}", fp(f, h, 0, P / 2, 0.02), fs(f, S + 0.08, P + 0.03, 0.05), "wood_d", bev=0.01, olw=OLW_S * 1.2)
        for i, u in enumerate((-0.8, 0.0, 0.8)):
            box(f"pflock_{f}{i}", fp(f, h, u * h, P / 2 + 0.03, 0.055), fs(f, 0.08, P + 0.1, 0.06), "wood", bev=0.01, olw=OLW_S)
    for i, (x, y, r) in enumerate(((0.62, 0.62, 0.3), (1.02, -0.2, 0.24), (-0.15, 1.02, 0.26), (0.95, -1.05, 0.2))):
        cyl(f"fleck{i}", o(x, y, P), r * K, 0.006, "erde_l", n=9, olw=0, shadow=False)


def haufen(name, c, r=0.34, h=0.34, seed=3, spaten=True):
    fels(name, c, r, h, seed, 0.42, ton="erde"); fels(name + "b", (c[0] + r * 0.75, c[1] + r * 0.35, c[2]), r * 0.5, h * 0.45, seed + 1, 0.5, ton="erde")
    if spaten:
        with vorn((c[0], c[1], c[2] + h * 0.62), "cam", kipp=16):
            cyl(name + "_stiel", (0, 0, 0.1), 0.026, 0.46, "wood", n=8, olw=OLW_S); platte(name + "_blatt", [(-0.085, 0.14), (0.085, 0.14), (0.085, -0.06), (0, -0.14), (-0.085, -0.06)], 0.03, "steel", y=0.02)
            box(name + "_griff", (0, 0, 0.57), (0.16, 0.05, 0.05), "wood_d", olw=OLW_S)


def schubkarre(name, c, rz=0.0, s=1.0, inhalt="stein"):
    """Einraedrige Karre, Rad bei +X."""
    with placed(c, rz, s):
        prism(name, (0, -0.17, 0), X, Z, (0, 1, 0), [(-0.2, 0.2), (0.14, 0.2), (0.27, 0.42), (-0.27, 0.42)], 0.34, "flag", olw=OLW_S * 1.2)
        box(name + "_rand", (0, 0, 0.42), (0.58, 0.4, 0.04), "wood_d", olw=OLW_S); wagenrad(name + "_rad", (0.33, 0, 0.12), 0.12, "iron", nabe="wood")
        for sy in (-1, 1):
            rod(f"{name}_holm{sy}", (0.33, sy * 0.1, 0.13), (-0.58, sy * 0.19, 0.34), 0.026, "wood", n=8, olw=OLW_S); rod(f"{name}_bein{sy}", (-0.2, sy * 0.15, 0.24), (-0.24, sy * 0.16, 0.0), 0.024, "wood_d", n=8, olw=OLW_S)
        if inhalt == "stein":
            for i, (x, y, z, q, r_) in enumerate(((-0.12, -0.05, 0.48, 0.19, 8), (0.1, 0.05, 0.48, 0.18, -16), (-0.01, 0.0, 0.61, 0.16, 26))):
                box(f"{name}_b{i}", (x, y, z), (q, q * 1.1, q * 0.75), ("block", "block_l", "block")[i], bev=0.02, rz=r_, olw=OLW_S)
        else:
            fels(name + "_e", (0, 0, 0.4), 0.24, 0.18, 5, 0.5, ton="erde")


def schild(name, c, s=1.0):
    """Bauschild mit Hammer (kein Text)."""
    with vorn(c, "cam", s=s):
        for x in (-0.15, 0.15):
            cyl(f"{name}_p{x}", (x, 0.02, 0), 0.03, 0.5, "wood_d", n=8, olw=OLW_S)
        platte(name, [(-0.28, 0.24), (0.28, 0.24), (0.28, 0.64), (-0.28, 0.64)], 0.05, "wood:planken", y=0.0); platte(name + "_f", [(-0.22, 0.29), (0.22, 0.29), (0.22, 0.59), (-0.22, 0.59)], 0.065, "flag", olw=0, shadow=False)
        with lokal((0, -0.08, 0.44), kipp=-38):
            platte(name + "_s", [(-0.02, -0.15), (0.02, -0.15), (0.02, 0.05), (-0.02, 0.05)], 0.02, "gold_l", olw=0, shadow=False); platte(name + "_k", [(-0.1, 0.03), (0.08, 0.03), (0.11, 0.06), (0.11, 0.11), (-0.1, 0.11)], 0.024, "gold", olw=0, shadow=False)


def leiter(name, a, b, w=0.17, n=6):
    a, b = Vector(a), Vector(b); q = (b - a).cross(Vector((0, 0, 1))).normalized() * w / 2
    for sg in (-1, 1):
        rod(f"{name}_h{sg}", a + q * sg, b + q * sg, 0.026, "wood", n=8, olw=OLW_S)
    for i in range(n):
        p = a + (b - a) * (i + 0.6) / n; rod(f"{name}_s{i}", p - q, p + q, 0.018, "wood", n=6, olw=OLW_S * 0.8, shadow=False)


def geruest(name, face, plane, u0, u1, z0, decks, d=0.3, oben=0.34, felder=2):
    """Holzgeruest vor einer Wand: Stangen, Bohlenlagen, Diagonalen."""
    us = [u0 + (u1 - u0) * i / felder for i in range(felder + 1)]; top = decks[-1] + oben
    for i, u in enumerate(us):
        for j, t in enumerate((0.05, d)):
            rod(f"{name}_st{i}{j}", fp(face, plane, u, z0, t), fp(face, plane, u, top if j else decks[-1] + 0.05, t), 0.028, "wood_d", n=8, olw=OLW_S)
    for k, z in enumerate(decks):
        box(f"{name}_deck{k}", fp(face, plane, (u0 + u1) / 2, z, (0.02 + d) / 2 + 0.02), fs(face, abs(u1 - u0) + 0.16, 0.045, d + 0.06), "wood:planken", bev=0.006, olw=OLW_S * 1.1)
        rod(f"{name}_riegel{k}", fp(face, plane, u0 - 0.05, z - 0.05, d + 0.02), fp(face, plane, u1 + 0.05, z - 0.05, d + 0.02), 0.024, "wood", n=8, olw=OLW_S)
    rod(name + "_gel", fp(face, plane, u0 - 0.05, top - 0.06, d + 0.02), fp(face, plane, u1 + 0.05, top - 0.06, d + 0.02), 0.022, "wood", n=8, olw=OLW_S)
    zs = [z0] + list(decks)
    rod(name + "_dia", fp(face, plane, us[0], zs[0] + 0.05, d + 0.03), fp(face, plane, us[1], zs[1] - 0.06, d + 0.03), 0.02, "wood", n=6, olw=OLW_S * 0.9, shadow=False)


def _bild_mat(pfad):
    """Fertiges Figurenbild als ungeschattetes Material mit Transparenz."""
    m = bpy.data.materials.new(os.path.basename(pfad)); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; N.clear(); L_ = nt.links.new
    t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(pfad); t.extension = 'CLIP'
    e, d, x, a = (N.new("ShaderNode" + n) for n in ("Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    L_(t.outputs["Color"], e.inputs["Color"]); L_(t.outputs["Alpha"], x.inputs["Fac"]); L_(d.outputs[0], x.inputs[1]); L_(e.outputs[0], x.inputs[2]); L_(x.outputs[0], a.inputs["Surface"])
    return m


# Ein Schlag dauert 1,2 s, in Schritten von 0,05 s: ausholen und halten, zuschlagen, liegen lassen, anheben
SCHLAG = [0] * 7 + [1, 2, 3] + [4] * 6 + [3, 3, 2, 2, 2, 1, 1, 1]
BAUARBEITER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "units", "bauarbeiter", "menschen_bauarbeiter_hammer_")
ARM = Vector((0.62, -0.128, 0.255))                        # Trefferpunkt ab Fusspunkt bei Koerperhoehe 0,9


def arbeiter(ziel, boden, phase=0.0, hoehe=0.9, tag="v01"):
    """Bauarbeiter, der mit dem Hammer auf ziel schlaegt; blickt nach +X (im Bild links unten) und steht auf boden.
    Die Bewegungsbilder stammen aus dem Figur-Skript (bauarbeiter_export.py). Jedes wird eine eigene Ebene, die App
    zeigt sie nacheinander. Die Bildtafel folgt der Tiefe der Figur, damit Gelaender und Stangen richtig verdecken."""
    phase = round(phase + (0.0 if GROSS else 0.42), 2)      # benachbarte Baustellen haemmern nicht im Gleichtakt
    info = json.load(open(BAUARBEITER + tag + ".json")); k = hoehe / info["hoehe"]; B = info["ortho"] * k; ax, ay = info["anchor"]
    ziel = Vector(ziel); r = ARM * (hoehe / 0.9); f = Vector((ziel.x - r.x, ziel.y - r.y, boden))
    must(abs(ziel.z - boden - r.z) < 0.05, f"Ziel {ziel.z - boden:.3f} ueber dem Boden, der Hammer trifft bei {r.z:.3f}")
    t30 = math.tan(math.radians(T.EL))
    def punkt(u, v):                                       # Bildpunkt -> Welt; die Verschiebung zur Kamera sieht man nicht
        q, w = (u - ax) * B, (ay - v) * B
        return f + R_SCR * q + UP * w + CAMD * (0.17 + max(0.0, w) * t30 + 0.5 * max(0.0, -q))
    for n in range(info["bilder"]):
        with fx_layer(f"arbeiter{n}", "front_cut", period=len(SCHLAG) * 0.05, phase=phase, slots=[int(q == n) for q in SCHLAG], rest=(n == 4)):
            bm = bmesh.new(); uv = bm.loops.layers.uv.new("bild"); us, vs = (0.0, ax, 1.0), (0.0, ay, 1.0)
            g = [[(bm.verts.new(punkt(u, v)), (u, 1.0 - v)) for u in us] for v in vs]
            for i in range(2):
                for j in range(2):
                    q = (g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]); fl = bm.faces.new([p[0] for p in q]); lage = dict(q)
                    for lp in fl.loops:
                        lp[uv].uv = lage[lp.vert]
            mk(f"arbeiter{n}", bm, _bild_mat(BAUARBEITER + f"f{n}_{tag}.png"), olw=0, smooth=False)
    treff = [int(i in (10, 11)) for i in range(len(SCHLAG))]   # Schlagstern in den ersten 0,1 s des Treffers
    with fx_layer("schlag", "front", period=len(SCHLAG) * 0.05, phase=phase, slots=treff, rest=False):
        c = ziel + CAMD * 0.5; T.PAL["funke"] = ("#FFF8E0", (1, 1, 1), 0, True)
        kam_prism("schlag_a", c, T.star_pts(0.17, 0.07, 6, 75.0), 0.01, "gold_l", olw=OLW_S); kam_prism("schlag_b", c + CAMD * 0.03, T.star_pts(0.10, 0.045, 6, 75.0), 0.01, "funke", olw=0)
    for n, (z, rr, h) in enumerate(((0.0, 0.15, 0.55), (0.55, 0.2, 0.3))):      # unsichtbarer Koerper, wirft nur den Schatten
        ob = cyl(f"arb_schatten{n}", (f.x, f.y, boden + z * hoehe), rr * hoehe, h * hoehe, "wood_d", n=12, olw=0); ob.visible_camera = False


def pfosten(name, x, y, z0, h, w=0.1):
    box(name, (x, y, z0 + h / 2), (w, w, h), "wood", bev=0.008, olw=OLW_S * 1.2)


def richtkranz(p, s=1.0):
    """Kranz mit Baendern am Mast: das Richtfest."""
    p = Vector(p); q = p + Vector((0, 0, 0.42 * s))
    rod("rk_mast", p, q + Vector((0, 0, 0.12 * s)), 0.026, "wood_d", n=8, olw=OLW_S); sphere("rk_knauf", q + Vector((0, 0, 0.15 * s)), 0.05, "gold", seg=12, olw=OLW_S)
    torus("rk_kranz", q - Vector((0, 0, 0.1 * s)), 0.17 * s, 0.055 * s, "leaf", rot=(0, 0, 0), n=26, k=8, olw=OLW_S)
    for i in range(6):
        a = math.radians(60 * i + 20); sphere(f"rk_b{i}", q + Vector((0.19 * s * math.cos(a), 0.19 * s * math.sin(a), -0.07 * s)), 0.032 * s, ("flower", "gold_l", "white")[i % 3], seg=10, olw=OLW_S * 0.7, shadow=False)
    with fx_layer("rk_band", "front_cut", cloth="banner", amp=1.3):
        for i, x in enumerate((-0.075, 0.075)):            # zwei breite Baender, ganz vor dem Kranz
            w, l = 0.066, 0.36 + 0.06 * i
            cam_prism(f"rk_band{i}", q + R_SCR * x * s + TO_CAM * (0.3 * s) - Vector((0, 0, 0.12 * s)), [(-w, 0), (w, 0), (w, -l), (0, -l + 0.06), (-w, -l)], 0.015, ("flag", "gold")[i], olw=OLW_S * 0.8)
    twinkle(q + Vector((0, 0, 0.17 * s)), 0.15)


def staub(p, w=0.7, h=0.5, n=4):
    PARTS.append(dict(at=Vector(p), w=w, h=h, n=n, period=3.0, kind="mote", color="#F6E2B8"))


def fundament(h=0.16):
    a, b = HX; m = (a + b) / 2
    box("fundament", (m, m, P + h / 2), (b - a + 0.1, b - a + 0.1, h), "stone_d:mauer_k", bev=0.02); box("fund_rand", (m, m, P + h), (b - a + 0.14, b - a + 0.14, 0.05), "stone", olw=OLW_S)
    box("dielen", (m, m, P + h + 0.03), (b - a, b - a, 0.03), "wood:planken", olw=0)
    return P + h + 0.03


# ---------------------------------------------------------------- Bauabschnitte
def abschnitt_1():
    """Baugrube: Schnurgeruest, erste Fundamentsteine, Erdhaufen mit Spaten, Schubkarre, Material."""
    thema_farben(); erdplatz(grube=True); a, b = HX
    n = 4 if GROSS else 3; q = (b - a - 0.14) / n
    for i in range(n):                                     # erste Fundamentreihe in der Grube
        for j, (x, y) in enumerate(((a + 0.17, a + 0.12 + q * (i + 0.5)), (a + 0.12 + q * (i + 0.5), a + 0.17))):
            if (i, j) in ((n - 1, 1),) or (i == 0 and j == 1):
                continue
            box(f"fs{i}{j}", (x, y, 0.13), (0.22 if j == 0 else q - 0.03, q - 0.03 if j == 0 else 0.22, 0.22), ("block", "block_l", "block_d")[(i + j) % 3], bev=0.02, olw=OLW_S * 1.1)
    e = [(b + 0.07, b + 0.07), (b + 0.07, a - 0.07), (a - 0.07, a - 0.07), (a - 0.07, b + 0.07)]
    for i, (x, y) in enumerate(e):
        cyl(f"sp{i}", (x, y, P), 0.032, 0.34, "wood", n=8, olw=OLW_S); cyl(f"sp_k{i}", (x, y, P + 0.24), 0.04, 0.05, "flag", n=8, olw=OLW_S * 0.7, shadow=False)
    for i in range(4):
        rod(f"schnur{i}", (*e[i], P + 0.27), (*e[(i + 1) % 4], P + 0.27), 0.016, "seil", n=6, olw=OLW_S * 0.7, shadow=False)
    haufen("haufen", o(0.92, -0.86), 0.36 if GROSS else 0.27, 0.36 if GROSS else 0.28)
    if GROSS:
        schubkarre("karre", o(0.88, -0.02), rz=100, s=0.95); stammstapel("staemme", o(-0.86, 0.92), rz=0, n=3, L=0.72, r=0.085)
        schild("schild", o(1.16, 0.7), 0.85); garden(P, [(-1.2, 1.18, 0.5, None)])
    else:
        stammstapel("staemme", o(-0.86, 0.96), rz=0, n=2, L=0.42, r=0.07); schild("schild", o(1.0, 0.1), 0.78)
    spitzhacke("hacke", o(0.55, -0.35) if GROSS else o(0.98, -0.05), kipp=-24, s=0.9)
    zx, zy = (0.6, 0.86) if GROSS else (0.52, 0.5)          # er schlaegt den naechsten Absteckpfahl ein
    pfosten("pfahl", zx, zy, P - 0.02, 0.275, 0.09); arbeiter((zx, zy, P + 0.255), P)
    staub(o(0.9, -0.8, P + 0.3))


def abschnitt_2():
    """Rohbau: Fundament, Mauerwerk bis Bruesthoehe, Staenderwerk, Geruest, Kran."""
    thema_farben(); erdplatz(); a, b = HX; z = fundament(); H = 1.12 if GROSS else 1.02; hw = 0.46 if GROSS else 0.38; m = (a + b) / 2
    for f in ('x', 'y'):                                   # Mauerwerk, zur Tuer hin abgetreppt
        n = 4 if GROSS else 3; w = (b - a - 0.1) / n
        for i in range(n):
            if f == 'x' and i == n - 2:
                continue                                   # Tueroeffnung
            hh = hw * ((1.0, 0.72, 1.0, 0.86) if f == 'x' else (1.0, 1.0, 0.7, 0.42))[i]; u = a + 0.05 + w * (i + 0.5)
            box(f"mw_{f}{i}", fp(f, b - 0.07, u, z + hh / 2), fs(f, w, hh, 0.13), "stone:mauer_k", olw=OLW_S * 1.2); box(f"mw_{f}{i}k", fp(f, b - 0.07, u, z + hh), fs(f, w + 0.01, 0.035, 0.15), "block_l", olw=OLW_S * 0.7, shadow=False)
    box("wand_h1", (a + 0.05, m, z + hw / 2), (0.1, b - a, hw), "stone:mauer_k"); box("wand_h2", (m, a + 0.05, z + hw / 2), (b - a, 0.1, hw), "stone:mauer_k")
    ecken = [(b - 0.05, b - 0.05), (b - 0.05, a + 0.05), (a + 0.05, b - 0.05), (a + 0.05, a + 0.05), (b - 0.05, m), (m, b - 0.05)]
    for i, (x, y) in enumerate(ecken):
        pfosten(f"pf{i}", x, y, z, H)
    zt = z + H + 0.05
    box("rae_x", (b - 0.05, m, zt), (0.11, b - a + 0.16, 0.1), "wood", bev=0.008, olw=OLW_S * 1.2); box("rae_xh", (a + 0.05, m, zt), (0.11, b - a + 0.16, 0.1), "wood", bev=0.008, olw=OLW_S * 1.2)
    box("rae_yh", (m, a + 0.05, zt), (b - a + 0.16, 0.11, 0.1), "wood", bev=0.008, olw=OLW_S * 1.2)
    box("rae_y", (a + (b - a) * 0.27, b - 0.05, zt), ((b - a) * 0.6, 0.11, 0.1), "wood", bev=0.008, olw=OLW_S * 1.2)   # rechte Raehmseite noch halb offen
    beam('x', b - 0.05, (a + 0.1, z + H * 0.62), (a + 0.42 * K, z + H), 0.07, "wood_d"); beam('x', b - 0.05, (b - 0.1, z + H * 0.62), (b - 0.42 * K, z + H), 0.07, "wood_d"); beam('y', b - 0.05, (a + 0.1, z + H * 0.62), (a + 0.4 * K, z + H), 0.07, "wood_d")
    geruest("ger", 'y', b + 0.04, a + 0.02, b - 0.1, P, (z + 0.62,) if GROSS else (z + 0.5,), d=0.3 if GROSS else 0.24)
    leiter("leiter", (b + 0.42 * K, a + 0.3 * K, P), (b + 0.04, a + 0.3 * K, zt + 0.14), 0.18 if GROSS else 0.15, 7)
    if GROSS:
        kran("kran", (a + 0.3, a + 0.3, z), 2.4, (-0.3, 0.95), 1.0, blocklast(0.24), tief=0.42, r=0.055, steig=0.36)
        schubkarre("karre", o(0.98, 0.3), rz=95, s=0.9, inhalt="erde"); blockstapel("steine", o(1.0, -0.86), 2, 2, 2, (0.2, 0.2, 0.15), rz=-5); stammstapel("staemme", o(-0.2, 1.14), rz=0, n=2, L=0.7, r=0.075); schild("schild", o(1.04, 1.02), 0.85); barrel("fass", o(0.56, 1.1), 0.12, 0.27)
    else:
        kran("kran", (a + 0.22, a + 0.22, z), 2.15, (0.95, -0.25), 0.76, blocklast(0.19), tief=0.33, r=0.048, steig=0.36)
        blockstapel("steine", o(1.02, 0.36), 2, 1, 2, (0.16, 0.16, 0.12), rz=90); schild("schild", o(1.04, 1.02), 0.7)
    dk = z + (0.62 if GROSS else 0.5) + 0.022; tx = b - 0.32 * K   # Bruestungsriegel zwischen Mittel- und Eckpfosten
    box("riegel", ((m + b) / 2, b - 0.05, dk + 0.12), ((b - a) / 2, 0.09, 0.09), "wood", bev=0.008, olw=OLW_S * 1.2)
    pfosten("zapfen", tx, b, dk + 0.1, 0.155, 0.085)
    arbeiter((tx, b, dk + 0.255), dk, phase=0.3)
    staub((b, m, z + hw + 0.1))


def abschnitt_3():
    """Dachstuhl: Waende verputzt, Sparren stehen, hinten liegen schon Ziegel; Richtkranz auf dem First."""
    thema_farben(); erdplatz(); a, b = HX; z = fundament(); H = 1.0 if GROSS else 0.92; m = (a + b) / 2; L = b - a
    box("haus", (m, m, z + H / 2), (L, L, H), "plaster", bev=0.01); box("socke", (m, m, z + 0.1), (L + 0.05, L + 0.05, 0.2), "stone:mauer_k", olw=OLW_S)
    zt = z + H
    for f in ('x', 'y'):
        for i, (p, q) in enumerate((((a + 0.05, z + 0.2), (a + 0.05, zt)), ((b - 0.05, z + 0.2), (b - 0.05, zt)), ((a, zt - 0.05), (b, zt - 0.05)), ((a, z + 0.62 * H), (b, z + 0.62 * H)))):
            beam(f, b, p, q, 0.095, "wood_d", d=0.045, name=f"fw_{f}{i}")
        beam(f, b, (a + 0.1, z + 0.22), (a + 0.36 * K, z + 0.6 * H), 0.075, "wood_d", d=0.04, name=f"fw_{f}s")
    tw = 0.17 * (1 if GROSS else 0.8); tu = m + 0.12 * K
    fprism("tuer", 'x', b, [(tu - tw, z), (tu + tw, z), (tu + tw, z + 0.52)] + arc(tu, z + 0.52, tw, 0, 180, 10)[1:-1] + [(tu - tw, z + 0.52)], 0.055, "dark", olw=OLW_S); arch_ring("tuer_r", 'x', b, tu, z + 0.52, tw, tw + 0.08, "stone_d", n=5, d=0.08)
    fw = 0.15 * (1 if GROSS else 0.85); fu = m + 0.16 * K
    fprism("fenster", 'y', b, [(fu - fw, z + 0.3), (fu + fw, z + 0.3), (fu + fw, z + 0.58 * H), (fu - fw, z + 0.58 * H)], 0.03, "dark", olw=OLW_S)
    rh = 0.78 if GROSS else 0.62; ov = 0.12; xm = m; nS = 5 if GROSS else 4
    hin = 0.46                                             # Anteil des Dachs, der schon gedeckt ist (hinten)
    gable_roof("dach", (m, a + L * hin / 2, zt), L, L * hin, rh, "roof", axis='y', over=ov, rows=3, band="roof_l")
    box("first", (xm, m + 0.04, zt + rh - 0.02), (0.09, L + 0.3, 0.09), "wood", bev=0.008, olw=OLW_S * 1.1)
    y0 = a + L * hin + ov + 0.06
    for i in range(nS - 1):
        y = y0 + (b + 0.08 - y0) * i / (nS - 2)
        for sg in (-1, 1):
            rod(f"sparren{i}{sg}", (xm + sg * (L / 2 + ov), y, zt - 0.04), (xm, y, zt + rh), 0.04, "wood", n=6, olw=OLW_S * 1.1)
    for t in (0.36, 0.72):                                 # Latten auf der sichtbaren Dachseite
        x = xm + (L / 2 + ov) * (1 - t); rod(f"latte{t}", (x, y0 - 0.1, zt + rh * t + 0.03), (x, b + 0.12, zt + rh * t + 0.03), 0.024, "wood_d", n=6, olw=OLW_S * 0.9, shadow=False)
    rod("kehl", (xm - L * 0.27, b + 0.08, zt + rh * 0.45), (xm + L * 0.27, b + 0.08, zt + rh * 0.45), 0.036, "wood", n=6, olw=OLW_S)
    richtkranz((xm, a + L * 0.3, zt + rh), 1.0 if GROSS else 0.85)   # hinten, damit die Baender nicht vor dem Arbeiter haengen
    geruest("ger", 'y', b + 0.05, a + 0.02, b - 0.04, P, (z + 0.36, z + 0.84) if GROSS else (z + 0.72,), d=0.28 if GROSS else 0.22, oben=0.3)
    leiter("leiter", (b + 0.4 * K, a + 0.26 * K, P), (b + 0.06, a + 0.26 * K, zt + 0.18), 0.18 if GROSS else 0.15, 7)
    if GROSS:
        with placed(o(0.98, -0.72)):                       # Ziegelstapel
            for i, (x, y, zz) in enumerate(((-0.13, -0.12, 0), (0.13, -0.12, 0), (-0.13, 0.12, 0), (0.13, 0.12, 0), (0, 0, 0.17))):
                box(f"zg{i}", (x, y, zz + 0.085), (0.24, 0.22, 0.16), ("roof", "roof_l")[i % 2], bev=0.015, olw=OLW_S)
        stammstapel("staemme", o(0.1, 1.16), rz=0, n=2, L=0.6, r=0.07); schubkarre("karre", o(0.98, 0.42), rz=95, s=0.88); schild("schild", o(1.06, 1.04), 0.82); lantern("lampe", o(-1.14, 1.16), 0.55)
    else:
        with placed(o(1.02, 0.3)):
            for i, (y, zz) in enumerate(((-0.11, 0), (0.11, 0), (0, 0.14))):
                box(f"zg{i}", (0, y, zz + 0.07), (0.2, 0.2, 0.13), ("roof", "roof_l")[i % 2], bev=0.012, olw=OLW_S)
        schild("schild", o(1.04, 1.04), 0.68)
    dk = z + (0.84 if GROSS else 0.72) + 0.022             # oberste Lage; er schlaegt den Sparrenfuss fest
    arbeiter((xm + (L / 2 + ov) * (1 - (dk + 0.225 - zt) / rh), b + 0.08, dk + 0.255), dk, phase=0.6)
    staub((xm + 0.2, y0 + 0.2, zt + rh * 0.8), 0.8, 0.4)


def thema_farben():
    FELSEN.clear(); farbe("fels", "#A2978E"); farbe("block", "#D6CEC1", (0.64, 0.64, 0.88))


FN = {1: abschnitt_1, 2: abschnitt_2, 3: abschnitt_3}
BUILD = {"site_3": dict(slug="site-3", half=1.5, h=lambda L: 3.6, fn=FN), "site_2": dict(slug="site-2", half=1.0, h=lambda L: 3.2, fn=FN)}

if __name__ == "__main__":
    bauen(BUILD)
