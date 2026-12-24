# -*- coding: utf-8 -*-
"""AXTKAEMPFER (Menschen-Koenigreich, Einheit `axeman`) - Referenz-Figur (Anime-Look, ART_STYLE).

Gleicher Koerper, Kopf, Fausthaltung, Cel-Shader, Konturen und Pruefungen wie der
abgenommene Speerkaempfer (speerkaempfer_figur.py). Eigen:
  * HAAR strohblond, wild zurueckgeworfene Maehne, hoch angesetzter langer geflochtener
    Zopf mit blauem Band (Signatur-Accessoire), schmaler geschorener Streifen ueber dem Ohr
  * GESICHT wild und kantig: eisblaue Augen, Narbe auf der Stirn, blaue Kriegsbemalung,
    gefletschte Zaehne, kurzer kantiger Vollbart mit buschigem Schnauzer
  * KLEIDUNG blaue Tunika mit Zackensaum, dicker Fellkragen, Schaerpe mit runder
    Stahlschnalle, Fellstiefel, eine blaue Schulterplatte mit Dornen links,
    kurzer ausgefranster Umhang
  * DOPPELAXT rechts, zweihaendige Streitaxt mit zwei riesigen Blaettern; kein Schild, kein Helm

Aufruf:
  blender -b --factory-startup --python axtkaempfer_figur.py -- <outdir> [stage] [soft]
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
ANIME = True                               # den Axtkaempfer gibt es nur im Anime-Look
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
cp.COL_HAIR = (0.80, 0.55, 0.22)             # strohblond (heller als die Goldkanten)
M = cp.make_materials()
# Stahl #A9AEB6 (linear), matt — kein Chrom (ART_STYLE 2.3)
# matt (ART_STYLE 2.3: kein Chrom) -> wenig Metallic, damit die weisse Welt
# nicht als Chromspiegelung auf Kuppel/Klinge erscheint
if ANIME:
    # v07: Kalotte/Nacken sind nur noch dunkle Fuellung UNTER den Buescheln ->
    # Luecken zwischen den Buescheln lesen als Tiefe
    M["HAIR_BASE"] = cp.mat("hair_base", (0.60, 0.36, 0.17), rough=0.95)      # geschorene Schlaefen
    # v09 eigenes Bart-Material: Licht aus geglaetteter, nach vorn-oben
    # gebogener Normale (Attribut "bn") -> saubere Licht-/Schattenkante
    M["BEARD"] = cp.mat("beard", cp.COL_HAIR, rough=0.95)
# offener Mund (Angriff/Sieg): "line_" -> im Anime-Look flach/ungeschattet
M["MOUTH"] = cp.mat("line_mund", (0.20, 0.035, 0.030), rough=0.9)
M["TONGUE"] = cp.mat("zunge", (0.78, 0.30, 0.27), rough=0.7)
M["STEEL"] = cp.mat("steel", (0.35, 0.385, 0.43), rough=0.62, metal=0.35, spec=0.3)
M["STEEL_M"] = cp.mat("steel_matt", (0.35, 0.385, 0.43), rough=0.62, metal=0.35, spec=0.3)     # Stirnplatte: ohne Glanzfleck
M["STEEL_D"] = cp.mat("steel_d", (0.17, 0.19, 0.225), rough=0.62, metal=0.35, spec=0.3)   # Kanten, Nieten
M["STEEL_L"] = cp.mat("steel_l", (0.66, 0.71, 0.78), rough=0.62, metal=0.35, spec=0.3)    # geschliffene Schneide
M["FUR"] = cp.mat("fur", (0.60, 0.55, 0.48), rough=0.95)                                 # Wolfsfell
M["BLUE_G"] = cp.mat("blue_g", (0.045, 0.24, 0.72), rough=0.4)                           # Edelstein
M["FUR_LINE"] = cp.mat("line_fur", (0.20, 0.17, 0.15), rough=0.9)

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
# Axtachse: 17 Grad nach aussen und 20 nach vorn, damit das innere Blatt auch in der
# 3/4-Ansicht frei neben dem Kopf steht (Umriss-Test)
SW_TILT_OUT = 17.0
SW_TILT_FWD = 20.0
D_SW = Vector((math.sin(math.radians(SW_TILT_OUT)), math.sin(math.radians(SW_TILT_FWD)),
               math.cos(math.radians(SW_TILT_OUT)))).normalized()
# Breitenrichtung der Blaetter: zwischen Front- und 3/4-Ansicht -> in beiden breit zu sehen
PHI_W = 26.0
_w0 = Vector((math.cos(math.radians(PHI_W)), math.sin(math.radians(PHI_W)), 0.0))
W_SW = (_w0 - D_SW * _w0.dot(D_SW)).normalized()     # Breite (Blatt links/rechts)
N_SW = D_SW.cross(W_SW).normalized()                  # Blatt-Flachseite
# freie linke Faust: Handflaeche zum Koerper
N_SH = Vector((-1.0, 0.0, 0.0))

# === FAUST-ORIENTIERUNG (Faeustlings-Faust W4, lokal z = Griffachse) ==========
# Links wie der abgenommene Archer-Bogenarm (z nach unten); rechts das
# SPIEGELBILD (mirror=True) — Knoechel-Wulste zeigen nach aussen-vorn.
ROT = {
    "R": cp.orient_matrix(-D_SW, Vector((-0.5, -0.866, 0.0)), mirror=True),
    "L": cp.orient_matrix(Vector((0, 0, -1)), -N_SH),   # Handflaeche zum Koerper
}
# === POSEN ====================================================================
# Je Pose: Faustmitten, Ellbogen-Richtung (Pol), Speerachse + Breitenrichtung,
# Handflaechen-Richtung rechts, Schild-Normale + Griffachse, Beinstellung
# (Ausfallschritt/Grätsche als Scherung ab der Huefte, Stiefel folgen), Mund.
# Arme in Posen: Oberarm LU + Unterarm LF (bis Faustmitte) = Referenz-Armlaenge,
# Ellbogen per Zwei-Knochen-IK -> Speer/Schild lassen sich halten, ohne dass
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
# GRIFF = Stelle der rechten Faust am Schaft (0 = Referenz, + = weiter oben Richtung Axtkopf);
# LINKS = Stelle der linken Faust am Schaft (None = linke Faust frei);
# WEHEN / WEHEN_U / TUCH = Versatz der Enden von Zopf+Baendern (Kopf), Umhang und Axttuch; WELLE = Flatterphase
GRIFF, LINKS = 0.0, None
WEHEN, WEHEN_U, TUCH, WELLE = Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0)), 0.0


def rot_links(d, faust):
    """linke Faust am Schaft: Griffachse = Schaft, Handflaeche quer zu Schaft und Unterarm nach unten"""
    return cp.orient_matrix(-d, -d.cross((faust - SH["L"]).normalized()))


if POSE != "ref":
    P = {
        # Blatt-Breitseite nach vorn/hinten (width y): in az45 UND az135 nie auf der Kante.
        # Wache: die Axt steht neben ihm auf dem Knauf, linke Faust in die Huefte gestemmt
        "idle": dict(fist={"R": (0.93, 0.18, 1.07), "L": (-0.70, 0.20, 0.96)}, pole={"R": (0.2, -1.0, -0.3), "L": (-1.0, -0.45, 0.1)},
                     sword=(0.20, 0.02, 0.98), width=(0.0, 1.0, 0.0), palm=(-1.0, 0.0, 0.3), griff=0.36, achse=(0.25, 0.75, -0.6), innen=(0.9, -0.3, 0.0)),
        # Lauf: Axt einhaendig schraeg neben dem Kopf, linke Faust schwingt mit, Zopf und Umhang wehen
        "walk": dict(fist={"R": (0.86, 0.34, 1.14), "L": (-0.74, 0.40, 1.10)}, pole={"R": (0.2, -1.0, -0.3), "L": (-0.6, -0.8, -0.6)},
                     sword=(0.40, -0.10, 0.90), width=(0.0, 1.0, 0.0), palm=(-0.8, 0.0, 0.5), griff=0.10, achse=(0.2, -0.3, -1.0), innen=(1.0, 0.2, 0.0),
                     stride={"R": 0.30, "L": -0.30}, wehen=(0.02, -0.26, 0.42), umhang=(0.0, -0.30, 0.16), tuch=(0.0, -0.20, 0.12)),
        # Angriff: Ausfallschritt, Axt ueber die rechte Schulter ausgeholt, Kampfschrei (der beidhaendige
        # Schwung steht in bewegung_daten.py: in Ruhe zeigt der Schaft dabei genau zur Kamera)
        "attack": dict(fist={"R": (0.84, 0.18, 1.62), "L": (-0.66, 0.48, 1.22)}, pole={"R": (0.6, -0.8, -0.6), "L": (-0.6, -0.6, -0.8)},
                       sword=(0.16, -0.42, 0.90), width=(0.0, 0.9, 0.4), palm=(-1.0, 0.2, 0.0), griff=0.10, achse=(0.2, -0.2, -1.0), innen=(1.0, 0.2, 0.0),
                       stride={"R": -0.26, "L": 0.30}, spread=0.16, toe=18.0, mouth=True, wehen=(-0.04, -0.14, 0.26), umhang=(-0.03, -0.20, 0.08), tuch=(0.0, -0.12, 0.05)),
        # Sieg: Axt in den Himmel gereckt, linke Faust geballt oben
        "victory": dict(fist={"R": (1.045, 0.04, 1.655), "L": (-1.00, 0.12, 1.66)}, pole={"R": (0.3, -0.3, -1.0), "L": (-0.3, -0.3, -1.0)},
                        sword=(-0.12, -0.05, 1.0), width=(0.0, 1.0, 0.0), palm=(-1.0, 0.0, 0.0), griff=0.0, achse=(0.3, 0.9, -0.2), innen=(1.0, -0.3, 0.0),
                        mouth=True, wehen=(0.0, -0.06, 0.10), umhang=(0.0, -0.08, 0.02)),
    }[POSE]
    GRIFF, LINKS = P["griff"], P.get("links")
    WEHEN, WEHEN_U, TUCH = (Vector(P.get(k, (0.0, 0.0, 0.0))) for k in ("wehen", "umhang", "tuch"))
    FIST_C = {k: Vector(v) for k, v in P["fist"].items()}
    POLE = {k: Vector(v) for k, v in P["pole"].items()}
    D_SW = Vector(P["sword"]).normalized()
    _w0 = Vector(P["width"])
    W_SW = (_w0 - D_SW * _w0.dot(D_SW)).normalized()
    N_SW = D_SW.cross(W_SW).normalized()
    PALM_R = Vector(P["palm"])
    if LINKS is not None:
        FIST_C["L"] = FIST_C["R"] + D_SW * (LINKS - GRIFF)
    ROT = {"R": cp.orient_matrix(-D_SW, PALM_R, mirror=True),
           "L": rot_links(D_SW, FIST_C["L"]) if LINKS is not None else cp.orient_matrix(Vector(P["achse"]), Vector(P["innen"]))}
    STRIDE = P.get("stride", STRIDE)
    SPREAD = P.get("spread", 0.0)
    TOE_OUT_P = P.get("toe")
    MOUTH_OPEN = P.get("mouth", False)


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
bisect_keep(haar, (0, 0, -0.045), (0, -0.66, 1), keep_positive=True)
bisect_keep(haar, (0, 0.250, 0), (0, -1, 0.10), keep_positive=True)      # Stirn bleibt Haut
head_objs.append(haar)
# === GESICHT: wild und kantig ================================================
M["NOSE"] = cp.mat("nose", (0.81, 0.46, 0.32), rough=0.95)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)


drop(("sklera", "iris", "glanz", "Braue_", "nase", "MundDecal", "ohr"))
# gefletschte Zaehne zwischen Schnauzer und Kinnbart
LIP_Z = -0.238
_my = cp.yface(0, LIP_Z)
head_objs.append(cp.sphere("lippe", (0, _my + 0.004, LIP_Z), 1.0, M["MOUTH"], scale=(0.125, 0.034, 0.052)))
head_objs.append(cp.sphere("mund_zaehne", (0, _my + 0.016, LIP_Z + 0.004), 1.0, M["WHITE"], scale=(0.104, 0.030, 0.032)))
# Ohren (wie der Milizionaer)
for sgn in (1, -1):
    _ex = sgn * (HR * HSX - 0.012); _rot = Euler((math.radians(-12), sgn * math.radians(-14), 0)).to_matrix()
    for _o in (cp.sphere("ohr", (_ex + sgn * 0.022, -0.035, 0.010), 1.0, M["SKIN"], scale=(0.034, 0.070, 0.112)),
               cp.sphere("ohr_innen", (_ex + sgn * 0.044, -0.029, 0.006), 1.0, M["NOSE"], scale=(0.014, 0.042, 0.074))):
        for v in _o.data.vertices:
            v.co = _rot @ v.co
        head_objs.append(_o)

# === v06 ANIME-GESICHT (nur mit Argument "anime") ============================
# Scharfe Anime-Augen: Augapfel oben schraeg abgeschnitten (innen tiefer ->
# entschlossener Blick, keine Kulleraugen), dicker Wimpernstrich mit Schwung
# am Aussenwinkel, hochovale Iris mit Verlauf + Pupille + zwei Glanzpunkte;
# schmale, spitz auslaufende Brauen; kleine Anime-Nase.
if ANIME:
    drop(("sklera", "iris", "glanz", "Braue_", "nase"))
    M["LASH"] = cp.mat("line_lash", (0.040, 0.020, 0.012), rough=0.9)
    M["IRIS_A"] = cp.mat("iris_anime", (0.10, 0.36, 0.60), rough=0.3)
    M["PUPIL"] = cp.mat("iris_pupil", (0.025, 0.010, 0.005), rough=0.3)
    M["BROW"] = cp.mat("hair_brow", (0.36, 0.165, 0.040), rough=0.95)
    AEX, AEZ = 0.168, 0.030
    ARX, ARY, ARZ = 0.124, 0.058, 0.130
    LID_SLOPE, LID_H = 0.30, 0.50          # Lidkante: Steigung nach aussen, Hoehe (x ARZ)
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
            z = 0.132 + 0.050 * xn - 0.012 * xn ** 2
            r = 0.033 * (1.0 - 0.78 * (xn + 1) / 2) + 0.004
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

    M["HAIR_LINE"] = cp.mat("line_hair", (0.24, 0.105, 0.022), rough=0.9)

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

    def strang(name, C, w0, th0, curl=0.40, k=32, hl_t=0.45, ol_t=0.40, lines=(), dk_t=0.0, teeth=3, stoff="HAIR", ziel=None, blatt=False):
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
            if blatt:                                  # beidseitig spitz (Flechten)
                w = 1.15 * w0 * math.sin(math.pi * (0.04 + 0.94 * t ** 0.80)) ** 0.75; th = th0 * math.sin(math.pi * (0.04 + 0.94 * t)) ** 0.6 + 0.002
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
        me.materials.append(M[stoff])
        ziel = head_objs if ziel is None else ziel
        ziel.append(o)
        # gezeichnete Straehnenlinien auf der Oberseite, laufen zur Spitze zusammen
        for li, (cl, ta, tb) in enumerate(lines):
            i0, i1 = int(ta * n), min(int(tb * n), n - 1)
            sa_ = math.sqrt(max(0.0, 1.0 - cl * cl)); pts = []
            for i in range(i0, i1 + 1):
                p_, B_, N2, w, th = frames[i]
                q = p_ + B_ * (w * cl) + N2 * (th * sa_ - curl * w * cl * cl + 0.0030)
                s_ = (i - i0) / max(1, i1 - i0)
                pts.append((q, 0.0042 * max(0.15, math.sin(math.pi * s_)) ** 0.6))
            ziel.append(cp.tube(pts, f"linie_{name}_{li}", M["HAIR_LINE" if stoff == "HAIR" else "FUR_LINE"], bevres=3))
        return o

    def bez(p, t):
        a, b, c, d_ = (Vector(q) for q in p); u = 1 - t
        return a * u ** 3 + b * (3 * u * u * t) + c * (3 * u * t * t) + d_ * t ** 3

    def locke(name, p, w, mitte=(0.0, 0.0, 0.0), n=48, **kw):
        """Freies Bueschel entlang einer Bezier-Kurve; die Flachseite schaut von "mitte" weg."""
        C = [(bez(p, i / n), (bez(p, i / n) - Vector(mitte)).normalized()) for i in range(n + 1)]
        return strang(name, C, w, kw.pop("th0", 0.050), **kw)

    # --- MAEHNE: nur auf dem Oberkopf, von der Stirn nach hinten gekaemmt ------
    def oben_pt(a, v):
        """a = seitlicher Winkel, v = Winkel von vorn (0) ueber den Scheitel (90) nach hinten (180 Grad)."""
        v = math.radians(v)
        return Vector((RH[0] * math.sin(a), RH[1] * math.cos(a) * math.cos(v), RH[2] * math.cos(a) * math.sin(v)))

    def maehne(name, a0, v0, a1, v1, w, hub, ende, n=48, **kw):
        C = []
        for i in range(n + 1):
            t = i / n
            ps = oben_pt(a0 + (a1 - a0) * t * t * (3 - 2 * t), v0 + (v1 - v0) * t); nr = ell_normal(ps, Vector(), RH)
            k_ = min(1.0, t / 0.16)                        # Ansatz steckt im Kopf -> keine stumpfe Kante
            C.append((ps + nr * (-0.050 + 0.062 * k_ + hub * math.sin(math.pi * min(1.0, t * 1.15)) ** 0.8 + ende * t ** 2), nr))
        return strang(name, C, w, kw.pop("th0", 0.050), **kw)

    _a = [[oben_pt(-0.50 + 1.00 * k / 24, 47 + 130 * i / 40 + 5 * math.cos(math.pi * (k / 24 - 0.5) * 2)) for k in range(25)] for i in range(41)]
    HAAR_GRUND = [[q + ell_normal(q, Vector(), RH) * 0.014 for q in r] for r in _a]
    LN3 = ((-0.42, 0.14, 0.88), (0.06, 0.22, 0.94), (0.48, 0.16, 0.90))
    # Nacken und Hinterkopf: nach oben zum hoch angesetzten Zopf gekaemmt
    ZOPF_V = 128
    def zum_zopf(name, u0, z0, w, seite=0.0, **kw):
        a = surf_pt(u0, z0); b = oben_pt(seite, ZOPF_V); C = []
        qa, qb = [Vector((q.x / RH[0], q.y / RH[1], q.z / RH[2])).normalized() for q in (a, b)]
        for i in range(49):
            t = i / 48; d_ = qa.slerp(qb, t * 0.96); ps = Vector((d_.x * RH[0], d_.y * RH[1], d_.z * RH[2])); nr = ell_normal(ps, Vector(), RH)
            k_ = min(1.0, t / 0.14)
            C.append((ps + nr * (-0.040 + 0.056 * k_ + 0.050 * math.sin(math.pi * min(1.0, t * 1.1)) + 0.05 * t ** 2), nr))
        return strang(name, C, w, kw.pop("th0", 0.050), **kw)

    for j, (u0, z0, w, q) in enumerate(((math.pi, -0.330, 0.150, 0.0), (2.62, -0.300, 0.150, 0.04), (-2.62, -0.300, 0.150, -0.04), (2.16, -0.180, 0.150, 0.08), (-2.16, -0.180, 0.150, -0.08),
                                         (1.84, 0.040, 0.135, 0.12), (-1.84, 0.040, 0.135, -0.12), (1.50, 0.190, 0.130, 0.16), (-1.50, 0.190, 0.130, -0.16), (1.08, 0.275, 0.130, 0.20), (-1.08, 0.275, 0.130, -0.20))):
        zum_zopf(f"bueschel_h{j}", u0, z0, w, q, hl_t=0.44, ol_t=0.03, lines=LN3, teeth=4)
    for j, (a0, a1) in enumerate(((-0.50, -0.20), (0.50, 0.20), (-0.18, -0.06), (0.18, 0.06))):
        maehne(f"bueschel_m{j}", a0, 70, a1, 134, 0.165, 0.080, 0.05, hl_t=0.44, ol_t=0.05, lines=LN3, teeth=4)
    # Stirnmaehne: kraeftige Bueschel, ueber den Kopf zurueckgeworfen, die Spitzen stehen wild ab
    for j, (a0, a1, w, hoch, v1, l_) in enumerate(((-0.52, -0.62, 0.120, 1.18, 112, 1.16), (0.50, 0.92, 0.120, 1.20, 96, 1.42), (-0.32, -0.26, 0.142, 1.34, 122, 1.30),
                                                   (0.32, 0.68, 0.138, 1.36, 106, 1.50), (-0.11, 0.06, 0.150, 1.48, 122, 1.46), (0.12, 0.40, 0.150, 1.48, 114, 1.58))):
        locke(f"bueschel_v{j}", (oben_pt(a0, 45) * 0.90, oben_pt(a0, 48) * hoch, oben_pt(0.5 * (a0 + a1), 0.74 * v1) * (0.58 * hoch + 0.52 * l_), oben_pt(a1, v1) * l_), w, th0=0.070, hl_t=0.42, ol_t=0.03, lines=LN3, teeth=4)
    # lose Straehnen: zwei fallen in die Stirn, je eine vor die Ohren
    locke("bueschel_los_0", ((0.10, 0.30, 0.36), (0.18, 0.66, 0.56), (0.33, 0.64, 0.40), (0.360, 0.455, 0.165)), 0.056, th0=0.036, hl_t=0.44, ol_t=0.03, lines=((0.0, 0.25, 0.90),), teeth=2)
    locke("bueschel_los_1", ((-0.02, 0.30, 0.37), (0.02, 0.64, 0.55), (0.14, 0.66, 0.42), (0.175, 0.52, 0.225)), 0.042, th0=0.030, hl_t=0.44, ol_t=0.03, teeth=2)
    for sg in (1, -1):
        locke(f"bueschel_schlaefe_{sg}", ((sg * 0.40, 0.20, 0.27), (sg * 0.50, 0.28, 0.22), (sg * 0.565, 0.24, 0.06), (sg * 0.520, 0.20, -0.09)), 0.052, th0=0.034, hl_t=0.44, ol_t=0.03,
              lines=((0.0, 0.25, 0.90),), teeth=2)

    # --- FLECHTEN: abwechselnd links/rechts liegende Bueschel um einen Kern -----
    def flechte(name, p, teile, w0, w1, t0, t1, dick, quer=(1.0, 0.0, 0.0), aussen=None, hl=0.42):
        """p = Bezier-Punkte, t0/t1 = Anfang und Ende des geflochtenen Teils (danach Quaste)."""
        dt = (t1 - t0) / teile; Q = Vector(quer)
        def rahmen(t):
            T_ = (bez(p, min(1.0, t + 0.01)) - bez(p, max(0.0, t - 0.01))).normalized()
            q_ = (Q - T_ * Q.dot(T_)).normalized(); N_ = q_.cross(T_)
            return bez(p, max(0.0, min(1.0, t))), q_, (N_ if aussen is None or N_.dot(Vector(aussen)) > 0 else -N_)
        head_objs.append(cp.tube([(bez(p, t1 * k / 16), (w0 + (w1 - w0) * k / 16) * 0.62) for k in range(17)], name + "_kern", M["HAIR"], bevres=8))
        for i in range(teile + 1):
            for vs in (1, -1):                                       # Aussen- und Innenseite des Zopfs
                sg = (1 if i % 2 else -1) * vs; C = []; w = w0 + (w1 - w0) * i / teile
                for k in range(33):
                    q = k / 32; c_, q_, n_ = rahmen(t0 + (i - 1.05 + 2.10 * q) * dt)
                    lat = sg * w * (0.80 * math.cos(math.pi * 0.80 * q) + 0.10); hoch = w * (0.22 + 0.62 * math.sin(math.pi * q ** 0.85))
                    C.append((c_ + q_ * lat + n_ * (vs * hoch), (n_ * vs + q_ * (0.45 * sg * (1 - q))).normalized()))
                strang(f"{name}_{i}_{'a' if vs > 0 else 'i'}", C, w * 0.66, dick * w, curl=0.18, k=24, hl_t=hl, ol_t=0.0, lines=((-0.15, 0.22, 0.84),), teeth=2, blatt=True)
        return rahmen

    # langer ZOPF: aus der Maehne nach hinten, haengt frei ueber den Ruecken
    ZP = [Vector(q) for q in ((0.0, -0.27, 0.42), (0.0, -0.78, 0.86), (0.02, -1.04, 0.02), (0.08, -0.74, -0.98))]
    ZP = [q + WEHEN * (k / 3) for k, q in enumerate(ZP)]
    zopf = flechte("zopf", ZP, 9, 0.150, 0.098, 0.20, 0.80, 0.50, aussen=(0, -1, 0), hl=0.50)
    # kleine Anime-Nase
    _nz = -0.070
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.010, _nz), 1.0, M["NOSE"],
                               scale=(0.062, 0.070, 0.060)))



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


# --- HAARGRUND, BART, KRIEGSBEMALUNG (kopf-lokal) -------------------------------
head_objs.append(netz("bueschel_ansatz", HAAR_GRUND, M["HAIR"], dicke=0.020))


def zwischen(x, tab):
    for (x0, y0), (x1, y1) in zip(tab, tab[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return tab[-1][1]


def bart_oben(u):
    """Oberkante des Bartansatzes: unter der Lippe, ueber die Wangen hinauf zur Kotelette."""
    return zwischen(abs(u), ((0.0, -0.312), (0.26, -0.300), (0.60, -0.245), (0.95, -0.170), (1.20, -0.050), (1.45, 0.110)))


head_objs.append(netz("bart_grund", [[(lambda q: q + ell_normal(q, Vector(), RH) * 0.018)(surf_pt(u, bart_oben(u) + (-0.485 - bart_oben(u)) * i / 16))
                                      for u in [-1.45 + 2.90 * k / 60 for k in range(61)]] for i in range(17)], M["HAIR_BASE"], dicke=0.016))


def bartlocke(name, u0, z0, ende, w, bauch=0.10, **kw):
    a = surf_pt(u0, z0); nr = ell_normal(a, Vector(), RH); a = a + nr * 0.012; e = Vector(ende)
    locke(name, (a, a + nr * bauch * 0.6 + Vector((0, 0, -0.10)), e + nr * bauch + Vector((0, 0, 0.14)), e), w, mitte=(0.0, 0.0, -0.20), **kw)


BL = ((-0.34, 0.24, 0.92), (0.30, 0.18, 0.88))
for sg in (1, -1):                                   # von hinten nach vorn: jede Lage liegt auf der vorigen
    sd = 'R' if sg > 0 else 'L'
    for j, (u0, z0, e, w, b) in enumerate(((1.40, 0.110, (0.480, 0.13, -0.270), 0.074, 0.03), (1.20, -0.050, (0.425, 0.25, -0.385), 0.086, 0.04),
                                           (0.95, -0.170, (0.330, 0.36, -0.475), 0.092, 0.05), (0.66, -0.235, (0.215, 0.44, -0.555), 0.094, 0.06),
                                           (0.26, -0.300, (0.075, 0.50, -0.620), 0.098, 0.07))):
        bartlocke(f"bart_{sd}{j}", sg * u0, z0, (sg * e[0], e[1], e[2]), w, b, th0=0.046, hl_t=0.40, ol_t=0.02, lines=BL, teeth=3)
bartlocke("bart_mitte", 0.0, -0.345, (0.0, 0.53, -0.680), 0.090, 0.07, th0=0.050, hl_t=0.42, ol_t=0.02, lines=BL, teeth=3)
# Schnauzer: kurz und buschig, Spitzen nach unten aussen, Zaehne bleiben sichtbar
for sg in (1, -1):
    sd = 'R' if sg > 0 else 'L'
    locke(f"schnauzer_{sd}0", ((sg * 0.002, 0.478, -0.138), (sg * 0.10, 0.575, -0.112), (sg * 0.215, 0.555, -0.155), (sg * 0.262, 0.455, -0.305)), 0.050, mitte=(0, 0, -0.1),
          th0=0.044, hl_t=0.42, ol_t=0.0, lines=((0.10, 0.20, 0.88),), teeth=2)


def zopfring(name, p, t, r, h, material):
    """Metallring um einen Zopf an der Stelle t."""
    a, b = bez(p, t - 0.02), bez(p, t + 0.02); T_ = (b - a).normalized(); c = bez(p, t)
    head_objs.append(cp.tube([(c - T_ * h, r * 0.94), (c - T_ * h * 0.4, r * 1.06), (c + T_ * h * 0.4, r * 1.06), (c + T_ * h, r * 0.94)], name, material, bevres=10))
    return c, T_


def quaste(name, p, t0, w):
    """offenes Zopfende unter dem Ring: drei spitze Bueschel"""
    a, T_ = bez(p, t0), (bez(p, t0 + 0.02) - bez(p, t0 - 0.02)).normalized(); L = (bez(p, 1.0) - a).length
    vorn = Vector((0, 1 if a.y > 0 else -1, 0))
    for j, (x, y) in enumerate(((-0.55, 0.0), (0.55, 0.0), (0.0, 0.35))):
        e = a + T_ * L * (1.0 if j == 2 else 0.80) + Vector((x * w * 1.5, 0, 0)) + vorn * (y * w)
        for vs in (1, -1):
            C = [((a * (1 - q) + e * q) + Vector((x * w * 1.1 * math.sin(math.pi * q), 0, 0)) + vorn * (y * w * math.sin(math.pi * q) + vs * 0.012), vorn * vs) for q in [i / 24 for i in range(25)]]
            strang(f"{name}_quaste_{j}{'a' if vs > 0 else 'i'}", C, w * 0.75, w * 0.55, curl=0.2, k=24, hl_t=0.40, ol_t=0.0, teeth=2)


zopfring("zopf_ring", ZP, 0.850, 0.112, 0.046, M["GOLD"]); quaste("zopf", ZP, 0.875, 0.105)
# blaues Band am Zopfansatz: breite Wicklung + zwei flatternde Enden
_zc, _zt = zopfring("zopf_wickel", ZP, 0.130, 0.135, 0.060, M["BLUE"])


def band(name, pts, b0, b1, dreh, wehen=None):
    """Tuchband entlang einer Kurve, wird breiter, Ende als Schwalbenschwanz mit Goldkante."""
    wehen = WEHEN if wehen is None else wehen
    def b3(t):
        return bez([Vector(p) + wehen * (k / 3) for k, p in enumerate(pts)], t)
    rows = []
    for i in range(41):
        r = []
        for k in range(13):
            w = -1 + 2 * k / 12; t = i / 40 * (1.0 - 0.13 * (1 - abs(w)))
            p = b3(t); T_ = (b3(min(1, t + 0.01)) - b3(max(0, t - 0.01))).normalized()
            q = Vector((math.cos(dreh), math.sin(dreh), 0)); q = (q - T_ * q.dot(T_)).normalized()
            r.append(p + q * (w * (b0 + (b1 - b0) * t ** 0.7)) + T_.cross(q) * (0.030 * math.sin(2.2 * math.pi * t + 1.3 * w - WELLE) * t))
        rows.append(r)
    o = netz(name, rows, M["BLUE"], dicke=0.020); o.data.materials.append(M["GOLD"])
    for i_, p_ in enumerate(o.data.polygons):
        p_.material_index = 1 if i_ // 12 >= 37 else 0
    return o


KX, KY, KZ = _zc
head_objs += [band("band_R", ((KX + 0.06, KY - 0.06, KZ), (KX + 0.30, KY - 0.16, KZ + 0.12), (KX + 0.42, KY - 0.14, KZ - 0.20), (KX + 0.50, KY - 0.04, KZ - 0.56)), 0.045, 0.105, 0.30),
              band("band_L", ((KX - 0.06, KY - 0.06, KZ), (KX - 0.26, KY - 0.18, KZ + 0.10), (KX - 0.36, KY - 0.16, KZ - 0.30), (KX - 0.42, KY - 0.02, KZ - 0.76)), 0.045, 0.105, -0.30)]


def strich(name, pts, r, material):
    """gezeichneter Strich auf der Gesichtshaut, laeuft an beiden Enden spitz zu"""
    n_ = 20; C = []
    for i in range(n_ + 1):
        t = i / n_; u = 1 - t; (x0, z0), (x1, z1), (x2, z2) = pts
        x, z = x0 * u * u + 2 * x1 * u * t + x2 * t * t, z0 * u * u + 2 * z1 * u * t + z2 * t * t
        C.append((Vector((x, cp.yface(x, z) + 0.004 - r * 0.55, z)), r * max(0.12, math.sin(math.pi * (0.06 + 0.88 * t))) ** 0.7))
    head_objs.append(cp.tube(C, name, material, bevres=6))


M["PAINT"] = cp.mat("line_farbe", (0.030, 0.125, 0.42), rough=0.9); M["SCAR"] = cp.mat("line_narbe", (0.60, 0.22, 0.16), rough=0.9)
for sg in (1, -1):                                   # Kriegsbemalung: zwei Krallenstriche je Wange
    strich(f"linie_farbe_{sg}0", ((sg * 0.170, -0.128), (sg * 0.29, -0.142), (sg * 0.440, -0.070)), 0.030, M["PAINT"])
    strich(f"linie_farbe_{sg}1", ((sg * 0.255, -0.200), (sg * 0.34, -0.198), (sg * 0.425, -0.148)), 0.024, M["PAINT"])
head_objs.append(cp.tube([(Vector((x_, _my + 0.0465 - 1.35 * x_ * x_, LIP_Z + 0.004)), 0.0050) for x_ in [-0.088 + 0.176 * k / 12 for k in range(13)]], "linie_zahn", M["MOUTH"], bevres=4))
strich("linie_narbe_0", ((-0.285, 0.310), (-0.250, 0.250), (-0.235, 0.185)), 0.017, M["SCAR"])
strich("linie_narbe_1", ((-0.225, 0.118), (-0.222, 0.112), (-0.218, 0.105)), 0.010, M["SCAR"])
# Ohrring
_or = cp.tube([(Vector((-(HR * HSX + 0.030), -0.030 + 0.034 * math.cos(a), -0.128 + 0.034 * math.sin(a))), 0.011) for a in [2 * math.pi * k / 20 for k in range(20)]], "ohr_ring", M["GOLD"], bevres=6)
_or.data.splines[0].use_cyclic_u = True; _or.data.use_fill_caps = False; head_objs.append(_or)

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
    """Rock mit ZACKIGEM Saum (9 Stoff-Lappen): Saumhoehe und Ausstellung
    wellen gemeinsam -> Falten nur als Silhouettenkante (ART_STYLE 2.3)."""
    evr = cp._steffen_eval(cp.TORSO_PROFILE)
    evF = cp._steffen_eval(cp.TORSO_FRONT)
    evB = cp._steffen_eval(cp.TORSO_BACK)
    Z0, NU, NR, LOBES = 0.83, 180, 20, 9
    bm = bmesh.new()
    grid = []
    for ir in range(NR):
        t = ir / (NR - 1)
        ring = []
        for iu in range(NU):
            u = 2 * math.pi * iu / NU
            w = 1.0 - 2.0 * abs(((LOBES * u / math.pi + 1.0) % 2.0) - 1.0)      # Zacken statt Wellen
            hem = 0.470 - 0.050 * w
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
            f"stiefel_schaft_{side}", M["LEATH"], bevres=12)
    cp.tube([(leg_pt(side, z), r) for z, r in
             ((0.335, 0.186), (0.375, 0.196), (0.415, 0.192))],
            f"stiefel_stulpe_{side}", M["FUR"], bevres=12)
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
for _o in bpy.data.objects:                          # blaue Schaerpe: teilt die blaue Flaeche nicht (2.2)
    if _o.name.startswith("guertel") and _o.data.materials:
        _o.data.materials[0] = M["BLUE_D"]
bpy.data.objects.remove(bpy.data.objects["schnalle"], do_unlink=True)
SY = cp._steffen_eval(cp.TORSO_FRONT)(0.84) + 0.072
_s = uv_sphere("schnalle_scheibe", (0, SY, 0.838), (0.128, 0.040, 0.128), M["STEEL_M"], segs=40, rings=24)
_r = cp.tube([(Vector((0.128 * math.cos(a), SY + 0.006, 0.838 + 0.128 * math.sin(a))), 0.020) for a in [2 * math.pi * k / 32 for k in range(32)]], "schnalle_rand", M["GOLD"], bevres=6)
_r.data.splines[0].use_cyclic_u = True; _r.data.use_fill_caps = False
stern("schnalle_stern", lambda x, y: Vector((x, SY + 0.040 * math.sqrt(max(0.0, 1 - (x * x + y * y) / 0.0164)) + 0.006, 0.838 + y)), 0.090, 0.090, M["GOLD"], 0.014, bauch=0.20)

# === UMHANG: kurz, unten ausgefranst, faellt unter dem Fellkragen heraus =======
def umhang_pt(a, b):
    """a -1..1 quer (hinten herum), b 0 oben .. 1 unten; WEHEN zieht das untere Ende, WELLE laesst es flattern."""
    f = math.radians(-90.0 + 64.0 * a); q = b ** 1.25
    zack = abs(((a * 3.5 + 0.35) % 1.0) * 2.0 - 1.0); lang = 1.0 - 0.115 * zack - 0.05 * math.sin(5.0 * a + 1.0)
    b_ = b * lang; q = b_ ** 1.25
    rx, ry = 0.40 + 0.17 * q, 0.345 + 0.30 * q
    falte = 0.030 * q * math.cos(a * 11.0 - WELLE) + 0.030 * q * math.sin(5.0 * b_ - WELLE)
    return Vector(((rx + falte) * math.cos(f), (ry + falte) * math.sin(f), 1.46 - 0.98 * b_)) + WEHEN_U * (0.9 * q)


netz("umhang", [[umhang_pt(-1 + 2 * k / 84, i / 30) for k in range(85)] for i in range(31)], M["BLUE"], dicke=0.022)

# === FELL: Kragen ueber Brust und Schultern, Stiefelstulpen ===================
def fellbueschel(name, a, b, c, w, nr, **kw):
    fell = []
    C = []
    for i in range(33):
        t = i / 32; u = 1 - t; C.append((a * u * u + b * (2 * u * t) + c * t * t, (nr[0] * u + nr[1] * t).normalized()))
    strang(name, C, w, kw.pop("th0", 0.060), curl=0.30, k=24, stoff="FUR", ziel=fell, hl_t=9.0, **kw)


def fell_ende(a, k):
    """Spitze des Fellkragens in Richtung a (0 = rechts, 90 Grad = vorn), k = Laenge."""
    c_, s_ = math.cos(a), math.sin(a)
    rx = 0.66 if c_ > 0 else 0.60
    return Vector((rx * k * c_, (0.47 if s_ > 0 else 0.50) * k * s_, 1.56 - (0.42 - 0.13 * c_ * c_) * k))


_fk = cp.tube([(Vector((0.30 * math.cos(a), 0.265 * math.sin(a), 1.50)), 0.120) for a in [2 * math.pi * k / 32 for k in range(32)]], "fell_ring", M["FUR"], bevres=10)
_fk.data.splines[0].use_cyclic_u = True; _fk.data.use_fill_caps = False
for lage, (n_, k0, k1, wb, vers) in enumerate(((17, 0.96, 0.84, 0.150, 0.0), (15, 0.78, 0.66, 0.150, 0.5), (13, 0.56, 0.48, 0.135, 0.2))):
    for j in range(n_):
        a_ = 2 * math.pi * (j + vers) / n_ + 0.10; c_, s_ = math.cos(a_), math.sin(a_)
        an = Vector((0.20 * c_, 0.17 * s_, 1.585 + 0.012 * lage)); e_ = fell_ende(a_, k0 if j % 2 else k1)
        mi = Vector((e_.x * 0.86, e_.y * 0.90, 1.605 + 0.030 * lage)); ho = Vector((c_, s_, 0.0))
        fellbueschel(f"fell_{lage}_{j}", an, mi, e_, wb, (Vector((0, 0, 1)), (ho + Vector((0, 0, 0.45))).normalized()), ol_t=0.18, lines=((-0.25, 0.42, 0.92), (0.30, 0.50, 0.90)))
for side, sx in (("R", 1), ("L", -1)):
    for j in range(9):
        a_ = 2 * math.pi * j / 9 + 0.2; ho = Vector((math.cos(a_), math.sin(a_), 0)); m_ = leg_pt(side, 0.350)
        fellbueschel(f"stiefel_fell_{side}{j}", m_ + ho * 0.17 + Vector((0, 0, 0.03)), m_ + ho * 0.235 + Vector((0, 0, 0.0)), m_ + ho * (0.225 if j % 2 else 0.215) + Vector((0, 0, -0.150 if j % 2 else -0.115)),
                     0.082, (ho, ho), th0=0.036, ol_t=0.05)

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

# goldene Armreife um die blossen Oberarme
for side in ("R", "L"):
    if POSE == "ref":
        cp.rod(line_pt(side, 0.262), line_pt(side, 0.300), arm_r_at_t(0.28) + 0.014, M["GOLD"], f"armschiene_{side}_reif", verts=28)
    else:
        cp.rod(SH[side].lerp(ELBOW[side], 0.72), SH[side].lerp(ELBOW[side], 0.86), UPPER_R[-1][1] + 0.016, M["GOLD"], f"armreif_{side}", verts=28)

# === DOPPELAXT (rechte Faust) ==================================================
# Achse s ab Faustmitte: Knauf ueber dem Boden, Schaft durch die Faust, Axtkopf, Dorn
S_KNAUF, S_SCHAFT0, S_SCHAFT1 = -0.690, -0.620, 1.380
S_KOPF, S_DORN = 1.200, 1.810                 # Mitte der Blaetter, Spitze des Dorns
AX_B, AX_H, AX_HT = 0.480, 0.430, 0.052       # Blattweite ab Schaft, halbe Schneidenhoehe, halbe Dicke am Schaft
SCHAFT_R = 0.046
SF = FIST_C["R"]


def sp(s):
    return SF + D_SW * (s - GRIFF)


cp.tube([(sp(S_SCHAFT0), SCHAFT_R), (sp(0.0), SCHAFT_R), (sp(S_SCHAFT1), SCHAFT_R)], "axt_schaft", M["WOOD"], bevres=10)
cp.tube([(sp(S_KNAUF), 0.040), (sp(S_KNAUF + 0.04), 0.066), (sp(S_KNAUF + 0.09), 0.066), (sp(S_KNAUF + 0.13), 0.054)], "axt_knauf", M["GOLD"], bevres=10)
for s_ in (-0.40, 0.33):                             # Lederwicklung mit Goldringen: Griff fuer zwei Haende
    cp.rod(sp(s_ - 0.020), sp(s_ + 0.020), SCHAFT_R + 0.018, M["GOLD"], "axt_ring", verts=24)
cp.tube([(sp(-0.38), SCHAFT_R + 0.008), (sp(0.31), SCHAFT_R + 0.008)], "axt_wicklung", M["LEATH_D"], bevres=10)


def axt_umriss(q, b):
    """Punkt der Blattflaeche: q 0 am Schaft .. 1 an der Schneide, b -1 unten .. 1 oben -> (quer, laengs)."""
    h = 0.105 + (AX_H - 0.105) * q ** 2.1
    return 0.055 + (AX_B - 0.055) * (q * (1.0 - 0.155 * abs(b) ** 2.2 * q)), b * h


def axtblatt(name, sg):
    """Blatt als geschlossener Koerper: innen dick, zur Schneide duenn; geschliffene Schneide heller."""
    NQ, NB = 26, 24; bm = bmesh.new(); L = {}
    for vs in (1, -1):
        for i in range(NQ + 1):
            for k in range(NB + 1):
                q, b = i / NQ, -1 + 2 * k / NB; w, l = axt_umriss(q, b)
                th = (AX_HT * (1.0 - q) ** 0.8 + 0.014) * (1.0 - 0.55 * abs(b) ** 3) if i < NQ else 0.002
                L[vs, i, k] = bm.verts.new(sp(S_KOPF + l) + W_SW * (sg * w) + N_SW * (vs * th))
    fs = {}
    for vs in (1, -1):
        for i in range(NQ):
            for k in range(NB):
                fs[bm.faces.new((L[vs, i, k], L[vs, i + 1, k], L[vs, i + 1, k + 1], L[vs, i, k + 1]))] = i
    for i in range(NQ):
        for k in (0, NB):
            fs[bm.faces.new((L[1, i, k], L[1, i + 1, k], L[-1, i + 1, k], L[-1, i, k]))] = i
    for i in (0, NQ):
        for k in range(NB):
            fs[bm.faces.new((L[1, i, k], L[1, i, k + 1], L[-1, i, k + 1], L[-1, i, k]))] = i
    for f, i in fs.items():
        f.material_index = 1 if i >= NQ * 0.80 else 0; f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    me.materials.append(M["STEEL_M"]); me.materials.append(M["STEEL_L"])
    for vs in (1, -1):                               # goldene Zierkante laengs der Schneide
        cp.tube([((lambda w, l: sp(S_KOPF + l) + W_SW * (sg * w) + N_SW * (vs * (AX_HT * 0.30 + 0.012)))(*axt_umriss(0.76, -0.93 + 1.86 * k / 24)), 0.0125) for k in range(25)],
                f"axt_zier_{sg}{vs}", M["GOLD"], bevres=5)
    return o


for sg in (1, -1):
    axtblatt(f"axt_blatt_{sg}", sg)
cp.tube([(sp(S_KOPF - 0.20), 0.070), (sp(S_KOPF - 0.15), 0.092), (sp(S_KOPF + 0.15), 0.092), (sp(S_KOPF + 0.20), 0.070)], "axt_tuelle", M["GOLD"], bevres=10)
for vs in (1, -1):                                   # blauer Stein in Goldfassung, beide Seiten
    g_ = uv_sphere(f"axt_stein_{vs}", (0, 0, 0), (0.070, 0.092, 0.034), M["BLUE_G"], segs=32, rings=20)
    g_.matrix_world = Matrix.Translation(sp(S_KOPF) + N_SW * (vs * 0.090)) @ Matrix((W_SW, D_SW, N_SW)).transposed().to_4x4()
    f_ = cp.tube([(sp(S_KOPF + 0.092 * math.sin(a)) + W_SW * (0.070 * math.cos(a)) + N_SW * (vs * 0.092), 0.019) for a in [2 * math.pi * k / 28 for k in range(28)]], f"axt_stern_{vs}", M["GOLD"], bevres=6)
    f_.data.splines[0].use_cyclic_u = True; f_.data.use_fill_caps = False
cp.tube([(sp(S_KOPF + 0.17), 0.058), (sp(S_KOPF + 0.24), 0.064), (sp(S_KOPF + 0.32), 0.062), (sp(S_KOPF + 0.40), 0.050), (sp(S_KOPF + 0.48), 0.034), (sp(S_KOPF + 0.56), 0.016), (sp(S_DORN), 0.003)], "axt_dorn", M["STEEL"], bevres=10)
# blaues Tuch unter dem Axtkopf: Wicklung + zwei wehende Enden
cp.tube([(sp(0.80), 0.066), (sp(0.84), 0.080), (sp(0.93), 0.080), (sp(0.97), 0.066)], "axt_tuch_wickel", M["BLUE"], bevres=10)
for j, (d0, d1, l_) in enumerate(((0.95, -0.25, 0.44), (0.60, -0.62, 0.36))):
    a_ = sp(0.885 - 0.03 * j); r_ = Vector((d0, d1, 0)).normalized()
    band(f"axt_tuch_{j}", (a_ + r_ * 0.05, a_ + r_ * (l_ * 0.45) + Vector((0, 0, 0.05)), a_ + r_ * (l_ * 0.75) - Vector((0, 0, 0.12)), a_ + r_ * l_ - Vector((0, 0, 0.34))), 0.040, 0.085, 1.2 - 0.4 * j, TUCH)

# === SCHULTERPLATTE: nur links, blaue Schale mit Goldrand und drei Stahldornen ======
PLATTE_MIT = 0.55                                    # so weit dreht die Platte mit dem Oberarm mit
for side, sx in (("L", -1),):
    ax_ = Vector((sx * 0.80, 0.0, 0.60)).normalized()
    if POSE != "ref":
        _ruhe = Vector((sx * 0.556, 0.0, -0.831)); _arm = (ELBOW[side] - SH[side]).normalized()
        ax_ = Quaternion().slerp(_ruhe.rotation_difference(_arm), PLATTE_MIT) @ ax_
    R_ = Vector((0, 0, 1)).rotation_difference(ax_).to_matrix().to_4x4()
    c_, r_, zc = (sx * 0.450, 0.0, 1.335), 0.255, 0.050
    o = uv_sphere(f"platte_{side}", (0, 0, 0), (r_, r_, r_ * 0.92), M["BLUE"], segs=56, rings=36)
    bisect_keep(o, (0, 0, zc), (0, 0, 1), keep_positive=True); o.data.transform(Matrix.Translation(c_) @ R_)
    m_ = o.modifiers.new("s", 'SOLIDIFY'); m_.thickness = 0.020; m_.offset = -1
    rr = r_ * math.sqrt(1 - (zc / (r_ * 0.92)) ** 2)
    t_ = cp.tube([(Matrix.Translation(c_) @ R_ @ Vector((rr * math.cos(2 * math.pi * k / 32), rr * math.sin(2 * math.pi * k / 32), zc)), 0.023)
                  for k in range(32)], f"platte_{side}_rand", M["GOLD"], bevres=6)
    t_.data.splines[0].use_cyclic_u = True; t_.data.use_fill_caps = False
    for j, (qx, qy) in enumerate(((0.0, 0.0), (0.0, 0.62), (0.0, -0.62))):      # kurze Dornen
        n_ = (Vector((qx, qy, 1.0))).normalized(); b_ = Matrix.Translation(c_) @ R_ @ (n_ * r_ * 0.90); d_ = R_.to_3x3() @ n_
        cp.tube([(b_, 0.046), (b_ + d_ * 0.05, 0.040), (b_ + d_ * 0.150, 0.004)], f"platte_{side}_dorn{j}", M["STEEL_M"], bevres=8)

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


FIG = ("rumpf", "bein", "arm", "armreif", "schulter", "hals", "kopf", "haar", "bart", "schnauzer", "zopf",
       "kragen", "hand", "sklera", "iris", "nase", "tunika", "rock", "guertel",
       "schnalle", "aermel", "stiefel", "armschiene", "axt", "platte", "bueschel", "band", "fell", "umhang", "ohr")
allp = obj_pts(FIG)                   # inkl. Waffen (Bild-Rahmung der Posen)
# Figurenhoehe OHNE Waffen (in Posen ragt das Speer ueber den Hut; bei der
# Referenz liegen Speer/Schild innerhalb -> identischer Wert)
_bodyp = obj_pts(tuple(p for p in FIG if p not in ("axt", "bart", "schnauzer", "zopf", "band")))
T = max(p.z for p in _bodyp) - min(p.z for p in _bodyp)
kopf_haut = obj_pts(("kopf",))
scheitel = max(p.z for p in obj_pts(("kopf", "haar", "bueschel")))
kinn = min(p.z for p in kopf_haut)
kopf_h = scheitel - kinn
kopf_h_ohne = max(p.z for p in obj_pts(("kopf", "haar"))) - kinn
schulter_pts = [p for p in obj_pts(("schulter", "aermel_kappe")) if p.z > 1.25]
schulter_b = max(p.x for p in schulter_pts) - min(p.x for p in schulter_pts)
print(f"FIGUR: T {T:.3f} | Kopf+Maehne h {kopf_h:.3f} -> KOPFHOEHEN {T / kopf_h:.2f} "
      f"(ART_STYLE 2.0-3.0, Ziel ~2.5) | Kopf ohne Maehne {T / kopf_h_ohne:.2f} | Schulter {schulter_b:.3f}")
assert 2.0 <= T / kopf_h <= 3.0, "Kopfhoehen ausserhalb der Regel"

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

# --- AXT: Laenge >= 60 % T (Knauf bis Dorn), Blattweite
sw_pts = obj_pts(("axt_schaft", "axt_knauf", "axt_dorn", "axt_blatt"))
_s = [(p - SF).dot(D_SW) for p in sw_pts]; _q = [(p - SF).dot(W_SW) for p in obj_pts(("axt_blatt",))]
sw_len = max(_s) - min(_s)
print(f"AXT: Laenge {sw_len:.3f} = {100 * sw_len / T:.0f}% von T (>= 60%) | Blattweite {max(_q) - min(_q):.3f} | "
      f"Spitze z {max(p.z for p in sw_pts):.3f} | tiefster Punkt z {min(p.z for p in sw_pts):.3f}")
assert min(p.z for p in sw_pts) >= -0.005, "Axt steckt im Boden"
assert sw_len >= 0.60 * T, f"Axt zu kurz ({100 * sw_len / T:.0f}% von T)"

# --- AXT-FREI: kein Teil der Axt (ausser dem Griff IN der Faust) beruehrt den Koerper
SW_PARTS = ("axt_blatt", "axt_tuelle", "axt_dorn", "axt_stern", "axt_stein", "axt_zier", "axt_tuch", "axt_knauf")
BODY_R = ("arm_R", "armschiene_R", "aermel_R", "aermel_kappe_R", "schulter_R", "ohr", "kragen", "hals",
          "rumpf", "tunika", "rock", "guertel", "schnalle", "kopf", "haar", "bart", "schnauzer", "bein", "stiefel", "platte", "bueschel", "zopf", "band", "fell", "umhang",
          "arm_L", "armschiene_L", "aermel_L", "aermel_kappe_L", "schulter_L", "handL_")
if LINKS is not None:                                 # zweihaendig: linke Faust (und das Armende darin) sitzen am Schaft
    BODY_R = tuple(b for b in BODY_R if b not in ("arm_L", "handL_"))
c_sw = clearance(SW_PARTS, BODY_R)
c_sw_hand = clearance(("axt_blatt", "axt_tuch"), ("handR_",))
# der Schaft steckt in der Faust, der Arm endet darin -> ohne arm_R pruefen
c_schaft = clearance(("axt_schaft", "axt_wicklung", "axt_ring"), tuple(b for b in BODY_R if b != "arm_R"))
for _pa, _wert in ((SW_PARTS, c_sw), (("axt_schaft", "axt_wicklung", "axt_ring"), c_schaft)):
    if _wert < 0.01:                                  # Diagnose: welches Teil trifft was
        for _a in _pa:
            for _b in BODY_R:
                _c = clearance((_a,), (_b,))
                if _c < 0.01:
                    print(f"  AXT-KONTAKT {_a} -> {_b}: {_c:+.3f}")
print(f"AXT-FREI: Kopf/Tuch/Knauf -> Koerper {c_sw:+.3f} (>= +0.01) | "
      f"Schaft -> Koerper {c_schaft:+.3f} (>= +0.01) | Blatt/Tuch -> Faust {c_sw_hand:+.3f} (>= 0)")
must(c_schaft >= 0.01, f"Axtschaft beruehrt den Koerper ({c_schaft:+.3f})")
must(c_sw >= 0.01, f"Axt beruehrt/durchdringt den Koerper ({c_sw:+.3f})")
must(c_sw_hand >= 0.0, f"Axtblatt/Tuch steckt in der Faust ({c_sw_hand:+.3f})")

# --- UMHANG-FREI: kein Arm steckt im Umhang, der Umhang nicht in Rock oder Stiefeln
c_um = clearance(("umhang",), ("arm_", "armschiene", "handL_", "handR_", "stiefel", "bein"))
c_ur = clearance(("umhang",), ("rock", "guertel"))
print(f"UMHANG-FREI: Arme/Beine {c_um:+.3f} | Rock/Schaerpe {c_ur:+.3f} (beide >= +0.005)")
must(c_um >= 0.005 and c_ur >= 0.005, f"Umhang beruehrt Arm, Bein oder Rock ({c_um:+.3f} / {c_ur:+.3f})")

# --- FAUST-FREI: die freie linke Faust steckt nicht in Rock, Bein oder Stiefel
c_fl = clearance(("handL_",), ("rumpf", "tunika", "rock", "guertel", "bein", "stiefel", "umhang"))
print(f"FAUST-FREI L: {c_fl:+.3f} (>= +0.01)")
must(c_fl >= 0.01, f"linke Faust beruehrt den Koerper ({c_fl:+.3f})")

# --- ZOPF-FREI: der Zopf haengt frei hinter dem Koerper (nicht im Stoff)
c_zo = clearance(("zopf_",), ("rumpf", "tunika", "rock", "guertel", "kragen", "umhang"))
print(f"ZOPF-FREI: Zopf -> Kleidung {c_zo:+.3f} (>= 0)")
must(c_zo >= 0.0, f"Zopf steckt in der Kleidung ({c_zo:+.3f})")


# --- AUGEN-FREI + MUND-FREI in der SPIELKAMERA (30 Grad von oben) -----------
# Echte Sichtpruefung per Strahl: von jedem Gesichtsmerkmal zur Kamera. Zaehlt
# nur, was der Kopf selbst nicht ohnehin verdeckt (Rueckseite/Unterseite).
# Sicherheitsabstand: der Strahl startet MARGIN oberhalb der Brauen bzw.
# MARGIN unterhalb der Mundlinie — bleibt auch DER frei, ist Luft da.
OCC_HEAD = bvh_of(("kopf", "nase", "sklera", "iris", "haar"))
OCC_HAT = bvh_of(("bueschel", "zopf", "fell", "bart", "schnauzer"))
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
    bb, bv = blocked(brauen, OCC_HAT, c)
    ab, av = blocked(augen, OCC_HAT, c)
    print(f"AUGEN-FREI az{az}: Brauen von Haar/Bart/Fell verdeckt {bb}/{bv} = {100 * bb / max(bv, 1):.0f}% (<= 20%) | Augen {ab}/{av} (0)")
    # IRIS-SICHTBAR: Brauen duerfen die Augen anschneiden, aber nicht schliessen
    ib, iv = blocked(iris, OCC_BROWS, c)
    print(f"IRIS-SICHTBAR az{az}: von den Brauen verdeckt {ib}/{iv} = {100*ib/max(iv,1):.0f}% (<= 40%)")
    must(iv > 0 and ib / iv <= 0.40, f"Brauen verdecken die Iris zu stark (az{az})")
    must(bv > 0 and av > 0, f"Gesicht aus az{az} nicht sichtbar?")
    must(ab == 0 and bb / max(bv, 1) <= 0.20, f"Haar/Bart/Fell verdeckt Augen oder Brauen (az{az})")

if POSE != "ref":
    # --- GESICHT-FREI (Posen): Speer, Schild, Arme, Faeuste verdecken weder
    # Augen noch Brauen; den Mund hoechstens zu 20 % (Spielkamera + Front)
    OCC_GEAR = bvh_of(("axt", "hand", "arm_", "armschiene", "aermel", "schulter"))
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
    _sp = obj_pts(("axt",))
    print(f"POSE {POSE}: Axt z {min(p.z for p in _sp):.3f}..{max(p.z for p in _sp):.3f} | "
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
        "hair":  dict(tint=(0.72, 0.52, 0.42), hi=0.0, rim=0.0, band=True, thr=0.10),
        "hair_base": dict(tint=(0.60, 0.55, 0.66), hi=0.0, rim=0.0, thr=0.10),
        "beard": dict(tint=(0.52, 0.46, 0.58), hi=0.0, rim=0.0, band=True, thr=0.10, bent=True),
        "blue":  dict(tint=(0.50, 0.52, 0.78), hi=0.0, rim=0.22),
        "blue_d": dict(tint=(0.50, 0.52, 0.78), hi=0.0, rim=0.22),
        "leath": dict(tint=(0.56, 0.48, 0.56), hi=0.45, hi_thr=0.70, rim=0.10),
        "leath_d": dict(tint=(0.56, 0.48, 0.56), hi=0.45, hi_thr=0.70, rim=0.10),
        "wood":  dict(tint=(0.56, 0.48, 0.56), hi=0.30, hi_thr=0.75, rim=0.0),
        "steel": dict(tint=(0.60, 0.64, 0.82), hi=0.90, hi_thr=0.50, rim=0.0),
        "steel_matt": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.35),
        "steel_d": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.0),
        "blue_g": dict(tint=(0.45, 0.50, 0.75), hi=1.0, hi_thr=0.35, rim=0.0),
        "steel_l": dict(tint=(0.66, 0.70, 0.86), hi=0.0, rim=0.0),
        "fur": dict(tint=(0.62, 0.60, 0.74), hi=0.0, rim=0.0, thr=0.10),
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
        e[0].position, e[0].color = 0.0, (0.42, 0.78, 0.95, 1)
        e[1].position, e[1].color = 0.38, (0.10, 0.34, 0.60, 1)
        e3 = e.new(0.78); e3.color = (0.020, 0.075, 0.180, 1)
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
                "zopf_ring": 0.010, "zopf": 0.009, "fell_ring": 0.010, "fell": 0.009, "stiefel_fell": 0.009, "schnalle_stern": 0.006, "schnalle": 0.010, "axt_ring": 0.009, "axt_stern": 0.007, "axt_zier": 0.004, "band": 0.012, "platte_L_dorn": 0.010, "mund_hoehle": 0.005}
    OL_SKIP = ("glanz", "iris", "ohr_innen", "nase_fluegel", "nase_ruecken", "wimper", "bartlinie", "linie_",
               "mund_zaehne", "mund_zunge", "bart_grund", "zopf_kern", "axt_zier")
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
                               "glanz", "ohr", "bart", "zopf", "fell_", "bueschel", "linie_", "mund_")):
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
        if ob.type == 'CURVE':          # Deckel mit dem Mantel verschweissen, sonst reisst der Umriss dort auf
            bmesh.ops.remove_doubles(bm_, verts=bm_.verts, dist=1e-5)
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
# Nach links schauend = Spiegelbild (wie beim Archer): so liegt das Speer in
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
