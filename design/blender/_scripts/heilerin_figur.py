# -*- coding: utf-8 -*-
"""HEILERIN (Menschen-Koenigreich, Einheit `healer`) - Referenz-Figur (Anime-Look, ART_STYLE).

Gleicher Koerper, Kopf, Fausthaltung, Cel-Shader, Konturen und Pruefungen wie die
abgenommene Schildtraegerin (schildtraegerin_figur.py). Eigen (ART_STYLE 2.9):
  * ostasiatische FRAU mit heller warmer Haut, dunkelbraunen Mandelaugen und sanftem Laecheln
  * HAAR schwarz, glatt gekaemmt mit gezeichneten Straehnen, gerader Pony, lange Seitenstraehnen,
    dicker geflochtener ZOPF ueber der linken Schulter (Signatur), goldener BLAETTERKRANZ
  * GEWAND bodenlang koenigsblau mit Goldsaum, weite Glockenaermel, weisser Koller und Schulterkappen,
    weisse Schuerze mit goldenem Heilkraut-Zweig
  * HEILSTAB rechts: laenger als sie selbst, Goldring mit schwebendem Kristall; HEILTRANK links;
    am Guertel Tasche mit Verbandsrolle und zwei Phiolen

Aufruf:
  blender -b --factory-startup --python heilerin_figur.py -- <outdir> [stage] [soft]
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
ANIME = True                               # die Heilerin gibt es nur im Anime-Look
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
cp.COL_HAIR = (0.020, 0.018, 0.034)          # schwarz mit violettblauem Stich
cp.COL_SKIN = (0.860, 0.590, 0.420)          # helle warme Haut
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
M["LIP"] = cp.mat("lippe", (0.640, 0.170, 0.150), rough=0.9)
M["LIP_L"] = cp.mat("line_lippe", (0.200, 0.030, 0.030), rough=0.9)
M["WEISS"] = cp.mat("weiss", (0.800, 0.810, 0.850), rough=0.9)               # weisser Stoff
M["TRANK"] = cp.mat("trank", (0.700, 0.030, 0.075), rough=0.4)                # roter Heiltrank
M["GLAS"] = cp.mat("glas", (0.560, 0.740, 0.860), rough=0.4)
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
# Rechts steht der Stab neben ihr auf dem Boden, links haelt sie die Flasche am Hals.
FIST_C = {"R": Vector((0.860, 0.140, 0.820)), "L": Vector((-0.890, 0.330, 0.880))}
SW_TILT_OUT, SW_TILT_FWD = 5.0, 1.0         # Stab fast senkrecht, leicht nach aussen
D_SW = Vector((math.sin(math.radians(SW_TILT_OUT)), math.sin(math.radians(SW_TILT_FWD)),
               math.cos(math.radians(SW_TILT_OUT)))).normalized()
# Ringebene des Stabkopfs: Blickrichtung zwischen Front und Spielkamera az315 -> in beiden Ansichten offen
_n0 = Vector((-0.38, 0.92, 0.0)); N_SW = (_n0 - D_SW * _n0.dot(D_SW)).normalized()
W_SW = N_SW.cross(D_SW).normalized()
N_SH = Vector((-0.90, 0.43, 0.0)).normalized()                  # Handruecken links zeigt nach aussen
G_SH = Vector((-0.24, 0.28, 0.93)).normalized()                                  # Flaschenachse (Korken oben)
ROT = {
    "R": cp.orient_matrix(-D_SW, Vector((-0.5, -0.866, 0.0)), mirror=True),
    "L": cp.orient_matrix(-G_SH, -N_SH),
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
WEHEN, WEHEN_U, WELLE = Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0)), 0.0      # Schleier, Gewandsaum
WEHEN_Z, WEHEN_B = Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))                 # Zopf, Baender am Stab
GRIFF = 0.0                       # Griffstelle am Stab (+ = naeher am Ring)
LOT = Vector((0.0, 0.0, 1.0))     # senkrecht nach oben: Trank, Aermel und Baender richten sich danach
ZOPF_M = Matrix.Identity(4)       # Lage der Brust vom Kopf aus: Zopf und Schleiersaum bleiben auf dem Koerper liegen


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
# === GESICHT: schmales Kinn, sanftes Laecheln, Schoenheitsfleck ============================
M["NOSE"] = cp.mat("nose", (0.790, 0.470, 0.330), rough=0.95)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)


drop(("sklera", "iris", "glanz", "Braue_", "nase", "MundDecal", "ohr"))
LIP_Z = -0.236


def mund_z(x):
    return -0.216 + 4.2 * x * x


head_objs.append(cp.sphere("lippe", (0, cp.yface(0, LIP_Z) + 0.004, LIP_Z), 0.050, M["LIP"], scale=(1.0, 0.34, 0.30)))
_ol = []                                             # Oberlippe: zwei flache Boegen ueber der Mundlinie
for k in range(17):
    t_ = -1 + 2 * k / 16; x_ = 0.060 * t_; z_ = mund_z(x_) + 0.008 * (1 - t_ * t_) + 0.0025 * math.cos(3 * math.pi * t_)
    _ol.append((Vector((x_, cp.yface(x_, z_) + 0.004, z_)), 0.0105 * max(0.12, 1 - abs(t_) ** 2.2)))
head_objs.append(cp.tube(_ol, "lippe_oben", M["LIP"], bevres=6))
_mp = [-0.104 + 0.208 * k / 14 for k in range(15)]   # Laecheln: gezeichneter Mundstrich
head_objs.append(cp.tube([(Vector((x_, cp.yface(x_, mund_z(x_)) + 0.012 - 0.9 * x_ * x_, mund_z(x_))), 0.0085 * max(0.25, math.sin(math.pi * (k + 0.6) / 15.2)) ** 0.6) for k, x_ in enumerate(_mp)],
                         "linie_mund", M["LIP_L"], bevres=4))
head_objs.append(cp.sphere("linie_fleck", (-0.262, cp.yface(-0.262, -0.142) + 0.002, -0.142), 0.013, M["LIP_L"], scale=(1.0, 0.5, 1.0)))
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
    ARX, ARY, ARZ = 0.128, 0.058, 0.118
    LID_SLOPE, LID_H = -0.03, 0.96          # Lidkante: Steigung nach aussen, Hoehe (x ARZ)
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
            z = AEZ + lid_z0 + LID_SLOPE * dx - 0.020 * (dx / ARX) ** 2
            q = 1.0 - (dx / ARX) ** 2 - ((z - AEZ) / ARZ) ** 2
            if q < 0.0:
                z = AEZ + ARZ * math.sqrt(max(0.0, 1.0 - (dx / ARX) ** 2)) * 0.98
            r = 0.008 + 0.012 * math.sin(math.pi * (0.10 + 0.80 * t)) ** 0.6
            lash.append((Vector((x, eye_y(x, z) + 0.006, z + 0.004)), r))
        head_objs.append(cp.tube(lash, f"wimper_{sd}", M["LASH"], bevres=6))
        for lx, lz, lr in ((0.060, 0.038, 0.0135),):       # geschwungener Wimpernbogen am Aussenwinkel
            p0_ = lash[-2][0]; p1_ = Vector((p0_.x + sgn * lx, 0, p0_.z + lz)); p1_.y = cp.yface(p1_.x, p1_.z) + 0.004
            head_objs.append(cp.tube([(p0_, lr), (p0_.lerp(p1_, 0.55) + Vector((0, 0.006, -0.004)), lr * 0.75), (p1_, 0.002)], f"wimper_{sd}_spitze", M["LASH"], bevres=5))
        # Brauen: schmaler sanfter Bogen, innen leicht angehoben = freundlich
        bpts = []
        for i in range(13):
            xn = -1 + 2 * i / 12
            x = sgn * (0.170 + 0.130 * xn)
            z = 0.226 - 0.034 * xn - 0.026 * xn ** 2
            r = 0.0150 * (1.0 - 0.80 * (xn + 1) / 2) + 0.004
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

    M["HAIR_LINE"] = cp.mat("line_hair", (0.060, 0.062, 0.135), rough=0.9)     # auf schwarzem Haar sind die Straehnenlinien heller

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
        v.co.x *= 1.0 - 0.110 * min(1.0, -v.co.z / (HR * HSZ)) ** 1.3

# --- HAAR + BLAETTERKRANZ (kopf-lokal) -----------------------------------------------------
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


def kranz_z(u):
    """Hoehe des Blaetterkranzes: ueber dem Pony, hinten tiefer."""
    return 0.330 + 0.110 * math.cos(u)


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
    """Weltpunkt in Kopf-Koordinaten (Zopf liegt auf Schulter und Brust)."""
    return (Vector(p) - Vector((0, 0, HEAD_CZ))) / HEAD_S


LN2, LN3 = ((-0.30, 0.10, 0.92), (0.28, 0.18, 0.94)), ((-0.46, 0.08, 0.88), (0.00, 0.04, 0.95), (0.46, 0.12, 0.90))
U_ZOPF = 4.02                                        # Winkel am Kopf, an dem der Zopf beginnt (hinten links)
# Hinterkopf: glatt zur linken Seite gekaemmt, zwei Lagen (darueber liegt der Schleier)
for j in range(12):                                  # Mittellage
    u0 = 1.50 + 3.40 * j / 11
    bueschel(f"bueschel_seite_{j}", u0, 0.360, u0 + (U_ZOPF - u0) * 0.74, -0.285 + 0.03 * (j % 2), 0.150, off0=0.030, off1=0.052, th0=0.046, hl_t=0.42, ol_t=0.04, lines=((0.05, 0.10, 0.94),), teeth=3)
for j in range(14):                                  # Deckhaar vom Scheitel
    u0 = 1.20 + 3.90 * j / 13
    bueschel(f"bueschel_deck_{j}", u0, 0.520, u0 + (U_ZOPF - u0) * 0.50, -0.060 + 0.04 * (j % 2), 0.165, off0=0.040 + 0.014 * (j % 2), off1=0.066, th0=0.048, hl_t=0.46, ol_t=0.03, lines=((-0.05, 0.12, 0.92),), teeth=3)
for j in range(9):                                   # Scheitelhaar: vom Pony ueber den Oberkopf nach hinten gekaemmt
    q = -1 + 2 * j / 8; h_ = 0.030 + 0.012 * (j % 2)
    C = kurve([auf_kopf(Vector((0.30 * q, 0.330 - 0.06 * q * q, 0.420)), h_), auf_kopf(Vector((0.34 * q, 0.110, 0.520)), h_ + 0.026), auf_kopf(Vector((0.36 * q - 0.02, -0.170, 0.500)), h_ + 0.030), auf_kopf(Vector((0.36 * q - 0.06, -0.400, 0.300 - 0.03 * (j % 2))), h_ + 0.022)], 48)
    strang(f"bueschel_scheitel_{j}", [(c, ell_normal(c, Vector(), RH)) for c in C], 0.092, 0.050, curl=0.35, hl_t=0.24, ol_t=0.03, lines=((0.05, 0.08, 0.94),), teeth=3)
# Pony: gerade geschnitten, endet knapp ueber den Brauen
for j, (u0, ze) in enumerate(((-0.74, 0.150), (-0.52, 0.232), (-0.31, 0.258), (-0.10, 0.262), (0.11, 0.260), (0.32, 0.256), (0.53, 0.230), (0.75, 0.148))):
    bueschel(f"bueschel_pony_{j}", u0 * 0.80, 0.520, u0 * 1.03, ze, 0.098, off0=0.036, off1=0.052, th0=0.040, hl_t=0.50, ol_t=0.10, lines=((-0.28, 0.22, 0.92), (0.24, 0.30, 0.94)), teeth=2)
for sg in (1, -1):                                   # lange Seitenstraehnen rahmen das Gesicht
    bueschel(f"bueschel_schlaefe_{sg}", sg * 0.86, 0.480, sg * 1.06, 0.040, 0.105, off0=0.030, off1=0.052, th0=0.040, hl_t=0.46, ol_t=0.12, lines=LN2)
    a_, b_ = surf_pt(sg * 1.10, 0.340), surf_pt(sg * 1.16, 0.0)
    strang(f"bueschel_kotelett_{sg}", [(p, Vector((sg * 0.86, 0.50, 0.0))) for p in kurve([a_ * 1.03, b_ * 1.07, (b_.x * 1.07, b_.y + 0.020, -0.230 if sg > 0 else -0.100), (b_.x * 1.00, b_.y + 0.030, -0.440 if sg > 0 else -0.200)], 48)],
           0.092, 0.050, curl=0.30, hl_t=0.44, ol_t=0.10, lines=LN2, teeth=3)
# ZOPF: vom Nacken links ueber die Schulter nach vorn auf die Brust
ZP = [lokal(*Vector(p).lerp(ZOPF_M @ Vector(p), w)) for p, w in (((-0.330, -0.215, 1.820), 0.0), ((-0.545, 0.000, 1.830), 0.35), ((-0.500, 0.660, 1.660), 1.0), ((-0.330, 0.560, 0.940), 1.0))]
ZP = [q + WEHEN_Z * (k / 3) ** 1.5 for k, q in enumerate(ZP)]
flechte("zopf", ZP, 7, 0.136, 0.098, 0.10, 0.76, 0.52, quer=(0.7, 0.7, 0.0), aussen=(-0.45, 0.80, 0.30), hl=0.46)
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


zopfring("zopf_ring", ZP, 0.800, 0.106, 0.044, M["GOLD"])
zopfring("zopf_ring_oben", ZP, 0.385, 0.176, 0.034, M["GOLD"])      # trennt Zopf und Kopfhaar: sonst ist Haar groesser als Blau
quaste("zopf", ZP, 0.830, 0.100)


def blatt(name, fuss, laengs, quer, normale, laenge, breite, material, dicke=0.020, n=14):
    """Spitzes Blatt: vom Fuss in Richtung laengs, leicht gewoelbt."""
    L_, Q_, N_ = Vector(laengs).normalized(), Vector(quer).normalized(), Vector(normale).normalized(); rows = []
    for i in range(n + 1):
        t = i / n; b = breite * math.sin(math.pi * (0.03 + 0.97 * t ** 0.80)) ** 0.85
        rows.append([Vector(fuss) + L_ * (laenge * t) + Q_ * (b * q) + N_ * (0.16 * laenge * math.sin(math.pi * t) - 0.35 * b * q * q) for q in (-1, -0.5, 0, 0.5, 1)])
    return netz(name, rows, material, dicke=dicke)


# SCHLEIER: blaues Tuch vom Kranz ueber den Hinterkopf auf den Ruecken, Goldsaum. Nicht weglassen: ohne ihn ist
# schraeg und von der Seite das schwarze Haar die groesste Flaeche statt Blau (2.2).
SL_R, SL_L, SL_K = 1.40, 2 * math.pi - 1.46, 0.0    # vordere Kanten rechts/links, ab SL_K faellt das Tuch frei


_KL = Matrix.Translation((0, 0, HEAD_CZ)) @ Matrix.Scale(HEAD_S, 4); _KB = _KL.inverted() @ ZOPF_M @ _KL


def schleier_pt(q, t, off=0.0):
    """q 0 rechte .. 1 linke Vorderkante, t 0 Kranz .. 1 Saum (Saum an den Schultern kurz, hinten lang)."""
    u = SL_R + (SL_L - SL_R) * q; hinten = max(0.0, -math.cos(u)) ** 0.8; z0 = kranz_z(u) - 0.004; z = z0 + (-0.36 - 0.66 * hinten - z0) * t
    f = min(1.0, max(0.0, (SL_K - z) / 0.60)); o_ = 0.088 + 0.020 * math.cos(9 * u + 0.6 - WELLE) * max(0.0, t - 0.55) / 0.45 + off
    p_ = tuch_pt(u, max(z, SL_K), o_)
    p_ = Vector((p_.x * (1 + 0.05 * f), p_.y * (1 + 0.05 * f), min(z, p_.z) if z < SL_K else p_.z))
    return p_.lerp(_KB @ p_, 0.80 * t ** 1.5) + WEHEN * (t ** 2)


hut = []
NSU, NSV = 72, 40
_sl = netz("hut_schleier", [[schleier_pt(k / NSU, i / NSV) for k in range(NSU + 1)] for i in range(NSV + 1)], M["BLUE"], dicke=0.020)
_sl.data.materials.append(M["GOLD"])
for i_, p_ in enumerate(_sl.data.polygons):
    p_.material_index = 1 if i_ // NSU >= NSV - 2 or i_ % NSU in (0, NSU - 1) else 0
hut.append(_sl)

# BLAETTERKRANZ: Goldranke rundum, Blaetter laufen von vorn nach hinten, vorn ein blauer Stein
_r = cp.tube([(tuch_pt(2 * math.pi * k / 72, kranz_z(2 * math.pi * k / 72), 0.050), 0.017) for k in range(72)], "hut_ranke", M["GOLD"], bevres=6)
_r.data.splines[0].use_cyclic_u = True; _r.data.use_fill_caps = False; hut.append(_r)
for sg in (1, -1):
    for j in range(7):
        u_ = sg * (0.20 + 0.36 * j); p_, p2 = (tuch_pt(u_ + d_, kranz_z(u_ + d_), 0.058) for d_ in (0.0, sg * 0.06)); T_ = (p2 - p_).normalized(); N_ = ell_normal(p_, Vector(), TU_R); H_ = N_.cross(T_) * (-1 if N_.cross(T_).z < 0 else 1)
        for oben in (1, -1):
            if oben < 0 and j == 0:
                continue                             # vorn kein Blatt nach unten: Pony und Brauen bleiben frei
            L_ = (T_ * 0.72 + H_ * (0.70 * oben)).normalized()
            hut.append(blatt(f"hut_blatt_{sg}_{j}_{oben}", p_, L_, L_.cross(N_), N_, 0.150 if oben > 0 else 0.110, 0.044 if oben > 0 else 0.034, M["GOLD"]))
_st = uv_sphere("hut_stein", (0, 0, 0), (0.046, 0.026, 0.056), M["KR_B"], segs=28, rings=18); _st.data.transform(Matrix.Translation(tuch_pt(0, kranz_z(0), 0.066))); hut.append(_st)
_sg = uv_sphere("glanz_stein", (0, 0, 0), (0.013, 0.008, 0.015), M["WHITE"], segs=16, rings=10); _sg.data.transform(Matrix.Translation(tuch_pt(0, kranz_z(0), 0.090) + Vector((0.014, 0, 0.018)))); hut.append(_sg)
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
for nm_, rr, z_, mt_ in (("kragen_steh", 0.066, 1.512, "WEISS"), ("kragen_goldrand", 0.020, 1.578, "GOLD")):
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
    """Bodenlanges Gewand: Falten nur als Saumwelle (ART_STYLE 2.3), breiter Goldsaum, darunter weisses Unterkleid."""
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
             ((0.07, 0.146), (0.20, 0.146), (0.30, 0.150), (0.36, 0.152))],
            f"stiefel_schaft_{side}", M["LEATH"], bevres=12)
    _yaw = Matrix.Rotation(math.radians(-sx * TOE_OUT), 4, 'Z')
    _ax, _ay = leg_pt(side, 0.10).x, leg_pt(side, 0.10).y
    for nm, c_, rad, mat_ in (("stiefel_fuss", (0.0, 0.11, 0.088), (0.160, 0.262, 0.110), M["LEATH"]),
                              ("stiefel_sohle", (0.0, 0.115, 0.036), (0.170, 0.276, 0.040), M["LEATH_D"])):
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
    if _o.name.startswith("arm_") and _o.data.materials:
        _o.data.materials[0] = M["WEISS"]            # weisses Unterkleid schaut aus dem Glockenaermel

# === GLOCKENAERMEL: weit, blau mit Goldsaum, weiss gefuettert, haengen nach unten durch =====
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
    netz(f"armschiene_{side}_futter", [[aermel_pt(side, i / 12, 2 * math.pi * k / 40, -0.020) for k in range(40)] for i in range(6, 13)], M["WEISS"], closed=True)
    cp.tube([(arm_pt(side, t)[0], r) for t, r in ((0.700, 0.096), (0.730, 0.102), (0.765, 0.100))], f"armschiene_{side}_buendchen", M["GOLD"], bevres=10)

# === KOLLER + SCHULTERKAPPEN: weisser Stoff mit Goldrand ======================================
def koller_pt(u, t, off=0.0):
    s = math.sin(u); ze = 1.345 - (0.085 if s > 0 else 0.070) * s * s
    ra = 1.0 / math.sqrt((math.cos(u) / 0.255) ** 2 + (s / 0.248) ** 2); re_ = cp._surf_r(EVR, EVF, EVB, u, ze) + 0.046
    r = ra + (re_ - ra) * t + 0.030 * math.sin(math.pi * t) + off
    return Vector((r * math.cos(u), r * math.sin(u) + 0.012 * (1 - t), 1.525 + (ze - 1.525) * t ** 1.25))


netz("kragen_koller", [[koller_pt(2 * math.pi * k / 72, i / 14) for k in range(72)] for i in range(15)], M["WEISS"], closed=True, dicke=0.018)
_ks = cp.tube([(koller_pt(2 * math.pi * k / 72, 1.0, 0.004), 0.020) for k in range(72)], "kragen_koller_saum", M["GOLD"], bevres=6); _ks.data.splines[0].use_cyclic_u = True; _ks.data.use_fill_caps = False
PLATTE_MIT = 0.55                                    # so weit dreht die Kappe mit dem Oberarm mit
for side, sx in (("R", 1), ("L", -1)):
    ax_ = Vector((sx * 0.62, 0.0, 0.78)).normalized()
    if side in ELBOW:
        ax_ = Quaternion().slerp(Vector((sx * 0.556, 0.0, -0.831)).rotation_difference((ELBOW[side] - SH[side]).normalized()), PLATTE_MIT) @ ax_
    R_ = Vector((0, 0, 1)).rotation_difference(ax_).to_matrix().to_4x4()
    c_, r_, zc = (sx * 0.440, 0.0, 1.350), 0.215, 0.020
    o = uv_sphere(f"platte_{side}_0", (0, 0, 0), (r_, r_, r_ * 0.92), M["WEISS"], segs=56, rings=36)
    bisect_keep(o, (0, 0, zc), (0, 0, 1), keep_positive=True); o.data.transform(Matrix.Translation(c_) @ R_)
    m_ = o.modifiers.new("s", 'SOLIDIFY'); m_.thickness = 0.020; m_.offset = -1
    rr = r_ * math.sqrt(1 - (zc / (r_ * 0.92)) ** 2)
    t_ = cp.tube([(Matrix.Translation(c_) @ R_ @ Vector((rr * math.cos(2 * math.pi * k / 32), rr * math.sin(2 * math.pi * k / 32), zc)), 0.021)
                  for k in range(32)], f"platte_{side}_rand0", M["GOLD"], bevres=6)
    t_.data.splines[0].use_cyclic_u = True; t_.data.use_fill_caps = False

# === SCHUERZE mit goldenem Heilkraut-Zweig ====================================================
def schuerze_pt(x, y, off=0.0):
    """x quer (m), y 0 Guertel .. 1 Unterkante auf der Gewandflaeche vorn."""
    t = 0.03 + 0.66 * y; r = rock_pt(math.pi / 2, t).y
    return rock_pt(math.pi / 2 - x / r, t, 0.026 + off)


def schuerze_b(y):
    return 0.150 + 0.060 * y


NX, NY = 24, 30
o = netz("rock_schuerze", [[schuerze_pt((-1 + 2 * k / NX) * schuerze_b(i / NY), i / NY - (0.10 * (1 - abs(-1 + 2 * k / NX)) - 0.10) * -(i / NY) ** 6) for k in range(NX + 1)] for i in range(NY + 1)], M["WEISS"], dicke=0.018)
o.data.materials.append(M["GOLD"])
for i_, p_ in enumerate(o.data.polygons):
    p_.material_index = 1 if i_ // NX >= NY - 2 or i_ % NX in (0, 1, NX - 2, NX - 1) else 0


def zweig(name, abb, k, material, dicke=0.016):
    """Heilkraut-Zweig: Stiel, drei Blattpaare und eine Spitze; abb(x, y) -> Punkt, y nach oben."""
    cp.tube([(abb(0.012 * k * math.sin(4 * q), k * (-0.200 + 0.330 * q)), 0.012) for q in [i / 12 for i in range(13)]], name + "_stiel", material, bevres=6)
    for j, (y0, l_, b_) in enumerate(((-0.105, 0.150, 0.042), (-0.015, 0.140, 0.040), (0.070, 0.110, 0.034))):
        for sg in (1, -1):
            c, s = math.cos(math.radians(38)), math.sin(math.radians(38)); rows = []
            for i in range(13):
                t = i / 12; b = b_ * math.sin(math.pi * (0.03 + 0.97 * t ** 0.8)) ** 0.85
                rows.append([abb(k * sg * (0.012 + l_ * t * c - b * q * s), k * (y0 + l_ * t * s + b * q * c)) for q in (-1, -0.5, 0, 0.5, 1)])
            netz(f"{name}_blatt_{j}_{sg}", rows, material, dicke=dicke)
    netz(name + "_spitze", [[abb(k * 0.036 * q * math.sin(math.pi * (0.03 + 0.97 * (i / 12) ** 0.8)) ** 0.85, k * (0.115 + 0.130 * i / 12)) for q in (-1, -0.5, 0, 0.5, 1)] for i in range(13)], material, dicke=dicke)


zweig("rock_zweig", lambda x, y: schuerze_pt(x, 0.50 - y / 0.48, 0.014), 0.92, M["GOLD"])

# === GUERTEL: Tasche mit Verbandsrolle (hinten links), zwei Phiolen (vorn rechts) ===============
def an_huefte(u, z, off):
    r = cp._surf_r(EVR, EVF, EVB, u, 0.82) + off
    return Vector((r * math.cos(u), r * math.sin(u), z))


def kasten(name, c, ex, ey, ez, mass, material, rund=0.030):
    o = cp.obox_simple(name, (0, 0, 0), mass, material); m_ = o.modifiers.new("b", 'BEVEL'); m_.width = rund; m_.segments = 4
    o.matrix_world = Matrix.Translation(c) @ Matrix((ex, ey, ez)).transposed().to_4x4()
    for p_ in o.data.polygons:
        p_.use_smooth = True
    return o


_u = math.radians(222); _n = Vector((math.cos(_u), math.sin(_u), 0.0)); _q = Vector((-_n.y, _n.x, 0.0)); _z = Vector((0, 0, 1)); _c = an_huefte(_u, 0.735, 0.150)
kasten("guertel_tasche", _c, _q, _n, _z, (0.300, 0.150, 0.230), M["LEATH"])
kasten("guertel_tasche_klappe", _c + _n * 0.014 + _z * 0.056, _q, _n, _z, (0.325, 0.160, 0.135), M["LEATH_D"])
uv_sphere("guertel_tasche_knopf", _c + _n * 0.098 + _z * 0.004, (0.030, 0.030, 0.030), M["GOLD"], segs=20, rings=12)
_v = _c + _z * 0.180                                 # Verbandsrolle liegt auf der Tasche
cp.rod(_v - _q * 0.125, _v + _q * 0.125, 0.066, M["WEISS"], "guertel_verband", verts=28)
for sg in (1, -1):
    cp.tube([(_v + _q * (sg * 0.128) + (_n * math.cos(a) + _z * math.sin(a)) * (0.050 - 0.0055 * a), 0.0060) for a in [0.35 * k for k in range(24)] if 0.050 - 0.0055 * a > 0.004], f"linie_verband_{sg}", M["LEATH_D"], bevres=3)
for j, (gr, mt_) in enumerate(((52, "TRANK"), (30, "KR_B"))):
    _u = math.radians(gr); _p = an_huefte(_u, 0.770, 0.078)
    cp.tube([(_p - _z * 0.075, 0.034), (_p - _z * 0.060, 0.043), (_p + _z * 0.030, 0.043), (_p + _z * 0.052, 0.026), (_p + _z * 0.075, 0.024)], f"guertel_phiole_{j}", M[mt_], bevres=10)
    cp.rod(_p + _z * 0.070, _p + _z * 0.108, 0.031, M["GOLD"], f"guertel_phiole_{j}_kork", verts=20)

# === HEILSTAB (rechte Faust): Achse s ab Faustmitte ===========================================
S_FUSS, S_HALS, S_RING, RING_R, SCHAFT_R = -0.800, 1.260, 1.615, 0.275, 0.040
SF = FIST_C["R"]


def sp(s, w=0.0, n=0.0):
    """Punkt am Stab: s laengs, w quer in der Ringebene, n senkrecht dazu."""
    return SF + D_SW * (s - GRIFF) + W_SW * w + N_SW * n


cp.tube([(sp(S_FUSS + 0.05), SCHAFT_R), (sp(0.0), SCHAFT_R), (sp(S_HALS), SCHAFT_R)], "stab_schaft", M["LEATH"], bevres=10)
cp.tube([(sp(S_FUSS), 0.030), (sp(S_FUSS + 0.03), 0.056), (sp(S_FUSS + 0.12), 0.050)], "stab_fuss", M["GOLD"], bevres=10)
cp.tube([(sp(0.250), SCHAFT_R + 0.010), (sp(0.40), SCHAFT_R + 0.014), (sp(0.60), SCHAFT_R + 0.010)], "stab_wicklung", M["BLUE"], bevres=10)
for s_ in (0.250, 0.600):
    cp.rod(sp(s_ - 0.020), sp(s_ + 0.020), SCHAFT_R + 0.022, M["GOLD"], "stab_zwinge", verts=24)
cp.tube([(sp(S_HALS - 0.090), 0.046), (sp(S_HALS - 0.030), 0.078), (sp(S_HALS + 0.020), 0.070), (sp(S_RING - RING_R), 0.050)], "stab_hals", M["GOLD"], bevres=10)
_rg = cp.tube([(sp(S_RING + RING_R * math.cos(a), RING_R * math.sin(a)), 0.040) for a in [2 * math.pi * k / 56 for k in range(56)]], "stab_ring", M["GOLD"], bevres=10)
_rg.data.splines[0].use_cyclic_u = True; _rg.data.use_fill_caps = False
for sg in (1, -1):                                   # Blaetter wachsen aussen am Ring hoch, oben ein Blatt als Spitze
    for j, (gr, l_) in enumerate(((148, 0.235), (108, 0.215), (70, 0.190))):
        a = math.radians(gr); rad = D_SW * math.cos(a) + W_SW * (sg * math.sin(a)); tan = D_SW * math.sin(a) - W_SW * (sg * math.cos(a))
        L_ = (rad * 0.42 + tan * 0.91).normalized()
        blatt(f"stab_blatt_{sg}_{j}", sp(S_RING) + rad * (RING_R + 0.020), L_, L_.cross(N_SW), N_SW, l_, 0.050, M["GOLD"], dicke=0.030)
blatt("stab_blatt_spitze", sp(S_RING + RING_R + 0.015), D_SW, W_SW, N_SW, 0.170, 0.050, M["GOLD"], dicke=0.034)
cp.tube([(sp(S_RING - RING_R + 0.02), 0.030), (sp(S_RING - 0.185), 0.022), (sp(S_RING - 0.150), 0.008)], "stab_dorn", M["GOLD"], bevres=8)


def kristall(name, c, r, h):
    """Sechsseitiger Kristall, flache Facetten in drei Toenen (links hell, rechts dunkel, unten eine Stufe tiefer)."""
    bm = bmesh.new(); ob = bm.verts.new(c + D_SW * h); un = bm.verts.new(c - D_SW * h); g = [[bm.verts.new(c + D_SW * z_ + (W_SW * math.cos(math.pi * k / 3) + N_SW * math.sin(math.pi * k / 3)) * r) for k in range(6)] for z_ in (0.30 * h, -0.22 * h)]
    F = []
    for k in range(6):
        l = (k + 1) % 6
        F += [(0, bm.faces.new((g[0][k], g[0][l], ob))), (1, bm.faces.new((g[1][k], g[1][l], g[0][l], g[0][k]))), (2, bm.faces.new((un, g[1][l], g[1][k])))]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for st, f in F:
        f.material_index = min(2, max(0, (0 if f.normal.dot(W_SW) < -0.1 else 1 if f.normal.dot(W_SW) < 0.45 else 2) + (1 if st == 2 else 0) - (1 if st == 0 else 0)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for k in ("KR_A", "KR_B", "KR_C"):
        me.materials.append(M[k])
    return o


kristall("stab_kristall", sp(S_RING + 0.010), 0.108, 0.185)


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


stab_band("stab_band_0", 0.055, 0.520, 0.0); stab_band("stab_band_1", 0.020, 0.380, 1.6)

# === HEILTRANK (linke Faust haelt den Flaschenhals): Achse G_SH ===============================
FL, FL_R = FIST_C["L"], 0.185
fp = lambda s: FL + G_SH * s
FL_M = fp(-0.390)                                    # Mitte des Bauchs
cp.tube([(fp(-0.245), 0.052), (fp(0.0), 0.046), (fp(0.215), 0.046)], "flasche_hals", M["GLAS"], bevres=10)
cp.tube([(fp(0.185), 0.060), (fp(0.215), 0.066), (fp(0.240), 0.058)], "flasche_lippe", M["GOLD"], bevres=10)
cp.tube([(fp(0.235), 0.044), (fp(0.300), 0.052), (fp(0.312), 0.040)], "flasche_kork", M["LEATH"], bevres=10)
cp.tube([(fp(-0.250), 0.066), (fp(-0.222), 0.074), (fp(-0.196), 0.064)], "flasche_kragen", M["GOLD"], bevres=10)
for nm_, mt_, oben in (("flasche_trank", "TRANK", False), ("flasche_glas", "GLAS", True)):
    o = uv_sphere(nm_, (0, 0, 0), (FL_R, FL_R, FL_R), M[mt_], segs=56, rings=36); bisect_keep(o, LOT * 0.050, LOT, keep_positive=oben)      # Fluessigkeit steht immer waagrecht
    o.data.transform(Matrix.Translation(FL_M))
for d_, r_ in (((-0.25, 0.80, 0.52), (0.030, 0.018, 0.044)), ((-0.10, 0.96, 0.16), (0.014, 0.010, 0.018)), ((-0.86, 0.10, 0.50), (0.018, 0.028, 0.040))):
    g_ = uv_sphere("glanz_flasche", (0, 0, 0), r_, M["WHITE"], segs=20, rings=12); g_.data.transform(Matrix.Translation(FL_M + Vector(d_).normalized() * (FL_R - 0.004)))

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
       "guertel", "schnalle", "aermel", "stiefel", "armschiene", "stab", "flasche", "platte", "bueschel", "zopf", "ohr")
allp = obj_pts(FIG)                   # inkl. Stab und Flasche (Bild-Rahmung)
_bodyp = obj_pts(tuple(p for p in FIG if p not in ("stab", "flasche", "bueschel", "zopf")))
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
KOERPER = ("arm_", "armschiene", "aermel", "schulter", "rumpf", "tunika", "rock", "guertel", "schnalle", "kopf", "hut", "haar", "bein", "stiefel", "platte", "bueschel", "zopf", "kragen", "ohr")
c_st = clearance(("stab_",), tuple(k for k in KOERPER if k != "arm_") + ("handL_", "flasche"))
c_kopf = clearance(("stab_ring", "stab_blatt", "stab_kristall", "stab_hals", "stab_band"), ("handR_",))
c_kr = clearance(("stab_kristall",), ("stab_ring", "stab_blatt"))
print(f"STAB: Laenge {st_len:.3f} = {100 * st_len / T:.0f}% von T (>= 60%) | Fuss z {st_z:+.3f} (0..0.03) | STAB-FREI {c_st:+.3f} (>= +0.01) | Kopf/Band -> Faust {c_kopf:+.3f} (>= 0) | Kristall -> Ring {c_kr:+.3f} (>= +0.02)")
must(st_len >= 0.60 * T, "Stab zu kurz"); must(0.0 <= st_z <= 0.03, "Stab steht nicht auf dem Boden"); must(c_st >= 0.01, "Stab beruehrt den Koerper"); must(c_kopf >= 0.0, "Stabkopf in der Faust"); must(c_kr >= 0.02, "Kristall beruehrt den Ring")
# --- FLASCHE: haengt frei neben dem Gewand
c_fl = clearance(("flasche_",), tuple(k for k in KOERPER if k != "arm_")); c_bauch = clearance(("flasche_trank", "flasche_glas", "flasche_lippe", "flasche_kork"), ("handL_",))
print(f"FLASCHE-FREI: {c_fl:+.3f} (>= +0.01) | Bauch/Korken -> Faust {c_bauch:+.3f} (>= 0)")
must(c_fl >= 0.01, "Flasche beruehrt den Koerper"); must(c_bauch >= 0.0, "Flaschenbauch steckt in der Faust")
c_zo = clearance(("zopf_",), ("platte", "kragen", "tunika", "rumpf", "guertel", "rock", "armschiene", "aermel"))
print(f"ZOPF-FREI: {c_zo:+.3f} (>= +0.003)"); must(c_zo >= 0.003, "Zopf steckt in der Kleidung")
if min(c_st, c_fl, c_zo) < 0.01:
    for _a in ("stab_schaft", "stab_ring", "stab_blatt", "stab_band", "flasche_", "zopf_"):
        for _b in KOERPER:
            if _b != "arm_" and (_a != "zopf_" or _b not in ("kopf", "haar", "bueschel", "ohr")) and _a[:4] != _b[:4] and (_c := clearance((_a,), (_b,))) < 0.01:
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
GEAR = bvh_of(("stab_", "flasche_", "hand", "arm_", "armschiene", "platte", "zopf_"))
for az in (0, 315, 45):
    c = cam_dir(az)
    _g = [blocked(q_, GEAR, c) for q_ in (brauen, augen, mund)]
    print(f"GESICHT-FREI az{az}: von Ausruestung oder Zopf verdeckt: Brauen {_g[0]}, Augen {_g[1]}, Mund {_g[2]} (alle 0)")
    must(all(q_[0] == 0 for q_ in _g), f"Ausruestung verdeckt das Gesicht (az{az})")
    bb, bv = blocked(brauen, OCC_HAT, c, dz=+MARGIN)
    ab, av = blocked(augen, OCC_HAT, c)
    mb, mv = blocked(mund, OCC_HAT, c)
    print(f"AUGEN-FREI az{az}: Brauen (+{MARGIN}) vom Kranz verdeckt {bb}/{bv} | "
          f"Augen verdeckt {ab}/{av} (alle 0)")
    # IRIS-SICHTBAR: Brauen duerfen die Augen anschneiden, aber nicht schliessen
    ib, iv = blocked(iris, OCC_BROWS, c)
    print(f"IRIS-SICHTBAR az{az}: von den Brauen verdeckt {ib}/{iv} = {100*ib/max(iv,1):.0f}% (<= 40%)")
    assert iv > 0 and ib / iv <= 0.40, f"Brauen verdecken die Iris zu stark (az{az})"
    assert bv > 0 and av > 0 and mv > 0, f"Gesicht aus az{az} nicht sichtbar?"
    assert bb == 0 and ab == 0, f"Kranz verdeckt Brauen/Augen (az{az})"
    assert mb == 0, f"Kranz verdeckt den Mund (az{az})"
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
        "skin":  dict(tint=(0.70, 0.52, 0.60), hi=0.55, hi_thr=0.55, rim=0.26, thr=0.10),
        "nose":  dict(tint=(0.70, 0.52, 0.60), hi=0.0, rim=0.20, thr=0.10),
        "lippe": dict(tint=(0.72, 0.55, 0.62), hi=0.55, hi_thr=0.50, rim=0.0, thr=0.10),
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
        "steel_matt": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.35),
        "steel_d": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.0),
        "weiss": dict(tint=(0.66, 0.70, 0.88), hi=0.0, rim=0.0),
        "trank": dict(tint=(0.62, 0.40, 0.62), hi=0.0, rim=0.0, thr=0.10),
        "glas":  dict(tint=(0.70, 0.76, 0.90), hi=0.0, rim=0.0, thr=0.10),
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
        e[0].position, e[0].color = 0.0, (0.360, 0.135, 0.060, 1)
        e[1].position, e[1].color = 0.38, (0.130, 0.042, 0.022, 1)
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
                "zopf": 0.009, "hut_stein": 0.005, "hut_schleier": 0.013, "hut_blatt": 0.007, "hut_ranke": 0.007, "rock_zweig": 0.005, "kragen_goldrand": 0.008, "kragen_koller_saum": 0.009, "guertel_phiole": 0.008, "stab_kristall": 0.009, "stab_zwinge": 0.009, "stab_blatt": 0.010, "flasche": 0.012, "mund_hoehle": 0.005}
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
                               "glanz", "ohr", "zopf", "hut_", "bueschel", "linie_", "mund_")):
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
