# -*- coding: utf-8 -*-
"""WALK-SHEET (Auftrag 2026-08-23): erzeugt die Lauf-BILDFOLGE einer Richtung
fuer die App. Bogen + Koecher STATISCH an das
Mixamo-gerigte Char-1-Mesh haengen (Child-Of-Constraint auf Bones, kein
Handgriff) und ueber den Walk-Zyklus rendern (Archer-Konvention, az45).

Bogen -> Ruecken-Bone (Spine2), Koecher -> Hueft-Bone (Hips). Rigide Mitfuehrung:
die Props reiten den Bone, keine Per-Frame-Animation.

Aufruf:
  blender -b --factory-startup --python char1_bow_attach.py -- \
     <walk.fbx> <outdir> <mode check|cycle> [az=45] [zrot=180] [step=3] [res=256]

Konvention wie archer_export_facing.py: Kamera ORTHO el60/az<AZ>, Lichter werden
um DELTA = AZ-45 mitgedreht, damit das Licht in JEDER Richtung von oben-links
kommt (sonst waeren die vier Sprites unterschiedlich beleuchtet).
Gibt ANCHOR (Fusspunkt 0..1) fuer manifest.json aus.
"""
import bpy, sys, os, math
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cartoon_parts as cp

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FBX, OUTDIR, MODE = argv[0], argv[1], argv[2]
AZ = float(argv[3]) if len(argv) > 3 else 45.0
# Rig-Drehung je Facing. EMPIRISCH bestimmt (solve_zrot): die Vorwaerts-Achse
# der Figur muss auf dem Schirm in die Laufrichtung des Facings zeigen
#   az45=unten-links, az315=unten-rechts, az135=oben-rechts, az225=oben-links.
# Gleiche Staffelung wie die Produktion (FRONT_DEG_WALK {45:-90,135:0,225:0,315:+90})
# auf der Basis 180. "auto" nimmt die Tabelle; sonst expliziter Wert.
ZROT_BY_AZ = {45: 90.0, 135: 180.0, 225: 180.0, 315: 270.0}
_z = argv[4] if len(argv) > 4 else "auto"
ZROT = ZROT_BY_AZ[int(round(AZ))] if _z == "auto" else float(_z)
STEP = int(argv[5]) if len(argv) > 5 else 3
RES = int(argv[6]) if len(argv) > 6 else 256
ORTHO = float(argv[7]) if len(argv) > 7 else 0.0   # 0 = pro Richtung fitten (nur zum Messen)
DELTA = math.radians(AZ - 45.0)   # Lichter mitdrehen -> Licht bleibt oben-links
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
bpy.ops.import_scene.fbx(filepath=FBX)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
char = next(o for o in bpy.data.objects if o.type == 'MESH')
M = cp.make_materials()


def find_bone(*subs):
    names = [b.name for b in arm.pose.bones]
    for s in subs:                      # Prioritaet: Spine2 vor Spine1 vor Spine
        for n in names:
            if n.endswith(s) or s in n:
                return n
    return names[0]


SPINE = find_bone("Spine2", "Spine1", "Spine")
HIPS = find_bone("Hips", "Pelvis")
act = arm.animation_data.action
FR0, FR1 = int(act.frame_range[0]), int(act.frame_range[1])
print(f"BONES spine={SPINE} hips={HIPS}  frames=({FR0},{FR1})")

# --- Bind-Frame + Charakter-Metrik -------------------------------------------
sc = bpy.context.scene
sc.frame_set(FR0); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
cev = char.evaluated_get(dg); cme = cev.to_mesh()
wpts = [cev.matrix_world @ v.co for v in cme.vertices]
cev.to_mesh_clear()
zmin = min(p.z for p in wpts); zmax = max(p.z for p in wpts)
H = zmax - zmin
BACK = Vector((0, 1, 0))      # +Y = Rueckseite der Figur (empirisch, az45 zeigt Ruecken)
print(f"CHAR H={H:.3f}")

sb = arm.pose.bones[SPINE]
spine_mid = arm.matrix_world @ ((sb.head + sb.tail) / 2)
hb = arm.pose.bones[HIPS]
hips_w = arm.matrix_world @ hb.head


# --- Prop-Bau (lokal um Ursprung), dann join zu EINEM Mesh -------------------
def join_objs(objs, name):
    objs = [o for o in objs if o]
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target='MESH')       # Curves (tube) -> Mesh
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    j = bpy.context.active_object; j.name = name
    return j


def build_bow():
    L = 0.62 * H
    r = 0.018 * H
    curve = 0.16 * L
    N = 11
    pts = []
    for i in range(N):
        s = -1 + 2 * i / (N - 1)
        pts.append((Vector((0, curve * (1 - s * s), s * L / 2)), r * (1 - 0.4 * abs(s))))
    parts = [cp.tube(pts, "bow_stave", M["WOOD"], bevres=10)]
    tip_t = pts[-1][0]; tip_b = pts[0][0]
    parts.append(cp.rod(tip_t, tip_b, 0.006 * H, cp.mat("bowstr", (0.85, 0.82, 0.72), rough=0.6), "bow_string", verts=8))
    return join_objs(parts, "BOW")


def build_quiver():
    L = 0.30 * H; r = 0.052 * H
    ax = Vector((0, 0.35, 1)).normalized()      # leicht nach hinten geneigt
    base = -ax * (L / 2); top = ax * (L / 2)
    parts = [cp.rod(base, top, r, M["LEATH"], "quiver_body", verts=16),
             cp.rod(top - ax * 0.02, top + ax * 0.01, r * 1.1, M["LEATH_D"], "quiver_rim", verts=16)]
    for k in range(3):
        off = Vector((math.cos(k * 2.1) * 0.02 * H, math.sin(k * 2.1) * 0.02 * H, 0))
        a0 = top + off; a1 = top + ax * (0.16 * H) + off
        parts.append(cp.rod(a0, a1, 0.008 * H, M["WOOD"], f"arrow{k}", verts=6))
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.016 * H, radius2=0.001,
                                        depth=0.05 * H, location=a1 + ax * (0.03 * H))
        c = bpy.context.active_object; c.name = f"arrowtip{k}"
        c.rotation_euler = Vector((0, 0, 1)).rotation_difference(ax).to_euler()
        c.data.materials.append(M["GOLD"]); parts.append(c)
    return join_objs(parts, "QUIVER")


def attach(obj, world_M, bone):
    obj.matrix_world = world_M
    bpy.context.view_layer.update()
    con = obj.constraints.new('CHILD_OF')
    con.target = arm; con.subtarget = bone
    con.inverse_matrix = (arm.matrix_world @ arm.pose.bones[bone].matrix).inverted()


bow = build_bow()
attach(bow, Matrix.Translation(spine_mid + BACK * (0.13 * H) + Vector((0, 0, 0.02 * H))), SPINE)
quiver = build_quiver()
q_M = (Matrix.Translation(hips_w + BACK * (0.11 * H) + Vector((0.10 * H, 0, 0.18 * H)))
       @ Matrix.Rotation(math.radians(-18), 4, 'Y'))
attach(quiver, q_M, HIPS)
props = [bow, quiver]

# --- optionale Ganzkoerper-Drehung um Z (Facing) -----------------------------
if ZROT:
    arm.rotation_euler.z += math.radians(ZROT)
bpy.context.view_layer.update()

# --- LICHT / WELT / KAMERA (Archer-Konvention az45) --------------------------
key = bpy.data.lights.new("key", 'SUN'); key.energy = 3.2; key.angle = math.radians(6)
ko = bpy.data.objects.new("key", key); ko.rotation_euler = (math.radians(50), math.radians(12), math.radians(35) + DELTA)
bpy.context.collection.objects.link(ko)
fill = bpy.data.lights.new("fill", 'SUN'); fill.energy = 1.5; fill.angle = math.radians(60)
fo = bpy.data.objects.new("fill", fill); fo.rotation_euler = (math.radians(55), 0, math.radians(200) + DELTA)
bpy.context.collection.objects.link(fo)
spec = bpy.data.lights.new("spec", 'AREA'); spec.energy = 34; spec.size = 1.6
so_ = bpy.data.objects.new("spec", spec); so_.location = Matrix.Rotation(DELTA, 4, 'Z') @ Vector((-0.9, 2.2, 2.6))
so_.rotation_euler = (Vector((0, 0, 1.2)) - so_.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.collection.objects.link(so_)
w = bpy.data.worlds.new("W"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
sc.world = w
sc.render.engine = 'CYCLES'
try:
    cp_ = bpy.context.preferences.addons['cycles'].preferences
    for ct in ('OPTIX', 'CUDA'):
        try:
            cp_.compute_device_type = ct; break
        except Exception:
            continue
    cp_.get_devices()
    for d_ in cp_.devices:
        d_.use = True
    sc.cycles.device = 'GPU'
except Exception as e:
    print("GPU?", e)
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = RES
sc.view_settings.view_transform = 'Standard'

cam_data = bpy.data.cameras.new("Cam"); cam_data.type = "ORTHO"
cam_data.clip_start = 0.001; cam_data.clip_end = 100000.0
cam = bpy.data.objects.new("Cam", cam_data); bpy.context.collection.objects.link(cam); sc.camera = cam
el, az = math.radians(60), math.radians(AZ)
Cdir = Vector((math.sin(el) * math.sin(az), math.sin(el) * math.cos(az), math.cos(el)))
u_ax = Vector((0, 0, 1)).cross(Cdir).normalized(); w_ax = Cdir.cross(u_ax).normalized()

# cycle: letzten Frame (== erster, Loop-Punkt) AUSLASSEN -> nahtlose Schleife
# idle: DERSELBE Zyklus wird durchgerechnet (Kamera-Fit, Anker, FACINGCHECK
#       muessen identisch sein), gerendert wird aber nur EIN ruhiger Frame ->
#       Standbild mit Bogen am Ruecken, das exakt zum Laufen passt.
IDLE_INDEX = 5          # engste Beinstellung ueber alle vier Richtungen gemessen
frames = list(range(FR0, FR1, STEP)) if MODE in ("cycle", "idle") else [FR0, 9, 17, 25]
print(f"FPS {sc.render.fps} | n_frames {len(frames)}")


def all_pts():
    dg2 = bpy.context.evaluated_depsgraph_get(); pts = []
    for m in [o for o in bpy.data.objects if o.type == 'MESH']:
        ev = m.evaluated_get(dg2); me = ev.to_mesh()
        mw = ev.matrix_world
        pts += [mw @ v.co for v in me.vertices]
        ev.to_mesh_clear()
    return pts


# === WURZELBEWEGUNG HERAUSRECHNEN ("auf der Stelle laufen") ==================
# Der Mixamo-Zyklus enthaelt echte Vorwaertsbewegung (root motion): die Figur
# laeuft durch die Szene. Bei fester Kamera + EINEM Anker wandert sie dadurch
# ueber die Leinwand und springt am Zyklusende zurueck -> sichtbares Zappeln.
# Gegenmittel: die Kamera je Frame um genau die waagerechte Hueftverschiebung
# mitfuehren. Dann steht die Huefte in JEDEM Frame an derselben Leinwandstelle,
# der Anker gilt fuer den ganzen Zyklus, und das senkrechte Wippen (z) bleibt
# als natuerlicher Teil der Animation erhalten.
_hipb = arm.pose.bones[HIPS]
_hip_xy = {}
for f in frames:
    sc.frame_set(f); bpy.context.view_layer.update()
    _w = arm.matrix_world @ _hipb.head
    _hip_xy[f] = (_w.x, _w.y)
_mx = sum(v[0] for v in _hip_xy.values()) / len(frames)
_my = sum(v[1] for v in _hip_xy.values()) / len(frames)
ROOT_OFF = {f: Vector((_hip_xy[f][0] - _mx, _hip_xy[f][1] - _my, 0.0)) for f in frames}
_span = max((ROOT_OFF[f] - ROOT_OFF[g]).length for f in frames for g in frames)
print(f"ROOTMOTION az{int(AZ)}: Hueft-Wanderung im Zyklus = {_span:.4f} Blender-Einheiten "
      f"-> wird per Kamera-Mitfuehrung kompensiert")

# --- FACINGCHECK: laeuft die Figur in die RICHTIGE Bildschirmrichtung? --------
# Die Wurzelbewegung IST die Laufrichtung der Figur. Auf den Schirm projiziert
# muss sie mit der Iso-Konvention der App uebereinstimmen:
#   gridToScreen(gx,gy) = ((gx-gy)*32, (gx+gy)*16), Bildschirm-y zeigt nach UNTEN.
#   az45=+y (unten-links) · az315=+x (unten-rechts) · az135=-y (oben-rechts)
#   · az225=-x (oben-links)   -- gleiche Tabelle wie quantizeFacing (combat.ts).
# Ohne diese Kontrolle faellt eine seitenverkehrte Serie erst am Geraet auf
# (so passiert: die erste az45-Serie lief rueckwaerts).
_GRID_OF_AZ = {45: (0.0, 1.0), 315: (1.0, 0.0), 135: (0.0, -1.0), 225: (-1.0, 0.0)}
_fwd = ROOT_OFF[frames[-1]] - ROOT_OFF[frames[0]]          # Laufrichtung (Welt-XY)
_sx = _fwd.dot(u_ax)                                        # Bildschirm-x (rechts)
_sy = -_fwd.dot(w_ax)                                       # Bildschirm-y (nach unten)
_gx, _gy = _GRID_OF_AZ[int(round(AZ))]
_ex, _ey = (_gx - _gy) * 32.0, (_gx + _gy) * 16.0
_n1 = math.hypot(_sx, _sy); _n2 = math.hypot(_ex, _ey)
_cos = (_sx * _ex + _sy * _ey) / (_n1 * _n2) if _n1 * _n2 else 0.0
_err = math.degrees(math.acos(max(-1.0, min(1.0, _cos))))
print(f"FACINGCHECK az{int(AZ)}: Laufrichtung auf dem Schirm ({_sx:+.3f}, {_sy:+.3f}) "
      f"| erwartet ({_ex:+.1f}, {_ey:+.1f}) | Winkelfehler {_err:.2f} Grad "
      f"-> {'OK' if _err < 10.0 else 'FEHLER (Serie waere seitenverkehrt!)'}")


def goto(f):
    """Frame setzen UND die Kamera um die Wurzelbewegung mitfuehren."""
    sc.frame_set(f)
    if 'cam' in globals() and cam is not None and f in ROOT_OFF:
        cam.location = CAM_BASE + ROOT_OFF[f]
    bpy.context.view_layer.update()


au, aw, ac = [], [], []
for f in frames:
    sc.frame_set(f); bpy.context.view_layer.update()
    off = ROOT_OFF[f]
    for p in all_pts():
        q = p - off                      # so, als stuende die Figur still
        au.append(q.dot(u_ax)); aw.append(q.dot(w_ax)); ac.append(q.dot(Cdir))
cu0, cu1 = min(au), max(au); cw0, cw1 = min(aw), max(aw)
extent = max(cu1 - cu0, cw1 - cw0)
target = u_ax * ((cu0 + cu1) / 2) + w_ax * ((cw0 + cw1) / 2) + Cdir * ((min(ac) + max(ac)) / 2)
# GEMEINSAMER MASSSTAB ueber alle vier Richtungen: ohne festen ortho_scale
# fittet jede Richtung ihre eigene Bounding-Box -> die Figur waere je Facing
# unterschiedlich gross (gemessen 7.5%) und wuerde beim Richtungswechsel
# sichtbar springen. ORTHO (arg 7) setzt den Wert fix; 0 = messen und ausgeben.
print(f"FIT az{int(AZ)}: extent={extent:.4f} -> ortho_fit={1.12 * extent:.4f}")
cam_data.ortho_scale = ORTHO if ORTHO > 0 else 1.12 * extent
CAM_BASE = target + Cdir * (extent * 4 + 10)
cam.location = CAM_BASE
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

# === APP-ASSET-ZUSATZ: Aufloesung + FUSSPUNKT-ANKER ==========================
# Der App-Renderer legt den Anker (0..1 der Leinwand) auf den Kachelpunkt. Fuer
# eine BILDFOLGE muss das der WELT-Bodenpunkt sein, ueber dem die Figur auf der
# Stelle laeuft — sonst wandert die Figur relativ zur Kachel. Hueft-XY ueber den
# Zyklus mitteln, auf z=0 projizieren, in Kamera-Koordinaten umrechnen.
from bpy_extras.object_utils import world_to_camera_view   # noqa: E402
sc.render.resolution_x = sc.render.resolution_y = RES      # App-Sprite-Format
# Die Kamera folgt der Huefte (siehe ROOT_OFF), also liegt der Bodenpunkt unter
# der MITTLEREN Hueftlage in JEDEM Frame an derselben Leinwandstelle. Zur
# Kontrolle wird die Streuung ueber alle Frames mitgemessen — sie muss 0 sein.
cam.location = CAM_BASE
bpy.context.view_layer.update()          # sonst ist cam.matrix_world veraltet
_co = world_to_camera_view(sc, cam, Vector((_mx, _my, 0.0)))
_chk = []
for f in frames:
    goto(f)
    c = world_to_camera_view(sc, cam, Vector((_hip_xy[f][0], _hip_xy[f][1], 0.0)))
    _chk.append((c.x, 1.0 - c.y))
_sx = max(c[0] for c in _chk) - min(c[0] for c in _chk)
_sy = max(c[1] for c in _chk) - min(c[1] for c in _chk)
print(f"ANCHOR az{int(AZ)} = [{_co.x:.4f}, {1.0 - _co.y:.4f}]  "
      f"(Bodenpunkt Huefte-Mittel x={_mx:.3f} y={_my:.3f})")
print(f"ANCHORDRIFT az{int(AZ)}: Streuung des Hueftpunkts ueber den Zyklus = "
      f"{_sx:.5f} x / {_sy:.5f} y (0 = sauber auf der Stelle)")

_render = [(0, frames[IDLE_INDEX])] if MODE == "idle" else list(enumerate(frames))
_stem = "archer_idle" if MODE == "idle" else "archer_walk"
for i, f in _render:
    goto(f)
    sc.render.filepath = os.path.join(OUTDIR, f"{_stem}_az{int(AZ)}_f{i:02d}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("BOWATTACH DONE", MODE)
