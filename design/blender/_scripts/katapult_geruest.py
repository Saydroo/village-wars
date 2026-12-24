# -*- coding: utf-8 -*-
"""GERUEST FUER DAS KATAPULT: zwei Bediener und die Maschine, wird von einheit_bewegung.py benutzt.

Drei Spuren je Clip (bewegung_daten.py): m = Maschine, a = Lader, b = Meister; jede hat eigene Schluesselbilder in TAKTEN.
Alle Faeuste und Achsen der Maenner gelten im RAUM DES MANNES (vor +y, rechts +x, Fuesse auf z = 0): Beugen und Drehen
der Brust verschiebt sie nicht, so bleiben Hammer, Kurbel und Kugel genau da, wo sie hingehoeren.

Maenner:  R L pR pL  Faeuste, Ellbogen    aR hR aL hL  Griffachse und Handflaeche    o y j kipp q d v s k h  wie bisher
  gr zw gl  Hammer: rechte Faust am Stiel (+ = naeher am Kopf), linke Faust 0 frei .. 1 am Stiel bei gl
  rolle     Seilrolle 0 in der Faust .. 1 am Unterarm
  kurbel ph linke Faust 0 frei .. 1 an der Winde beim Winkel ph
  treffer   0 .. 1: der Hammerkopf sitzt genau auf der Spannscheibe (Schlag vor dem Koerper nach links, wie beim Holzfaellen)
  halt      0 .. 1: Faeuste am Rahmen (cR, cL in Koordinaten der Maschine)
  stein rutsch laden  Kugel in der Trage 0..1, rollt nach vorn, 0 .. 1 genau ueber dem Loeffel
  ablage tp tr        Trage liegt frei: Ort und Drehung (Grad) in Koordinaten der Gruppe
Maschine: arm bieg kugel  Wurfarm (Grad), Durchfedern, Kugel im Loeffel    winde hang  Winde (Grad), loses Seil
  fy hz nick roll   Rahmen vor, hoch, + Nase hoch, + rechts tief    rad  gerollter Weg    wind  Heckbanner
  R0 R1 schild kz_  Zerstoerung: Raeder rechts, Schild, Kugel (x, y, z, Grad)
schritte je Mann: (Fuss, von, bis) in Takten; dazwischen steht der Fuss fest auf dem Boden, waehrend der Koerper weitergeht.
"""
import json, math, os, sys, time
import bpy
import numpy as np
from mathutils import Vector, Matrix

HEIM = {"a": Vector((-1.64, -1.00, 0.0)), "b": Vector((1.64, 0.08, 0.0))}
SH = {"R": Vector((0.39, 0.0, 1.36)), "L": Vector((-0.39, 0.0, 1.36))}
REICH = 0.28 + 0.46 - 0.004
WI = Vector((0.0, -1.50, 1.02))
# Schlag: Mitte des Hammerkopfs und Richtung des Stiels, wenn die Schlagflaeche oben auf der rechten Spannscheibe sitzt
_e = math.radians(27)
SCHLAG_A = Vector((-math.cos(_e), 0.0, math.sin(_e)))
SCHLAG_K = Vector((0.755, -0.10, 1.010)) + Vector((math.sin(_e), 0.0, math.cos(_e))) * 0.335
FUSS_X = {"R": 0.245, "L": -0.245}
# Trage in Ruhelage (Entwurf v01)
TF = {"R": Vector((0.455, 0.43, 0.985)), "L": Vector((-0.455, 0.43, 0.985))}
TA = Vector((0.0, 1.0, 0.10)).normalized()
ANKER, ZIEL = Vector((0.0, -0.30, 0.0)), Vector((0.0, -0.45, 1.15))
# SPIEL-Richtung -> Kamera. Anders als bei einzelnen Figuren wird nichts gespiegelt: so steht mal der eine, mal der andere vorn
KAMERA = {45: 315, 135: 135, 225: 225, 315: 45}
WURF = 88.0                                                # Winkel des Arms, bei dem die Kugel die Sprite verlaesst


def verbinde(ns):
    globals().update({k: ns[k] for k in ("Verlauf", "pchip", "rx", "ry", "rz", "tr", "rumpf_m", "kopf_m", "wurzel_m", "fuss_m", "bewege", "feder",
                                         "daten", "BVHTree", "OUT", "RES", "FACINGS", "NUR_PRUEFEN", "SKRIPT_PFAD", "BAU", "LICHT")})


# === ZEITVERLAUF ==============================================================
class Spur:
    """Schluesselbilder einer der drei Spuren (Zeiten in Takten) oder Formel."""

    def __init__(self, clip, s):
        self.c = c = daten.CLIPS["catapult"][clip]; self.s = s
        self.n, self.fps, self.loop = c["n"], c["fps"], c.get("loop", True)
        self.takte = self.n if self.loop else self.n - 1
        self.dauer = self.n / self.fps
        self.grund = dict(daten.GRUND_KATAPULT[s]); self.formel = None; self.keys = []
        if callable(c[s]):
            self.formel = c[s]; return
        st = dict(self.grund)
        for t, k in c[s]:
            fremd = set(k) - set(self.grund)
            assert not fremd, f"{clip}/{s}: unbekannte Werte {fremd}"
            st = dict(st); st.update(k); self.keys.append((t / self.takte, st))

    def bei(self, t):
        if self.loop:
            t %= 1.0
        if self.formel:
            return {**self.grund, **self.formel(t)}
        ts, out = [k[0] for k in self.keys], {}
        for name, v0 in self.keys[0][1].items():
            w = [k[1][name] for k in self.keys]
            if isinstance(v0, bool):
                out[name] = w[max([j for j, q in enumerate(ts) if q <= t + 1e-6] or [0])]
            elif isinstance(v0, tuple):
                out[name] = tuple(pchip(ts, [v[j] for v in w], t, self.loop) for j in range(len(v0)))
            else:
                out[name] = pchip(ts, w, t, self.loop)
        return out


def stand(st):
    """Nur Ort und Drehung auf dem Boden (Fuesse, Schritte)."""
    return tr((st["o"][0], st["o"][1], 0)) @ rz(st["y"])


def zustand(sp, t):
    """Zustand eines Mannes samt fest stehender Fuesse und Schritte."""
    st = sp.bei(t)
    if sp.s == "m":
        return st
    schritte = sp.c.get("schritte", {}).get(sp.s, ())
    if not schritte:
        return st
    st = dict(st); W0i = stand(st).inverted(); T = t * sp.takte; hz = quer = 0.0

    def platz(s, tt):
        q = sp.bei(tt / sp.takte); f = q["f" + s]
        return stand(q) @ Vector((FUSS_X[s] + f[0], f[1], 0.0)), q["y"]
    for s in "RL":
        p, g = platz(s, 0.0); hub = zehe = 0.0
        for seite, t0, t1 in schritte:
            if seite != s or T <= t0:
                continue
            p1, g1 = platz(s, t1)
            if T >= t1:
                p, g = p1, g1
                continue
            w = (T - t0) / (t1 - t0); e = w * w * (3 - 2 * w)
            p, g = p.lerp(p1, e), g + (g1 - g) * e; hub = 0.15 * math.sin(math.pi * w) ** 0.9; zehe = 24.0 * math.sin(math.pi * min(1.0, w * 1.5)) if w < 0.67 else -10.0 * math.sin(math.pi * (w - 0.67) / 0.33)
            quer += (-0.045 if s == "R" else 0.045) * math.sin(math.pi * w); hz -= 0.035 * (1 - math.sin(math.pi * w))
        l_ = W0i @ p
        st["f" + s] = (l_.x - FUSS_X[s], l_.y, hub + st["f" + s][2]); st["g" + s] = g - st["y"]; st["t" + s] = zehe if hub else st["t" + s]
    st["h"] = (st["h"][0] + quer, st["h"][1], st["h"][2] + hz)
    return st


# === MATRIZEN =================================================================
def mann_m(k, st):
    return tr(HEIM[k]) @ wurzel_m(st)


def wagen_m(m):
    P = Vector((0.0, -0.20, 0.46))
    return tr((0, m["fy"], m["hz"])) @ tr(P) @ rx(m["nick"]) @ ry(m["roll"]) @ tr(-P)


def kugel_ort(w, bieg=0.0):
    """Mitte der Kugel im Loeffel beim Armwinkel w (Koordinaten der Maschine)."""
    a = math.radians(w); AD, AN = Vector((0, -math.cos(a), math.sin(a))), Vector((0, math.sin(a), math.cos(a)))
    return Vector((0.0, -0.10, 0.80)) + AD * 2.28 + AN * (0.21 + bieg)


def kurbel_ort(ph):
    a = math.radians(ph)
    return WI + Vector((0.71 + 0.115, 0.300 * math.cos(a), 0.300 * math.sin(a)))


def drehung(z, palm, cp, spiegel):
    return cp.orient_matrix(-Vector(z).normalized(), Vector(palm), mirror=spiegel)


# === EINSATZ 1: Haltung der Maenner ===========================================
def haltung(k, st, m, still):
    """Werte fuer katapult_bediener.py; still = nichts melden."""
    Wi, Mb = mann_m(k, st).inverted(), rumpf_m(st, 1.0, 1.0)
    F = {s: Vector(st[s]) for s in "RL"}; A = {s: Vector(st["a" + s]).normalized() for s in "RL"}; H = {s: Vector(st["h" + s]) for s in "RL"}
    if st["halt"] > 0:                                     # Haende am Rahmen
        for s in "RL":
            F[s] = F[s].lerp(Wi @ wagen_m(m) @ Vector(st["c" + s]), st["halt"])
    if st["kurbel"] > 0:
        F["L"] = F["L"].lerp(Wi @ wagen_m(m) @ kurbel_ort(st["ph"]), st["kurbel"])
    if k == "a" and st["laden"] > 0:                       # die Kugel sinkt genau in den Loeffel
        z = Wi @ wagen_m(m) @ kugel_ort(m["arm"]); d = A["R"]
        mitte = z - d * (0.295 + st["rutsch"]) - Vector((0, 0, 0.045)); hb = Vector((0.455, 0, 0))
        F = {"R": F["R"].lerp(mitte + hb, st["laden"]), "L": F["L"].lerp(mitte - hb, st["laden"])}
    if k == "b" and st["treffer"] > 0:
        W = Wi @ wagen_m(m); q = st["treffer"]; a = (W.to_3x3() @ SCHLAG_A).normalized()
        F["R"] = F["R"].lerp(W @ SCHLAG_K - a * (1.16 - st["gr"]), q); A["R"] = A["R"].lerp(a, q).normalized(); H["R"] = H["R"].lerp(W.to_3x3() @ Vector((0, -1, 0)), q)
    if k == "b" and st["zw"] > 0:                          # linke Faust am Hammerstiel
        F["L"] = F["L"].lerp(F["R"] + A["R"] * (st["gl"] - st["gr"]), st["zw"])
    Bi = Mb.inverted(); Bi3 = Bi.to_3x3(); f = {}
    for s in "RL":
        v = Bi @ F[s] - SH[s]; l_ = v.length
        if l_ > REICH:
            if l_ > REICH + 0.05 and not still:
                print(f"HINWEIS {k} Faust {s} {l_:.3f} > {REICH:.3f} (gekuerzt)")
            v = v * (REICH / l_)
        f[s] = SH[s] + v
    P = dict(fist=f, pole={s: Bi3 @ Vector(st["p" + s]) for s in "RL"}, achse={s: Bi3 @ A[s] for s in "RL"}, palm={s: Bi3 @ H[s] for s in "RL"},
             stride={"R": 0.0, "L": 0.0}, spread=0.0, mouth=bool(st["mund"]))
    if k == "a":
        P.update(trage_faust=TF, trage_achse=TA, stein=st["stein"], rutsch=st["rutsch"], arm_ruhe=ARM_RUHE)
    else:
        a, p = P["achse"]["R"], P["palm"]["R"]; p = p - a * p.dot(a)
        P.update(griff=st["gr"], hammer_ab=-1.0084, hammer_quer=p.cross(a), rolle=st["rolle"])
    return P


def _arm_ruhe():
    """Oberarm des Laders im Entwurf (rechts), daran haengt die Lage seines Schulterpolsters."""
    v = TF["R"] - SH["R"]; d = v.length; u = v / d; a = (0.28 ** 2 - 0.46 ** 2 + d * d) / (2 * d); pol = Vector((1.0, -0.7, -0.5)); p = (pol - u * pol.dot(u)).normalized()
    return (u * a + p * math.sqrt(max(0.0, 0.28 ** 2 - a * a))).normalized()


ARM_RUHE = _arm_ruhe()


# === EINSATZ 2: Geruest eines Mannes ==========================================
def backe(o, M):
    """Lage in die Punkte einrechnen: Stauchen und Drehen zusammen passen in keine Objektmatrix. Augen brauchen ihre eigenen Koordinaten."""
    M = M @ o.matrix_world
    if o.name.startswith("iris") or o.type not in ('MESH', 'CURVE'):
        o.matrix_world = M; return
    if o.data.users > 1:
        o.data = o.data.copy()
    o.data.transform(M)
    if o.type == 'MESH':
        if M.determinant() < 0:
            o.data.flip_normals()
        o.data.update()
    o.matrix_world = Matrix.Identity(4)


def nach_mann(st):
    def f(kz, g, neue):
        k = kz[0]; s = st[k]
        werk = [o for o in neue if o.name.startswith(("trage", "linie_trage"))]
        rest = [o for o in neue if o not in werk]
        bewege(g, s, rest)
        neue2 = [o for o in bpy.data.objects if not o.name.startswith(("a_", "b_")) and o not in werk and o.type in ('MESH', 'CURVE', 'EMPTY')]
        W = mann_m(k, s); bpy.context.view_layer.update()
        for o in neue2:
            backe(o, W)
        if werk:                                           # Trage: von beiden Faeusten gehalten oder frei abgelegt
            mitte0 = (TF["R"] + TF["L"]) / 2
            if s["ablage"]:
                c = mitte0 + TA * 0.295 + Vector((0, 0, 0.0)); a, b, d = s["tr"]
                T = tr(s["tp"]) @ rz(d) @ rx(a) @ ry(b) @ tr(-c)
            else:
                P = g["P"]; Mb = rumpf_m(s, 1.0, 1.0); R, L = (Mb @ Vector(P["fist"][q]) for q in "RL"); d = (Mb.to_3x3() @ Vector(P["achse"]["R"])).normalized()
                x = R - L; x = (x - d * x.dot(d)).normalized(); z = x.cross(d); x0 = Vector((1, 0, 0)); z0 = x0.cross(TA)
                Q = Matrix((x, d, z)).transposed() @ Matrix((x0, TA, z0))
                T = W @ tr((R + L) / 2) @ Q.to_4x4() @ tr(-mitte0)
            for o in werk:
                backe(o, T)
        bpy.context.view_layer.update()
    return f


# === MASCHINE BEWEGEN =========================================================
def maschine(m):
    bpy.context.view_layer.update(); W = wagen_m(m)

    def los(ort, mitte):                                   # frei liegendes Teil: Ort der Mitte, Drehung um x, dann um y, dann um z
        return tr(ort[:3]) @ rz(ort[5]) @ ry(ort[4]) @ rx(ort[3]) @ tr(-Vector(mitte))
    lage = {}
    if m["kaputt"]:
        q = m["schild"] / 85.0                             # das Schild kippt auf den Boden, nicht mit dem schiefen Rahmen
        lage = {"rad_R0": los(m["R0"], (0.80, 1.02, 0.46)), "rad_R1": los(m["R1"], (0.80, -1.42, 0.46)),
                "schild": tr((0.10 * q, 1.52 + 0.14 * q, 0.50 - 0.26 * q)) @ rz(-7 * q) @ rx(-m["schild"]) @ tr((0, -1.52, -0.50)), "linie_schild": None}
        lage["linie_schild"] = lage["schild"]
        if m["ab"] > 0:
            lage["kugel"] = lage["linie_kugel"] = los(m["ku"], kugel_ort(m["arm"], m["bieg"]))
    for o in bpy.data.objects:
        if o.get("wer") != "k_":
            continue
        t = o["teil"]; M = next((v for p, v in lage.items() if t.startswith(p)), None)
        if M is None:
            M = tr((0, m["fy"], 0)) if t.startswith("rad_") and not m["kaputt"] else W
        o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update()


# === PRUEFUNG =================================================================
ARM_TIEF = 0.060                                           # Entwurf: 0.012 bis 0.017; 0.060 sind im Spiel knapp 2 px
LEIB = ("kopf", "rumpf", "tunika", "rock", "guertel", "bein", "stiefel", "haar", "bueschel", "bart", "nase")


def pruefe(clip, i, st):
    dg = bpy.context.evaluated_depsgraph_get(); speicher = {}

    def netz(o):
        if o.name not in speicher:
            ev = o.evaluated_get(dg); me = ev.to_mesh()
            speicher[o.name] = ([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear()
        return speicher[o.name]

    def teile(wer, pre=None, ohne=()):
        return [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE') and o.get("wer") == wer and (pre is None or o["teil"].startswith(pre)) and not o["teil"].startswith(("linie",) + ohne)]

    def baum(obs):
        v, f = [], []
        for o in obs:
            a, b = netz(o); n = len(v); v += a; f += [[n + q for q in p] for p in b]
        return BVHTree.FromPolygons(v, f) if f else None
    m, fehler = st["m"], []

    def paar(name, A, B):
        ta, tb = baum(A), baum(B)
        if ta is None or tb is None:
            return
        n = len(ta.overlap(tb))
        if n:
            tr_ = [(b["teil"], x) for b in B if (x := baum([b])) and ta.overlap(x)]
            wer = sorted({f"{a['teil']}~{t}" for a in A if (x := baum([a])) and x.overlap(tb) for t, y in tr_ if x.overlap(y)})
            fehler.append(f"{name} {n}: " + ",".join(wer[:5]))

    def tief(name, A, B, grenze):
        """Die kurzen Unterarme liegen schon im Entwurf am Rock an: nur melden, was wirklich eintaucht."""
        d, wo = 0.0, ""
        for b in B:
            t_ = baum([b])
            for o in A:
                for p in netz(o)[0][::2]:
                    q = t_.find_nearest(p, 0.30)
                    if q[0] is None or q[3] <= max(d, grenze) or (p - q[0]).dot(q[1]) >= 0:
                        continue
                    innen = 0                              # wirklich innen: Strahlen treffen die Huelle ungerade oft
                    for r in (Vector((0.31, 0.22, 0.92)), Vector((-0.83, 0.41, 0.37)), Vector((0.12, -0.95, 0.28))):
                        r, x, n = r.normalized(), p, 0
                        while n < 40 and (h := t_.ray_cast(x, r))[0] is not None:
                            n += 1; x = h[0] + r * 1e-4
                        innen += n % 2
                    if innen >= 2:
                        d, wo = q[3], f"{o['teil']}~{b['teil']}"
        if d > grenze:
            fehler.append(f"{name} {d:.3f} tief {wo}")
    hammer, trage = ("hammer",), ("trage",)
    paar("Hammer-Meister", teile("b_", hammer), teile("b_", LEIB))
    paar("Hammer-Maschine", teile("b_", hammer), teile("k_", None, ("scheibe",)))
    paar("Haende-Meister", teile("b_", ("hand",)), teile("b_", LEIB))
    tief("Unterarm-Meister", teile("b_", ("armschiene",)), teile("b_", ("rumpf", "tunika", "rock", "kopf")), ARM_TIEF)
    paar("Haende-Lader", teile("a_", ("hand",)), teile("a_", LEIB))
    tief("Unterarm-Lader", teile("a_", ("armschiene",)), teile("a_", ("rumpf", "tunika", "rock", "kopf")), ARM_TIEF)
    paar("Trage-Lader", teile("a_", trage), teile("a_", LEIB))
    if not st["a"]["ablage"] or m["kaputt"]:
        paar("Trage-Maschine", teile("a_", trage), teile("k_", None, ("loeffel", "kugel")))
    paar("Lader-Maschine", teile("a_", None, ("hand", "arm", "trage")), teile("k_"))
    paar("Meister-Maschine", teile("b_", None, ("hand", "arm", "hammer", "seilrolle")), teile("k_"))
    paar("Lader-Meister", teile("a_"), teile("b_"))
    paar("Wurfarm-Rahmen", teile("k_", ("arm_balken", "loeffel")), teile("k_", ("wange", "staender", "strebe", "prall", "winde_bock", "winde_trommel", "schild")))
    for k in "ab":
        s = st[k]
        zs = {q: min(p.z for o in teile(k + "_", (f"stiefel_sohle_{q}",)) for p in netz(o)[0]) for q in "RL"}
        if s["kipp"] == 0:
            if min(zs.values()) < -0.02:
                fehler.append(f"{k} Fuss im Boden {min(zs.values()):+.3f}")
            if s["j"] < 0.01 and min(zs.values()) > 0.02:
                fehler.append(f"{k} schwebt {min(zs.values()):+.3f}")
        else:
            z = min(p.z for o in teile(k + "_") for p in netz(o)[0])
            if z < -0.06:
                fehler.append(f"{k} im Boden {z:+.3f}")
    for n in ("hammer", "trage"):
        ps = [p.z for o in teile("b_" if n == "hammer" else "a_", (n,)) for p in netz(o)[0]]
        if min(ps) < -0.03:
            fehler.append(f"{n} im Boden {min(ps):+.3f}")
    z, wer = min((p.z, o["teil"]) for o in teile("k_") for p in netz(o)[0])
    if z < (-0.08 if m["kaputt"] else -0.03):              # zerstoert darf eine Kante leicht im Gras stecken
        fehler.append(f"Maschine im Boden {z:+.3f} {wer}")
    print(f"PRUEFUNG catapult {clip} {i:02d}: " + ("OK" if not fehler else " | ".join(fehler)))
    return fehler


# === AUGEN VON HINTEN =========================================================
def augen(st, cam_az):
    """Ein Auge, das die Kamera nur noch von der Kante sieht, stuende als weisser Fleck ueber den Gesichtsrand hinaus: ausblenden."""
    a, e = math.radians(cam_az), math.radians(30); kam = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
    for k in "ab":
        K = mann_m(k, st[k]) @ kopf_m(st[k]); Ki, D = K.inverted(), K.to_3x3()
        for o in bpy.data.objects:
            n = o.name.removeprefix("OL_")
            if not n.startswith(k + "_") or not n[2:].startswith(("sklera", "iris", "wimper", "glanz", "Braue")):
                continue
            if "seite" not in o:
                o["seite"] = 1 if (Ki @ (o.matrix_world @ (sum((Vector(q) for q in o.bound_box), Vector()) / 8))).x > 0 else -1
            blick = (D @ Vector((o["seite"] * math.sin(math.radians(20)), math.cos(math.radians(20)), 0))).normalized()
            o.hide_render = math.degrees(blick.angle(kam)) > 84.0


# === EIN BILD =================================================================
def bild(clip, i):
    t_a = time.time(); sp = {s: Spur(clip, s) for s in "mab"}; t = i / sp["m"].takte
    st = {s: zustand(sp[s], t) for s in "mab"}; m = st["m"]
    if st["b"]["kipp"] == 0:                               # die Tolle des Meisters federt nach
        K = 160; T = sp["b"].dauer
        P = [mann_m("b", s) @ kopf_m(s) @ Vector((0.10, 0.10, 2.70)) for s in (zustand(sp["b"], q / K) for q in range(K + 1))]

        def tolle(tt):
            x = min(K - 1e-6, max(0.0, tt * K)); q = int(x); return P[q].lerp(P[q + 1], x - q)
        b = (mann_m("b", st["b"]) @ kopf_m(st["b"])).to_3x3().inverted() @ feder(tolle, sp["b"], t, 19.0, 0.35)
        st["b"]["_busch"] = tuple(b * min(1.0, 0.09 / max(b.length, 1e-6)))
    bpy.ops.wm.read_factory_settings(use_empty=False)
    sys.argv = ["x", "--", OUT, "bewegung", "soft"]
    g = {"__name__": "figur", "__file__": SKRIPT_PFAD, "NACH_MANN": nach_mann(st),
         "HALTUNGEN": {k + "_": haltung(k, st[k], m, False) for k in "ab"},
         "BEWEGUNG": dict(arm=m["arm"], bieg=m["bieg"], kugel=m["kugel"], winde=m["winde"], hang=m["hang"], rad=m["rad"] / 0.46,
                          wind=(m["wind"][0], m["wind"][1], 2 * math.pi * t * sp["m"].c.get("wellen", 1)))}
    exec(compile(BAU, SKRIPT_PFAD, "exec"), g)
    maschine(m); t_b = time.time()
    fehler = pruefe(clip, i, st); t_c = time.time()
    if NUR_PRUEFEN:
        print(f"ZEIT {clip} {i:02d}: Aufbau {t_b - t_a:.1f}s, Pruefung {t_c - t_b:.1f}s")
        return fehler
    exec(compile(LICHT, SKRIPT_PFAD, "exec"), g)
    ortho = sp["m"].c.get("ortho", 8.4); res = round(RES * ortho / 5.2); sc = g["sc"]; g["cam_data"].ortho_scale = ortho
    sc.render.resolution_x = sc.render.resolution_y = res
    if hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = 24
    from bpy_extras.object_utils import world_to_camera_view
    anker, start = {}, {}
    for az in FACINGS or sp["m"].c.get("richtungen", (45, 135, 225, 315)):
        augen(st, KAMERA[az]); bpy.context.view_layer.update()
        g["shoot"](ZIEL, 60, KAMERA[az], os.path.join(OUT, f"{clip}_{i:02d}_az{az}.png"))
        uv, ku = (world_to_camera_view(sc, g["cam"], p) for p in (ANKER, kugel_ort(WURF)))
        anker[str(az)] = [uv.x, 1 - uv.y]; start[str(az)] = [round((ku.x - uv.x) * ortho, 3), round((uv.y - ku.y) * ortho, 3)]
    with open(os.path.join(OUT, f"anker_{clip}.json"), "w") as f_:
        json.dump(dict(ortho=ortho, res=res, anker=anker, start=start), f_)
    print(f"BILD {clip} {i:02d}: Aufbau {t_b - t_a:.1f}s, gesamt {time.time() - t_a:.1f}s")
    return fehler
