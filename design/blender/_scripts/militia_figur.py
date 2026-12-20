# -*- coding: utf-8 -*-
"""MILIZIONAER (Menschen-Koenigreich) — Referenz-Figur, Sheet v01 (2026-12-20).

Baut auf den ABGENOMMENEN Bogenschuetzen-Bauteilen auf (cartoon_parts.py,
figur_check.py / archer_poses.py): gleicher Koerper, Kopf, Kragen, Tunika,
Guertel, Stiefel, Faeustlings-Faeuste (W4), koaxiale Armschienen. Neu:

  * EISENHUT (Signatur-Accessoire, Memory-Entscheidung 2026-07-06):
    Stahlkuppel + flache Krempe + kleiner Goldknauf. Krempe vorne leicht
    angehoben, damit die Augen aus der 30-Grad-Spielkamera frei bleiben.
  * kurzer dunkler BART als EINE geschlossene Form (PROMPT_TEMPLATES §2)
  * SCHWERT rechts (aufrecht, >= 60 % der Koerperhoehe, ART_STYLE),
    Stahlklinge als eine graue Form, Parierstange + Knauf in Gold
  * RUNDSCHILD links: Front Koenigsblau, Holzrand, EIN Goldbuckel mittig,
    Front zeigt zur Spielkamera az315 (nicht kantig, Recherche 2026-12-20)
  * Lederarmschienen an BEIDEN Unterarmen

Farben strikt ART_STYLE (Blau / Stahl / Leder / Gold). Die rote Schaerpe und
das rote Stirnband aus dem alten Template entfallen (ART_STYLE gewinnt).

Aufruf:
  blender -b --factory-startup --python militia_figur.py -- <outdir> [stage]
  stage: check (Front+Seite) | sheet (4 Ansichten + Gesicht) | spiel (az315)
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cartoon_parts as cp

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
assert argv, "Ausgabeordner fehlt: -- <outdir> [stage]"
OUT = argv[0]
stage = argv[1] if len(argv) >= 2 else "check"
os.makedirs(OUT, exist_ok=True)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
M = cp.make_materials()
# Stahl #A9AEB6 (linear), matt — kein Chrom (ART_STYLE 2.3)
# matt (ART_STYLE 2.3: kein Chrom) -> wenig Metallic, damit die weisse Welt
# nicht als Chromspiegelung auf Kuppel/Klinge erscheint
M["STEEL"] = cp.mat("steel", (0.40, 0.44, 0.49), rough=0.62, metal=0.35, spec=0.3)

# === KONSTANTEN (identisch zum abgenommenen Archer) ===========================
HEAD_S = 0.90
CHIN_Z = 1.57
WRIST_Z = 0.97
HAND_S = 0.88
SH = {"R": Vector((+0.37, 0.0, 1.36)), "L": Vector((-0.37, 0.0, 1.36))}
END_R = 0.085                              # Arm-Ende im Faust-Blob (wie Archer)
BLOB_SEMI = Vector((0.130, 0.103, 0.170)) * HAND_S

# === POSE: ruhiger Wachstand (Referenz-Sheet) =================================
# Faustmitten auf Archer-Idle-Armlaenge (~0.755): gleiche Proportion.
FIST_C = {"R": Vector((0.78, -0.02, 0.73)), "L": Vector((-0.775, 0.06, 0.725))}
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


def line_pt(side, t):
    return SH[side].lerp(FIST_C[side], t)


ARM_T = ((0.0, 0.118), (0.236, 0.113), (0.338, 0.110), (0.409, 0.104),
         (0.487, 0.098), (0.55, 0.092))


def arm_r_at_t(t):
    for (t0, r0), (t1, r1) in zip(ARM_T, ARM_T[1:]):
        if t0 <= t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return ARM_T[0][1] if t < 0 else ARM_T[-1][1]


ARM_CHAIN, ANCHOR, BLOB_C = {}, {}, {}
for side in ("R", "L"):
    BLOB_C[side] = FIST_C[side] + ROT[side] @ (Vector((0.0, -0.010, 0.0)) * HAND_S)
    _appr = (BLOB_C[side] - SH[side]).normalized()
    _la = ROT[side].transposed() @ _appr
    _k = math.sqrt((_la.x / BLOB_SEMI.x) ** 2 + (_la.y / BLOB_SEMI.y) ** 2
                   + (_la.z / BLOB_SEMI.z) ** 2)
    ANCHOR[side] = BLOB_C[side] - _appr * (0.82 / _k)
    ch = [(line_pt(side, t), r) for t, r in ARM_T]
    ch.append(((line_pt(side, 0.59) + ANCHOR[side]) * 0.5, 0.086))
    ch.append((ANCHOR[side], END_R))
    ARM_CHAIN[side] = ch

# === KOERPER ==================================================================
objs, anchors = cp.build_body(M, with_neck=True, wrist_z=WRIST_Z,
                              wrist_x={"R": 0.618, "L": 0.618}, with_feet=False,
                              arm_override={"L": ARM_CHAIN["L"], "R": ARM_CHAIN["R"]})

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


# --- BART: EINE geschlossene dunkle Form um Kinn + Kiefer. Oberkante vorne
# knapp UNTER dem Mund (z -0.27), zu den Seiten ansteigend (Koteletten-
# Ansatz), hinten offen (kein Nackenbart). Leicht voluminoeser als der Kopf,
# damit er bei 80 px als eigene Flaeche liest.
BEARD_TOP_FRONT, BEARD_RISE = -0.272, 0.38
beard = uv_sphere("bart", (0.0, 0.012, -0.030),
                  (HR * HSX * 1.035, HR * HSY * 1.075, HR * HSZ * 1.05), M["HAIR"])
# z + RISE*y < c  <=>  Ebene mit Normale (0, RISE, 1); Innenseite behalten
_c = BEARD_TOP_FRONT + BEARD_RISE * (HR * HSY)
bisect_keep(beard, (0, 0, _c), (0, BEARD_RISE, 1.0), keep_positive=False)
# hinten offen, Hinterkante schraeg wie eine Kieferlinie: oben am Kotelett
# weiter hinten, unten zum Kinn hin weiter vorn (keine senkrechte Schnittkante)
bisect_keep(beard, (0, -0.10, -0.05), (0, 1.0, 0.35), keep_positive=True)
_sb = beard.modifiers.new("s", 'SOLIDIFY'); _sb.thickness = 0.022; _sb.offset = -1
head_objs.append(beard)

# --- EISENHUT ------------------------------------------------------------------
HAT_TILT = 11.0                    # Grad: Krempe vorne HOEHER (Augen frei)
HAT_C = Vector((0.0, -0.02, 0.21))  # Kuppel-Zentrum (kopf-lokal)
HAT_RAD = (0.50, 0.49, 0.38)
BRIM_Z = 0.335                      # Krempen-Mitte (seitlich)
BRIM_MAJ, BRIM_MIN, BRIM_FLAT = 0.505, 0.052, 0.50
_ta = math.radians(HAT_TILT)
_bn = Vector((0.0, -math.sin(_ta), math.cos(_ta)))
_bc = Vector((0.0, HAT_C.y, BRIM_Z))
dome = uv_sphere("hut_kuppel", HAT_C, HAT_RAD, M["STEEL"])
bisect_keep(dome, _bc, _bn, keep_positive=True)
_sd = dome.modifiers.new("s", 'SOLIDIFY'); _sd.thickness = 0.03; _sd.offset = -1
bpy.ops.mesh.primitive_torus_add(major_radius=BRIM_MAJ, minor_radius=BRIM_MIN,
                                 major_segments=64, minor_segments=16)
brim = bpy.context.active_object; brim.name = "hut_krempe"
brim.scale = (1.0, HAT_RAD[1] / HAT_RAD[0], BRIM_FLAT)
bpy.ops.object.transform_apply(scale=True)
brim.rotation_euler = (_ta, 0.0, 0.0)
brim.location = _bc
bpy.ops.object.transform_apply(location=True, rotation=True)
bpy.ops.object.shade_smooth()
brim.data.materials.append(M["STEEL"])
knob = uv_sphere("hut_knauf", (0.0, HAT_C.y, HAT_C.z + HAT_RAD[2] - 0.012), (0.048,) * 3,
                 M["GOLD"], segs=24, rings=16)
head_objs += [dome, brim, knob]

for o in list(head_objs):
    if o.type == 'MESH' and o.modifiers:
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=md.name)
            except Exception as e:
                print("modifier_apply skip", o.name, md.name, e)
_loc_chin = min((head.matrix_world @ v.co).z for v in head.data.vertices)
head_cz = CHIN_Z - HEAD_S * _loc_chin
HEADM = Matrix.Translation((0, 0, head_cz)) @ Matrix.Scale(HEAD_S, 4)
cp.place(head_objs, HEADM)

# === KRAGEN + KLEIDUNG (abgenommen) ===========================================
cp.build_collar(M)
cp.build_outfit(M, sleeve_to={"R": line_pt("R", 0.338), "L": line_pt("L", 0.338)})

# === FAEUSTE (Faeustlings-Faust W4) ===========================================
for side in ("R", "L"):
    fo = cp.build_grip_fist(M, pfx=f"hand{side}_")
    cp.place(fo, Matrix.Translation(FIST_C[side]) @ ROT[side].to_4x4()
             @ Matrix.Scale(HAND_S, 4))

# === ARMSCHIENEN an BEIDEN Unterarmen (koaxial, Archer-Bauweise) ===============
BR_T = ((0.2437, arm_r_at_t(0.2437) + 0.004), (0.3066, 0.147), (0.409, 0.145),
        (0.495, 0.136), (0.558, 0.118))


def brac_r_at_t(t):
    for (t0, r0), (t1, r1) in zip(BR_T, BR_T[1:]):
        if t0 <= t <= t1:
            return r0 + (r1 - r0) * (t - t0) / (t1 - t0)
    return BR_T[-1][1]


for side in ("R", "L"):
    ch = [(line_pt(side, t), r) for t, r in BR_T]
    ch.append((Vector(ARM_CHAIN[side][-2][0]), ARM_CHAIN[side][-2][1] + 0.004))
    cp.tube(ch, f"armschiene_{side}", M["LEATH"], bevres=16)
    for tA, tB in ((0.327, 0.365), (0.443, 0.481)):
        cp.rod(line_pt(side, tA), line_pt(side, tB), brac_r_at_t((tA + tB) / 2) + 0.003,
               M["LEATH_D"], f"armschiene_{side}_riemen", verts=24)

# === SCHWERT (rechte Faust, aufrecht) ==========================================
# Achse s ab Faustmitte; Griff steckt koaxial im Faustvolumen (Verbund-Prinzip
# wie der Bogen-Griffstab). Klinge = EINE graue Form (kein Hohlschliff).
S_POMMEL, S_GRIP0, S_GRIP1, S_GUARD = -0.215, -0.20, 0.24, 0.265
BLADE_L, BLADE_HW, BLADE_HT = 1.15, 0.096, 0.024
GUARD_HL = 0.165
SF = FIST_C["R"]


def sp(s):
    return SF + D_SW * s


cp.tube([(sp(S_GRIP0), 0.040), (sp((S_GRIP0 + S_GRIP1) / 2), 0.042), (sp(S_GRIP1), 0.040)],
        "schwert_griff", M["LEATH_D"], bevres=10)
uv_sphere("schwert_knauf", sp(S_POMMEL), (0.060, 0.060, 0.060), M["GOLD"], segs=24, rings=16)
_g0, _g1 = sp(S_GUARD) - W_SW * GUARD_HL, sp(S_GUARD) + W_SW * GUARD_HL
cp.tube([(_g0, 0.034), (sp(S_GUARD), 0.040), (_g1, 0.034)], "schwert_parier",
        M["GOLD"], bevres=10)
for gp in (_g0, _g1):
    uv_sphere("schwert_parier_end", gp, (0.046, 0.046, 0.046), M["GOLD"], segs=20, rings=12)


def build_blade(name, base, axis, wdir, ndir, length, hw, ht, material):
    """Klinge aus Querschnitts-Ringen (flache Raute mit gerundeten Ecken):
    gleich breit bis 72 %, dann weiche Spitze. Eine Farbe, glatt geshadet."""
    bm = bmesh.new()
    NR, NA = 26, 12
    rings = []
    for i in range(NR):
        t = i / (NR - 1)
        if t <= 0.72:
            w = hw * (1.0 - 0.10 * t / 0.72)
        else:
            u = (t - 0.72) / 0.28
            w = hw * 0.90 * math.sqrt(max(0.0, 1.0 - u * u))
        th = ht * (0.55 + 0.45 * (w / hw))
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
    tip = bm.verts.new(base + axis * (length + 0.004))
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


build_blade("schwert_klinge", sp(S_GUARD + 0.02), D_SW, W_SW, N_SW,
            BLADE_L, BLADE_HW, BLADE_HT, M["STEEL"])

# === RUNDSCHILD (linke Faust, Mittelgriff) =====================================
SH_R_, SH_T, SH_OFF = 0.42, 0.05, 0.150      # Radius, Brettstaerke, Abstand Faust->Brettmitte
SC = FIST_C["L"] + N_SH * SH_OFF
_up = Vector((0, 0, 1))
U_SH = _up.cross(N_SH).normalized()           # waagrecht in der Schildebene
V_SH = N_SH.cross(U_SH).normalized()          # senkrecht in der Schildebene
SHM = Matrix((U_SH, V_SH, N_SH)).transposed().to_4x4()


def disc(name, radius, depth, z_off, material, verts=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth)
    o = bpy.context.active_object; o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(material)
    o.matrix_world = Matrix.Translation(SC + N_SH * z_off) @ SHM
    return o


disc("schild_brett", SH_R_ - 0.02, SH_T * 0.70, 0.0, M["WOOD"])               # Holzkern
disc("schild_front", SH_R_ - 0.035, 0.012, SH_T * 0.35 + 0.004, M["BLUE"])    # blaue Front
bpy.ops.mesh.primitive_torus_add(major_radius=SH_R_ - 0.03, minor_radius=SH_T * 0.62,
                                 major_segments=72, minor_segments=14)
_rim = bpy.context.active_object; _rim.name = "schild_rand"
bpy.ops.object.shade_smooth(); _rim.data.materials.append(M["WOOD"])
_rim.matrix_world = Matrix.Translation(SC) @ SHM
# EIN Goldbuckel mittig (Halbkugel, flach)
_boss = uv_sphere("schild_buckel", (0, 0, 0), (0.105, 0.105, 0.072), M["GOLD"], segs=32, rings=16)
bisect_keep(_boss, (0, 0, 0), (0, 0, 1), keep_positive=True)
_boss.matrix_world = Matrix.Translation(SC + N_SH * (SH_T * 0.35 + 0.006)) @ SHM
# Griffstange (senkrecht, steckt in der Faust) + 2 Halteklotze zum Brett
_gz = 0.20
cp.tube([(FIST_C["L"] - _up * _gz, 0.030), (FIST_C["L"], 0.032), (FIST_C["L"] + _up * _gz, 0.030)],
        "schild_griff", M["LEATH_D"], bevres=8)
_back = SH_OFF - SH_T * 0.35
for sgn in (1, -1):
    a = FIST_C["L"] + _up * (sgn * _gz)
    cp.rod(a - N_SH * 0.02, a + N_SH * (_back + 0.01), 0.032, M["WOOD"], "schild_halter", verts=12)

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
       "schnalle", "aermel", "stiefel", "armschiene", "schwert", "schild")
allp = obj_pts(FIG)
T = max(p.z for p in allp) - min(p.z for p in allp)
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
for side in ("R", "L"):
    a, b = SH[side], FIST_C[side]
    ab = b - a
    tt = (ANCHOR[side] - a).dot(ab) / ab.length_squared
    dev = (ANCHOR[side] - (a + ab * tt)).length
    print(f"ARM-FLUCHT {side}: Anker-Abweichung von der Geraden {dev:.3f} (<= 0.02)")
    assert dev <= 0.02, f"Arm {side} aus der Flucht ({dev:.3f})"

# --- RADIUS-KONTINUITAET: Aermelkante + Armschienen-Anschluss
for side in ("R", "L"):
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
          "rumpf", "tunika", "rock", "guertel", "kopf", "hut", "bart", "bein", "stiefel")
c_sw = clearance(SW_PARTS, BODY_R)
c_sw_hand = clearance(("schwert_klinge", "schwert_parier"), ("handR_",))
print(f"SCHWERT-FREI: Klinge/Parier/Knauf -> Koerper {c_sw:+.3f} (>= +0.01) | "
      f"Klinge/Parier -> Faust {c_sw_hand:+.3f} (>= 0)")
assert c_sw >= 0.01, f"Schwert beruehrt/durchdringt den Koerper ({c_sw:+.3f})"
assert c_sw_hand >= 0.0, f"Parierstange/Klinge steckt in der Faust ({c_sw_hand:+.3f})"

# --- SCHILD-FREI: Brett/Front/Rand/Buckel beruehren den Koerper nicht; die
# Faust (Handruecken) sticht NICHT durch das Brett
SH_PARTS = ("schild_brett", "schild_front", "schild_rand", "schild_buckel")
BODY_L = ("arm_L", "armschiene_L", "aermel_L", "aermel_kappe_L", "schulter_L",
          "rumpf", "tunika", "rock", "guertel", "kopf", "hut", "bart", "bein", "stiefel")
c_sh = clearance(SH_PARTS, BODY_L)
c_sh_hand = clearance(SH_PARTS, ("handL_",))
print(f"SCHILD-FREI: Schild -> Koerper {c_sh:+.3f} (>= +0.01) | "
      f"Schild -> Faust {c_sh_hand:+.3f} (>= +0.005)")
assert c_sh >= 0.01, f"Schild beruehrt/durchdringt den Koerper ({c_sh:+.3f})"
assert c_sh_hand >= 0.005, f"Faust sticht durch das Schildbrett ({c_sh_hand:+.3f})"


# --- AUGEN-FREI + MUND-FREI in der SPIELKAMERA (30 Grad von oben) -----------
# Echte Sichtpruefung per Strahl: von jedem Gesichtsmerkmal zur Kamera. Zaehlt
# nur, was der Kopf selbst nicht ohnehin verdeckt (Rueckseite/Unterseite).
# Sicherheitsabstand: der Strahl startet MARGIN oberhalb der Brauen bzw.
# MARGIN unterhalb der Mundlinie — bleibt auch DER frei, ist Luft da.
OCC_HEAD = bvh_of(("kopf", "nase", "sklera", "iris", "haar"))
OCC_HAT = bvh_of(("hut",))
OCC_BEARD = bvh_of(("bart",))
MARGIN = 0.02


def cam_dir(az_deg, el_up=30.0):
    az, e = math.radians(az_deg), math.radians(el_up)
    return Vector((math.sin(az) * math.cos(e), math.cos(az) * math.cos(e), math.sin(e)))


def blocked(pts, tree, c, dz=0.0):
    """Anteil der (vom Kopf selbst nicht verdeckten) Punkte, deren Strahl zur
    Kamera von 'tree' getroffen wird."""
    n_vis = n_blk = 0
    for p in pts:
        q = p + Vector((0, 0, dz))
        if OCC_HEAD.ray_cast(q + c * 0.004, c)[0] is not None:
            continue
        n_vis += 1
        if tree.ray_cast(q + c * 0.004, c)[0] is not None:
            n_blk += 1
    return n_blk, n_vis


brauen = obj_pts(("Braue_",))
augen = obj_pts(("sklera", "iris"))
mund = obj_pts(("MundDecal",))
for az in (0, 315, 45):
    c = cam_dir(az)
    bb, bv = blocked(brauen, OCC_HAT, c, dz=+MARGIN)
    ab, av = blocked(augen, OCC_HAT, c)
    mb, mv = blocked(mund, OCC_BEARD, c, dz=-MARGIN)
    print(f"AUGEN-FREI az{az}: Brauen (+{MARGIN}) vom Hut verdeckt {bb}/{bv} | "
          f"Augen verdeckt {ab}/{av} (alle 0)")
    print(f"MUND-FREI  az{az}: Mundlinie (-{MARGIN}) vom Bart verdeckt {mb}/{mv} (0)")
    assert bv > 0 and av > 0 and mv > 0, f"Gesicht aus az{az} nicht sichtbar?"
    assert bb == 0 and ab == 0, f"Hutkrempe verdeckt Brauen/Augen (az{az})"
    assert mb == 0, f"Bart verdeckt den Mund (az{az})"

# === KAMERA / LICHT / RENDER (wie figur_check.py) =============================
cam_data = bpy.data.cameras.new("Cam"); cam_data.type = "ORTHO"
cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam
key = bpy.data.lights.new("key", 'SUN'); key.energy = 3.2; key.angle = math.radians(40)
ko = bpy.data.objects.new("key", key)
ko.rotation_euler = (math.radians(40), math.radians(8), math.radians(20))
bpy.context.collection.objects.link(ko)
fill = bpy.data.lights.new("fill", 'SUN'); fill.energy = 1.5; fill.angle = math.radians(60)
fo_ = bpy.data.objects.new("fill", fill); fo_.rotation_euler = (math.radians(55), 0, math.radians(200))
bpy.context.collection.objects.link(fo_)
spec = bpy.data.lights.new("spec", 'AREA'); spec.energy = 34; spec.size = 1.6
so_ = bpy.data.objects.new("spec", spec); so_.location = (0.9, 2.2, 2.6)
so_.rotation_euler = (Vector((0, 0, 1.2)) - so_.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.collection.objects.link(so_)
world = bpy.data.worlds.new("W"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
bpy.context.scene.world = world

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

d = 24.0


def shoot(target, el_deg, az_deg, path):
    el = math.radians(el_deg); az = math.radians(az_deg)
    cam.location = target + Vector((d * math.sin(el) * math.sin(az),
                                    d * math.sin(el) * math.cos(az), d * math.cos(el)))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


if stage == "sheet":
    sc.render.resolution_x = sc.render.resolution_y = 768
    sc.cycles.samples = 128
    target = Vector((0, 0, T * 0.47))
    cam_data.ortho_scale = T * 1.24
    for vname, az_deg in (("front", 0), ("threequarter", 315), ("side", 270), ("back", 180)):
        shoot(target, 60, az_deg, os.path.join(OUT, f"sheet_{vname}.png"))
    cam_data.ortho_scale = 1.30
    sc.render.resolution_x = sc.render.resolution_y = 640
    sc.cycles.samples = 96
    shoot(Vector((0, 0, 2.08)), 72, 0, os.path.join(OUT, "sheet_FACE.png"))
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
