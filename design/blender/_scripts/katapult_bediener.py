# -*- coding: utf-8 -*-
"""KATAPULT-BEDIENER (Menschen-Koenigreich, Einheit `catapult`): baut EINEN der beiden Maenner.

Wird von katapult_figur.py zweimal per exec geladen (WER = "lader" | "meister"), nie direkt gestartet.
Koerper, Kopf, Fausthaltung und Kleidung kommen aus demselben Baukasten wie beim abgenommenen
Speerkaempfer; eigen sind Haut, Gesicht, Haar, Haltung und Werkzeug:
  * lader   = Brasilianer um die 28: bronzefarbene Haut, dunkle Locken, breites Lachen,
              Lederschuerze-Geschirr, traegt eine Steinkugel im Traggestell
  * meister = Araber um die 48: olivfarbene Haut, zurueckgekaemmtes schwarzes Haar mit silbernen
              Schlaefen, gepflegter Vollbart mit Silber am Kinn, Stahlschultern, Ausloesehammer
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler, Quaternion
from mathutils.bvhtree import BVHTree
import cartoon_parts as cp

LADER = WER == "lader"
HAUT = (0.455, 0.205, 0.088) if LADER else (0.560, 0.315, 0.170)
HAAR = (0.052, 0.024, 0.014) if LADER else (0.024, 0.022, 0.026)
GLANZ = (0.250, 0.115, 0.050) if LADER else (0.135, 0.150, 0.190)
cp.COL_HAIR, cp.COL_SKIN = HAAR, HAUT
M = cp.make_materials()
M["HAIR_BASE"] = cp.mat("hair_base", tuple(c * 0.62 for c in HAAR), rough=0.95)
M["SILBER"] = cp.mat("hair_silber", (0.330, 0.335, 0.360), rough=0.95)      # graue Straehnen
M["MOUTH"] = cp.mat("line_mund", (0.20, 0.035, 0.030), rough=0.9)
M["TONGUE"] = cp.mat("zunge", (0.78, 0.30, 0.27), rough=0.7)
M["STEEL"] = cp.mat("steel", (0.35, 0.385, 0.43), rough=0.62, metal=0.35, spec=0.3)
M["STEEL_D"] = cp.mat("steel_d", (0.17, 0.19, 0.225), rough=0.62, metal=0.35, spec=0.3)
M["STEIN"] = cp.mat("stein", (0.285, 0.265, 0.250), rough=0.9)
M["STEIN_L"] = cp.mat("line_stein", (0.085, 0.076, 0.074), rough=0.9)
M["SEIL"] = cp.mat("seil", (0.520, 0.350, 0.165), rough=0.9)

HEAD_S, CHIN_Z, WRIST_Z, HAND_S = 0.90, 1.57, 0.97, 0.98
SH = {"R": Vector((+0.39, 0.0, 1.36)), "L": Vector((-0.39, 0.0, 1.36))}
END_R = 0.085
BLOB_SEMI = Vector((0.130, 0.103, 0.170)) * HAND_S
LU, LF = 0.28, 0.46

# === HALTUNG ==================================================================
# fist = Faustmitte, pole = Ellbogen-Richtung, achse = Griffachse je Faust, palm = Richtung der Handflaeche
P = {
    # traegt die Steinkugel vor dem Bauch, Beine breit
    "lader": dict(fist={"R": (0.455, 0.43, 0.985), "L": (-0.455, 0.43, 0.985)},
                  pole={"R": (1.0, -0.7, -0.5), "L": (-1.0, -0.7, -0.5)},
                  achse={"R": (0.0, 1.0, 0.10), "L": (0.0, 1.0, 0.10)}, palm={"R": (-1.0, 0.0, 0.0), "L": (1.0, 0.0, 0.0)},
                  stride={"R": 0.05, "L": -0.05}, spread=0.05),
    # steht aufrecht, Hammer neben sich auf dem Boden, linke Faust locker an der Seite
    "meister": dict(fist={"R": (0.93, 0.16, 1.03), "L": (-0.74, 0.12, 0.80)},
                    pole={"R": (0.3, -1.0, -0.3), "L": (-0.6, -1.0, 0.0)},
                    achse={"R": (0.235, -0.02, 0.972), "L": (-0.10, 0.35, 0.93)}, palm={"R": (-1.0, 0.0, 0.1), "L": (1.0, 0.0, 0.1)},
                    stride={"R": 0.04, "L": -0.04}, spread=0.0),
}[WER]
P.update(globals().get("HALTUNG", {}))
FIST_C = {k: Vector(v) for k, v in P["fist"].items()}
POLE = {k: Vector(v) for k, v in P["pole"].items()}
ACHSE = {k: Vector(v).normalized() for k, v in P["achse"].items()}
ROT = {"R": cp.orient_matrix(-ACHSE["R"], Vector(P["palm"]["R"]), mirror=True), "L": cp.orient_matrix(-ACHSE["L"], Vector(P["palm"]["L"]))}
STRIDE, SPREAD, TOE_OUT_P = P["stride"], P["spread"], P.get("toe", 12.0)
LIFT = P.get("lift", {"R": 0.0, "L": 0.0})
MOUTH_OPEN = P.get("mouth", False)
POSE = "wache"


def line_pt(side, t):
    return SH[side].lerp(FIST_C[side], t)


def ik_elbow(side):
    """Ellbogen per Zwei-Knochen-IK (Kosinussatz), Knick Richtung POLE."""
    sh, f = SH[side], FIST_C[side]
    v = f - sh; d = v.length; u = v / d
    assert d <= LU + LF + 1e-6, f"Faust {side} ausser Reichweite ({d:.3f} > {LU + LF:.2f})"
    a = (LU * LU - LF * LF + d * d) / (2 * d)
    h = math.sqrt(max(0.0, LU * LU - a * a))
    p = POLE[side] - u * POLE[side].dot(u)
    return sh + u * a + p.normalized() * h


ARM_T = ((0.0, 0.118), (0.236, 0.113), (0.338, 0.110), (0.409, 0.104),
         (0.487, 0.098), (0.55, 0.092))


def arm_r_at_t(t):
    for (t0, r0), (t1, r1) in zip(ARM_T, ARM_T[1:]):
        if t0 <= t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return ARM_T[0][1] if t < 0 else ARM_T[-1][1]


ARM_CHAIN, ANCHOR, BLOB_C, ELBOW = {}, {}, {}, {}
# Pose-Arm: Radien entlang Oberarm (Schulter->Ellbogen) und Unterarm
# (Ellbogen->Anker), gleicher Verlauf wie der gerade Referenz-Arm
UPPER_R = ((0.0, 0.118), (0.5, 0.114), (0.85, 0.110))
ELBOW_R = 0.107
FORE_R = ((0.18, 0.104), (0.42, 0.098), (0.66, 0.092), (0.86, 0.087))
for side in ("R", "L"):
    BLOB_C[side] = FIST_C[side] + ROT[side] @ (Vector((0.0, -0.010, 0.0)) * HAND_S)
    if POSE != "ref":
        ELBOW[side] = ik_elbow(side)
    _appr = (BLOB_C[side] - ELBOW.get(side, SH[side])).normalized()
    _la = ROT[side].transposed() @ _appr
    _k = math.sqrt((_la.x / BLOB_SEMI.x) ** 2 + (_la.y / BLOB_SEMI.y) ** 2
                   + (_la.z / BLOB_SEMI.z) ** 2)
    ANCHOR[side] = BLOB_C[side] - _appr * (0.82 / _k)
    if POSE == "ref":
        ch = [(line_pt(side, t), r) for t, r in ARM_T]
        ch.append(((line_pt(side, 0.59) + ANCHOR[side]) * 0.5, 0.086))
    else:
        _E = ELBOW[side]
        ch = [(SH[side].lerp(_E, q), r) for q, r in UPPER_R] + [(_E.copy(), ELBOW_R)]
        ch += [(_E.lerp(ANCHOR[side], q), r) for q, r in FORE_R]
    ch.append((ANCHOR[side], END_R))
    ARM_CHAIN[side] = ch

# === KOERPER ==================================================================
# v02 Gambeson-Rumpf: breitere, gepolsterte Brust + leichter Bauch. Die cp-
# Profile werden NUR in diesem Prozess ueberschrieben (Kleidung/Kragen lesen
# sie zur Aufrufzeit und folgen automatisch); der Archer bleibt unberuehrt.
cp.TORSO_PROFILE = [(0.64, 0.15), (0.72, 0.28), (0.84, 0.375), (1.00, 0.43),
                    (1.20, 0.445), (1.36, 0.37), (1.50, 0.245), (1.58, 0.12)]
cp.TORSO_FRONT = [(0.64, 0.10), (0.72, 0.20), (0.90, 0.268), (1.06, 0.305),
                  (1.22, 0.345), (1.36, 0.285), (1.50, 0.19), (1.58, 0.095)]
cp.TORSO_BACK = [(0.64, 0.115), (0.72, 0.215), (0.84, 0.31), (1.00, 0.35),
                 (1.20, 0.36), (1.36, 0.295), (1.50, 0.195), (1.58, 0.10)]

# v02 Beine: verjuengt mit Wade, weiterer Stand (Knoechel weiter aussen als
# die Huefte) statt zweier paralleler Zylinder.
LEG_X = ((0.84, 0.19), (0.64, 0.205), (0.46, 0.218), (0.32, 0.230), (0.17, 0.245))
LEG_R = (0.168, 0.152, 0.130, 0.138, 0.108)


def leg_x_at(z):
    for (z0, x0), (z1, x1) in zip(LEG_X, LEG_X[1:]):
        if z1 <= z <= z0:
            return x0 + (x1 - x0) * (z0 - z) / (z0 - z1)
    return LEG_X[-1][1] if z < LEG_X[-1][0] else LEG_X[0][1]


def leg_off(side, z):
    """Posen-Beinstellung als Scherung ab der Huefte (z 0.84): Versatz
    (aussen, vorn) waechst linear zum Boden; Referenz: (0, 0)."""
    k = max(0.0, (0.84 - z) / 0.84)
    return (1 if side == "R" else -1) * SPREAD * k, STRIDE[side] * k


def leg_lift(side, z):
    """Fuss-Hub der Bildfolgen: das Bein staucht linear zur Huefte (z 0.84)."""
    return LIFT[side] * max(0.0, (0.84 - z) / 0.84)


LEGS = {}
for side, sx in (("R", 1), ("L", -1)):
    LEGS[side] = [((sx * x + leg_off(side, z)[0],
                    (0.012 if abs(z - 0.46) < 1e-6 else 0.0) + leg_off(side, z)[1],
                    z + leg_lift(side, z)), r)
                  for (z, x), r in zip(LEG_X, LEG_R)]
objs, anchors = cp.build_body(M, with_neck=True, wrist_z=WRIST_Z,
                              wrist_x={"R": 0.618, "L": 0.618}, with_feet=False,
                              arm_override={"L": ARM_CHAIN["L"], "R": ARM_CHAIN["R"]},
                              leg_override=LEGS)

# === KOPF + HAAR + BART + EISENHUT (lokal bauen, dann platzieren) =============
head, head_objs = cp.build_head(M, with_hair=True, with_neck=False, brow_tilt=0.018)
HR, HSX, HSY, HSZ = cp.R, cp.HSX, cp.HSY, cp.HSZ


def bisect_keep(obj, plane_co, plane_no, keep_positive=True):
    """Schneidet ein Mesh an einer Ebene ab; behaelt die Seite in Normalen-
    richtung (keep_positive) bzw. die Gegenseite."""
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
                           plane_co=plane_co, plane_no=plane_no,
                           clear_inner=keep_positive, clear_outer=not keep_positive)
    bm.normal_update(); bm.to_mesh(obj.data); bm.free()


def uv_sphere(name, center, radii, material, segs=48, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=1.0,
                                         location=(0, 0, 0))
    o = bpy.context.active_object; o.name = name
    o.scale = radii
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    for v in o.data.vertices:
        v.co += Vector(center)
    o.data.materials.append(material)
    return o


def ell_normal(p, c, r):
    d = p - c
    return Vector((d.x / r[0] ** 2, d.y / r[1] ** 2, d.z / r[2] ** 2)).normalized()


for _o in [o for o in head_objs if o.name == "haar"]:
    head_objs.remove(_o); bpy.data.objects.remove(_o, do_unlink=True)
haar = uv_sphere("haar", (0, 0, 0), (HR * HSX * 1.02, HR * HSY * 1.02, HR * HSZ * 1.02), M["HAIR_BASE"], segs=96, rings=64)
bisect_keep(haar, (0, 0, 0.005 if LADER else 0.035), (0, -0.66 if LADER else -0.74, 1), keep_positive=True)
head_objs.append(haar)
# === GESICHT ==================================================================
M["NOSE"] = cp.mat("nose", tuple(c * k for c, k in zip(HAUT, (0.86, 0.76, 0.80))), rough=0.95)
M["LIP"] = cp.mat("lippe", (0.390, 0.115, 0.080) if LADER else (0.430, 0.170, 0.125), rough=0.9)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)


drop(("sklera", "iris", "glanz", "Braue_", "nase", "MundDecal", "ohr"))
# Ohren (wie der Milizionaer)
for sgn in (1, -1):
    _ex = sgn * (HR * HSX - 0.012); _rot = Euler((math.radians(-12), sgn * math.radians(-14), 0)).to_matrix()
    for _o in (cp.sphere("ohr", (_ex + sgn * 0.022, -0.035, 0.010), 1.0, M["SKIN"], scale=(0.034, 0.070, 0.112)),
               cp.sphere("ohr_innen", (_ex + sgn * 0.044, -0.029, 0.006), 1.0, M["NOSE"], scale=(0.014, 0.042, 0.074))):
        for v in _o.data.vertices:
            v.co = _rot @ v.co
        head_objs.append(_o)

drop(("sklera", "iris", "glanz", "Braue_", "nase"))
M["LASH"] = cp.mat("line_lash", (0.040, 0.020, 0.012), rough=0.9)
M["IRIS_A"] = cp.mat("iris_anime", (0.12, 0.05, 0.02), rough=0.3)
M["PUPIL"] = cp.mat("iris_pupil", (0.025, 0.010, 0.005), rough=0.3)
M["BROW"] = cp.mat("hair_brow", tuple(c * 0.62 for c in cp.COL_HAIR), rough=0.95)
AEX, AEZ = 0.168, 0.030
ARX, ARY, ARZ = 0.124, 0.058, 0.130
LID_SLOPE, LID_H = (-0.04, 0.70) if LADER else (0.09, 0.42)          # Lidkante: Steigung nach aussen, Hoehe (x ARZ)
for sgn in (1, -1):
    sd = 'R' if sgn > 0 else 'L'
    ex = sgn * AEX
    ey = cp.yface(ex, AEZ) - 0.030
    sk = cp.sphere("sklera", (0, 0, 0), 1.0, M["WHITE"], scale=(ARX, ARY, ARZ))
    lid_z0 = LID_H * ARZ
    _bm = bmesh.new(); _bm.from_mesh(sk.data)
    _r = bmesh.ops.bisect_plane(_bm, geom=list(_bm.verts) + list(_bm.edges) + list(_bm.faces),
                                plane_co=(0, 0, lid_z0), plane_no=(-sgn * LID_SLOPE, 0, 1),
                                clear_outer=True)
    bmesh.ops.holes_fill(_bm, edges=[e for e in _bm.edges if e.is_boundary])
    _bm.normal_update(); _bm.to_mesh(sk.data); _bm.free()
    sk.location = (ex, ey, AEZ)
    head_objs.append(sk)

    def eye_y(x, z):
        q = 1.0 - ((x - ex) / ARX) ** 2 - ((z - AEZ) / ARZ) ** 2
        return max(ey + ARY * math.sqrt(max(0.0, q)), cp.yface(x, z))

    ix, iz = ex - sgn * 0.014, AEZ - 0.010
    iy = eye_y(ix, iz) - 0.010
    head_objs.append(cp.sphere("iris", (ix, iy, iz), 1.0, M["IRIS_A"], scale=(0.062, 0.020, 0.086)))
    head_objs.append(cp.sphere("iris_pupille", (ix, iy + 0.009, iz - 0.006), 1.0, M["PUPIL"],
                               scale=(0.027, 0.012, 0.042)))
    # Glanz: gross oben auf der Lichtseite (+x = Bild links), klein unten
    head_objs.append(cp.sphere("glanz", (ix + 0.024, iy + 0.020, iz + 0.030), 0.021, M["WHITE"]))
    head_objs.append(cp.sphere("glanz_klein", (ix - 0.022, iy + 0.016, iz - 0.042), 0.010, M["WHITE"]))
    # Wimpernstrich entlang der Lidkante, aussen dicker mit Schwung
    lash = []
    n_ = 15
    for i in range(n_):
        t = i / (n_ - 1)                           # 0 innen .. 1 aussen
        dx = (-0.92 + 1.84 * t) * ARX
        x = ex + sgn * dx
        z = AEZ + lid_z0 + LID_SLOPE * dx
        q = 1.0 - (dx / ARX) ** 2 - ((z - AEZ) / ARZ) ** 2
        if q < 0.0:
            z = AEZ + ARZ * math.sqrt(max(0.0, 1.0 - (dx / ARX) ** 2)) * 0.98
        r = 0.008 + 0.012 * math.sin(math.pi * (0.10 + 0.80 * t)) ** 0.6
        lash.append((Vector((x, eye_y(x, z) + 0.006, z + 0.004)), r))
    head_objs.append(cp.tube(lash, f"wimper_{sd}", M["LASH"], bevres=6))
    # Brauen: schmal, innen tief und kantig, aussen spitz und hoch
    bpts = []
    for i in range(13):
        xn = -1 + 2 * i / 12
        x = sgn * (0.170 + 0.130 * xn)
        z = (0.196 - 0.012 * xn - 0.036 * xn ** 2) if LADER else (0.136 + 0.010 * xn - 0.026 * xn ** 2)
        r = (0.034 if LADER else 0.037) * (1.0 - 0.74 * (xn + 1) / 2) + 0.004
        bpts.append((Vector((x, cp.yface(x, z) + 0.004, z)), r))
    head_objs.append(cp.tube(bpts, f"Braue_anime_{sd}", M["BROW"], bevres=6))
# === v07 ANIME-HAAR AUS BUESCHELN (Nutzer: Haare "sehen noch nicht so gut
# aus"). Statt duenner runder Spitzen: breite, flache Bueschel mit
# linsenfoermigem Querschnitt (Raender schmiegen sich an den Kopf), breit
# am Ansatz unter der Krempe, spitz am Ende — die typische Anime-Haarform.
# Pony ueber der Stirn, Koteletten vor den Ohren, Kranz am Hinterkopf.
RH = (HR * HSX, HR * HSY, HR * HSZ)

def surf_pt(u, z):
    zc = max(-0.995, min(0.995, z / RH[2]))
    rh = math.sqrt(1.0 - zc * zc)
    return Vector((RH[0] * rh * math.sin(u), RH[1] * rh * math.cos(u), z))

M["HAIR_LINE"] = cp.mat("line_hair", tuple(c * 0.30 for c in cp.COL_HAIR), rough=0.9)

def bueschel(name, u0, z0, u1, z1, w0, th0=0.030, off0=0.008, off1=0.030,
             flick=0.0, sway=0.0, curl=0.40, n=48, k=32, hl_t=0.45, ol_t=0.40,
             lines=(), dk_t=0.0, teeth=3):
    """hl_t: Hoehe (0 Ansatz .. 1 Spitze) des Anime-Glanzbands; ol_t: ab
    hier hat das Bueschel eine Kontur (oben verschmelzen die Bueschel zu
    einer Haarmasse, Trennlinien nur zu den Spitzen hin).
    v08: lines = ((Querlage -1..1, t_von, t_bis), ...) gezeichnete
    Straehnenlinien; dk_t = bis hierhin (vom Ansatz) zweite, dunklere
    Schattenstufe; teeth = Zacken des Glanzbands (Unterkante)."""
    C = []
    for i in range(n + 1):
        t = i / n
        e = t * t * (3.0 - 2.0 * t)
        ps = surf_pt(u0 + (u1 - u0) * e + sway * math.sin(math.pi * t), z0 + (z1 - z0) * t)
        nr = ell_normal(ps, Vector(), RH)
        C.append((ps + nr * (off0 + (off1 - off0) * t + flick * t ** 3), nr))
    return strang(name, C, w0, th0, curl, k, hl_t, ol_t, lines, dk_t, teeth)

def strang(name, C, w0, th0, curl=0.40, k=32, hl_t=0.45, ol_t=0.40, lines=(), dk_t=0.0, teeth=3, an=0.0):
    """Bueschel entlang der Mittellinie C = [(Punkt, Normale nach aussen), ...]."""
    n = len(C) - 1
    bm_ = bmesh.new(); rings = []
    L_hd = bm_.verts.layers.float.new("hd"); L_ol = bm_.verts.layers.float.new("olk")
    L_dk = bm_.verts.layers.float.new("dk"); frames = []
    for i, (p_, nr) in enumerate(C):
        t = i / n
        if i == n:
            v_ = bm_.verts.new(p_); v_[L_hd] = 20.0; v_[L_ol] = t - ol_t; v_[L_dk] = 0.0
            rings.append([v_]); break
        T_ = (C[i + 1][0] - p_).normalized()
        B_ = T_.cross(nr).normalized(); N2 = B_.cross(T_).normalized()
        w = w0 * (1.0 - t) ** 0.70 * (0.95 + 0.25 * math.sin(math.pi * min(1.0, t * 1.6))) * (min(1.0, 0.16 + 0.84 * (t / an) ** 0.75) if an else 1.0)      # an: Straehne waechst spitz aus dem Haaransatz
        th = th0 * min(1.0, 0.35 + 2.2 * t) * (1.0 - t) ** 0.5 + 0.002
        frames.append((p_, B_, N2, w, th))
        ring = []
        for j in range(k):
            a = 2.0 * math.pi * j / k
            ca, sa = math.cos(a), math.sin(a)
            v_ = bm_.verts.new(p_ + B_ * (w * ca) + N2 * (th * sa - curl * w * ca * ca))
            # Glanzband: Oberkante glatter Bogen (Raender tiefer), Unterkante
            # mit Zacken, die zur Spitze zeigen -> typischer Anime-Glanz
            top = hl_t + 0.05 * ca * ca
            xq = (ca + 1.0) * 0.5 * teeth; fq = xq - math.floor(xq)
            hw = 0.014 + 0.032 * (1.0 - abs(2.0 * fq - 1.0)) ** 1.2
            v_[L_hd] = 10.0 + 0.030 * (t - top - hw) / hw
            v_[L_ol] = t - ol_t
            v_[L_dk] = (0.5 + (dk_t + 0.06 * ca * ca - t) * 14.0) if dk_t > 0 else 0.0
            ring.append(v_)
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(k):
            if len(r1) == 1:
                bm_.faces.new((r0[j], r0[(j + 1) % k], r1[0]))
            else:
                bm_.faces.new((r0[j], r0[(j + 1) % k], r1[(j + 1) % k], r1[j]))
    bm_.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces)
    me = bpy.data.meshes.new(name); bm_.to_mesh(me); bm_.free()
    for pg in me.polygons:
        pg.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    me.materials.append(M["HAIR"])
    head_objs.append(o)
    # gezeichnete Straehnenlinien auf der Oberseite, laufen zur Spitze zusammen
    for li, (cl, ta, tb) in enumerate(lines):
        i0, i1 = int(ta * n), min(int(tb * n), n - 1)
        sa_ = math.sqrt(max(0.0, 1.0 - cl * cl)); pts = []
        for i in range(i0, i1 + 1):
            p_, B_, N2, w, th = frames[i]
            q = p_ + B_ * (w * cl) + N2 * (th * sa_ - curl * w * cl * cl + 0.0030)
            s_ = (i - i0) / max(1, i1 - i0)
            pts.append((q, 0.0042 * max(0.15, math.sin(math.pi * s_)) ** 0.6))
        head_objs.append(cp.tube(pts, f"linie_{name}_{li}", M["HAIR_LINE"], bevres=3))
    return o

def netz(name, rows, material, closed=False, dicke=0.0, innen=None):
    """Gitterflaeche aus Punktreihen; closed = Reihen laufen rundum."""
    bm = bmesh.new(); g = [[bm.verts.new(p) for p in r] for r in rows]; n = len(g[0])
    for a_, b_ in zip(g, g[1:]):
        for k in range(n if closed else n - 1):
            q = (a_[k], a_[(k + 1) % n], b_[(k + 1) % n], b_[k])
            if len({v.co.to_tuple(5) for v in q}) > 2:
                bm.faces.new(q)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)      # Pole und Nahtkanten schliessen
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for p_ in me.polygons:
        p_.use_smooth = True
    me.materials.append(material)
    if innen:
        me.materials.append(innen)
    if dicke:
        s_ = o.modifiers.new("s", 'SOLIDIFY'); s_.thickness = dicke; s_.offset = 0
        if innen:
            s_.material_offset = 1
    return o


def stern(name, abb, hoch, quer, material, dicke, n=12, bauch=0.13):
    """Vierzackiger Stern (Wappen auf den Dorffahnen); abb(x, y) -> Punkt. bauch = wie weit die Kanten ausbauchen."""
    k = []
    for sx, sy, um in ((1, 1, 0), (-1, 1, 1), (-1, -1, 0), (1, -1, 1)):
        for i in range(n):
            t = i / n; t = 1 - t if um else t; b = 2 * t * (1 - t) * bauch
            k.append((sx * quer * ((1 - t) ** 2 + b), sy * hoch * (t * t + b)))
    return netz(name, [[abb(x * q, y * q) for x, y in k] for q in (0.0, 0.25, 0.5, 0.75, 1.0)], material, closed=True, dicke=dicke)


# === MUND, NASE, HAAR, BART ===================================================
def auf_kopf(pt, off):
    """Punkt auf die Kopfflaeche ziehen, off = Abstand nach aussen."""
    q = Vector((pt.x / RH[0], pt.y / RH[1], pt.z / RH[2])).normalized(); q = Vector((q.x * RH[0], q.y * RH[1], q.z * RH[2]))
    return q + ell_normal(q, Vector(), RH) * off


def silbern(tu):
    """Bueschel aus tu() in Silber statt in der Haarfarbe."""
    h = M["HAIR"]; M["HAIR"] = M["SILBER"]; tu(); M["HAIR"] = h


def lachen():
    """Breites offenes Lachen: Mundform, obere Zahnreihe, Zunge liegen als flache Schichten auf dem Gesicht."""
    B, Z0 = 0.150, -0.158
    oben = lambda x: Z0 + 1.35 * x * x - 0.010 * (1 - (x / B) ** 2)
    unten = lambda x: oben(x) - 0.112 * max(0.0, 1 - (x / B) ** 2) ** 0.62
    def schicht(name, f0, f1, b, off, mat):
        rows = [[Vector((x, cp.yface(x, f0(x) + (f1(x) - f0(x)) * i / 8) + off, f0(x) + (f1(x) - f0(x)) * i / 8)) for x in [b * (-1 + 2 * k / 32) for k in range(33)]] for i in range(9)]
        head_objs.append(netz(name, rows, mat, dicke=0.006))
    schicht("mund_hoehle", oben, unten, B * 0.995, 0.006, M["MOUTH"])
    schicht("mund_zaehne", lambda x: oben(x) - 0.006, lambda x: max(oben(x) - 0.046, unten(x) + 0.004), B * 0.90, 0.012, M["WHITE"])
    schicht("mund_zunge", lambda x: unten(x) + 0.040 * max(0.0, 1 - (x / 0.085) ** 2) ** 0.5 + 0.006, lambda x: unten(x) + 0.006, 0.080, 0.012, M["TONGUE"])
    for sg in (1, -1):                               # Lachfalten an den Mundwinkeln
        fp = [Vector((sg * x, cp.yface(sg * x, z) + 0.004, z)) for x, z in ((0.158, -0.092), (0.172, -0.112), (0.174, -0.136), (0.164, -0.156))]
        head_objs.append(cp.tube([(q, r) for q, r in zip(fp, (0.003, 0.0065, 0.0065, 0.003))], f"linie_lachen_{sg}", M["LASH"], bevres=3))


if LADER:
    if not MOUTH_OPEN:
        lachen()
    else:
        head_objs.append(cp.sphere("lippe", (0, cp.yface(0, -0.236) + 0.016, -0.236), 0.058, M["LIP"], scale=(1.0, 0.45, 0.36)))
    _nz = -0.064                                      # breitere, runde Nase
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.012, _nz), 1.0, M["NOSE"], scale=(0.074, 0.068, 0.056)))
    M["LOCKE_H"] = cp.mat("hair_hell", tuple(min(1.0, c * 1.65) for c in HAAR), rough=0.95)

    def kringel(name, q0, r, off, phase, dreh, mat, wdg=1.45, dick=0.036):
        """Eine Locke: flache Spirale, die nach aussen gewoelbt auf dem Kopf sitzt."""
        c = auf_kopf(q0, off); nr = ell_normal(c, Vector(), RH); a = nr.cross(Vector((0.3, 0.2, 1.0))).normalized(); b = nr.cross(a); pts = []
        for i in range(31):
            t = i / 30; w = phase + dreh * 2 * math.pi * wdg * t; rr = r * (1.0 - 0.80 * t)
            pts.append((c + a * (rr * math.cos(w)) + b * (rr * math.sin(w)) + nr * (0.050 * t - 0.030 * (1 - t) ** 3), dick * (0.45 + 0.55 * math.sin(math.pi * min(1.0, 0.12 + t * 0.95)) ** 0.7)))
        head_objs.append(cp.tube(pts, name, mat, bevres=7))

    # voller Lockenkopf: gleichmaessig verteilt ueber alles, was hinter dem Haaransatz liegt
    n_ = 150
    for i in range(n_):
        z = 1.0 - (i + 0.5) / n_ * 1.42; w = i * 2.399963; h = math.sqrt(1 - z * z); q = Vector((RH[0] * h * math.sin(w), RH[1] * h * math.cos(w), RH[2] * z))
        if -0.66 * q.y + q.z + 0.045 < (0.150 if q.y > 0.12 else 0.040) or (abs(q.x) > 0.36 and q.y > -0.17 and q.z < 0.13):      # Gesicht und Ohren frei
            continue
        voll = max(0.0, min(1.0, 0.45 + q.z / RH[2]))                       # oben mehr Fuelle als im Nacken
        kringel(f"haar_locke_{i}", q, 0.066 + 0.026 * voll + 0.012 * math.sin(i * 1.7), 0.030 + 0.075 * voll + 0.012 * math.sin(i * 2.9), i * 1.3, 1 if i % 2 else -1, M["LOCKE_H"] if i % 5 == 2 else M["HAIR"], dick=0.029 + 0.008 * voll)
    for j, (x, z, r) in enumerate(((-0.385, 0.318, 0.058), (-0.275, 0.392, 0.066), (-0.145, 0.428, 0.074), (-0.005, 0.420, 0.080), (0.135, 0.438, 0.072), (0.265, 0.398, 0.068), (0.380, 0.322, 0.058))):      # Stirnkante
        kringel(f"haar_locke_v{j}", Vector((x, 0.40, z)), r, 0.054, 0.8 + j * 1.9, 1 if j % 2 else -1, M["LOCKE_H"] if j == 4 else M["HAIR"])
    for sgn in (1, -1):                              # Koteletten vor dem Ohr
        for j, (u, z) in enumerate(((1.20, 0.165), (1.25, 0.075))):
            kringel(f"haar_locke_k{sgn}{j}", surf_pt(sgn * u, z), 0.052 - 0.008 * j, 0.022, j * 2.0, sgn, M["HAIR"], dick=0.025)
else:
    _nz = -0.078                                      # laengere, kraeftige Nase mit geradem Ruecken
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.004, _nz), 1.0, M["NOSE"], scale=(0.060, 0.082, 0.064)))
    head_objs.append(cp.tube([(Vector((0, cp.yface(0, z) + o, z)), r) for z, o, r in ((0.050, -0.006, 0.020), (0.010, 0.010, 0.028), (-0.040, 0.030, 0.036), (-0.076, 0.040, 0.040))], "nase_ruecken", M["NOSE"], bevres=8))
    SCHN = [(0.000, -0.166, 0.020), (0.040, -0.163, 0.029), (0.088, -0.174, 0.031), (0.132, -0.198, 0.027), (0.164, -0.232, 0.022), (0.182, -0.268, 0.015)]
    for sgn in (1, -1):
        head_objs.append(cp.tube([(Vector((sgn * x, cp.yface(sgn * x, z) + 0.010 - 0.05 * x, z)), r) for x, z, r in SCHN], f"schnauzer_{'R' if sgn > 0 else 'L'}0", M["HAIR"], bevres=8))
    if not MOUTH_OPEN:
        pass
    head_objs.append(cp.sphere("lippe", (0, cp.yface(0, -0.226) + 0.014, -0.226), 0.070, M["LIP"], scale=(1.0, 0.44, 0.36)))

    def wange(u):
        return -0.310 + 0.270 * min(1.0, abs(u) / 1.05) ** 2.1

    # gepflegter, kurz geschnittener Vollbart; silberne Straehnen am Kinn
    for lage, (us, lg, w0, o1) in enumerate((((1.05, 0.84, 0.62, 0.41), 0.150, 0.104, 0.026), ((0.94, 0.73, 0.51, 0.30), 0.105, 0.074, 0.036))):
        for j, u in enumerate(us):
            for sgn in (1, -1):
                bueschel(f"bart_backe_{lage}{j}_{'R' if sgn > 0 else 'L'}", sgn * u, wange(u) + 0.024, sgn * (u - 0.11), max(-0.440, wange(u) - lg), w0,
                         th0=0.028, off0=0.003 + 0.006 * lage, off1=o1, sway=sgn * 0.02, hl_t=0.42, ol_t=0.12, lines=((0.05, 0.25, 0.90),), teeth=2)
    silbern(lambda: [bueschel(f"bart_kinn_{j}", u0, -0.292, u1, z1, w0, th0=0.040, off0=0.010, off1=o1, hl_t=9.0, ol_t=0.0, lines=((0.0, 0.25, 0.92),), teeth=2)
                     for j, (u0, u1, z1, w0, o1) in enumerate(((0.17, 0.09, -0.452, 0.066, 0.046), (-0.17, -0.09, -0.452, 0.066, 0.046)))])
    bueschel("bart_kinn_2", 0.0, -0.285, 0.0, -0.478, 0.084, th0=0.046, off0=0.012, off1=0.070, hl_t=0.40, ol_t=0.0, lines=((-0.35, 0.22, 0.90), (0.35, 0.22, 0.90)), teeth=2)

    def nach_hinten(name, s0, s1, f0, f1, w0, hoch, welle=0.0, th0=0.050, spitze=1.0, **kw):
        """Straehne laeuft gewellt von der Stirn ueber den Scheitel nach hinten; s = Querlage -1..1, f = Winkel (Grad) ab vorn,
        hoch = Tolle ueber der Stirn, welle = seitliche Wellen."""
        C = []
        for i in range(49):
            t = i / 48; s_ = s0 + (s1 - s0) * t + welle * math.sin(2 * math.pi * (1.25 * t + 0.05)) * min(1.0, 4 * t); f = math.radians(f0 + (f1 - f0) * t); c = math.sqrt(max(0.02, 1 - s_ * s_))
            q = Vector((RH[0] * s_, RH[1] * c * math.cos(f), RH[2] * c * math.sin(f))); nr = ell_normal(q, Vector(), RH)
            C.append((q + nr * (0.010 + hoch * math.sin(math.pi * min(1.0, 0.02 + 1.25 * t ** 0.75)) ** 0.9 + 0.030 * t * spitze + 0.012 * math.sin(4 * math.pi * t)), nr))
        strang(name, C, w0, th0, curl=0.34, **kw)

    LK = ((-0.50, 0.10, 0.90), (-0.12, 0.05, 0.95), (0.28, 0.08, 0.93), (0.62, 0.14, 0.86))
    # untere Lage: deckt Kopf und Nacken
    for j, (s0, s1, f0, f1, w, h, we) in enumerate(((-0.80, -0.66, 30, 200, 0.120, 0.040, 0.03), (0.80, 0.66, 30, 200, 0.120, 0.040, -0.03), (-0.62, -0.50, 27, 206, 0.130, 0.065, 0.04), (0.62, 0.48, 27, 206, 0.130, 0.065, -0.04),
                                                     (-0.42, -0.30, 32, 210, 0.140, 0.080, 0.04), (0.44, 0.28, 32, 210, 0.140, 0.080, -0.04), (-0.20, -0.10, 36, 212, 0.140, 0.090, 0.03), (0.22, 0.10, 36, 212, 0.140, 0.090, -0.03), (0.0, 0.0, 31, 214, 0.140, 0.100, 0.03))):
        nach_hinten(f"bueschel_scheitel_{j}", s0, s1, f0, f1, w, h, we, hl_t=0.40, ol_t=0.0, lines=LK[:3], dk_t=0.10, teeth=3, an=0.16)
    # obere Lage: geschwungene Tolle, zur linken Kopfseite gekaemmt, Spitzen loesen sich am Hinterkopf
    for j, (s0, s1, f0, f1, w, h, we) in enumerate(((0.30, -0.02, 38, 150, 0.120, 0.215, -0.05), (0.08, -0.24, 36, 158, 0.132, 0.245, -0.05), (-0.16, -0.46, 36, 152, 0.124, 0.205, -0.05), (-0.38, -0.62, 34, 146, 0.108, 0.150, -0.04), (0.50, 0.24, 36, 150, 0.108, 0.155, -0.05))):
        nach_hinten(f"bueschel_tolle_{j}", s0, s1, f0, f1, w, h, we, th0=0.066, spitze=1.6, hl_t=0.30, ol_t=0.0, lines=LK, dk_t=0.06, teeth=4, an=0.20)
    for sgn in (1, -1):
        sd = 'R' if sgn > 0 else 'L'
        silbern(lambda: [bueschel(f"bueschel_schlaefe_{sd}{j}", sgn * u0, z0, sgn * u1, z1, w, off0=0.010 + 0.006 * j, off1=o1, sway=sgn * 0.03, th0=0.026, hl_t=9.0, ol_t=0.0, lines=((0.05, 0.12, 0.90),))
                         for j, (u0, z0, u1, z1, w, o1) in enumerate(((1.10, 0.085, 1.86, 0.075, 0.050, 0.070), (1.06, 0.160, 1.98, 0.120, 0.056, 0.062), (1.02, 0.235, 2.02, 0.190, 0.054, 0.060)))]
                + [bueschel(f"bueschel_kotelett_{sd}", sgn * 1.25, 0.130, sgn * 1.25, -0.120, 0.050, off0=0.008, off1=0.018, th0=0.022, hl_t=9.0, ol_t=0.0, lines=((0.0, 0.20, 0.90),))])
        for j, (u0, z0, u1, z1, w) in enumerate(((1.04, 0.310, 2.30, 0.220, 0.092), (1.50, 0.170, 2.36, 0.060, 0.090), (1.62, 0.020, 2.40, -0.090, 0.090))):
            bueschel(f"bueschel_seite_{sd}{j}", sgn * u0, z0, sgn * u1, z1, w, off0=0.018, off1=0.070, sway=sgn * 0.05, hl_t=0.40, ol_t=0.03, lines=LK[:3], dk_t=0.14)
    for j, (u0, z1, sw) in enumerate(((2.05, -0.200, 0.04), (2.40, -0.300, 0.03), (2.76, -0.350, 0.02), (-3.14, -0.375, 0.0), (-2.76, -0.350, -0.02), (-2.40, -0.300, -0.03), (-2.05, -0.200, -0.04))):
        bueschel(f"bueschel_nacken_{j}", u0, 0.120, u0 + sw, z1, 0.125, off0=0.020, off1=0.040, flick=0.070, sway=0.05 * (-1) ** j, th0=0.040, hl_t=0.42, ol_t=0.06, lines=LK[:3], dk_t=0.26)


for o in list(head_objs):
    if o.type == 'MESH' and o.modifiers:
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=md.name)
            except Exception as e:
                print("modifier_apply skip", o.name, md.name, e)

# === OFFENER MUND (Angriff/Sieg: Kampfschrei/Jubel) ===========================
# Ersetzt die Unterlippe: dunkle Mundhoehle unter dem Schnauzer, oben Zahnreihe,
# unten Zunge. Liegt VOR Gesicht und Bart-Oberkante (Raycast von vorn), damit
# die Form sauber als ganzes Oval liest.
if MOUTH_OPEN:
    _lip = next(o for o in head_objs if o.name.startswith("lippe"))
    head_objs.remove(_lip); bpy.data.objects.remove(_lip, do_unlink=True)

    def _front_y(prefixes, x, z):
        best = -9.0
        for o in head_objs:
            if o.type != 'MESH' or not o.name.startswith(prefixes):
                continue
            mw = o.matrix_world; inv = mw.inverted()
            tr = BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices],
                                      [tuple(p.vertices) for p in o.data.polygons])
            hit = tr.ray_cast(inv @ Vector((x, 2.0, z)), (inv.to_3x3() @ Vector((0, -1, 0))).normalized())
            if hit[0] is not None:
                best = max(best, (mw @ hit[0]).y)
        return best

    # flach und in den Bart eingesetzt (Rand steckt im Bart wie Lippen),
    # nur die Vorderkappe steht ~0.018 vor -> kein aufgeklebter Knopf
    MO_Z, MO_HX, MO_HZ, MO_HY = -0.232, 0.090, 0.072, 0.028
    _yf = max(_front_y(("kopf", "bart"), x_, z_) for x_ in (-0.05, 0.0, 0.05)
              for z_ in (MO_Z - MO_HZ * 0.8, MO_Z, MO_Z + MO_HZ * 0.8))
    MO_Y = _yf - 0.010
    head_objs.append(cp.sphere("mund_hoehle", (0, MO_Y, MO_Z), 1.0, M["MOUTH"],
                               scale=(MO_HX, MO_HY, MO_HZ)))
    head_objs.append(cp.sphere("mund_zaehne", (0, MO_Y + 0.016, MO_Z + 0.046), 1.0, M["WHITE"],
                               scale=(0.068, 0.012, 0.016)))
    head_objs.append(cp.sphere("mund_zunge", (0, MO_Y + 0.016, MO_Z - 0.042), 1.0, M["TONGUE"],
                               scale=(0.056, 0.012, 0.024)))
    print(f"MUND offen: Front y {_yf:.3f} -> Hoehle y {MO_Y:.3f}")

_loc_chin = min((head.matrix_world @ v.co).z for v in head.data.vertices)
head_cz = CHIN_Z - HEAD_S * _loc_chin
HEADM = Matrix.Translation((0, 0, head_cz)) @ Matrix.Scale(HEAD_S, 4)
cp.place(head_objs, HEADM)

# === KRAGEN + KLEIDUNG (abgenommen) ===========================================
cp.build_collar(M)
if LADER:                                            # blaues Halstuch statt Schal: vorn geknotet
    _ht = cp.tube([(Vector((0.262 * math.sin(a), 0.258 * math.cos(a) + 0.014, 1.538 - 0.024 * math.cos(a) + 0.010 * math.sin(3 * a))), 0.060 + 0.008 * math.sin(5 * a))
                   for a in [2 * math.pi * k / 24 for k in range(24)]], "kragen_halstuch", M["BLUE"], bevres=10)
else:                                                # Halsberge aus Stahl mit Goldrand
    _ht = cp.tube([(Vector((0.275 * math.sin(a), 0.268 * math.cos(a) + 0.010, 1.500 - 0.020 * math.cos(a))), 0.026) for a in [2 * math.pi * k / 24 for k in range(24)]], "kragen_gold", M["GOLD"], bevres=8)
    for i_, (r_, z_) in enumerate(((0.262, 1.505), (0.248, 1.548))):
        _hs = cp.tube([(Vector((r_ * math.sin(a), (r_ - 0.006) * math.cos(a) + 0.010, z_ - 0.020 * math.cos(a))), 0.040) for a in [2 * math.pi * k / 24 for k in range(24)]], f"kragen_stahl_{i_}", M["STEEL"], bevres=8)
        _hs.data.splines[0].use_cyclic_u = True; _hs.data.use_fill_caps = False
_ht.data.splines[0].use_cyclic_u = True; _ht.data.use_fill_caps = False
if POSE == "ref":
    _sleeve_to = {"R": line_pt("R", 0.338), "L": line_pt("L", 0.338)}
else:
    # Aermel endet wie beim Referenz-Arm ~0.17 unter der Schulter, entlang
    # des Oberarms (build_outfit: Rohr bis 0.62 * sleeve_to)
    _sleeve_to = {s: SH[s] + (ELBOW[s] - SH[s]).normalized() * (0.17 / 0.62) for s in ("R", "L")}
_outfit = cp.build_outfit(M, sleeve_to=_sleeve_to, shoulders={"R": SH["R"], "L": SH["L"]})

# --- v02: Rock + Stiefel aus build_outfit ersetzen, Aermelkappen polstern -------
for _o in _outfit:
    if _o.name.startswith(("rock", "stiefel")):
        bpy.data.objects.remove(_o, do_unlink=True)
    elif _o.name.startswith("aermel_kappe"):
        _o.scale = (1.10, 1.10, 1.06)             # gepolsterte Gambeson-Schulter


def build_rock():
    """Rock mit GEWELLTEM Saum (6 Stoff-Lappen): Saumhoehe und Ausstellung
    wellen gemeinsam -> Falten nur als Silhouettenkante (ART_STYLE 2.3)."""
    evr = cp._steffen_eval(cp.TORSO_PROFILE)
    evF = cp._steffen_eval(cp.TORSO_FRONT)
    evB = cp._steffen_eval(cp.TORSO_BACK)
    Z0, NU, NR, LOBES = 0.83, 120, 20, 6
    bm = bmesh.new()
    grid = []
    for ir in range(NR):
        t = ir / (NR - 1)
        ring = []
        for iu in range(NU):
            u = 2 * math.pi * iu / NU
            w = math.cos(LOBES * u)
            hem = 0.455 - 0.024 * w
            z = Z0 + (hem - Z0) * t
            r = (cp._surf_r(evr, evF, evB, u, 0.82) + 0.028 + 0.125 * t ** 1.3
                 + 0.016 * w * t * t)
            ring.append(bm.verts.new((r * math.cos(u), r * math.sin(u), z)))
        grid.append(ring)
    for a_, b_ in zip(grid, grid[1:]):
        for iu in range(NU):
            bm.faces.new((a_[iu], b_[iu], b_[(iu + 1) % NU], a_[(iu + 1) % NU]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("rock"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("rock", me); bpy.context.collection.objects.link(o)
    for p_ in me.polygons:
        p_.use_smooth = True
    o.data.materials.append(M["BLUE"]); o.data.materials.append(M["GOLD"])
    for i_, p_ in enumerate(me.polygons):
        p_.material_index = 1 if i_ // NU >= NR - 4 else 0      # Goldsaum
    s_ = o.modifiers.new("s", 'SOLIDIFY'); s_.thickness = 0.018; s_.offset = 0
    return o


build_rock()

# v02 Hose statt nackter hautfarbener Beine (das las als Puppe/Steckfigur)
for side in ("R", "L"):
    _b = bpy.data.objects.get(f"bein_{side}")
    if _b is not None:
        _b.data.materials.clear()
        _b.data.materials.append(M["BLUE_D"])


# Klobige Stiefel: Schaft folgt der Beinachse, umgeschlagene Stulpe oben,
# grosser runder Fuss, Fussspitzen 10 Grad nach aussen, Sohle auf z=0.
TOE_OUT = 10.0 if TOE_OUT_P is None else TOE_OUT_P


def leg_pt(side, z):
    """Beinachse auf Hoehe z (inkl. Posen-Scherung)."""
    ox, oy = leg_off(side, z)
    return Vector(((1 if side == "R" else -1) * leg_x_at(z) + ox, oy, z + leg_lift(side, z)))


for side, sx in (("R", 1), ("L", -1)):
    cp.tube([(leg_pt(side, z), r) for z, r in
             ((0.07, 0.152), (0.20, 0.156), (0.30, 0.163), (0.36, 0.168))],
            f"stiefel_schaft_{side}", M["LEATH" if LADER else "STEEL"], bevres=12)
    cp.tube([(leg_pt(side, z), r) for z, r in
             ((0.335, 0.186), (0.375, 0.196), (0.415, 0.192))],
            f"stiefel_stulpe_{side}", M["LEATH_D"], bevres=12)
    _yaw = Matrix.Rotation(math.radians(-sx * TOE_OUT), 4, 'Z')
    _ax, _ay = leg_pt(side, 0.10).x, leg_pt(side, 0.10).y
    for nm, c_, rad, mat_ in (("stiefel_fuss", (0.0, 0.11, 0.088), (0.166, 0.255, 0.112), M["LEATH"]),
                              ("stiefel_sohle", (0.0, 0.115, 0.036), (0.176, 0.270, 0.040), M["LEATH_D"])):
        o_ = uv_sphere(f"{nm}_{side}", (0, 0, 0), rad, mat_, segs=40, rings=24)
        o_.matrix_world = Matrix.Translation((_ax, _ay, leg_lift(side, 0.0))) @ _yaw @ Matrix.Translation(c_)

# === FAEUSTE (Faeustlings-Faust W4) ===========================================
for side in ("R", "L"):
    fo = cp.build_grip_fist(M, pfx=f"hand{side}_")
    cp.place(fo, Matrix.Translation(FIST_C[side]) @ ROT[side].to_4x4()
             @ Matrix.Scale(HAND_S, 4))
for _o in bpy.data.objects:                          # Unterkleid statt nackter Arme
    if _o.name.startswith("arm_") and _o.data.materials:
        _o.data.materials[0] = M["SKIN" if LADER else "BLUE_D"]      # Lader: aufgekrempelt, Meister: Unterkleid

for _o in bpy.data.objects:                          # blaue Schaerpe: teilt die blaue Flaeche nicht (2.2)
    if _o.name.startswith("guertel") and _o.data.materials:
        _o.data.materials[0] = M["BLUE_D"]

# === ARMSCHIENEN an BEIDEN Unterarmen (koaxial, Archer-Bauweise) ===============
BR_T = ((0.345, arm_r_at_t(0.345) + 0.004), (0.385, 0.146), (0.440, 0.145),
        (0.495, 0.136), (0.558, 0.118))


def brac_r_at_t(t):
    for (t0, r0), (t1, r1) in zip(BR_T, BR_T[1:]):
        if t0 <= t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return BR_T[-1][1]


# Posen: dieselbe Schienenform auf den Unterarm (Ellbogen->Anker) umgelegt,
# Anfang knapp hinter dem Ellbogen; Radien/Riemen wie die Referenz.
BRP = ((0.31, 0.109), (0.375, 0.146), (0.455, 0.145), (0.535, 0.136), (0.633, 0.118),
       (0.86, FORE_R[-1][1] + 0.004))


def fore_pt(side, q):
    return ELBOW[side].lerp(ANCHOR[side], q)


def brp_r(q):
    for (q0, r0), (q1, r1) in zip(BRP, BRP[1:]):
        if q0 <= q <= q1:
            return r0 + (r1 - r0) * (q - q0) / (q1 - q0)
    return BRP[-1][1]


for side in ("R", "L"):
    if POSE == "ref":
        ch = [(line_pt(side, t), r) for t, r in BR_T]
        ch.append((Vector(ARM_CHAIN[side][-2][0]), ARM_CHAIN[side][-2][1] + 0.004))
        cp.tube(ch, f"armschiene_{side}", M["LEATH"], bevres=16)
        for tA, tB in ((0.425, 0.468),):
            cp.rod(line_pt(side, tA), line_pt(side, tB), brac_r_at_t((tA + tB) / 2) + 0.003,
                   M["LEATH_D"], f"armschiene_{side}_riemen", verts=24)
    else:
        cp.tube([(fore_pt(side, q), r) for q, r in BRP], f"armschiene_{side}", M["LEATH"], bevres=16)
        for qA, qB in ((0.440, 0.510),):
            cp.rod(fore_pt(side, qA), fore_pt(side, qB), brp_r((qA + qB) / 2) + 0.003,
                   M["LEATH_D"], f"armschiene_{side}_riemen", verts=24)

_vr, _vF = cp._steffen_eval(cp.TORSO_PROFILE), cp._steffen_eval(cp.TORSO_FRONT)


def brust_pt(x, z):
    return Vector((x, _vF(z) * math.sqrt(max(0.0, 1 - (x / _vr(z)) ** 2)) + 0.036, z))


stern("bruststern", lambda x, y: brust_pt(x, 1.150 + y), 0.165, 0.125, M["GOLD"], 0.016)


def ring(name, c, r, dick, material, a, b, n=32, ry=None):
    """Geschlossener Ring um c in der Ebene a/b."""
    o = cp.tube([(c + a * (r * math.cos(2 * math.pi * k / n)) + b * ((ry or r) * math.sin(2 * math.pi * k / n)), dick) for k in range(n)], name, material, bevres=8)
    o.data.splines[0].use_cyclic_u = True; o.data.use_fill_caps = False
    return o


def steinkugel(name, c, r, seed=0):
    """Behauene Steinkugel: leicht unregelmaessig, mit gezeichneten Kerben."""
    o = uv_sphere(name, (0, 0, 0), (r, r, r), M["STEIN"], segs=48, rings=32)
    for v in o.data.vertices:
        n = v.co.normalized(); v.co = Vector(c) + v.co * (1 + 0.030 * math.sin(5 * n.x + seed) * math.sin(4 * n.y + 2 * seed) + 0.020 * math.sin(7 * n.z + 3 * n.x))
    for j, (u, z, l_, w) in enumerate(((0.5, 0.35, 0.50, 0.5), (-0.7, -0.10, 0.42, -0.6), (1.7, 0.10, 0.45, 0.3), (2.7, 0.42, 0.48, -0.4), (-1.9, 0.30, 0.50, 0.5), (3.6, -0.15, 0.40, 0.7))):
        pts = []
        for i in range(9):
            t = i / 8 - 0.5; a_ = u + seed + l_ * t; z_ = z + w * l_ * t * 0.6 + 0.05 * math.sin(9 * t); h = math.sqrt(1 - z_ * z_)
            pts.append((Vector(c) + Vector((h * math.sin(a_), h * math.cos(a_), z_)) * (r * 1.012), 0.0085 * max(0.2, math.cos(math.pi * t * 0.9))))
        cp.tube(pts, f"linie_{name}_{j}", M["STEIN_L"], bevres=3)
    return o


X_, Y_, Z_ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
if LADER:
    # TRAGE: zwei Holme mit Stahlkappen, dazwischen haengt die Steinkugel in zwei Seilschlaufen
    # Bewegung (katapult_geruest.py): Trage in Ruhelage bauen (TF, TA), stein = Groesse der Kugel 0..1, rutsch = Kugel rollt nach vorn
    TF, TA, STEIN_G, RUTSCH = P.get("trage_faust", FIST_C), P.get("trage_achse", ACHSE["R"]), P.get("stein", 1.0), P.get("rutsch", 0.0)
    KU_R = 0.285; _d = TA; _m = (TF["R"] + TF["L"]) / 2; KU = _m + _d * (0.295 + RUTSCH) + Vector((0, 0, 0.045)); _b = abs(TF["R"].x - TF["L"].x) / 2
    for sg, sd in ((1, "R"), (-1, "L")):
        cp.tube([(TF[sd] + _d * q, 0.036) for q in (-0.235, 0.0, 0.30, 0.610)], f"trage_holm_{sd}", M["WOOD"], bevres=10)
        for q in (-0.235, 0.610):
            uv_sphere(f"trage_kappe_{sd}", TF[sd] + _d * q, (0.050, 0.050, 0.050), M["STEEL"], segs=28, rings=18)
    for j, q in enumerate((0.185, 0.405)):
        c_ = _m + _d * q; rr = math.sqrt(max(0.01, (KU_R + 0.022) ** 2 - (q - 0.295) ** 2)) * (0.45 + 0.55 * STEIN_G); pts = []
        for k in range(25):
            a_ = math.pi * k / 24; pts.append((Vector((c_.x + math.copysign(abs(math.cos(a_)) ** 0.75, math.cos(a_)) * (_b if k in (0, 24) else min(_b, rr * 1.18)), c_.y, KU.z - rr * math.sin(a_) ** 0.8 - (0.045 if k in (0, 24) else 0.0))), 0.026))
        cp.tube(pts, f"trage_seil_{j}", M["SEIL"], bevres=8)
        for sg, sd in ((1, "R"), (-1, "L")):
            ring(f"trage_wicklung_{j}_{sd}", TF[sd] + _d * q, 0.050, 0.020, M["SEIL"], X_, Z_, n=20)
    if STEIN_G > 0.02:
        steinkugel("trage_kugel", KU, KU_R * STEIN_G, 0.4)
    # Lederpolster auf der rechten Schulter, Riemen quer ueber die Brust
    for side, sx in (("R", 1),):
        ax_ = Vector((sx * 0.62, 0.0, 0.78)).normalized()
        if "arm_ruhe" in P:                          # Bewegung: das Polster geht mit dem Oberarm mit
            ax_ = Quaternion().slerp(P["arm_ruhe"].rotation_difference((ELBOW[side] - SH[side]).normalized()), 0.55) @ ax_
        R_ = Vector((0, 0, 1)).rotation_difference(ax_).to_matrix().to_4x4(); r_ = 0.226; zc = 0.050
        o = uv_sphere(f"platte_{side}_0", (0, 0, 0), (r_, r_, r_ * 0.92), M["LEATH"], segs=56, rings=36)
        bisect_keep(o, (0, 0, zc), (0, 0, 1), keep_positive=True); o.data.transform(Matrix.Translation((sx * 0.440, 0.0, 1.365)) @ R_)
        m_ = o.modifiers.new("s", 'SOLIDIFY'); m_.thickness = 0.022; m_.offset = -1
        ring(f"platte_{side}_rand", Matrix.Translation((sx * 0.440, 0.0, 1.365)) @ R_ @ Vector((0, 0, zc)), r_ * math.sqrt(1 - (zc / (r_ * 0.92)) ** 2), 0.021, M["GOLD"], R_.to_3x3() @ X_, R_.to_3x3() @ Y_)
else:
    for side, sx in (("R", 1), ("L", -1)):           # Stahlschultern mit Goldrand (wie Speerkaempfer)
        ax_ = Vector((sx * 0.62, 0.0, 0.78)).normalized()
        _ruhe = Vector((sx * 0.556, 0.0, -0.831)); _arm = (ELBOW[side] - SH[side]).normalized()
        ax_ = Quaternion().slerp(_ruhe.rotation_difference(_arm), 0.55) @ ax_
        R_ = Vector((0, 0, 1)).rotation_difference(ax_).to_matrix().to_4x4(); r_, zc = 0.228, 0.045
        o = uv_sphere(f"platte_{side}_0", (0, 0, 0), (r_, r_, r_ * 0.92), M["STEEL"], segs=56, rings=36)
        bisect_keep(o, (0, 0, zc), (0, 0, 1), keep_positive=True); o.data.transform(Matrix.Translation((sx * 0.440, 0.0, 1.365)) @ R_)
        m_ = o.modifiers.new("s", 'SOLIDIFY'); m_.thickness = 0.020; m_.offset = -1
        ring(f"platte_{side}_rand", Matrix.Translation((sx * 0.440, 0.0, 1.365)) @ R_ @ Vector((0, 0, zc)), r_ * math.sqrt(1 - (zc / (r_ * 0.92)) ** 2), 0.021, M["GOLD"], R_.to_3x3() @ X_, R_.to_3x3() @ Y_)
    # AUSLOESEHAMMER: langer Stiel, grosser Stahlkopf quer mit Goldbaendern
    # Bewegung: griff = Faust weiter oben am Stiel, hammer_ab = feste Laenge unter der Faust, hammer_quer = Kopf sitzt starr zur Faust
    _a = ACHSE["R"]; _g = FIST_C["R"] - _a * P.get("griff", 0.0); HK = _g + _a * 1.16; HB = (Y_ - _a * Y_.dot(_a)).normalized()
    if "hammer_quer" in P:
        HB = (P["hammer_quer"] - _a * P["hammer_quer"].dot(_a)).normalized()
    HS = _a.cross(HB); _u0 = P.get("hammer_ab", -(FIST_C["R"].z - 0.050) / _a.z)
    cp.tube([(_g + _a * q, 0.043) for q in (_u0, 0.0, 0.5, 1.33)], "hammer_stiel", M["WOOD"], bevres=10)
    uv_sphere("hammer_schuh", _g + _a * (_u0 + 0.010), (0.060, 0.060, 0.056), M["STEEL"], segs=28, rings=18)
    uv_sphere("hammer_knauf", _g + _a * 1.345, (0.066, 0.066, 0.056), M["GOLD"], segs=28, rings=18)
    cp.tube([(HK + HB * q, r) for q, r in ((-0.330, 0.150), (-0.305, 0.176), (-0.200, 0.180), (-0.160, 0.142), (0.160, 0.142), (0.200, 0.180), (0.305, 0.176), (0.330, 0.150))], "hammer_kopf", M["STEEL"], bevres=12)
    for q in (-0.150, 0.150):
        ring("hammer_band", HK + HB * q, 0.150, 0.026, M["GOLD"], HS, _a)
    _sr = (FIST_C["L"] - ACHSE["L"] * 0.02).lerp(ELBOW["L"].lerp(FIST_C["L"], 0.42) + Vector((0, 0, -0.010)), P.get("rolle", 0.0))      # rolle 1: haengt am Unterarm, die Hand ist frei
    for j in range(3):                               # Seilrolle in der linken Faust
        ring(f"seilrolle_{j}", _sr + Vector((-0.012 + 0.024 * (j - 1), 0.035 * (j - 1), -0.215 - 0.012 * j)), 0.190 + 0.010 * j, 0.024, M["SEIL"], Y_, Z_, n=36, ry=0.235)
