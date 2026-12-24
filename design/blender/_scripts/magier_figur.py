# -*- coding: utf-8 -*-
"""MAGIER (Menschen-Koenigreich, Einheit `mage`) - Referenz-Figur (Anime-Look, ART_STYLE).

Gleicher Koerper, Kopf, Fausthaltung, Cel-Shader, Konturen und Pruefungen wie die
abgenommene Heilerin (heilerin_figur.py). Eigen (ART_STYLE 2.9):
  * dunkelhaeutiger MANN um die 60, warme braune Augen, buschige Brauen, ruhiger kluger Blick
  * silberweisses HAAR, Schnauzer mit langen Spitzen und langer, spitz gekaemmter BART (Signatur)
  * SPITZHUT koenigsblau mit breiter Krempe, Goldrand, Goldstern und umgeknickter Spitze
  * GEWAND bodenlang koenigsblau mit Goldsaum und Goldsternen, Schulterumhang, Schulterkappen aus Stahl
  * STERNENSTAB rechts: goldener Halbmond mit schwebendem Sternkristall; links schwebt ueber der offenen Hand
    ein aufgeschlagenes ZAUBERBUCH; am Guertel Schriftrolle und Tasche

Aufruf:
  blender -b --factory-startup --python magier_figur.py -- <outdir> [stage] [soft]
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
ANIME = True                               # den Magier gibt es nur im Anime-Look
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
cp.COL_HAIR = (0.560, 0.585, 0.660)          # silberweiss, kuehl
cp.COL_SKIN = (0.190, 0.062, 0.030)          # dunkles warmes Braun (Ritter dunkler, Schildtraegerin roetlicher)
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
M["LIP"] = cp.mat("lippe", (0.235, 0.070, 0.058), rough=0.9)
M["FALTE"] = cp.mat("line_falte", (0.075, 0.022, 0.014), rough=0.9)            # gezeichnete Lachfalten
M["WEISS"] = cp.mat("weiss", (0.800, 0.810, 0.850), rough=0.9)               # weisser Stoff
M["SEITE"] = cp.mat("seite", (0.830, 0.740, 0.560), rough=0.9)               # Buchseiten: warmes Pergament
M["RUNE"] = cp.mat("line_rune", (0.045, 0.270, 0.720), rough=0.9)            # Zauberschrift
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
# Rechts steht der Stab neben ihm auf dem Boden, links schwebt das Buch ueber der offenen Hand.
FIST_C = {"R": Vector((0.860, 0.140, 0.820)), "L": Vector((-0.800, 0.390, 0.930))}
SW_TILT_OUT, SW_TILT_FWD = 8.0, 1.0         # Stab fast senkrecht, leicht nach aussen
D_SW = Vector((math.sin(math.radians(SW_TILT_OUT)), math.sin(math.radians(SW_TILT_FWD)),
               math.cos(math.radians(SW_TILT_OUT)))).normalized()
# Ringebene des Stabkopfs: Blickrichtung zwischen Front und Spielkamera az315 -> in beiden Ansichten offen
_n0 = Vector((-0.38, 0.92, 0.0)); N_SW = (_n0 - D_SW * _n0.dot(D_SW)).normalized()
W_SW = N_SW.cross(D_SW).normalized()
G_SH = Vector((-0.20, 0.30, 0.93)).normalized()                 # Buchflaeche: nach oben, leicht zur Spielkamera
_h0 = Vector((-0.80, 0.60, 0.0)); N_SH = (_h0 - G_SH * _h0.dot(G_SH)).normalized()       # Finger der linken Hand, zugleich Buchruecken
ROT = {
    "R": cp.orient_matrix(-D_SW, Vector((-0.5, -0.866, 0.0)), mirror=True),
    "L": cp.orient_matrix(N_SH, G_SH),          # offene Hand: Finger nach vorn, Handflaeche oben
}

# === POSEN ====================================================================
# Posen und Bildfolgen kommen aus bewegung_daten.py; hier entsteht nur die Referenz-Haltung.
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
WEHEN, WEHEN_U, WELLE = Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0)), 0.0      # Umhang, Gewandsaum
WEHEN_Z, WEHEN_B, WEHEN_H = Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))      # Bart, Band am Stab, Hutspitze
GRIFF = 0.0                       # Griffstelle am Stab (+ = naeher am Ring)
LOT = Vector((0.0, 0.0, 1.0))     # senkrecht nach oben: Aermel und Band richten sich danach
BUCH_HOCH, BUCH_DREH = 0.0, 0.0   # Schweben: Hoehe ueber der Hand, Drehung um die eigene Achse (Grad)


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
bisect_keep(haar, (0, 0, 0.170), (0, -0.62, 1), keep_positive=True)
head_objs.append(haar)
# === GESICHT: Schnauzer mit langen Spitzen, Unterlippe, Lachfalten ============================
M["NOSE"] = cp.mat("nose", (0.152, 0.047, 0.024), rough=0.95)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)


drop(("sklera", "iris", "glanz", "Braue_", "nase", "MundDecal", "ohr"))
SCHN = [(0.000, -0.150, 0.024), (0.045, -0.151, 0.037), (0.096, -0.168, 0.042), (0.146, -0.200, 0.038),
        (0.188, -0.248, 0.031), (0.216, -0.306, 0.022), (0.232, -0.366, 0.012), (0.240, -0.410, 0.004)]     # Spitzen fallen in den Bart
for sgn in (1, -1):
    head_objs.append(cp.tube([(Vector((sgn * x, cp.yface(sgn * x, z) + 0.016 + 0.10 * max(0.0, x - 0.14), z)), r) for x, z, r in SCHN],
                             f"schnauzer_{'R' if sgn > 0 else 'L'}0", M["HAIR"], bevres=8))
LIP_Z = -0.228
head_objs.append(cp.sphere("lippe", (0, cp.yface(0, LIP_Z) + 0.016, LIP_Z), 0.074, M["LIP"], scale=(1.0, 0.46, 0.40)))
for sgn in (1, -1):                                  # zwei Lachfalten am Augenwinkel, eine unter dem Auge
    for j, (z0, z1) in enumerate(((0.040, 0.066), (-0.006, -0.018))):
        _p = [(sgn * (0.318 + 0.060 * q), z0 + (z1 - z0) * q) for q in (0.0, 0.5, 1.0)]
        head_objs.append(cp.tube([(Vector((x_, cp.yface(x_, z_) + 0.003, z_)), r_) for (x_, z_), r_ in zip(_p, (0.003, 0.0075, 0.003))], f"linie_falte_{sgn}_{j}", M["FALTE"], bevres=4))
    _p = [(sgn * (0.090 + 0.170 * q), -0.118 - 0.020 * math.sin(math.pi * q)) for q in (0.0, 0.25, 0.5, 0.75, 1.0)]
    head_objs.append(cp.tube([(Vector((x_, cp.yface(x_, z_) + 0.003, z_)), r_) for (x_, z_), r_ in zip(_p, (0.002, 0.006, 0.007, 0.006, 0.002))], f"linie_falte_{sgn}_u", M["FALTE"], bevres=4))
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
    M["IRIS_A"] = cp.mat("iris_anime", (0.26, 0.10, 0.03), rough=0.3)
    M["PUPIL"] = cp.mat("iris_pupil", (0.025, 0.010, 0.005), rough=0.3)
    M["BROW"] = cp.mat("hair_brow", tuple(c * 0.90 for c in cp.COL_HAIR), rough=0.95)
    AEX, AEZ = 0.168, 0.030
    ARX, ARY, ARZ = 0.124, 0.058, 0.114
    LID_SLOPE, LID_H = -0.05, 0.56          # Lidkante: Steigung nach aussen, Hoehe (x ARZ)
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
        head_objs.append(cp.sphere("iris", (ix, iy, iz), 1.0, M["IRIS_A"], scale=(0.068, 0.020, 0.088)))
        head_objs.append(cp.sphere("iris_pupille", (ix, iy + 0.009, iz - 0.006), 1.0, M["PUPIL"],
                                   scale=(0.030, 0.012, 0.045)))
        # Glanz (flach, sonst steht er von der Seite ueber den Gesichtsrand): gross oben auf der Lichtseite (+x = Bild links), klein unten
        head_objs.append(cp.sphere("glanz", (ix + 0.024, iy + 0.0185, iz + 0.028), 1.0, M["WHITE"], scale=(0.021, 0.005, 0.021)))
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
        # Brauen: buschig, sanft gebogen, aussen lang und spitz nach oben
        bpts = []
        for i in range(13):
            xn = -1 + 2 * i / 12
            x = sgn * (0.170 + 0.130 * xn)
            z = 0.178 + (0.010 if sgn < 0 else 0.0) + 0.001 * xn - 0.030 * xn ** 2 + 0.034 * max(0.0, xn) ** 4      # eine Braue hoeher: wach und klug statt zornig
            r = 0.0300 * (1.0 - 0.72 * ((xn + 1) / 2) ** 1.5) * min(1.0, 0.55 + 1.6 * (xn + 1) / 2) + 0.004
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

    M["HAIR_LINE"] = cp.mat("line_hair", (0.170, 0.185, 0.265), rough=0.9)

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

    # kleine Anime-Nase
    _nz = -0.070
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.010, _nz), 1.0, M["NOSE"],
                               scale=(0.066, 0.060, 0.052)))

for v in head.data.vertices:                         # Kiefer schmal zulaufend
    if v.co.z < 0:
        v.co.x *= 1.0 - 0.110 * min(1.0, -v.co.z / (HR * HSZ)) ** 1.3

# --- HAAR + BART + SPITZHUT (kopf-lokal) -----------------------------------------------------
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
    """Vierzackiger Stern (Wappen auf den Dorffahnen); abb(x, y) -> Punkt. bauch = wie weit die Kanten ausbauchen.
    Waagrechte Reihen: ein Netz, das zur Mitte laeuft, hat dort Splitter, und der Umriss scheint als dunkler Strich durch."""
    rows = []
    for k in range(-n, n + 1):
        t = abs(k) / n; b = 2 * t * (1 - t) * bauch; y_ = math.copysign(hoch * (t * t + b), k); x_ = quer * ((1 - t) ** 2 + b)
        rows.append([abb(x_ * q, y_) for q in (-1.0, -0.6, -0.2, 0.2, 0.6, 1.0)])
    return netz(name, rows, material, dicke=dicke)


def mond(name, abb, r, material, dicke):
    """Mondsichel, offen nach rechts oben; abb(x, y) -> Punkt."""
    rows = []; c, s_ = math.cos(0.5), math.sin(0.5)
    for i in range(25):
        a = math.radians(62 + 236 * i / 24); xo, y_ = r * math.cos(a), r * math.sin(a); h = r * math.cos(math.radians(62)); xi = h + (xo - h) * 0.42
        rows.append([abb((xo + (xi - xo) * q) * c - y_ * s_, (xo + (xi - xo) * q) * s_ + y_ * c) for q in (0.0, 0.33, 0.67, 1.0)])
    return netz(name, rows, material, dicke=dicke)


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


HEAD_CZ = CHIN_Z - HEAD_S * min(v.co.z for v in head.data.vertices)


# HAAR: kurz, silberweiss, schaut an den Schlaefen und im Nacken unter dem Hut hervor
LN1, LN2 = ((0.05, 0.14, 0.92),), ((-0.30, 0.10, 0.92), (0.28, 0.18, 0.94))
for sg in (1, -1):
    for j, (u0, z1, w0) in enumerate(((0.98, 0.060, 0.080), (1.16, -0.060, 0.092), (1.86, -0.130, 0.110), (2.18, -0.230, 0.120), (2.52, -0.285, 0.125), (2.86, -0.310, 0.125))):
        bueschel(f"bueschel_kurz_{sg}_{j}", sg * u0, 0.420, sg * (u0 + 0.05), z1, w0, off0=0.018, off1=0.034 + 0.010 * (j % 2), th0=0.040, hl_t=0.55, ol_t=0.12, lines=LN1, teeth=2)
bueschel("bueschel_kurz_mitte", math.pi, 0.420, math.pi, -0.330, 0.125, off0=0.018, off1=0.050, th0=0.040, hl_t=0.55, ol_t=0.12, lines=LN1, teeth=2)


# BART: Backen und Kinn dicht, vorn lange Straehnen, die in EINER Spitze auf der Brust auslaufen
def wange(u):
    return -0.300 + 0.262 * min(1.0, abs(u) / 1.02) ** 1.9


for lage, (us, lg, w0, o1) in enumerate((((1.04, 0.84, 0.62, 0.42), 0.230, 0.112, 0.044), ((0.94, 0.73, 0.52), 0.160, 0.084, 0.058))):
    for j, u in enumerate(us):
        for sgn in (1, -1):
            bueschel(f"bart_backe_{lage}{j}_{'R' if sgn > 0 else 'L'}", sgn * u, wange(u) + 0.030, sgn * (u - 0.16), max(-0.490, wange(u) - lg), w0,
                     th0=0.038, off0=0.004 + 0.008 * lage, off1=o1, sway=sgn * 0.03, hl_t=0.42, ol_t=0.12, lines=LN1, teeth=2)
BART_SPITZE = Vector((0.0, 0.560, -0.985))
for j, (x0, z0, xm, ym, xe, ze, w0) in enumerate(((0.250, -0.300, 0.255, 0.480, 0.150, -0.700, 0.095), (-0.250, -0.300, -0.255, 0.480, -0.150, -0.700, 0.095),
                                                  (0.150, -0.290, 0.165, 0.555, 0.070, -0.850, 0.105), (-0.150, -0.290, -0.165, 0.555, -0.070, -0.850, 0.105),
                                                  (0.000, -0.285, 0.000, 0.610, 0.000, -0.985, 0.125))):
    a_ = Vector((x0, cp.yface(x0, z0) + 0.006, z0)); m_ = Vector((xm, ym, -0.520)); e_ = Vector((xe, BART_SPITZE.y - 0.35 * abs(xe), ze))
    C = [(p + WEHEN_Z * (max(0.0, (-0.45 - p.z) / 0.53) ** 1.5), Vector((0.9 * p.x, 1.0, 0.10)).normalized()) for p in kurve([a_, m_, m_.lerp(e_, 0.52) + Vector((0, 0.016, 0)), e_], 48)]
    strang(f"bart_lang_{j}", C, w0, 0.058, curl=0.30, hl_t=0.40, ol_t=0.05, lines=LN1 if j < 4 else ((-0.42, 0.16, 0.88), (0.0, 0.10, 0.94), (0.42, 0.16, 0.88)), teeth=3)
for sgn in (1, -1):                                  # gezeichnete Straehnenlinien im Schnauzer
    for li, th_ in enumerate((0.50, -0.35)):
        pts = []
        for i, (x, z, r) in enumerate(SCHN[1:-2]):
            c_ = Vector((sgn * x, cp.yface(sgn * x, z) + 0.016 + 0.10 * max(0.0, x - 0.14), z)); ua = math.asin(max(-1.0, min(1.0, sgn * x / (HR * HSX))))
            pts.append((c_ + Vector((math.sin(ua), math.cos(ua), 0.0)) * ((r + 0.003) * math.cos(th_)) + Vector((0, 0, 1)) * ((r + 0.003) * math.sin(th_)), 0.0042 * (0.4 if i in (0, 4) else 1.0)))
        head_objs.append(cp.tube(pts, f"linie_schnauzer_{'R' if sgn > 0 else 'L'}{li}", M["HAIR_LINE"], bevres=3))


# SPITZHUT: Krempe vorn hochgebogen (Augen und Brauen bleiben aus der Spielkamera frei), Kegel faellt nach hinten links um
HUT_R = (0.505, 0.490)
HUT_ACHSE = ((0.0, -0.005, 0.372), (0.0, -0.030, 0.600), (-0.015, -0.100, 0.820), (-0.090, -0.250, 0.985), (-0.235, -0.430, 0.985), (-0.330, -0.545, 0.835))
HUT_RAD = (1.0, 0.800, 0.570, 0.370, 0.205, 0.045)


def hut_schwung(u):
    """Hutrand steigt nach vorn und ueber beiden Brauen noch etwas mehr."""
    return 0.044 * math.cos(u) + 0.055 * max(0.0, math.cos(u)) * math.sin(u) ** 2


def hut_ring_z(u):
    return 0.372 + hut_schwung(u)


def krempe_pt(u, q, off=0.0):
    """u Winkel von vorn (+x rechts), q 0 am Kopf .. 1 Aussenkante."""
    r = q * 0.275 * (1.0 + 0.05 * math.cos(2 * u + 0.5))
    z = hut_ring_z(u) + q * (0.034 + 0.112 * math.cos(u)) + 0.050 * q * q + 0.012 * q * q * math.sin(2 * u + 0.6) + 0.030 * q * max(0.0, math.cos(u)) * math.sin(u) ** 2 + off
    return Vector(((HUT_R[0] + r) * math.sin(u), (HUT_R[1] + r) * math.cos(u), z))


_ha = kurve(HUT_ACHSE, 100)


def hut_pt(u, t, off=0.0):
    """Punkt des Kegels: t 0 Krempe .. 1 Spitze, zwei Knautschfalten."""
    f = max(0.0, min(1.0, t)) * 100; i = min(99, int(f)); w_ = WEHEN_H * (0.9 * t ** 2.5); c = _ha[i].lerp(_ha[i + 1], f - i) + w_
    T_ = (_ha[min(100, i + 2)] - _ha[max(0, i - 1)]).normalized().lerp(Vector((0, 0, 1)), max(0.0, 1 - t / 0.16)).normalized()
    k = t * 5; a = min(4, int(k)); r = HUT_RAD[a] + (HUT_RAD[a + 1] - HUT_RAD[a]) * (k - a)
    r *= 1.0 - 0.13 * math.exp(-((t - 0.40) / 0.034) ** 2) - 0.13 * math.exp(-((t - 0.62) / 0.030) ** 2)
    q1 = Vector((1, 0, 0)); q1 = (q1 - T_ * q1.dot(T_)).normalized(); q2 = T_.cross(q1)
    p_ = c + q1 * ((HUT_R[0] * r + off) * math.sin(u)) + q2 * ((HUT_R[1] * r + off) * math.cos(u))
    return p_ + Vector((0, 0, hut_schwung(u) * max(0.0, 1 - t / 0.20)))


hut = []
NHU = 96
hut.append(netz("hut_krempe", [[krempe_pt(2 * math.pi * k / NHU, i / 14 * 1.06 - 0.06) for k in range(NHU)] for i in range(15)], M["BLUE"], closed=True, dicke=0.034))
_r = cp.tube([(krempe_pt(2 * math.pi * k / 72, 1.0), 0.028) for k in range(72)], "hut_krempe_rand", M["GOLD"], bevres=8)
_r.data.splines[0].use_cyclic_u = True; _r.data.use_fill_caps = False; hut.append(_r)
hut.append(netz("hut_kegel", [[hut_pt(2 * math.pi * k / NHU, i / 70) for k in range(NHU)] for i in range(71)], M["BLUE"], closed=True))
hut.append(netz("hut_band", [[hut_pt(2 * math.pi * k / NHU, 0.012 + 0.108 * i / 4, 0.014) for k in range(NHU)] for i in range(5)], M["BLUE_D"], closed=True, dicke=0.018))
for nm_, t_ in (("unten", 0.014), ("oben", 0.122)):
    _r = cp.tube([(hut_pt(2 * math.pi * k / 60, t_, 0.020), 0.020) for k in range(60)], f"hut_reif_{nm_}", M["GOLD"], bevres=6)
    _r.data.splines[0].use_cyclic_u = True; _r.data.use_fill_caps = False; hut.append(_r)
hut.append(stern("hut_stern", lambda x, y: hut_pt(x / 0.38, 0.250 + y / 0.98, 0.018), 0.112, 0.104, M["GOLD"], 0.016))      # endet unter der Knautschfalte (t 0.40)
for nm_, u_ in (("R", 1.45), ("L", -1.45)):
    hut.append(stern(f"hut_stern_{nm_}", lambda x, y: hut_pt(u_ + x / 0.38, 0.245 + y / 0.98, 0.018), 0.086, 0.072, M["GOLD"], 0.014))
hut.append(mond("hut_mond", lambda x, y: hut_pt(math.pi - 0.50 + x / 0.38, 0.245 + y / 0.98, 0.018), 0.092, M["GOLD"], 0.016))
_sp = hut_pt(0.0, 1.0); hut.append(cp.sphere("hut_zipfel", _sp + Vector((-0.010, -0.014, -0.030)), 0.050, M["GOLD"]))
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
    drop(("lippe",))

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
for nm_, rr, z_, mt_ in (("kragen_steh", 0.066, 1.512, "BLUE_D"), ("kragen_goldrand", 0.020, 1.578, "GOLD")):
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
    """Gewandflaeche: u Winkel (pi/2 = vorn), t 0 Taille .. 1 Saum. Vorn etwas kuerzer: die Schuhspitzen schauen heraus."""
    w = math.cos(7 * u + 0.5 - WELLE); vorn = max(0.0, math.sin(u)) ** 5
    z = 0.84 + (0.125 - 0.016 * w + 0.110 * vorn - 0.84) * t
    r = cp._surf_r(EVR, EVF, EVB, u, 0.82) + 0.028 + 0.205 * t ** 1.10 + 0.024 * w * t * t + off
    return Vector((r * math.cos(u), r * math.sin(u), z)) + WEHEN_U * (t ** 1.4)


def build_rock():
    """Bodenlanges Gewand: Falten nur als Saumwelle (ART_STYLE 2.3), breiter Goldsaum, darunter dunkles Unterkleid."""
    NU, NR = 140, 36
    o = netz("rock", [[rock_pt(2 * math.pi * k / NU, i / (NR - 1)) for k in range(NU)] for i in range(NR)], M["BLUE"], closed=True, dicke=0.020)
    o.data.materials.append(M["GOLD"])
    for i_, p_ in enumerate(o.data.polygons):
        p_.material_index = 1 if i_ // NU in (NR - 2, NR - 3, NR - 6) else 0
    netz("rock_unterkleid", [[rock_pt(2 * math.pi * k / NU, t, -0.045) - Vector((0, 0, 0.055 * (t - 0.80) / 0.20)) for k in range(NU)] for t in (0.80, 0.86, 0.92, 0.96, 1.0)], M["BLUE_D"], closed=True, dicke=0.016)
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
             ((0.07, 0.146), (0.20, 0.146), (0.30, 0.150), (0.36, 0.152))],
            f"stiefel_schaft_{side}", M["LEATH"], bevres=12)
    _yaw = Matrix.Rotation(math.radians(-sx * TOE_OUT), 4, 'Z')
    _ax, _ay = leg_pt(side, 0.10).x, leg_pt(side, 0.10).y
    for nm, c_, rad, mat_ in (("stiefel_fuss", (0.0, 0.11, 0.088), (0.160, 0.262, 0.110), M["LEATH"]),
                              ("stiefel_sohle", (0.0, 0.115, 0.036), (0.170, 0.276, 0.040), M["LEATH_D"])):
        o_ = uv_sphere(f"{nm}_{side}", (0, 0, 0), rad, mat_, segs=40, rings=24)
        o_.matrix_world = Matrix.Translation((_ax, _ay, leg_lift(side, 0.0))) @ _yaw @ Matrix.Translation(c_)

# === HAENDE: rechts die Faeustlings-Faust W4 am Stab, links die offene Hand unter dem Buch =====
fo = cp.build_grip_fist(M, pfx="handR_")
cp.place(fo, Matrix.Translation(FIST_C["R"]) @ ROT["R"].to_4x4() @ Matrix.Scale(HAND_S, 4))
fo = cp.build_open_hand(M, pfx="handL_", with_wrist=False)
cp.place(fo, Matrix.Translation(FIST_C["L"]) @ ROT["L"].to_4x4() @ Matrix.Scale(HAND_S * 1.04, 4) @ Matrix.Translation((0, 0, -0.160)))
for _o in bpy.data.objects:                          # blaue Schaerpe: teilt die blaue Flaeche nicht (2.2)
    if _o.name.startswith("guertel") and _o.data.materials:
        _o.data.materials[0] = M["BLUE_D"]
    if _o.name.startswith("arm_") and _o.data.materials:
        _o.data.materials[0] = M["BLUE_D"]           # dunkles Unterkleid schaut aus dem Glockenaermel

# === GLOCKENAERMEL: weit, blau mit Goldsaum, dunkel gefuettert, haengen nach unten durch =====
def aermel_pt(side, q, a, off=0.0):
    """q 0 Oberarm .. 1 Saum vor dem Handgelenk, a Winkel um den Arm (0 = unten)."""
    T_ = arm_pt(side, 0.250 + 0.4175 * q)[1]; U_ = T_ * T_.dot(LOT) - LOT; h_ = min(1.0, U_.length / 0.60); U_.normalize(); Q_ = T_.cross(U_)
    k = q ** 1.35; r = 0.130 + 0.062 * k + off; k *= h_                                      # h_: am senkrechten Arm haengt nichts durch
    unten = 0.5 + 0.5 * math.cos(a)                  # unten laenger und weiter
    c = arm_pt(side, 0.250 + (0.375 + 0.085 * unten) * q)[0] + U_ * (0.075 * k)
    return c + U_ * (math.cos(a) * r * (1 + 0.28 * k * unten)) + Q_ * (math.sin(a) * r)


for side in ("R", "L"):
    o = netz(f"armschiene_{side}", [[aermel_pt(side, i / 26, 2 * math.pi * k / 56) for k in range(56)] for i in range(27)], M["BLUE"], closed=True, dicke=0.018)
    o.data.materials.append(M["GOLD"])
    for i_, p_ in enumerate(o.data.polygons):
        p_.material_index = 1 if i_ // 56 >= 24 else 0
    netz(f"armschiene_{side}_futter", [[aermel_pt(side, i / 12, 2 * math.pi * k / 40, -0.020) for k in range(40)] for i in range(6, 13)], M["BLUE_D"], closed=True)
    cp.tube([(arm_pt(side, t)[0], r) for t, r in ((0.700, 0.096), (0.730, 0.102), (0.765, 0.100))], f"armschiene_{side}_buendchen", M["GOLD"], bevres=10)

# === SCHULTERUMHANG (vorn kurz, hinten lang) + SCHULTERKAPPEN aus Stahl mit Goldrand ===========
def koller_pt(u, t, off=0.0):
    """u Winkel (pi/2 = vorn), t 0 Hals .. 1 Saum; hinten reicht der Umhang bis unter die Schulterblaetter."""
    s = math.sin(u); h_ = max(0.0, -s) ** 1.4; ze = 1.330 - 0.080 * max(0.0, s) ** 2 - 0.360 * h_
    ra = 1.0 / math.sqrt((math.cos(u) / 0.255) ** 2 + (s / 0.248) ** 2); re_ = cp._surf_r(EVR, EVF, EVB, u, ze) + 0.046 + 0.075 * h_ + 0.016 * h_ * math.cos(8 * u - WELLE)
    z = 1.525 + (ze - 1.525) * t ** (1.25 - 0.25 * h_)
    rk = cp._surf_r(EVR, EVF, EVB, u, max(0.9, min(1.50, z))) + 0.050                      # nie in den Ruecken hinein
    r = max(ra + (re_ - ra) * t ** (1.0 - 0.45 * h_) + 0.030 * math.sin(math.pi * t), rk if t > 0.25 else 0.0) + off
    return Vector((r * math.cos(u), r * math.sin(u) + 0.012 * (1 - t), z)) + WEHEN * (h_ * t ** 2)


netz("kragen_koller", [[koller_pt(2 * math.pi * k / 96, i / 20) for k in range(96)] for i in range(21)], M["BLUE"], closed=True, dicke=0.018)
_ks = cp.tube([(koller_pt(2 * math.pi * k / 96, 1.0, 0.004), 0.022) for k in range(96)], "kragen_koller_saum", M["GOLD"], bevres=6); _ks.data.splines[0].use_cyclic_u = True; _ks.data.use_fill_caps = False
stern("kragen_stern", lambda x, y: koller_pt(-math.pi / 2 - x / 0.42, 0.62 - y / 0.55, 0.018), 0.150, 0.118, M["GOLD"], 0.022)
PLATTE_MIT = 0.55                                    # so weit dreht die Kappe mit dem Oberarm mit
for side, sx in (("R", 1), ("L", -1)):
    ax_ = Vector((sx * 0.62, 0.0, 0.78)).normalized()
    if side in ELBOW:
        ax_ = Quaternion().slerp(Vector((sx * 0.556, 0.0, -0.831)).rotation_difference((ELBOW[side] - SH[side]).normalized()), PLATTE_MIT) @ ax_
    R_ = Vector((0, 0, 1)).rotation_difference(ax_).to_matrix().to_4x4()
    c_, r_, zc = (sx * 0.440, 0.0, 1.350), 0.215, 0.020
    o = uv_sphere(f"platte_{side}_0", (0, 0, 0), (r_, r_, r_ * 0.92), M["STEEL"], segs=56, rings=36)
    bisect_keep(o, (0, 0, zc), (0, 0, 1), keep_positive=True); o.data.transform(Matrix.Translation(c_) @ R_)
    m_ = o.modifiers.new("s", 'SOLIDIFY'); m_.thickness = 0.020; m_.offset = -1
    rr = r_ * math.sqrt(1 - (zc / (r_ * 0.92)) ** 2)
    t_ = cp.tube([(Matrix.Translation(c_) @ R_ @ Vector((rr * math.cos(2 * math.pi * k / 32), rr * math.sin(2 * math.pi * k / 32), zc)), 0.021)
                  for k in range(32)], f"platte_{side}_rand0", M["GOLD"], bevres=6)
    t_.data.splines[0].use_cyclic_u = True; t_.data.use_fill_caps = False

# === VORDERBAHN mit Mond und Stern, Goldsterne rund um das Gewand ===============================
def schuerze_pt(x, y, off=0.0):
    """x quer (m), y 0 Guertel .. 1 Unterkante auf der Gewandflaeche vorn."""
    t = 0.03 + 0.74 * y; r = rock_pt(math.pi / 2, t).y
    return rock_pt(math.pi / 2 - x / r, t, 0.026 + off)


def schuerze_b(y):
    return 0.118 + 0.052 * y


NX, NY = 24, 30
o = netz("rock_bahn", [[schuerze_pt((-1 + 2 * k / NX) * schuerze_b(i / NY), i / NY - 0.12 * abs(-1 + 2 * k / NX) * (i / NY) ** 6) for k in range(NX + 1)] for i in range(NY + 1)], M["BLUE_D"], dicke=0.018)
o.data.materials.append(M["GOLD"])
for i_, p_ in enumerate(o.data.polygons):
    p_.material_index = 1 if i_ // NX >= NY - 2 or i_ % NX in (0, 1, 2, NX - 3, NX - 2, NX - 1) else 0


mond("rock_mond", lambda x, y: schuerze_pt(x, 0.62 - y / 0.53, 0.016), 0.088, M["GOLD"], 0.016)
stern("rock_stern_vorn", lambda x, y: schuerze_pt(x, 0.27 - y / 0.53, 0.016), 0.098, 0.074, M["GOLD"], 0.016)
for j, (gr, t_) in enumerate(((44, 0.60), (136, 0.60), (4, 0.40), (176, 0.40), (-36, 0.62), (216, 0.62), (-90, 0.52))):
    _u0 = math.radians(gr); _rr = Vector((rock_pt(_u0, t_).x, rock_pt(_u0, t_).y)).length
    stern(f"rock_stern_{j}", lambda x, y: rock_pt(_u0 - x / _rr, t_ - y / 0.74, 0.016), 0.086, 0.066, M["GOLD"], 0.014)

# === GUERTEL: Tasche (hinten links), Schriftrolle (hinten rechts) ===============================
def an_huefte(u, z, off):
    r = cp._surf_r(EVR, EVF, EVB, u, 0.82) + off
    return Vector((r * math.cos(u), r * math.sin(u), z))


def kasten(name, c, ex, ey, ez, mass, material, rund=0.030):
    o = cp.obox_simple(name, (0, 0, 0), mass, material); m_ = o.modifiers.new("b", 'BEVEL'); m_.width = rund; m_.segments = 4
    o.matrix_world = Matrix.Translation(c) @ Matrix((ex, ey, ez)).transposed().to_4x4()
    for p_ in o.data.polygons:
        p_.use_smooth = True
    return o


_u = math.radians(222); _n = Vector((math.cos(_u), math.sin(_u), 0.0)); _q = Vector((-_n.y, _n.x, 0.0)); _z = Vector((0, 0, 1)); _c = an_huefte(_u, 0.735, 0.140)
kasten("guertel_tasche", _c, _q, _n, _z, (0.260, 0.130, 0.220), M["LEATH"])
kasten("guertel_tasche_klappe", _c + _n * 0.014 + _z * 0.054, _q, _n, _z, (0.285, 0.140, 0.130), M["LEATH_D"])
uv_sphere("guertel_tasche_knopf", _c + _n * 0.088 + _z * 0.002, (0.030, 0.030, 0.030), M["GOLD"], segs=20, rings=12)
_u = math.radians(-32); _n = Vector((math.cos(_u), math.sin(_u), 0.0)); _q = Vector((-_n.y, _n.x, 0.0)); _v = an_huefte(_u, 0.745, 0.110); _a = (_q * 0.80 + _z * 0.60).normalized()     # Schriftrolle schraeg an der rechten Huefte
cp.rod(_v - _a * 0.185, _v + _a * 0.185, 0.062, M["SEITE"], "guertel_rolle", verts=28)
for q in (-0.200, 0.200):
    cp.rod(_v + _a * (q - 0.022), _v + _a * (q + 0.022), 0.074, M["GOLD"], "guertel_rolle_kappe", verts=28)
cp.rod(_v - _a * 0.034, _v + _a * 0.034, 0.069, M["BLUE_D"], "guertel_rolle_band", verts=28)

def blatt(name, fuss, laengs, quer, normale, laenge, breite, material, dicke=0.020, n=14):
    """Spitzes Blatt: vom Fuss in Richtung laengs, leicht gewoelbt."""
    L_, Q_, N_ = Vector(laengs).normalized(), Vector(quer).normalized(), Vector(normale).normalized(); rows = []
    for i in range(n + 1):
        t = i / n; b = breite * math.sin(math.pi * (0.03 + 0.97 * t ** 0.80)) ** 0.85
        rows.append([Vector(fuss) + L_ * (laenge * t) + Q_ * (b * q) + N_ * (0.16 * laenge * math.sin(math.pi * t) - 0.35 * b * q * q) for q in (-1, -0.5, 0, 0.5, 1)])
    return netz(name, rows, material, dicke=dicke)


# === STERNENSTAB (rechte Faust): Achse s ab Faustmitte ===========================================
S_FUSS, S_HALS, S_RING, RING_R, SCHAFT_R = -0.795, 1.240, 1.600, 0.250, 0.042
SF = FIST_C["R"]


def sp(s, w=0.0, n=0.0):
    """Punkt am Stab: s laengs, w quer in der Ringebene, n senkrecht dazu."""
    return SF + D_SW * (s - GRIFF) + W_SW * w + N_SW * n


cp.tube([(sp(S_FUSS + 0.05), SCHAFT_R), (sp(0.0), SCHAFT_R), (sp(S_HALS), SCHAFT_R)], "stab_schaft", M["LEATH"], bevres=10)
cp.sphere("stab_fuss_rund", sp(S_FUSS + 0.044), 0.052, M["GOLD"])          # runde Kappe: ein offener Rohrrand franst im Umriss aus
cp.tube([(sp(S_FUSS + 0.052), 0.053), (sp(S_FUSS + 0.085), 0.053), (sp(S_FUSS + 0.12), 0.050)], "stab_fuss", M["GOLD"], bevres=10)
cp.tube([(sp(0.250), SCHAFT_R + 0.010), (sp(0.40), SCHAFT_R + 0.014), (sp(0.60), SCHAFT_R + 0.010)], "stab_wicklung", M["BLUE"], bevres=10)
for s_ in (0.250, 0.600):
    cp.rod(sp(s_ - 0.020), sp(s_ + 0.020), SCHAFT_R + 0.022, M["GOLD"], "stab_zwinge", verts=24)
cp.tube([(sp(S_HALS - 0.090), 0.046), (sp(S_HALS - 0.030), 0.078), (sp(S_HALS + 0.020), 0.070), (sp(S_RING - RING_R + 0.010), 0.056)], "stab_hals", M["GOLD"], bevres=10)
def sichel(a):
    """Halbmond, oben offen: a -1 linkes Horn .. 0 unten .. 1 rechtes Horn -> (Punkt, Radius)."""
    w = math.radians(180 - 146 * a); r_ = RING_R * (1 + 0.10 * a * a)
    return sp(S_RING + r_ * math.cos(w), r_ * math.sin(w)), 0.066 * (1 - abs(a) ** 1.7) + 0.007


cp.tube([sichel(-1 + 2 * k / 48) for k in range(49)], "stab_mond", M["GOLD"], bevres=10)
for sg in (1, -1):                                   # zwei Goldblaetter am Fuss des Mondes
    L_ = (D_SW * 0.30 + W_SW * sg).normalized()
    blatt(f"stab_blatt_{sg}", sp(S_HALS + 0.030, sg * 0.040), L_, L_.cross(N_SW), N_SW, 0.170, 0.048, M["GOLD"], dicke=0.030)


def sternkristall(name, c, hoch, quer, dick, L=None, W=None, N=None):
    """Vierzackiger Sternkristall: jede Zacke hat eine helle und eine dunkle Facette."""
    L, W, N = L or D_SW, W or W_SW, N or N_SW; bm = bmesh.new(); P = []
    for k in range(8):
        a = math.pi * k / 4; r_ = (hoch if k % 4 == 0 else quer) if k % 2 == 0 else 0.36 * quer
        P.append(bm.verts.new(c + L * (r_ * math.cos(a)) + W * (r_ * math.sin(a))))
    F = []
    for v_, sg in ((bm.verts.new(c + N * dick), 1), (bm.verts.new(c - N * dick), -1)):
        for k in range(8):
            F.append((k, bm.faces.new((P[k], P[(k + 1) % 8], v_) if sg > 0 else (P[(k + 1) % 8], P[k], v_))))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for k, f in F:
        f.material_index = (1, 2, 1, 2, 0, 1, 0, 1)[k] if k in (0, 1, 2, 3) else (0, 1, 0, 2)[k - 4]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for k in ("KR_A", "KR_B", "KR_C"):
        me.materials.append(M[k])
    return o


sternkristall("stab_kristall", sp(S_RING + 0.095), 0.245, 0.146, 0.075)


_FALL = Vector((0, 0, 1)).rotation_difference(LOT).to_matrix()


def stab_band(name, w0, laenge, phase):
    """Blaues Band am Stabhals: haengt herab und weht leicht nach aussen."""
    a0 = sp(S_HALS - 0.020, w0, 0.0); rows = []
    for i in range(29):
        t = i / 28; c = a0 + _FALL @ Vector((0.13 * t + 0.030 * math.sin(6.0 * t + phase - WELLE) * t, -0.10 * t, -laenge * t)) + WEHEN_B * t; b = 0.030 + 0.030 * t
        rows.append([c + W_SW * (b * q) + Vector((0, 0, 0.055 * (1 - abs(q)) * (1 if i == 28 else 0))) for q in (-1, -0.5, 0, 0.5, 1)])
    o = netz(name, rows, M["BLUE"], dicke=0.016); o.data.materials.append(M["GOLD"])
    for i_, p_ in enumerate(o.data.polygons):
        p_.material_index = 1 if 24 <= i_ // 4 <= 25 else 0


stab_band("stab_band_0", 0.055, 0.460, 0.0)

# === ZAUBERBUCH: schwebt aufgeschlagen ueber der linken Hand, Seiten nach oben, Ruecken entlang N_SH ====
BU_N = G_SH; BU_L = Quaternion(BU_N, math.radians(BUCH_DREH)) @ N_SH; BU_W = BU_L.cross(BU_N).normalized()
BU_C = FIST_C["L"] + G_SH * (0.315 + BUCH_HOCH) + N_SH * 0.200
BU_H, BU_B = 0.235, 0.320                            # halbe Hoehe, Breite je Seite


def buch_pt(q, l, off=0.0):
    """q -1 linke Kante .. 0 Ruecken .. 1 rechte Kante, l -1 unten .. 1 oben; die Seiten woelben sich zum Ruecken hin."""
    a = abs(q); h = 0.105 * a ** 0.8 + 0.050 * math.sin(math.pi * min(1.0, a) ** 0.62)
    return BU_C + BU_W * (BU_B * q * (1 - 0.05 * a)) + BU_L * (BU_H * l) + BU_N * (h + off)


def buch_fl(name, q0, q1, l0, l1, off, dicke, material, n=20):
    return netz(name, [[buch_pt(q0 + (q1 - q0) * k / n, l0 + (l1 - l0) * i / 8, off) for k in range(n + 1)] for i in range(9)], material, dicke=dicke)


for sg, nm_ in ((1, "r"), (-1, "l")):
    buch_fl(f"buch_seiten_{nm_}", sg * 0.02, sg * 0.96, -0.94, 0.94, 0.0, 0.052, M["SEITE"])
    buch_fl(f"buch_deckel_{nm_}", sg * 0.00, sg * 1.06, -1.05, 1.05, -0.044, 0.030, M["BLUE"])
    cp.tube([(buch_pt(sg * q, l, -0.044), 0.019) for q, l in [(0.0, 1.05), (0.35, 1.05), (0.70, 1.05), (1.06, 1.05), (1.06, 0.5), (1.06, 0.0), (1.06, -0.5), (1.06, -1.05), (0.70, -1.05), (0.35, -1.05), (0.0, -1.05)]],
            f"buch_goldrand_{nm_}", M["GOLD"], bevres=5)
cp.tube([(buch_pt(0.0, l, -0.050), 0.036) for l in (-1.06, -0.5, 0.0, 0.5, 1.06)], "buch_ruecken", M["GOLD"], bevres=8)
stern("linie_rune_stern", lambda x, y: buch_pt(-0.52 + x / BU_B, y / BU_H, 0.031), 0.150, 0.110, M["RUNE"], 0.006)
for j, (l_, a, b) in enumerate(((0.62, 0.22, 0.82), (0.30, 0.22, 0.74), (-0.02, 0.22, 0.82), (-0.34, 0.22, 0.62), (-0.66, 0.22, 0.78))):
    cp.tube([(buch_pt(a + (b - a) * k / 6, l_, 0.030), 0.0115) for k in range(7)], f"linie_rune_{j}", M["RUNE"], bevres=4)
cp.tube([(buch_pt(0.0, l, 0.012) + BU_N * (-0.10 * max(0.0, -l - 0.95) ** 0.5), r_) for l, r_ in ((0.6, 0.012), (-0.2, 0.014), (-0.9, 0.014), (-1.15, 0.014))] + [(buch_pt(0.0, -1.21, -0.045), 0.016), (buch_pt(0.0, -1.22, -0.085), 0.018)], "buch_lesezeichen", M["BLUE"], bevres=5)
# drei Sternfunken steigen aus den Seiten auf
for j, (w_, l_, h_, g_) in enumerate(((0.02, 0.10, 0.400, 0.110), (-0.185, -0.05, 0.300, 0.066), (0.190, 0.06, 0.285, 0.058))):
    _n = Vector((-0.38, 0.92, 0.10)).normalized(); _l = (LOT - _n * LOT.dot(_n)).normalized()
    sternkristall(f"buch_funke_{j}", BU_C + BU_W * w_ + BU_L * (BU_H * l_) + LOT * h_, g_, g_ * 0.72, g_ * 0.36, _l, _n.cross(_l), _n)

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
       "guertel", "schnalle", "aermel", "stiefel", "armschiene", "stab", "buch", "platte", "bueschel", "bart", "ohr")
allp = obj_pts(FIG)                   # inkl. Stab und Buch (Bild-Rahmung)
_bodyp = obj_pts(tuple(p for p in FIG if p not in ("stab", "buch", "bueschel", "bart")))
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

# --- STAB: laenger als die Figur, steht auf dem Boden, beruehrt nur die Faust
st_pts = obj_pts(("stab_",)); _s = [(p - SF).dot(D_SW) for p in st_pts]; st_len = max(_s) - min(_s); st_z = min(p.z for p in obj_pts(("stab_fuss",)))
KOERPER = ("arm_", "armschiene", "aermel", "schulter", "rumpf", "tunika", "rock", "guertel", "schnalle", "kopf", "hut", "haar", "bein", "stiefel", "platte", "bueschel", "bart", "kragen", "ohr")
c_st = clearance(("stab_",), tuple(k for k in KOERPER if k != "arm_") + ("handL_", "buch"))
c_kopf = clearance(("stab_mond", "stab_blatt", "stab_kristall", "stab_hals", "stab_band"), ("handR_",))
c_kr = clearance(("stab_kristall",), ("stab_mond", "stab_blatt", "stab_hals"))
print(f"STAB: Laenge {st_len:.3f} = {100 * st_len / T:.0f}% von T (>= 60%) | Fuss z {st_z:+.3f} (0..0.03) | STAB-FREI {c_st:+.3f} (>= +0.01) | Kopf/Band -> Faust {c_kopf:+.3f} (>= 0) | Kristall -> Mond {c_kr:+.3f} (>= +0.02)")
must(st_len >= 0.60 * T, "Stab zu kurz"); must(0.0 <= st_z <= 0.03, "Stab steht nicht auf dem Boden"); must(c_st >= 0.01, "Stab beruehrt den Koerper"); must(c_kopf >= 0.0, "Stabkopf in der Faust"); must(c_kr >= 0.02, "Kristall beruehrt den Mond")
# --- BUCH: schwebt frei zwischen Hand, Gewand und Hut
c_bu = clearance(("buch_",), tuple(k for k in KOERPER if k != "arm_")); c_hand = clearance(("buch_deckel", "buch_ruecken", "buch_lesezeichen"), ("handL_",))
print(f"BUCH-FREI: {c_bu:+.3f} (>= +0.01) | Buch -> Hand {c_hand:+.3f} (>= +0.01)")
must(c_bu >= 0.01, "Buch beruehrt den Koerper"); must(c_hand >= 0.01, "Buch steckt in der Hand")
c_ba = clearance(("bart_lang",), ("platte", "kragen", "tunika", "rumpf", "guertel", "rock", "armschiene", "aermel"))
print(f"BART-FREI: {c_ba:+.3f} (>= +0.003)"); must(c_ba >= 0.003, "Bart steckt in der Kleidung")
if min(c_st, c_bu, c_ba) < 0.01:
    for _a in ("stab_schaft", "stab_mond", "stab_blatt", "stab_band", "stab_kristall", "buch_", "bart_lang"):
        for _b in KOERPER:
            if _b != "arm_" and (_a != "bart_lang" or _b not in ("kopf", "haar", "bueschel", "ohr", "bart")) and _a[:4] != _b[:4] and (_c := clearance((_a,), (_b,))) < 0.01:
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
GEAR = bvh_of(("stab_", "buch_", "hand", "arm_", "armschiene", "platte"))
for az in (0, 315, 45):
    c = cam_dir(az)
    _g = [blocked(q_, GEAR, c) for q_ in (brauen, augen, mund)]
    print(f"GESICHT-FREI az{az}: von Ausruestung verdeckt: Brauen {_g[0]}, Augen {_g[1]}, Mund {_g[2]} (alle 0)")
    must(all(q_[0] == 0 for q_ in _g), f"Ausruestung verdeckt das Gesicht (az{az})")
    bb, bv = blocked(brauen, OCC_HAT, c, dz=+MARGIN)
    if bb:
        for _t in ("hut_krempe", "hut_kegel", "hut_band", "hut_reif"):
            _n = blocked(brauen, bvh_of((_t,)), c, dz=+MARGIN)[0]; print(f"  {_t} verdeckt {_n}, z.B. {BLOCKED_AT[:1]}")
    ab, av = blocked(augen, OCC_HAT, c)
    mb, mv = blocked(mund, OCC_HAT, c)
    print(f"AUGEN-FREI az{az}: Brauen (+{MARGIN}) vom Hut verdeckt {bb}/{bv} | "
          f"Augen verdeckt {ab}/{av} (alle 0)")
    # IRIS-SICHTBAR: Brauen duerfen die Augen anschneiden, aber nicht schliessen
    ib, iv = blocked(iris, OCC_BROWS, c)
    print(f"IRIS-SICHTBAR az{az}: von den Brauen verdeckt {ib}/{iv} = {100*ib/max(iv,1):.0f}% (<= 40%)")
    assert iv > 0 and ib / iv <= 0.40, f"Brauen verdecken die Iris zu stark (az{az})"
    assert bv > 0 and av > 0 and mv > 0, f"Gesicht aus az{az} nicht sichtbar?"
    must(bb == 0 and ab == 0, f"Hut verdeckt Brauen/Augen (az{az})")
    must(mb == 0, f"Hut verdeckt den Mund (az{az})")
    if ANIME:
        OCC_BANGS = bvh_of(("bueschel_",))
        pb, pv = blocked(brauen, OCC_BANGS, c)
        pa, pav = blocked(augen, OCC_BANGS, c)
        print(f"PONY-FREI az{az}: Brauen vom Haar verdeckt {pb}/{pv} = {100*pb/max(pv,1):.0f}% "
              f"(<= 20%) | Augen {pa}/{pav} (0)")
        assert pa == 0 and pb / max(pv, 1) <= 0.20, f"Pony verdeckt Augen/Brauen (az{az})"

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
        "skin":  dict(tint=(0.70, 0.52, 0.60), hi=0.34, hi_thr=0.55, rim=0.26, thr=0.10),
        "nose":  dict(tint=(0.70, 0.52, 0.60), hi=0.0, rim=0.20, thr=0.10),
        "lippe": dict(tint=(0.72, 0.55, 0.62), hi=0.55, hi_thr=0.50, rim=0.0, thr=0.10),
        # Haar/Bart: niedrigere Licht-Schwelle -> Bart-Vorderseite liegt im Licht,
        # Schatten nur unter Kinn/Krempe (sonst war der ganze Bart ein dunkler Block)
        "hair":  dict(tint=(0.60, 0.62, 0.80), hi=0.0, rim=0.0, band=True, thr=0.10),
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
        "seite": dict(tint=(0.72, 0.62, 0.62), hi=0.0, rim=0.0, thr=0.10),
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
        e[0].position, e[0].color = 0.0, (0.560, 0.235, 0.070, 1)
        e[1].position, e[1].color = 0.38, (0.210, 0.075, 0.026, 1)
        e3 = e.new(0.78); e3.color = (0.030, 0.010, 0.008, 1)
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
                "hut_stern": 0.007, "hut_reif": 0.008, "rock_stern": 0.005, "rock_mond": 0.005, "kragen_stern": 0.007, "kragen_goldrand": 0.008, "kragen_koller_saum": 0.009, "guertel_rolle": 0.010, "stab_kristall": 0.010, "stab_blatt": 0.009, "buch_funke": 0.008, "buch_lesezeichen": 0.007, "buch": 0.011, "handL_": 0.010, "mund_hoehle": 0.005}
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
                               "glanz", "ohr", "bart", "bueschel", "linie_", "mund_", "buch_funke", "rock_stern", "rock_mond", "hut_stern", "hut_zipfel", "kragen_stern")):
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
elif stage == "rund":      # die vier Spielrichtungen, z. B. zum Messen der Farbflaechen
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.cycles.samples = 96
    cam_data.ortho_scale = T * 1.30
    for az_deg in (45, 135, 225, 315):
        shoot(Vector((0, 0, T * 0.47)), 60, az_deg, os.path.join(OUT, f"rund_{az_deg}.png"))
elif stage == "gesicht":
    # Schnell-Iteration am Gesicht: Front (wie sheet_FACE) + 3/4 aus der Spielkamera
    cam_data.ortho_scale = 1.62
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
else:
    target = Vector((0, 0, T * 0.485))
    cam_data.ortho_scale = T * 1.24
    for vname, el_deg, az_deg in (("front", 88, 0), ("side", 90, 90), ("spiel", 60, 315)):
        shoot(target, el_deg, az_deg, os.path.join(OUT, f"figur_{vname}.png"))
print("DONE")
