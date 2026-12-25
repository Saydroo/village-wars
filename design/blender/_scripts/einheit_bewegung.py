# -*- coding: utf-8 -*-
"""BEWEGUNG DER EINHEITEN: baut die abgenommene Figur und bewegt sie mit echter Koerpermechanik.

Die Figur-Skripte (militia_figur.py, ritter_figur.py, archer_figur.py) bleiben UNVERAENDERT: dieses
Skript fuehrt ihren Aufbau und ihre Schattierung aus und setzt dazwischen an zwei Stellen an:

  1. vor den Armen: Faeuste, Ellbogen, Waffe und Schild kommen aus dem Zeitverlauf (bewegung_daten.py)
  2. nach dem Aufbau, vor Kontur und Kamera: ein Geruest bewegt den ganzen Koerper
       Huefte      verschiebt sich, geht in die Knie, das Becken dreht mit
       Brust       dreht, beugt und neigt sich; Arme, Waffen und Kopf haengen daran
       Kopf        gleicht aus und behaelt das Ziel im Blick
       Beine       Zwei-Knochen-IK mit Knie, Fuss rollt ueber Ferse und Ballen
       Rock        geht mit den Oberschenkeln mit
       Umhang, Helmbusch, Haar, Baender, Wimpel   schwingen als Feder nach
       ganze Figur Sprung, Drehung, Stauchen/Strecken, Umfallen
     dazu die Schwertspur (Lichtbogen hinter der Klinge) bzw. der Stossblitz des Speers.

Aufruf:
  blender -b --factory-startup --python einheit_bewegung.py -- <einheit> <outdir> <clip>:<i>[,<i>..] ..
          [res=1040] [az=45,135,225,315] [nurpruefen]
Ergebnis: <clip>_<ii>_az<az>.png mit FESTEM Bildausschnitt; der Fusspunkt liegt in jedem Bild an
derselben Stelle (anker_<clip>.json). Zuschnitt, Atlas und Manifest macht einheit_export.py.
"""
import bpy, bmesh, sys, os, math, json, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import bewegung_daten as daten
import reiter_geruest as reiter
import katapult_geruest as katapult

argv = sys.argv[sys.argv.index("--") + 1:]
EINHEIT, OUT = argv[0], argv[1]
_opt = dict(a.split("=", 1) for a in argv[2:] if "=" in a)
RES = int(_opt.get("res", 1040))
FACINGS = tuple(int(a) for a in _opt["az"].split(",")) if "az" in _opt else None   # sonst laut Clip
NUR_PRUEFEN = "nurpruefen" in argv
AUFTRAG = [(c, int(i)) for a in argv[2:] if ":" in a and "=" not in a
           for c, l in [a.split(":")] for i in l.split(",")]
SKRIPT = {"knight": "ritter_figur.py", "militia": "militia_figur.py", "archer": "archer_figur.py", "spearman": "speerkaempfer_figur.py", "axeman": "axtkaempfer_figur.py", "shieldbearer": "schildtraegerin_figur.py", "crossbowman": "armbrustschuetze_figur.py", "lancer": "lanzenreiterin_figur.py", "catapult": "katapult_figur.py", "healer": "heilerin_figur.py", "mage": "magier_figur.py", "archangel": "erzengel_figur.py"}[EINHEIT]
LANG = EINHEIT in ("healer", "mage")                       # bodenlanges Gewand, Stab bleibt am Boden stehen, eigenes Licht
ENGEL = EINHEIT == "archangel"                             # langer Rock, Fluegel, Feuer an Klinge und Hand
SKRIPT_PFAD = os.path.join(HIER, SKRIPT)
REITET = EINHEIT == "lancer"
ORTHO, ZIEL = 5.2, Vector((0.0, 0.0, 1.15))      # weite Clips (Hiebspur, Sturz) nennen im Clip ein groesseres `ortho`
if REITET:
    ORTHO_G, ZIEL = 6.4, Vector((0.0, 0.25, 2.05))
# SPIEL-Facing -> (Kamera-Azimut, gespiegelt), wie im bisherigen Export
GAME_VIEW = {45: (315, True), 135: (135, False), 225: (225, True), 315: (45, False)}
os.makedirs(OUT, exist_ok=True)


# === ZEITVERLAUF ==============================================================
def pchip(ts, ys, t, loop):
    """Monotone kubische Interpolation (kein Ueberschwingen, an Umkehrpunkten weich)."""
    n = len(ts)
    if n == 1:
        return ys[0]
    if loop:
        P = 1.0
        ts = [ts[-2] - P if ts[-1] >= P else ts[-1] - P] + list(ts) + ([ts[1] + P] if ts[-1] >= P else [ts[0] + P, ts[1] + P])
        ys = [ys[-2] if ts[-2] >= P or len(ts) == n + 2 else ys[-1]] + list(ys) + ([ys[1]] if len(ts) == n + 2 else [ys[0], ys[1]])
        n = len(ts)
    h = [ts[i + 1] - ts[i] for i in range(n - 1)]
    dl = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
    k = max(0, min(n - 2, next((i for i in range(n - 1) if t <= ts[i + 1]), n - 2)))
    s = min(1.0, max(0.0, (t - ts[k]) / h[k]))
    s2, s3 = s * s, s * s * s
    return ((2 * s3 - 3 * s2 + 1) * ys[k] + (s3 - 2 * s2 + s) * h[k] * m[k]
            + (-2 * s3 + 3 * s2) * ys[k + 1] + (s3 - s2) * h[k] * m[k + 1])


class Verlauf:
    """Schluesselbilder eines Clips; nicht genannte Werte bleiben, wie sie zuletzt waren."""

    def __init__(self, clip):
        self.c = c = daten.CLIPS[EINHEIT][clip]
        self.n, self.fps, self.loop = c["n"], c["fps"], c.get("loop", True)
        self.dauer = self.n / self.fps
        self.formel = c.get("formel")
        self.keys = []
        st = dict(daten.GRUND[EINHEIT]); st.update(c.get("start", {}))
        for t, k in c.get("keys", []):
            st = dict(st); st.update(k); self.keys.append((t, st))

    def bei(self, t):
        if self.loop:
            t = t % 1.0
        if self.formel:
            st = dict(daten.GRUND[EINHEIT]); st.update(self.c.get("start", {})); st.update(self.formel(t))
            return st
        ts = [k[0] for k in self.keys]
        out = {}
        for name, v0 in self.keys[0][1].items():
            vals = [k[1][name] for k in self.keys]
            if isinstance(v0, bool) or v0 is None or isinstance(v0, str):
                i = max([j for j, q in enumerate(ts) if q <= t + 1e-6] or [0]); out[name] = vals[i]
            elif isinstance(v0, (tuple, list)):
                out[name] = tuple(pchip(ts, [v[j] for v in vals], t, self.loop) for j in range(len(v0)))
            else:
                out[name] = pchip(ts, vals, t, self.loop)
        return out


# === GERUEST ==================================================================
def rx(g): return Matrix.Rotation(math.radians(g), 4, 'X')
def ry(g): return Matrix.Rotation(math.radians(g), 4, 'Y')
def rz(g): return Matrix.Rotation(math.radians(g), 4, 'Z')
def tr(v): return Matrix.Translation(Vector(v))


BECKEN = Vector((0.0, 0.0, 0.80))
NACKEN = Vector((0.0, 0.0, 1.50))
BECKEN_DREH = 0.32
HUEFT_Z, KNIE_Z, KNOE_Z = 0.84, 0.46, 0.17


def rumpf_m(st, w, wd=None):
    """Weltmatrix der Wirbelsaeule beim Gewicht w (0 Becken .. 1 Brust)."""
    wd = BECKEN_DREH + (1 - BECKEN_DREH) * w if wd is None else wd
    return (tr(st["h"]) @ tr(BECKEN) @ ry(st["s"] * w) @ rx(-st["v"] * w) @ rz(st["d"] * wd) @ tr(-BECKEN))


def kopf_m(st):
    ky, kp, kr = st["k"]
    f = st.get("blick", 0.8)
    return (rumpf_m(st, 1.0, 1.0) @ tr(NACKEN) @ rz(-f * st["d"] + ky) @ rx(f * st["v"] - kp)
            @ ry(-f * st["s"] + kr) @ tr(-NACKEN))


def wurzel_m(st):
    """Ganze Figur: Ort, Sprung, Drehung, Umfallen, Stauchen (Volumen bleibt)."""
    if REITET:
        return reiter.wurzel_m(st)
    q = st["q"]
    return (tr((st["o"][0], st["o"][1], st["j"])) @ rz(st["y"]) @ tr((0, -0.12, 0)) @ rx(st["kipp"]) @ tr((0, 0.12, 0))
            @ Matrix.Diagonal((q ** -0.5, q ** -0.5, q, 1.0)))


def koerper_m(st):
    """Weltmatrix der Brust; im Sattel geht sie mit dem Pferd mit."""
    return wurzel_m(st) @ (reiter.pferd_m(st) if REITET else Matrix.Identity(4)) @ rumpf_m(st, 1.0, 1.0)


def fuss_m(st, side):
    """Fuss rollt ueber den Ballen (Ferse hoch, + Grad) oder die Ferse (Spitze hoch, - Grad)."""
    d, g = st["f" + side], st["t" + side]
    x = 0.245 if side == "R" else -0.245
    p = Vector((x, 0.27 if g > 0 else -0.14, 0.0))
    M = tr(p) @ rx(-g) @ tr(-p)
    if st.get("g" + side):                                 # Fuss steht noch, waehrend der Koerper sich schon dreht (Katapult)
        M = tr((x, 0, 0)) @ rz(st["g" + side]) @ tr((-x, 0, 0)) @ M
    # die Sohle (Ellipsoid um y 0.115, z 0.036) bleibt genau auf dem Boden
    a = math.radians(g)
    tief = (M @ Vector((x, 0.115, 0.036))).z - math.hypot(0.27 * math.sin(a), 0.04 * math.cos(a))
    return tr((d[0], d[1], d[2] - 0.004 - tief)) @ M


def bein_m(st, side):
    """Oberschenkel- und Schienbein-Matrix per Zwei-Knochen-IK; reicht das Bein nicht, streckt es sich."""
    sx = 1 if side == "R" else -1
    h0, k0, a0 = (Vector((sx * x, 0.0, z)) for x, z in ((0.19, HUEFT_Z), (0.218, KNIE_Z), (0.245, KNOE_Z)))
    h1 = rumpf_m(st, 0.0) @ h0
    a1 = fuss_m(st, side) @ a0
    l1, l2 = (k0 - h0).length, (a0 - k0).length
    v = a1 - h1; D = v.length; u = v / D
    st_ = max(1.0, D / (l1 + l2 - 1e-4))
    L1, L2 = l1 * st_, l2 * st_
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D)
    hh = math.sqrt(max(0.0, L1 * L1 - a * a))
    vor = rz(st["d"] * BECKEN_DREH).to_3x3() @ Vector((sx * 0.30, 1.0, 0.0))
    p = (vor - u * vor.dot(u)).normalized()
    k1 = h1 + u * a + p * hh

    def knochen(p0, p1, q0, q1):
        r0, r1 = (p1 - p0).normalized(), (q1 - q0).normalized()
        R = r0.rotation_difference(r1).to_matrix().to_4x4()
        s = (q1 - q0).length / (p1 - p0).length
        S = Matrix.Scale(s, 4, r0)
        return tr(q0) @ R @ S @ tr(-p0)
    return knochen(h0, k0, h1, k1), knochen(k0, a0, k1, a1)


def glatt(a, b, x):
    q = np.clip((x - a) / (b - a), 0.0, 1.0)
    return q * q * (3 - 2 * q)


def an(M, P):
    A = np.array(M)
    return P @ A[:3, :3].T + A[:3, 3]


# === NACHSCHWINGEN (Umhang, Helmbusch) =========================================
def feder(punkt, vl, t_ziel, om, z, zug=(0, 0, 0)):
    """Masse an einer Feder folgt punkt(t); Versatz zum starren Punkt bei t_ziel (Sekunden-Schritte 1/240)."""
    dt = 1 / 240.0
    runden = 3 if vl.loop else 1
    n = int(round((runden - 1 + t_ziel) * vl.dauer / dt))
    x = Vector(punkt(0.0)); v = Vector((0, 0, 0)); g = Vector(zug)
    for i in range(n + 1):
        ziel = Vector(punkt((i * dt / vl.dauer) % 1.0 if vl.loop else min(1.0, i * dt / vl.dauer))) + g
        v += ((ziel - x) * om * om - v * 2 * z * om) * dt
        x += v * dt
    return x - Vector(punkt(t_ziel))


def schild_achsen(st):
    """Schild-Normale und -Hochachse in Brust-Koordinaten. Die Schildtraegerin haelt ihn aufrecht, egal wie weit sie sich vorbeugt."""
    n, a = Vector(st["sh"]).normalized(), Vector((0, 0, 1))
    if EINHEIT == "shieldbearer":
        w = 0.0 if st["kipp"] else 1.0
        R = (ry(st["s"] * w) @ rx(-st["v"] * w) @ rz(st["d"])).to_3x3().inverted()
        n, a = R @ (rz(st["d"]).to_3x3() @ n), R @ a
    return n, (a - n * a.dot(n)).normalized()


# === EINSATZ 1: Werte vor dem Aufbau der Arme ==================================
def setze(g, st):
    """Zeitverlauf -> Variablen des Figur-Skripts (Brust-Koordinaten)."""
    cp = g["cp"]
    if LANG:
        st = heil_brust(g, st)
    g["STRIDE"], g["LIFT"] = {"R": 0.0, "L": 0.0}, {"R": 0.0, "L": 0.0}
    g["SPREAD"], g["DZ"] = 0.0, 0.0
    g["MOUTH_OPEN"] = bool(st["mund"])
    g["FIST_C"] = {"R": Vector(st["R"]), "L": Vector(st["L"])}
    g["POLE"] = {"R": Vector(st["pR"]), "L": Vector(st["pL"])}
    for s in ("R", "L"):                                   # Reichweite: sanft auf den Arm begrenzen
        sh = g["SH"][s]; v = g["FIST_C"][s] - sh; m = g["LU"] + g["LF"] - 0.004
        if v.length > m:
            if v.length > m + 0.03:
                print(f"HINWEIS Faust {s} {v.length:.3f} > {m:.3f} (gekuerzt)")
            g["FIST_C"][s] = sh + v * (m / v.length)
    if REITET:
        reiter.setze(g, st, cp)
        return
    if EINHEIT == "archer":
        daten.setze_bogen(g, st, cp)
        return
    if EINHEIT == "healer":
        setze_stab(g, st, cp)
        return
    if EINHEIT == "mage":
        setze_magier(g, st, cp)
        return
    if ENGEL:
        setze_engel(g, st, cp)
        return
    D, n_ = Vector(st["sw"]).normalized(), Vector(st["n"])
    if EINHEIT == "crossbowman" and not st["kipp"]:        # Zielrichtung gilt im Koerperraum: Drehen und Beugen verreissen den Schuss nicht
        R_ = (ry(st["s"]) @ rx(-st["v"]) @ rz(st["d"])).to_3x3().inverted(); D, n_ = R_ @ D, R_ @ n_
    W = n_.cross(D).normalized()
    N = D.cross(W).normalized()
    pc = st["pc"]
    g["D_SW"], g["W_SW"], g["N_SW"] = D, W, N
    g["PALM_R"] = D * pc[0] + W * pc[1] + N * pc[2]
    if EINHEIT == "axeman":
        setze_axt(g, st, cp, D)
        return
    if EINHEIT == "crossbowman":
        setze_armbrust(g, st, cp, D, N)
        return
    n, a = schild_achsen(st)
    g["N_SH"], g["G_SH"] = n, a
    g["ROT"] = {"R": cp.orient_matrix(-D, g["PALM_R"], mirror=True), "L": cp.orient_matrix(-a, -n)}
    if "WEHEN" in g:
        g["WEHEN"], g["WELLE"] = Vector(st["_wehen"]), st["_welle"]
    if EINHEIT == "spearman":
        g["GRIFF"], g["WIMPEL"] = st["gr"], st["_wimpel"]
    if EINHEIT == "shieldbearer":
        g["GRIFF"], g["WEHEN_U"] = st["gr"], Vector(st["_umhang"])


def setze_axt(g, st, cp, D):
    """Axt: rechte Faust bei `gr`, linke Faust gleitet bei `gl` am Schaft (Anteil zw: 0 frei .. 1 am Schaft)."""
    R, sh, gr, m = g["FIST_C"]["R"], g["SH"]["L"], st["gr"], g["LU"] + g["LF"] - 0.006
    frei, w = g["FIST_C"]["L"], min(1.0, max(0.0, st["zw"]))
    q = cp.orient_matrix(Vector(st["la"]), Vector(st["li"])).to_quaternion()
    if w > 0.001:                                          # naechste erreichbare Griffstelle, mindestens 0.30 unter der rechten Hand
        stellen = [(-0.58 + 0.01 * i) for i in range(200) if -0.58 + 0.01 * i <= gr - 0.30]
        weit = lambda x: (R + D * (x - gr) - sh).length
        def vorm_leib(x):                                  # Faust ausserhalb von Tunika bzw. Fellkragen
            p = R + D * (x - gr); fell = p.z > 1.13
            return p.y > 0 and (p.x / (0.76 if fell else 0.62)) ** 2 + (p.y / (0.60 if fell else 0.565)) ** 2 >= 1.0
        ok = [x for x in stellen if weit(x) <= m and vorm_leib(x)] or [x for x in stellen if weit(x) <= m]
        x = min(ok, key=lambda x: abs(x - st["gl"])) if ok else min(stellen, key=weit)
        ziel = R + D * (x - gr)
        if not ok:
            if w > 0.98:
                print(f"HINWEIS linke Hand erreicht den Schaft nicht: {weit(x):.3f} > {m:.3f}")
            v = ziel - sh; ziel = sh + v * (m / v.length)
        q2 = g["rot_links"](D, ziel).to_quaternion()
        if q.dot(q2) < 0:
            q2.negate()
        frei, q = frei.lerp(ziel, w), q.slerp(q2, w)
    g["FIST_C"]["L"] = frei
    g["ROT"] = {"R": cp.orient_matrix(-D, g["PALM_R"], mirror=True), "L": q.to_matrix()}
    g["GRIFF"], g["LINKS"] = gr, None
    g["WEHEN"], g["WEHEN_U"], g["TUCH"], g["WELLE"] = Vector(st["_wehen"]), Vector(st["_umhang"]), Vector(st["_tuch"]), st["_welle"]


def setze_armbrust(g, st, cp, D, N):
    """Armbrust: rechte Faust am Abzug; linke Faust mit Anteil zw an der Armbrust (Stelle gl, lp 0 stuetzt von unten .. 1 greift die Sehne)."""
    sh, m, w = g["SH"]["L"], g["LU"] + g["LF"] - 0.006, min(1.0, max(0.0, st["zw"]))
    frei, q = g["FIST_C"]["L"], cp.orient_matrix(Vector(st["la"]), Vector(st["li"])).to_quaternion()
    if w > 0.001:
        ziel, rot = g["stuetze"](g["FIST_C"]["R"], D, N, 0.0, st["gl"], st["lp"])
        v = ziel - sh
        if v.length > m:
            if w > 0.98 and v.length > m + 0.012:
                print(f"HINWEIS linke Hand erreicht die Armbrust nicht: {v.length:.3f} > {m:.3f}")
            ziel = sh + v * (m / v.length)
        q2 = rot.to_quaternion()
        if q.dot(q2) < 0:
            q2.negate()
        frei, q = frei.lerp(ziel, w), q.slerp(q2, w)
    g["FIST_C"]["L"] = frei
    g["ROT"] = {"R": cp.orient_matrix(-D, g["PALM_R"], mirror=True), "L": q.to_matrix()}
    g["GRIFF"], g["BOLZEN"], g["HANDBOLZEN"] = 0.0, st["pf"], st["hb"]
    # zieht: die Sehne liegt in der linken Faust, sonst gilt sp (1 in der Nuss .. 0 entspannt)
    g["SPANNUNG"] = max(0.0, min(1.0, (g["S_RUHE"] - st["gl"]) / (g["S_RUHE"] - g["S_NUSS"]))) if st["zieht"] else st["sp"]
    g["WEHEN_U"], g["WELLE"] = Vector(st["_umhang"]), st["_welle"]


def heil_brust(g, st):
    """Heilerin und Magier: Faeuste, Stab, Flasche und Buch stehen im KOERPERRAUM (der Stab bleibt am Boden, auch wenn sie atmet) -> Brust-Koordinaten."""
    K = rumpf_m(st, 1.0, 1.0).inverted(); R3 = K.to_3x3(); st = dict(st)
    st.update({k: tuple(K @ Vector(st[k])) for k in ("R", "L")}); st.update({k: tuple(R3 @ Vector(st[k])) for k in ("sw", "n", "fl", "li")})
    g["LOT"] = ((wurzel_m(st) @ rumpf_m(st, 1.0, 1.0)).to_3x3().inverted() @ Vector((0, 0, 1))).normalized()
    return st


def setze_stab(g, st, cp):
    """Heilstab rechts (Griffstelle gr), Heiltrank links am Flaschenhals (Achse fl, Handruecken li)."""
    D, n_, pc = Vector(st["sw"]).normalized(), Vector(st["n"]), st["pc"]
    W = n_.cross(D).normalized(); N = D.cross(W).normalized(); G = Vector(st["fl"]).normalized(); H = Vector(st["li"]); H = (H - G * H.dot(G)).normalized()
    g["D_SW"], g["W_SW"], g["N_SW"], g["GRIFF"], g["G_SH"], g["N_SH"] = D, W, N, st["gr"], G, H
    g["PALM_R"] = D * pc[0] + W * pc[1] + N * pc[2]
    g["ROT"] = {"R": cp.orient_matrix(-D, g["PALM_R"], mirror=True), "L": cp.orient_matrix(-G, -H)}
    g["POSE"], g["ZOPF_M"] = "frei", kopf_m(st).inverted() @ rumpf_m(st, 1.0, 1.0)
    g["WEHEN"], g["WEHEN_U"], g["WEHEN_Z"], g["WEHEN_B"], g["WELLE"] = (*(Vector(st[k]) for k in ("_wehen", "_umhang", "_zopf", "_band")), st["_welle"])


def setze_magier(g, st, cp):
    """Sternenstab rechts (Griffstelle gr), Zauberbuch schwebt links: Buchflaeche fl, Finger und Buchruecken li, Hoehe bh, Drehung bd."""
    D, n_, pc = Vector(st["sw"]).normalized(), Vector(st["n"]), st["pc"]
    N = (n_ - D * n_.dot(D)).normalized(); W = N.cross(D).normalized(); G = Vector(st["fl"]).normalized(); H = Vector(st["li"]); H = (H - G * H.dot(G)).normalized()
    g["D_SW"], g["W_SW"], g["N_SW"], g["GRIFF"], g["G_SH"], g["N_SH"] = D, W, N, st["gr"], G, H
    g["PALM_R"] = D * pc[0] + W * pc[1] + N * pc[2]; g["BUCH_HOCH"], g["BUCH_DREH"] = st["bh"], st["bd"]
    g["ROT"] = {"R": cp.orient_matrix(-D, g["PALM_R"], mirror=True), "L": cp.orient_matrix(H, G)}; g["POSE"] = "frei"
    g["WEHEN"], g["WEHEN_U"], g["WEHEN_Z"], g["WEHEN_B"], g["WEHEN_H"], g["WELLE"] = (*(Vector(st[k]) for k in ("_wehen", "_umhang", "_zopf", "_band", "_hut")), st["_welle"])


def setze_engel(g, st, cp):
    """Flammenschwert rechts; offene linke Hand (Handflaeche fl und Finger li gelten im KOERPERRAUM, sie traegt das Feuer immer waagrecht).
    Fluegel fo (grosses Paar) und fu (kleines Paar): (Winkel nach hinten, Heben, Faecher)."""
    D, n_, pc = Vector(st["sw"]).normalized(), Vector(st["n"]), st["pc"]; R_ = rumpf_m(st, 1.0, 1.0).to_3x3().inverted()
    W = n_.cross(D).normalized(); N = D.cross(W).normalized(); G = (R_ @ Vector(st["fl"])).normalized(); H = R_ @ Vector(st["li"]); H = (H - G * H.dot(G)).normalized()
    g["D_SW"], g["W_SW"], g["N_SW"], g["G_SH"], g["N_SH"] = D, W, N, G, H; g["PALM_R"] = D * pc[0] + W * pc[1] + N * pc[2]
    g["ROT"] = {"R": cp.orient_matrix(-D, g["PALM_R"], mirror=True), "L": cp.orient_matrix(H, G)}; g["POSE"], g["ZOPF_M"] = "frei", kopf_m(st).inverted() @ rumpf_m(st, 1.0, 1.0)
    g["LOT"] = ((wurzel_m(st) @ rumpf_m(st, 1.0, 1.0)).to_3x3().inverted() @ (Vector((0, 0, 1)) + Vector(st["fz"]))).normalized()
    g["FLUEGEL"], g["FLUEGEL_U"] = ({s: dict(zip(("phi", "heb", "auf"), st[k])) for s in ("R", "L")} for k in ("fo", "fu"))
    g["FEUER_G"], g["SCHWERT_G"], g["FLAMME"], g["FLAMME_ZUG"] = st["fg"], st["sg"], st["_flamme"], Vector(st["_zug"])
    g["WEHEN_U"], g["WEHEN_Z"], g["WEHEN_H"], g["WELLE"] = (*(Vector(st[k]) for k in ("_umhang", "_zopf", "_band")), st["_welle"])


# === EINSATZ 2: Geruest auf die fertige Figur anwenden =========================
BEIN = ("bein_", "stiefel_", "linie_fuss_")
WEICH = ("rumpf", "tunika", "guertel", "schnalle", "brustkreuz", "bruststern", "brustturm", "linie_brustturm", "riemen_vorn", "riemen_hinten",
         "beutel", "rock", "hals")


def als_mesh(o):
    """Kurve durch ein Netz gleichen Namens ersetzen (damit sich Punkte verformen lassen)."""
    if o.type == 'MESH':
        return o
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    name = o.name
    neu = bpy.data.objects.new(name + "_m", me)
    neu.matrix_world = o.matrix_world.copy()
    bpy.context.collection.objects.link(neu)
    bpy.data.objects.remove(o, do_unlink=True)
    neu.name = name
    return neu


def verforme(o, f):
    """Alle Punkte (Weltkoordinaten) durch f schicken; das Objekt steht danach im Ursprung."""
    o = als_mesh(o)
    me = o.data
    P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", P)
    P = f(an(o.matrix_world, P.reshape(-1, 3)))
    if o.matrix_world.determinant() < 0:
        me.flip_normals()
    me.vertices.foreach_set("co", P.ravel()); me.update()
    o.matrix_world = Matrix.Identity(4)
    return o


def aufsetzen(z, boden, weich=0.09):
    """Stoff legt sich weich auf den Boden: Was tiefer laege, staucht sich ueber `boden`, die Reihenfolge der Falten bleibt."""
    return np.where(z < boden + weich, boden + weich * np.exp(np.minimum((z - boden - weich) / weich, 0)), z)


def geheftet(rock, f):
    """Verformung fuer alles, was auf dem Rock sitzt: Jeder Punkt behaelt seine Lage zur Rockflaeche, auch in tiefen Falten (wie Blenders Surface Deform)."""
    me = als_mesh(rock).data; me.calc_loop_triangles(); n_ = len(me.vertices)
    P = np.empty(n_ * 3); me.vertices.foreach_get("co", P); P = an(rock.matrix_world, P.reshape(-1, 3)); Q = f(P)
    T = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)

    def normalen(V):
        fl = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
        for i in range(3):
            np.add.at(N, T[:, i], fl)
        return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    NP, NQ = normalen(P), normalen(Q); baum_ = BVHTree.FromPolygons([tuple(v) for v in P], [tuple(int(k) for k in t) for t in T])

    def rahmen(V, N, t, w):                                # weiche Normale am Fusspunkt und eine Kante des Dreiecks; starr, damit nichts in die Laenge gezogen wird
        eins = lambda v: v / np.maximum(np.linalg.norm(v, axis=1), 1e-12)[:, None]
        n0 = eins(np.einsum("ij,ijk->ik", w, N[t])); k = V[t[:, 1]] - V[t[:, 0]]; k = eins(k - n0 * np.einsum("ij,ij->i", k, n0)[:, None])
        return np.stack([k, np.cross(n0, k), n0], 2)

    def heften(X, luft=0.0):
        tr = [baum_.find_nearest(Vector(x)) for x in X]; t = T[[k[2] for k in tr]]; L = np.array([tuple(k[0]) for k in tr])
        A = np.stack([P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]], np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])], 2)
        uv = np.linalg.solve(A, (L - P[t[:, 0]])[:, :, None])[:, :2, 0]; w = np.stack([1 - uv.sum(1), uv[:, 0], uv[:, 1]], 1)
        k = np.einsum("ikj,ik->ij", rahmen(P, NP, t, w), X - L) + [0, 0, luft]
        Y = np.einsum("ij,ijk->ik", w, Q[t]) + np.einsum("ijk,ik->ij", rahmen(Q, NQ, t, w), k); Y[:, 2] = np.maximum(Y[:, 2], 0.030) if luft > 0 else aufsetzen(Y[:, 2], 0.010)
        return Y
    return heften


def bewege(g, st, objekte=None):
    """objekte: nur diese Teile bewegen (die beiden Maenner am Katapult entstehen nacheinander), sonst alle."""
    if REITET:
        return reiter.bewege(g, st)
    bpy.context.view_layer.update(); objekte = list(bpy.data.objects) if objekte is None else objekte
    # Rumpf unter der Kleidung: beim Fallen/Beugen darf keine nackte Haut durchblitzen
    for o in objekte:
        if o.name.startswith(("rumpf", "hals") if EINHEIT in ("knight", "spearman") else ("rumpf",)) and o.data.materials:
            for i in range(len(o.data.materials)):
                o.data.materials[i] = g["M"]["JERKIN" if EINHEIT == "archer" else "BLUE_D"]
    kopf = {o.name for o in g["head_objs"]}
    Mb, Mk = rumpf_m(st, 1.0, 1.0), kopf_m(st)
    B = {s: bein_m(st, s) for s in ("R", "L")}
    F = {s: fuss_m(st, s) for s in ("R", "L")}

    def wirbel(P, w):
        """Stufenlose Drehung entlang der Wirbelsaeule (Tabelle, dazwischen linear)."""
        K = 24
        T_ = np.array([np.array(rumpf_m(st, i / K)) for i in range(K + 1)])
        x = np.clip(w, 0, 1) * K; i = np.minimum(x.astype(int), K - 1); f = (x - i)[:, None, None]
        A = T_[i] * (1 - f) + T_[i + 1] * f
        return np.einsum("nij,nj->ni", A[:, :3, :3], P) + A[:, :3, 3]

    def f_weich(P):
        return wirbel(P, glatt(0.80, 1.26, P[:, 2]))

    def f_mantel(P):                                       # im Knien legt sich der Saum auf den Boden
        Q = f_rock(P); Q[:, 2] = np.maximum(Q[:, 2], 0.020 + 0.02 * (0.5 + 0.5 * np.sin(9 * P[:, 0] + 7 * P[:, 1])))
        return Q

    def f_rock(P, luft=0.0):
        Q = f_weich(P)
        z = P[:, 2]; unter = np.clip((KNIE_Z - z) / (KNIE_Z - KNOE_Z), 0, 1)[:, None]
        tief = np.clip((0.83 - z) / 0.38, 0, 1)
        for s, sx in (("R", 1), ("L", -1)):
            x_ax = np.interp(z, [KNOE_Z, KNIE_Z, HUEFT_Z], [0.245, 0.218, 0.19]) * sx
            A = np.stack([x_ax, np.zeros_like(z), z], 1)
            dB = an(B[s][0], A) - an(rumpf_m(st, 0.0), A)
            if LANG or ENGEL:                              # bodenlang: unter dem Knie folgt das Gewand dem Schienbein, der Saum hebt sich nur halb mit
                Ak = np.minimum(np.maximum(A, [-9, -9, KNOE_Z]), [9, 9, KNIE_Z]); dU = (an(B[s][1], Ak) - an(rumpf_m(st, 0.0), Ak)) * [0.9, 0.9, 0.5]
                dB = dB * (z > KNIE_Z)[:, None] + (dB * (1 - unter) + dU * unter) * (z <= KNIE_Z)[:, None]
            seite = glatt(-0.16, 0.16, sx * P[:, 0])
            vorn = np.where(P[:, 1] * dB[:, 1] > 0, 1.0, 0.55)
            Q = Q + dB * (0.95 * tief * seite * vorn)[:, None]
        if LANG or ENGEL:
            Q = ueber_bein(Q, luft)
            if ENGEL:                                        # Rock als Gitter (Reihen von der Taille zum Saum): keine Reihe rutscht ueber die darueber, Knicke werden geglaettet
                assert len(P) == 36 * 140, len(P)
                G, Z0 = Q.reshape(36, 140, 3), P.reshape(36, 140, 3)[:, :, 2]
                for i in range(1, 36):
                    G[i, :, 2] = np.minimum(G[i, :, 2], G[i - 1, :, 2] - 0.45 * (Z0[i - 1] - Z0[i]))
                for _ in range(6):
                    W = G.copy(); W[1:-1] = 0.25 * (G[:-2] + G[2:]) + 0.5 * G[1:-1]; W[-1] = 0.5 * G[-1] + 0.5 * (2 * G[-2] - G[-3])
                    W = 0.5 * W + 0.25 * (np.roll(W, 1, 1) + np.roll(W, -1, 1)); G[6:] = W[6:]
                Q[:, 2] = aufsetzen(Q[:, 2], 0.030); return Q
            Q[:, 2] = np.maximum(Q[:, 2], 0.030 + 0.5 * luft)
            return Q
        return ueber_bein(Q) if EINHEIT in ("spearman", "axeman", "shieldbearer", "crossbowman", "catapult") else Q      # vorn offen: das Knie waere sonst zu sehen

    def ueber_bein(Q, luft=0.0):
        """Rock waagerecht nach aussen schieben, bis er ueber Oberschenkel, Knie und Schiene liegt."""
        mitte = np.array(rumpf_m(st, 0.0) @ Vector((0, 0, 0.70)))
        d = Q - mitte; d[:, 2] = 0; d /= np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
        weg = np.zeros(len(Q))
        for s, sx in (("R", 1), ("L", -1)):
            h, k, a = (np.array(B[s][i] @ Vector((sx * x, 0, z))) for i, x, z in ((0, 0.19, HUEFT_Z), (0, 0.218, KNIE_Z), (1, 0.245, KNOE_Z)))
            for p, q, r0, r1 in ((h, k, 0.17, 0.235), (k, a, 0.265, 0.285)) if EINHEIT == "axeman" else ((h, k, 0.17, 0.25), (k, a, 0.29, 0.22)) if ENGEL else ((h, k, 0.17, 0.215), (k, a, 0.215, 0.20)):      # Axt: Fellstulpen
                for u in np.linspace(0, 1, 9):               # Kugelkette statt Kapsel
                    m, r = p + (q - p) * u, r0 + (r1 - r0) * u + luft
                    if ENGEL:                                # was ueber dem Knie liegt, haengt von dort senkrecht herab: der Saum klappt nicht um
                        m = np.stack([np.full(len(Q), m[0]), np.full(len(Q), m[1]), np.minimum(m[2], Q[:, 2])], 1)
                    t = np.einsum("ij,ij->i", m - Q, d)
                    ab = np.linalg.norm(Q + d * t[:, None] - m, axis=1)
                    raus = t + np.sqrt(np.maximum(r * r - ab * ab, 0))
                    weg = np.maximum(weg, raus * (1 - glatt(0.75 * r, 1.25 * r, ab)))
        return Q + d * np.clip(weg, 0, 0.30 + luft)[:, None]

    def f_bein(s, name):
        def f(P):
            z = P[:, 2]
            O, U, Fu = an(B[s][0], P), an(B[s][1], P), an(F[s], P)
            if name.startswith(("stiefel_fuss", "stiefel_sohle", "linie_fuss", "stiefel_kappe", "stiefel_spange")):
                return Fu
            wk = glatt(KNIE_Z - 0.11, KNIE_Z + 0.11, z)[:, None]
            if name.startswith("stiefel_") and EINHEIT != "crossbowman":      # seine Schaefte reichen ueber das Knie und beugen sich mit
                wk = wk * 0.0
            wf = (1 - glatt(0.06, 0.21, z))[:, None]
            return (O * wk + U * (1 - wk)) * (1 - wf) + Fu * wf
        return f

    def f_umhang(P):
        zo, zu = P[:, 2].max(), P[:, 2].min()
        w = 1.0 - 0.62 * np.clip((zo - P[:, 2]) / max(1e-6, zo - zu), 0, 1) ** 0.8
        Q = wirbel(P, w)
        return ueber_bein(Q, 0.13) if EINHEIT in ("axeman", "shieldbearer") else Q

    haare = {"spearman": ("bueschel_tolle", "linie_bueschel_tolle"), "axeman": ("bueschel_v", "linie_bueschel_v"), "shieldbearer": ("bueschel_dutt", "bueschel_ring_dutt"), "crossbowman": ("bueschel_tolle", "linie_bueschel_tolle"), "catapult": ("bueschel_tolle", "linie_bueschel_tolle")}.get(EINHEIT, ())
    busch = [o for o in g["head_objs"] if o.name.startswith(("busch", "linie_busch") + haare)]
    bv = np.array(st.get("_busch", (0, 0, 0)), float)
    if busch and np.linalg.norm(bv) > 1e-4:
        zs = [(o.matrix_world @ Vector(c)).z for o in busch for c in o.bound_box]
        z0, z1 = min(zs), max(zs)

        def f_busch(P):
            q = np.clip((P[:, 2] - z0) / (z1 - z0), 0, 1)[:, None]
            return P + bv * (0.25 * q + 0.75 * q ** 2)
        for o in busch:
            i = g["head_objs"].index(o); neu = verforme(o, f_busch); objekte[objekte.index(o)] = g["head_objs"][i] = neu
        kopf = {o.name for o in g["head_objs"]}

    am_rock = geheftet(bpy.data.objects["rock"], f_rock) if ENGEL else None
    for o in list(objekte):
        if o.type not in ('MESH', 'CURVE', 'SURFACE'):
            continue
        n = o.name
        if n in kopf:
            o.matrix_world = Mk @ o.matrix_world
        elif EINHEIT == "crossbowman" and n.startswith(("bein_hose", "wappen", "linie_mantel")):
            verforme(o, f_weich)
        elif EINHEIT == "crossbowman" and n.startswith("koecher"):       # haengt am Guertel, macht die Drehung der Brust nicht mit
            o.matrix_world = rumpf_m(st, 0.10) @ o.matrix_world
        elif EINHEIT == "crossbowman" and n.startswith("rock"):
            verforme(o, f_mantel)
        elif ENGEL and n.startswith(("huefte", "linie_huefte", "wappen_rock", "rock_")):      # Hueftblaetter, Rockwappen, Bahn und Unterkleid haengen am Rock
            verforme(o, lambda P, l_=-0.012 if "unterkleid" in n else 0.022 if "bahn" in n else 0.026 if "wappen" in n else 0.016: am_rock(P, l_))
        elif ENGEL and n.startswith(("wappen", "glanz_schnalle")):
            verforme(o, f_weich)
        elif n.startswith(BEIN):
            s = "R" if ("_R" in n) else "L"
            verforme(o, f_bein(s, n))
        elif n.startswith("rock") and (LANG or ENGEL):                          # Unterkleid, Gewand, Schuerze, Zweig und Sterne behalten ihren Abstand
            def f_unter(P):                                              # liegt immer gleich weit unter der Gewandflaeche
                r_ = P * [1, 1, 0]; r_ /= np.maximum(np.linalg.norm(r_, axis=1), 1e-6)[:, None]; Q = f_rock(P + r_ * 0.045)
                w_ = (Q - np.array(rumpf_m(st, 0.0) @ Vector((0, 0, 0.70)))) * [1, 1, 0]
                return Q - w_ / np.maximum(np.linalg.norm(w_, axis=1), 1e-6)[:, None] * 0.062
            verforme(o, f_unter if "unterkleid" in n else lambda P, l_=0.026 if "schuerze" in n or "bahn" in n else 0.044 if n in ("rock_mond", "rock_stern_vorn") or "zweig" in n else 0.018 if "stern" in n else 0.0: f_rock(P, l_))
        elif n.startswith("rock"):
            verforme(o, f_rock)
        elif n.startswith("umhang") and EINHEIT in ("knight", "axeman", "shieldbearer"):
            verforme(o, f_umhang)
        elif n.startswith(WEICH + ("linie_verband",)):
            verforme(o, f_weich)
        else:
            o.matrix_world = Mb @ o.matrix_world
    bpy.context.view_layer.update()


# === RAMMSTOSS ================================================================
def ramme(vl, t):
    """Schildstoss: Druckring, der ab dem Treffer um den Schild nach aussen laeuft und dabei duenner wird."""
    for a, b in vl.c.get("ramme", ()):
        if not (a <= t <= b):
            continue
        q = (t - a) / (b - a); st = vl.bei(t)
        M = wurzel_m(st) @ rumpf_m(st, 1.0, 1.0); n, u = schild_achsen(st); w = u.cross(n)
        c = Vector(st["L"]) + n * (0.150 + 0.10 + 0.16 * q)
        ri, ra = 0.80 + 0.26 * q, 0.80 + 0.26 * q + 0.24 * (1 - 0.72 * q)
        bm = bmesh.new(); la = bm.verts.layers.float.new("a"); ringe = []
        for r, x in ((ri, 0.95), ((ri + ra) / 2, 0.55), (ra, 0.12)):      # innen hell, aussen zart
            ring = []
            for k in range(72):
                f = 2 * math.pi * k / 72
                v = bm.verts.new(M @ (c + (u * math.cos(f) + w * math.sin(f)) * r)); v[la] = x * (1.0 - 0.45 * q); ring.append(v)
            ringe.append(ring)
        for r0, r1 in zip(ringe, ringe[1:]):
            for k in range(72):
                bm.faces.new((r0[k], r0[(k + 1) % 72], r1[(k + 1) % 72], r1[k]))
        return spur_objekt(bm)
    return None


# === SCHWERTSPUR ==============================================================
def spur(vl, t, lang):
    """Lichtbogen hinter der Klinge: Band der Klingenlagen der letzten ~0.1 s.
    Stoss (Speer): schlanke Flamme von der alten Blattlage bis kurz vor die Spitze, an beiden Enden spitz."""
    for a, b, stoss in [(*x, False) for x in vl.c.get("spur", ())] + [(*x, True) for x in vl.c.get("stoss", ())]:
        ende = b + 0.055 / vl.dauer
        if not (a < t <= ende):
            continue
        dauer = vl.c.get("spur_s", 0.13) / vl.dauer
        t0, t1 = max(a, t - dauer), min(t, b)
        if t1 - t0 < 1e-4:
            return None
        N = 40
        bm = bmesh.new(); la = bm.verts.layers.float.new("a"); rows = []
        for i in range(N + 1):
            q = i / N; tt = t0 + (t1 - t0) * q
            st = vl.bei(t1 if REITET else tt)                 # Lanze: die Flamme liegt gerade auf dem Schaft
            M = koerper_m(st)
            D = reiter.lanze_d(st) if REITET else Vector(st["sw"]).normalized(); F = Vector(st["R"])
            if LANG:
                M = wurzel_m(st)
            # Sichel: vorn so breit wie die halbe Klinge, hinten spitz auslaufend
            innen = 1.56 - 0.66 * min(1.0, q * 1.25) ** 0.8
            p0, p1 = M @ (F + D * innen * lang / 1.60), M @ (F + D * lang)
            if EINHEIT in ("spearman", "lancer"):
                L_ = lang - st["gr"]
                p0, p1 = M @ (F + D * (L_ - 0.75 * min(1.0, q * 1.25) ** 0.8)), M @ (F + D * (L_ - 0.04))
                if stoss:
                    W_ = Vector(st["n"]).cross(D).normalized() * ((0.32 if REITET else 0.235) * math.sin(math.pi * q ** 1.7) ** 0.75)
                    mitte = F + D * (L_ - 0.95 + 1.13 * q)
                    if REITET:
                        mitte = F + D * (L_ + 0.22 - (0.50 + 1.10 * min(1.0, (t1 - a) / (b - a))) * (1 - q))
                    p0, p1 = M @ (mitte + W_), M @ (mitte - W_)
                p0, p1 = (p + Vector((-0.11, 0, -0.07)) for p in (p0, p1))      # hinter dem Speer, von beiden Kameras aus
            if EINHEIT == "axeman":                          # Sichel so breit wie die Schneide, hinten spitz
                L_ = lang - st["gr"] + 0.06; b_ = 0.40 * min(1.0, q * 1.2) ** 0.7
                p0, p1 = M @ (F + D * (L_ - b_)), M @ (F + D * (L_ + b_))
            if ENGEL:                                        # Feuerschweif: so breit wie die brennende Klinge, laeuft hinten in Flammenzungen aus
                rows.append([]); K_ = 24; innen, aussen = 0.92 - 0.50 * min(1.0, q * 1.2) ** 0.7, 0.97 + 0.03 * q
                for k_ in range(K_ + 1):
                    c_ = k_ / K_; z_ = abs((3.0 * c_ + 0.12 * math.sin(9.0 * q) + 0.5) % 1.0 * 2 - 1)      # 0 an der Zungenspitze, 1 in der Kerbe
                    v = bm.verts.new(M @ (F + D * (lang * (innen + (aussen - innen) * c_)))); rows[-1].append(v)
                    v[la] = max(0.0, q - (0.50 * z_ ** 0.8 + 0.16 * abs(c_ - 0.62)) * (1 - 0.75 * q)) * (1.0 if t <= b else 0.6)
                continue
            if EINHEIT in ("shieldbearer", "healer"):        # Sichel so breit wie der Kolbenkopf bzw. der Ring am Heilstab
                L_ = lang - st["gr"]; b_ = 0.30 * min(1.0, q * 1.2) ** 0.7
                p0, p1 = M @ (F + D * (L_ - b_)), M @ (F + D * (L_ + b_))
            row = []
            for p in (p0, p1):
                v = bm.verts.new(p); v[la] = q * (1.0 if t <= b else 0.55); row.append(v)
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for k_ in range(len(r0) - 1):
                bm.faces.new((r0[k_], r0[k_ + 1], r1[k_ + 1], r1[k_]))
        return spur_objekt(bm)
    return None


def spur_objekt(bm):
    """Leuchtband mit harten Helligkeitsstufen (Attribut a: 0 unsichtbar .. 1 fast weiss)."""
    if True:
        me = bpy.data.meshes.new("spur"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("spur", me); bpy.context.collection.objects.link(o)
        m = bpy.data.materials.new("spur"); m.use_nodes = True
        m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
        N_, L = m.node_tree.nodes, m.node_tree.links; N_.clear()
        at = N_.new("ShaderNodeAttribute"); at.attribute_name = "a"
        rp = N_.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = 'CONSTANT'
        e = rp.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0.42, 0.68, 1.0, 0.0)
        e[1].position, e[1].color = 0.10, (0.36, 0.62, 1.0, 0.30)
        e2 = e.new(0.38); e2.color = (0.55, 0.80, 1.0, 0.50)
        e3 = e.new(0.70); e3.color = (0.92, 0.97, 1.0, 0.78)
        if EINHEIT == "healer":                            # Heilen leuchtet golden, Schaden blau
            for q_, c_ in zip(e, ((1.0, 0.62, 0.12, 0.0), (1.0, 0.56, 0.10, 0.34), (1.0, 0.76, 0.26, 0.58), (1.0, 0.95, 0.70, 0.85))):
                q_.color = c_
        if ENGEL:                                          # Feuer: orange, gelb, fast weiss an der Klinge
            for q_, c_ in zip(e, ((0.96, 0.22, 0.02, 0.0), (0.96, 0.27, 0.02, 0.80), (1.0, 0.50, 0.06, 0.90), (1.0, 0.88, 0.42, 0.95))):
                q_.color = c_
            e[1].position, e[2].position, e[3].position = 0.06, 0.34, 0.80
        L.new(at.outputs["Fac"], rp.inputs[0])
        em, tp, mx, ou = (N_.new(k) for k in ("ShaderNodeEmission", "ShaderNodeBsdfTransparent",
                                             "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
        L.new(rp.outputs["Color"], em.inputs["Color"]); L.new(rp.outputs["Alpha"], mx.inputs["Fac"])
        L.new(tp.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], ou.inputs["Surface"])
        me.materials.append(m); o.visible_shadow = False
        return o


# === HEIL-LICHT ===============================================================
def licht_ort(st, quelle):
    """Kristall am Stab, Stabfuss, Bauch der Flasche bzw. Buchseiten im Raum der Figur."""
    D, G = Vector(st["sw"]).normalized(), Vector(st["fl"]).normalized()
    if ENGEL:                                              # Klinge, ihr Aufschlag am Boden, Feuer ueber der linken Hand
        B_ = koerper_m(st); p = B_ @ (Vector(st["R"]) + D * (1.75 if quelle == "boden" else 1.30))
        return Vector((p.x, p.y, 0.012)) if quelle == "boden" else p if quelle == "klinge" else B_ @ Vector(st["L"]) + wurzel_m(st).to_3x3() @ G * 0.22 + Vector((0, 0, 0.28))
    if quelle == "boden":
        p = Vector(st["R"]) - D * (0.795 + st["gr"]); return wurzel_m(st) @ Vector((p.x, p.y, 0.012))
    p = Vector(st["R"]) + D * ((1.695 if EINHEIT == "mage" else 1.625) - st["gr"]) if quelle == "stab" else Vector(st["L"]) - G * 0.39 if quelle == "flasche" else Vector(st["L"]) + G * (0.50 + st["bh"]) + Vector(st["li"]).normalized() * 0.20
    return wurzel_m(st) @ p


# Schein innen, Mitte, aussen, Ring, Blitzstern, Funken: Heilen leuchtet golden, der Magier blau mit goldenen Sternen
SCHEIN = {"mage": ((0.78, 0.92, 1.0), (0.34, 0.66, 1.0), (0.14, 0.38, 0.98), (0.50, 0.78, 1.0), (0.96, 0.99, 1.0), (1.0, 0.84, 0.36)),
          "archangel": ((1.0, 0.93, 0.60), (1.0, 0.60, 0.12), (1.0, 0.42, 0.05), (1.0, 0.80, 0.30), (1.0, 0.94, 0.70), (1.0, 0.80, 0.24))}.get(
    EINHEIT, ((1.0, 0.93, 0.60), (1.0, 0.76, 0.26), (1.0, 0.58, 0.12), (1.0, 0.84, 0.38), (1.0, 0.98, 0.86), (1.0, 0.90, 0.48)))


def heil_licht(vl, t):
    """Lichtschein mit harten Stufen: schwillt bis zum Hoehepunkt an, dann laeuft ein Ring nach aussen und Funken steigen auf.
    Zwei Scheiben in Bildebene (x rechts, y hoch): Schein hinter der Quelle, Blitzstern davor. Rueckgabe [(Objekt, Ort, vorn)]."""
    aus = []
    for quelle, a, h, b, gr in vl.c.get("licht", ()):
        if not (a < t < b):
            continue
        auf = min(1.0, (t - a) / (h - a)); ab = max(0.0, (t - h) / (b - h)); k = auf * auf * (3 - 2 * auf) * (1 - ab) ** 0.8
        ort = licht_ort(vl.bei(h if quelle == "boden" else t), quelle); n = 48
        for vorn in ("boden",) if quelle == "boden" else (False, True):
            bm = bmesh.new(); la = bm.verts.layers.float_color.new("f")

            def flaeche(pts, farbe):
                vs = [bm.verts.new((x, y, 0)) for x, y in pts]
                for v in vs:
                    v[la] = farbe
                bm.faces.new(vs)

            def ring(r0, r1, farbe):
                for i in range(n):
                    w0, w1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
                    flaeche([(r * math.cos(w), r * math.sin(w)) for r, w in ((r0, w0), (r1, w0), (r1, w1), (r0, w1))], farbe)

            def stern(x, y, lang, kurz, farbe, zacken=4, dreh=0.0):
                flaeche([(x + (lang if i % 2 == 0 else kurz) * math.sin(dreh + math.pi * i / zacken), y + (lang if i % 2 == 0 else kurz) * math.cos(dreh + math.pi * i / zacken)) for i in range(2 * zacken)], farbe)
            if vorn == "boden":                            # Stoss auf den Boden: Ringe laufen flach nach aussen, goldene Sterne darauf
                for v_, a_ in ((0.0, 0.85), (0.22, 0.60)):
                    e_ = (t - h) / (b - h) - v_
                    if 0 <= e_ < 1:
                        r = gr * (0.24 + 0.76 * (1 - (1 - e_) ** 2.2)); br = gr * 0.20 * (1 - e_) ** 0.8; ring(r - br, r, (*SCHEIN[1], a_ * (1 - e_) ** 0.6)); ring(r, r + br * 0.35, (*SCHEIN[4], a_ * (1 - e_) ** 0.6))
                e_ = max(0.0, (t - h) / (b - h))
                for j in range(6) if t >= h else ():
                    w = math.pi * j / 3 + 0.3 + 0.5 * e_; r = gr * (0.30 + 0.52 * (1 - (1 - e_) ** 2)); g_ = gr * 0.17 * math.sin(math.pi * min(1.0, 0.30 + 0.70 * e_))
                    if g_ > 0.022:
                        stern(r * math.cos(w), r * math.sin(w), g_, g_ * 0.36, (*SCHEIN[5], 1.0), dreh=w)
            elif not vorn:
                if k > 0.04:
                    ring(0.001, gr * 0.56 * k, (*SCHEIN[0], 0.74)); ring(gr * 0.56 * k, gr * 0.80 * k, (*SCHEIN[1], 0.52)); ring(gr * 0.80 * k, gr * k, (*SCHEIN[2], 0.28))
                if 0 < ab < 0.85:                          # Ring laeuft nach aussen und wird duenner
                    r = gr * (0.62 + 0.72 * ab ** 0.6); ring(r, r + gr * 0.17 * (1 - ab), (*SCHEIN[3], 0.80 * (1 - 0.7 * ab)))
            else:
                if auf > 0.55 and ab < 0.42:
                    s_ = gr * 0.74 * min(1.0, (auf - 0.55) / 0.45) * (1 - ab / 0.42) ** 0.6
                    stern(0, 0, s_, s_ * 0.20, (*SCHEIN[4], 1.0)); stern(0, 0, s_ * 0.52, s_ * 0.16, (*SCHEIN[4], 1.0), dreh=math.pi / 4)
                if ab > 0.05:                              # Funken steigen auf
                    for j in range(6):
                        w = 2.4 * j + 0.5; r = gr * (0.52 + 0.55 * ab ** 0.7) * (0.8 + 0.2 * math.sin(3.1 * j)); g_ = gr * 0.165 * math.sin(math.pi * min(1.0, 0.25 + 0.75 * ab)) * (1.0 - 0.25 * (j % 3))
                        if g_ > 0.022:
                            stern(r * math.cos(w), r * math.sin(w) + 0.30 * gr * ab, g_, g_ * 0.30, (*SCHEIN[5], 1.0))
            if not bm.faces:
                bm.free(); continue
            me = bpy.data.meshes.new("licht"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("licht", me); bpy.context.collection.objects.link(o)
            m = bpy.data.materials.new("licht"); m.use_nodes = True; m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
            N_, L = m.node_tree.nodes, m.node_tree.links; N_.clear()
            at, em, tp, mx, ou = (N_.new(x) for x in ("ShaderNodeAttribute", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial")); at.attribute_name = "f"
            L.new(at.outputs["Color"], em.inputs["Color"]); L.new(at.outputs["Alpha"], mx.inputs["Fac"]); L.new(tp.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], ou.inputs["Surface"])
            me.materials.append(m); o.visible_shadow = False; aus.append((o, ort, vorn))
    return aus


# Grad zwischen Augenachse und Kamera, nur in der Rueckansicht. Der Ritter dreht ihr im Wirbelhieb das Gesicht zu: dort zaehlt das ferne Auge.
AUGE_KANTE = {"knight": 78.0}.get(EINHEIT, 62.0)


def auge_am_rand(st, haupt, cam_az):
    """Ein Auge, das die Kamera nur noch von der Kante sieht, stuende als weisser Fleck ueber den Gesichtsrand hinaus: ausblenden."""
    kopf = (reiter.pferd_m(st) if REITET else Matrix.Identity(4)) @ kopf_m(st); dreh = haupt.matrix_world.to_3x3() @ kopf.to_3x3(); zurueck = kopf.inverted()
    a, e = math.radians(cam_az), math.radians(30); kam = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    for o in bpy.data.objects:
        n_ = o.name.removeprefix("OL_")                    # samt Umrisshuelle, sonst bleibt ein grauer Rand
        if n_.startswith(("sklera", "iris", "wimper", "glanz", "Braue")) and not n_.startswith(("glanz_brille", "glanz_stein", "glanz_flasche", "glanz_schnalle")):
            if "seite" not in o:
                m = haupt.matrix_world.inverted() @ o.matrix_world
                c = zurueck @ (m @ (sum((Vector(k) for k in o.bound_box), Vector()) / 8)); o["seite"] = 1 if c.x > 0 else -1
            n = dreh @ Vector((o["seite"] * math.sin(math.radians(20)), math.cos(math.radians(20)), 0))
            o.hide_render = cam_az in (135, 225) and math.degrees(n.angle(kam)) > AUGE_KANTE


def hinter_kopf(o, roh, cam_az):
    """Augen und Brauen bleiben frei (ART_STYLE): wo das Leuchtband im Bild den Kopf kreuzt, rueckt es entlang
    der Blickrichtung hinter ihn. Bei der Parallelkamera bleibt sein Verlauf im Bild dabei gleich."""
    a, e = math.radians(cam_az), math.radians(60)
    V = Vector((math.sin(e) * math.sin(a), math.sin(e) * math.cos(a), math.cos(e)))
    k = bpy.data.objects["kopf"]; H = k.matrix_world @ (sum((Vector(p) for p in k.bound_box), Vector()) / 8)
    W, Wi = o.matrix_world, o.matrix_world.inverted()
    for v, p in zip(o.data.vertices, roh):
        q = W @ p; z = q - H; tief = z.dot(V); f = min(1.0, max(0.0, (1.05 - (z - V * tief).length) / 0.30))
        v.co = Wi @ (q - V * (max(0.0, tief + 1.1) * f * f * (3 - 2 * f)))
    o.data.update()


# === PRUEFUNG =================================================================
def baum(pre, ohne=()):
    dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE', 'SURFACE') and o.name.startswith(pre) and not o.name.startswith(ohne or ("\0",)):
            ev = o.evaluated_get(dg); me = ev.to_mesh(); b = len(vs)
            vs += [o.matrix_world @ v.co for v in me.vertices]; ps += [[b + i for i in p.vertices] for p in me.polygons]
            ev.to_mesh_clear()
    return (BVHTree.FromPolygons(vs, ps), vs) if ps else (None, vs)


KOPF_T = ("kopf", "hut", "haar", "bart", "bueschel", "schnauzer", "kapuze", "nase") + (("zopf",) if EINHEIT == "axeman" else ())
LEIB_T = ("rumpf", "tunika", "rock", "guertel", "bein", "stiefel", "beutel")


def pruefe(clip, i, st):
    """Durchdringungen + Bodenkontakt im bewegten Zustand. Rueckgabe: Liste der Befunde."""
    f = []
    if REITET:
        paare = reiter.paare(st)
    elif EINHEIT == "archer":
        paare = ((("bogen_",), KOPF_T + LEIB_T + ("arm_R", "armschiene_R", "koecher")),
                 (("pfeil_schuss",), KOPF_T + LEIB_T), (("handR_", "armschiene_R"), KOPF_T + LEIB_T),
                 (("koecher", "pfeil_schaft"), KOPF_T))
    elif EINHEIT == "spearman":
        klinge, schaft = ("speer_klinge", "speer_fluegel", "speer_tuelle"), ("speer_schaft",)
        brett = ("schild_brett", "schild_front", "schild_rand")
        paare = ((klinge, KOPF_T), (klinge, LEIB_T), (klinge, ("platte_L", "platte_R", "arm_L", "armschiene_L", "handL_") + brett),
                 (schaft, KOPF_T), (schaft, LEIB_T), (schaft, ("platte_R", "platte_L", "armschiene_R", "arm_L", "handL_") + brett),
                 (("speer_schuh",), LEIB_T + ("armschiene_R",)), (brett, KOPF_T), (brett, LEIB_T), (brett, ("arm_R", "armschiene_R", "handR_")),
                 (("handR_", "armschiene_R"), KOPF_T + LEIB_T))
    elif EINHEIT == "axeman":
        klinge, schaft = ("axt_blatt", "axt_tuelle", "axt_dorn"), ("axt_schaft", "axt_knauf", "axt_wicklung")
        paare = ((klinge, KOPF_T), (klinge, LEIB_T + ("umhang", "fell")), (klinge, ("platte_L", "arm_L", "armschiene_L", "handL_")),
                 (schaft, KOPF_T), (schaft, LEIB_T + ("umhang", "fell")), (schaft, ("platte_L", "armschiene_R", "armschiene_L") + (() if st["zw"] > 0.5 else ("arm_L",))),
                 (("handR_", "armschiene_R"), KOPF_T + LEIB_T + ("umhang", "fell")), (("handL_",), KOPF_T + LEIB_T + ("umhang", "fell")), (("armschiene_L",), KOPF_T + (() if st["zw"] > 0.4 else LEIB_T + ("umhang",))),      # beidhaendig liegt der Unterarm am Bauch an
                 (("handL_",), ("handR_", "armschiene_R")), (("zopf",), LEIB_T + ("umhang",)), (("umhang",), ("rock", "bein", "stiefel", "handR_", "arm_R")))
    elif EINHEIT == "shieldbearer":
        klinge, schaft = ("kolben_kopf", "kolben_blatt", "kolben_dorn"), ("kolben_schaft", "kolben_knauf")
        brett = ("schild_brett", "schild_front", "schild_rand")
        paare = ((klinge, KOPF_T), (klinge, LEIB_T + ("umhang",)), (klinge, ("platte_L", "platte_R", "arm_L", "armschiene_L", "handL_") + brett),
                 (schaft, KOPF_T), (schaft, LEIB_T + ("umhang",)), (schaft, ("platte_L", "platte_R", "armschiene_R", "arm_L", "armschiene_L", "handL_") + brett),
                 (brett, KOPF_T), (brett, LEIB_T + ("umhang", "platte_L", "platte_R")), (brett, ("arm_R", "armschiene_R", "handR_")),
                 (("handR_", "armschiene_R"), KOPF_T + LEIB_T + ("umhang",)), (("handL_", "armschiene_L"), KOPF_T + LEIB_T + ("umhang",)),
                 (("bueschel_straehne", "bueschel_ring"), ("platte_L", "platte_R", "umhang")), (("umhang",), ("rock", "bein", "stiefel", "arm_R", "arm_L")))
    elif EINHEIT == "healer":
        ring_, schaft = ("stab_ring", "stab_blatt", "stab_hals", "stab_kristall"), ("stab_schaft", "stab_fuss", "stab_wicklung")
        kappen = ("platte_L", "platte_R"); flasche = ("flasche_",)
        paare = ((ring_, KOPF_T + ("zopf",)), (ring_, LEIB_T + kappen), (schaft, KOPF_T + ("zopf",)), (schaft, LEIB_T + kappen), (schaft, ("armschiene_L", "handL_")),
                 (flasche, KOPF_T + ("zopf",)), (flasche, LEIB_T + ("platte_L", "armschiene_L")), (flasche, ("handR_", "armschiene_R", "stab_")),
                 (("handR_",), KOPF_T + LEIB_T), (("handL_",), KOPF_T + LEIB_T + ("zopf",)), (("armschiene_L",), KOPF_T + ("zopf",)), (("armschiene_R",), KOPF_T),
                 (("zopf",), LEIB_T + ("platte_L", "kragen")), (("hut_schleier",), kappen + ("tunika", "kragen")), (("rock",), ("bein", "stiefel_schaft")))
    elif EINHEIT == "mage":
        ring_, schaft = ("stab_mond", "stab_blatt", "stab_hals", "stab_kristall"), ("stab_schaft", "stab_fuss", "stab_wicklung")
        kappen, buch = ("platte_L", "platte_R"), ("buch_deckel", "buch_seiten", "buch_goldrand", "buch_ruecken")
        paare = ((ring_, KOPF_T), (ring_, LEIB_T + kappen), (schaft, KOPF_T), (schaft, LEIB_T + kappen), (schaft, ("armschiene_L", "handL_") + buch), (ring_, buch),
                 (buch, KOPF_T), (buch, LEIB_T + kappen + ("kragen",)), (buch, ("armschiene_L", "handL_", "armschiene_R", "handR_")),
                 (("handR_",), KOPF_T + LEIB_T), (("handL_",), KOPF_T + LEIB_T), (("armschiene_L",), KOPF_T), (("armschiene_R",), KOPF_T),
                 (("bart_lang",), LEIB_T + kappen + ("kragen_koller",)), (("hut_krempe", "hut_kegel", "hut_zipfel"), kappen + ("kragen",)), (("rock",), ("bein", "stiefel_schaft")))
    elif ENGEL:
        klinge, gross, klein = ("schwert_klinge", "schwert_parier", "schwert_feder"), ("fluegel_R_o", "fluegel_L_o"), ("fluegel_R_u", "fluegel_L_u")
        paare = ((klinge, KOPF_T + ("locke_", "schein_")), (klinge, LEIB_T + ("huefte",)), (klinge, ("platte_L", "platte_R", "arm_L", "armschiene_L", "handL_") + gross + klein),
                 (("schwert_knauf",), LEIB_T + ("huefte",)), (("handR_", "armschiene_R"), KOPF_T + LEIB_T + ("huefte", "locke_")), (("handL_", "armschiene_L"), KOPF_T + LEIB_T + ("huefte", "locke_")),
                 (("kugel_",), KOPF_T + ("locke_", "schein_", "platte_L")), (("locke_",), ("platte_L", "platte_R", "tunika", "rumpf", "wappen_feder")), (gross, KOPF_T + ("schein_", "platte_", "arm_", "armschiene")),
                 (klein, ("rock", "huefte", "platte_", "arm_", "armschiene", "hand")), (("schein_",), ("platte_",)), (("rock",), ("bein", "stiefel_schaft", "stiefel_stulpe", "stiefel_knie")))
    elif EINHEIT == "crossbowman":
        bogen, schaft = ("armbrust_bogen", "armbrust_sehne", "armbrust_buegel"), ("armbrust_schaft", "armbrust_kappe")
        an_ = st["zw"] > 0.4                               # linke Hand an der Armbrust: dort darf sie anliegen
        paare = ((bogen, KOPF_T), (bogen, LEIB_T), (bogen, ("platte_R", "arm_R", "armschiene_R", "arm_L", "aermel") + (() if st["zieht"] else ("armschiene_L", "handL_"))),
                 (schaft, KOPF_T), (schaft, LEIB_T), (schaft, ("platte_R", "armschiene_R", "aermel") + (() if an_ else ("arm_L", "armschiene_L", "handL_"))),
                 (("armbrust_bolzen",), KOPF_T + LEIB_T + ("arm_L", "armschiene_L")), (("handbolzen",), KOPF_T + LEIB_T + ("arm_R", "armschiene_R", "platte_R")),
                 (("handR_", "armschiene_R"), KOPF_T + LEIB_T), (("handL_", "armschiene_L"), KOPF_T + LEIB_T),
                 (("koecher_rand", "koecher_bolzen", "koecher_feder"), ("arm_L", "armschiene_L", "tunika", "bein", "stiefel")))
    else:
        klinge = ("schwert_klinge", "schwert_parier")
        brett = ("schild_brett", "schild_front", "schild_rand")
        paare = ((klinge, KOPF_T), (klinge, LEIB_T), (klinge, ("umhang", "platte_L")), (klinge, ("arm_L", "armschiene_L", "handL_") + brett),
                 (brett, KOPF_T), (brett, LEIB_T), (brett, ("arm_R", "armschiene_R", "handR_")), (("handR_", "armschiene_R"), KOPF_T + LEIB_T),
                 (("schwert_knauf",), ("armschiene_R", "arm_R")))
    B = {}
    for a, b in paare:
        for k in (a, b):
            if k not in B:
                B[k] = baum(k, ("pfeil_schuss",) if "pfeil_schaft" in k else ())
        if B[a][0] is None or B[b][0] is None:
            continue
        n = len(B[a][0].overlap(B[b][0]))
        if n:
            wer = []
            for x in b:                                    # welches Teil genau
                bx = baum((x,))[0]
                m = len(B[a][0].overlap(bx)) if bx else 0
                if m:
                    wer.append(f"{x}:{m}")
            f.append(f"{a[0]}~" + ",".join(wer))
    if REITET and st["kipp"] == 0:
        f += reiter.boden(st, wurzel_m(st))
    elif st["kipp"] == 0:
        W = wurzel_m(st)
        zs = {s: min((W @ p).z for p in baum((f"stiefel_sohle_{s}",))[1]) for s in ("R", "L")}
        if min(zs.values()) < -0.02:
            f.append(f"Fuss im Boden {min(zs.values()):+.3f}")
        if st["j"] < 0.01 and min(zs.values()) > 0.02:
            f.append(f"schwebt {min(zs.values()):+.3f}")
        if EINHEIT == "axeman":
            za = min((W @ p).z for p in baum(("axt_blatt", "axt_dorn", "axt_knauf"))[1])
            if za < -0.03:
                f.append(f"Axt im Boden {za:+.3f}")
        if LANG:
            for nm, teile in (("Stab", ("stab_",)), ("Buch", ("buch_",)) if EINHEIT == "mage" else ("Flasche", ("flasche_",))):
                za = min((W @ p).z for p in baum(teile)[1])
                if za < -0.03:
                    f.append(f"{nm} im Boden {za:+.3f}")
        if ENGEL:
            for nm, teile in (("Schwert", ("schwert_klinge", "schwert_feder", "schwert_knauf")), ("Fluegel", ("fluegel_",)), ("Hand", ("handL_", "handR_"))):
                za = min((W @ p).z for p in baum(teile)[1])
                if za < -0.03:
                    f.append(f"{nm} im Boden {za:+.3f}")
        if EINHEIT == "crossbowman":
            za = min((W @ p).z for p in baum(("armbrust",))[1])
            if za < -0.03:
                f.append(f"Armbrust im Boden {za:+.3f}")
        if EINHEIT == "shieldbearer":
            for nm, teile in (("Kolben", ("kolben_kopf", "kolben_blatt", "kolben_dorn", "kolben_knauf")), ("Schild", ("schild_rand",))):
                za = min((W @ p).z for p in baum(teile)[1])
                if za < -0.03:
                    f.append(f"{nm} im Boden {za:+.3f}")
    print(f"PRUEFUNG {EINHEIT} {clip} {i:02d}: " + ("OK" if not f else " | ".join(f)))
    return f


# === ABLAUF ===================================================================
reiter.verbinde(globals())
QUELLE = open(SKRIPT_PFAD, encoding="utf-8").read()
if EINHEIT == "catapult":                                  # zwei Maenner und eine Maschine: eigener Ablauf
    BAU, LICHT = QUELLE[:QUELLE.index("# === MESSUNG + ASSERTS")], QUELLE[QUELLE.index("# === KAMERA / LICHT / RENDER"):QUELLE.index("def achsen(")]
    katapult.verbinde(globals()); alle = {}
    for clip_, i__ in AUFTRAG:
        r = katapult.bild(clip_, i__)
        if r:
            alle[f"{clip_}_{i__:02d}"] = r
    print("BEFUNDE", json.dumps(alle)); print("FERTIG"); sys.stdout.flush(); os._exit(0)
M_MESS, M_KAM, M_EXP, M_ARM = "# === MESSUNG + ASSERTS", "# === KAMERA / LICHT / RENDER", "# === BILDFOLGEN-EXPORT", "def line_pt(side, t):"
for m_ in (M_MESS, M_KAM, M_EXP, M_ARM):
    assert QUELLE.count(m_) == 1, f"Marke fehlt in {SKRIPT}: {m_}"
i_, j_, k_ = (QUELLE.index(m) for m in (M_MESS, M_KAM, M_EXP))
BAU, LICHT = QUELLE[:i_].replace(M_ARM, "_EINSATZ(globals())\n\n\n" + M_ARM), QUELLE[j_:k_]
LICHT = LICHT.replace("d = 24.0", "d = 24.0", 1)


def bild(clip, i):
    t_a = time.time()
    vl = Verlauf(clip)
    t = i / vl.n if vl.loop else i / (vl.n - 1)
    st = vl.bei(t)
    if EINHEIT == "knight":
        def saum(tt):
            s = vl.bei(tt); return wurzel_m(s) @ rumpf_m(s, 0.38) @ Vector((0, -0.55, 0.35))

        def spitze(tt):
            s = vl.bei(tt); return wurzel_m(s) @ kopf_m(s) @ Vector((0, -0.05, 2.95))
        R0 = (wurzel_m(st) @ rumpf_m(st, 0.38)).to_3x3().inverted()
        w = R0 @ feder(saum, vl, t, 11.0, 0.42) + Vector(st["wind"])
        w = Vector((max(-0.30, min(0.30, w.x)), max(-0.42, min(0.05, w.y)), max(-0.05, min(0.35, w.z + 0.35 * abs(w.y)))))
        st["_wehen"], st["_welle"] = tuple(w), 2 * math.pi * t * vl.c.get("wellen", 1)
        b = (wurzel_m(st) @ kopf_m(st)).to_3x3().inverted() @ feder(spitze, vl, t, 17.0, 0.35)
        if b.length > 0.26:
            b = b * (0.26 / b.length)
        st["_busch"] = tuple(b)
    if EINHEIT == "spearman":
        def bandende(tt):
            s = vl.bei(tt); return wurzel_m(s) @ kopf_m(s) @ Vector((0.05, -0.75, 1.75))

        def fahne(tt):
            s = vl.bei(tt); return wurzel_m(s) @ rumpf_m(s, 1.0, 1.0) @ (Vector(s["R"]) + Vector(s["sw"]).normalized() * (1.4 - s["gr"]))

        def tolle(tt):
            s = vl.bei(tt); return wurzel_m(s) @ kopf_m(s) @ Vector((0.10, 0.10, 2.85))
        Rk = (wurzel_m(st) @ kopf_m(st)).to_3x3().inverted(); Rb = (wurzel_m(st) @ rumpf_m(st, 1.0, 1.0)).to_3x3().inverted()
        w = Rk @ feder(bandende, vl, t, 11.0, 0.40) + Vector(st["wind"])
        st["_wehen"] = (max(-0.34, min(0.34, w.x)), max(-0.46, min(0.02, w.y)), max(-0.25, min(0.46, w.z)))
        st["_welle"] = 2 * math.pi * t * vl.c.get("wellen", 1)
        st["_wimpel"] = tuple(Vector(st["wi"]) + (Rb @ feder(fahne, vl, t, 12.0, 0.45)) * 1.1)
        b = Rk @ feder(tolle, vl, t, 19.0, 0.35)
        st["_busch"] = tuple(b * min(1.0, 0.13 / max(b.length, 1e-6)))
    if EINHEIT == "axeman":
        def haarende(tt):
            s = vl.bei(tt); return wurzel_m(s) @ kopf_m(s) @ Vector((0.05, -0.70, 1.55))

        def tuchende(tt):
            s = vl.bei(tt); return wurzel_m(s) @ rumpf_m(s, 1.0, 1.0) @ (Vector(s["R"]) + Vector(s["sw"]).normalized() * (0.885 - s["gr"]))

        def saum(tt):
            s = vl.bei(tt); return wurzel_m(s) @ rumpf_m(s, 0.45) @ Vector((0, -0.62, 0.52))

        def maehne(tt):
            s = vl.bei(tt); return wurzel_m(s) @ kopf_m(s) @ Vector((0.10, 0.10, 2.75))
        inv = lambda M: (wurzel_m(st) @ M).to_3x3().inverted()
        wind = Vector(st["wind"]); grenze = lambda v, a, b: tuple(max(p, min(q, x)) for x, p, q in zip(v, a, b))
        z = inv(kopf_m(st)) @ feder(haarende, vl, t, 10.0, 0.38) * 1.15 + wind * 1.2
        st["_wehen"] = grenze(z, (-0.40, -0.40, -0.10), (0.40, 0.03, 0.62))
        if st["kipp"] > 0:                                 # im Fallen legt sich der Zopf neben den Kopf statt in den Boden
            f = min(1.0, st["kipp"] / 80); st["_wehen"] = tuple(a * (1 - f) + b * f for a, b in zip(st["_wehen"], (0.50, 0.52, 0.80)))
        u = inv(rumpf_m(st, 0.45)) @ feder(saum, vl, t, 11.0, 0.42) + wind
        st["_umhang"] = grenze(Vector((u.x, u.y, u.z + 0.35 * abs(u.y))), (-0.26, -0.40, -0.05), (0.26, 0.02, 0.34))
        k = inv(rumpf_m(st, 1.0, 1.0)) @ feder(tuchende, vl, t, 12.0, 0.45)
        st["_tuch"] = tuple(k * min(1.0, 0.45 / max(k.length, 1e-6)))
        st["_welle"] = 2 * math.pi * t * vl.c.get("wellen", 1)
        b = inv(kopf_m(st)) @ feder(maehne, vl, t, 19.0, 0.35)
        st["_busch"] = tuple(b * min(1.0, 0.09 / max(b.length, 1e-6)))
    if EINHEIT == "crossbowman":
        def saum(tt):
            s = vl.bei(tt); return wurzel_m(s) @ rumpf_m(s, 0.10) @ Vector((0, -0.50, 0.32))

        def tolle(tt):
            s = vl.bei(tt); return wurzel_m(s) @ kopf_m(s) @ Vector((0.10, 0.10, 2.70))
        inv = lambda M: (wurzel_m(st) @ M).to_3x3().inverted()
        u = inv(rumpf_m(st, 0.10)) @ feder(saum, vl, t, 11.0, 0.42) + Vector(st["wind"])
        st["_umhang"] = tuple(max(p, min(q_, x)) for x, p, q_ in zip((u.x, u.y, u.z + 0.30 * abs(u.y)), (-0.18, -0.26, -0.02), (0.18, 0.10, 0.20)))
        st["_welle"] = 2 * math.pi * t * vl.c.get("wellen", 1)
        b = inv(kopf_m(st)) @ feder(tolle, vl, t, 19.0, 0.35)
        st["_busch"] = tuple(b * min(1.0, 0.10 / max(b.length, 1e-6)))
    if EINHEIT == "shieldbearer":
        def straehnen(tt):
            s = vl.bei(tt); return wurzel_m(s) @ kopf_m(s) @ Vector((0.05, -0.60, 1.45))

        def saum(tt):
            s = vl.bei(tt); return wurzel_m(s) @ rumpf_m(s, 0.45) @ Vector((0, -0.62, 0.45))

        def dutt(tt):
            s = vl.bei(tt); return wurzel_m(s) @ kopf_m(s) @ Vector((0.0, -0.10, 2.80))
        inv = lambda M: (wurzel_m(st) @ M).to_3x3().inverted()
        wind = Vector(st["wind"]); grenze = lambda v, a, b: tuple(max(p, min(q, x)) for x, p, q in zip(v, a, b))
        z = inv(kopf_m(st)) @ feder(straehnen, vl, t, 12.0, 0.40) * 0.8 + wind * 0.7
        f_ = st.get("blick", 0.8)                          # Mindesthub der Straehnen: Kopf dreht gegen die Brust, Kopf hebt sich, Arme heben die Schulterplatten
        hebt = min(1.0, max(0.0, st["v"] * f_ - st["k"][1]) / 24)
        hub = (0.16 * min(1.0, abs(st["d"] * f_ - st["k"][0]) / 20) + 0.12 * hebt
               + 0.12 * min(1.0, max(0.0, st["L"][2] - 0.98, st["R"][2] - 1.45) / 0.16))
        z += Vector((0, -0.12 * hebt, hub))
        st["_wehen"] = grenze(z, (-0.16, -0.38, hub - 0.03), (0.16, 0.02 - 0.28 * hebt, max(0.32, hub + 0.04)))
        if st["kipp"] > 0:                                 # im Fallen legen sich die Straehnen nach oben um den Kopf
            f = min(1.0, st["kipp"] / 80); st["_wehen"] = tuple(a * (1 - f) + b * f for a, b in zip(st["_wehen"], (0.0, 0.10, 0.22)))
        u = inv(rumpf_m(st, 0.45)) @ feder(saum, vl, t, 10.0, 0.42) + wind
        st["_umhang"] = grenze(Vector((u.x, u.y, u.z + 0.35 * abs(u.y))), (-0.26, -0.42, -0.05), (0.26, 0.02, 0.34))
        st["_welle"] = 2 * math.pi * t * vl.c.get("wellen", 1)
        b = inv(kopf_m(st)) @ feder(dutt, vl, t, 20.0, 0.35)
        st["_busch"] = tuple(b * min(1.0, 0.07 / max(b.length, 1e-6)))
    if EINHEIT == "healer":
        schleier = lambda tt: (lambda s: wurzel_m(s) @ rumpf_m(s, 1.0, 1.0) @ Vector((0, -0.62, 1.15)))(vl.bei(tt))
        zopf = lambda tt: (lambda s: wurzel_m(s) @ rumpf_m(s, 1.0, 1.0) @ Vector((-0.33, 0.56, 0.95)))(vl.bei(tt))
        saum = lambda tt: (lambda s: wurzel_m(s) @ rumpf_m(s, 0.0) @ Vector((0, 0, 0.15)))(vl.bei(tt))
        band = lambda tt: (lambda s: wurzel_m(s) @ (Vector(s["R"]) + Vector(s["sw"]).normalized() * (1.24 - s["gr"])))(vl.bei(tt))
        inv = lambda M: (wurzel_m(st) @ M).to_3x3().inverted()
        wind = Vector(st["wind"]); grenze = lambda v, a, b: tuple(max(p, min(q, x)) for x, p, q in zip(v, a, b))
        z = inv(kopf_m(st)) @ feder(schleier, vl, t, 10.0, 0.42) + wind
        st["_wehen"] = grenze(Vector((z.x, z.y, z.z + 0.40 * abs(z.y))), (-0.24, -0.46, -0.03), (0.24, 0.015, 0.40))
        z = inv(kopf_m(st)) @ feder(zopf, vl, t, 13.0, 0.36)
        st["_zopf"] = grenze(z, (-0.26, 0.0, -0.08), (0.10, 0.26, 0.26))
        z = inv(rumpf_m(st, 0.0)) @ feder(saum, vl, t, 10.0, 0.40) * 1.2 + wind * 0.7
        st["_umhang"] = grenze(z, (-0.17, -0.20, -0.02), (0.17, 0.14, 0.10))
        z = inv(rumpf_m(st, 1.0, 1.0)) @ feder(band, vl, t, 12.0, 0.36); st["_band"] = tuple(z * min(1.0, 0.55 / max(z.length, 1e-6)))
        st["_welle"] = 2 * math.pi * t * vl.c.get("wellen", 1)
    if EINHEIT == "mage":
        umhang = lambda tt: (lambda s: wurzel_m(s) @ rumpf_m(s, 1.0, 1.0) @ Vector((0, -0.52, 0.97)))(vl.bei(tt))
        bart = lambda tt: (lambda s: wurzel_m(s) @ kopf_m(s) @ Vector((0, 0.52, 1.20)))(vl.bei(tt))
        saum = lambda tt: (lambda s: wurzel_m(s) @ rumpf_m(s, 0.0) @ Vector((0, 0, 0.15)))(vl.bei(tt))
        band = lambda tt: (lambda s: wurzel_m(s) @ (Vector(s["R"]) + Vector(s["sw"]).normalized() * (1.22 - s["gr"])))(vl.bei(tt))
        hut = lambda tt: (lambda s: wurzel_m(s) @ kopf_m(s) @ Vector((-0.30, -0.49, 2.85)))(vl.bei(tt))
        inv = lambda M: (wurzel_m(st) @ M).to_3x3().inverted()
        wind = Vector(st["wind"]); grenze = lambda v, a, b: tuple(max(p, min(q, x)) for x, p, q in zip(v, a, b))
        z = inv(rumpf_m(st, 1.0, 1.0)) @ feder(umhang, vl, t, 11.0, 0.40) + wind
        st["_wehen"] = grenze(Vector((z.x, z.y, z.z + 0.40 * abs(z.y))), (-0.16, -0.30, -0.02), (0.16, 0.0, 0.24))
        z = inv(kopf_m(st)) @ feder(bart, vl, t, 13.0, 0.36) + Vector((0, 0.5 * st["ba"], 0.25 * st["ba"]))
        st["_zopf"] = grenze(z, (-0.18, 0.5 * st["ba"], -0.06), (0.18, 0.5 * st["ba"] + 0.20, 0.22))
        z = inv(rumpf_m(st, 0.0)) @ feder(saum, vl, t, 10.0, 0.40) * 1.2 + wind * 0.7
        st["_umhang"] = grenze(z, (-0.17, -0.20, -0.02), (0.17, 0.14, 0.10))
        z = inv(rumpf_m(st, 1.0, 1.0)) @ feder(band, vl, t, 12.0, 0.36); st["_band"] = tuple(z * min(1.0, 0.55 / max(z.length, 1e-6)))
        z = inv(kopf_m(st)) @ feder(hut, vl, t, 15.0, 0.30); st["_hut"] = tuple(z * min(1.0, 0.24 / max(z.length, 1e-6)))
        st["_welle"] = 2 * math.pi * t * vl.c.get("wellen", 1)
    if ENGEL:
        brust = lambda p: lambda tt: koerper_m(vl.bei(tt)) @ Vector(p)
        nacken = lambda tt: (lambda s: wurzel_m(s) @ kopf_m(s) @ Vector((0, -0.62, 1.60)))(vl.bei(tt))
        saum = lambda tt: (lambda s: wurzel_m(s) @ rumpf_m(s, 0.0) @ Vector((0, 0, 0.15)))(vl.bei(tt))
        spitze = lambda tt: (lambda s: koerper_m(s) @ (Vector(s["R"]) + Vector(s["sw"]).normalized() * 1.6))(vl.bei(tt))
        inv = lambda M: (wurzel_m(st) @ M).to_3x3().inverted()
        wind = Vector(st["wind"]); grenze = lambda v, a, b: tuple(max(p, min(q, x)) for x, p, q in zip(v, a, b))
        st["_zopf"] = grenze(inv(kopf_m(st)) @ feder(brust((0, 0.50, 1.10)), vl, t, 13.0, 0.36), (-0.14, 0.0, -0.05), (0.14, 0.20, 0.22))
        z = inv(kopf_m(st)) @ feder(nacken, vl, t, 12.0, 0.38) + wind * 0.6
        st["_band"] = grenze(Vector((z.x, z.y, z.z + 0.30 * abs(z.y))), (-0.13, -0.24, -0.02), (0.13, 0.0, 0.18))
        z = inv(rumpf_m(st, 0.0)) @ feder(saum, vl, t, 10.0, 0.40) * 1.2 + wind
        st["_umhang"] = grenze(z, (-0.17, -0.34, -0.02), (0.17, 0.14, 0.14))
        dt_ = 0.030 / vl.dauer; v_ = (spitze(t) - spitze(t - dt_ if vl.loop else max(0.0, t - dt_))) / 0.030      # Flammen bleiben hinter der Klinge zurueck
        z = inv(rumpf_m(st, 1.0, 1.0)) @ (v_ * -0.016 + Vector(st["fz"]) * 0.22); st["_zug"] = tuple(z * min(1.0, 0.17 / max(z.length, 1e-6)))
        st["_welle"], st["_flamme"] = 2 * math.pi * t * vl.c.get("wellen", 1), 2 * math.pi * t * vl.c.get("flackern", 2)
    if REITET:
        reiter.schwung(vl, t, st)
    bpy.ops.wm.read_factory_settings(use_empty=False)
    sys.argv = ["x", "--", OUT, "bewegung", "anime", f"pose={vl.c['basis']}", "soft"] + [a for a in argv if a == "ohnefluegel"]      # Farbmessung des Erzengels (ART_STYLE 2.2)
    g = {"__name__": "figur", "__file__": os.path.join(HIER, SKRIPT), "_EINSATZ": lambda gl: setze(gl, st)}
    exec(compile(BAU, SKRIPT, "exec"), g)
    bewege(g, st)
    t_b = time.time()
    fehler = pruefe(clip, i, st)
    if NUR_PRUEFEN:
        return fehler
    g["T"] = 2.75
    exec(compile(LICHT, SKRIPT, "exec"), g)
    if EINHEIT == "archer":        # im Fallen/Beugen sieht man unter Rock und Kragen: dort Leder statt Haut
        for o in bpy.data.objects:
            if o.name.startswith(("rumpf", "hals") if st["kipp"] else "rumpf") and o.data.materials:
                for k in range(len(o.data.materials)):
                    o.data.materials[k] = g["M"]["JERKIN"]
    lang = {"archer": None, "crossbowman": None, "axeman": g.get("S_KOPF"), "shieldbearer": 1.07, "lancer": 2.64, "healer": 1.625, "archangel": 2.10, "spearman": g.get("S_SCHAFT1", 0) + 0.02 + g.get("BLADE_L", 0)}.get(EINHEIT, g.get("S_GUARD", 0) + 0.02 + g.get("BLADE_L", 0) - 0.02)
    sp = (spur(vl, t, lang) if lang else None) or ramme(vl, t); scheine = heil_licht(vl, t)
    root = bpy.data.objects.new("wurzel", None); bpy.context.collection.objects.link(root)
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.type in ('MESH', 'CURVE', 'SURFACE') and o.parent is None and o is not sp and not o.name.startswith("licht"):
            o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
    # Eltern-Empty kann keine Scherung halten -> Wurzelmatrix in zwei Empties (Dreh/Ort + Stauchen)
    W = wurzel_m(st); q = st["q"]
    haupt = bpy.data.objects.new("haupt", None); bpy.context.collection.objects.link(haupt)
    spiegel = bpy.data.objects.new("spiegel", None); bpy.context.collection.objects.link(spiegel)
    root.scale = (q ** -0.5, q ** -0.5, q); root.parent = haupt
    haupt.matrix_world = W @ Matrix.Diagonal((q ** 0.5, q ** 0.5, 1 / q, 1.0))
    haupt.parent = spiegel
    if sp:
        sp.parent = spiegel
        if EINHEIT in ("shieldbearer", "healer", "archangel"):
            bm = bmesh.new(); bm.from_mesh(sp.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
            bm.to_mesh(sp.data); bm.free(); roh = [v.co.copy() for v in sp.data.vertices]
    ortho = vl.c.get("ortho", ORTHO_G if REITET else ORTHO); res = round(RES * ortho / ORTHO)      # Massstab bleibt gleich
    sc = g["sc"]; g["cam_data"].ortho_scale = ortho
    sc.render.resolution_x = sc.render.resolution_y = res
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 32
    anker, start, segen = {}, {}, {}
    from bpy_extras.object_utils import world_to_camera_view
    yaw = vl.c.get("yaw", 0.0)
    for az in FACINGS or vl.c.get("richtungen", (45, 135, 225, 315)):
        cam_az, mir = GAME_VIEW[az]
        spiegel.matrix_world = Matrix.Diagonal((-1.0 if mir else 1.0, 1, 1, 1)) @ rz(-yaw)
        bpy.context.view_layer.update()
        if sp and EINHEIT in ("shieldbearer", "healer", "archangel"):
            hinter_kopf(sp, roh, cam_az)
        if EINHEIT in ("crossbowman", "knight", "lancer", "spearman", "healer", "mage", "archangel") and not st["kipp"]:
            auge_am_rand(st, haupt, cam_az)
        a_, e_ = math.radians(cam_az), math.radians(60); kam_ = Vector((math.sin(e_) * math.sin(a_), math.sin(e_) * math.cos(a_), math.cos(e_)))
        for o, ort, vorn in scheine:                       # steht immer zur Kamera
            if vorn == "boden":
                o.matrix_world = spiegel.matrix_world @ Matrix.Translation(ort); continue
            o.matrix_world = Matrix.Translation(spiegel.matrix_world @ ort + kam_ * (0.45 if vorn else -5.0 if EINHEIT == "mage" else -0.32)) @ kam_.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        g["shoot"](ZIEL, 60, cam_az, os.path.join(OUT, f"{clip}_{i:02d}_az{az}.png"))
        uv = world_to_camera_view(sc, g["cam"], Vector((0, 0, 0)))
        anker[str(az)] = [uv.x, 1 - uv.y]
        for t_ in vl.c.get("segen", ()):                       # Erzengel: von der linken Hand fliegt Heil-Licht, waehrend sie kaempft
            q_ = world_to_camera_view(sc, g["cam"], spiegel.matrix_world @ licht_ort(vl.bei(t_), "feuer")); segen.setdefault(str(az), []).append([round((q_.x - uv.x) * ortho, 3), round((uv.y - q_.y) * ortho, 3)])
        for t_, (quelle, *_r) in zip(vl.c.get("schuss", ()), [(k,) for k in vl.c.get("ab", ())] or vl.c.get("licht", ())):      # dort startet im Spiel das fliegende Licht (Figur-Einheiten ab Fusspunkt)
            q_ = world_to_camera_view(sc, g["cam"], spiegel.matrix_world @ licht_ort(vl.bei(t_), quelle)); start.setdefault(str(az), []).append([round((q_.x - uv.x) * ortho, 3), round((uv.y - q_.y) * ortho, 3)])
    with open(os.path.join(OUT, f"anker_{clip}.json"), "w") as f_:
        json.dump(dict(ortho=ortho, res=res, anker=anker, **({"start": start} if start else {}), **({"segen": segen} if segen else {})), f_)
    print(f"BILD {clip} {i:02d}: Aufbau {t_b - t_a:.1f}s, gesamt {time.time() - t_a:.1f}s")
    return fehler


alle = {}
for clip_, i__ in AUFTRAG:
    r = bild(clip_, i__)
    if r:
        alle[f"{clip_}_{i__:02d}"] = r
print("BEFUNDE", json.dumps(alle))
print("FERTIG")
sys.stdout.flush()
os._exit(0)
