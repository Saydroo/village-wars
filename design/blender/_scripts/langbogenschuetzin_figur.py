# -*- coding: utf-8 -*-
"""LANGBOGENSCHUETZIN (Menschen-Koenigreich, Einheit `longbowman`) - Referenz-Figur (Anime-Look, ART_STYLE).

Gleicher Koerper, Kopf, Fausthaltung, Cel-Shader, Konturen und Pruefungen wie der
abgenommene Armbrustschuetze (armbrustschuetze_figur.py). Eigen (ART_STYLE 2.9):
  * FRAU, brasilianisch, um die 30: bronzefarbene Haut, haselnussbraune Augen, geschwungene Brauen,
    volle Lippen, selbstbewusstes halbes Laecheln
  * HAAR dunkles Kastanienbraun mit karamellfarbenen Locken, sehr voll, Seitenscheitel; rechts (Zughand)
    mit einer Goldspange zurueckgesteckt, links faellt es nach vorn
  * BARETT koenigsblau, schraeg, mit Goldabzeichen und langer heller Feder mit blauer Spitze (Signatur)
  * WAFFENROCK koenigsblau mit Puffschultern, Goldsaum, langer HALBUMHANG ueber der Bogenschulter
  * LANGBOGEN mannshoch (> 100 % der Koerperhoehe), zweifarbiges Eibenholz, Hornspitzen
  * HUEFTKOECHER rechts mit langen Pfeilen, Schulterriemen, Schiesshandschuh rechts

Aufruf:
  blender -b --factory-startup --python langbogenschuetzin_figur.py -- <outdir> [stage] [soft]
  stage: check | asserts | gesicht | spiel | sheet (4 Ansichten + Gesicht)
"""

import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix, Euler, Quaternion
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cartoon_parts as cp

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
assert argv, "Ausgabeordner fehlt: -- <outdir> [stage]"
OUT = argv[0]
stage = argv[1] if len(argv) >= 2 else "check"
ANIME = True                               # die Langbogenschuetzin gibt es nur im Anime-Look
# Posen (PROMPT_TEMPLATES 2 Schritt B): "pose=idle|walk|attack|victory".
# Ohne Argument entsteht unveraendert die Referenz-Figur (Sheet v01).
POSE = next((a.split("=", 1)[1] for a in argv[2:] if a.startswith("pose=")), "ref")
def _arg(n, d):
    return next((q.split("=", 1)[1] for q in argv[2:] if q.startswith(n + "=")), d)


# "soft": Posen-Kontaktpruefungen nur melden statt abbrechen (Vorschau beim
# Iterieren). Ein Sprite gilt erst als fertig, wenn alles OHNE "soft" gruen ist.
SOFT = "soft" in argv[2:]
# Bildfolgen (Export 2026-12-21): "phase=<0..1>" = Zeitpunkt im Laufzyklus
# (nur pose=walk; 0 = abgenommene Laufpose), "key=<n>" = Schluesselbild der
# Angriffsfolge (nur pose=attack; 0 = abgenommenes Ausholen), "rahmen=<json>" =
# fester Bildausschnitt je Facing (Stufe clip), "res=<px>" = Bildgroesse.
PHASE = next((float(a.split("=", 1)[1]) for a in argv[2:] if a.startswith("phase=")), None)
KEY = next((int(a.split("=", 1)[1]) for a in argv[2:] if a.startswith("key=")), 0)
RAHMEN = next((a.split("=", 1)[1] for a in argv[2:] if a.startswith("rahmen=")), None)
RES = next((int(a.split("=", 1)[1]) for a in argv[2:] if a.startswith("res=")), 512)
assert PHASE is None or POSE == "walk", "phase= nur mit pose=walk"
assert KEY == 0 or POSE == "attack", "key= nur mit pose=attack"


def must(cond, msg):
    if not cond:
        if SOFT:
            print("WARNUNG (soft):", msg)
        else:
            raise AssertionError(msg)
os.makedirs(OUT, exist_ok=True)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
cp.COL_HAIR = (0.088, 0.030, 0.015)          # dunkles Kastanienbraun
cp.COL_SKIN = (0.500, 0.238, 0.112)          # Bronze
M = cp.make_materials()
# Stahl #A9AEB6 (linear), matt — kein Chrom (ART_STYLE 2.3)
# matt (ART_STYLE 2.3: kein Chrom) -> wenig Metallic, damit die weisse Welt
# nicht als Chromspiegelung auf Kuppel/Klinge erscheint
if ANIME:
    # v07: Kalotte/Nacken sind nur noch dunkle Fuellung UNTER den Buescheln ->
    # Luecken zwischen den Buescheln lesen als Tiefe
    M["HAIR_BASE"] = cp.mat("hair_base", tuple(c * 0.62 for c in cp.COL_HAIR), rough=0.95)
    # v09 eigenes Bart-Material: Licht aus geglaetteter, nach vorn-oben
    # gebogener Normale (Attribut "bn") -> saubere Licht-/Schattenkante
    M["BEARD"] = cp.mat("beard", cp.COL_HAIR, rough=0.95)
# offener Mund (Angriff/Sieg): "line_" -> im Anime-Look flach/ungeschattet
M["MOUTH"] = cp.mat("line_mund", (0.20, 0.035, 0.030), rough=0.9)
M["TONGUE"] = cp.mat("zunge", (0.78, 0.30, 0.27), rough=0.7)
M["STEEL"] = cp.mat("steel", (0.35, 0.385, 0.43), rough=0.62, metal=0.35, spec=0.3)
M["STEEL_M"] = cp.mat("steel_matt", (0.35, 0.385, 0.43), rough=0.62, metal=0.35, spec=0.3)     # Stirnplatte: ohne Glanzfleck
M["LIP"] = cp.mat("lippe", (0.400, 0.092, 0.062), rough=0.9)
M["LIP_L"] = cp.mat("line_lippe", (0.085, 0.020, 0.016), rough=0.9)
M["FEDER"] = cp.mat("feder", (0.78, 0.72, 0.58), rough=0.95)                    # Barettfeder, Pfeilfedern
M["HORN"] = cp.mat("horn", (0.72, 0.62, 0.44), rough=0.8)                        # Bogenspitzen
M["LEATH_M"] = cp.mat("leath_matt", cp.COL_LEATHER, rough=0.9)
M["WOOD_B"] = cp.mat("wood_bogen", (0.560, 0.300, 0.080), rough=0.8)            # Eibe: honigfarben
M["WOOD_L"] = cp.mat("wood_hell", (0.780, 0.560, 0.250), rough=0.8)              # Splintholz auf dem Bogenruecken
M["STRING"] = cp.mat("sehne", (0.055, 0.045, 0.038), rough=0.8)
M["LOCKE"] = cp.mat("locke", (0.100, 0.034, 0.016), rough=0.95)                  # Ringellocken (Licht aus der Haarmasse)
M["LOCKE_2"] = cp.mat("locke_2", (0.205, 0.079, 0.029), rough=0.95)              # karamellfarbene Locken
M["HAIR_LINE_D"] = cp.mat("line_hair_d", (0.100, 0.034, 0.014), rough=0.9)
M["BLUE_L"] = cp.mat("line_blue", (0.010, 0.040, 0.145), rough=0.9)               # gezeichnete Falten
M["STEIN"] = cp.mat("line_stein", (0.050, 0.330, 0.790), rough=0.4)
M["STEEL_D"] = cp.mat("steel_d", (0.17, 0.19, 0.225), rough=0.62, metal=0.35, spec=0.3)   # Abzug, Bolzenspitze

# === KONSTANTEN (identisch zum abgenommenen Archer) ===========================
HEAD_S = 0.90
CHIN_Z = 1.57
WRIST_Z = 0.97
HAND_S = 0.98                              # v02: groessere Haende (ART_STYLE 2.1)
SH = {"R": Vector((+0.39, 0.0, 1.36)), "L": Vector((-0.39, 0.0, 1.36))}  # v02 breiter
END_R = 0.085                              # Arm-Ende im Faust-Blob (wie Archer)
BLOB_SEMI = Vector((0.130, 0.103, 0.170)) * HAND_S

# === POSE: ruhiger Wachstand (Referenz-Sheet) =================================
# Der Bogen steht neben ihr auf dem Boden, der linke Arm haelt ihn gestreckt; rechte Hand locker.
FIST_C = {"R": Vector((0.800, 0.05, 0.770)), "L": Vector((-1.060, 0.000, 1.020))}
AX_BO = Vector((-0.240, -0.100, 1.0)).normalized()                 # Bogenachse: oben leicht nach aussen
_a0 = Vector((0.050, 1.000, 0.0))                               # Holz nach VORN, Sehne nach HINTEN (Korrektur des Nutzers beim Bogenschuetzen, v10)
AUS_BO = (_a0 - AX_BO * _a0.dot(AX_BO)).normalized()            # Sehne -> Holz
N_RH = Vector((0.707, 0.707, 0.0)).normalized()                 # rechter Handruecken

# === FAUST-ORIENTIERUNG (Faeustlings-Faust W4, lokal z = Griffachse) ==========
ROT = {
    "R": cp.orient_matrix(Vector((0, 0, -1)), -N_RH, mirror=True),
    "L": cp.orient_matrix(-AX_BO, Vector((0.5, -0.866, 0.0))),
}

# === POSEN ====================================================================
# Abgeleitet vom abgenommenen Referenz-Sheet (ART_STYLE 4.2).
LU, LF = 0.28, 0.46
STRIDE = {"R": 0.0, "L": 0.0}     # Fuss-Versatz nach vorn (+y) am Boden
SPREAD = 0.0                      # Fuss-Versatz nach aussen am Boden
TOE_OUT_P = None
MOUTH_OPEN = False
LIFT = {"R": 0.0, "L": 0.0}
DZ = 0.0
POLE = {}
# WEHEN = Versatz der Lockenspitzen, WEHEN_U = Versatz von Umhang- und Rocksaum, WELLE = Phase der Falten
WEHEN, WEHEN_U, WELLE = Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0)), 0.0
YAW = 0.0
# Bogen: Laenge, Abstand Sehne -> Griff, TAU_P = Griffstelle (0 unteres Ende .. 1 oberes, None = Spitze knapp ueber dem Boden).
# NOCK = Punkt der Zughand an der Sehne (gespannt, Sehne als V), PFEIL = (Nock, Richtung) auf der Sehne, HANDPFEIL = (Nock, Richtung, Laenge) in der Hand
BO_L0, BO_D0, ZUG_RUHE, ZUG_VOLL, PFEIL_L = 2.950, 0.300, 0.300, 0.950, 1.180
BO_L, BO_D, TAU_P, NOCK, PFEIL, HANDPFEIL = BO_L0, BO_D0, None, None, None, None


def anschlag(grip, el, ca, zug, K=Matrix.Identity(3)):
    """Bogen im Anschlag, Ziel links (-x), el Grad ueber waagerecht, ca = oberes Ende nach vorn gekippt; K dreht vom Koerper- in den Brustraum.
    Rueckgabe: Schussrichtung, Bogenachse, Seite des Pfeils, Nock, Faustmitte der Zughand."""
    e = math.radians(el); aim = Vector((-math.cos(e), 0.0, math.sin(e)))
    ax = Matrix.Rotation(math.radians(ca), 3, aim) @ (Vector((0, 0, 1)) - aim * aim.z).normalized()
    lat = aim.cross(ax).normalized(); lat = -lat if lat.y < 0 else lat
    aim, ax, lat = K @ aim, K @ ax, K @ lat
    nock = grip + ax * 0.215 - aim * zug
    return aim, ax, lat, nock, nock - aim * 0.040 - ax * 0.030


def biegung(zug):
    """Gespannt biegen sich die Wurfarme: (Laenge, Abstand Sehne -> Griff) beim Auszug zug."""
    x = min(1.0, max(0.0, (zug - ZUG_RUHE) / (ZUG_VOLL - ZUG_RUHE)))
    return BO_L0 * (1 - 0.030 * x), BO_D0 + 0.130 * x


POSEN = {
    # Wache: der Bogen steht neben ihr, rechte Hand locker am Koecher vorbei
    "idle": dict(fist={"R": (0.800, 0.04, 0.780), "L": (-1.040, 0.030, 1.030)}, pole={"R": (0.6, -0.8, 0.0), "L": (-0.4, -1.0, -0.2)},
                 ax=(-0.240, -0.080, 1.0), aus=(0.050, 1.0, 0.0), tau=0.325),
    # Lauf: Bogen aufrecht in der Hand, oben nach vorn geneigt
    "walk": dict(fist={"R": (0.800, 0.10, 0.850), "L": (-0.960, 0.140, 1.120)}, pole={"R": (0.6, -0.8, 0.0), "L": (-0.5, -1.0, -0.2)},
                 ax=(-0.280, 0.260, 1.0), aus=(0.0, 1.0, 0.0), tau=0.330, stride={"R": -0.09, "L": 0.09}),
    # Angriff: quer zum Ziel (Ziel bei -x), voller Auszug
    "attack": dict(fist={"R": (0.0, 0.0, 0.0), "L": (-0.900, 0.500, 1.360)}, pole={"R": (1.0, 0.0, 0.0), "L": (-0.6, -0.5, -1.0)},
                   zug=0.95, el=14.0, ca=24.0, yaw=90.0, stride={"R": -0.08, "L": 0.10}, spread=0.12),
    # Sieg: Bogen hochgereckt, rechte Faust in den Himmel
    "victory": dict(fist={"R": (0.930, 0.14, 1.700), "L": (-1.000, 0.080, 1.330)}, pole={"R": (1.0, -0.3, -0.6), "L": (-1.0, -0.3, -0.6)},
                    ax=(-0.180, 0.0, 1.0), aus=(0.0, 1.0, 0.0), tau=0.360, mouth=True),
}
P = POSEN.get(POSE, {})
if P:
    FIST_C, POLE = {k: Vector(v) for k, v in P["fist"].items()}, {k: Vector(v) for k, v in P["pole"].items()}
    STRIDE, SPREAD, MOUTH_OPEN, YAW = P.get("stride", STRIDE), P.get("spread", 0.0), P.get("mouth", False), P.get("yaw", 0.0)
    if "zug" in P:
        AUS_BO, AX_BO, _lat, NOCK, FIST_C["R"] = anschlag(FIST_C["L"], P["el"], P["ca"], P["zug"])
        TAU_P, PFEIL, (BO_L, BO_D) = 0.45, (NOCK + _lat * 0.050, AUS_BO), biegung(P["zug"])
        ROT = {"L": cp.orient_matrix(-AX_BO, Vector((0.707, -0.707, 0.0))), "R": cp.orient_matrix(-AX_BO, -_lat, mirror=True)}
    else:
        AX_BO = Vector(P["ax"]).normalized(); _a0 = Vector(P["aus"]); AUS_BO, TAU_P = (_a0 - AX_BO * _a0.dot(AX_BO)).normalized(), P["tau"]
        ROT["L"] = cp.orient_matrix(-AX_BO, Vector((0.5, -0.866, 0.0)))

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
cp.TORSO_PROFILE = [(0.64, 0.15), (0.72, 0.28), (0.84, 0.365), (1.00, 0.395),
                    (1.20, 0.425), (1.36, 0.365), (1.50, 0.245), (1.58, 0.12)]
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
bisect_keep(haar, (0, 0, 0.010), (0, -0.70, 1), keep_positive=True)
head_objs.append(haar)
# === GESICHT: volle Lippen, selbstbewusstes halbes Laecheln =========================
M["NOSE"] = cp.mat("nose", (0.415, 0.172, 0.078), rough=0.95)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)


drop(("sklera", "iris", "glanz", "Braue_", "nase", "MundDecal", "ohr"))
LIP_Z = -0.232


def mund_z(x):
    """Mundlinie: der Winkel links im Gesicht (-x) ist weiter hochgezogen (halbes Laecheln)."""
    return -0.208 + 2.4 * x * x - 0.17 * x


head_objs.append(cp.sphere("lippe", (0, cp.yface(0, LIP_Z) + 0.002, LIP_Z), 0.066, M["LIP"], scale=(1.0, 0.34, 0.33)))
_ol = []                                             # Oberlippe: zwei flache Boegen ueber der Mundlinie
for k in range(17):
    t_ = -1 + 2 * k / 16; x_ = 0.084 * t_; z_ = mund_z(x_) + 0.010 * (1 - t_ * t_) + 0.003 * math.cos(3 * math.pi * t_)
    _ol.append((Vector((x_, cp.yface(x_, z_) + 0.004, z_)), 0.0140 * max(0.12, 1 - abs(t_) ** 2.2)))
head_objs.append(cp.tube(_ol, "lippe_oben", M["LIP"], bevres=6))
_mp = [-0.118 + 0.216 * k / 14 for k in range(15)]   # gezeichneter Mundstrich
head_objs.append(cp.tube([(Vector((x_, cp.yface(x_, mund_z(x_)) + 0.014 - 0.9 * x_ * x_, mund_z(x_))), 0.0092 * max(0.25, math.sin(math.pi * (k + 0.6) / 15.2)) ** 0.6) for k, x_ in enumerate(_mp)],
                         "linie_mund", M["LIP_L"], bevres=4))
for sgn in (1, -1):                                  # Ohren; rechts (freies Ohr) ein goldener Tropfen
    _ex = sgn * (HR * HSX - 0.012); _rot = Euler((math.radians(-12), sgn * math.radians(-14), 0)).to_matrix()
    for _o in (cp.sphere("ohr", (_ex + sgn * 0.022, -0.035, 0.010), 1.0, M["SKIN"], scale=(0.034, 0.070, 0.112)),
               cp.sphere("ohr_innen", (_ex + sgn * 0.044, -0.029, 0.006), 1.0, M["NOSE"], scale=(0.014, 0.042, 0.074))):
        for v in _o.data.vertices:
            v.co = _rot @ v.co
        head_objs.append(_o)
    head_objs.append(cp.sphere("ohr_tropfen", (sgn * 0.560, -0.010, -0.165), 1.0, M["GOLD"], scale=(0.026, 0.026, 0.050)))

# === v06 ANIME-GESICHT (nur mit Argument "anime") ============================
# Scharfe Anime-Augen: Augapfel oben schraeg abgeschnitten (innen tiefer ->
# entschlossener Blick, keine Kulleraugen), dicker Wimpernstrich mit Schwung
# am Aussenwinkel, hochovale Iris mit Verlauf + Pupille + zwei Glanzpunkte;
# schmale, spitz auslaufende Brauen; kleine Anime-Nase.
if ANIME:
    drop(("sklera", "iris", "glanz", "Braue_", "nase"))
    M["LASH"] = cp.mat("line_lash", (0.026, 0.012, 0.010), rough=0.9)
    M["IRIS_A"] = cp.mat("iris_anime", (0.50, 0.20, 0.03), rough=0.3)
    M["PUPIL"] = cp.mat("iris_pupil", (0.025, 0.010, 0.005), rough=0.3)
    M["BROW"] = cp.mat("hair_brow", tuple(c * 0.62 for c in cp.COL_HAIR), rough=0.95)
    AEX, AEZ = 0.168, 0.030
    ARX, ARY, ARZ = 0.124, 0.058, 0.130
    LID_SLOPE, LID_H = 0.13, 0.70          # Lidkante: Steigung nach aussen, Hoehe (x ARZ)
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
        head_objs.append(cp.sphere("iris", (ix, iy, iz), 1.0, M["IRIS_A"], scale=(0.074, 0.020, 0.098)))
        head_objs.append(cp.sphere("iris_pupille", (ix, iy + 0.009, iz - 0.006), 1.0, M["PUPIL"],
                                   scale=(0.036, 0.012, 0.054)))
        # Glanz: gross oben auf der Lichtseite (+x = Bild links), klein unten
        head_objs.append(cp.sphere("glanz", (ix + 0.028, iy + 0.020, iz + 0.034), 0.023, M["WHITE"]))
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
        for lx, lz, lr in ((0.056, 0.030, 0.0135),):       # geschwungener Wimpernbogen am Aussenwinkel
            p0_ = lash[-2][0]; p1_ = Vector((p0_.x + sgn * lx, 0, p0_.z + lz)); p1_.y = cp.yface(p1_.x, p1_.z) + 0.004
            head_objs.append(cp.tube([(p0_, lr), (p0_.lerp(p1_, 0.55) + Vector((0, 0.006, -0.004)), lr * 0.75), (p1_, 0.002)], f"wimper_{sd}_spitze", M["LASH"], bevres=5))
        # Brauen: schmal, innen tief und kantig, aussen spitz und hoch
        bpts = []
        for i in range(13):
            xn = -1 + 2 * i / 12
            x = sgn * (0.170 + 0.130 * xn)
            z = 0.200 - 0.008 * xn - 0.034 * xn ** 2
            r = 0.0190 * (1.0 - 0.80 * (xn + 1) / 2) + 0.004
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

    M["HAIR_LINE"] = cp.mat("line_hair", (0.165, 0.062, 0.023), rough=0.9)     # karamellfarbene Straehnenlinien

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

    def strang(name, C, w0, th0, curl=0.40, k=32, hl_t=0.45, ol_t=0.40, lines=(), dk_t=0.0, teeth=3):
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
            w = w0 * (1.0 - t) ** 0.70 * (0.95 + 0.25 * math.sin(math.pi * min(1.0, t * 1.6)))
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

    # kleine Anime-Nase
    _nz = -0.070
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.010, _nz), 1.0, M["NOSE"],
                               scale=(0.052, 0.050, 0.040)))

for v in head.data.vertices:                         # Kiefer schmaler zulaufend
    if v.co.z < 0:
        v.co.x *= 1.0 - 0.105 * min(1.0, -v.co.z / (HR * HSZ)) ** 1.4

# --- HAAR + BARETT (kopf-lokal) -------------------------------------------------------------
TU_R = (HR * HSX + 0.034, HR * HSY + 0.034, HR * HSZ + 0.034)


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


def tuch_pt(u, z, off=0.0):
    """Punkt der Tuchflaeche: u = Winkel von vorn (+x rechts), z kopf-lokal."""
    zn = max(-0.9999, min(0.999999, z / TU_R[2])); h = math.sqrt(1.0 - zn * zn)
    q = Vector((TU_R[0] * h * math.sin(u), TU_R[1] * h * math.cos(u), z))
    return q + ell_normal(q, Vector(), TU_R) * off


def kurve(pts, n):
    """Catmull-Rom durch die Stuetzpunkte."""
    P_ = [Vector(p) for p in pts]; P_ = [P_[0] * 2 - P_[1]] + P_ + [P_[-1] * 2 - P_[-2]]; r_ = []
    for i in range(n + 1):
        q = i / n * (len(P_) - 3); k = min(int(q), len(P_) - 4); t = q - k; a, b, c, d_ = P_[k:k + 4]
        r_.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d_) * t * t + (3 * b - a - 3 * c + d_) * t ** 3))
    return r_


def auf_kopf(p, off):
    """Punkt auf die Kopfflaeche ziehen, off = Abstand nach aussen."""
    q = Vector((p.x / RH[0], p.y / RH[1], p.z / RH[2])).normalized(); q = Vector((q.x * RH[0], q.y * RH[1], q.z * RH[2]))
    return q + ell_normal(q, Vector(), RH) * off


def strang_frei(name, pts, w, th, **kw):
    """Bueschel entlang freier Stuetzpunkte (kopf-lokal), Flaeche zeigt vom Kopf weg."""
    C = [(p, ell_normal(p, Vector((0, -0.02, 0.05)), RH)) for p in kurve(pts, 48)]
    return strang(name, C, w, th, **kw)




def barett_z(u):
    """Hoehe des Barettbunds: vorn ueber der Stirn, hinten tiefer, rechts (+x) etwas tiefer (schraeg aufgesetzt)."""
    return 0.262 + 0.125 * math.cos(u) - 0.045 * math.sin(u)


def locke(name, pts, r, rh, material, gang=0.235, phase=0.0, hl_t=0.42, k=24, dreh=1, linien=True):
    """Korkenzieherlocke: ein flaches Haarband (halbe Breite r) laeuft als Wendel (Radius rh) um die Mittellinie pts, Spitze laeuft aus.
    Licht kommt aus der Normale der ganzen Haarmasse (bn) -> eine saubere Schattenkante statt Flecken je Locke;
    Innenseite = zweite Schattenstufe (dk), Glanz nur aussen rund um hl_t (hd), zwei gezeichnete Straehnenlinien."""
    G = kurve(pts, 24); L_ = sum((q - p).length for p, q in zip(G, G[1:])); wdg = L_ / gang; n = max(60, int(wdg * 30))
    C = kurve(pts, n); N_ = None; M_, R_ = [], []
    for i, c in enumerate(C):
        t = i / n; T_ = (C[min(n, i + 1)] - C[max(0, i - 1)]).normalized()
        N_ = (T_.orthogonal() if N_ is None else N_ - T_ * N_.dot(T_)).normalized(); B_ = T_.cross(N_)
        a = dreh * 2 * math.pi * wdg * t + phase; rad = N_ * math.cos(a) + B_ * math.sin(a)
        M_.append(c + rad * (rh * min(1.0, 0.20 + 2.4 * t) * (1.0 - 0.35 * max(0.0, t - 0.75) / 0.25))); R_.append(rad)
    bm = bmesh.new(); L_hd = bm.verts.layers.float.new("hd"); L_dk = bm.verts.layers.float.new("dk"); rings = []; lin = {-1: [], 1: []}; nrm = []
    for i, c in enumerate(M_):
        t = i / n; Th = (M_[min(n, i + 1)] - M_[max(0, i - 1)]).normalized(); rad = (R_[i] - Th * R_[i].dot(Th)).normalized(); Q = Th.cross(rad)
        f = (0.62 + 0.38 * min(1.0, t / 0.22)) * (1.0 if t < 0.72 else max(0.06, 1 - ((t - 0.72) / 0.28) ** 1.7 * 0.94)); ring = []
        masse = (c - Vector((0.0, -0.10, -0.06))).normalized()
        for j in range(k):
            w = 2 * math.pi * j / k; cw, sw_ = math.cos(w), math.sin(w)
            v = bm.verts.new(c + rad * (0.50 * r * f * math.copysign(abs(cw) ** 0.85, cw)) + Q * (r * f * math.copysign(abs(sw_) ** 0.80, sw_)))
            v[L_hd] = 10.0 + 0.030 * max(abs(t - hl_t - 0.05 * sw_) / 0.105, (1 - cw) / 0.30); v[L_dk] = 0.5 + (-0.30 - cw) * 2.0; ring.append(v)
            nrm.append((masse * 0.80 + (rad * cw + Q * sw_) * 0.42).normalized())
        for q in (-1, 1):
            if 0.05 < t < 0.90:
                lin[q].append((c + rad * (0.50 * r * f * 0.90 + 0.002) + Q * (r * f * 0.42 * q), 0.0044 * min(1.0, (t - 0.05) / 0.10, (0.90 - t) / 0.15) + 0.0004))
        rings.append(ring)
    for a_, b_ in zip(rings, rings[1:]):
        for j in range(k):
            bm.faces.new((a_[j], a_[(j + 1) % k], b_[(j + 1) % k], b_[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p_ in me.polygons:
        p_.use_smooth = True
    at = me.attributes.new("bn", 'FLOAT_VECTOR', 'POINT')
    for i, v_ in enumerate(nrm):
        at.data[i].vector = v_
    me.materials.append(M[material]); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); head_objs.append(o)
    if linien:
        for q in (-1, 1):
            head_objs.append(cp.tube(lin[q], f"linie_{name}_{q}", M["HAIR_LINE" if material == "LOCKE" else "HAIR_LINE_D"], bevres=3))


def haengende(name, u, z_ende, off, r=0.100, rh=0.072, z0=0.05, phase=0.0, vor=0.0, seit=0.0, hell=False, dreh=1, hl_t=0.42, gang=0.275, linien=True):
    """Ringellocke, haengt vom Kopf frei nach unten; off = Fuelle, das Ende weht mit WEHEN."""
    aus = Vector((math.sin(u), math.cos(u), 0.0)); quer = Vector((math.cos(u), -math.sin(u), 0.0)) * seit; b = surf_pt(u, 0.0) + aus * off
    p = [auf_kopf(surf_pt(u, z0), off * 0.55), Vector((b.x, b.y, min(z0 - 0.14, -0.10))) + quer * 0.2,
         Vector((b.x, b.y, (z_ende + min(z0 - 0.14, -0.10)) / 2)) + aus * 0.022 + quer * 0.6 + Vector((0, vor * 0.5, 0)) + WEHEN * 0.35,
         Vector((b.x, b.y, z_ende)) - aus * 0.012 + quer + Vector((0, vor, 0)) + WEHEN]
    locke(name, p, r, rh, "LOCKE_2" if hell else "LOCKE", phase=phase, dreh=dreh, hl_t=hl_t, gang=gang, linien=linien)


# dunkle Fuellung hinter den Locken: keine Loecher zwischen Kopf, Hals und Haar
_fu = uv_sphere("bueschel_fuell", (0, -0.21, -0.135), (0.470, 0.355, 0.335), M["HAIR_BASE"], segs=48, rings=30); head_objs.append(_fu)
LN = ((-0.52, 0.06, 0.88), (-0.16, 0.03, 0.95), (0.20, 0.04, 0.93), (0.55, 0.08, 0.86))
# Ringellocken hinten: untere Reihe lang, links laenger als rechts (dort steht der Koecher); obere Reihe versetzt darueber
for j in range(9):
    du = -1.46 + 2.92 * j / 8; re = du < 0                    # du < 0 = rechte Kopfseite (+x)
    haengende(f"bueschel_locke_u{j}", math.pi + du, -0.455 + 0.030 * abs(du) ** 1.5 + (0.040 if re else 0.0) - 0.060 * (j % 2), 0.080, phase=j * 1.9, hell=j % 4 == 2, dreh=1 if j % 2 else -1, hl_t=0.55)
for j in range(8):
    du = -1.30 + 2.60 * j / 7
    haengende(f"bueschel_locke_o{j}", math.pi + du, -0.255 + 0.030 * abs(du) ** 1.5 - 0.070 * (j % 2), 0.205, z0=0.150, phase=j * 2.6 + 0.9, hell=j % 4 == 0, dreh=-1 if j % 2 else 1, hl_t=0.52)
# Deckhaar: glatte Wellen unter dem Barettbund hervor, gehen in die Ringellocken ueber
for j in range(11):
    du = -1.40 + 2.80 * j / 10; u_ = math.pi + du
    bueschel(f"bueschel_deck_{j}", u_, barett_z(u_) + 0.035, u_ + 0.10 * (-1) ** j, -0.030 - 0.045 * (j % 2), 0.150, off0=0.078, off1=0.225, flick=0.075, sway=0.09 * (-1) ** j, th0=0.060, hl_t=0.46, ol_t=0.10, lines=LN)
# links faellt das Haar vor dem Ohr nach vorn auf die Schulter
for j, (u_, ze, of_, vo, he, z0_) in enumerate(((-1.20, -0.520, 0.065, 0.070, False, 0.060), (-1.47, -0.450, 0.095, 0.040, True, 0.060), (-1.40, -0.230, 0.115, 0.040, False, 0.110))):
    haengende(f"bueschel_locke_l{j}", u_, ze, of_, phase=j * 2.1 + 0.6, vor=vo, z0=z0_, hell=he, dreh=-1, hl_t=0.45)
# rechts hinter dem freien Ohr
haengende("bueschel_locke_r0", 1.86, -0.360, 0.110, phase=0.4, dreh=1)
# Seitenscheitel: glatte Wellen von der Stirn zu beiden Seiten, rechts bis zur Spange zurueckgekaemmt
for nm_, u0, z0_, u1, z1, w_, of_, sw in (("r3", 0.24, 0.440, 0.80, 0.285, 0.080, 0.000, 0.05), ("r0", 0.34, 0.420, 1.50, 0.090, 0.098, 0.022, 0.03), ("r1", 0.30, 0.445, 1.46, 0.190, 0.100, 0.034, 0.03), ("r2", 0.52, 0.440, 1.54, 0.285, 0.095, 0.044, 0.0),
                                          ("l4", 0.26, 0.450, -0.52, 0.310, 0.076, 0.000, -0.05), ("l0", 0.25, 0.440, -0.98, 0.225, 0.088, 0.020, -0.03), ("l1", 0.12, 0.440, -1.14, 0.095, 0.100, 0.032, -0.04), ("l2", -0.20, 0.440, -1.20, -0.020, 0.108, 0.044, -0.03),
                                          ("l3", -0.52, 0.425, -1.34, -0.090, 0.104, 0.060, 0.0)):
    bueschel(f"bueschel_scheitel_{nm_}", u0, z0_, u1, z1, w_, off0=of_ * 0.75 - 0.012, off1=of_ * 1.6 + 0.012, sway=sw, th0=0.026, hl_t=0.44, ol_t=0.03, lines=((-0.30, 0.10, 0.90), (0.32, 0.12, 0.86)), teeth=3)
# kleine Locke an der linken Schlaefe
locke("bueschel_locke_schlaefe", [auf_kopf(surf_pt(-0.98, 0.140), 0.050), auf_kopf(surf_pt(-1.04, 0.020), 0.070), auf_kopf(surf_pt(-1.03, -0.110), 0.075)], 0.050, 0.026, "LOCKE", gang=0.120, phase=1.4, hl_t=0.5, linien=False)
# Goldspange ueber dem rechten Ohr: Bogen mit blauem Stein
_ks = [auf_kopf(surf_pt(1.30 + 0.17 * math.sin(q), 0.190 + 0.095 * math.cos(q)), 0.070) for q in [math.pi * k / 10 - math.pi * 0.95 for k in range(11)]]
head_objs.append(cp.tube([(p, 0.021) for p in _ks], "hut_spange", M["GOLD"], bevres=8))
_so = auf_kopf(surf_pt(1.20, 0.200), 0.082); _st = uv_sphere("hut_spange_stein", _so, (0.040, 0.040, 0.044), M["STEIN"], segs=24, rings=16); head_objs.append(_st)

# BARETT: weicher blauer Teller, schraeg nach rechts hinten gezogen, dunkler Bund, Goldabzeichen, Falten zum Abzeichen
NB = 90; AB_U = 0.60
bund = lambda k, dz=0.0, off=0.030: tuch_pt(2 * math.pi * k / NB, barett_z(2 * math.pi * k / NB) + dz, off)
_bm0 = Vector((0.0, -0.020, 0.262)); BLEHN = Vector((0.115, -0.100, -0.030))
teller = []
for rf, dz_, lh in ((0.985, -0.020, 0.0), (1.02, 0.010, 0.05), (1.12, 0.028, 0.18), (1.23, 0.060, 0.38), (1.300, 0.108, 0.60), (1.290, 0.164, 0.80), (1.215, 0.216, 0.94), (1.045, 0.260, 1.0), (0.780, 0.294, 1.0), (0.500, 0.320, 1.0), (0.240, 0.332, 1.0), (0.030, 0.334, 1.0)):
    ring = []
    for k in range(NB):
        a_ = 2 * math.pi * k / NB; q = bund(k) - _bm0; hinten = 0.5 - 0.5 * math.cos(a_ - AB_U)            # Stoff ist am Abzeichen gerafft und haengt gegenueber
        f_ = 1 + (0.165 * hinten - 0.055 * (1 - hinten) ** 3) * lh * (rf > 0.3); dz2 = dz_ - 0.045 * (1 - hinten) ** 3 * lh * min(1.0, rf / 0.9) ** 2 - 0.075 * hinten * lh * max(0.0, min(1.0, (rf - 0.45) / 0.55))
        ring.append(_bm0 + Vector((q.x * rf * f_, q.y * rf * f_, q.z * (1 - 0.55 * lh) + dz2)) + BLEHN * lh)
    teller.append(ring)
hut = [netz("hut_barett", teller, M["BLUE"], closed=True)]
_bt = BVHTree.FromPolygons([v.co.copy() for v in hut[0].data.vertices], [tuple(p.vertices) for p in hut[0].data.polygons])


def auf_barett(u, h, off):
    """Punkt aussen auf dem Barett: Winkel u, Hoehe h ueber der Mitte."""
    aus = Vector((math.sin(u), math.cos(u), 0.0)); hit = _bt.ray_cast(_bm0 + aus * 3.0 + Vector((0, 0, h)), -aus); return hit[0] + aus * off, hit[1] if hit[1].dot(aus) > 0 else -hit[1]


_zi = uv_sphere("hut_barett_zipfel", sum(teller[-1], Vector()) / NB + Vector((0, 0, 0.020)), (0.056, 0.056, 0.046), M["BLUE_D"], segs=24, rings=14); hut.append(_zi)
_kern = uv_sphere("hut_barett_kern", sum(teller[-1], Vector()) / NB - Vector((0, 0, 0.095)), (0.200, 0.200, 0.050), M["BLUE"], segs=48, rings=20); hut.append(_kern)      # Futter: durch die Mitte schaut kein Haar
_bb = netz("hut_barett_band", [[bund(k, dz, 0.034 + 0.012 * (1 - (dz / 0.05) ** 2)) for k in range(NB)] for dz in (-0.050, -0.038, -0.022, -0.006, 0.006)], M["BLUE_D"], closed=True, dicke=0.026); hut.append(_bb)
_bg = cp.tube([(bund(k, -0.050, 0.046), 0.016) for k in range(-27, 28)], "hut_barett_band_gold", M["GOLD"], bevres=6); hut.append(_bg)      # hinten liegt das Haar darueber
_ab, _an = auf_barett(AB_U, 0.165, 0.010); _an = (_an + Vector((math.sin(AB_U), math.cos(AB_U), 0.35))).normalized()
for j, (du, h1) in enumerate(((-0.62, 0.150), (-0.42, 0.205), (0.42, 0.205), (0.62, 0.150))):       # Raffalten: gezeichnete Linien vom Abzeichen weg
    head_objs.append(cp.tube([(auf_barett(AB_U + du * q, 0.165 + (h1 - 0.165) * q ** 1.5, 0.004)[0], 0.0090 * (1 - q) + 0.0018) for q in (0.22, 0.38, 0.54, 0.70, 0.85, 1.0)], f"linie_barett_{j}", M["BLUE_L"], bevres=4))
_aq = Vector((0, 0, 1)).rotation_difference(_an).to_matrix().to_4x4()
for nm_, rr, tt, mt_, vo_ in (("hut_abzeichen", 0.102, 0.040, "GOLD", 0.006), ("hut_abzeichen_stein", 0.054, 0.030, "STEIN", 0.034)):
    o_ = uv_sphere(nm_, (0, 0, 0), (rr, rr, tt), M[mt_], segs=36, rings=16); o_.data.transform(Matrix.Translation(_ab + _an * vo_) @ _aq); hut.append(o_)
o_ = uv_sphere("glanz_abzeichen", (0, 0, 0), (0.017, 0.017, 0.010), M["WHITE"], segs=16, rings=10); o_.data.transform(Matrix.Translation(_ab + _an * 0.062 + Vector((0.016, 0, 0.018)))); hut.append(o_)


def feder(name, pts, breite, n=80):
    """Schmuckfeder: zwei Fahnenhaelften liegen wie ein flaches Dach am Kiel und sind deshalb von allen Seiten breit zu sehen.
    Vier Kerben im Rand, die Spitze ist blau."""
    C = kurve(pts, n); rows = []; kiel = []; W0 = None
    for i, c in enumerate(C):
        t = i / n; T_ = (C[min(n, i + 1)] - C[max(0, i - 1)]).normalized()
        W_ = T_.cross(Vector((0, 0, 1))); W_ = W_.normalized() if W_.length > 0.35 else W0; W0 = W_ if W0 is None else (W0 * 0.80 + W_ * 0.20).normalized()
        W_ = (W0 - T_ * W0.dot(T_)).normalized(); Nn = W_.cross(T_); Nn = -Nn if Nn.z < 0 else Nn
        b_ = breite * (0.14 + 0.86 * math.sin(math.pi * 0.5 * min(1.0, t / 0.55)) ** 1.2) * max(0.02, 1 - max(0.0, (t - 0.60) / 0.40) ** 1.7)
        kerbe = lambda ta: 1 - 0.38 * max(0.0, 1 - abs(t - ta) / 0.030)
        o1, o2 = b_ * kerbe(0.40) * kerbe(0.71), b_ * kerbe(0.29) * kerbe(0.56)
        rows.append([c + W_ * ((o1 if q > 0 else o2) * q) - Nn * (0.62 * b_ * abs(q) ** 1.3) for q in (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1)]); kiel.append(c + Nn * 0.013)
    o = netz(name, rows, M["FEDER"], dicke=0.020); o.data.materials.append(M["BLUE"])
    for i_, p_ in enumerate(o.data.polygons):
        p_.material_index = 1 if i_ // 8 >= n * 0.74 else 0
    return [o, cp.tube([(q, 0.015 * (1 - 0.6 * i / n)) for i, q in enumerate(kiel[:int(n * 0.92)])], name + "_kiel", M["GOLD"], bevres=5)]


head_objs += feder("barettfeder", [_ab + _an * 0.012, _ab + Vector((0.075, -0.040, 0.120)), _ab + Vector((0.165, -0.150, 0.235)), _ab + Vector((0.265, -0.320, 0.315)), _ab + Vector((0.350, -0.540, 0.340)), _ab + Vector((0.410, -0.770, 0.290)), _ab + Vector((0.430, -0.970, 0.165))], 0.150)
head_objs += hut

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
    drop(("lippe", "linie_mund"))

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
    MO_Z, MO_HX, MO_HZ, MO_HY = -0.236, 0.108, 0.090, 0.028
    M["MOUTH"] = cp.mat("mund_tief", (0.040, 0.005, 0.008), rough=0.95)     # deutlich dunkler als die Haut, sonst geht der Mund unter
    _yf = max(_front_y(("kopf", "bart"), x_, z_) for x_ in (-0.05, 0.0, 0.05)
              for z_ in (MO_Z - MO_HZ * 0.8, MO_Z, MO_Z + MO_HZ * 0.8))
    MO_Y = _yf - 0.010
    head_objs.append(cp.sphere("mund_hoehle", (0, MO_Y, MO_Z), 1.0, M["MOUTH"],
                               scale=(MO_HX, MO_HY, MO_HZ)))
    head_objs.append(cp.sphere("mund_zaehne", (0, MO_Y + 0.016, MO_Z + 0.058), 1.0, M["WHITE"],
                               scale=(0.074, 0.012, 0.017)))
    head_objs.append(cp.sphere("mund_zunge", (0, MO_Y + 0.016, MO_Z - 0.050), 1.0, M["TONGUE"],
                               scale=(0.056, 0.012, 0.024)))
    _lr = [(Vector((1.04 * MO_HX * math.sin(a), cp.yface(1.04 * MO_HX * math.sin(a), MO_Z + 1.04 * MO_HZ * math.cos(a)) + 0.010, MO_Z + 1.04 * MO_HZ * math.cos(a))),
            0.017 + 0.006 * max(0.0, -math.cos(a))) for a in [2 * math.pi * k / 32 for k in range(32)]]      # volle Lippen als Rand
    _lo = cp.tube(_lr, "lippe_offen", M["LIP"], bevres=8); _lo.data.splines[0].use_cyclic_u = True; _lo.data.use_fill_caps = False; head_objs.append(_lo)
    print(f"MUND offen: Front y {_yf:.3f} -> Hoehle y {MO_Y:.3f}")

_loc_chin = min((head.matrix_world @ v.co).z for v in head.data.vertices)
head_cz = CHIN_Z - HEAD_S * _loc_chin
HEADM = Matrix.Translation((0, 0, head_cz)) @ Matrix.Scale(HEAD_S, 4)
cp.place(head_objs, HEADM)

# === KRAGEN + KLEIDUNG (abgenommen) ===========================================
cp.build_collar(M)
for nm_, rr, z_, mt_ in (("kragen_steh", 0.070, 1.505, "BLUE"), ("kragen_goldrand", 0.022, 1.575, "GOLD")):
    _ht = cp.tube([(Vector((0.268 * math.sin(a), 0.262 * math.cos(a) + 0.012, z_ - 0.022 * math.cos(a))), rr) for a in [2 * math.pi * k / 32 for k in range(32)]], nm_, M[mt_], bevres=10)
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
        _o.scale = (1.32, 1.30, 1.16)             # Puffschulter


_mr, _mF, _mB = cp._steffen_eval(cp.TORSO_PROFILE), cp._steffen_eval(cp.TORSO_FRONT), cp._steffen_eval(cp.TORSO_BACK)


def rock_pt(u, t, off=0.0):
    """Waffenrock: u rundum, t 0 Taille .. 1 Saum, fuenf weiche Lappen nur an der Saumkante (ART_STYLE 2.3)."""
    w = math.cos(5 * u + 0.9 - WELLE); z = 0.83 + (0.425 - 0.026 * w - 0.83) * t
    r = cp._surf_r(_mr, _mF, _mB, u, 0.82) + 0.028 + 0.135 * t ** 1.3 + 0.018 * w * t * t + off
    return Vector((r * math.cos(u), r * math.sin(u), z)) + WEHEN_U * (0.5 * t ** 1.4)


def build_rock():
    o = netz("rock", [[rock_pt(2 * math.pi * k / 120, i / 24) for k in range(120)] for i in range(25)], M["BLUE"], closed=True, dicke=0.018)
    o.data.materials.append(M["GOLD"])
    for i_, p_ in enumerate(o.data.polygons):
        p_.material_index = 1 if i_ // 120 >= 21 else 0
    return o


build_rock()
for _n, _q0, _amp in (("rock_stick_a", 0.735, 0.030), ("rock_stick_b", 0.735, -0.030)):         # Flechtborte ueber dem Goldsaum
    _st = cp.tube([(rock_pt(2 * math.pi * k / 240, _q0 + _amp * math.sin(28 * 2 * math.pi * k / 240), 0.010), 0.0085) for k in range(240)], _n, M["GOLD"], bevres=4)
    _st.data.splines[0].use_cyclic_u = True; _st.data.use_fill_caps = False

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
    # hoher Schaft aus EINEM Stueck (Knoechelriemen und Stulpe als dunkle Reihen): saubere Kontur im Mantelspalt
    _sr = ((0.050, 0.150), (0.120, 0.154), (0.200, 0.156), (0.212, 0.167), (0.250, 0.168), (0.262, 0.159), (0.340, 0.162), (0.440, 0.168), (0.452, 0.188), (0.500, 0.193), (0.548, 0.190), (0.560, 0.165), (0.560, 0.0))
    _so = netz(f"stiefel_schaft_{side}", [[leg_pt(side, z) + Vector((r * math.cos(2 * math.pi * k / 48), r * math.sin(2 * math.pi * k / 48), 0)) for k in range(48)] for z, r in _sr], M["LEATH"], closed=True)
    _so.data.materials.append(M["LEATH_D"])
    for p_ in _so.data.polygons:
        zm = p_.center.z - leg_lift(side, 0.0); p_.material_index = 1 if 0.202 < zm < 0.260 or zm > 0.441 else 0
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
for _o in bpy.data.objects:                          # lange Aermel statt nackter Arme
    if _o.name.startswith("arm_") and _o.data.materials:
        _o.data.materials[0] = M["BLUE"]

for _o in bpy.data.objects:                          # Stiefel dunkelblau, Sohle Leder
    if _o.name.startswith(("stiefel_schaft", "stiefel_fuss")):
        for _k in range(len(_o.data.materials)):
            _o.data.materials[_k] = M["BLUE_D" if _o.name.startswith("stiefel_fuss") or _k == 0 else "GOLD"]
for _o in bpy.data.objects:                          # Schiesshandschuh an der Zughand
    if _o.name.startswith("handR_") and _o.data.materials:
        _o.data.materials[0] = M["LEATH_M"]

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
                   M["GOLD"], f"armschiene_{side}_riemen", verts=24)
    else:
        cp.tube([(fore_pt(side, q), r) for q, r in BRP], f"armschiene_{side}", M["LEATH"], bevres=16)
        for qA, qB in ((0.440, 0.510),):
            cp.rod(fore_pt(side, qA), fore_pt(side, qB), brp_r((qA + qB) / 2) + 0.003,
                   M["GOLD"], f"armschiene_{side}_riemen", verts=24)

# === LANGBOGEN (linke Faust) ====================================================
# Mannshoch, schlichtes D ohne Gegenschwung (der Bogenschuetze hat einen kurzen Recurve). AX_BO = Achse nach oben,
# AUS_BO = Sehne -> Holz; TAU_BO = Griffstelle (0 unteres Ende .. 1 oberes Ende).
GR = FIST_C["L"]
TAU_BO = (GR.z - 0.095) / AX_BO.z / BO_L if TAU_P is None else TAU_P


def bo_form(tau):
    return 1 - abs(2 * tau - 1) ** 2.1


BO_TIEF = BO_D / bo_form(TAU_BO)
BO_S0 = GR - AUS_BO * BO_D


def bogen_pt(tau, off=0.0):
    return BO_S0 + AX_BO * (BO_L * (tau - TAU_BO)) + AUS_BO * (BO_TIEF * bo_form(tau) + off)


def bogen_r(tau):
    return 0.024 + 0.026 * bo_form(tau) ** 0.8


_ta = [i / 60 for i in range(61)]
cp.tube([(bogen_pt(t), bogen_r(t)) for t in _ta], "bogen_holz", M["WOOD_B"], bevres=12)
cp.tube([(bogen_pt(t, 0.40 * bogen_r(t)), 0.80 * bogen_r(t)) for t in _ta[3:-3]], "bogen_ruecken", M["WOOD_L"], bevres=10)      # heller Splint aussen
for a_, b_ in ((0.0, 0.050), (1.0, 0.950)):              # Hornspitzen mit Goldring
    cp.tube([(bogen_pt(a_ + (b_ - a_) * q), bogen_r(a_) + 0.010 * math.sin(math.pi * min(1, q + 0.25))) for q in (0, 0.25, 0.5, 0.75, 1.0)], "bogen_horn", M["HORN"], bevres=10)
    uv_sphere("bogen_horn", bogen_pt(a_), (bogen_r(a_) + 0.006,) * 3, M["HORN"], segs=20, rings=14)
    cp.rod(bogen_pt(b_), bogen_pt(b_ + (b_ - a_) * 0.16), bogen_r(b_) + 0.014, M["GOLD"], "bogen_band", verts=24)
cp.tube([(bogen_pt(TAU_BO - 0.070 + 0.230 * q / 12), bogen_r(TAU_BO) + 0.012) for q in range(13)], "bogen_griff", M["BLUE_D"], bevres=12)   # umwickelter Griff
for t_ in (TAU_BO - 0.070, TAU_BO + 0.160):
    cp.rod(bogen_pt(t_ - 0.006), bogen_pt(t_ + 0.006), bogen_r(TAU_BO) + 0.018, M["GOLD"], "bogen_band", verts=24)
if NOCK is None:
    cp.rod(bogen_pt(0.028, -0.012), bogen_pt(0.972, -0.012), 0.0165, M["STRING"], "sehne", verts=10)
else:                                                    # gespannt: V von beiden Spitzen zur Zughand
    cp.rod(bogen_pt(0.028, -0.012), NOCK, 0.0165, M["STRING"], "sehne_u", verts=10); cp.rod(NOCK, bogen_pt(0.972, -0.012), 0.0165, M["STRING"], "sehne_o", verts=10)


def profil(name, quer, material, p=3.2, k=28):
    """Koerper aus abgerundeten Rechtecken: quer = [(Mitte, Achse a, halbe Breite, Achse b, halbe Hoehe), ...]."""
    rows = [[Vector(quer[0][0])] * k]
    for c, a, ha, b, hb in quer:
        ring = []
        for j in range(k):
            x, y = math.cos(2 * math.pi * j / k), math.sin(2 * math.pi * j / k)
            ring.append(c + a * (ha * math.copysign(abs(x) ** (2 / p), x)) + b * (hb * math.copysign(abs(y) ** (2 / p), y)))
        rows.append(ring)
    rows.append([Vector(quer[-1][0])] * k)
    return netz(name, rows, material, closed=True)


def spitze(name, a, d, laenge, r, material):
    """Vierkantige Bolzenspitze: a = Ansatz, d = Richtung."""
    e1 = d.orthogonal().normalized(); e2 = d.cross(e1)
    netz(name, [[a + d * (laenge * t) + (e1 * math.cos(2 * math.pi * k / 24) + e2 * math.sin(2 * math.pi * k / 24)) * rr for k in range(24)] for t, rr in ((0.0, 0.0), (0.0, r * 0.45), (0.28, r), (0.62, r * 0.55), (1.0, 0.0))], material, closed=True)


def federn(name, a, d, laenge, breite, e1, material):
    """Zwei gekreuzte Federn, nach hinten breiter; a = hinteres Ende, d = Flugrichtung."""
    e2 = d.cross(e1).normalized()
    for e_ in (e1, e2):
        netz(name, [[a + d * (laenge * t) + e_ * (breite * f * (1 - 0.75 * max(0.0, t - 0.15) / 0.85)) for f in (-1, -0.5, 0, 0.5, 1)] for t in (0.0, 0.15, 0.4, 0.7, 1.0)], material, dicke=0.016)


def flicken(name, ecken, abb, material, dicke, n=8):
    """Viereck aus vier Ecken (x, y), auf den Koerper gelegt."""
    a, b, c, d_ = [Vector((*e, 0)) for e in ecken]; rows = []
    for i in range(n + 1):
        l_, r_ = a.lerp(d_, i / n), b.lerp(c, i / n); rows.append([abb(*(l_.lerp(r_, k / n)).xy) for k in range(n + 1)])
    return netz(name, rows, material, dicke=dicke)


def pfeilfedern(name, a, d, laenge, breite, e1):
    federn(name, a, d, laenge, breite, e1, M["FEDER"])


def pfeil(name, nock, d, laenge=PFEIL_L):
    """Langer Pfeil mit hellen Federn: nock = hinteres Ende, d = Flugrichtung."""
    e1 = d.orthogonal().normalized(); e1 = (e1 + d.cross(e1)).normalized()
    cp.rod(nock - d * 0.030, nock + d * laenge, 0.018, M["WOOD_L"], name, verts=12)
    spitze(name + "_spitze", nock + d * (laenge - 0.020), d, 0.150, 0.046, M["STEEL_D"])
    pfeilfedern(name + "_feder", nock + d * 0.085, d, 0.200, 0.058, e1)


if PFEIL:
    pfeil("pfeil_schuss", *PFEIL)
if HANDPFEIL:
    pfeil("pfeil_hand", *HANDPFEIL)


# === HUEFTKOECHER rechts hinten: lange Pfeile mit grossen hellen Federn, haengt am Schulterriemen ===
K_AUF = Vector((-0.050, -0.150, 1.0)).normalized(); K_AB = Vector((0.580, -0.270, 0.330)); K_L = 0.500
K_AUS = Vector((0.90, -0.43, 0.0)); K_AUS = (K_AUS - K_AUF * K_AUS.dot(K_AUF)).normalized(); K_Q = K_AUF.cross(K_AUS).normalized()
profil("koecher", [(K_AB + K_AUF * s, K_Q, a, K_AUS, b) for s, a, b in ((0.0, 0.084, 0.060), (0.03, 0.098, 0.072), (K_L, 0.118, 0.086))], M["LEATH"], p=4.0)
for s0, s1, a_, b_, mt_ in ((K_L - 0.060, K_L + 0.012, 0.130, 0.098, "GOLD"), (0.015, 0.060, 0.110, 0.084, "GOLD"), (0.225, 0.275, 0.117, 0.088, "BLUE")):
    profil("koecher_rand", [(K_AB + K_AUF * s, K_Q, a_, K_AUS, b_) for s in (s0, s1)], M[mt_], p=4.0)
cp.tube([(K_AB + K_AUF * (K_L - 0.10) - K_AUS * 0.070, 0.024), (K_AB + K_AUF * (K_L - 0.03) - K_AUS * 0.130, 0.024)], "koecher_lasche", M["LEATH_D"], bevres=6)
for j, (q, h, v_) in enumerate(((-0.080, 0.330, 0.0), (0.0, 0.390, 0.018), (0.080, 0.330, 0.0))):
    a_ = K_AB + K_AUF * (K_L - 0.05) + K_Q * q + K_AUS * v_; e_ = a_ + K_AUF * h + K_Q * (q * 0.80)
    d_ = (e_ - a_).normalized(); cp.rod(a_, e_, 0.019, M["WOOD_L"], "koecher_pfeil", verts=12)
    pfeilfedern("koecher_feder", e_ + d_ * 0.010, -d_, 0.220, 0.066, (K_Q * 0.9 + K_AUS * 0.45).normalized())


# === SCHULTERRIEMEN quer ueber die Brust (linke Schulter -> Koecher rechts) + UMHANGBROSCHE ============
def brust_pt(x, z, off=0.036):
    return Vector((x, _mF(z) * math.sqrt(max(0.0, 1 - (x / _mr(z)) ** 2)) + off, z))


RI_A, RI_B = Vector((-0.255, 0, 1.420)), Vector((0.325, 0, 0.885)); _rq = Vector((RI_A.z - RI_B.z, 0, RI_B.x - RI_A.x)).normalized()
_rr = []
for i in range(31):
    c_ = RI_A.lerp(RI_B, i / 30); _rr.append([brust_pt(c_.x + _rq.x * w, c_.z + _rq.z * w, 0.046 - 0.010 * abs(w) / 0.05) for w in (-0.042, -0.021, 0.0, 0.021, 0.042)])
netz("riemen", _rr, M["LEATH"], dicke=0.020)
_sm = RI_A.lerp(RI_B, 0.62); flicken("riemen_schnalle", ((-0.052, -0.066), (0.052, -0.066), (0.052, 0.066), (-0.052, 0.066)), lambda x, y: brust_pt(_sm.x + _rq.x * x + _rq.z * y, _sm.z + _rq.z * x - _rq.x * y, 0.064), M["GOLD"], 0.020)
_bn = Vector((-0.45, 0.80, 0.40)).normalized(); _bq = Vector((0, 0, 1)).rotation_difference(_bn).to_matrix().to_4x4(); _bo = Vector((-0.262, 0.262, 1.400))
for nm_, rr, tt, mt_, vo_ in (("brosche", 0.086, 0.034, "GOLD", 0.0), ("brosche_stein", 0.044, 0.026, "STEIN", 0.024)):
    o_ = uv_sphere(nm_, (0, 0, 0), (rr, rr, tt), M[mt_], segs=32, rings=16); o_.data.transform(Matrix.Translation(_bo + _bn * vo_) @ _bq)


# === HALBUMHANG: von der Bogenschulter hinten herum bis kurz vor den Koecher, links lang, rechts kuerzer ===
UM_A0, UM_A1 = -0.900, 0.470


def umhang_pt(q, b):
    """q 0 links .. 1 rechts, b 0 oben .. 1 Saum; WEHEN_U zieht das untere Ende, WELLE laesst es flattern."""
    a = UM_A0 + (UM_A1 - UM_A0) * q; f = math.radians(-90.0 + 66.0 * a); e = b ** 1.25; rx, ry = 0.42 + 0.27 * e, 0.365 + 0.36 * e
    falte = (0.012 + 0.060 * e) * math.cos(a * 15.0 - WELLE) + 0.026 * e * math.sin(5.0 * b - WELLE); lang = 1.150 - 0.260 * q ** 1.4
    return Vector(((rx + falte) * math.cos(f), (ry + falte) * math.sin(f), 1.47 - lang * b - 0.026 * b * math.cos(a * 15.0))) + WEHEN_U * (0.9 * e)


NQ, NT = 72, 36
_um = netz("umhang", [[umhang_pt(k / NQ, i / NT) for k in range(NQ + 1)] for i in range(NT + 1)], M["BLUE"], dicke=0.022); _um.data.materials.append(M["GOLD"])
for i_, p_ in enumerate(_um.data.polygons):
    p_.material_index = 1 if i_ // NQ >= NT - 2 or i_ % NQ >= NQ - 2 or i_ % NQ < 2 else 0

# Goldband am Ende der Puffschulter
for side in ("R", "L"):
    a_, b_ = SH[side], _sleeve_to[side]; u_ = (b_ - a_).normalized()
    cp.rod(a_.lerp(b_, 0.62) - u_ * 0.022, a_.lerp(b_, 0.62) + u_ * 0.016, 0.137, M["GOLD"], f"aermel_band_{side}", verts=32)


# === GUERTELTASCHE links + goldene Kragenknoepfe ==================================
_gp = Vector((-0.300, 0.285, 0.800)); _ga = Vector((-0.62, 0.78, 0.0)).normalized(); _gq = Vector((0, 0, 1)).cross(_ga).normalized()
profil("guertel_tasche", [(_gp + Vector((0, 0, z_)), _gq, a_, _ga, b_) for z_, a_, b_ in ((-0.165, 0.060, 0.040), (-0.150, 0.080, 0.056), (-0.030, 0.086, 0.060), (0.0, 0.080, 0.052))], M["LEATH"], p=4.0)
profil("guertel_tasche_klappe", [(_gp + Vector((0, 0, z_)) + _ga * 0.010, _gq, a_, _ga, b_) for z_, a_, b_ in ((-0.080, 0.050, 0.058), (-0.055, 0.088, 0.064), (0.004, 0.090, 0.062), (0.014, 0.084, 0.052))], M["LEATH_D"], p=4.0)
uv_sphere("guertel_tasche_knopf", _gp + _ga * 0.074 + Vector((0, 0, -0.078)), (0.020, 0.020, 0.020), M["GOLD"], segs=20, rings=12)

# === MESSUNG + ASSERTS ========================================================
dg = bpy.context.evaluated_depsgraph_get()


def obj_pts(prefixes):
    pts = []
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE', 'SURFACE') and o.name.startswith(prefixes):
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            pts += [o.matrix_world @ v.co for v in me.vertices]
            ev.to_mesh_clear()
    return pts


def bvh_of(prefixes):
    verts, polys = [], []
    for o in bpy.data.objects:
        if o.type in ('MESH', 'CURVE', 'SURFACE') and o.name.startswith(prefixes):
            ev = o.evaluated_get(dg)
            me = ev.to_mesh()
            base = len(verts)
            verts += [o.matrix_world @ v.co for v in me.vertices]
            polys += [[base + i for i in p.vertices] for p in me.polygons]
            ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys) if polys else None


def clearance(a_prefixes, b_prefixes):
    """Abstand A <-> B. Zuerst ein echter Flaechen-Schnitt-Test (BVH-overlap:
    schneiden sich Polygone, gilt das als Durchdringung -> negativer Wert);
    sonst der kleinste Abstand der Vertices von A zur Flaeche von B und
    umgekehrt (beide Richtungen, damit duenne Teile mit wenigen Vertices
    trotzdem erfasst werden). Vorzeichen ueber Normalen ist hier unbrauchbar
    (Kurven-Roehren/Solidify-Schalen haben gemischte Normalen)."""
    ta, tb = bvh_of(a_prefixes), bvh_of(b_prefixes)
    if ta is None or tb is None:
        return 9.0
    n_ov = len(ta.overlap(tb))
    if n_ov:
        return -0.001 * n_ov
    res = 9.0
    for P, tree in ((a_prefixes, tb), (b_prefixes, ta)):
        for p in obj_pts(P):
            hit = tree.find_nearest(p)
            if hit[0] is not None:
                res = min(res, hit[3])
    return res


FIG = ("rumpf", "bein", "arm", "schulter", "hals", "kopf", "haar", "bart", "hut",
       "kragen", "hand", "sklera", "iris", "nase", "tunika", "rock", "guertel",
       "schnalle", "aermel", "stiefel", "armschiene", "bogen", "sehne", "pfeil", "koecher", "umhang", "riemen", "brosche", "barettfeder", "bueschel", "ohr")
allp = obj_pts(FIG)                   # inkl. Waffen (Bild-Rahmung der Posen)
# Figurenhoehe OHNE Bogen und Feder (beide ragen ueber den Kopf)
_bodyp = obj_pts(tuple(p for p in FIG if p not in ("bogen", "sehne", "pfeil", "bueschel", "barettfeder")))
T = max(p.z for p in _bodyp) - min(p.z for p in _bodyp)
kopf_haut = obj_pts(("kopf",))
hut_pts = obj_pts(("hut",))
scheitel = max(p.z for p in hut_pts + kopf_haut)
kinn = min(p.z for p in kopf_haut)
kopf_h = scheitel - kinn
kopf_h_ohne = max(p.z for p in obj_pts(("kopf", "haar"))) - kinn
hut_b = max(p.x for p in hut_pts) - min(p.x for p in hut_pts)
schulter_pts = [p for p in obj_pts(("schulter", "aermel_kappe")) if p.z > 1.25]
schulter_b = max(p.x for p in schulter_pts) - min(p.x for p in schulter_pts)
print(f"FIGUR: T {T:.3f} | Kopf+Hut h {kopf_h:.3f} -> KOPFHOEHEN {T / kopf_h:.2f} "
      f"(ART_STYLE 2.0-3.0, Ziel ~2.5) | ohne Hut {T / kopf_h_ohne:.2f}")
print(f"BREITEN: Hut {hut_b:.3f} | Schulter {schulter_b:.3f} -> Hut/Schulter "
      f"{hut_b / schulter_b:.2f} (0.92-1.15)")

# --- ARM-FLUCHT (beide Arme): Arm-Anker liegt auf der Schulter->Faust-Geraden
# (Posen: auf der Ellbogen->Faust-Geraden, d. h. der Unterarm zielt in die Faust)
for side in ("R", "L"):
    a, b = ELBOW.get(side, SH[side]), FIST_C[side]
    ab = b - a
    tt = (ANCHOR[side] - a).dot(ab) / ab.length_squared
    dev = (ANCHOR[side] - (a + ab * tt)).length
    print(f"ARM-FLUCHT {side}: Anker-Abweichung von der Geraden {dev:.3f} (<= 0.02)")
    assert dev <= 0.02, f"Arm {side} aus der Flucht ({dev:.3f})"

if POSE != "ref":
    for side in ("R", "L"):
        _ue = ELBOW[side] - SH[side]; _fe = FIST_C[side] - ELBOW[side]
        _ang = math.degrees(_ue.angle(_fe))
        print(f"ELLBOGEN {side}: {tuple(round(k, 3) for k in ELBOW[side])} | Knick {_ang:.0f} Grad "
              f"| Schulter->Faust {(FIST_C[side] - SH[side]).length:.3f} (<= {LU + LF:.2f})")
        # Aermelkante: Punkte am Rohrende (weitester Abstand entlang des Oberarms)
        _u = _ue.normalized()
        _ae = obj_pts((f"aermel_{side}",))
        _pm = max((p - SH[side]).dot(_u) for p in _ae)
        k_aerm = max(((p - SH[side]) - _u * (p - SH[side]).dot(_u)).length - UPPER_R[1][1]
                     for p in _ae if (p - SH[side]).dot(_u) > _pm - 0.02)
        print(f"RADIUS-KONTINUITAET {side}: Aermelkante ueber Oberarm {k_aerm:.3f} (<= 0.045)")
        assert k_aerm <= 0.045, f"Absatz am Arm {side}"

# --- RADIUS-KONTINUITAET: Aermelkante + Armschienen-Anschluss
for side in (("R", "L") if POSE == "ref" else ()):
    _ae = obj_pts((f"aermel_{side}",))
    _ae_min = min(p.z for p in _ae)
    a, b = SH[side], FIST_C[side]
    ab = b - a

    def _axis_dist(p):
        tt = (p - a).dot(ab) / ab.length_squared
        return (p - (a + ab * tt)).length - arm_r_at_t(tt)

    k_aerm = max(_axis_dist(p) for p in _ae if p.z < _ae_min + 0.02)
    k_br_o = abs(BR_T[0][1] - (arm_r_at_t(BR_T[0][0]) + 0.004))
    print(f"RADIUS-KONTINUITAET {side}: Schiene-oben {k_br_o:.3f} (<= 0.012) | "
          f"Aermelkante ueber Arm {k_aerm:.3f} (<= 0.045)")
    assert k_br_o <= 0.012 and k_aerm <= 0.045, f"Absatz am Arm {side}"

# --- HAND-SAUM: Faust-Unterkante ueber dem Rocksaum
saum = min(p.z for p in obj_pts(("rock",)))
for side in ("R", "L"):
    hmin = min(p.z for p in obj_pts((f"hand{side}_",)))
    print(f"HAND-SAUM {side}: Faust-Unterkante {hmin:.3f} vs Saum {saum:.3f} "
          f"-> {hmin - saum:+.3f} (>= +0.03)")
    assert hmin >= saum + 0.03, f"Faust {side} zu tief"

# --- LANGBOGEN: laenger als der Koerper (mind. 100 % T), steht auf dem Boden, steckt nicht darin
_bp = obj_pts(("bogen",)); _s = [(p - GR).dot(AX_BO) for p in _bp]; bo_len = max(_s) - min(_s)
print(f"LANGBOGEN: Laenge {bo_len:.3f} = {100 * bo_len / T:.0f}% von T (>= 100%) | z {min(p.z for p in _bp):.3f}..{max(p.z for p in _bp):.3f}")
assert min(p.z for p in _bp) >= -0.005, "Bogen steckt im Boden"
_vorn = AUS_BO.y; print(f"BOGEN-RICHTUNG: Holz zeigt nach vorn {_vorn:+.2f} (>= +0.70), Sehne nach hinten")
assert _vorn >= 0.70 or NOCK, "Bogen falsch herum: Holz muss nach vorn, Sehne nach hinten"
assert bo_len >= 1.00 * T, f"Bogen zu kurz ({100 * bo_len / T:.0f}% von T)"

# --- BOGEN-FREI + SEHNE-FREI: beruehren weder Koerper noch Kleidung, Haar oder Hut; nur der Griff steckt in der Faust
KOERPER = ("arm_R", "armschiene", "aermel", "schulter", "rumpf", "tunika", "rock", "guertel", "kopf", "hut", "haar", "bein", "stiefel",
           "bueschel", "ohr", "kragen", "koecher", "umhang", "riemen", "brosche", "barettfeder")
c_bo = clearance(("bogen_holz", "bogen_ruecken", "bogen_horn", "bogen_band"), KOERPER)
c_se = clearance(("sehne",), KOERPER + ("handL_", "handR_"))
print(f"BOGEN-FREI: Holz -> Koerper {c_bo:+.3f} (>= +0.01) | Sehne -> Koerper/Faeuste {c_se:+.3f} (>= +0.01)")
if min(c_bo, c_se) < 0.01:
    for _b in KOERPER + ("handL_",):
        print("  KONTAKT", _b, round(clearance(("bogen_holz", "bogen_ruecken", "bogen_horn", "bogen_band"), (_b,)), 3), round(clearance(("sehne",), (_b,)), 3))
must(c_bo >= 0.01, f"Bogen beruehrt den Koerper ({c_bo:+.3f})")
must(c_se >= 0.01, f"Sehne beruehrt den Koerper ({c_se:+.3f})")

# --- KOECHER-FREI + UMHANG-FREI + LOCKEN-FREI + FEDER-FREI
c_ko = clearance(("koecher_rand", "koecher_pfeil", "koecher_feder"), ("arm_", "armschiene", "handR_", "aermel", "tunika", "rock", "guertel", "umhang", "bueschel"))
c_um = clearance(("umhang",), ("arm_", "armschiene", "handL_", "handR_", "stiefel", "rock", "aermel"))
c_lo = clearance(("bueschel_locke",), ("aermel", "arm_", "umhang", "brosche"))
c_fe = clearance(("barettfeder",), ("bueschel", "bogen", "sehne", "aermel"))
print(f"KOECHER-FREI: {c_ko:+.3f} (>= +0.005) | UMHANG-FREI: {c_um:+.3f} (>= +0.005) | LOCKEN-FREI: {c_lo:+.3f} (>= +0.005) | FEDER-FREI: {c_fe:+.3f} (>= +0.005)")
for _n, _a, _bs, _c in (("KOECHER", ("koecher_rand", "koecher_pfeil", "koecher_feder"), ("arm_", "armschiene", "handR_", "aermel", "tunika", "rock", "guertel", "umhang", "bueschel"), c_ko),
                        ("UMHANG", ("umhang",), ("arm_", "armschiene", "handL_", "handR_", "stiefel", "rock", "aermel"), c_um),
                        ("LOCKEN", ("bueschel_locke",), ("aermel", "arm_", "umhang", "brosche"), c_lo), ("FEDER", ("barettfeder",), ("bueschel", "bogen", "sehne", "aermel"), c_fe)):
    if _c < 0.005:
        print("  KONTAKT", _n, {_b: round(clearance(_a, (_b,)), 3) for _b in _bs})
    must(_c >= 0.005, f"{_n} beruehrt etwas ({_c:+.3f})")

# --- AUGEN-FREI + MUND-FREI in der SPIELKAMERA (30 Grad von oben) -----------
# Echte Sichtpruefung per Strahl: von jedem Gesichtsmerkmal zur Kamera. Zaehlt
# nur, was der Kopf selbst nicht ohnehin verdeckt (Rueckseite/Unterseite).
# Sicherheitsabstand: der Strahl startet MARGIN oberhalb der Brauen bzw.
# MARGIN unterhalb der Mundlinie — bleibt auch DER frei, ist Luft da.
OCC_HEAD = bvh_of(("kopf", "nase", "sklera", "iris", "haar"))
OCC_HAT = bvh_of(("hut", "barettfeder"))
OCC_BROWS = bvh_of(("Braue_",))
MARGIN = 0.02


def cam_dir(az_deg, el_up=30.0):
    az, e = math.radians(az_deg), math.radians(el_up)
    return Vector((math.sin(az) * math.cos(e), math.cos(az) * math.cos(e), math.sin(e)))


BLOCKED_AT = []          # Weltpunkte des letzten blocked()-Aufrufs (Diagnose)


def blocked(pts, tree, c, dz=0.0):
    """Anteil der (vom Kopf selbst nicht verdeckten) Punkte, deren Strahl zur
    Kamera von 'tree' getroffen wird."""
    BLOCKED_AT.clear()
    n_vis = n_blk = 0
    for p in pts:
        q = p + Vector((0, 0, dz))
        if OCC_HEAD.ray_cast(q + c * 0.004, c)[0] is not None:
            continue
        n_vis += 1
        if tree.ray_cast(q + c * 0.004, c)[0] is not None:
            n_blk += 1
            BLOCKED_AT.append(tuple(round(k, 3) for k in q))
    return n_blk, n_vis


brauen = obj_pts(("Braue_",))
augen = obj_pts(("sklera", "iris"))
if MOUTH_OPEN:
    # nur die sichtbare Vorderkappe der Mundoeffnung (vorderes Viertel der
    # Tiefe); der Rand steckt absichtlich im Bart wie Lippen
    _mp = obj_pts(("mund_hoehle",))
    _y0, _y1 = min(p.y for p in _mp), max(p.y for p in _mp)
    mund = [p for p in _mp if p.y >= _y0 + 0.75 * (_y1 - _y0)]
else:
    mund = obj_pts(("lippe",))
iris = obj_pts(("iris",))
for az in (0, 315, 45):
    c = cam_dir(az)
    bb, bv = blocked(brauen, OCC_HAT, c, dz=+MARGIN)
    ab, av = blocked(augen, OCC_HAT, c)
    mb, mv = blocked(mund, OCC_HAT, c)
    print(f"AUGEN-FREI az{az}: Brauen (+{MARGIN}) vom Hut verdeckt {bb}/{bv} | "
          f"Augen verdeckt {ab}/{av} (alle 0)")
    # IRIS-SICHTBAR: Brauen duerfen die Augen anschneiden, aber nicht schliessen
    ib, iv = blocked(iris, OCC_BROWS, c)
    print(f"IRIS-SICHTBAR az{az}: von den Brauen verdeckt {ib}/{iv} = {100*ib/max(iv,1):.0f}% (<= 40%)")
    assert iv > 0 and ib / iv <= 0.40, f"Brauen verdecken die Iris zu stark (az{az})"
    assert bv > 0 and av > 0 and mv > 0, f"Gesicht aus az{az} nicht sichtbar?"
    assert bb == 0 and ab == 0, f"Barett verdeckt Brauen/Augen (az{az})"
    assert mb == 0, f"Barett verdeckt den Mund (az{az})"
    if ANIME:
        OCC_BANGS = bvh_of(("bueschel_",))
        pb, pv = blocked(brauen, OCC_BANGS, c)
        pa, pav = blocked(augen, OCC_BANGS, c)
        print(f"PONY-FREI az{az}: Brauen vom Haar verdeckt {pb}/{pv} = {100*pb/max(pv,1):.0f}% "
              f"(<= 20%) | Augen {pa}/{pav} (0)")
        assert pa == 0 and pb / max(pv, 1) <= 0.20, f"Pony verdeckt Augen/Brauen (az{az})"

if POSE != "ref":
    # --- GESICHT-FREI (Posen): Bogen, Arme, Faeuste verdecken weder
    # Augen noch Brauen; den Mund hoechstens zu 20 % (Spielkamera + Front)
    OCC_GEAR = bvh_of(("bogen", "sehne", "koecher", "hand", "arm_", "armschiene", "aermel", "schulter"))
    for az in (0, 45, 315):                              # mit YAW: Spielkamera von vorn und die Richtungen daneben
        c = cam_dir(az - (YAW - 45 if YAW else 0))
        gb, gv = blocked(brauen, OCC_GEAR, c)
        ga, gav = blocked(augen, OCC_GEAR, c)
        gm, gmv = blocked(mund, OCC_GEAR, c)
        print(f"GESICHT-FREI az{az}: Brauen {gb}/{gv} | Augen {ga}/{gav} | Mund {gm}/{gmv} "
              f"= {100 * gm / max(gmv, 1):.0f}% (0 / 0 / <= 20%)")
        must(gb == 0 and ga == 0, f"Ausruestung verdeckt Augen/Brauen (az{az})")
        must(gm / max(gmv, 1) <= 0.20, f"Ausruestung verdeckt den Mund (az{az})")
    # --- FUESSE-BODEN: beide Sohlen stehen auf z=0 (ART_STYLE 2.6)
    # Bildfolgen: Sohlen nach dem Rumpf-Wippen DZ; das Standbein (tiefere
    # Sohle) steht auf dem Boden, das Schwungbein darf abheben.
    _soles = {}
    for side in ("R", "L"):
        _soles[side] = min(p.z for p in obj_pts((f"stiefel_sohle_{side}",))) + DZ
        print(f"FUESSE-BODEN {side}: Sohle z {_soles[side]:+.3f} (Standbein -0.01..+0.005)")
        assert _soles[side] >= -0.01, f"Fuss {side} unter dem Boden"
    assert -0.01 <= min(_soles.values()) <= 0.005, "kein Fuss auf dem Boden"
    _sp = obj_pts(("bogen",))
    print(f"POSE {POSE}: Bogen z {min(p.z for p in _sp):.3f}..{max(p.z for p in _sp):.3f} | "
          f"Figur T {T:.3f} | Bild-Hoehe inkl. Waffen "
          f"{max(p.z for p in allp) - min(p.z for p in allp):.3f}")

if stage == "asserts":
    print("DONE")
    sys.stdout.flush()
    os._exit(0)

# === KAMERA / LICHT / RENDER (wie figur_check.py) =============================
cam_data = bpy.data.cameras.new("Cam"); cam_data.type = "ORTHO"
cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam
key = bpy.data.lights.new("key", 'SUN'); key.energy = 4.6; key.angle = math.radians(26)
key.color = (1.0, 0.94, 0.84)                      # v02 warmes Hauptlicht
ko = bpy.data.objects.new("key", key)
ko.rotation_euler = (math.radians(40), math.radians(8), math.radians(20))
bpy.context.collection.objects.link(ko)
fill = bpy.data.lights.new("fill", 'SUN'); fill.energy = 0.9; fill.angle = math.radians(60)
fill.color = (0.78, 0.86, 1.0)                     # v02 kuehle Schatten
fo_ = bpy.data.objects.new("fill", fill); fo_.rotation_euler = (math.radians(55), 0, math.radians(200))
bpy.context.collection.objects.link(fo_)
spec = bpy.data.lights.new("spec", 'AREA'); spec.energy = 34; spec.size = 1.6
so_ = bpy.data.objects.new("spec", spec); so_.location = (0.9, 2.2, 2.6)
so_.rotation_euler = (Vector((0, 0, 1.2)) - so_.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.collection.objects.link(so_)
world = bpy.data.worlds.new("W"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.86, 0.91, 1.0, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.30  # v02 (war 0.55 weiss)
bpy.context.scene.world = world

# --- v02 KANTENLICHT: kuehles Licht schraeg von HINTEN, relativ zur Kamera
# (in shoot() nachgefuehrt) -> Silhouette loest sich vom Grund, wirkt plastisch.
rim = bpy.data.lights.new("rim", 'SUN'); rim.energy = 2.6; rim.angle = math.radians(12)
rim.color = (0.86, 0.92, 1.0)
rim_o = bpy.data.objects.new("rim", rim); bpy.context.collection.objects.link(rim_o)


# --- v02 MATERIAL: gemalte Verschattung statt Plastik ------------------------
def stylize(mat_, sss=0.0, sheen=0.0, spec=None, rough=None, edge=0.0,
            ao_min=0.58, grad=(0.78, 1.06)):
    """Basisfarbe x AO (Ritzen/Ueberlappungen dunkler) x Hoehenverlauf (oben
    heller, unten dunkler — Blick wandert zum Kopf); optional Subsurface
    (Haut), Sheen (Stoff), Kantenlicht (Metall: streifende Flaechen heller)."""
    nt = mat_.node_tree; N = nt.nodes; L = nt.links
    b = N["Principled BSDF"]
    base = tuple(b.inputs["Base Color"].default_value)
    rgb = N.new("ShaderNodeRGB"); rgb.outputs[0].default_value = base
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.20
    mr_ao = N.new("ShaderNodeMapRange")
    mr_ao.inputs["To Min"].default_value = ao_min
    L.new(ao.outputs["AO"], mr_ao.inputs["Value"])
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs[0])
    mr_h = N.new("ShaderNodeMapRange")
    mr_h.inputs["From Max"].default_value = 2.7
    mr_h.inputs["To Min"].default_value, mr_h.inputs["To Max"].default_value = grad
    L.new(sep.outputs["Z"], mr_h.inputs["Value"])
    fac = N.new("ShaderNodeMath"); fac.operation = 'MULTIPLY'
    L.new(mr_ao.outputs["Result"], fac.inputs[0]); L.new(mr_h.outputs["Result"], fac.inputs[1])
    col = N.new("ShaderNodeVectorMath"); col.operation = 'SCALE'
    L.new(rgb.outputs[0], col.inputs[0]); L.new(fac.outputs[0], col.inputs[3])
    out = col.outputs["Vector"]
    if edge > 0:
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.45
        ef = N.new("ShaderNodeMath"); ef.operation = 'MULTIPLY'
        ef.inputs[1].default_value = edge
        L.new(lw.outputs["Facing"], ef.inputs[0])
        light = N.new("ShaderNodeVectorMath"); light.operation = 'SCALE'
        L.new(rgb.outputs[0], light.inputs[0]); light.inputs[3].default_value = 2.2
        diff = N.new("ShaderNodeVectorMath"); diff.operation = 'SUBTRACT'
        L.new(light.outputs["Vector"], diff.inputs[0]); L.new(out, diff.inputs[1])
        sc_ = N.new("ShaderNodeVectorMath"); sc_.operation = 'SCALE'
        L.new(diff.outputs["Vector"], sc_.inputs[0]); L.new(ef.outputs[0], sc_.inputs[3])
        add = N.new("ShaderNodeVectorMath"); add.operation = 'ADD'
        L.new(out, add.inputs[0]); L.new(sc_.outputs["Vector"], add.inputs[1])
        out = add.outputs["Vector"]
    L.new(out, b.inputs["Base Color"])
    ins = b.inputs
    if sss > 0 and "Subsurface Weight" in ins:
        ins["Subsurface Weight"].default_value = sss
        ins["Subsurface Scale"].default_value = 0.05
        ins["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    if sheen > 0 and "Sheen Weight" in ins:
        ins["Sheen Weight"].default_value = sheen
        ins["Sheen Roughness"].default_value = 0.45
    if spec is not None and "Specular IOR Level" in ins:
        ins["Specular IOR Level"].default_value = spec
    if rough is not None:
        ins["Roughness"].default_value = rough


stylize(M["SKIN"], sss=0.30, spec=0.22, rough=0.62)
stylize(M["NOSE"], sss=0.30, spec=0.22, rough=0.62)
stylize(M["HAIR"], spec=0.10)                       # ohne Sheen: der gab Bart/Brauen graue Raender
stylize(M["BLUE"], sheen=0.55, spec=0.05, rough=0.92)
stylize(M["BLUE_D"], sheen=0.55, spec=0.05, rough=0.92)
stylize(M["LEATH"], spec=0.24, rough=0.66)
stylize(M["LEATH_D"], spec=0.24, rough=0.66)
stylize(M["WOOD"], spec=0.10)
stylize(M["GOLD"], edge=0.45)
stylize(M["STEEL"], edge=0.35)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
try:
    cprefs = bpy.context.preferences.addons['cycles'].preferences
    for ctype in ('OPTIX', 'CUDA'):
        try:
            cprefs.compute_device_type = ctype
            break
        except Exception:
            continue
    cprefs.get_devices()
    for d_ in cprefs.devices:
        d_.use = True
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU-Setup fehlgeschlagen, CPU-Fallback:', e)
sc.cycles.samples = 110
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 780
sc.view_settings.view_transform = 'Standard'

# === v06 ANIME-LOOK (Nutzer 2026-12-20: "mehr wie ein Anime-Charakterdesign,
# also alles"). ART_STYLE 2.3: Flat Cel-Shading, max. 2 Schattenstufen +
# 1 Highlight; Konturen dick und sauber im dunklen Ton der Lokalfarbe, kein
# reines Schwarz. EEVEE, weil Cycles kein Shader-to-RGB kann.
if ANIME:
    import lib_iso
    lib_iso.setup_eevee(sc)
    sc.eevee.taa_render_samples = 64
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    for l_ in (fill, spec, rim):
        l_.energy = 0.0
    key.energy = math.pi; key.angle = math.radians(0.5); key.color = (1.0, 1.0, 1.0)
    if hasattr(key, "shadow_filter_radius"):
        key.shadow_filter_radius = 0.6          # harte, aber glatte Schattenkante
    if hasattr(key, "shadow_resolution_limit"):
        key.shadow_resolution_limit = 0.0002
    if hasattr(sc.eevee, "shadow_resolution_scale"):
        sc.eevee.shadow_resolution_scale = 1.0

    CEL_THR = 0.30            # Licht-Schwelle (0..1 bei senkrechtem Lichteinfall)
    # Schattenton = Lokalfarbe x Tint (Anime: Haut rosig, Stoff/Metall kuehl)
    CEL = {
        "skin":  dict(tint=(0.70, 0.52, 0.60), hi=0.16, hi_thr=0.55, rim=0.26, thr=0.10),
        "nose":  dict(tint=(0.70, 0.52, 0.60), hi=0.0, rim=0.20, thr=0.10),
        "lippe": dict(tint=(0.72, 0.55, 0.62), hi=0.55, hi_thr=0.50, rim=0.0, thr=0.10),
        # Haar/Bart: niedrigere Licht-Schwelle -> Bart-Vorderseite liegt im Licht,
        # Schatten nur unter Kinn/Krempe (sonst war der ganze Bart ein dunkler Block)
        "hair":  dict(tint=(0.52, 0.46, 0.58), hi=0.0, rim=0.0, band=True, thr=0.10),
        "hair_base": dict(tint=(0.60, 0.55, 0.66), hi=0.0, rim=0.0, thr=0.10),
        "locke": dict(tint=(0.52, 0.46, 0.58), hi=0.0, rim=0.0, band=True, thr=0.10, bent=True),
        "locke_2": dict(tint=(0.52, 0.44, 0.52), hi=0.0, rim=0.0, band=True, thr=0.10, bent=True),
        "horn": dict(tint=(0.66, 0.58, 0.66), hi=0.0, rim=0.0),
        "wood_bogen": dict(tint=(0.56, 0.48, 0.56), hi=0.0, rim=0.0),
        "wood_hell": dict(tint=(0.60, 0.50, 0.54), hi=0.0, rim=0.0),
        "sehne": dict(tint=(0.70, 0.66, 0.70), hi=0.0, rim=0.0),
        "beard": dict(tint=(0.52, 0.46, 0.58), hi=0.0, rim=0.0, band=True, thr=0.10, bent=True),
        "blue":  dict(tint=(0.50, 0.52, 0.78), hi=0.0, rim=0.22),
        "blue_d": dict(tint=(0.50, 0.52, 0.78), hi=0.0, rim=0.22),
        "leath": dict(tint=(0.56, 0.48, 0.56), hi=0.45, hi_thr=0.70, rim=0.10),
        "leath_d": dict(tint=(0.56, 0.48, 0.56), hi=0.45, hi_thr=0.70, rim=0.10),
        "leath_matt": dict(tint=(0.56, 0.48, 0.56), hi=0.0, rim=0.16),
        "wood":  dict(tint=(0.56, 0.48, 0.56), hi=0.30, hi_thr=0.75, rim=0.0),
        "steel": dict(tint=(0.60, 0.64, 0.82), hi=0.90, hi_thr=0.50, rim=0.0),
        "steel_matt": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.35),
        "steel_d": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.0),
        "feder": dict(tint=(0.66, 0.60, 0.70), hi=0.0, rim=0.0),
        "gold":  dict(tint=(0.70, 0.46, 0.36), hi=1.10, hi_thr=0.45, rim=0.0),
    }

    def cel(mat_, tint=(0.62, 0.58, 0.74), hi=0.0, hi_thr=0.6, rim=0.0, thr=CEL_THR, band=False,
            bent=False):
        nt = mat_.node_tree; N = nt.nodes; L = nt.links
        b = N["Principled BSDF"]
        base = Vector(b.inputs["Base Color"].default_value[:3])
        shad = Vector((base.x * tint[0], base.y * tint[1], base.z * tint[2]))
        # Licht (inkl. Schlagschatten) -> harte Stufe
        dif = N.new("ShaderNodeBsdfDiffuse")
        if bent:      # v09 Bart: Licht aus geglaetteter Normale (Attribut bn)
            an = N.new("ShaderNodeAttribute"); an.attribute_name = "bn"
            vt = N.new("ShaderNodeVectorTransform"); vt.vector_type = 'NORMAL'
            vt.convert_from = 'OBJECT'; vt.convert_to = 'WORLD'
            L.new(an.outputs["Vector"], vt.inputs[0])
            nn = N.new("ShaderNodeVectorMath"); nn.operation = 'NORMALIZE'
            L.new(vt.outputs[0], nn.inputs[0]); L.new(nn.outputs["Vector"], dif.inputs["Normal"])
        s2r = N.new("ShaderNodeShaderToRGB"); L.new(dif.outputs[0], s2r.inputs[0])
        bw = N.new("ShaderNodeRGBToBW"); L.new(s2r.outputs[0], bw.inputs[0])
        lit = N.new("ShaderNodeMath"); lit.operation = 'GREATER_THAN'
        lit.inputs[1].default_value = thr; L.new(bw.outputs[0], lit.inputs[0])
        mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        L.new(lit.outputs[0], mix.inputs["Factor"])
        mix.inputs["A"].default_value = (*shad, 1); mix.inputs["B"].default_value = (*base, 1)
        col = mix.outputs["Result"]
        # v08 zweite Schattenstufe (Haar): Attribut dk > 0.5 -> tiefer Ton
        # (Ansatz der Unterschicht, Keile zwischen Bart-Straehnen)
        if band:
            ad = N.new("ShaderNodeAttribute"); ad.attribute_name = "dk"
            dg_ = N.new("ShaderNodeMath"); dg_.operation = 'GREATER_THAN'
            dg_.inputs[1].default_value = 0.5; L.new(ad.outputs["Fac"], dg_.inputs[0])
            sh2 = shad * 0.70
            mixd = N.new("ShaderNodeMix"); mixd.data_type = 'RGBA'
            L.new(dg_.outputs[0], mixd.inputs["Factor"]); L.new(col, mixd.inputs["A"])
            mixd.inputs["B"].default_value = (*sh2, 1)
            col = mixd.outputs["Result"]
        # 1 Highlight: harte Glanzform (Haar-"Engelsring", Metall)
        if hi > 0:
            gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.30
            s2 = N.new("ShaderNodeShaderToRGB"); L.new(gl.outputs[0], s2.inputs[0])
            bw2 = N.new("ShaderNodeRGBToBW"); L.new(s2.outputs[0], bw2.inputs[0])
            hl = N.new("ShaderNodeMath"); hl.operation = 'GREATER_THAN'
            hl.inputs[1].default_value = hi_thr; L.new(bw2.outputs[0], hl.inputs[0])
            hf = N.new("ShaderNodeMath"); hf.operation = 'MULTIPLY'
            hf.inputs[1].default_value = min(1.0, hi); L.new(hl.outputs[0], hf.inputs[0])
            hc = Vector([min(1.0, c * 1.9 + 0.06) for c in base])
            mix3 = N.new("ShaderNodeMix"); mix3.data_type = 'RGBA'
            L.new(hf.outputs[0], mix3.inputs["Factor"]); L.new(col, mix3.inputs["A"])
            mix3.inputs["B"].default_value = (*hc, 1)
            col = mix3.outputs["Result"]
        # Anime-Glanzband ("Engelsring") auf den Haar-Buescheln: Attribut hd
        # (Abstand zur Bandhoehe, +10 versetzt -> Teile ohne Attribut: kein Band)
        if band:
            at = N.new("ShaderNodeAttribute"); at.attribute_name = "hd"
            sb = N.new("ShaderNodeMath"); sb.operation = 'SUBTRACT'
            sb.inputs[1].default_value = 10.0; L.new(at.outputs["Fac"], sb.inputs[0])
            ab = N.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'; L.new(sb.outputs[0], ab.inputs[0])
            lt = N.new("ShaderNodeMath"); lt.operation = 'LESS_THAN'
            lt.inputs[1].default_value = 0.030; L.new(ab.outputs[0], lt.inputs[0])
            bl = N.new("ShaderNodeMath"); bl.operation = 'MULTIPLY'
            L.new(lt.outputs[0], bl.inputs[0]); L.new(lit.outputs[0], bl.inputs[1])
            hc = Vector((0.420, 0.190, 0.075)) if mat_.name == "locke_2" else Vector((0.265, 0.105, 0.040))      # karamellfarbener Glanz
            mixb = N.new("ShaderNodeMix"); mixb.data_type = 'RGBA'
            L.new(bl.outputs[0], mixb.inputs["Factor"]); L.new(col, mixb.inputs["A"])
            mixb.inputs["B"].default_value = (*hc, 1)
            col = mixb.outputs["Result"]
        # schmales Kantenlicht nur auf der beleuchteten Seite
        if rim > 0:
            lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
            rg = N.new("ShaderNodeMath"); rg.operation = 'GREATER_THAN'
            rg.inputs[1].default_value = 0.72; L.new(lw.outputs["Facing"], rg.inputs[0])
            rl = N.new("ShaderNodeMath"); rl.operation = 'MULTIPLY'
            L.new(rg.outputs[0], rl.inputs[0]); L.new(lit.outputs[0], rl.inputs[1])
            rf = N.new("ShaderNodeMath"); rf.operation = 'MULTIPLY'
            rf.inputs[1].default_value = rim; L.new(rl.outputs[0], rf.inputs[0])
            mix4 = N.new("ShaderNodeMix"); mix4.data_type = 'RGBA'
            L.new(rf.outputs[0], mix4.inputs["Factor"]); L.new(col, mix4.inputs["A"])
            mix4.inputs["B"].default_value = (1.0, 0.97, 0.92, 1)
            col = mix4.outputs["Result"]
        em = N.new("ShaderNodeEmission"); L.new(col, em.inputs["Color"])
        L.new(em.outputs[0], N["Material Output"].inputs["Surface"])

    def flat(mat_):
        """Augenweiss/Iris/Glanz: ungeschattet (Anime-Augen sind flache Formen)."""
        nt = mat_.node_tree; N = nt.nodes
        base = N["Principled BSDF"].inputs["Base Color"].default_value
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = base
        nt.links.new(em.outputs[0], N["Material Output"].inputs["Surface"])

    def iris_grad(mat_):
        """Anime-Iris: oben dunkel, unten warm-hell (Objekt-Z), ungeschattet."""
        nt = mat_.node_tree; N = nt.nodes; L = nt.links
        tc = N.new("ShaderNodeTexCoord")
        sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sx.inputs[0])
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.07, 0.06
        L.new(sx.outputs["Z"], mr.inputs["Value"])
        rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = 'CONSTANT'
        e = rp.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0.430, 0.205, 0.048, 1)
        e[1].position, e[1].color = 0.38, (0.170, 0.070, 0.020, 1)
        e3 = e.new(0.78); e3.color = (0.036, 0.016, 0.009, 1)
        L.new(mr.outputs["Result"], rp.inputs[0])
        em = N.new("ShaderNodeEmission"); L.new(rp.outputs[0], em.inputs["Color"])
        L.new(em.outputs[0], N["Material Output"].inputs["Surface"])

    for m_ in list(bpy.data.materials):
        if not m_.use_nodes or "Principled BSDF" not in m_.node_tree.nodes:
            continue
        if m_.name == "iris_anime":
            iris_grad(m_)
        elif m_.name.startswith(("eye_white", "iris", "line")):
            flat(m_)
        else:
            cel(m_, **CEL.get(m_.name, {}))

    # --- Konturen (Inverted Hull): Huelle entlang der Normalen aufgeblasen,
    # Flaechen umgedreht, Rueckseiten-Culling -> sichtbar nur als Rand um
    # Silhouette und vor anderen Teilen. Farbe = dunkler Ton der Lokalfarbe.
    OL_W = 0.016
    OL_K = 1.0
    OL_SMALL = {"sklera": 0.006, "Braue": 0.007, "nase": 0.007, "schnauzer": 0.008,
                "lippe": 0.005, "ohr": 0.007, "bart": 0.010, "haar": 0.010, "bueschel": 0.008,
                "hut_barett_band": 0.009, "hut_abzeichen": 0.007, "barettfeder": 0.009, "brosche": 0.007, "kragen_goldrand": 0.008, "riemen": 0.008,
                "bogen_holz": 0.011, "bogen_ruecken": 0.0, "bogen_band": 0.007, "bogen_horn": 0.009, "sehne": 0.005, "aermel_band": 0.008,
                "koecher_feder": 0.008, "koecher_pfeil": 0.007, "pfeil_": 0.007, "koecher_rand": 0.009, "mund_hoehle": 0.005}
    OL_SKIP = ("glanz", "hut_barett_kern", "Braue", "iris", "ohr_innen", "nase_fluegel", "nase_ruecken", "wimper", "bartlinie", "linie_", "bogen_ruecken",
               "mund_zaehne", "mund_zunge")
    _olm = {}

    def ol_mat(src):
        key_ = src.name if src else "_none"
        if key_ not in _olm:
            if src and src.use_nodes and "Principled BSDF" in src.node_tree.nodes:
                c = Vector(src.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3])
            else:
                c = Vector((0.1, 0.06, 0.04))
            c = Vector([max(0.004, x * 0.22) for x in c])
            m = bpy.data.materials.new("OL_" + key_); m.use_nodes = True
            N = m.node_tree.nodes; N.clear()
            em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*c, 1)
            out = N.new("ShaderNodeOutputMaterial")
            m.node_tree.links.new(em.outputs[0], out.inputs["Surface"])
            m.use_backface_culling = True
            _olm[key_] = m
        return _olm[key_]

    # Anime: nur grosse Formen werfen Schlagschatten (Hutkrempe aufs Gesicht);
    # Schnauzer/Lippe/Nase/Brauen/Augen erzeugten zerrissene Flecken im Bart
    for ob in bpy.context.scene.objects:
        if ob.name.startswith(("schnauzer", "lippe", "nase", "Braue", "wimper", "sklera", "iris",
                               "glanz", "ohr", "bartlinie", "bueschel", "linie_", "mund_", "koecher_feder", "koecher_pfeil", "pfeil_", "barettfeder", "brosche", "riemen", "sehne")):
            ob.visible_shadow = False
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE')]:
        # Kopfhaar-Kalotte ohne Huelle: ihr duenner Schalenrand ergibt sonst eine
        # Saegezahn-Kontur am Haaransatz (Pony/Koteletten haben eigene Konturen)
        if ob.name.startswith(OL_SKIP) or ob.name == "haar":
            continue
        w = next((v for k_, v in OL_SMALL.items() if ob.name.startswith(k_)), OL_W) * OL_K
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        if len(me.vertices) == 0:
            continue
        me.transform(ob.matrix_world)
        bm_ = bmesh.new(); bm_.from_mesh(me)
        _olk = bm_.verts.layers.float.get("olk")
        if _olk is not None:
            bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if max(v[_olk] for v in f.verts) < 0.0],
                             context='FACES')
        if ob.matrix_world.determinant() < 0:
            bmesh.ops.reverse_faces(bm_, faces=bm_.faces)
        bm_.normal_update()
        for v in bm_.verts:
            v.co += v.normal * w
        bmesh.ops.reverse_faces(bm_, faces=bm_.faces)
        bm_.to_mesh(me); bm_.free()
        srcs = list(me.materials) or [None]
        me.materials.clear()
        for m_ in srcs:
            me.materials.append(ol_mat(m_))
        o2 = bpy.data.objects.new("OL_" + ob.name, me)
        o2.visible_shadow = False
        bpy.context.scene.collection.objects.link(o2)

d = 24.0


def shoot(target, el_deg, az_deg, path):
    el = math.radians(el_deg); az = math.radians(az_deg)
    cam.location = target + Vector((d * math.sin(el) * math.sin(az),
                                    d * math.sin(el) * math.cos(az), d * math.cos(el)))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    # v02 Licht folgt der Kamera (wie im Spiel: Licht im BILD immer von oben-
    # links): Hauptlicht von links-oben-vorn, Aufhellung von rechts, Kanten-
    # licht von hinten. dir_from(off, el) = Richtung, in die das Licht scheint,
    # wenn es von Kamera-Azimut+off und Hoehe el kommt.
    def dir_from(off_deg, el_deg):
        a_ = az + math.radians(off_deg); e_ = math.radians(el_deg)
        src = Vector((math.sin(a_) * math.cos(e_), math.cos(a_) * math.cos(e_), math.sin(e_)))
        return (-src).to_track_quat('-Z', 'Y').to_euler()
    ko.rotation_euler = dir_from(+55, 52)
    fo_.rotation_euler = dir_from(-80, 25)
    rim_o.rotation_euler = dir_from(205, 35)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


# === BILDFOLGEN-EXPORT (2026-12-21) ===========================================
# Alle Figurteile haengen an einer Wurzel: location.z = Rumpf-Wippen DZ des
# Laufzyklus, scale.x = -1 = Spiegelbild. Kamera und Licht drehen mit dem
# Azimut, gespiegelt wird nur die Figur -> Licht im Bild weiter oben-links.
# SPIEL-Facing -> (Kamera-Azimut, gespiegelt). Spiel-Konvention (combat.ts
# quantizeFacing, Manifest-Notiz, Archer-Sprites): az45 = Blick nach unten-
# links, az315 = unten-rechts, az135 = oben-rechts, az225 = oben-links. Die
# Figur (Blick +y) schaut aus Kamera az45 nach unten-RECHTS -> Spiel az315.
# Nach links schauend = Spiegelbild (wie beim Archer): so liegt der Bogen in
# ALLEN vier Richtungen auf der Kameraseite (die Posen sind dafuer entworfen).
GAME_VIEW = {45: (315, True), 135: (135, False), 225: (225, True), 315: (45, False)}
FACINGS = (45, 135, 225, 315)
if stage in ("measure", "clip"):
    _root = bpy.data.objects.new("export_root", None)
    bpy.context.collection.objects.link(_root)
    bpy.context.view_layer.update()
    for _o in list(bpy.data.objects):
        if _o.type in ('MESH', 'CURVE', 'SURFACE') and _o.parent is None:
            _o.parent = _root
            _o.matrix_parent_inverse = _root.matrix_world.inverted()
    _root.location = (0.0, 0.0, DZ)

    def set_mirror(on):
        _root.scale = (-1.0 if on else 1.0, 1.0, 1.0)
        bpy.context.view_layer.update()

    def view_axes(az_deg):
        el_, az_ = math.radians(60), math.radians(az_deg)
        Cdir = Vector((math.sin(el_) * math.sin(az_), math.sin(el_) * math.cos(az_), math.cos(el_)))
        u_ax = Vector((0, 0, 1)).cross(Cdir).normalized()
        w_ax = Cdir.cross(u_ax).normalized()
        return Cdir, u_ax, w_ax

if stage == "sheet":
    sc.render.resolution_x = sc.render.resolution_y = 768
    sc.cycles.samples = 128
    _an = {}
    for vname, az_deg in (("front", 0), ("threequarter", 315), ("side", 270), ("back", 180)):
        el_, az_ = math.radians(60), math.radians(az_deg)
        Cdir = Vector((math.sin(el_) * math.sin(az_), math.sin(el_) * math.cos(az_), math.cos(el_)))
        u_ax = Vector((0, 0, 1)).cross(Cdir).normalized(); w_ax = Cdir.cross(u_ax).normalized()
        cu = [q.dot(u_ax) for q in allp]; cw = [q.dot(w_ax) for q in allp]
        _an[vname] = (az_deg, Cdir, u_ax, w_ax, min(cu), max(cu), min(cw), max(cw))
    _w0, _w1 = min(a_[6] for a_ in _an.values()), max(a_[7] for a_ in _an.values())
    cam_data.ortho_scale = 1.10 * max(_w1 - _w0, max(a_[5] - a_[4] for a_ in _an.values()))
    print(f"ORTHO sheet: {cam_data.ortho_scale:.4f} (Figur T {T:.3f})")
    for vname, (az_deg, Cdir, u_ax, w_ax, u0_, u1_, _a, _b) in _an.items():
        target = u_ax * (u0_ + u1_) / 2 + w_ax * (_w0 + _w1) / 2 + Cdir * Cdir.dot(Vector((0, 0, T * 0.5)))
        shoot(target, 60, az_deg, os.path.join(OUT, f"sheet_{vname}.png"))
    cam_data.ortho_scale = 1.86
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.cycles.samples = 96
    shoot(Vector((0, 0, 2.14)), 72, 0, os.path.join(OUT, "sheet_FACE.png"))
elif stage == "rund":
    # Kontrolle rundum in der Spielkamera: die vier Spielrichtungen
    sc.render.resolution_x = sc.render.resolution_y = 640
    cam_data.ortho_scale = 3.90
    for az_deg in (45, 135, 225, 315):
        shoot(Vector((0, 0, T * 0.50)), 60, az_deg, os.path.join(OUT, f"rund_{az_deg}.png"))
elif stage == "gesicht":
    # Schnell-Iteration am Gesicht: Front (wie sheet_FACE) + 3/4 aus der Spielkamera
    cam_data.ortho_scale = 1.86
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.cycles.samples = 96
    shoot(Vector((0, 0, 2.10)), 72, 0, os.path.join(OUT, "gesicht_front.png"))
    shoot(Vector((0, 0, 2.10)), 60, 315, os.path.join(OUT, "gesicht_az315.png"))
    shoot(Vector((0, 0, 2.10)), 72, 270, os.path.join(OUT, "gesicht_seite.png"))
elif stage == "spiel":
    sc.render.resolution_x = sc.render.resolution_y = 768
    sc.cycles.samples = 128
    cam_data.ortho_scale = T * 1.24
    shoot(Vector((0, 0, T * 0.47)), 60, 315, os.path.join(OUT, "spiel_az315.png"))
elif stage == "pose":
    # Posen-Bild wie die Bogenschuetzen-Posen: el60, enge Rahmung (1.13 x
    # Ausdehnung inkl. Waffen); az45 + az135 = Spiel-Basisrichtungen (315/225
    # entstehen im Export per Spiegelung), az315 = Gegenansicht zur Kontrolle
    sc.render.resolution_x = sc.render.resolution_y = 768
    sc.cycles.samples = 128
    for az_deg, name_ in ((45 - YAW, 45), (135 - YAW, 135), (315 - YAW, 315)):
        el_, az_ = math.radians(60), math.radians(az_deg)
        Cdir = Vector((math.sin(el_) * math.sin(az_), math.sin(el_) * math.cos(az_), math.cos(el_)))
        u_ax = Vector((0, 0, 1)).cross(Cdir).normalized()
        w_ax = Cdir.cross(u_ax).normalized()
        cu = [p.dot(u_ax) for p in allp]; cw = [p.dot(w_ax) for p in allp]
        target = (u_ax * (max(cu) + min(cu)) / 2 + w_ax * (max(cw) + min(cw)) / 2
                  + Cdir * Cdir.dot(Vector((0, 0, T * 0.5))))
        cam_data.ortho_scale = 1.13 * max(max(cu) - min(cu), max(cw) - min(cw))
        print(f"ORTHO {POSE} az{az_deg}: {cam_data.ortho_scale:.4f} (Figur T {T:.3f})")
        shoot(target, 60, az_deg, os.path.join(OUT, f"pose_{POSE}_az{name_}.png"))
elif stage == "measure":
    # Ausdehnung je Facing in Bild-Achsen (u quer, w hoch) inkl. Waffen und
    # Spiegelung -> der Treiber bildet daraus EINEN Ausschnitt je Clip
    import json
    res_ = {"T": T, "DZ": DZ}
    for az in FACINGS:
        cam_az, mir = GAME_VIEW[az]
        set_mirror(mir)
        Cdir, u_ax, w_ax = view_axes(cam_az)
        pts = obj_pts(FIG)
        cu = [p.dot(u_ax) for p in pts]; cw = [p.dot(w_ax) for p in pts]
        res_[str(az)] = dict(umin=min(cu), umax=max(cu), wmin=min(cw), wmax=max(cw))
    with open(os.path.join(OUT, "measure.json"), "w") as f_:
        json.dump(res_, f_, indent=1)
    print("MEASURE", json.dumps(res_))
elif stage == "clip":
    # Fester Ausschnitt je Facing (aus measure.json aller Frames des Clips):
    # gleiche Kamera fuer alle Frames -> der Fusspunkt-Anker bleibt stehen
    import json
    from bpy_extras.object_utils import world_to_camera_view
    with open(RAHMEN) as f_:
        rahmen = json.load(f_)
    sc.render.resolution_x = sc.render.resolution_y = RES
    for az in FACINGS:
        cam_az, mir = GAME_VIEW[az]
        set_mirror(mir)
        Cdir, u_ax, w_ax = view_axes(cam_az)
        fr = rahmen[str(az)]
        target = u_ax * fr["cu"] + w_ax * fr["cw"] + Cdir * Cdir.dot(Vector((0, 0, T * 0.5)))
        cam_data.ortho_scale = fr["ortho"]
        shoot(target, 60, cam_az, os.path.join(OUT, f"clip_az{az}.png"))
        bpy.context.view_layer.update()
        uv = world_to_camera_view(sc, cam, Vector((0.0, 0.0, 0.0)))
        print(f"ANCHOR az{az} = [{uv.x:.4f}, {1.0 - uv.y:.4f}]")
else:
    target = Vector((0, 0, T * 0.485))
    cam_data.ortho_scale = T * 1.24
    for vname, el_deg, az_deg in (("front", 88, 0), ("side", 90, 90), ("spiel", 60, 315)):
        shoot(target, el_deg, az_deg, os.path.join(OUT, f"figur_{vname}.png"))
print("DONE")
