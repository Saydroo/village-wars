# -*- coding: utf-8 -*-
"""RITTER (Menschen-Koenigreich) - Referenz-Figur (Anime-Look, ART_STYLE).

Gleicher Koerper, Kopf, Fausthaltung, Cel-Shader, Konturen und Pruefungen wie der
abgenommene Milizionaer (militia_figur.py). Eigen:
  * HELM: Stahl, umschliesst Hinterkopf und Wangen, offenes Gesicht mit Goldrand,
    hochgeklapptes Visier, blauer HELMBUSCH (Signatur-Accessoire)
  * GESICHT: blaue Augen, honigblonder Schnauzer mit hochgezogenen Spitzen, Kinnbart
  * RUESTUNG: Schulterplatten, Arm- und Beinschienen, Panzerhandschuhe aus Stahl,
    darueber langer koenigsblauer Waffenrock mit Goldsaum und blauer Umhang
  * LANGSCHWERT rechts, grosser DREIECKSCHILD links (blau, Goldkreuz, Stahlrand)

Aufruf:
  blender -b --factory-startup --python ritter_figur.py -- <outdir> [stage] [soft]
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
ANIME = True                               # den Ritter gibt es nur im Anime-Look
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
cp.COL_HAIR = (0.36, 0.165, 0.045)           # honigblond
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
M["SCHLITZ"] = cp.mat("line_schlitz", (0.030, 0.034, 0.045), rough=0.9)
M["STEEL_D"] = cp.mat("steel_d", (0.17, 0.19, 0.225), rough=0.62, metal=0.35, spec=0.3)   # Sohlen, Riemen, Visierschlitze

# === KONSTANTEN (identisch zum abgenommenen Archer) ===========================
HEAD_S = 0.90
CHIN_Z = 1.57
WRIST_Z = 0.97
HAND_S = 0.98                              # v02: groessere Haende (ART_STYLE 2.1)
SH = {"R": Vector((+0.39, 0.0, 1.36)), "L": Vector((-0.39, 0.0, 1.36))}  # v02 breiter
END_R = 0.085                              # Arm-Ende im Faust-Blob (wie Archer)
BLOB_SEMI = Vector((0.130, 0.103, 0.170)) * HAND_S

# === POSE: ruhiger Wachstand (Referenz-Sheet) =================================
# Faustmitten auf Archer-Idle-Armlaenge (~0.755): gleiche Proportion.
# v02: 0.02 hoeher, damit die groessere Faust ueber dem Rocksaum bleibt.
FIST_C = {"R": Vector((0.80, -0.02, 0.75)), "L": Vector((-0.795, 0.06, 0.745))}
# Schwertachse: aufrecht, 20 Grad nach aussen (Klinge laeuft vom Arm weg ->
# klare Silhouetten-Trennung), Hauch nach vorn.
SW_TILT_OUT = 20.0
SW_TILT_FWD = 4.0
D_SW = Vector((math.sin(math.radians(SW_TILT_OUT)), math.sin(math.radians(SW_TILT_FWD)),
               math.cos(math.radians(SW_TILT_OUT)))).normalized()
# Klingen-Breitenrichtung (horizontal-Azimut PHI_W): vorne-aussen / hinten-
# innen. So zeigt die Klingenflaeche fast frontal zur Spielkamera az315 und
# die Parierstange laeuft am Unterarm VORBEI (nicht hindurch).
PHI_W = 58.0
_w0 = Vector((math.cos(math.radians(PHI_W)), math.sin(math.radians(PHI_W)), 0.0))
W_SW = (_w0 - D_SW * _w0.dot(D_SW)).normalized()     # Breite (Parierstange)
N_SW = D_SW.cross(W_SW).normalized()                  # Klingen-Flachseite
# Schild: Front zeigt zur Spielkamera az315 (Kamera steht bei (-x,+y))
N_SH = Vector((-0.707, 0.707, 0.0)).normalized()

# === FAUST-ORIENTIERUNG (Faeustlings-Faust W4, lokal z = Griffachse) ==========
# Links wie der abgenommene Archer-Bogenarm (z nach unten); rechts das
# SPIEGELBILD (mirror=True) — Knoechel-Wulste zeigen nach aussen-vorn.
ROT = {
    "R": cp.orient_matrix(-D_SW, Vector((-0.5, -0.866, 0.0)), mirror=True),
    "L": cp.orient_matrix(Vector((0, 0, -1)), -N_SH),   # Handruecken zum Schild
}
G_SH = Vector((0, 0, 1))          # Schild-Griffachse (Ref: senkrecht)

# === POSEN ====================================================================
# Je Pose: Faustmitten, Ellbogen-Richtung (Pol), Schwertachse + Breitenrichtung,
# Handflaechen-Richtung rechts, Schild-Normale + Griffachse, Beinstellung
# (Ausfallschritt/Grätsche als Scherung ab der Huefte, Stiefel folgen), Mund.
# Arme in Posen: Oberarm LU + Unterarm LF (bis Faustmitte) = Referenz-Armlaenge,
# Ellbogen per Zwei-Knochen-IK -> Schwert/Schild lassen sich halten, ohne dass
# Parierstange/Knauf den Unterarm schneiden (gerade Arme reichen dafuer nicht).
LU, LF = 0.28, 0.46
STRIDE = {"R": 0.0, "L": 0.0}     # Fuss-Versatz nach vorn (+y) am Boden
SPREAD = 0.0                      # Fuss-Versatz nach aussen am Boden
TOE_OUT_P = None
MOUTH_OPEN = False
# Bildfolgen: LIFT = Fuss-Hub je Bein (Bein staucht zur Huefte hin), DZ =
# Rumpf-Wippen (die ganze Figur senkt sich; LIFT gleicht es am Standbein aus)
LIFT = {"R": 0.0, "L": 0.0}
DZ = 0.0
WALK_LIFT, WALK_BOB = 0.10, 0.03
POLE = {}
PALM_R = None
# Umhang in Posen: WEHEN = Versatz des Saums (x, y, z), nimmt von den Schultern nach unten
# zu; WELLE = Phase der Falten (Bildfolgen lassen sie wandern)
WEHEN, WELLE = Vector((0.0, 0.0, 0.0)), 0.0
if POSE != "ref":
    P = {
        # Alle Klingen: Flachseite nach +x, so liegt sie in BEIDEN Spielansichten (az45, az135) zu
        # rund 60 % zur Kamera und nie auf der Kante. Knauf/Unterarm mindestens 58 Grad, sonst stoesst
        # der Knauf an die breite Stulpe. Schild weit links, damit er auch von hinten zu sehen ist.
        # Wache: Schwert aufrecht neben dem Koerper, nach aussen geneigt (der Milizionaer legt es
        # auf die Schulter), Schild seitlich.
        "idle": dict(fist={"R": (0.94, 0.16, 1.03), "L": (-0.90, 0.14, 0.96)},
                     pole={"R": (0.2, -1.0, -0.3), "L": (-0.5, -1.0, -0.4)},
                     sword=(0.32, -0.02, 0.95), width=(0.0, 1.0, 0.0), palm=(-1.0, 0.0, 0.3),
                     shield=(-0.32, 0.95, 0.0), grip=(0.0, 0.0, 1.0), wehen=(0.0, 0.0, 0.0)),
        # Marsch: rechtes Bein vor, Schwert waagrecht zur Seite (quer im Bild in beiden Spielansichten
        # und ueber der Fusslinie, wie beim Milizionaer), Schild vorn, Umhang weht nach hinten
        "walk": dict(fist={"R": (0.84, 0.26, 1.06), "L": (-0.90, 0.24, 1.04)},
                     pole={"R": (0.2, -1.0, -0.3), "L": (-0.6, -0.8, -0.6)},
                     sword=(1.0, 0.0, 0.04), width=(0.0, 0.3, 1.0), palm=(0.0, 0.0, 1.0),
                     shield=(-0.30, 0.95, 0.0), grip=(0.0, 0.0, 1.0),
                     stride={"R": 0.30, "L": -0.30}, wehen=(0.04, -0.20, 0.07)),
        # Angriff: Schwert steil neben dem Kopf ausgeholt (flacher laege es von hinten vor dem
        # Stahlhelm und waere nicht zu erkennen), Schild vorn, breiter Stand, Kampfschrei
        "attack": dict(fist={"R": (0.86, 0.32, 1.76), "L": (-0.84, 0.34, 1.12)},
                       pole={"R": (0.2, -1.0, -0.6), "L": (-0.6, -0.7, -0.7)},
                       sword=(0.24, -0.28, 0.93), width=(0.0, 0.95, 0.3), palm=(-1.0, 0.0, 0.0),
                       shield=(-0.32, 0.94, 0.08), grip=(0.0, 0.0, 1.0),
                       stride={"R": -0.14, "L": 0.20}, spread=0.20, toe=20.0, mouth=True, wehen=(-0.05, -0.10, 0.03)),
        # Sieg: Schwert senkrecht in den Himmel, Schild erhoben und zur Kamera gedreht
        "victory": dict(fist={"R": (1.045, 0.04, 1.655), "L": (-1.00, 0.10, 1.68)},
                        pole={"R": (0.3, -0.3, -1.0), "L": (-0.3, -0.3, -1.0)},
                        sword=(-0.05, -0.10, 0.99), width=(0.0, 1.0, 0.0), palm=(-1.0, 0.0, 0.0),
                        shield=(-0.20, 0.90, 0.38), grip=(0.0, 0.0, 1.0), mouth=True, wehen=(0.0, -0.05, 0.0)),
    }[POSE]
    FIST_C = {k: Vector(v) for k, v in P["fist"].items()}
    POLE = {k: Vector(v) for k, v in P["pole"].items()}
    D_SW = Vector(P["sword"]).normalized()
    _w0 = Vector(P["width"])
    W_SW = (_w0 - D_SW * _w0.dot(D_SW)).normalized()
    N_SW = D_SW.cross(W_SW).normalized()
    N_SH = Vector(P["shield"]).normalized()
    G_SH = Vector(P["grip"])
    G_SH = (G_SH - N_SH * G_SH.dot(N_SH)).normalized()
    PALM_R = Vector(P["palm"])
    ROT = {"R": cp.orient_matrix(-D_SW, PALM_R, mirror=True),
           "L": cp.orient_matrix(-G_SH, -N_SH)}
    STRIDE = P.get("stride", STRIDE)
    SPREAD = P.get("spread", 0.0)
    TOE_OUT_P = P.get("toe")
    MOUTH_OPEN = P.get("mouth", False)
    WEHEN = Vector(P["wehen"])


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
bisect_keep(haar, (0, 0, 0.17), (0, -0.30, 1), keep_positive=True)
head_objs.append(haar)
# === GESICHT: Schnauzer mit hochgezogenen Spitzen, Unterlippe ================
M["NOSE"] = cp.mat("nose", (0.81, 0.46, 0.32), rough=0.95)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)


drop(("sklera", "iris", "glanz", "Braue_", "nase", "MundDecal", "ohr"))
SCHN = [(0.000, -0.140, 0.040), (0.050, -0.147, 0.053), (0.105, -0.164, 0.051), (0.160, -0.176, 0.041),
        (0.208, -0.166, 0.030), (0.246, -0.138, 0.018), (0.266, -0.106, 0.007)]
for sgn in (1, -1):
    head_objs.append(cp.tube([(Vector((sgn * x, cp.yface(sgn * x, z) + 0.012 - 0.06 * x, z)), r) for x, z, r in SCHN],
                             f"schnauzer_{'R' if sgn > 0 else 'L'}0", M["HAIR"], bevres=8))
LIP_Z = -0.222
head_objs.append(cp.sphere("lippe", (0, cp.yface(0, LIP_Z) + 0.016, LIP_Z), 0.070, M["NOSE"], scale=(1.0, 0.50, 0.40)))

# === v06 ANIME-GESICHT (nur mit Argument "anime") ============================
# Scharfe Anime-Augen: Augapfel oben schraeg abgeschnitten (innen tiefer ->
# entschlossener Blick, keine Kulleraugen), dicker Wimpernstrich mit Schwung
# am Aussenwinkel, hochovale Iris mit Verlauf + Pupille + zwei Glanzpunkte;
# schmale, spitz auslaufende Brauen; kleine Anime-Nase.
if ANIME:
    drop(("sklera", "iris", "glanz", "Braue_", "nase"))
    M["LASH"] = cp.mat("line_lash", (0.040, 0.020, 0.012), rough=0.9)
    M["IRIS_A"] = cp.mat("iris_anime", (0.03, 0.11, 0.33), rough=0.3)
    M["PUPIL"] = cp.mat("iris_pupil", (0.025, 0.010, 0.005), rough=0.3)
    M["BROW"] = cp.mat("hair_brow", tuple(c * 0.62 for c in cp.COL_HAIR), rough=0.95)
    AEX, AEZ = 0.168, 0.030
    ARX, ARY, ARZ = 0.122, 0.058, 0.118
    LID_SLOPE, LID_H = 0.38, 0.42          # Lidkante: Steigung nach aussen, Hoehe (x ARZ)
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
            z = 0.118 + 0.047 * xn - 0.012 * xn ** 2
            r = 0.030 * (1.0 - 0.80 * (xn + 1) / 2) + 0.004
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

    # Pony (u = 0 vorne): Mitte am laengsten, Spitzen ueber den Brauen
    PONY = ((0.05, -0.04, 0.165, 0.125, 0.00), (0.44, 0.30, 0.200, 0.120, 0.05),
            (-0.40, -0.27, 0.212, 0.118, -0.05), (0.86, 0.78, 0.240, 0.105, 0.05),
            (-0.84, -0.74, 0.248, 0.105, -0.05))
    LN2 = ((-0.38, 0.40, 0.90), (0.30, 0.50, 0.94))
    for j, (u0, u1, z1, w0, sw) in enumerate(PONY):
        bueschel(f"bueschel_pony_{j}", u0, 0.420, u1, z1, w0, sway=sw, hl_t=0.64, ol_t=0.50,
                 lines=LN2, dk_t=0.36)
    # v08 Deckschicht: kuerzere Straehnen zwischen den Pony-Buescheln, liegen
    # obenauf -> Haar in Lagen statt einer Reihe Zacken
    for j, (u0, z1, sw) in enumerate(((0.245, 0.232, 0.03), (-0.175, 0.226, -0.03),
                                      (0.650, 0.262, 0.05), (-0.620, 0.268, -0.05))):
        bueschel(f"bueschel_pony_deck_{j}", u0, 0.410, u0 + sw, z1, 0.080, off0=0.016, off1=0.046,
                 th0=0.024, sway=sw, hl_t=0.60, ol_t=0.40, lines=((0.05, 0.45, 0.90),), teeth=2)
    for sgn in (1, -1):         # Schlaefenstraehnen am Helmrand
        bueschel(f"bueschel_schlaefe_{'R' if sgn > 0 else 'L'}", sgn * 1.00, 0.330, sgn * 1.03, -0.020, 0.075, sway=sgn * 0.04,
                 hl_t=0.45, ol_t=0.20, lines=((0.10, 0.30, 0.90),), dk_t=0.20)
    # Kinnbart: ein langes Bueschel in der Mitte, zwei kurze daneben
    for j, (u0, u1, z1, w0, o1) in enumerate(((0.21, 0.13, -0.475, 0.075, 0.050), (-0.21, -0.13, -0.475, 0.075, 0.050),
                                              (0.0, 0.0, -0.500, 0.100, 0.105))):
        bueschel(f"bart_kinn_{j}", u0, -0.285, u1, z1, w0, th0=0.045, off0=0.006, off1=o1, hl_t=0.40, ol_t=0.0,
                 lines=((0.0, 0.25, 0.92),) if j < 2 else ((-0.35, 0.22, 0.90), (0.35, 0.22, 0.90)), teeth=2)
    for sgn in (1, -1):         # gezeichnete Straehnenlinien im Schnauzer
        for li, th_ in enumerate((0.50, -0.35)):
            pts = []
            for i, (x, z, r) in enumerate(SCHN[1:-1]):
                c_ = Vector((sgn * x, cp.yface(sgn * x, z) + 0.012 - 0.06 * x, z)); ua = math.asin(max(-1.0, min(1.0, sgn * x / (HR * HSX))))
                q = c_ + Vector((math.sin(ua), math.cos(ua), 0.0)) * ((r + 0.003) * math.cos(th_)) + Vector((0, 0, 1)) * ((r + 0.003) * math.sin(th_))
                pts.append((q, 0.0040 * (0.4 if i in (0, 4) else 1.0)))
            head_objs.append(cp.tube(pts, f"linie_schnauzer_{'R' if sgn > 0 else 'L'}{li}", M["HAIR_LINE"], bevres=3))
    # kleine Anime-Nase
    _nz = -0.070
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.010, _nz), 1.0, M["NOSE"],
                               scale=(0.050, 0.060, 0.056)))

# --- HELM (kopf-lokal) ----------------------------------------------------------
HE_C, HE_R = Vector((0.0, -0.030, 0.030)), (0.578, 0.578, 0.578)
HE_UNTEN = -0.360                       # Unterkante des Helms
OEFF_X, OEFF_O = 0.470, 0.350           # Gesichtsoeffnung: halbe Breite, Oberkante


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


def kreuz(name, abb, oben, unten, quer, h, weit, dicke):
    """Tatzenkreuz als EIN Netz (keine Naht in der Mitte): Arme ab dem Mittelquadrat nach aussen breiter. abb(x, y) -> Punkt."""
    bm = bmesh.new(); B = [-1 + 2 * j / 6 for j in range(7)]
    def gitter(rows):
        g = [[bm.verts.new(abb(*q)) for q in r] for r in rows]
        for a_, b_ in zip(g, g[1:]):
            for k in range(6):
                bm.faces.new((a_[k], a_[k + 1], b_[k + 1], b_[k]))
    gitter([[(h * b, h * c) for b in B] for c in B])
    for dx, dy, L in ((0, 1, oben), (0, -1, unten), (1, 0, quer), (-1, 0, quer)):
        r = []
        for i in range(13):
            q = i / 12; a = h + (L - h) * q; w = h + weit * q ** 2.5
            r.append([(dx * a + dy * w * b, dy * a - dx * w * b) for b in B])
        gitter(r)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(M["GOLD"])
    s_ = o.modifiers.new("s", 'SOLIDIFY'); s_.thickness = dicke; s_.offset = 0
    return o


def helm_pt(u, z, off=0.0):
    """Punkt der Helmschale: u = Winkel von vorn (+x rechts), z kopf-lokal. Unten bleibt sie weit und zieht im Nacken aus."""
    zn = max(-0.999, min(0.999, (z - HE_C.z) / HE_R[2])); h = math.sqrt(1.0 - zn * zn)
    if zn < 0:
        h = 1.0 - 0.10 * zn * zn + 0.10 * max(0.0, -math.cos(u)) * max(0.0, -zn - 0.25)
    return HE_C + Vector(((HE_R[0] * h + off) * math.sin(u), (HE_R[1] * h + off) * math.cos(u), z - HE_C.z))


def oeff_u(z):
    """Halber Oeffnungswinkel auf Hoehe z (0 = geschlossen)."""
    k = (z - 0.02) / (OEFF_O - 0.02)
    if k >= 1.0:
        return 0.0
    x = OEFF_X * ((1.0 - max(0.0, k) ** 3.2) ** (1 / 2.2)) * (1.0 - 0.16 * max(0.0, -(z + 0.10) / 0.30))
    zn = (z - HE_C.z) / HE_R[2]; h = math.sqrt(1.0 - zn * zn) if zn > 0 else 1.0 - 0.10 * zn * zn
    return math.asin(min(1.0, x / (HE_R[0] * h)))


_zs = [HE_UNTEN + (OEFF_O - HE_UNTEN) * (1 - (1 - i / 34) ** 1.8) for i in range(35)]
_rows = [[helm_pt(oeff_u(z) + (2 * math.pi - 2 * oeff_u(z)) * k / 96, z) for k in range(97)] for z in _zs]
_ztop = HE_C.z + HE_R[2]
_rows += [[helm_pt(2 * math.pi * k / 96, OEFF_O + (_ztop - OEFF_O) * math.sin(math.pi / 2 * i / 16)) for k in range(97)] for i in range(1, 17)]
helm = netz("hut_helm", _rows, M["STEEL"], dicke=0.030)
_rand = [helm_pt(oeff_u(z), z, 0.012) for z in _zs]
rand = cp.tube([(p, 0.030) for p in _rand[::2]] + [(Vector((-p.x, p.y, p.z)), 0.030) for p in reversed(_rand[::2][:-1])], "hut_rand", M["GOLD"], bevres=8)
_nr = [(helm_pt(oeff_u(HE_UNTEN) + (2 * math.pi - 2 * oeff_u(HE_UNTEN)) * k / 40, HE_UNTEN, 0.008), 0.028) for k in range(41)]
nackenrand = cp.tube(_nr, "hut_nackenrand", M["GOLD"], bevres=8)
# HELMDECKE: blauer Stoff unter einem Goldreif, haengt ueber Hinterkopf und Nacken, weite Falten, gezackter Goldsaum
# (macht Blau auch von der Seite und in 3/4 zur groessten Flaeche, ART_STYLE 2.2)
ZACK = 7


def decke_u0(z):
    """Vorderkante (Winkel von vorn): hinter dem Visierbolzen, nach unten weiter zurueck."""
    q = max(0.0, min(1.0, (0.60 - z) / 0.96))
    return 1.02 + 0.36 * q ** 0.8


def reif_z(u):
    """Hoehe des Goldreifs um die Helmkuppel (hinten tiefer)."""
    return 0.440 + 0.055 * math.cos(u)


def decke_pt(k, t):
    """k 0..1 rundum von rechts vorn nach links vorn, t 0 Krone .. 1 Saum."""
    b = math.sin(math.pi * k); f = abs(math.sin(math.pi * ZACK * k))
    zu = -0.325 - 0.180 * b ** 1.3 - 0.075 * f ** 0.8 * b ** 0.35
    u = 1.02 + (2 * math.pi - 2.04) * k; zo = reif_z(u); z = zo - (zo - zu) * t
    u0 = decke_u0(z); u = u0 + (2 * math.pi - 2 * u0) * k
    return helm_pt(u, z, 0.022 + 0.050 * (f ** 1.2 - 0.25) * min(1.0, t * 1.6) + 0.150 * b ** 0.5 * max(0.0, t - 0.40) ** 1.4)


_dn, _dm = 168, 44
decke = netz("hut_decke", [[decke_pt(k / _dn, i / _dm) for k in range(_dn + 1)] for i in range(_dm + 1)], M["BLUE"], dicke=0.024)
decke.data.materials.append(M["GOLD"])
_dk0 = [decke_pt(k / _dn, 1.0) for k in range(_dn + 1)]
deckrand = [cp.tube([(decke_pt(k, i / 24), 0.019) for i in range(1, 25)], f"hut_deckkante_{k}", M["GOLD"], bevres=6) for k in (0, 1)]
reif = cp.tube([(helm_pt(2 * math.pi * i / 48, reif_z(2 * math.pi * i / 48), 0.016), 0.036) for i in range(48)], "hut_reif", M["GOLD"], bevres=8)
reif.data.splines[0].use_cyclic_u = True; reif.data.use_fill_caps = False
decksaum = cp.tube([(q, 0.021) for q in _dk0[::2]], "hut_decksaum", M["GOLD"], bevres=6)


def auf(fn, a, t, d):
    """Punkt der Flaeche fn(a, t), um d entlang der echten Normalen nach aussen versetzt."""
    e = 1e-3; q = fn(a, t); n_ = (fn(a + e, t) - fn(a - e, t)).cross(fn(a, t + e) - fn(a, t - e)).normalized()
    return q + n_ * (d if n_.dot(q - HE_C) > 0 else -d)


# hochgeklapptes Visier: gewoelbte Platte ueber der Stirn mit Mittelkante, unten vorgezogen, zwei Sehschlitze
VI_U = 1.16


def visier_pt(a, t):
    """a -1..1 quer, t 0 unten .. 1 oben; laeuft zu den Drehpunkten an den Schlaefen schmal zu."""
    b = min(1.0, abs(a)); e = b ** 2.4; tt = min(1.0, max(0.0, t))
    z0, z1 = 0.275 + 0.150 * (1 - e), 0.355 + 0.185 * (1 - b ** 1.5)
    return helm_pt(a * VI_U, z0 + (z1 - z0) * t, 0.036 + (0.100 * (1 - tt) ** 1.1 + 0.034 * max(0.0, 1 - b / 0.30) * (1 - 0.6 * tt)) * (1 - e))


visier = netz("hut_visier", [[visier_pt(-1 + 2 * k / 80, i / 12) for k in range(81)] for i in range(13)], M["STEEL"], dicke=0.034)
vkante = cp.tube([(visier_pt(-1 + 2 * k / 40, 0.0), 0.024) for k in range(41)], "hut_visierkante", M["STEEL"], bevres=6)
voben = cp.tube([(visier_pt(-1 + 2 * k / 40, 1.0), 0.017) for k in range(41)], "hut_visierkante_o", M["GOLD"], bevres=6)
schlitze = [netz(f"hut_schlitz_{sg}", [[auf(visier_pt, sg * (0.13 + 0.44 * k / 20), 0.44 + 0.30 * (i / 4 - 0.5) * math.sin(math.pi * (0.04 + 0.92 * k / 20)) ** 0.5, 0.0215)
                                        for k in range(21)] for i in range(5)], M["SCHLITZ"]) for sg in (1, -1)]
bolzen = []
for sg in (1, -1):
    b_ = uv_sphere(f"hut_bolzen_{sg}", (0, 0, 0), (0.032, 0.070, 0.070), M["GOLD"], segs=28, rings=16)
    _p = helm_pt(sg * VI_U, 0.330, 0.055); b_.data.transform(Matrix.Translation(_p) @ Matrix.Rotation(-sg * (VI_U - math.pi / 2), 4, 'Z')); bolzen.append(b_)
# HELMBUSCH: fuenf Bueschel aus einer Goldtuelle, nach hinten geschwungen und gefaechert
tuelle = cp.tube([(Vector((0, -0.05, 0.575)), 0.082), (Vector((0, -0.058, 0.650)), 0.066)], "hut_tuelle", M["GOLD"], bevres=10)
M["BLUE_L"] = cp.mat("line_blue", tuple(c * 0.30 for c in cp.COL_BLUE), rough=0.9)
busch_linien = []


def busch(name, pts, w, th, dreh=0.0):
    """Bueschel entlang einer Kurve: linsenfoermig, in der Mitte am dicksten, spitz am Ende."""
    n, k, rows, achse = 40, 24, [], []
    def b3(t):
        a, b, c, d_ = (Vector(p) for p in pts); u = 1 - t
        return a * u ** 3 + b * (3 * u * u * t) + c * (3 * u * t * t) + d_ * t ** 3
    for i in range(n + 1):
        t = i / n; p = b3(t); T_ = (b3(min(1, t + 0.01)) - b3(max(0, t - 0.01))).normalized()
        q = Vector((math.cos(dreh), 0, math.sin(dreh))); q = (q - T_ * q.dot(T_)).normalized(); r_ = T_.cross(q)
        f = (0.42 + 0.58 * math.sin(math.pi * min(1.0, t * 1.15 + 0.05)) ** 0.8) * (1 - t ** 2.8)
        rows.append([p + q * (w * f * math.cos(2 * math.pi * j / k)) + r_ * (th * f * math.sin(2 * math.pi * j / k)) for j in range(k)])
        achse.append((p, q * (w * f), r_ * (th * f)))
    for li, (wi, t0, t1) in enumerate(((0.9, 0.18, 0.80), (2.2, 0.26, 0.86), (-0.9, 0.18, 0.80), (-2.2, 0.26, 0.86))):       # gezeichnete Straehnenlinien
        i0, i1 = int(t0 * n), int(t1 * n)
        busch_linien.append(cp.tube([(achse[i][0] + achse[i][1] * (1.012 * math.cos(wi)) + achse[i][2] * (1.012 * math.sin(wi)),
                                      0.0062 * max(0.15, math.sin(math.pi * (i - i0) / (i1 - i0))) ** 0.6) for i in range(i0, i1 + 1)],
                                    f"linie_{name}_{li}", M["BLUE_L"], bevres=3))
    return netz(name, rows, M["BLUE"], closed=True)


buesche = [busch("busch_mitte", ((0, -0.05, 0.60), (0, 0.12, 1.02), (0, -0.52, 1.16), (0, -1.02, 0.50)), 0.105, 0.120)]
for sg in (1, -1):
    buesche.append(busch(f"busch_i{sg}", ((sg * 0.02, -0.05, 0.60), (sg * 0.16, 0.08, 0.98), (sg * 0.24, -0.50, 1.02), (sg * 0.17, -0.88, 0.44)), 0.090, 0.112, sg * 0.45))
    buesche.append(busch(f"busch_a{sg}", ((sg * 0.03, -0.06, 0.60), (sg * 0.27, 0.00, 0.86), (sg * 0.38, -0.44, 0.86), (sg * 0.40, -0.66, 0.46)), 0.072, 0.092, sg * 0.95))
head_objs += [helm, rand, nackenrand, decke, decksaum, reif, visier, vkante, voben, tuelle] + schlitze + bolzen + buesche + busch_linien + deckrand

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
for _o in bpy.data.objects:
    if _o.name.startswith("guertel") and _o.data.materials:
        _o.data.materials[0] = M["BLUE_D"]           # blaue Schaerpe: teilt die blaue Flaeche nicht (2.2)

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
            f"stiefel_schaft_{side}", M["STEEL"], bevres=12)
    cp.tube([(leg_pt(side, z), r) for z, r in
             ((0.335, 0.186), (0.375, 0.196), (0.415, 0.192))],
            f"stiefel_stulpe_{side}", M["STEEL"], bevres=12)
    _yaw = Matrix.Rotation(math.radians(-sx * TOE_OUT), 4, 'Z')
    _ax, _ay = leg_pt(side, 0.10).x, leg_pt(side, 0.10).y
    for nm, c_, rad, mat_ in (("stiefel_fuss", (0.0, 0.11, 0.088), (0.166, 0.255, 0.112), M["STEEL"]),
                              ("stiefel_sohle", (0.0, 0.115, 0.036), (0.176, 0.270, 0.040), M["STEEL_D"])):
        o_ = uv_sphere(f"{nm}_{side}", (0, 0, 0), rad, mat_, segs=40, rings=24)
        o_.matrix_world = Matrix.Translation((_ax, _ay, leg_lift(side, 0.0))) @ _yaw @ Matrix.Translation(c_)
        if nm == "stiefel_fuss":                     # Plattenkanten quer ueber den Fuss
            for li, yq in enumerate((0.16, 0.42, 0.66)):
                h_ = math.sqrt(1 - yq * yq) * 1.012
                l_ = cp.tube([(Vector((rad[0] * h_ * math.cos(w_), rad[1] * (yq - 0.10 * math.sin(w_)), rad[2] * h_ * math.sin(w_))), 0.0075)
                              for w_ in [math.pi * (0.06 + 0.88 * k / 16) for k in range(17)]], f"linie_fuss_{side}{li}", M["STEEL_D"], bevres=3)
                l_.matrix_world = o_.matrix_world.copy()

# === FAEUSTE (Faeustlings-Faust W4) ===========================================
for side in ("R", "L"):
    fo = cp.build_grip_fist(M, pfx=f"hand{side}_")
    cp.place(fo, Matrix.Translation(FIST_C[side]) @ ROT[side].to_4x4()
             @ Matrix.Scale(HAND_S, 4))
    for _o in fo:                                    # Panzerhandschuh
        for i_ in range(len(_o.data.materials)):
            _o.data.materials[i_] = M["STEEL"]
for _o in bpy.data.objects:                          # Unterkleid statt nackter Arme
    if _o.name.startswith("arm_") and _o.data.materials:
        _o.data.materials[0] = M["BLUE_D"]

# === ARMSCHIENEN an BEIDEN Unterarmen (koaxial, Archer-Bauweise) ===============
BR_T = ((0.2437, arm_r_at_t(0.2437) + 0.004), (0.3066, 0.147), (0.409, 0.145),
        (0.495, 0.136), (0.558, 0.118))


def brac_r_at_t(t):
    for (t0, r0), (t1, r1) in zip(BR_T, BR_T[1:]):
        if t0 <= t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return BR_T[-1][1]


# Posen: dieselbe Schienenform auf den Unterarm (Ellbogen->Anker) umgelegt,
# Anfang knapp hinter dem Ellbogen; Radien/Riemen wie die Referenz.
BRP = ((0.14, 0.109), (0.239, 0.147), (0.401, 0.145), (0.535, 0.136), (0.633, 0.118),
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
        cp.tube(ch, f"armschiene_{side}", M["STEEL"], bevres=16)
        for tA, tB in ((0.327, 0.365), (0.443, 0.481)):
            cp.rod(line_pt(side, tA), line_pt(side, tB), brac_r_at_t((tA + tB) / 2) + 0.003,
                   M["GOLD"], f"armschiene_{side}_riemen", verts=24)
    else:
        cp.tube([(fore_pt(side, q), r) for q, r in BRP], f"armschiene_{side}", M["STEEL"], bevres=16)
        for qA, qB in ((0.270, 0.330), (0.454, 0.514)):
            cp.rod(fore_pt(side, qA), fore_pt(side, qB), brp_r((qA + qB) / 2) + 0.003,
                   M["GOLD"], f"armschiene_{side}_riemen", verts=24)

for side in ("R", "L"):                              # ausgestellte Stulpe des Panzerhandschuhs
    _q = lambda t: line_pt(side, t) if POSE == "ref" else fore_pt(side, 0.633 + (t - 0.558) * 0.85)
    cp.tube([(_q(0.615), 0.158), (_q(0.68), 0.146), (_q(0.76), 0.122), (_q(0.86), 0.100)], f"armschiene_{side}_stulpe", M["STEEL"], bevres=14)
    cp.rod(_q(0.605), _q(0.640), 0.166, M["GOLD"], f"armschiene_{side}_stulprand", verts=32)

# === SCHWERT (rechte Faust, aufrecht) ==========================================
# Achse s ab Faustmitte; Griff steckt koaxial im Faustvolumen (Verbund-Prinzip
# wie der Bogen-Griffstab). Klinge = EINE graue Form (kein Hohlschliff).
# v02 wuchtiger: breitere Klinge, laengere Parierstange, groesserer Knauf
S_POMMEL, S_GRIP0, S_GRIP1, S_GUARD = -0.255, -0.235, 0.24, 0.27
BLADE_L, BLADE_HW, BLADE_HT = 1.34, 0.130, 0.030
GUARD_HL = 0.225
SF = FIST_C["R"]


def sp(s):
    return SF + D_SW * s


if True:
    cp.tube([(sp(S_GRIP0), 0.040), (sp((S_GRIP0 + S_GRIP1) / 2), 0.042), (sp(S_GRIP1), 0.040)],
            "schwert_griff", M["BLUE_D"], bevres=10)
    uv_sphere("schwert_knauf", sp(S_POMMEL), (0.072, 0.072, 0.072), M["GOLD"], segs=24, rings=16)
    _g0, _g1 = sp(S_GUARD) - W_SW * GUARD_HL, sp(S_GUARD) + W_SW * GUARD_HL
    cp.tube([(_g0, 0.040), (sp(S_GUARD), 0.047), (_g1, 0.040)], "schwert_parier",
            M["GOLD"], bevres=10)
    for gp in (_g0, _g1):
        uv_sphere("schwert_parier_end", gp, (0.053, 0.053, 0.053), M["GOLD"], segs=20, rings=12)


def build_blade(name, base, axis, wdir, ndir, length, hw, ht, material):
    """Klinge aus Querschnitts-Ringen (flache Raute mit gerundeten Ecken):
    gleich breit bis 72 %, dann weiche Spitze. Eine Farbe, glatt geshadet."""
    bm = bmesh.new()
    NR, NA = 26, 12
    rings = []
    for i in range(NR):
        t = 0.985 * i / (NR - 1)
        if t <= 0.72:
            w = hw * (1.0 - 0.10 * t / 0.72)
        else:
            u = (t - 0.72) / 0.28
            w = hw * 0.90 * (1.0 - u ** 1.6)
        th = ht * (0.55 + 0.45 * (w / hw)) * (1.0 if t <= 0.72 else 1.0 - ((t - 0.72) / 0.28) ** 2.5)
        c = base + axis * (length * t)
        ring = []
        for k in range(NA):
            a = 2 * math.pi * k / NA
            ca, sa = math.cos(a), math.sin(a)
            # Raute -> Superellipse (Exponent 1.4): Schneiden duenn, Mitte voll
            ex = math.copysign(abs(ca) ** (2 / 1.4), ca)
            ey = math.copysign(abs(sa) ** (2 / 1.4), sa)
            ring.append(bm.verts.new(c + wdir * (w * ex) + ndir * (th * ey)))
        rings.append(ring)
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(NA):
            bm.faces.new((a_[k], a_[(k + 1) % NA], b_[(k + 1) % NA], b_[k]))
    tip = bm.verts.new(base + axis * length)
    last = rings[-1]
    for k in range(NA):
        bm.faces.new((last[k], last[(k + 1) % NA], tip))
    bot = bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    o.data.materials.append(material)
    return o




if True:
    build_blade("schwert_klinge", sp(S_GUARD + 0.02), D_SW, W_SW, N_SW,
                BLADE_L, BLADE_HW, BLADE_HT, M["STEEL"])
    for sg in (1, -1):                               # Hohlkehle auf beiden Seiten
        netz(f"schwert_kehle_{sg}", [[sp(S_GUARD + 0.05 + 0.80 * q) + W_SW * (b * 0.026 * min(1.0, 6 * (1 - q)) ** 0.5) + N_SW * (sg * (BLADE_HT + 0.004)) for b in (-1, 0, 1)]
                                     for q in [i / 24 for i in range(25)]], M["STEEL_D"])

# === DREIECKSCHILD (linke Faust, Mittelgriff) =====================================
SH_T, SH_OFF = 0.05, 0.150                     # Brettstaerke, Abstand Faust->Brettmitte
SH_B, SH_O, SH_U = 0.395, 0.405, 0.565             # halbe Breite, Hoehe ueber / unter der Faust
SC = FIST_C["L"] + N_SH * SH_OFF
_up = G_SH                                    # Griffachse (Ref: senkrecht)
U_SH = _up.cross(N_SH).normalized()           # waagrecht in der Schildebene
V_SH = N_SH.cross(U_SH).normalized()          # senkrecht in der Schildebene
SHM = Matrix((U_SH, V_SH, N_SH)).transposed().to_4x4()


def schild_kontur(n=96):
    """Umriss des Dreieckschilds (x quer, y hoch), gegen den Uhrzeigersinn ab der Spitze."""
    r = []
    for i in range(n):                               # rechte Seite: Spitze -> obere Ecke -> Mitte oben
        t = i / n
        if t < 0.68:
            q = t / 0.68; r.append((SH_B * math.sin(math.pi / 2 * q) ** 0.80, -SH_U + (SH_O + SH_U - 0.05) * q ** 1.25))
        else:
            q = (t - 0.68) / 0.32; r.append((SH_B * (1 - q), SH_O - 0.05 + 0.05 * math.sin(math.pi / 2 * min(1, q * 1.6)) + 0.03 * q))
    r = r + [(0.0, SH_O + 0.03)] + [(-x, y) for x, y in reversed(r[1:])]
    for _ in range(5):                               # Ecken und Spitze leicht abrunden
        r = [((a_[0] + 2 * b_[0] + c_[0]) / 4, (a_[1] + 2 * b_[1] + c_[1]) / 4) for a_, b_, c_ in zip(r[-1:] + r[:-1], r, r[1:] + r[:1])]
    return r


def schild_z(x):
    """Woelbung um die Hochachse."""
    return 0.105 * (1.0 - (x / SH_B) ** 2)


def schild_flaeche(name, off, material, k=1.0, dicke=0.0):
    c = schild_kontur(); rows = []
    for i in range(13):
        q = i / 12 * k; rows.append([(x * q, y * q, schild_z(x * q) + off) for x, y in c])
    o = netz(name, [[Vector(p) for p in r] for r in rows], material, closed=True, dicke=dicke); o.matrix_world = Matrix.Translation(SC) @ SHM
    return o


if True:
    schild_flaeche("schild_brett", -0.020, M["WOOD"], 0.985, 0.030)
    schild_flaeche("schild_front", 0.012, M["BLUE"], 0.985)
    _rim = cp.tube([(Vector((x, y, schild_z(x))), 0.033) for x, y in schild_kontur()[::2]], "schild_rand", M["STEEL"], bevres=8)
    _rim.data.splines[0].use_cyclic_u = True; _rim.data.use_fill_caps = False; _rim.matrix_world = Matrix.Translation(SC) @ SHM
    _sm = cp.tube([(Vector((x * 0.885, y * 0.885, schild_z(x * 0.885) + 0.014)), 0.0125) for x, y in schild_kontur()[::2]], "schild_buckel_saum", M["GOLD"], bevres=5)
    _sm.data.splines[0].use_cyclic_u = True; _sm.data.use_fill_caps = False; _sm.matrix_world = Matrix.Translation(SC) @ SHM
    # Goldkreuz (Wappen des Koenigreichs), Balken zu den Enden hin breiter, folgt der Woelbung
    _k = kreuz("schild_buckel_kreuz", lambda x, y: Vector((x, y + 0.075, schild_z(x) + 0.026)), 0.205, 0.440, 0.225, 0.046, 0.028, 0.022)
    _k.matrix_world = Matrix.Translation(SC) @ SHM
    # Griffstange (senkrecht, steckt in der Faust) + 2 Halteklotze zum Brett
    _gz = 0.20
    cp.tube([(FIST_C["L"] - _up * _gz, 0.030), (FIST_C["L"], 0.032), (FIST_C["L"] + _up * _gz, 0.030)],
            "schild_griff", M["LEATH_D"], bevres=8)
    _back = SH_OFF - SH_T * 0.35
    for sgn in (1, -1):
        a = FIST_C["L"] + _up * (sgn * _gz)
        cp.rod(a - N_SH * 0.02, a + N_SH * (_back + 0.01), 0.032, M["WOOD"], "schild_halter", verts=12)

# === SCHULTERPLATTEN: zwei gestufte Stahlschalen mit Goldrand ===============
PLATTE_MIT = 0.55                                    # so weit dreht die Platte mit dem Oberarm mit
for side, sx in (("R", 1), ("L", -1)):
    ax_ = Vector((sx * 0.62, 0.0, 0.78)).normalized()
    if POSE != "ref":
        _ruhe = Vector((sx * 0.556, 0.0, -0.831)); _arm = (ELBOW[side] - SH[side]).normalized()
        ax_ = Quaternion().slerp(_ruhe.rotation_difference(_arm), PLATTE_MIT) @ ax_
    R_ = Vector((0, 0, 1)).rotation_difference(ax_).to_matrix().to_4x4()
    for j, (c_, r_, zc) in enumerate((((sx * 0.475, 0.0, 1.335), 0.232, 0.020), ((sx * 0.430, 0.0, 1.405), 0.226, 0.052))):
        o = uv_sphere(f"platte_{side}_{j}", (0, 0, 0), (r_, r_, r_ * 0.92), M["STEEL"], segs=56, rings=36)
        bisect_keep(o, (0, 0, zc), (0, 0, 1), keep_positive=True); o.data.transform(Matrix.Translation(c_) @ R_)
        m_ = o.modifiers.new("s", 'SOLIDIFY'); m_.thickness = 0.020; m_.offset = -1
        rr = r_ * math.sqrt(1 - (zc / (r_ * 0.92)) ** 2)
        t_ = cp.tube([(Matrix.Translation(c_) @ R_ @ Vector((rr * math.cos(2 * math.pi * k / 32), rr * math.sin(2 * math.pi * k / 32), zc)), 0.021)
                      for k in range(32)], f"platte_{side}_rand{j}", M["GOLD"] if j else M["STEEL"], bevres=6)
        t_.data.splines[0].use_cyclic_u = True; t_.data.use_fill_caps = False

# === BRUSTKREUZ: Wappen auf dem Waffenrock ==================================
_vr, _vF = cp._steffen_eval(cp.TORSO_PROFILE), cp._steffen_eval(cp.TORSO_FRONT)


def brust_pt(x, z):
    return Vector((x, _vF(z) * math.sqrt(max(0.0, 1 - (x / _vr(z)) ** 2)) + 0.036, z))


kreuz("brustkreuz", lambda x, y: brust_pt(x, 1.165 + y), 0.112, 0.190, 0.115, 0.028, 0.018, 0.016)

# === UMHANG: haengt hinter den Schultern bis zur Wade, weite Falten, Goldsaum ===
UM_O, UM_U = 1.475, 0.300


def umhang_pt(a, t):
    """a -1..1 quer, t 0 oben .. 1 Saum."""
    hb = 0.335 + 0.235 * t ** 0.8; z = UM_O + (UM_U - UM_O) * t - 0.030 * math.cos(3 * math.pi * a) * t ** 3
    y = -(0.300 + 0.150 * min(1.0, t * 3.0) + 0.165 * t) + 0.16 * a * a * (0.6 + 0.4 * t) + 0.034 * math.cos(5 * math.pi * a + WELLE) * t ** 0.8
    return Vector((a * hb, y, z)) + WEHEN * t ** 1.6


_NQ, _NL = 60, 40
um = netz("umhang", [[umhang_pt(-1 + 2 * k / _NQ, i / _NL) for k in range(_NQ + 1)] for i in range(_NL + 1)], M["BLUE"], dicke=0.026)
um.data.materials.append(M["GOLD"])
for i_, p_ in enumerate(um.data.polygons):
    p_.material_index = 1 if i_ // _NQ >= _NL - 3 else 0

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
       "schnalle", "aermel", "stiefel", "armschiene", "schwert", "schild", "platte", "umhang", "busch", "brustkreuz")
allp = obj_pts(FIG)                   # inkl. Waffen (Bild-Rahmung der Posen)
# Figurenhoehe OHNE Waffen (in Posen ragt das Schwert ueber den Hut; bei der
# Referenz liegen Schwert/Schild innerhalb -> identischer Wert)
_bodyp = obj_pts(tuple(p for p in FIG if p not in ("schwert", "schild", "busch")))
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

# --- SCHWERT: Laenge >= 60 % T (entlang der Achse, Knauf bis Spitze)
sw_pts = obj_pts(("schwert",))
_s = [(p - SF).dot(D_SW) for p in sw_pts]
sw_len = max(_s) - min(_s)
print(f"SCHWERT: Laenge {sw_len:.3f} = {100 * sw_len / T:.0f}% von T (>= 60%) | "
      f"Spitze z {max(p.z for p in sw_pts):.3f} x {max(p.x for p in sw_pts):+.3f}")
assert sw_len >= 0.60 * T, f"Schwert zu kurz ({100 * sw_len / T:.0f}% von T)"

# --- SCHWERT-FREI: kein Teil des Schwerts (ausser dem Griff IN der Faust)
# beruehrt Arm, Armschiene, Aermel, Koerper oder Kopf
SW_PARTS = ("schwert_klinge", "schwert_parier", "schwert_knauf")
BODY_R = ("arm_R", "armschiene_R", "aermel_R", "aermel_kappe_R", "schulter_R",
          "rumpf", "tunika", "rock", "guertel", "kopf", "hut", "bart", "bein", "stiefel", "platte", "umhang", "busch")
# Posen: Schwert/Schild bewegen sich frei -> auch gegen die andere Koerperseite,
# Haar/Ohren/Kragen und die jeweils andere Waffe pruefen
POSE_EXTRA = ("haar", "bueschel", "ohr", "schnauzer", "kragen", "hals", "riemen")
if POSE != "ref":
    BODY_R = BODY_R + POSE_EXTRA + ("arm_L", "armschiene_L", "aermel_L", "aermel_kappe_L",
                                    "schulter_L", "handL_", "schild")
c_sw = clearance(SW_PARTS, BODY_R)
c_sw_hand = clearance(("schwert_klinge", "schwert_parier"), ("handR_",))
if POSE != "ref" and c_sw < 0.01:
    # Diagnose: welches Schwertteil trifft welches Koerperteil
    for _a in SW_PARTS:
        for _b in BODY_R:
            _c = clearance((_a,), (_b,))
            if _c < 0.01:
                print(f"  SCHWERT-KONTAKT {_a} -> {_b}: {_c:+.3f}")
print(f"SCHWERT-FREI: Klinge/Parier/Knauf -> Koerper {c_sw:+.3f} (>= +0.01) | "
      f"Klinge/Parier -> Faust {c_sw_hand:+.3f} (>= 0)")
must(c_sw >= 0.01, f"Schwert beruehrt/durchdringt den Koerper ({c_sw:+.3f})")
must(c_sw_hand >= 0.0, f"Parierstange/Klinge steckt in der Faust ({c_sw_hand:+.3f})")

# --- SCHILD-FREI: Brett/Front/Rand/Buckel beruehren den Koerper nicht; die
# Faust (Handruecken) sticht NICHT durch das Brett
SH_PARTS = ("schild_brett", "schild_front", "schild_rand", "schild_buckel")
BODY_L = ("arm_L", "armschiene_L", "aermel_L", "aermel_kappe_L", "schulter_L",
          "rumpf", "tunika", "rock", "guertel", "kopf", "hut", "bart", "bein", "stiefel", "platte", "umhang", "busch")
if POSE != "ref":
    BODY_L = BODY_L + POSE_EXTRA + ("arm_R", "armschiene_R", "aermel_R", "aermel_kappe_R",
                                    "schulter_R", "handR_", "schwert")
c_sh = clearance(SH_PARTS, BODY_L)
c_sh_hand = clearance(SH_PARTS, ("handL_",))
if POSE != "ref" and c_sh < 0.01:
    for _b in BODY_L:
        _c = clearance(SH_PARTS, (_b,))
        if _c < 0.01:
            print(f"  SCHILD-KONTAKT -> {_b}: {_c:+.3f}")
print(f"SCHILD-FREI: Schild -> Koerper {c_sh:+.3f} (>= +0.01) | "
      f"Schild -> Faust {c_sh_hand:+.3f} (>= +0.005)")
must(c_sh >= 0.01, f"Schild beruehrt/durchdringt den Koerper ({c_sh:+.3f})")
must(c_sh_hand >= 0.005, f"Faust sticht durch das Schildbrett ({c_sh_hand:+.3f})")


# --- AUGEN-FREI + MUND-FREI in der SPIELKAMERA (30 Grad von oben) -----------
# Echte Sichtpruefung per Strahl: von jedem Gesichtsmerkmal zur Kamera. Zaehlt
# nur, was der Kopf selbst nicht ohnehin verdeckt (Rueckseite/Unterseite).
# Sicherheitsabstand: der Strahl startet MARGIN oberhalb der Brauen bzw.
# MARGIN unterhalb der Mundlinie — bleibt auch DER frei, ist Luft da.
OCC_HEAD = bvh_of(("kopf", "nase", "sklera", "iris", "haar"))
OCC_HAT = bvh_of(("hut",))
OCC_BEARD = bvh_of(("bart",))
OCC_SCHNAUZER = bvh_of(("schnauzer_",))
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
    mb, mv = blocked(mund, OCC_BEARD, c)
    ms, msv = blocked(mund, OCC_SCHNAUZER, c)
    print(f"AUGEN-FREI az{az}: Brauen (+{MARGIN}) vom Hut verdeckt {bb}/{bv} | "
          f"Augen verdeckt {ab}/{av} (alle 0)")
    print(f"LIPPE-SICHTBAR az{az}: vom Bart verdeckt {mb}/{mv} | vom Schnauzer verdeckt "
          f"{ms}/{msv} = {100*ms/max(msv,1):.0f}% (Bart 0, Schnauzer <= 50%)")
    assert ms / max(msv, 1) <= 0.50, f"Schnauzer verdeckt die Unterlippe (az{az})"
    # IRIS-SICHTBAR: Brauen duerfen die Augen anschneiden, aber nicht schliessen
    ib, iv = blocked(iris, OCC_BROWS, c)
    print(f"IRIS-SICHTBAR az{az}: von den Brauen verdeckt {ib}/{iv} = {100*ib/max(iv,1):.0f}% (<= 40%)")
    assert iv > 0 and ib / iv <= 0.40, f"Brauen verdecken die Iris zu stark (az{az})"
    assert bv > 0 and av > 0 and mv > 0, f"Gesicht aus az{az} nicht sichtbar?"
    assert bb == 0 and ab == 0, f"Hutkrempe verdeckt Brauen/Augen (az{az})"
    assert mb == 0, f"Bart verdeckt die Unterlippe (az{az})"
    if ANIME:
        OCC_BANGS = bvh_of(("bueschel_",))
        pb, pv = blocked(brauen, OCC_BANGS, c)
        pa, pav = blocked(augen, OCC_BANGS, c)
        print(f"PONY-FREI az{az}: Brauen vom Haar verdeckt {pb}/{pv} = {100*pb/max(pv,1):.0f}% "
              f"(<= 20%) | Augen {pa}/{pav} (0)")
        assert pa == 0 and pb / max(pv, 1) <= 0.20, f"Pony verdeckt Augen/Brauen (az{az})"

if POSE != "ref":
    # --- GESICHT-FREI (Posen): Schwert, Schild, Arme, Faeuste verdecken weder
    # Augen noch Brauen; den Mund hoechstens zu 20 % (Spielkamera + Front)
    OCC_GEAR = bvh_of(("schwert", "schild", "hand", "arm_", "armschiene", "aermel", "schulter"))
    for az in (0, 45, 315):
        c = cam_dir(az)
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
    _sp = obj_pts(("schwert",))
    print(f"POSE {POSE}: Schwert z {min(p.z for p in _sp):.3f}..{max(p.z for p in _sp):.3f} | "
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
        "skin":  dict(tint=(0.88, 0.64, 0.62), hi=0.0, rim=0.10, thr=0.10),
        "nose":  dict(tint=(0.88, 0.64, 0.62), hi=0.0, rim=0.10, thr=0.10),
        # Haar/Bart: niedrigere Licht-Schwelle -> Bart-Vorderseite liegt im Licht,
        # Schatten nur unter Kinn/Krempe (sonst war der ganze Bart ein dunkler Block)
        "hair":  dict(tint=(0.52, 0.46, 0.58), hi=0.0, rim=0.0, band=True, thr=0.10),
        "hair_base": dict(tint=(0.60, 0.55, 0.66), hi=0.0, rim=0.0, thr=0.10),
        "beard": dict(tint=(0.52, 0.46, 0.58), hi=0.0, rim=0.0, band=True, thr=0.10, bent=True),
        "blue":  dict(tint=(0.50, 0.52, 0.78), hi=0.0, rim=0.22),
        "blue_d": dict(tint=(0.50, 0.52, 0.78), hi=0.0, rim=0.22),
        "leath": dict(tint=(0.56, 0.48, 0.56), hi=0.45, hi_thr=0.70, rim=0.10),
        "leath_d": dict(tint=(0.56, 0.48, 0.56), hi=0.45, hi_thr=0.70, rim=0.10),
        "wood":  dict(tint=(0.56, 0.48, 0.56), hi=0.30, hi_thr=0.75, rim=0.0),
        "steel": dict(tint=(0.60, 0.64, 0.82), hi=0.90, hi_thr=0.50, rim=0.0),
        "steel_d": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.0),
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
            hc = Vector([min(1.0, c * 2.1 + 0.07) for c in base])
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
        e[0].position, e[0].color = 0.0, (0.13, 0.36, 0.70, 1)
        e[1].position, e[1].color = 0.38, (0.035, 0.13, 0.38, 1)
        e3 = e.new(0.78); e3.color = (0.010, 0.035, 0.12, 1)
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
                "hut_rand": 0.010, "hut_bolzen": 0.008, "hut_visierkante": 0.010, "schild_buckel": 0.009, "brustkreuz": 0.007, "hut_deckkante": 0.008, "hut_decksaum": 0.009, "mund_hoehle": 0.005}
    OL_SKIP = ("glanz", "iris", "ohr_innen", "nase_fluegel", "nase_ruecken", "wimper", "bartlinie", "linie_",
               "mund_zaehne", "mund_zunge", "hut_schlitz", "schwert_kehle")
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
                               "glanz", "ohr", "bartlinie", "bueschel", "linie_", "mund_")):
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
# Nach links schauend = Spiegelbild (wie beim Archer): so liegt das Schwert in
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
    cam_data.ortho_scale = 1.30
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.cycles.samples = 96
    shoot(Vector((0, 0, 2.08)), 72, 0, os.path.join(OUT, "sheet_FACE.png"))
elif stage == "gesicht":
    # Schnell-Iteration am Gesicht: Front (wie sheet_FACE) + 3/4 aus der Spielkamera
    cam_data.ortho_scale = 1.30
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.cycles.samples = 96
    shoot(Vector((0, 0, 2.08)), 72, 0, os.path.join(OUT, "gesicht_front.png"))
    shoot(Vector((0, 0, 2.08)), 60, 315, os.path.join(OUT, "gesicht_az315.png"))
    shoot(Vector((0, 0, 2.08)), 72, 270, os.path.join(OUT, "gesicht_seite.png"))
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
    for az_deg in (45, 135, 315):
        el_, az_ = math.radians(60), math.radians(az_deg)
        Cdir = Vector((math.sin(el_) * math.sin(az_), math.sin(el_) * math.cos(az_), math.cos(el_)))
        u_ax = Vector((0, 0, 1)).cross(Cdir).normalized()
        w_ax = Cdir.cross(u_ax).normalized()
        cu = [p.dot(u_ax) for p in allp]; cw = [p.dot(w_ax) for p in allp]
        target = (u_ax * (max(cu) + min(cu)) / 2 + w_ax * (max(cw) + min(cw)) / 2
                  + Cdir * Cdir.dot(Vector((0, 0, T * 0.5))))
        cam_data.ortho_scale = 1.13 * max(max(cu) - min(cu), max(cw) - min(cw))
        print(f"ORTHO {POSE} az{az_deg}: {cam_data.ortho_scale:.4f} (Figur T {T:.3f})")
        shoot(target, 60, az_deg, os.path.join(OUT, f"pose_{POSE}_az{az_deg}.png"))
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
