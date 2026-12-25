# -*- coding: utf-8 -*-
"""ERZENGEL (Menschen-Koenigreich, Einheit `archangel`) - Referenz-Figur (Anime-Look, ART_STYLE).

Gleicher Koerper, Kopf, Fausthaltung, Cel-Shader, Konturen und Pruefungen wie die abgenommene
Heilerin (heilerin_figur.py), Ruestung von der Schildtraegerin. Eigen (ART_STYLE 2.8 Stufe 10, 2.9):
  * hellhaeutige FRAU, leuchtend eisblaue Augen, zusammengezogene Brauen, goldene Kriegszeichen: streng, kein Laecheln
  * HAAR kupferrot, vorn je drei spitze geschwungene Straehnen ueber der Brust
  * HELM blaues Email mit Goldrand, Wangenplatten, Krone aus fuenf Eiskristallen, Helmfluegeln und Schwingen-Relief.
    Nicht weglassen: ohne ihn ist das rote Haar groesser als Blau (2.2)
  * STRAHLENKRANZ hinter dem Kopf, VIER weisse FLUEGEL mit Gold (grosses Paar aufgerichtet, kleines nach unten)
  * RUESTUNG elfenbeinhell, blau und gold mit Dornen und Kristallen, Schlachtrock mit Goldwappen
  * FLAMMENSCHWERT rechts, HEILIGES FEUER ueber der offenen linken Hand (heilt); FLAMME 0 .. 2 pi laesst beides flackern

Aufruf:
  blender -b --factory-startup --python erzengel_figur.py -- <outdir> [stage] [soft] [ohnefluegel]
  stage: check | asserts | gesicht | spiel | rund (45/135/225/315) | sheet (4 Ansichten + Gesicht)
  ohnefluegel: blendet die Fluegel aus, um die Kleidungsfarbe zu messen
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
ANIME = True                               # den Erzengel gibt es nur im Anime-Look
POSE = "ref"
def _arg(n, d):
    return next((q.split("=", 1)[1] for q in argv[2:] if q.startswith(n + "=")), d)


# "soft": Posen-Kontaktpruefungen nur melden statt abbrechen (Vorschau beim
# Iterieren). Ein Sprite gilt erst als fertig, wenn alles OHNE "soft" gruen ist.
SOFT = "soft" in argv[2:]
def must(cond, msg):
    if not cond:
        if SOFT:
            print("WARNUNG (soft):", msg)
        else:
            raise AssertionError(msg)
os.makedirs(OUT, exist_ok=True)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
cp.COL_HAIR = (0.420, 0.098, 0.026)          # kupferrot
cp.COL_SKIN = (0.900, 0.640, 0.505)          # helle, leicht rosige Haut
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
M["STEEL"] = cp.mat("steel", (0.600, 0.640, 0.740), rough=0.62, metal=0.35, spec=0.3)
M["STEEL_M"] = cp.mat("steel_matt", (0.35, 0.385, 0.43), rough=0.62, metal=0.35, spec=0.3)     # Stirnplatte: ohne Glanzfleck
M["LIP"] = cp.mat("lippe", (0.640, 0.170, 0.150), rough=0.9)
M["LIP_L"] = cp.mat("line_lippe", (0.200, 0.030, 0.030), rough=0.9)
M["WEISS"] = cp.mat("weiss", (0.800, 0.810, 0.850), rough=0.9)               # weisser Stoff
M["FEDER"] = cp.mat("feder", (0.860, 0.880, 0.940), rough=0.9)                 # Schwungfedern
M["FEUER"] = cp.mat("feuer", (1.000, 0.420, 0.050), rough=0.9)                # heiliges Feuer: Kern hell, Rand orange (feuer_grad)
M["FEUER_A"] = cp.mat("line_feuer_a", (0.960, 0.300, 0.030), rough=0.9)
M["FEUER_B"] = cp.mat("line_feuer_b", (1.000, 0.680, 0.130), rough=0.9)
M["GOLD_F"] = cp.mat("line_gold", (0.780, 0.390, 0.040), rough=0.9)            # Kriegszeichen im Gesicht
for _n, _c in (("KR_A", (0.440, 0.860, 1.000)), ("KR_B", (0.150, 0.560, 0.920)), ("KR_C", (0.045, 0.270, 0.720))):
    M[_n] = cp.mat("line_kristall_" + _n[-1].lower(), _c, rough=0.4)          # Kristall: drei flache Facettentoene
M["STEEL_D"] = cp.mat("steel_d", (0.17, 0.19, 0.225), rough=0.62, metal=0.35, spec=0.3)   # Kanten, Grat der Kolbenspitze

# === KONSTANTEN (identisch zum abgenommenen Archer) ===========================
HEAD_S = 0.90
CHIN_Z = 1.57
WRIST_Z = 0.97
HAND_S = 0.98                              # v02: groessere Haende (ART_STYLE 2.1)
SH = {"R": Vector((+0.39, 0.0, 1.36)), "L": Vector((-0.39, 0.0, 1.36))}  # v02 breiter
END_R = 0.085                              # Arm-Ende im Faust-Blob (wie Archer)
BLOB_SEMI = Vector((0.130, 0.103, 0.170)) * HAND_S

# === POSE: ruhiger Wachstand (Referenz-Sheet) =================================
# Rechts das Schwert aufrecht und leicht nach aussen, links schwebt die Lichtkugel ueber der offenen Hand.
FIST_C = {"R": Vector((0.935, 0.270, 0.930)), "L": Vector((-0.800, 0.390, 0.930))}
SW_TILT_OUT, SW_TILT_FWD = 17.0, 7.0
D_SW = Vector((math.sin(math.radians(SW_TILT_OUT)), math.sin(math.radians(SW_TILT_FWD)),
               math.cos(math.radians(SW_TILT_OUT)))).normalized()
# Breitseite der Klinge: zwischen Front und Spielkamera az315 -> in beiden Ansichten voll zu sehen
_n0 = Vector((-0.38, 0.92, 0.0)); N_SW = (_n0 - D_SW * _n0.dot(D_SW)).normalized()
W_SW = N_SW.cross(D_SW).normalized()
G_SH = Vector((-0.20, 0.30, 0.93)).normalized()                 # Handflaeche links: nach oben
_h0 = Vector((-0.80, 0.60, 0.0)); N_SH = (_h0 - G_SH * _h0.dot(G_SH)).normalized()       # Finger der linken Hand
ROT = {
    "R": cp.orient_matrix(-D_SW, Vector((-0.5, -0.866, 0.0)), mirror=True),
    "L": cp.orient_matrix(N_SH, G_SH),          # offene Hand: Finger nach vorn, Handflaeche oben
}

# === POSEN ====================================================================
# Posen und Bildfolgen kommen aus bewegung_daten.py; hier entsteht nur die Referenz-Haltung.
LU, LF = 0.28, 0.46
STRIDE = {"R": 0.0, "L": 0.0}     # Fuss-Versatz nach vorn (+y) am Boden
SPREAD = 0.050                    # Fuss-Versatz nach aussen am Boden
TOE_OUT_P = None
MOUTH_OPEN = False
# Bildfolgen: LIFT = Fuss-Hub je Bein (Bein staucht zur Huefte hin), DZ =
# Rumpf-Wippen (die ganze Figur senkt sich; LIFT gleicht es am Standbein aus)
LIFT = {"R": 0.0, "L": 0.0}
DZ = 0.0
WALK_LIFT, WALK_BOB = 0.10, 0.03
POLE = {}
PALM_R = None
WEHEN_U, WELLE = Vector((0.0, 0.0, 0.0)), 0.0                                       # Rocksaum
WEHEN_Z, WEHEN_H = Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))                 # Brustlocken, Nackenhaar
LOT = Vector((0.0, 0.0, 1.0))     # senkrecht nach oben
ZOPF_M = Matrix.Identity(4)       # Lage der Brust vom Kopf aus: die Locken bleiben auf dem Koerper liegen
# Fluegel: phi = Winkel nach hinten, heb = Drehung um die Wurzel nach oben, auf = Faecher (1 offen .. 0 angelegt)
FLUEGEL = {"R": dict(phi=18.0, heb=0.0, auf=1.0), "L": dict(phi=18.0, heb=0.0, auf=1.0)}
FLUEGEL_U = {"R": dict(phi=24.0, heb=0.0, auf=1.0), "L": dict(phi=24.0, heb=0.0, auf=1.0)}      # unteres Paar
FLAMME = 0.0                      # Flackern des Feuers (Bildfolgen: 0 .. 2 pi)
FEUER_G, SCHWERT_G = 1.0, 1.0     # Groesse des Feuers in der Hand und um die Klinge (0 = erloschen)
FLAMME_ZUG = Vector((0.0, 0.0, 0.0))      # Fahrtwind: so weit zieht es die Flammen am Schwert zur Seite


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


def arm_pt(side, t):
    """Punkt und Richtung auf der Armachse, t Anteil der Armlaenge; der Ellbogen ist ausgerundet."""
    A_, F_ = SH[side], FIST_C[side]
    if side not in ELBOW:
        return A_.lerp(F_, t), (F_ - A_).normalized()
    E_ = ELBOW[side]; a, b = (E_ - A_).length, (F_ - E_).length; u, v = (E_ - A_) / a, (F_ - E_) / b; s, r = t * (a + b) - a, 0.055
    if abs(s) >= r:
        return (E_ + u * s, u) if s < 0 else (E_ + v * s, v)
    q = (s + r) / (2 * r)
    return (E_ - u * r).lerp(E_, q).lerp(E_.lerp(E_ + v * r, q), q), u.lerp(v, q).normalized()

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
bisect_keep(haar, (0, 0, 0.010), (0, -0.90, 1), keep_positive=True)
head_objs.append(haar)
# === GESICHT: ovales Kinn, zuversichtlicher Mund, Sommersprossen ============================
M["NOSE"] = cp.mat("nose", (0.860, 0.480, 0.370), rough=0.95)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)


drop(("sklera", "iris", "glanz", "Braue_", "nase", "MundDecal", "ohr"))
LIP_Z = -0.236


def mund_z(x):
    return -0.226 - 1.5 * x * x


head_objs.append(cp.sphere("lippe", (0, cp.yface(0, LIP_Z) + 0.004, LIP_Z), 0.050, M["LIP"], scale=(1.0, 0.34, 0.30)))
_ol = []                                             # Oberlippe: zwei flache Boegen ueber der Mundlinie
for k in range(17):
    t_ = -1 + 2 * k / 16; x_ = 0.060 * t_; z_ = mund_z(x_) + 0.008 * (1 - t_ * t_) + 0.0025 * math.cos(3 * math.pi * t_)
    _ol.append((Vector((x_, cp.yface(x_, z_) + 0.004, z_)), 0.0105 * max(0.12, 1 - abs(t_) ** 2.2)))
head_objs.append(cp.tube(_ol, "lippe_oben", M["LIP"], bevres=6))
_mp = [-0.084 + 0.168 * k / 14 for k in range(15)]   # strenger Mund: Winkel leicht nach unten
head_objs.append(cp.tube([(Vector((x_, cp.yface(x_, mund_z(x_)) + 0.012 - 0.9 * x_ * x_, mund_z(x_))), 0.0085 * max(0.25, math.sin(math.pi * (k + 0.6) / 15.2)) ** 0.6) for k, x_ in enumerate(_mp)],
                         "linie_mund", M["LIP_L"], bevres=4))
for sg in (1, -1):                                   # goldene Kriegszeichen: je ein Dorn unter dem Auge und ein kurzer daneben
    for nm_, (x0, z0, x1, z1, r0) in (("a", (0.196, -0.092, 0.176, -0.252, 0.0150)), ("b", (0.262, -0.082, 0.256, -0.180, 0.0115))):
        head_objs.append(cp.tube([(Vector((sg * (x0 + (x1 - x0) * t), cp.yface(sg * (x0 + (x1 - x0) * t), z0 + (z1 - z0) * t) + 0.004, z0 + (z1 - z0) * t)), r0 * (1 - t) ** 0.8 + 0.001) for t in [k / 10 for k in range(11)]],
                                 f"linie_zeichen_{nm_}", M["GOLD_F"], bevres=4))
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
    M["IRIS_A"] = cp.mat("iris_anime", (0.16, 0.06, 0.03), rough=0.3)
    M["PUPIL"] = cp.mat("iris_pupil", (0.025, 0.010, 0.005), rough=0.3)
    M["BROW"] = cp.mat("hair_brow", tuple(c * 0.62 for c in cp.COL_HAIR), rough=0.95)
    AEX, AEZ = 0.168, 0.030
    ARX, ARY, ARZ = 0.126, 0.058, 0.116
    LID_SLOPE, LID_H = 0.32, 0.70          # Lidkante: Steigung nach aussen, Hoehe (x ARZ)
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
        head_objs.append(cp.sphere("iris", (ix, iy, iz), 1.0, M["IRIS_A"], scale=(0.080, 0.020, 0.100)))
        head_objs.append(cp.sphere("iris_pupille", (ix, iy + 0.009, iz - 0.006), 1.0, M["PUPIL"],
                                   scale=(0.027, 0.012, 0.050)))
        # Glanz (flach, sonst steht er von der Seite ueber den Gesichtsrand): gross oben auf der Lichtseite (+x = Bild links), klein unten
        head_objs.append(cp.sphere("glanz", (ix + 0.030, iy + 0.0185, iz + 0.022), 1.0, M["WHITE"], scale=(0.019, 0.005, 0.019)))
        head_objs.append(cp.sphere("glanz_klein", (ix - 0.022, iy + 0.0165, iz - 0.042), 1.0, M["WHITE"], scale=(0.010, 0.004, 0.010)))
        # Wimpernstrich entlang der Lidkante, aussen dicker mit Schwung
        lash = []
        n_ = 15
        for i in range(n_):
            t = i / (n_ - 1)                           # 0 innen .. 1 aussen
            dx = (-0.92 + 1.84 * t) * ARX
            x = ex + sgn * dx
            z = AEZ + lid_z0 + LID_SLOPE * dx - 0.020 * (dx / ARX) ** 2
            q = 1.0 - (dx / ARX) ** 2 - ((z - AEZ) / ARZ) ** 2
            if q < 0.0:
                z = AEZ + ARZ * math.sqrt(max(0.0, 1.0 - (dx / ARX) ** 2)) * 0.98
            r = 0.008 + 0.012 * math.sin(math.pi * (0.10 + 0.80 * t)) ** 0.6
            lash.append((Vector((x, eye_y(x, z) + 0.006, z + 0.004)), r))
        head_objs.append(cp.tube(lash, f"wimper_{sd}", M["LASH"], bevres=6))
        for lx, lz, lr in ((0.078, 0.058, 0.0150),):       # geschwungener Wimpernbogen am Aussenwinkel
            p0_ = lash[-2][0]; p1_ = Vector((p0_.x + sgn * lx, 0, p0_.z + lz)); p1_.y = cp.yface(p1_.x, p1_.z) + 0.004
            head_objs.append(cp.tube([(p0_, lr), (p0_.lerp(p1_, 0.55) + Vector((0, 0.006, -0.004)), lr * 0.75), (p1_, 0.002)], f"wimper_{sd}_spitze", M["LASH"], bevres=5))
        # Brauen: innen tief, aussen hoch = streng
        bpts = []
        for i in range(13):
            xn = -1 + 2 * i / 12
            x = sgn * (0.164 + 0.118 * xn)
            z = 0.182 + 0.046 * xn - 0.006 * xn ** 2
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

    M["HAIR_LINE"] = cp.mat("line_hair", (0.150, 0.030, 0.010), rough=0.9)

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

    # kleine Anime-Nase
    _nz = -0.070
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.010, _nz), 1.0, M["NOSE"],
                               scale=(0.046, 0.046, 0.036)))

for v in head.data.vertices:                         # Kiefer schmal zulaufend
    if v.co.z < 0:
        v.co.x *= 1.0 - 0.105 * min(1.0, -v.co.z / (HR * HSZ)) ** 1.3

# --- HAAR + HELM (kopf-lokal) -----------------------------------------------------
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


def stern(name, abb, hoch, quer, material, dicke, n=12, bauch=0.13):
    """Vierzackiger Stern (Wappen auf den Dorffahnen); abb(x, y) -> Punkt. bauch = wie weit die Kanten ausbauchen."""
    k = []
    for sx, sy, um in ((1, 1, 0), (-1, 1, 1), (-1, -1, 0), (1, -1, 1)):
        for i in range(n):
            t = i / n; t = 1 - t if um else t; b = 2 * t * (1 - t) * bauch
            k.append((sx * quer * ((1 - t) ** 2 + b), sy * hoch * (t * t + b)))
    return netz(name, [[abb(x * q, y * q) for x, y in k] for q in (0.0, 0.25, 0.5, 0.75, 1.0)], material, closed=True, dicke=dicke)


def tuch_pt(u, z, off=0.0):
    """Punkt der Tuchflaeche: u = Winkel von vorn (+x rechts), z kopf-lokal."""
    zn = max(-0.9999, min(0.999999, z / TU_R[2])); h = math.sqrt(1.0 - zn * zn)
    q = Vector((TU_R[0] * h * math.sin(u), TU_R[1] * h * math.cos(u), z))
    return q + ell_normal(q, Vector(), TU_R) * off


HELM_K = ((0.0, 0.325), (0.26, 0.360), (0.60, 0.398), (0.84, 0.350), (0.97, 0.130), (1.09, -0.170), (1.22, -0.330), (1.42, -0.215), (1.75, -0.175), (2.30, -0.270), (math.pi, -0.330))


def helm_z(u):
    """Unterkante des Helms: Spitze ueber der Nasenwurzel, Wangenplatten neben dem Gesicht, hinten bis in den Nacken."""
    a = abs((u + math.pi) % (2 * math.pi) - math.pi)
    for (a0, z0), (a1, z1) in zip(HELM_K, HELM_K[1:]):
        if a <= a1:
            s = (a - a0) / (a1 - a0); s = s if a1 <= 0.30 else s * s * (3 - 2 * s); return z0 + (z1 - z0) * s
    return HELM_K[-1][1]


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


HEAD_CZ = CHIN_Z - HEAD_S * min(v.co.z for v in head.data.vertices)


def lokal(*p):
    """Weltpunkt in Kopf-Koordinaten (die Locken liegen auf der Brust)."""
    return (Vector(p) - Vector((0, 0, HEAD_CZ))) / HEAD_S


LN2, LN3 = ((-0.30, 0.10, 0.92), (0.28, 0.18, 0.94)), ((-0.46, 0.08, 0.88), (0.00, 0.04, 0.95), (0.46, 0.12, 0.90))
_KL = Matrix.Translation((0, 0, HEAD_CZ)) @ Matrix.Scale(HEAD_S, 4); _KB = _KL.inverted() @ ZOPF_M @ _KL


def welle(name, pts, w0, dick, quer, weite, runden, phase=0.0, hl_t=0.40, lines=LN2, n=60, curl=0.32, aussen=None, ring=None):
    """Gewellte Straehne durch pts; quer = Richtung der Welle, weite = Ausschlag am Ende, ring = Stelle, an der ein Ring sie buendelt."""
    P_ = kurve(pts, n); C = []
    for k, p in enumerate(P_):
        q = k / n; T_ = (P_[min(n, k + 1)] - P_[max(0, k - 1)]).normalized(); Q_ = (Vector(quer) - T_ * Vector(quer).dot(T_)).normalized()
        nr = Vector(aussen) if aussen else ell_normal(auf_kopf(p, 0.0), Vector(), RH)
        C.append((p + Q_ * (weite * q ** 0.8 * (1.0 if ring is None else 1 - 0.85 * math.exp(-((q - ring) / 0.085) ** 2)) * math.sin(2 * math.pi * runden * q + phase)), nr))
    return strang(name, C, w0, dick, curl, hl_t=hl_t, ol_t=0.06, lines=lines, teeth=3)


# Nackenhaar: gewellt, kommt unter dem Helm hervor und endet ueber den Schulterplatten und Fluegelwurzeln
for lage, (nz, dz) in enumerate(((9, 0.0), (8, 0.13))):
    for j in range(nz):
        u = 1.46 + (2 * math.pi - 2.92) * (j + (0.0 if lage == 0 else 0.0)) / (nz - 1); hinten = max(0.0, -math.cos(u)) ** 0.7
        ze = -0.330 - 0.150 * hinten + dz + 0.030 * (j % 2); a_, b_ = surf_pt(u, 0.200), surf_pt(u, -0.120); k_ = 1.03 + 0.03 * lage
        welle(f"bueschel_nacken_{lage}_{j}", [a_ * k_, b_ * (k_ + 0.03), Vector((b_.x * (k_ + 0.03), b_.y * (k_ + 0.01), (ze - 0.12) * 0.62)), Vector((b_.x * (k_ + 0.06), b_.y * (k_ + 0.05), ze - 0.030)) + WEHEN_H],
              0.140 - 0.012 * lage, 0.060, (math.cos(u), -math.sin(u), 0.0), 0.034, 1.0, phase=0.9 * j, hl_t=0.34 + 0.06 * (j % 2), lines=((0.05, 0.10, 0.94), (-0.42, 0.30, 0.90)))
# Stirnhaar: vom Scheitel in weichem Schwung zur Schlaefe, die Brauen bleiben frei
for sg in (1, -1):
    for j, (u1, z1, w_) in enumerate(((1.05, 0.250, 0.070), (1.16, 0.150, 0.088), (1.21, -0.040, 0.104))):
        bueschel(f"bueschel_stirn_{sg}_{j}", 0.20 + sg * (0.06 + (0.12 if sg > 0 else 0.26) * j), 0.500, sg * u1, z1, w_, off0=0.030 - 0.006 * j, off1=0.056 - 0.008 * j, th0=0.036, flick=0.030, hl_t=0.42, ol_t=0.10, lines=LN2, teeth=3)
bueschel("bueschel_stirnlocke", 0.18, 0.470, -0.02, 0.262, 0.042, off0=0.034, off1=0.064, th0=0.028, flick=0.03, sway=0.05, hl_t=0.40, ol_t=0.10, teeth=2)
# SIGNATUR: kupferrote Maehne, vorn je drei spitze Straehnen ueber der Brust
LOCKE = {}
for sg in (1, -1):
    pts = [(sg * 0.330, 0.150, 2.260), (sg * 0.452, 0.165, 1.980), (sg * 0.470, 0.270, 1.740), (sg * 0.420, 0.445, 1.500), (sg * 0.375, 0.500, 1.270), (sg * 0.420, 0.500, 1.030)]
    L_ = [lokal(*Vector(p).lerp(ZOPF_M @ Vector(p), w)) + WEHEN_Z * (w ** 1.5) for p, w in zip(pts, (0.0, 0.0, 0.25, 0.8, 1.0, 1.0))]; LOCKE[sg] = L_
    for nm_, ds, w_, wt, ph, kurz_ in (("a", (0.0, 0.020, 0.0), 0.092, 0.050, 0.2, 0.0), ("b", (0.105, -0.050, 0.0), 0.080, 0.056, 1.7, 0.20), ("c", (-0.070, -0.020, 0.0), 0.066, 0.046, 3.4, 0.34)):
        welle(f"locke_{sg}_{nm_}", [q + Vector((sg * ds[0], ds[1], kurz_ * (k / 5) ** 2)) * min(1.0, 0.15 + 0.22 * k) for k, q in enumerate(L_)], w_, 0.056, (1, 0, 0), wt * sg, 1.35, phase=ph, hl_t=0.36 + 0.1 * kurz_, aussen=(sg * 0.35, 0.90, 0.10), lines=((0.05, 0.10, 0.92), (-0.45, 0.24, 0.84)), n=80)

M["BLUE_E"] = cp.mat("blue_email", cp.COL_BLUE, rough=0.6)                    # Helm, Kragen, Schulterplatten: blaues Email mit einem Glanzpunkt


def blatt(name, fuss, laengs, quer, normale, laenge, breite, material, dicke=0.020, n=14):
    """Spitzes Blatt: vom Fuss in Richtung laengs, leicht gewoelbt."""
    L_, Q_, N_ = Vector(laengs).normalized(), Vector(quer).normalized(), Vector(normale).normalized(); rows = []
    for i in range(n + 1):
        t = i / n; b = breite * math.sin(math.pi * (0.03 + 0.97 * t ** 0.80)) ** 0.85
        rows.append([Vector(fuss) + L_ * (laenge * t) + Q_ * (b * q) + N_ * (0.16 * laenge * math.sin(math.pi * t) - 0.35 * b * q * q) for q in (-1, -0.5, 0, 0.5, 1)])
    return netz(name, rows, material, dicke=dicke)


def kristall(name, c, r, h, L, W, unten=0.35):
    """Sechsseitiger Kristall entlang L, flache Facetten in drei Toenen (links hell, rechts dunkel)."""
    L = Vector(L).normalized(); W = (Vector(W) - L * Vector(W).dot(L)).normalized(); N = L.cross(W); c = Vector(c)
    bm = bmesh.new(); ob = bm.verts.new(c + L * h); un = bm.verts.new(c - L * (h * unten)); g = [[bm.verts.new(c + L * z_ + (W * math.cos(math.pi * k / 3) + N * math.sin(math.pi * k / 3)) * r_) for k in range(6)] for z_, r_ in ((0.52 * h, r), (0.0, r * 0.80))]
    F = []
    for k in range(6):
        l = (k + 1) % 6
        F += [(0, bm.faces.new((g[0][k], g[0][l], ob))), (1, bm.faces.new((g[1][k], g[1][l], g[0][l], g[0][k]))), (2, bm.faces.new((un, g[1][l], g[1][k])))]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for st, f in F:
        w = f.normal.dot(W); f.material_index = min(2, max(0, (0 if w < -0.1 else 1 if w < 0.45 else 2) + (1 if st == 2 else -1 if st == 0 else 0)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for k in ("KR_A", "KR_B", "KR_C"):
        me.materials.append(M[k])
    return o


# HELM: koenigsblaue Haube mit Goldrand und Goldgrat, vorn fuenf Eiskristalle in Goldfassungen, an den Schlaefen Goldfedern
hut = []; HE_OFF, NHU, NHV = 0.088, 288, 40


def helm_pt(u, t, off=0.0):
    """t 0 Scheitel .. 1 Unterkante"""
    th = math.acos(max(-1.0, min(1.0, helm_z(u) / TU_R[2]))) * max(0.002, t)
    return tuch_pt(u, TU_R[2] * math.cos(th), HE_OFF + off)


hut.append(netz("hut_helm", [[helm_pt(2 * math.pi * k / NHU, i / NHV) for k in range(NHU)] for i in range(NHV + 1)], M["BLUE_E"], closed=True, dicke=0.030))
_r = cp.tube([(helm_pt(2 * math.pi * k / NHU, 1.0, 0.006), 0.029 + 0.007 * max(0.0, math.cos(2 * math.pi * k / NHU)) ** 6) for k in range(0, NHU, 2)], "hut_reif", M["GOLD"], bevres=8)
_r.data.splines[0].use_cyclic_u = True; _r.data.use_fill_caps = False; hut.append(_r)
_g = [(0.0, 0.92 - 0.92 * k / 20) for k in range(20)] + [(math.pi, 0.97 * k / 30) for k in range(0, 31)]       # Kamm von der Stirn bis in den Nacken
hut.append(netz("hut_kamm", [[helm_pt(u, t, off * (0.030 + 0.050 * math.sin(math.pi * k / 50) ** 0.8) - 0.010) for k, (u, t) in enumerate(_g)] for off in (0.0, 0.5, 1.0)], M["GOLD"], dicke=0.042))
for sg in (1, -1):                                   # HELMFLUEGEL: je vier Klingenfedern aus einer Goldscheibe mit Kristall
    q_ = tuch_pt(sg * 1.28, 0.130, HE_OFF + 0.030); N_ = ell_normal(q_, Vector(), TU_R)
    for j, (gr, l_, b_) in enumerate(((76, 0.780, 0.092), (57, 0.700, 0.088), (37, 0.580, 0.080), (15, 0.440, 0.070))):
        a = math.radians(gr); L_ = Vector((sg * (0.44 + 0.10 * math.cos(a)), -0.56 * math.cos(a) - 0.03, math.sin(a) + 0.05)).normalized(); W_ = L_.cross(Vector((sg, 0.35, 0.0)).normalized())
        hut.append(blatt(f"hut_feder_{sg}_{j}", q_ + N_ * (0.012 * (3 - j)), L_, W_, L_.cross(W_) * (1 if L_.cross(W_).x * sg > 0 else -1), l_, b_, M["STEEL"] if j % 2 == 0 else M["GOLD"], dicke=0.030))
    _s = uv_sphere(f"hut_scheibe_{sg}", (0, 0, 0), (0.100, 0.100, 0.040), M["GOLD"], segs=36, rings=20); _s.data.transform(Matrix.Translation(q_ + N_ * 0.040) @ Vector((0, 0, 1)).rotation_difference(N_).to_matrix().to_4x4()); hut.append(_s)
    _s = uv_sphere(f"hut_stein_{sg}", (0, 0, 0), (0.050, 0.050, 0.034), M["KR_B"], segs=28, rings=16); _s.data.transform(Matrix.Translation(q_ + N_ * 0.074) @ Vector((0, 0, 1)).rotation_difference(N_).to_matrix().to_4x4()); hut.append(_s)
for sg in (1, -1):                                   # Relief: vier Schwingen ziehen sich von der Scheibe bis zum Hinterkopf
    for j, (u1, z1, b_) in enumerate(((2.70, 0.470, 0.062), (2.82, 0.265, 0.060), (2.76, 0.065, 0.056), (2.50, -0.105, 0.048))):
        rows = []
        for i in range(29):
            q = i / 28; u = 1.34 + (u1 - 1.34) * q; z = 0.130 + (z1 - 0.130) * q ** 0.62; b = b_ * (0.45 + 1.1 * q if q < 0.5 else ((1 - q) / 0.5) ** 0.75) + 0.001
            rows.append([tuch_pt(sg * u, z + b * k, HE_OFF + 0.006 + 0.026 * (1 - abs(k))) for k in (-1, -0.5, 0, 0.5, 1)])
        hut.append(netz(f"hut_relief_{sg}_{j}", rows, M["GOLD"] if j % 2 == 0 else M["STEEL"], dicke=0.020))
for u_, h_, r_ in ((0.0, 0.440, 0.078), (0.34, 0.320, 0.060), (-0.34, 0.320, 0.060), (0.68, 0.215, 0.048), (-0.68, 0.215, 0.048)):        # KRISTALLKRONE
    p_ = tuch_pt(u_, helm_z(u_) + 0.030, HE_OFF + 0.036); ax_ = (Vector((0.55 * math.sin(u_), 0, 1)) + ell_normal(p_, Vector(), TU_R) * 0.26).normalized()
    hut.append(kristall(f"hut_kristall_{u_:+.1f}", p_ + ax_ * 0.022, r_, h_, ax_, Vector((1, 0, 0)), unten=0.12))
    hut.append(cp.tube([(p_ - ax_ * 0.040, r_ * 0.50), (p_ + ax_ * 0.008, r_ * 1.05), (p_ + ax_ * 0.040, r_ * 1.12)], f"hut_fassung_{u_:+.1f}", M["GOLD"], bevres=8))
head_objs += hut
# HEILIGENSCHEIN: goldener Strahlenkranz hinter dem Kopf, oben leicht zurueckgelehnt; fuenf Strahlen tragen Eiskristalle
SCHEIN_C, SCHEIN_R = Vector((0.0, -0.400, 0.150)), 0.800
_kp = Euler((math.radians(12), 0, 0)).to_matrix()


def schein_pt(gr, r_, n=0.0):
    a = math.radians(gr); return SCHEIN_C + _kp @ Vector((r_ * math.cos(a), n, r_ * math.sin(a)))


for nm_, r_, d_ in (("aussen", SCHEIN_R, 0.036), ("innen", SCHEIN_R - 0.105, 0.019)):
    head_objs.append(cp.tube([(schein_pt(-22 + 224 * k / 80, r_), d_ * min(1.0, 0.25 + 6 * min(k, 80 - k) / 80)) for k in range(81)], f"schein_ring_{nm_}", M["GOLD"], bevres=8))
for k in range(17):
    gr = -14 + 208 * k / 16; lang = k % 2 == 0; l_ = (0.330 + 0.090 * math.sin(math.radians(max(0, min(180, gr))))) if lang else 0.185; b_ = 0.050 if lang else 0.036
    head_objs.append(cp.tube([(schein_pt(gr, SCHEIN_R + 0.010 + l_ * t), b_ * f_) for t, f_ in ((0.0, 0.55), (0.16, 1.0), (0.30, 0.86), (0.65, 0.42), (0.88, 0.14), (1.0, 0.02))], f"schein_strahl_{k}", M["GOLD"], bevres=6))
    if k in (4, 6, 8, 10, 12):
        a_ = _kp @ Vector((math.cos(math.radians(gr)), 0, math.sin(math.radians(gr)))); _s = kristall(f"schein_kristall_{k}", schein_pt(gr, SCHEIN_R - 0.050), 0.046, 0.125, a_, Vector((1, 0, 0.01)), unten=0.6); head_objs.append(_s)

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
for nm_, rr, z_, mt_ in (("kragen_halsberge", 0.070, 1.512, "BLUE_E"), ("kragen_goldrand", 0.022, 1.585, "GOLD")):
    _ht = cp.tube([(Vector((0.262 * math.sin(a), 0.256 * math.cos(a) + 0.012, z_ - 0.022 * math.cos(a))), rr) for a in [2 * math.pi * k / 32 for k in range(32)]], nm_, M[mt_], bevres=10)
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


EVR, EVF, EVB = cp._steffen_eval(cp.TORSO_PROFILE), cp._steffen_eval(cp.TORSO_FRONT), cp._steffen_eval(cp.TORSO_BACK)


def rock_pt(u, t, off=0.0):
    """Schlachtrock: u Winkel (pi/2 = vorn), t 0 Taille .. 1 Saum. Vorn offen ueber den Beinschienen, hinten bodenlang."""
    w = math.cos(7 * u + 0.5 - WELLE); vorn = (0.5 + 0.5 * math.sin(u)) ** 1.6
    z = 0.84 + (0.120 - 0.030 * w + 0.270 * vorn - 0.84) * t
    r = cp._surf_r(EVR, EVF, EVB, u, 0.82) + 0.028 + 0.205 * t ** 1.10 + 0.024 * w * t * t + off
    return Vector((r * math.cos(u), r * math.sin(u), z)) + WEHEN_U * (t ** 1.4)


def build_rock():
    """Falten nur als Saumwelle (ART_STYLE 2.3), doppelter Goldsaum, darunter weisses Unterkleid."""
    NU, NR = 140, 36
    o = netz("rock", [[rock_pt(2 * math.pi * k / NU, i / (NR - 1)) for k in range(NU)] for i in range(NR)], M["BLUE"], closed=True, dicke=0.020)
    o.data.materials.append(M["GOLD"])
    for i_, p_ in enumerate(o.data.polygons):
        p_.material_index = 1 if i_ // NU in (NR - 2, NR - 3, NR - 6) else 0
    netz("rock_unterkleid", [[rock_pt(2 * math.pi * k / NU, t, -0.045) - Vector((0, 0, 0.055 * (t - 0.80) / 0.20)) for k in range(NU)] for t in (0.80, 0.86, 0.92, 0.96, 1.0)], M["WEISS"], closed=True, dicke=0.016)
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
            f"stiefel_schaft_{side}", M["STEEL"], bevres=12)
    cp.tube([(leg_pt(side, z), r) for z, r in
             ((0.350, 0.184), (0.375, 0.190), (0.400, 0.186))],
            f"stiefel_stulpe_{side}", M["GOLD"], bevres=12)
    cp.tube([(leg_pt(side, z), r) for z, r in ((0.215, 0.160), (0.235, 0.168), (0.255, 0.163))], f"stiefel_schaft_band_{side}", M["GOLD"], bevres=12)
    _yaw = Matrix.Rotation(math.radians(-sx * TOE_OUT), 4, 'Z')
    _ax, _ay = leg_pt(side, 0.10).x, leg_pt(side, 0.10).y
    for nm, c_, rad, mat_ in (("stiefel_fuss", (0.0, 0.11, 0.088), (0.166, 0.255, 0.112), M["STEEL"]),
                              ("stiefel_sohle", (0.0, 0.115, 0.036), (0.176, 0.270, 0.040), M["STEEL_D"])):
        o_ = uv_sphere(f"{nm}_{side}", (0, 0, 0), rad, mat_, segs=40, rings=24)
        o_.matrix_world = Matrix.Translation((_ax, _ay, leg_lift(side, 0.0))) @ _yaw @ Matrix.Translation(c_)

    _T = Matrix.Translation((_ax, _ay, leg_lift(side, 0.0))) @ _yaw                  # Panzerschuh: goldene Spitze und Goldspange
    uv_sphere(f"stiefel_kappe_{side}", (0, 0, 0), (0.122, 0.150, 0.084), M["GOLD"], segs=36, rings=20).matrix_world = _T @ Matrix.Translation((0.0, 0.262, 0.074))
    for y_ in (0.040, 0.130):
        k_ = math.sqrt(1 - ((y_ - 0.11) / 0.255) ** 2); cp.tube([(_T @ Vector((0.170 * k_ * math.cos(a), y_, 0.088 + 0.116 * k_ * math.sin(a))), 0.0150) for a in [math.pi * i / 20 for i in range(21)]], f"stiefel_spange_{side}_{y_}", M["GOLD"], bevres=5)
    _k0 = leg_pt(side, 0.330) + Vector((sx * 0.02, 0.160, 0)); blatt(f"stiefel_knie_{side}", _k0, (0, 0.10, 1), (1, 0, 0), (0, 1, 0), 0.300, 0.088, M["GOLD"], dicke=0.030)      # Kniedorn

# === HAENDE: rechts die Faeustlings-Faust W4 am Schwert, links die offene Hand unter der Lichtkugel =====
fo = cp.build_grip_fist(M, pfx="handR_")
cp.place(fo, Matrix.Translation(FIST_C["R"]) @ ROT["R"].to_4x4() @ Matrix.Scale(HAND_S, 4))
fo = cp.build_open_hand(M, pfx="handL_", with_wrist=False)
cp.place(fo, Matrix.Translation(FIST_C["L"]) @ ROT["L"].to_4x4() @ Matrix.Scale(HAND_S * 1.04, 4) @ Matrix.Translation((0, 0, -0.160)))
for _o in bpy.data.objects:                          # blaue Schaerpe: teilt die blaue Flaeche nicht (2.2); Unterkleid statt nackter Arme
    if _o.name.startswith(("guertel", "arm_")) and _o.data.materials:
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
        cp.tube(ch, f"armschiene_{side}", M["STEEL"], bevres=16)
        for tA, tB in ((0.425, 0.468),):
            cp.rod(line_pt(side, tA), line_pt(side, tB), brac_r_at_t((tA + tB) / 2) + 0.003,
                   M["GOLD"], f"armschiene_{side}_riemen", verts=24)
    else:
        cp.tube([(fore_pt(side, q), r) for q, r in BRP], f"armschiene_{side}", M["STEEL"], bevres=16)
        for qA, qB in ((0.440, 0.510),):
            cp.rod(fore_pt(side, qA), fore_pt(side, qB), brp_r((qA + qB) / 2) + 0.003,
                   M["GOLD"], f"armschiene_{side}_riemen", verts=24)

for side, sx in (("R", 1), ("L", -1)):               # zwei goldene Dornfedern an jeder Armschiene, zum Ellbogen hin abstehend
    a_, b_ = (line_pt(side, 0.452), line_pt(side, 0.250)) if POSE == "ref" else (fore_pt(side, 0.475), fore_pt(side, 0.10))
    d_ = (b_ - a_).normalized()
    for j, v_ in enumerate(((sx * 0.95, 0.10, 0.30), (sx * 0.35, 0.90, 0.35))):
        o_ = Vector(v_); o_ = (o_ - d_ * o_.dot(d_)).normalized(); l_ = (d_ + o_ * 0.62).normalized()
        blatt(f"armschiene_{side}_dorn{j}", a_ + o_ * 0.085, l_, l_.cross(o_), (o_ - l_ * o_.dot(l_)).normalized(), 0.250, 0.052, M["GOLD"], dicke=0.030)

# === SCHULTERPLATTEN: zwei gestufte Stahlschalen mit Goldrand =================
PLATTE_MIT = 0.55                                    # so weit dreht die Platte mit dem Oberarm mit
for side, sx in (("R", 1), ("L", -1)):
    ax_ = Vector((sx * 0.62, 0.0, 0.78)).normalized()
    if POSE != "ref":
        _ruhe = Vector((sx * 0.556, 0.0, -0.831)); _arm = (ELBOW[side] - SH[side]).normalized()
        ax_ = Quaternion().slerp(_ruhe.rotation_difference(_arm), PLATTE_MIT) @ ax_
    R_ = Vector((0, 0, 1)).rotation_difference(ax_).to_matrix().to_4x4()
    for j, (c_, r_, zc) in enumerate((((sx * 0.500, 0.0, 1.300), 0.252, 0.018), ((sx * 0.462, 0.0, 1.375), 0.250, 0.040), ((sx * 0.424, 0.0, 1.450), 0.236, 0.070))):
        o = uv_sphere(f"platte_{side}_{j}", (0, 0, 0), (r_, r_, r_ * 0.92), M["STEEL"] if j == 1 else M["BLUE_E"], segs=56, rings=36)
        bisect_keep(o, (0, 0, zc), (0, 0, 1), keep_positive=True); o.data.transform(Matrix.Translation(c_) @ R_)
        m_ = o.modifiers.new("s", 'SOLIDIFY'); m_.thickness = 0.020; m_.offset = -1
        rr = r_ * math.sqrt(1 - (zc / (r_ * 0.92)) ** 2)
        t_ = cp.tube([(Matrix.Translation(c_) @ R_ @ Vector((rr * math.cos(2 * math.pi * k / 32), rr * math.sin(2 * math.pi * k / 32), zc)), 0.021)
                      for k in range(32)], f"platte_{side}_rand{j}", M["GOLD"], bevres=6)
        t_.data.splines[0].use_cyclic_u = True; t_.data.use_fill_caps = False

    for j, (gr, l_, rr, y_) in enumerate(((38, 0.400, 0.062, 0.020), (72, 0.320, 0.054, 0.030))):        # Schulterdornen, nach oben geschwungen
        a = math.radians(gr); D0, D1 = Vector((sx * math.sin(a), 0, math.cos(a))), Vector((sx * math.sin(a - 0.75), -0.10, math.cos(a - 0.75))); b0 = Vector((sx * 0.440, y_, 1.410)) + D0 * 0.205; pk = []
        for k in range(13):
            t = k / 12; pk.append((b0 + D0 * (l_ * (t - 0.35 * t * t)) + D1 * (l_ * 0.55 * t * t), rr * (1 - t) ** 0.85 + 0.002))
        cp.tube(pk, f"platte_{side}_dorn{j}", M["GOLD"], bevres=10)
    uv_sphere(f"platte_{side}_stein", (0, 0, 0), (0.060, 0.030, 0.060), M["KR_B"], segs=28, rings=16).data.transform(Matrix.Translation((sx * 0.500, 0.236, 1.480)) @ Euler((math.radians(28), 0, math.radians(-sx * 14))).to_matrix().to_4x4())

# === BRUSTWAPPEN: goldener Stern (Dorffahnen) zwischen zwei Fluegeln ===================
def brust_pt(x, z, off=0.036):
    return Vector((x, EVF(z) * math.sqrt(max(0.0, 1 - (x / EVR(z)) ** 2)) + off, z))


kristall("wappen_kristall", brust_pt(0, 1.185, 0.040), 0.078, 0.190, Vector((0, 0.10, 1)), Vector((1, 0, 0)), unten=1.15)
for sg in (1, -1):
    for j, (gr, l_, z_) in enumerate(((58, 0.250, 1.215), (34, 0.285, 1.190), (10, 0.270, 1.160), (-14, 0.220, 1.130))):
        a = math.radians(gr); rows = []
        for i in range(13):
            t = i / 12; b = 0.036 * math.sin(math.pi * (0.03 + 0.97 * t ** 0.8)) ** 0.85; m_ = 0.070 + l_ * t
            rows.append([brust_pt(sg * (m_ * math.cos(a) - b * q * math.sin(a)), z_ + (l_ * t) * math.sin(a) + b * q * math.cos(a), 0.040) for q in (-1, -0.5, 0, 0.5, 1)])
        netz(f"wappen_feder_{sg}_{j}", rows, M["GOLD"], dicke=0.016)
for j, (z_, b_) in enumerate(((0.960, 0.300),)):       # Unterkante des Brustpanzers: Goldkante in V-Form
    cp.tube([(brust_pt(b_ * q, z_ + 0.075 * abs(q) ** 1.3, 0.030), 0.0150 * (1 - 0.5 * abs(q))) for q in [-1 + k / 14 for k in range(29)]], f"wappen_bauch_{j}", M["GOLD"], bevres=6)

# === HUEFTPLATTEN: je Seite drei spitze Stahlblaetter mit Goldrand; vorn und hinten bleibt der Rock blau =====
def tassette(name, u0, breite, t1):
    """Blatt auf der Rockflaeche: u0 Mitte (Winkel), breite halber Winkel, t1 Spitze."""
    NX, NY = 16, 22; rows = []
    for i in range(NY + 1):
        q = i / NY; b = breite * (0.80 + 0.35 * q) * (1.0 if q < 0.50 else max(0.0, 1 - (q - 0.50) / 0.50) ** 0.85 + 0.0001)
        rows.append([rock_pt(u0 + b * (-1 + 2 * k / NX), 0.02 + t1 * q, 0.034 + 0.016 * (1 - (-1 + 2 * k / NX) ** 2)) for k in range(NX + 1)])
    o = netz(name, rows, M["STEEL"], dicke=0.018); o.data.materials.append(M["GOLD"])
    for i_, p_ in enumerate(o.data.polygons):
        c_ = p_.index; z_, s_ = c_ // NX, c_ % NX; p_.material_index = 1 if s_ in (0, 1, NX - 2, NX - 1) or z_ >= NY - 3 else 0
    return o


for side, u_ in (("R", 0.0), ("L", math.pi)):
    for j, (du, b_, t_) in enumerate(((0.46, 0.250, 0.70), (-0.46, 0.250, 0.70), (0.0, 0.300, 0.86))):
        ud = u_ + (du if side == "R" else -du); tassette(f"huefte_{side}_{j}", ud, b_, t_)
        cp.tube([(rock_pt(ud, 0.05 + (t_ - 0.12) * q, 0.062), 0.0115 * max(0.25, math.sin(math.pi * (0.08 + 0.84 * q))) ** 0.5) for q in [i / 12 for i in range(13)]], f"linie_huefte_{side}_{j}", M["STEEL_D"], bevres=4)      # gezeichneter Mittelgrat
def rock_vorn(x, y):
    return rock_pt(math.pi / 2 - x / 0.52, 0.53 - y / 0.45, 0.016)


stern("wappen_rockstern", rock_vorn, 0.112, 0.070, M["GOLD"], 0.016)
for sg in (1, -1):
    for j, (y0, x1, y1) in enumerate(((0.012, 0.175, 0.072), (-0.028, 0.150, 0.004))):
        rows = []
        for i in range(13):
            t = i / 12; b = 0.026 * math.sin(math.pi * (0.10 + 0.90 * t ** 0.85)) ** 0.8 + 0.001; x_ = 0.058 + (x1 - 0.058) * t; y_ = y0 + (y1 - y0) * t ** 1.4
            rows.append([rock_vorn(sg * x_, y_ + b * k) for k in (-1, 0, 1)])
        netz(f"wappen_rockfeder_{sg}_{j}", rows, M["GOLD"], dicke=0.014)


def bahn_pt(x, q):
    """Vorderbahn: kommt unter dem Rock hervor und haengt spitz zwischen den Beinschienen; q 0 .. 1 Spitze."""
    return rock_pt(math.pi / 2, 0.55, -0.050) + Vector((x, 0.090 * q - 0.6 * x * x, -0.420 * q)) + WEHEN_U * ((0.55 + 0.45 * q) ** 1.4)


_rows = [[bahn_pt((0.118 + 0.030 * q) * (1.0 if q < 0.74 else 1 - (q - 0.74) / 0.26 + 0.001) * (-1 + 2 * k / 12), q) for k in range(13)] for q in [i / 30 for i in range(31)]]
_o = netz("rock_bahn", _rows, M["BLUE"], dicke=0.018); _o.data.materials.append(M["GOLD"])
for p_ in _o.data.polygons:
    p_.material_index = 1 if p_.index % 12 in (0, 11) or p_.index // 12 >= 28 else 0
_by = EVF(0.84) + 0.115                             # Schnalle: Goldoval mit Eiskristall
uv_sphere("schnalle_oval", (0, _by - 0.004, 0.838), (0.110, 0.030, 0.082), M["GOLD"], segs=32, rings=20)
uv_sphere("schnalle_stein", (0, _by + 0.018, 0.838), (0.060, 0.022, 0.044), M["KR_B"], segs=28, rings=16)
uv_sphere("glanz_schnalle", (0.018, _by + 0.040, 0.852), (0.014, 0.004, 0.012), M["WHITE"], segs=16, rings=10)

# === KRISTALLSCHWERT (rechte Faust): Achse s ab Faustmitte =====================================
S_KNAUF, S_PARIER, KL_L, KL_B, KL_D = -0.290, 0.285, 1.640, 0.172, 0.050
SF = FIST_C["R"]


def sp(s, w=0.0, n=0.0):
    """Punkt am Schwert: s laengs, w quer in der Klingenebene, n senkrecht dazu."""
    return SF + D_SW * s + W_SW * w + N_SW * n


cp.tube([(sp(-0.260), 0.040), (sp(0.0), 0.043), (sp(S_PARIER), 0.040)], "schwert_griff", M["BLUE_D"], bevres=10)
uv_sphere("schwert_knauf", sp(S_KNAUF), (0.074, 0.074, 0.074), M["GOLD"], segs=28, rings=18)
for s_ in (-0.215, 0.215):
    cp.rod(sp(s_ - 0.018), sp(s_ + 0.018), 0.058, M["GOLD"], "schwert_zwinge", verts=24)
cp.tube([(sp(S_PARIER - 0.050), 0.052), (sp(S_PARIER), 0.082), (sp(S_PARIER + 0.055), 0.066)], "schwert_parier", M["GOLD"], bevres=10)
for sg in (1, -1):                                   # Parierstange: je Seite drei goldene Federn, schraeg nach aussen oben
    for j, (gr, l_, b_) in enumerate(((50, 0.300, 0.054), (74, 0.360, 0.058), (98, 0.270, 0.050))):
        a = math.radians(gr); L_ = D_SW * math.cos(a) + W_SW * (sg * math.sin(a))
        blatt(f"schwert_feder_{sg}_{j}", sp(S_PARIER) + L_ * 0.030, L_, L_.cross(N_SW), N_SW, l_, b_, M["GOLD"], dicke=0.034)
for sg in (1, -1):
    uv_sphere(f"schwert_stein_{sg}", (0, 0, 0), (0.044, 0.044, 0.044), M["KR_B"], segs=24, rings=16).data.transform(Matrix.Translation(sp(S_PARIER, 0, sg * 0.052)))


def klinge():
    """Eiskristall-Klinge: Rautenquerschnitt, je Seite eine helle und eine dunkle Facette, kantige Spitze."""
    bm = bmesh.new(); st = ((0.0, 0.50), (0.055, 1.02), (0.125, 0.66), (0.25, 0.74), (0.62, 1.00), (0.80, 0.86)); R_ = []
    for q, b in st:
        R_.append([bm.verts.new(sp(S_PARIER + 0.040 + KL_L * q, x * KL_B * b, n * KL_D)) for x, n in ((-1, 0), (0, 1), (1, 0), (0, -1))])
    ob = bm.verts.new(sp(S_PARIER + 0.040 + KL_L)); F = []
    for i, (a_, b_) in enumerate(zip(R_, R_[1:])):
        for k in range(4):
            F.append((k, 0, bm.faces.new((a_[k], a_[(k + 1) % 4], b_[(k + 1) % 4], b_[k]))))
    for k in range(4):
        F.append((k, 1, bm.faces.new((R_[-1][k], R_[-1][(k + 1) % 4], ob))))
    bm.faces.new(list(reversed(R_[0]))); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for k, sp_, f in F:                              # k 0/1 Vorderseite links/rechts, 2/3 Rueckseite
        f.material_index = (0, 1, 0, 1)[k] if not sp_ else (0, 1, 0, 1)[k]
    me = bpy.data.meshes.new("schwert_klinge"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("schwert_klinge", me); bpy.context.collection.objects.link(o)
    for k in ("KR_A", "KR_B", "KR_C"):
        me.materials.append(M[k])
    return o


klinge()
for sg in (1, -1):                                   # heller Kern auf dem Grat, zwei Lichtkanten im Kristall
    cp.tube([(sp(S_PARIER + 0.10 + KL_L * 0.78 * q, 0.0, sg * (KL_D + 0.002)), 0.0125 * max(0.15, math.sin(math.pi * (0.06 + 0.90 * q))) ** 0.6) for q in [i / 20 for i in range(21)]], f"linie_schwert_kern_{sg}", M["WHITE"], bevres=4)
    for q0, w0, l_ in ((0.24, -0.55, 0.16), (0.52, -0.50, 0.12), (0.36, 0.52, 0.12)):
        cp.tube([(sp(S_PARIER + KL_L * (q0 + l_ * t), KL_B * w0 * (1 - 0.35 * t), sg * KL_D * (1 - abs(w0)) + sg * 0.008), 0.0085 * max(0.2, math.sin(math.pi * (t * 0.9 + 0.05)))) for t in [i / 8 for i in range(9)]], f"linie_schwert_glanz_{sg}_{q0}", M["WHITE"], bevres=4)

# === HEILIGES FEUER: um die Klinge und ueber der linken Hand (heilt) ===========================
_LR = Vector((0.0, 0.0, 1.0)).rotation_difference(LOT)             # Feuer brennt nach oben, auch wenn sie sich vorbeugt


def flamme(name, c, hoch, bieg, l, rad, schl, ph, n=16):
    """Feuerzunge: dick am Fuss, spitz am Ende; bieg = wohin die Spitze zieht, schl = Schlaengeln."""
    H_ = _LR @ Vector(hoch).normalized(); B_ = _LR @ Vector(bieg); l, rad = l * FEUER_G, rad * FEUER_G ** 0.7; Q_ = H_.cross(Vector((0.35, 0.93, 0.0))).normalized(); P_ = []
    for i in range(n + 1):
        t = i / n; P_.append((Vector(c) + H_ * (l * t) + B_ * (l * t * t) + Q_ * (schl * l * t * math.sin(2 * math.pi * 0.9 * t + ph + FLAMME)), rad * 1.75 * (t + 0.10) ** 0.5 * (1 - t) ** 0.9 + 0.0015))
    return cp.tube(P_, name, M["FEUER"], bevres=10)


def flammenmantel(name, grund, zunge, material, dn, ph):
    """Feuer um die Klinge: eine Flaeche, deren Rand in Zungen nach oben auslaeuft. FLAMME laesst die Zungen an der Klinge hochwandern (schliesst nach 2 pi)."""
    NS, K, L_, rows = 190, 12, KL_L + 0.290 * min(1.15, SCHWERT_G), []; grund, zunge = grund * min(1.0, SCHWERT_G), zunge * SCHWERT_G

    def rand(s, sg):
        x = (4.0 * s / KL_L + ph + (0.5 if sg < 0 else 0.0) - FLAMME / (2 * math.pi)) % 1.0
        z = (x / 0.82) ** 1.9 if x < 0.82 else ((1 - x) / 0.18) ** 0.7
        unten = min(1.0, 0.45 + 0.55 * s / 0.16); q = max(0.0, (s - 0.66 * KL_L) / (L_ - 0.66 * KL_L)); oben = max(0.0, 1 - q ** 1.35)
        return (grund + zunge * z * unten) * oben + 0.0005

    q_ = lambda s: min(1.0, max(0.0, (s - 0.66 * KL_L) / (L_ - 0.66 * KL_L)))
    for i in range(NS + 1):
        s = L_ * i / NS; row = []
        for k in range(-K, K + 1):
            w = rand(s, 1 if k >= 0 else -1) * k / K; row.append(FLAMME_ZUG * ((0.25 + 0.75 * s / L_) * min(1.0, abs(w) / 0.10)) + sp(S_PARIER + 0.050 + s + 1.55 * max(0.0, abs(w) - 0.120) * (1 - 0.55 * q_(s)), w))
        rows.append(row)
    return netz(name, rows, M[material], dicke=dn)


if SCHWERT_G > 0.05:
    flammenmantel("schwert_flamme_a", 0.205, 0.185, "FEUER_A", 0.010, 0.10)
    flammenmantel("schwert_flamme_b", 0.182, 0.095, "FEUER_B", 0.020, 0.10)
FE_C = FIST_C["L"] + G_SH * 0.215 + N_SH * 0.040
for j, (dx, dy, l_, r_, nx, ny, ph) in enumerate(((0.0, 0.0, 0.800, 0.140, 0.0, 0.0, 0.0), (-0.110, 0.020, 0.520, 0.092, -0.22, 0.05, 1.9), (0.110, 0.010, 0.580, 0.096, 0.20, 0.04, 3.6), (0.015, 0.100, 0.420, 0.080, 0.05, 0.20, 5.0), (-0.010, -0.100, 0.460, 0.080, -0.04, -0.18, 2.7)) if FEUER_G > 0.05 else ()):
    flamme(f"kugel_feuer_{j}", FE_C + _LR @ Vector((dx, dy, 0.0)) * min(1.0, FEUER_G), (nx, ny, 1.0), (-nx * 0.8, -ny * 0.8, 0.0), l_, r_, 0.13, ph)
for j, (dx, dy, dz, l_) in enumerate(((-0.250, 0.030, 0.440, 0.150), (0.230, 0.050, 0.560, 0.130), (0.060, 0.030, 0.900, 0.120)) if FEUER_G > 0.05 else ()):      # abgerissene Funken
    flamme(f"kugel_funke_{j}", FE_C + _LR @ Vector((dx, dy, dz)) * FEUER_G, (0.0, 0.0, 1.0), (0.1, 0, 0), l_, 0.030, 0.10, 1.4 * j, n=10)

# === FLUEGEL: weisse Engelsfluegel mit Goldkante und Goldspitzen (Wunsch von Ufuk 2026-12-25, vorher blaue Deckfedern) ===========
# Drei Weisstoene halten die Federlagen lesbar. Blau (2.2) wird deshalb an der Figur ohne Fluegel gemessen.
FL_OBEN = dict(w=(0.150, -0.420, 1.290), neig=-0.42, arm=((0.0, 0.0), (0.180, 0.330), (0.400, 0.700), (0.680, 0.930)), dick=0.112, breit=0.108,       # grosses Paar, hoch aufgerichtet
               fed=((1.00, 82, 0.740), (0.98, 66, 0.880), (0.95, 51, 0.950), (0.91, 36, 0.940), (0.86, 21, 0.890), (0.80, 6, 0.830), (0.73, -9, 0.760), (0.65, -24, 0.690), (0.56, -38, 0.620), (0.46, -51, 0.550), (0.35, -63, 0.490), (0.23, -74, 0.430)))
FL_UNTEN = dict(w=(0.170, -0.400, 1.060), neig=0.30, arm=((0.0, 0.0), (0.190, 0.040), (0.390, 0.020), (0.560, -0.070)), dick=0.076, breit=0.086,      # kleines Paar, nach unten gerichtet
                fed=((1.00, 6, 0.520), (0.95, -10, 0.580), (0.87, -26, 0.590), (0.77, -42, 0.560), (0.65, -57, 0.510), (0.51, -70, 0.450), (0.36, -82, 0.390)))


def fluegel(side, nm_, G, F):
    sx = 1 if side == "R" else -1; ph, hb = math.radians(F["phi"]), math.radians(F["heb"]); pfx = f"fluegel_{side}_{nm_}"; D_ = G["dick"]
    W0 = Vector((sx * G["w"][0], G["w"][1], G["w"][2])); A0, B0 = Vector((sx * math.cos(ph), -math.sin(ph), 0.0)), Vector((0.0, G["neig"], 1.0)).normalized()
    A, B = A0 * math.cos(hb) + B0 * math.sin(hb), B0 * math.cos(hb) - A0 * math.sin(hb); N = A.cross(B); N = N if N.y > 0 else -N; N.normalize()
    arm = kurve([(a, b, 0) for a, b in G["arm"]], 60); pt = lambda a, b, n=0.0: W0 + A * a + B * b + N * n; gmin = G["fed"][-1][1]

    def feder(name, t, gr, l, b, off, material, spitze=None, ab=20, linie=False, biegen=-14.0):
        gr = gmin + (gr - gmin) * F["auf"]; p0 = arm[round(60 * t)]; NL, NQ = 26, 6; rows = []; mitte = []; x, y = p0.x, p0.y
        for i in range(NL + 1):
            q = i / NL; w = math.radians(gr + biegen * q); q_ = Vector((-math.sin(w), math.cos(w)))
            br = b * min(1.0, 0.45 + 2.4 * q) * (1.0 if q < 0.56 else max(0.0, 1 - ((q - 0.56) / 0.44) ** 1.45) + 0.001)          # Klinge: spitz zulaufend
            rows.append([pt(x + q_.x * br * k, y + q_.y * br * k, off + 0.26 * br * k) for k in [-1 + 2 * m / NQ for m in range(NQ + 1)]]); mitte.append((pt(x, y, off), q))
            x += math.cos(w) * l / NL; y += math.sin(w) * l / NL
        o = netz(f"{pfx}_{name}", rows, M[material], dicke=0.020)
        if spitze:
            o.data.materials.append(M[spitze])
            for p_ in o.data.polygons:
                p_.material_index = 1 if p_.index // NQ >= ab else 0
        if linie:
            cp.tube([(p, 0.0135 * max(0.2, 1 - 0.8 * q)) for p, q in mitte if 0.30 < q < 0.76], f"linie_{pfx}_{name}", M["FEDER_L"], bevres=3)

    for j, (t, gr, l) in enumerate(G["fed"]):
        feder(f"schwung_{j}", t, gr, l, G["breit"], 0.0, "FEDER", spitze="GOLD", ab=21, linie=True)
        for vs, sn in ((1, "v"), (-1, "h")):         # Deckfedern auf beiden Seiten: lange Reihe, davor kurze mit Goldspitzen
            feder(f"deck_{sn}_{j}", t, gr, l * 0.64, G["breit"] * 0.96, vs * 0.36 * D_, "FEDER_D")
            if j != 1:                               # am Fluegelbug liegen sie sonst zu dicht und wirken zerknittert
                feder(f"kurz_{sn}_{j}", t, gr, l * (0.34 if j < 3 else 0.40), G["breit"] * 0.92, vs * (0.84 if j < 3 else 0.94) * D_, "FEDER_K", spitze="GOLD", ab=20)
    cp.tube([(pt(arm[k].x, arm[k].y), D_ * (1 - 0.09 * k / 60) * (1 - 0.62 * max(0.0, (k - 36) / 24) ** 1.6)) for k in range(0, 61, 3)], f"{pfx}_arm", M["FEDER_K"], bevres=12)
    w_, d_ = arm[0], (arm[6] - arm[0]).normalized(); fa = lambda s: pt(w_.x + d_.x * D_ * s, w_.y + d_.y * D_ * s)                    # goldene Fassung am Ruecken: ohne sie sieht der Ansatz abgesaegt aus
    cp.tube([(fa(s), D_ * q) for s, q in ((-0.85, 0.55), (-0.45, 1.02), (0.10, 1.22), (0.55, 1.26), (0.85, 1.10))], f"{pfx}_fassung", M["GOLD"], bevres=12)
    kante = [(arm[k], arm[min(60, k + 1)] - arm[max(0, k - 1)]) for k in range(6, 61, 3)]; vz = 1 if nm_ == "o" else 1
    cp.tube([(pt(p.x - 0.90 * D_ * d.y / d.length, p.y + 0.90 * D_ * d.x / d.length), 0.42 * D_ * (1 - 0.45 * (k_ / 18) ** 2)) for k_, (p, d) in enumerate(kante)], f"{pfx}_kante", M["GOLD"], bevres=8)
    e, d = arm[60], (arm[60] - arm[54]).normalized(); q_ = Vector((-d.y, d.x, 0))                                                          # goldene Kralle und Kristall am Fluegelbug
    cp.tube([(pt(e.x - d.x * 0.10 + q_.x * 0.06 + (d.x * 0.7 + q_.x * 0.8) * D_ * 3.0 * t, e.y - d.y * 0.10 + q_.y * 0.06 + (d.y * 0.7 + q_.y * 0.8) * D_ * 3.0 * t), D_ * 0.62 * (1 - t) ** 0.8 + 0.002) for t in [k / 10 for k in range(11)]], f"{pfx}_kralle", M["GOLD"], bevres=10)
    if nm_ == "o":
        for vs in (1, -1):
            uv_sphere(f"{pfx}_stein{vs}", pt(e.x - d.x * 0.07, e.y - d.y * 0.07, vs * 0.075), (0.058, 0.058, 0.058), M["KR_B"], segs=28, rings=18)


M["FEDER_D"] = cp.mat("feder_deck", (0.700, 0.750, 0.870), rough=0.9)            # lange Deckfedern: einen Ton kuehler, damit die Lagen lesbar bleiben
M["FEDER_K"] = cp.mat("feder_kurz", (0.930, 0.935, 0.960), rough=0.9)            # kurze Deckfedern und Fluegelarm: am hellsten
M["FEDER_L"] = cp.mat("line_feder", (0.360, 0.420, 0.620), rough=0.9)
for side in ("R", "L"):
    fluegel(side, "o", FL_OBEN, FLUEGEL[side]); fluegel(side, "u", FL_UNTEN, FLUEGEL_U[side])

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


FIG = ("rumpf", "bein", "arm", "schulter", "hals", "kopf", "haar", "hut", "kragen", "hand", "sklera", "iris", "nase", "tunika", "rock",
       "guertel", "schnalle", "aermel", "stiefel", "armschiene", "schwert", "kugel", "platte", "bueschel", "locke", "ohr", "schein", "fluegel", "huefte", "wappen")
allp = obj_pts(FIG)                   # inkl. Schwert, Kugel und Fluegel (Bild-Rahmung)
_bodyp = obj_pts(tuple(p for p in FIG if p not in ("schwert", "kugel", "bueschel", "locke", "schein", "fluegel")))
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

# --- SCHWERT: mind. 60 % der Koerperhoehe, beruehrt nur die Faust
_s = [(p - SF).dot(D_SW) for p in obj_pts(("schwert_",))]; sw_len = max(_s) - min(_s)
KOERPER = ("arm_", "armschiene", "aermel", "schulter", "rumpf", "tunika", "rock", "guertel", "schnalle", "kopf", "hut", "haar", "bein", "stiefel", "platte", "bueschel", "locke", "kragen", "ohr", "huefte", "wappen", "schein")
OHNE_ARM = tuple(k for k in KOERPER if k != "arm_")
c_sw = clearance(("schwert_",), OHNE_ARM + ("handL_", "kugel", "fluegel")); c_kl = clearance(("schwert_klinge", "schwert_parier", "schwert_feder", "schwert_knauf"), ("handR_",))
print(f"SCHWERT: Laenge {sw_len:.3f} = {100 * sw_len / T:.0f}% von T (>= 60%) | SCHWERT-FREI {c_sw:+.3f} (>= +0.01) | Klinge/Parier/Knauf -> Faust {c_kl:+.3f} (>= 0)")
must(sw_len >= 0.60 * T, "Schwert zu kurz"); must(c_sw >= 0.01, "Schwert beruehrt Koerper oder Fluegel"); must(c_kl >= 0.0, "Klinge steckt in der Faust")
c_ku = clearance(("kugel_",), OHNE_ARM + ("arm_", "handL_", "fluegel")); print(f"KUGEL-FREI: {c_ku:+.3f} (>= +0.01)"); must(c_ku >= 0.01, "Lichtkugel beruehrt Hand oder Koerper")
c_lo = clearance(("locke_",), ("platte", "kragen", "tunika", "rumpf", "guertel", "rock", "armschiene", "aermel", "wappen"))
print(f"LOCKEN-FREI: {c_lo:+.3f} (>= +0.003)"); must(c_lo >= 0.003, "Locke steckt in der Kleidung")
c_fl = clearance(("fluegel_",), tuple(k for k in KOERPER if k not in ("rumpf", "tunika", "schulter", "aermel", "kragen")) + ("kragen_halsberge", "kragen_goldrand", "handR_", "handL_")); print(f"FLUEGEL-FREI: {c_fl:+.3f} (>= +0.003, ausser der Wurzel am Ruecken)"); must(c_fl >= 0.003, "Fluegel steckt in Haar, Platte oder Rock")
c_sc = clearance(("schein_",), ("hut", "bueschel", "kopf", "haar", "fluegel")); print(f"SCHEIN-FREI: {c_sc:+.3f} (>= +0.02)"); must(c_sc >= 0.02, "Heiligenschein beruehrt den Helm")
if min(c_sw, c_ku, c_lo, c_fl) < 0.01:
    for _a in ("schwert_griff", "schwert_knauf", "schwert_feder", "schwert_klinge", "kugel_", "locke_", "fluegel_R", "fluegel_L"):
        for _b in KOERPER + ("fluegel_", "handL_", "kragen_halsberge", "kragen_goldrand"):
            if _b != "arm_" and (_a != "locke_" or _b not in ("kopf", "haar", "bueschel", "ohr")) and _a[:4] != _b[:4] and (_c := clearance((_a,), (_b,))) < 0.01:
                print(f"  KONTAKT {_a} -> {_b}: {_c:+.3f}")

# --- AUGEN-FREI + MUND-FREI in der SPIELKAMERA (30 Grad von oben) -----------
# Echte Sichtpruefung per Strahl: von jedem Gesichtsmerkmal zur Kamera. Zaehlt
# nur, was der Kopf selbst nicht ohnehin verdeckt (Rueckseite/Unterseite).
# Sicherheitsabstand: der Strahl startet MARGIN oberhalb der Brauen bzw.
# MARGIN unterhalb der Mundlinie — bleibt auch DER frei, ist Luft da.
OCC_HEAD = bvh_of(("kopf", "nase", "sklera", "iris", "haar"))
OCC_HAT = bvh_of(("hut",))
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
GEAR = bvh_of(("schwert_", "kugel_", "hand", "arm_", "armschiene", "platte", "locke_", "fluegel_", "schein_"))
for az in (0, 315, 45):
    c = cam_dir(az)
    _g = [blocked(q_, GEAR, c) for q_ in (brauen, augen, mund)]
    print(f"GESICHT-FREI az{az}: von Ausruestung, Locken oder Fluegeln verdeckt: Brauen {_g[0]}, Augen {_g[1]}, Mund {_g[2]} (alle 0)")
    must(all(q_[0] == 0 for q_ in _g), f"Ausruestung verdeckt das Gesicht (az{az})")
    bb, bv = blocked(brauen, OCC_HAT, c, dz=+MARGIN)
    ab, av = blocked(augen, OCC_HAT, c)
    mb, mv = blocked(mund, OCC_HAT, c)
    print(f"AUGEN-FREI az{az}: Brauen (+{MARGIN}) vom Helm verdeckt {bb}/{bv} | "
          f"Augen verdeckt {ab}/{av} (alle 0)")
    # IRIS-SICHTBAR: Brauen duerfen die Augen anschneiden, aber nicht schliessen
    ib, iv = blocked(iris, OCC_BROWS, c)
    print(f"IRIS-SICHTBAR az{az}: von den Brauen verdeckt {ib}/{iv} = {100*ib/max(iv,1):.0f}% (<= 40%)")
    assert iv > 0 and ib / iv <= 0.40, f"Brauen verdecken die Iris zu stark (az{az})"
    assert bv > 0 and av > 0 and mv > 0, f"Gesicht aus az{az} nicht sichtbar?"
    must(bb == 0 and ab == 0, f"Helm verdeckt Brauen/Augen (az{az})")
    must(mb == 0, f"Helm verdeckt den Mund (az{az})")
    if ANIME:
        OCC_BANGS = bvh_of(("bueschel_",))
        pb, pv = blocked(brauen, OCC_BANGS, c)
        pa, pav = blocked(augen, OCC_BANGS, c)
        print(f"PONY-FREI az{az}: Brauen vom Haar verdeckt {pb}/{pv} = {100*pb/max(pv,1):.0f}% "
              f"(<= 20%) | Augen {pa}/{pav} (0)")
        if pa or pb / max(pv, 1) > 0.15:             # welche Straehne ist es?
            _w = sorted(((blocked(brauen, bvh_of((o.name,)), c)[0], o.name) for o in bpy.data.objects if o.name.startswith(("bueschel_stirn", "bueschel_scheitel"))), reverse=True)[:3]
            print("  PONY:", ", ".join(f"{n_} {k_}" for k_, n_ in _w))
        must(pa == 0 and pb / max(pv, 1) <= 0.20, f"Pony verdeckt Augen/Brauen (az{az})")

if stage == "asserts":
    print("DONE")
    sys.stdout.flush()
    os._exit(0)

# === KAMERA / LICHT / RENDER (wie figur_check.py) =============================
if "ohnefluegel" in argv:                            # nur fuer die Farbmessung (2.2): Figur ohne die weissen Fluegel
    for o in bpy.data.objects:
        o.hide_render = o.hide_render or "fluegel_" in o.name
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
        "skin":  dict(tint=(0.70, 0.52, 0.60), hi=0.55, hi_thr=0.55, rim=0.26, thr=0.10),
        "nose":  dict(tint=(0.70, 0.52, 0.60), hi=0.0, rim=0.20, thr=0.10),
        "lippe": dict(tint=(0.72, 0.55, 0.62), hi=0.55, hi_thr=0.50, rim=0.0, thr=0.10),
        # Haar/Bart: niedrigere Licht-Schwelle -> Bart-Vorderseite liegt im Licht,
        # Schatten nur unter Kinn/Krempe (sonst war der ganze Bart ein dunkler Block)
        "hair":  dict(tint=(0.56, 0.42, 0.52), hi=0.0, rim=0.0, band=True, thr=0.10, glanz=(0.850, 0.330, 0.090)),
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
        "weiss": dict(tint=(0.66, 0.70, 0.88), hi=0.0, rim=0.0),
        "blue_email": dict(tint=(0.50, 0.52, 0.78), hi=0.50, hi_thr=0.62, rim=0.0),
        "feder": dict(tint=(0.68, 0.74, 0.92), hi=0.0, rim=0.0, thr=0.10),
        "feder_deck": dict(tint=(0.72, 0.77, 0.92), hi=0.0, rim=0.0, thr=0.10),
        "feder_kurz": dict(tint=(0.68, 0.74, 0.92), hi=0.0, rim=0.0, thr=0.10),
        "gold":  dict(tint=(0.70, 0.46, 0.36), hi=1.10, hi_thr=0.45, rim=0.0),
    }

    def cel(mat_, tint=(0.62, 0.58, 0.74), hi=0.0, hi_thr=0.6, rim=0.0, thr=CEL_THR, band=False,
            bent=False, glanz=None):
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
            hc = Vector(glanz) if glanz else Vector([min(1.0, c * 2.1 + 0.07) for c in base])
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
        """Anime-Iris: oben dunkel, unten eisblau (Objekt-Z), ungeschattet."""
        nt = mat_.node_tree; N = nt.nodes; L = nt.links
        tc = N.new("ShaderNodeTexCoord")
        sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sx.inputs[0])
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.07, 0.06
        L.new(sx.outputs["Z"], mr.inputs["Value"])
        rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = 'CONSTANT'
        e = rp.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0.620, 0.960, 1.000, 1)
        e[1].position, e[1].color = 0.36, (0.130, 0.560, 0.930, 1)
        e3 = e.new(0.74); e3.color = (0.015, 0.110, 0.360, 1)
        L.new(mr.outputs["Result"], rp.inputs[0])
        em = N.new("ShaderNodeEmission"); L.new(rp.outputs[0], em.inputs["Color"])
        L.new(em.outputs[0], N["Material Output"].inputs["Surface"])

    def feuer_grad(mat_):
        """Feuer: von jeder Seite heller Kern, gelbe Mitte, orange Rand (Blickwinkel zur Flaeche), ungeschattet."""
        nt = mat_.node_tree; N = nt.nodes; L = nt.links
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
        rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = 'CONSTANT'; e = rp.color_ramp.elements
        e[0].position, e[0].color = 0.0, (1.000, 0.900, 0.480, 1)
        e[1].position, e[1].color = 0.12, (1.000, 0.640, 0.110, 1)
        e3 = e.new(0.36); e3.color = (0.960, 0.300, 0.030, 1)
        L.new(lw.outputs["Facing"], rp.inputs[0]); em = N.new("ShaderNodeEmission"); L.new(rp.outputs[0], em.inputs["Color"])
        L.new(em.outputs[0], N["Material Output"].inputs["Surface"])

    for m_ in list(bpy.data.materials):
        if not m_.use_nodes or "Principled BSDF" not in m_.node_tree.nodes:
            continue
        if m_.name == "iris_anime":
            iris_grad(m_)
        elif m_.name == "feuer":
            feuer_grad(m_)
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
                "locke": 0.009, "hut_kristall": 0.008, "hut_fassung": 0.007, "hut_reif": 0.009, "hut_kamm": 0.009, "hut_relief": 0.006, "hut_scheibe": 0.007, "hut_stein": 0.006, "schwert_flamme": 0.008, "wappen_kristall": 0.008, "platte": 0.011, "stiefel_knie": 0.008, "hut_feder": 0.007, "hut_helm": 0.013, "schein": 0.010, "wappen": 0.006, "huefte": 0.010, "schnalle_stein": 0.005, "kragen_goldrand": 0.008, "schwert_zwinge": 0.008, "schwert_feder": 0.009, "schwert_stein": 0.005, "schwert_klinge": 0.013,
                "kugel_funke": 0.008, "kugel": 0.010, "handL_": 0.010, "fluegel": 0.009, "mund_hoehle": 0.005}
    OL_SKIP = ("glanz", "iris", "ohr_innen", "nase_fluegel", "nase_ruecken", "wimper", "bartlinie", "linie_",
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
                               "glanz", "ohr", "locke", "hut_", "bueschel", "linie_", "mund_", "schein", "kugel", "fluegel", "wappen", "schwert_flamme")):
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


# === BILDFOLGEN-EXPORT: ab hier nur Referenz-Bilder; Posen und Bewegungen rendert einheit_bewegung.py ===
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
    cam_data.ortho_scale = 1.62
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.cycles.samples = 96
    shoot(Vector((0, 0, 2.10)), 72, 0, os.path.join(OUT, "sheet_FACE.png"))
elif stage == "gesicht":
    # Schnell-Iteration am Gesicht: Front (wie sheet_FACE) + 3/4 aus der Spielkamera
    cam_data.ortho_scale = 1.62
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.cycles.samples = 96
    shoot(Vector((0, 0, 2.10)), 72, 0, os.path.join(OUT, "gesicht_front.png"))
    shoot(Vector((0, 0, 2.10)), 60, 315, os.path.join(OUT, "gesicht_az315.png"))
    shoot(Vector((0, 0, 2.10)), 72, 270, os.path.join(OUT, "gesicht_seite.png"))
elif stage == "rund":                                # vier Spielrichtungen, wie im Kampf zu sehen
    sc.render.resolution_x = sc.render.resolution_y = 640
    cam_data.ortho_scale = T * 1.62
    for az_ in (45, 135, 225, 315):
        shoot(Vector((0, 0, T * 0.47)), 60, az_, os.path.join(OUT, f"rund_{az_}.png"))
elif stage == "spiel":
    sc.render.resolution_x = sc.render.resolution_y = 768
    sc.cycles.samples = 128
    cam_data.ortho_scale = T * 1.24
    shoot(Vector((0, 0, T * 0.47)), 60, 315, os.path.join(OUT, "spiel_az315.png"))
else:
    target = Vector((0, 0, T * 0.485))
    cam_data.ortho_scale = T * 1.24
    for vname, el_deg, az_deg in (("front", 88, 0), ("side", 90, 90), ("spiel", 60, 315)):
        shoot(target, el_deg, az_deg, os.path.join(OUT, f"figur_{vname}.png"))
print("DONE")
