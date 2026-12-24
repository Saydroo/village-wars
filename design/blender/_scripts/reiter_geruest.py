# -*- coding: utf-8 -*-
"""GERUEST FUER PFERD UND REITERIN (Lanzenreiterin), wird von einheit_bewegung.py benutzt.

Bau-Koordinaten wie im Figur-Skript: die Reiterin steht auf z = 0, der Boden liegt bei z = -SITZ.
Reihenfolge: Reiterin (Huefte, Brust, Kopf) -> Pferderumpf (pferd_m) -> ganze Figur (wurzel_m).
Hals, Kopf, Ohren, Maehne, Schweif und Zuegel baut das Figur-Skript gleich in der richtigen Lage (setze()).
  ph  Pferderumpf (rechts, vor, hoch)      pn  Nicken um die Mitte (+ Vorderhand hoch)    ps  Steigen um die Hinterhand    pr  Rollen
  bVR bVL bHR bHL  Huf (vor, hoch, Grad: + Trachten hoch) zur Ruhelage     bkV bkH  0 Huf am Boden gefuehrt .. 1 am Rumpf
  hg kg  Hals und Kopf (nicken, seitlich)  oR oL  Ohren angelegt (Grad)    wm ws wd  Grundwehen von Maehne, Schweif, Schabracke
"""
import math
import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion

SITZ, BEIN = 0.83, 0.110
BODEN = -SITZ
HUFE = {"VR": (0.235, 0.520), "VL": (-0.235, 0.520), "HR": (0.240, -0.700), "HL": (-0.240, -0.700)}
HINTERHAND, MITTE = Vector((0.0, -0.70, -0.02)), Vector((0.0, -0.10, 0.20))
DE_Y, DE_A, DE_B, DE_M, DE_H, DE_S = -0.130, 0.395, 0.960, 0.210, 0.425, -0.300      # Schabracke in Bau-Koordinaten


def verbinde(ns):
    """Hilfsfunktionen aus einheit_bewegung.py uebernehmen."""
    globals().update({k: ns[k] for k in ("rx", "ry", "rz", "tr", "glatt", "an", "rumpf_m", "kopf_m", "verforme", "feder", "baum", "WEICH")})


def pz(z):
    return z + BEIN * max(0.0, min(1.0, (z - 0.20) / 0.22)) - SITZ


# === MATRIZEN =================================================================
def pferd_m(st):
    return (tr(st["ph"]) @ tr(HINTERHAND) @ rx(st["ps"]) @ tr(-HINTERHAND)
            @ tr(MITTE) @ rx(st["pn"]) @ ry(st["pr"]) @ tr(-MITTE))


def wurzel_m(st):
    """Ganze Figur; kipp legt sie auf die linke Seite, gedreht wird um die Aussenkante der linken Hufe."""
    q = st["q"]
    return (tr((st["o"][0], st["o"][1], st["j"])) @ rz(st["y"]) @ tr((-0.40, 0, 0)) @ ry(-st["kipp"]) @ tr((0.40, 0, 0))
            @ Matrix.Diagonal((q ** -0.5, q ** -0.5, q, 1.0)) @ tr((0, 0, SITZ)))


def brust_inv(st):
    """Raumrichtung -> Brust-Koordinaten."""
    return (pferd_m(st) @ ry(st["s"]) @ rx(-st["v"]) @ rz(st["d"])).to_3x3().inverted()


def lanze_d(st):
    """Lanzenrichtung in Brust-Koordinaten; `sw` gilt im Raum: Drehen, Beugen und das steigende Pferd verreissen den Stoss nicht."""
    return (brust_inv(st) @ Vector(st["sw"]).normalized()).normalized()


def huf_m(st, nm):
    (bx, by), (dy, dz, g) = HUFE[nm], st["b" + nm]
    bk, Mp = st["bk" + nm[0]], pferd_m(st)
    A0 = Vector((bx, by, pz(0.22))); p = A0 + Vector((0, dy, dz))
    R = Quaternion().slerp(Mp.to_quaternion(), bk).to_matrix().to_4x4() @ rx(-g)
    M = tr(p.lerp(Mp @ p, bk)) @ R @ tr(-A0)
    tief = min((M @ Vector((bx, by + 0.022 + q, BODEN))).z for q in (-0.19, 0.19)) - (BODEN + dz)
    return tr((0, 0, -tief * (1 - bk))) @ M                # am Boden gefuehrt zaehlt der tiefste Punkt des Hufs


def knochen(p0, p1, q0, q1):
    r0, r1 = (p1 - p0).normalized(), (q1 - q0).normalized()
    return tr(q0) @ r0.rotation_difference(r1).to_matrix().to_4x4() @ Matrix.Scale((q1 - q0).length / (p1 - p0).length, 4, r0) @ tr(-p0)


def bein_m(st, nm, Mh):
    """Ober- und Unterschenkel per Zwei-Knochen-IK: vorn knickt das Knie nach vorn, hinten das Sprunggelenk nach hinten."""
    bx, by = HUFE[nm]; s = 1 if nm[0] == "V" else -1; Mp = pferd_m(st)
    h0, k0, a0 = Vector((bx, by, pz(0.80))), Vector((bx, by + (0.012 if s > 0 else -0.045), pz(0.40))), Vector((bx, by, pz(0.22)))
    h1, a1 = Mp @ h0, Mh @ a0
    l1, l2 = (k0 - h0).length, (a0 - k0).length
    v = a1 - h1; D = max(v.length, abs(l1 - l2) + 0.02); u = v.normalized()
    f = max(1.0, D / (l1 + l2 - 1e-4)); L1, L2 = l1 * f, l2 * f
    if f > 1.30:
        print(f"HINWEIS Pferdebein {nm} um {f:.2f} gestreckt")
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D); hh = math.sqrt(max(0.0, L1 * L1 - a * a))
    vor = Mp.to_3x3() @ Vector((0, s, 0)); p = (vor - u * vor.dot(u)).normalized()
    k1 = h1 + u * a + p * hh
    return knochen(h0, k0, h1, k1), knochen(k0, a0, k1, a1), (h1, k1, a1)


# === EINSATZ 1: vor dem Aufbau ================================================
def setze(g, st, cp):
    Ri, D = brust_inv(st), lanze_d(st)
    W = (Ri @ Vector(st["n"])).cross(D).normalized(); N = D.cross(W).normalized(); pc = st["pc"]
    g["AX_LA"], g["GRIFF"] = D, st["gr"]
    g["ROT"] = {"R": cp.orient_matrix(-D, D * pc[0] + W * pc[1] + N * pc[2], mirror=True), "L": cp.orient_matrix(-g["AX_ZU"], Vector((0.6, -0.8, 0.0)))}
    wi = (Ri @ Vector(st["_wimpel"])).normalized(); a = max(-0.72, min(0.72, wi.dot(D))); quer = (wi - D * wi.dot(D)).normalized()
    g["WIMPEL"] = quer * math.sqrt(1 - a * a) + D * a
    g["HALS_G"], g["KOPF_G"], g["OHR"] = st["hg"], st["kg"], {1: st["oR"], -1: st["oL"]}
    for k in ("WEHEN", "WEHEN_U", "WEHEN_M", "WEHEN_S"):
        g[k] = Vector(st["_" + k])
    g["WELLE"] = st["_welle"]


# === NACHSCHWINGEN ============================================================
def schwung(vl, t, st):
    W = lambda s: wurzel_m(s) @ pferd_m(s)
    grenze = lambda v, a, b: tuple(max(p, min(q, x)) for x, p, q in zip(v, a, b))

    def weg(M, punkt, om, z):
        """Federweg eines Punktes, der an M(st) haengt, in dessen eigenen Koordinaten."""
        f = feder(lambda tt: (lambda s: W(s) @ M(s) @ (punkt(s) if callable(punkt) else Vector(punkt)))(vl.bei(tt)), vl, t, om, z)
        return (W(st) @ M(st)).to_3x3().inverted() @ f
    eins = lambda s: Matrix.Identity(4)
    hals = lambda s: tr((0, 0.43, 0.34)) @ rz(-s["hg"][1]) @ rx(-s["hg"][0]) @ tr((0, -0.43, -0.34))
    wind = Vector(st["wind"])
    st["_WEHEN"] = grenze(weg(kopf_m, (0.10, -0.55, 1.50), 13.0, 0.42) * 0.8 + wind * 0.8, (-0.15, -0.24, -0.03), (0.15, 0.05, 0.22))
    u = weg(lambda s: rumpf_m(s, 0.45), (0, -0.80, 0.80), 10.0, 0.42) + wind
    st["_WEHEN_U"] = grenze((u.x, u.y, u.z + 0.35 * abs(u.y)), (-0.28, -0.46, -0.04), (0.28, 0.04, 0.42))
    m = weg(hals, (0, 0.85, 1.05), 14.0, 0.38) * 0.7 + Vector(st["wm"])
    st["_WEHEN_M"] = grenze(m, (-0.10, -0.24, -0.04), (0.10, 0.06, 0.22))
    s_ = weg(eins, (0, -1.42, -0.20), 8.0, 0.34) + Vector(st["ws"])
    st["_WEHEN_S"] = grenze(s_, (-0.42, -0.62, -0.05), (0.42, 0.10, 0.80))
    d_ = weg(eins, (0, 0, -0.30), 12.0, 0.45) * 0.8 + Vector(st["wd"])
    st["_WEHEN_D"] = grenze(d_, (-0.12, -0.20, -0.02), (0.12, 0.10, 0.20))
    f_ = weg(lambda s: rumpf_m(s, 1.0, 1.0), lambda s: Vector(s["R"]) + lanze_d(s) * (1.82 - s["gr"]), 12.0, 0.45)
    st["_wimpel"] = tuple(Vector(st["wi"]) + ((W(st) @ rumpf_m(st, 1.0, 1.0)).to_3x3() @ f_) * 1.1)
    b = weg(kopf_m, (0.10, 0.10, 2.70), 18.0, 0.32)
    st["_busch"] = tuple(b * min(1.0, 0.12 / max(b.length, 1e-6)))
    st["_welle"] = 2 * math.pi * t * vl.c.get("wellen", 1)


# === EINSATZ 2: Geruest anwenden ==============================================
def bewege(g, st):
    bpy.context.view_layer.update()
    for o in bpy.data.objects:                             # Rumpf unter der Kleidung: keine nackte Haut beim Beugen
        if o.name.startswith("rumpf") and o.data.materials:
            for i in range(len(o.data.materials)):
                o.data.materials[i] = g["M"]["BLUE_D"]
    Mp = pferd_m(st); Mpi = Mp.inverted(); Mb, Mk = Mp @ rumpf_m(st, 1.0, 1.0), Mp @ kopf_m(st)
    F = {n: huf_m(st, n) for n in HUFE}; B = {n: bein_m(st, n, F[n]) for n in HUFE}

    ist_pferd = lambda n: n.startswith(("pferd_", "linie_pferd_"))      # strang() meldet auch Maehne und Schweif als Kopfhaar an
    kopf = {o.name for o in g["head_objs"] if not ist_pferd(o.name)}
    busch = [o for o in g["head_objs"] if o.name.startswith(("barettfeder", "linie_barettfeder"))]; bv = np.array(st["_busch"], float)
    if busch and np.linalg.norm(bv) > 1e-4:
        zs = [(o.matrix_world @ Vector(c)).z for o in busch for c in o.bound_box]; z0, z1 = min(zs), max(zs)

        def f_busch(P):
            q = np.clip((P[:, 2] - z0) / (z1 - z0), 0, 1)[:, None]
            return P + bv * (0.25 * q + 0.75 * q ** 2)
        for o in busch:
            i = g["head_objs"].index(o); g["head_objs"][i] = verforme(o, f_busch)
        kopf = {o.name for o in g["head_objs"] if not ist_pferd(o.name)}

    def wirbel(P, w):
        K = 24; T_ = np.array([np.array(rumpf_m(st, i / K)) for i in range(K + 1)])
        x = np.clip(w, 0, 1) * K; i = np.minimum(x.astype(int), K - 1); f = (x - i)[:, None, None]
        A = T_[i] * (1 - f) + T_[i + 1] * f
        return np.einsum("nij,nj->ni", A[:, :3, :3], P) + A[:, :3, 3]

    def ueber_decke(P, luft):
        """Stoff der Reiterin liegt auf der Schabracke auf, statt im Pferd zu verschwinden."""
        L = an(Mpi, P); y = L[:, 1]
        k = ((np.abs(L[:, 0]) / DE_A) ** 2.5 + (np.abs(y - DE_Y) / DE_B) ** 2.5) ** 0.4
        zz = np.sqrt(np.clip(1 - k * k, 0, 1))
        oben = DE_M + DE_H * zz + (0.060 * np.exp(-((y - 0.52) / 0.22) ** 2) + 0.045 * np.exp(-((y + 0.72) / 0.26) ** 2)) * zz + luft
        L[:, 2] = np.where(k < 1.0, np.maximum(L[:, 2], oben), L[:, 2])
        return an(Mp, L)

    def f_weich(P):
        return an(Mp, wirbel(P, glatt(0.80, 1.26, P[:, 2])))

    def f_rock(P):                                         # oben an der Huefte, unten auf Sattel und Schenkeln
        w = glatt(0.62, 0.83, P[:, 2])[:, None]
        return ueber_decke(an(Mp, P) * (1 - w) + f_weich(P) * w, 0.030)

    def f_schenkel(P):
        w = glatt(0.56, 0.84, P[:, 2])[:, None]
        return an(Mp, P) * (1 - w) + an(Mp @ rumpf_m(st, 0.0), P) * w

    def f_umhang(P):
        zo, zu = P[:, 2].max(), P[:, 2].min()
        w = 1.0 - 0.62 * np.clip((zo - P[:, 2]) / max(1e-6, zo - zu), 0, 1) ** 0.8
        return ueber_decke(an(Mp, wirbel(P, w)), 0.050)

    nick, roll = math.radians(st["pn"] + st["ps"]), math.radians(0.35 * st["pr"])
    a0, a1 = (np.array(Mp @ Vector((0, y, 0.05))) for y in (-0.72, 0.50)); achse = a1[:2] - a0[:2]

    def f_decke(P, luft=0.0):
        """Der Saum haengt nach unten, auch wenn das Pferd steigt, und weicht den Beinen aus."""
        A = P.copy(); A[:, 2] = np.maximum(P[:, 2], DE_M)
        ab_, w = P[:, 2] - A[:, 2], nick * (0.35 + 0.50 * glatt(-0.30, 0.35, P[:, 1]))      # vorn geht der Stoff mit der Brust mit, hinten haengt er
        Q = an(Mp, A) + np.stack([ab_ * math.sin(roll), -ab_ * np.sin(w), ab_ * np.cos(w)], 1) + np.array(st["_WEHEN_D"]) * (np.clip((DE_M - P[:, 2]) / (DE_M - DE_S), 0, 1.1) ** 1.3)[:, None]
        s = np.clip(((Q[:, :2] - a0[:2]) @ achse) / (achse @ achse), 0, 1)
        d = np.zeros_like(Q); d[:, :2] = Q[:, :2] - (a0[:2] + s[:, None] * achse); d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
        weg = np.zeros(len(Q)); ketten = []
        for n in HUFE:
            h, k, a = (np.array(p) for p in B[n][2]); hu = np.array(F[n] @ Vector((*HUFE[n], BODEN + 0.10)))
            ketten += [(h, k, 0.155, 0.165), (k, a, 0.165, 0.215), (a, hu, 0.225, 0.225)]
        for x, y in (("VR", "VL"), ("HR", "HL")):          # zwischen den Beinen spannt sich der Stoff
            ketten += [(np.array(B[x][2][i]), np.array(B[y][2][i]), r, r) for i, r in ((1, 0.165), (2, 0.200))]
        for p, q, r0, r1 in ketten:
            for w in np.linspace(0, 1, 7):
                m, r = p + (q - p) * w, r0 + (r1 - r0) * w
                t = np.einsum("ij,ij->i", m - Q, d); ab = np.linalg.norm(Q + d * t[:, None] - m, axis=1)
                raus = t + np.sqrt(np.maximum(r * r - ab * ab, 0))
                weg = np.maximum(weg, raus * (1 - glatt(0.45 * r, 2.40 * r, ab)))
        Q = Q + d * (np.clip(weg, 0, 0.45) + luft * glatt(0.0, 0.10, weg))[:, None] * glatt(DE_M + 0.12, DE_M - 0.12, P[:, 2])[:, None]
        Q[:, 2] = np.maximum(Q[:, 2], BODEN + 0.03)
        return Q

    def f_bein(n, teil):
        O, U, H = B[n][0], B[n][1], F[n]; zk, za = pz(0.40), pz(0.22)

        def f(P):
            z = P[:, 2]
            if teil == "huf":
                return an(H, P)
            if teil == "behang":                           # Fesselbehang sitzt am Huf und geht oben mit dem Bein mit
                w = glatt(pz(0.20), pz(0.275), z)[:, None] * 0.6
                return an(H, P) * (1 - w) + an(U, P) * w
            wk = glatt(zk - 0.11, zk + 0.11, z)[:, None]; wf = (1 - glatt(za - 0.04, za + 0.08, z))[:, None]
            return (an(O, P) * wk + an(U, P) * (1 - wk)) * (1 - wf) + an(H, P) * wf
        return f

    def f_schweif(P):
        Q = an(Mp, P); Q[:, 2] = np.maximum(Q[:, 2], BODEN + 0.03); return Q

    hand = np.array(g["ZH"]); maul = {s: np.array(g["_geb"][s]) for s in (1, -1)}

    def f_zuegel(s):
        def f(P):
            a, b = np.linalg.norm(P - maul[s], axis=1), np.linalg.norm(P - hand, axis=1)
            w = glatt(0.15, 0.85, a / np.maximum(a + b, 1e-6))[:, None]
            return an(Mp, P) * (1 - w) + an(Mb, P) * w
        return f

    for o in list(bpy.data.objects):
        if o.type not in ('MESH', 'CURVE', 'SURFACE'):
            continue
        n = o.name.removeprefix("linie_") if ist_pferd(o.name) else o.name
        if n in kopf:
            o.matrix_world = Mk @ o.matrix_world
        elif n.startswith(("pferd_bein_", "pferd_behang_", "pferd_huf_")):
            _, teil, b = n.split("_")[:3]; verforme(o, f_bein(b[:2], teil))
        elif n.startswith("pferd_schweif"):
            verforme(o, f_schweif)
        elif n.startswith("decke_hals"):
            o.matrix_world = Mp @ o.matrix_world
        elif n.startswith("decke"):
            verforme(o, f_decke)
        elif n.startswith(("hufeisen_decke", "hufeisen_vorn")):      # Wappen etwas vor dem gespannten Stoff, sonst flimmern beide
            verforme(o, lambda P: f_decke(P, 0.045))
        elif n.startswith(("zuegel_L", "zuegel_R")):
            verforme(o, f_zuegel(1 if n[7] == "R" else -1))
        elif n.startswith(("pferd_", "sattel", "buegel", "stiefel")):
            o.matrix_world = Mp @ o.matrix_world
        elif n.startswith("bein_"):
            verforme(o, f_schenkel)
        elif n.startswith("rock"):
            verforme(o, f_rock)
        elif n.startswith("umhang"):
            verforme(o, f_umhang)
        elif n.startswith(WEICH + ("hufeisen_brust",)):
            verforme(o, f_weich)
        else:                                              # Arme, Haende, Schulterplatten, Lanze, Zuegelende
            o.matrix_world = Mb @ o.matrix_world
    bpy.context.view_layer.update()


# === PRUEFUNG =================================================================
KOPF_T = ("kopf", "hut", "haar", "bueschel", "nase", "barettfeder")
LEIB_T = ("rumpf", "tunika", "rock", "guertel", "bein_", "stiefel")
LANZE = ("lanze_griff", "lanze_knauf", "lanze_teller", "lanze_schaft", "lanze_spitze")


def paare(st):
    return ((LANZE, KOPF_T), (LANZE, LEIB_T + ("umhang", "sattel")), (LANZE, ("arm_L", "armschiene_L", "handL_", "platte_L")),
            (LANZE, ("pferd_kopf", "pferd_hals", "pferd_ohr", "pferd_maehne", "pferd_schopf", "decke", "zuegel")),
            (("wimpel",), KOPF_T + ("pferd_kopf", "pferd_ohr")), (("handR_", "armschiene_R"), KOPF_T + LEIB_T + ("decke", "sattel")),
            (("handL_", "armschiene_L"), KOPF_T + LEIB_T + ("pferd_kopf", "pferd_hals")), (("pferd_kopf", "pferd_ohr"), LEIB_T + ("arm_L", "arm_R", "kopf")),
            (("pferd_huf", "pferd_behang"), ("decke", "stiefel", "buegel")),
            (("pferd_huf_V", "pferd_behang_V"), ("pferd_huf_H", "pferd_behang_H")), (("pferd_huf_VR", "pferd_behang_VR"), ("pferd_huf_VL", "pferd_behang_VL")))


def boden(st, W):
    """Hufe: keiner im Boden, mindestens einer drauf, solange die Figur nicht springt."""
    f = []; zs = {n: min((W @ p).z for p in baum((f"pferd_huf_{n}",))[1]) for n in HUFE}
    if min(zs.values()) < -0.025:
        f.append("Huf im Boden " + " ".join(f"{n}{z:+.3f}" for n, z in zs.items() if z < -0.025))
    if st["j"] < 0.01 and min(zs.values()) > 0.025:
        f.append(f"schwebt {min(zs.values()):+.3f}")
    za = min((W @ p).z for p in baum(LANZE)[1])
    if za < 0.0:
        f.append(f"Lanze im Boden {za:+.3f}")
    return f
