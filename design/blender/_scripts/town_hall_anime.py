"""Menschen-Rathaus im Anime-Look, 10 Stufen, parametrisch (Blender 5.2, EEVEE).

  blender -b --factory-startup --python town_hall_anime.py -- <stufen> <out_dir> [res] [tag]
  z. B.  ... -- 1,2,3 C:/tmp/th 1024 v01

Kamera wie im Spiel: Blick von +X/+Y (Yaw 45), 30 Grad ueber dem Horizont,
orthografisch. ORTHO = 10,7 Kacheln Bildbreite -> App-Bild 512 px bei 484 px
Anzeige = 45,25 px je Kachel (Kachel 64 x 32 px). Grundriss 4 x 4 Kacheln,
Mitte im Ursprung; die Bodenmitte liegt im Bild immer bei (0,5 | 0,7768).
Alle Stufen haben dieselbe Leinwand und denselben Massstab.

Stil wie die Einheiten (ART_STYLE 2.3): Cel-Shading mit harter Lichtkante,
farbige Schatten, 2. Schattenstufe nur in Ritzen (AO), 1 Highlight fuer
Metall, Umrisslinien als Inverted Hull im dunklen Ton der eigenen Farbe.

Hoehenbudget HMAX je Stufe (Nutzer 2026-12-22: ab Stufe 5 waren die Rathaeuser
der Vorlage viel zu gross, man sah die Karte nicht mehr) -> per Assert geprueft.
"""
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Matrix, Euler

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import lib_iso

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
LEVELS = [int(x) for x in (argv[0] if argv else "1").split(",")]
OUT = argv[1] if len(argv) > 1 else os.path.dirname(os.path.abspath(__file__))
RES = int(argv[2]) if len(argv) > 2 else 1024
TAG = argv[3] if len(argv) > 3 else "v01"

ORTHO = 10.7          # Bildbreite in Kacheln
TZ = 3.42             # Bildmitte = Weltpunkt (0, 0, TZ) -> Bodenmitte bei y 0,7768
EL = 30.0             # Kamera ueber Horizont
THR = 0.45            # Cel-Schwelle (cos Lichteinfall)
LIGHT = Vector((0.75, -0.45, 1.0)).normalized()   # Licht von oben links (Bild)
# Hoehenbudget (Kacheln ueber Boden, alles inkl. Fahne): 4,0 .. 7,8
HMAX = {L: round(4.0 + (L - 1) * 0.42, 2) for L in range(1, 11)}
HALF = 2.0            # Grundriss +-2 Kacheln
R_SCR = Vector((-1, 1, 0)).normalized()   # Bild-rechts als Weltrichtung
TO_CAM = Vector((1, 1, 0)).normalized()   # waagrecht zur Kamera
OLW = 0.034           # Konturbreite grosse Teile (Kacheln) ~1,5 px bei Zoom 1
OLW_S = 0.020         # kleine Teile


def must(cond, msg):
    if not cond:
        raise SystemExit("ABBRUCH: " + msg)


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return Vector([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c])


# ---------------------------------------------------------------- Farben
# key: (hex, Schatten-Tint, Highlight, leuchtend)
BASE_PAL = {
    "plaster": ("#F5E9D0", (0.70, 0.64, 0.86), 0, False),
    "stone":   ("#D6CFC3", (0.62, 0.62, 0.86), 0, False),
    "stone_d": ("#A39A8F", (0.62, 0.62, 0.86), 0, False),
    "pave":    ("#C9BFAE", (0.62, 0.62, 0.86), 0, False),
    "marble":  ("#F4F2F8", (0.70, 0.70, 0.94), 0, False),
    "wood":    ("#A86C3C", (0.60, 0.50, 0.62), 0, False),
    "wood_d":  ("#6A4127", (0.64, 0.54, 0.66), 0, False),
    "roof":    ("#3068BC", (0.50, 0.55, 0.82), 0, False),
    "roof_l":  ("#4A86D6", (0.50, 0.55, 0.82), 0, False),
    "gold":    ("#E2B24C", (0.70, 0.50, 0.44), 1.0, False),
    "steel":   ("#B4BAC4", (0.60, 0.64, 0.84), 0.9, False),
    "iron":    ("#5E6472", (0.66, 0.66, 0.84), 0.6, False),
    "glass":   ("#FFD36E", None, 0, True),
    "glass_m": ("#8DEBFF", None, 0, True),
    "dark":    ("#3B2B24", (0.80, 0.80, 0.90), 0, False),
    "flag":    ("#2F64B8", (0.50, 0.55, 0.82), 0, False),
    "crystal": ("#86E9FF", (0.42, 0.66, 0.96), 1.0, False),
    "cloud":   ("#FFFFFF", (0.78, 0.84, 1.00), 0, False),
    "leaf":    ("#6FAE4B", (0.55, 0.66, 0.80), 0, False),
    "flower":  ("#F27A8A", (0.70, 0.55, 0.80), 0, False),
    "white":   ("#FBF8F2", (0.72, 0.72, 0.92), 0, False),
    "clockf":  ("#FFF6DE", (0.78, 0.74, 0.90), 0, False),
    "sun":     ("#FFB347", (0.80, 0.62, 0.70), 0, False),
    "moon":    ("#FFF0B8", (0.80, 0.74, 0.86), 0, False),
    "dome":    ("#4B3FA8", (0.56, 0.52, 0.86), 0, False),
    "planet":  ("#5DA8FF", (0.52, 0.60, 0.90), 0, False),
}
PAL = dict(BASE_PAL)
_MATS = {}


def mat(key):
    if key in _MATS:
        return _MATS[key]
    hexcol, tint, hi, glow = PAL[key]
    base = lin(hexcol)
    m = bpy.data.materials.new(key); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); em = N.new("ShaderNodeEmission")
    m["base"] = list(base)
    Lk.new(em.outputs[0], out.inputs["Surface"])
    if glow:
        em.inputs["Color"].default_value = (*base, 1)
        _MATS[key] = m
        return m
    shad = Vector([base[i] * tint[i] for i in range(3)])
    dif = N.new("ShaderNodeBsdfDiffuse")
    s2r = N.new("ShaderNodeShaderToRGB"); Lk.new(dif.outputs[0], s2r.inputs[0])
    bw = N.new("ShaderNodeRGBToBW"); Lk.new(s2r.outputs[0], bw.inputs[0])
    lit = N.new("ShaderNodeMath"); lit.operation = 'GREATER_THAN'
    lit.inputs[1].default_value = THR; Lk.new(bw.outputs[0], lit.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = 'RGBA'
    Lk.new(lit.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = (*shad, 1); mix.inputs["B"].default_value = (*base, 1)
    col = mix.outputs["Result"]
    # 2. Schattenstufe nur in Ritzen/Ecken (AO)
    ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.22
    dk = N.new("ShaderNodeMath"); dk.operation = 'LESS_THAN'
    dk.inputs[1].default_value = 0.42; Lk.new(ao.outputs["AO"], dk.inputs[0])
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = 'RGBA'
    Lk.new(dk.outputs[0], mix2.inputs["Factor"]); Lk.new(col, mix2.inputs["A"])
    mix2.inputs["B"].default_value = (*(shad * 0.80), 1)
    col = mix2.outputs["Result"]
    if hi > 0:      # 1 hartes Highlight (Metall)
        gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.30
        s2 = N.new("ShaderNodeShaderToRGB"); Lk.new(gl.outputs[0], s2.inputs[0])
        bw2 = N.new("ShaderNodeRGBToBW"); Lk.new(s2.outputs[0], bw2.inputs[0])
        hl = N.new("ShaderNodeMath"); hl.operation = 'GREATER_THAN'
        hl.inputs[1].default_value = 0.55; Lk.new(bw2.outputs[0], hl.inputs[0])
        hf = N.new("ShaderNodeMath"); hf.operation = 'MULTIPLY'
        hf.inputs[1].default_value = min(1.0, hi); Lk.new(hl.outputs[0], hf.inputs[0])
        hc = Vector([min(1.0, c * 1.8 + 0.08) for c in base])
        mix3 = N.new("ShaderNodeMix"); mix3.data_type = 'RGBA'
        Lk.new(hf.outputs[0], mix3.inputs["Factor"]); Lk.new(col, mix3.inputs["A"])
        mix3.inputs["B"].default_value = (*hc, 1)
        col = mix3.outputs["Result"]
    Lk.new(col, em.inputs["Color"])
    _MATS[key] = m
    return m


# ---------------------------------------------------------------- Bauteile
def mk(name, bm, m, olw=None, smooth=True, sharp=35.0, shadow=True, fx=False):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat(m) if isinstance(m, str) else m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if olw is not None:
        ob["olw"] = olw
    if fx:
        ob["fx"] = 1
    ob.visible_shadow = shadow
    return ob


def _xf(bm, c=(0, 0, 0), rot=None, rz=0.0):
    if rot is not None:
        bmesh.ops.rotate(bm, cent=Vector(), matrix=Euler([math.radians(a) for a in rot]).to_matrix(),
                         verts=bm.verts)
    if rz:
        bmesh.ops.rotate(bm, cent=Vector(), matrix=Matrix.Rotation(math.radians(rz), 3, 'Z'), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)


def box(name, c, s, m, bev=0.0, rz=0.0, rot=None, **kw):
    """Quader, c = Mittelpunkt, s = volle Kantenlaengen."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(s), verts=bm.verts)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=min(bev, min(s) * 0.3),
                        segments=1, affect='EDGES', profile=0.5)
    _xf(bm, c, rot, rz)
    return mk(name, bm, m, **kw)


def lathe(name, c, prof, m, n=24, rot=None, rz=0.0, a0=0.0, **kw):
    """Drehkoerper; prof = [(radius, z), ...] von unten nach oben (r=0 -> Spitze)."""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        if r <= 1e-5:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n + a0),
                                        r * math.sin(2 * math.pi * i / n + a0), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(n):
            j = (i + 1) % n
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    if len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    _xf(bm, c, rot, rz)
    return mk(name, bm, m, **kw)


def cyl(name, c, r, h, m, r2=None, n=24, **kw):
    """Zylinder/Kegelstumpf, c = Mittelpunkt UNTEN."""
    r2 = r if r2 is None else r2
    return lathe(name, c, [(r, 0.0), (r2, h)], m, n=n, **kw)


def sphere(name, c, r, m, sx=1.0, sy=1.0, sz=1.0, seg=20, **kw):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    bmesh.ops.scale(bm, vec=Vector((sx, sy, sz)), verts=bm.verts)
    _xf(bm, c)
    return mk(name, bm, m, **kw)


def torus(name, c, R, r, m, n=48, k=10, rot=(0, 0, 0), **kw):
    bm = bmesh.new(); g = []
    for i in range(n):
        a = 2 * math.pi * i / n; ring = []
        for j in range(k):
            b = 2 * math.pi * j / k
            ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a),
                                      (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        g.append(ring)
    for i in range(n):
        for j in range(k):
            bm.faces.new((g[i][j], g[(i + 1) % n][j], g[(i + 1) % n][(j + 1) % k], g[i][(j + 1) % k]))
    _xf(bm, c, rot)
    return mk(name, bm, m, **kw)


def prism(name, origin, U, V, Nn, pts, depth, m, **kw):
    """2D-Umriss pts (u, v) in der Ebene origin + u*U + v*V, um depth entlang Nn extrudiert."""
    bm = bmesh.new()
    O, U, V, Nn = Vector(origin), Vector(U), Vector(V), Vector(Nn)
    vs = [bm.verts.new(O + U * p[0] + V * p[1]) for p in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=Nn * depth, verts=nv)
    return mk(name, bm, m, **kw)


# Wandflaechen: 'x' = Flaeche bei x = plane (Normale +X, im Bild links, beleuchtet),
#               'y' = Flaeche bei y = plane (Normale +Y, im Bild rechts, Schatten)
def fp(face, plane, u, z, d=0.0):
    return (plane + d, u, z) if face == 'x' else (u, plane + d, z)


def fs(face, w, h, d):
    return (d, w, h) if face == 'x' else (w, d, h)


def fprism(name, face, plane, pts, d, m, off=0.0, **kw):
    if face == 'x':
        return prism(name, (plane + off, 0, 0), (0, -1, 0), (0, 0, 1), (1, 0, 0), [(-u, v) for u, v in pts], d, m, **kw)
    return prism(name, (0, plane + off, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), pts, d, m, **kw)


def cam_prism(name, c, pts, d, m, **kw):
    """Flache Form zur Kamera gedreht (u = Bild-rechts, v = oben), Mitte c."""
    O = Vector(c) - TO_CAM * (d / 2)
    return prism(name, O, R_SCR, (0, 0, 1), TO_CAM, pts, d, m, **kw)


def arc(cu, cz, r, a0=0.0, a1=180.0, n=12):
    return [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def circle(cu, cz, r, n=24):
    return [(cu + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def window(face, plane, u, z, w, h, frame="wood_d", glass="glass", arch=False, cross=True,
           sill=None, shutters=None, name="win"):
    """Fenster auf einer Wand: Rahmen, leuchtendes Glas, Sprossenkreuz, optional Bogen."""
    f = max(0.06, w * 0.16)
    if arch:
        r = w / 2
        fprism(name + "_rahmen", face, plane, [(u - w / 2 - f, z - h / 2 - f), (u + w / 2 + f, z - h / 2 - f)]
               + arc(u, z + h / 2 - r, r + f, 0, 180)[::1], 0.06, frame, olw=OLW_S)
        fprism(name + "_glas", face, plane, [(u - w / 2, z - h / 2), (u + w / 2, z - h / 2)]
               + arc(u, z + h / 2 - r, r, 0, 180), 0.08, glass, olw=OLW_S, shadow=False)
    else:
        box(name + "_rahmen", fp(face, plane, u, z, 0.03), fs(face, w + 2 * f, h + 2 * f, 0.06), frame, olw=OLW_S)
        box(name + "_glas", fp(face, plane, u, z, 0.04), fs(face, w, h, 0.08), glass, olw=OLW_S, shadow=False)
    if cross:
        top = z + h / 2 - (w / 2 if arch else 0)
        box(name + "_sv", fp(face, plane, u, (z - h / 2 + top) / 2 + (w / 4 if arch else 0), 0.05),
            fs(face, 0.045, h - (w / 2 if arch else 0) + (w / 2 if arch else 0), 0.10), frame, olw=None, shadow=False)
        box(name + "_sh", fp(face, plane, u, z - (0.0 if not arch else w * 0.15), 0.05),
            fs(face, w, 0.045, 0.10), frame, olw=None, shadow=False)
    if sill:
        box(name + "_bank", fp(face, plane, u, z - h / 2 - f - 0.03, 0.06), fs(face, w + 2 * f + 0.08, 0.07, 0.14),
            sill, olw=OLW_S)
    if shutters:
        for s in (-1, 1):
            box(name + "_laden", fp(face, plane, u + s * (w / 2 + f + 0.11), z, 0.04),
                fs(face, 0.2, h + 0.06, 0.05), shutters, olw=OLW_S)


def door(face, plane, u, z0, w, h, wood="wood_d", frame="stone_d", band="iron", name="tuer"):
    r = w / 2
    zc = z0 + h - r
    fprism(name + "_rahmen", face, plane, [(u - r - 0.1, z0), (u + r + 0.1, z0)] + arc(u, zc, r + 0.1, 0, 180),
           0.07, frame, olw=OLW)
    fprism(name + "_blatt", face, plane, [(u - r, z0), (u + r, z0)] + arc(u, zc, r, 0, 180), 0.09, wood, olw=OLW_S)
    for k in (0.3, 0.7):
        box(name + "_band", fp(face, plane, u, z0 + h * k * 0.8, 0.10), fs(face, w * 0.92, 0.05, 0.04), band,
            shadow=False)
    sphere(name + "_knauf", fp(face, plane, u + r * 0.45, z0 + h * 0.45, 0.12), 0.04, "gold", seg=10, shadow=False)


def beam(face, plane, a, b, w, m, d=0.05, name="balken"):
    """Fachwerk-Balken in der Wandebene von a=(u,z) nach b=(u,z)."""
    (u0, z0), (u1, z1) = a, b
    L = math.hypot(u1 - u0, z1 - z0); nu, nz = -(z1 - z0) / L * w / 2, (u1 - u0) / L * w / 2
    fprism(name, face, plane, [(u0 - nu, z0 - nz), (u1 - nu, z1 - nz), (u1 + nu, z1 + nz), (u0 + nu, z0 + nz)],
           d, m, olw=OLW_S)


def rect_frustum(bm, c, b, t, z0, z1):
    """Kegelstumpf mit Rechteck unten b=(bx,by) und oben t=(tx,ty) (0 -> First/Spitze)."""
    cx, cy = c
    lo = [bm.verts.new((cx + sx * b[0] / 2, cy + sy * b[1] / 2, z0)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hi = [bm.verts.new((cx + sx * t[0] / 2, cy + sy * t[1] / 2, z1)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(list(reversed(lo)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(hi)


def _band(name, c, s0, s1, z0, h, lip, band, i):
    """Helle Traufkante einer Schindelreihe (Lichtkante wie Anime-Ziegel)."""
    if not band:
        return
    t = min(1.0, 0.07 / max(h, 1e-3))
    sb = (s0[0] + (s1[0] - s0[0]) * t, s0[1] + (s1[1] - s0[1]) * t)
    e = 2 * lip * (i > 0) + 0.03
    bm = bmesh.new()
    rect_frustum(bm, c[:2], (s0[0] + e, s0[1] + e), (sb[0] + e * 0.6, sb[1] + e * 0.6), z0, z0 + 0.07)
    mk(name + "_kante", bm, band, olw=OLW_S, shadow=False)


def hip_roof(name, c, lx, ly, h, m, ridge=0.45, over=0.22, rows=3, lip=0.05, band="roof_l", cap=None, **kw):
    """Walmdach in Schindelreihen. c = (x, y, z Traufe). ridge = Firstanteil der laengeren Seite."""
    bx, by = lx + 2 * over, ly + 2 * over
    long_x = bx >= by
    fl = (bx if long_x else by) * ridge

    def size(t):
        if long_x:
            return (bx + (fl - bx) * t, by * (1 - t))
        return (bx * (1 - t), by + (fl - by) * t)
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        s0, s1 = size(t0), size(t1)
        e = 2 * lip * (i > 0)
        bm = bmesh.new()
        rect_frustum(bm, c[:2], (s0[0] + e, s0[1] + e), s1, c[2] + h * t0, c[2] + h * t1)
        mk(f"{name}{i}", bm, m, **kw)
        _band(f"{name}{i}", c, s0, s1, c[2] + h * t0, h / rows, lip, band, i)
    if cap:
        L = fl if fl > 0.05 else 0.0
        if L > 0:
            box(name + "_first", (c[0], c[1], c[2] + h), (L + 0.1, 0.1, 0.1) if long_x else (0.1, L + 0.1, 0.1),
                cap, bev=0.02, olw=OLW_S)


def gable_roof(name, c, lx, ly, h, m, axis='y', over=0.22, rows=3, lip=0.05, band="roof_l", cap=None,
               gable=None, **kw):
    """Satteldach (First entlang axis) in Reihen. c = (x, y, z Traufe).
    gable = Material der sichtbaren Giebelwand am +axis-Ende; Rueckgabe: Ebene dieses Giebels."""
    bx, by = lx + 2 * over, ly + 2 * over
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        e = 2 * lip * (i > 0)
        if axis == 'y':
            s0, s1 = (bx * (1 - t0), by), (bx * (1 - t1), by)
            sb0 = (s0[0] + e, by)
        else:
            s0, s1 = (bx, by * (1 - t0)), (bx, by * (1 - t1))
            sb0 = (bx, s0[1] + e)
        bm = bmesh.new()
        rect_frustum(bm, c[:2], sb0, s1, c[2] + h * t0, c[2] + h * t1)
        mk(f"{name}{i}", bm, m, **kw)
        if band:
            t = min(1.0, 0.07 / max(h / rows, 1e-3))
            if axis == 'y':
                b0, b1 = (s0[0] + e + 0.03, by + 0.02), (s0[0] + (s1[0] - s0[0]) * t + e * 0.6 + 0.02, by + 0.02)
            else:
                b0, b1 = (bx + 0.02, s0[1] + e + 0.03), (bx + 0.02, s0[1] + (s1[1] - s0[1]) * t + e * 0.6 + 0.02)
            bm = bmesh.new()
            rect_frustum(bm, c[:2], b0, b1, c[2] + h * t0, c[2] + h * t0 + 0.07)
            mk(f"{name}{i}_kante", bm, band, olw=OLW_S, shadow=False)
    if cap:
        box(name + "_first", (c[0], c[1], c[2] + h), (0.1, by + 0.06, 0.1) if axis == 'y' else (bx + 0.06, 0.1, 0.1),
            cap, bev=0.02, olw=OLW_S)
    face = 'y' if axis == 'y' else 'x'
    plane = (c[1] + by / 2 if axis == 'y' else c[0] + bx / 2) + 0.012
    if gable:
        u, half = (c[0], lx / 2) if axis == 'y' else (c[1], ly / 2)
        fprism(name + "_giebel", face, plane, [(u - half, c[2]), (u + half, c[2]), (u, c[2] + h - 0.17)], 0.02,
               gable, olw=None)
    return plane


def cone_roof(name, c, r, h, m, rows=3, lip=0.045, n=24, a0=0.0, band="roof_l", tip=None, **kw):
    """Kegeldach in Reihen, c = Mitte unten (Traufe); tip = Material der Spitze."""
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        r0 = r * (1 - t0) + (lip if i > 0 else 0.0)
        r1 = r * (1 - t1)
        prof = [(r0, h * t0), (r1, h * t1)] if r1 > 1e-4 else [(r0, h * t0), (0.0, h)]
        lathe(f"{name}{i}", c, prof, m, n=n, a0=a0, **kw)
        if band and i < rows:
            rb = r0 + 0.025
            dt = min(1.0, 0.07 / max(h, 1e-3))
            lathe(f"{name}{i}_kante", c, [(rb, h * t0), (rb - r * dt, h * t0 + 0.07)], band, n=n, a0=a0,
                  olw=OLW_S, shadow=False)
    if tip:
        lathe(name + "_spitze", (c[0], c[1], c[2] + h * 0.86), [(r * 0.17, 0.0), (0.0, h * 0.26)], tip, n=n,
              a0=a0, olw=OLW_S)


def crenels_rect(name, c, lx, ly, z, m, mer=0.22, gap=0.18, h=0.24, d=0.18):
    cx, cy = c
    for axis, L, fixed in (('x', lx, (cy - ly / 2 + d / 2, cy + ly / 2 - d / 2)), ('y', ly, (cx - lx / 2 + d / 2, cx + lx / 2 - d / 2))):
        n = max(2, int((L + gap) // (mer + gap)))
        step = (L - mer) / (n - 1)
        for k in range(n):
            p = -L / 2 + mer / 2 + k * step
            for f_ in fixed:
                if axis == 'x':
                    box(name, (cx + p, f_, z + h / 2), (mer, d, h), m, bev=0.02, olw=OLW_S)
                else:
                    box(name, (f_, cy + p, z + h / 2), (d, mer, h), m, bev=0.02, olw=OLW_S)


def crenels_round(name, c, r, z, m, n=8, mer=0.2, h=0.22, d=0.16):
    for k in range(n):
        a = 2 * math.pi * k / n + math.pi / 4
        box(name, (c[0] + (r - d / 2) * math.cos(a), c[1] + (r - d / 2) * math.sin(a), z + h / 2), (d, mer, h), m,
            rz=math.degrees(a), bev=0.02, olw=OLW_S)


def flag(name, base, pole_h, m="flag", L=0.55, H=0.32, pole="wood_d", knob="gold"):
    """Mast + wehender Wimpel zur Bildseite rechts."""
    x, y, z = base
    cyl(name + "_mast", (x, y, z), 0.032, pole_h, pole, n=10, olw=OLW_S)
    sphere(name + "_knauf", (x, y, z + pole_h + 0.03), 0.055, knob, seg=12, olw=OLW_S)
    bm = bmesh.new(); top, bot = [], []
    nseg = 8
    for i in range(nseg + 1):
        t = i / nseg
        hh = H * (1 - 0.65 * t)
        zc = z + pole_h - 0.05 - H / 2 + 0.05 * math.sin(t * 5.5) * t
        o = Vector((x, y, 0)) + R_SCR * (t * L) + TO_CAM * (0.07 * math.sin(t * 6.0) * t)
        top.append(bm.verts.new((o.x, o.y, zc + hh / 2)))
        bot.append(bm.verts.new((o.x, o.y, zc - hh / 2)))
    for i in range(nseg):
        bm.faces.new((bot[i], bot[i + 1], top[i + 1], top[i]))
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.03)
    mk(name + "_tuch", bm, m, olw=OLW_S)


def clock(face, plane, u, z, r, name="uhr"):
    fprism(name + "_ring", face, plane, circle(u, z, r, 28), 0.06, "gold", olw=OLW_S)
    fprism(name + "_blatt", face, plane, circle(u, z, r * 0.78, 28), 0.08, "clockf", olw=None, shadow=False)
    box(name + "_zgr1", fp(face, plane, u, z + r * 0.28, 0.09), fs(face, 0.045, r * 0.56, 0.03), "dark", shadow=False)
    beam(face, plane, (u, z), (u + r * 0.42, z - r * 0.18), 0.045, "dark", d=0.10, name=name + "_zgr2")


def crystal(name, c, r, h1, h2, m="crystal", tilt=(0, 0, 0), **kw):
    return lathe(name, c, [(0.0, -h1), (r, 0.0), (r * 0.8, h2 * 0.25), (0.0, h2)], m, n=6, smooth=False,
                 rot=tilt, olw=OLW_S, **kw)


def cloud(name, c, s, m="cloud", seed=1, puffs=5):
    rnd = random.Random(seed)
    pts = [(0, 0, 0, 1.0)]
    for k in range(puffs - 1):
        a = (k / (puffs - 1) - 0.5) * 2.0
        pts.append((a * 0.9, rnd.uniform(-0.25, 0.25), rnd.uniform(-0.15, 0.2), rnd.uniform(0.55, 0.8)))
    for i, (du, dv, dz, rr) in enumerate(pts):
        p = Vector(c) + R_SCR * (du * s) + TO_CAM * (dv * s) + Vector((0, 0, dz * s))
        sphere(f"{name}{i}", p, 0.42 * s * rr, m, sz=0.78, seg=18, olw=OLW_S, fx=True)


def barrel(name, c, r=0.17, h=0.36):
    lathe(name, c, [(r * 0.86, 0), (r, h * 0.5), (r * 0.86, h)], "wood", n=16, olw=OLW_S)
    for z in (h * 0.2, h * 0.8):
        cyl(name + "_reif", (c[0], c[1], c[2] + z - 0.02), r * 0.97, 0.04, "iron", n=16, shadow=False)


def lantern(name, c, h=0.75, glass="glass"):
    cyl(name + "_pfahl", c, 0.035, h, "iron", n=8, olw=OLW_S)
    box(name + "_kopf", (c[0], c[1], c[2] + h + 0.08), (0.14, 0.14, 0.16), glass, olw=OLW_S, shadow=False)
    lathe(name + "_dach", (c[0], c[1], c[2] + h + 0.16), [(0.12, 0), (0.0, 0.1)], "iron", n=4, a0=math.pi / 4,
          smooth=False, olw=OLW_S)


# ---------------------------------------------------------------- Szene
def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    sc = bpy.context.scene
    lib_iso.setup_eevee(sc)
    sc.eevee.taa_render_samples = 64
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new("W"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0
    sc.world = w
    sun = bpy.data.lights.new("sonne", 'SUN'); sun.energy = math.pi; sun.angle = math.radians(0.5)
    if hasattr(sun, "shadow_filter_radius"):
        sun.shadow_filter_radius = 0.6
    if hasattr(sun, "shadow_resolution_limit"):
        sun.shadow_resolution_limit = 0.0005
    so = bpy.data.objects.new("sonne", sun); sc.collection.objects.link(so)
    so.rotation_euler = LIGHT.to_track_quat('Z', 'Y').to_euler()
    cd = bpy.data.cameras.new("cam"); cd.type = 'ORTHO'; cd.ortho_scale = ORTHO; cd.clip_end = 200
    co = bpy.data.objects.new("cam", cd); sc.collection.objects.link(co); sc.camera = co
    e = math.radians(EL)
    d = Vector((math.cos(e) / math.sqrt(2), math.cos(e) / math.sqrt(2), math.sin(e)))
    tgt = Vector((0, 0, TZ))
    co.location = tgt + d * 60
    co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    return sc


def add_outlines():
    """Inverted Hull: Kopie entlang der Normalen aufgeblasen (gleichmaessig ueber
    shell factor), Flaechen umgedreht, Rueckseiten-Culling -> Rand im dunklen Ton."""
    olm = {}

    def ol_mat(src):
        k = src.name
        if k not in olm:
            c = Vector(src.get("base", (0.1, 0.07, 0.05)))
            c = Vector([max(0.004, x * 0.22) for x in c])
            m = bpy.data.materials.new("OL_" + k); m.use_nodes = True
            N = m.node_tree.nodes; N.clear()
            em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*c, 1)
            out = N.new("ShaderNodeOutputMaterial")
            m.node_tree.links.new(em.outputs[0], out.inputs["Surface"])
            m.use_backface_culling = True
            olm[k] = m
        return olm[k]

    for ob in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        w = ob.get("olw", OLW)
        if not w:
            continue
        me = ob.data.copy()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.normal_update()
        for v in bm.verts:
            v.co += v.normal * w * min(2.0, v.calc_shell_factor())
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        bm.to_mesh(me); bm.free()
        src = ob.data.materials[0]
        me.materials.clear(); me.materials.append(ol_mat(src))
        me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
        o2 = bpy.data.objects.new("OL_" + ob.name, me); o2.matrix_world = ob.matrix_world
        o2.visible_shadow = False
        bpy.context.scene.collection.objects.link(o2)


def check_budget(L):
    zmax, rmax, worst = 0.0, 0.0, ""
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH' or ob.name.startswith("OL_"):
            continue
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            if p.z > zmax:
                zmax, worst = p.z, ob.name
            if not ob.get("fx"):
                rmax = max(rmax, abs(p.x), abs(p.y))
    print(f"BUDGET L{L}: hoechster Punkt {zmax:.2f} (Grenze {HMAX[L]}) [{worst}], Grundriss +-{rmax:.2f} (Grenze {HALF})")
    must(zmax <= HMAX[L] + 1e-3, f"L{L} zu hoch: {zmax:.2f} > {HMAX[L]} ({worst})")
    must(rmax <= HALF, f"L{L} ragt aus dem Grundriss: {rmax:.2f}")


def render(L, path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    import numpy as np
    a = np.array(img.pixels[:], dtype=np.float32).reshape(RES, RES, 4)[::-1, :, 3]
    ys, xs = np.where(a > 0.08)
    top, bot, lft, rgt = ys.min() / RES, ys.max() / RES, xs.min() / RES, xs.max() / RES
    print(f"BBOX L{L}: x {lft:.3f}..{rgt:.3f}  y {top:.3f}..{bot:.3f}  "
          f"Hoehe bei Zoom 1: {(0.7768 + 64 / 484 - top) * 484:.0f} px ueber Vorderkante bis Spitze")
    must(top > 0.01 and lft > 0.01 and rgt < 0.99 and bot < 0.99, f"L{L} beruehrt den Bildrand")


# ---------------------------------------------------------------- Stufen
def plinth(s=3.4, h=0.22, top="pave", side="stone_d", curb="stone", trim=None, steps=('x', 0.0, 0.95),
           tiers=1, path="stone", shrink=0.30):
    """Sockel (Platz mit Randsteinen); gibt die Oberkante zurueck."""
    z = 0.0
    for t in range(tiers):
        ss = s - t * shrink
        box(f"sockel{t}", (0, 0, z + h / 2), (ss, ss, h), side, bev=0.04)
        box(f"sockel{t}_rand", (0, 0, z + h - 0.02), (ss - 0.06, ss - 0.06, 0.05), curb)
        if t == tiers - 1:
            box(f"sockel{t}_platz", (0, 0, z + h + 0.0), (ss - 0.36, ss - 0.36, 0.05), top, olw=OLW_S)
        if trim:
            box(f"sockel{t}_borte", (0, 0, z + h * 0.5), (ss + 0.03, ss + 0.03, 0.07), trim, olw=OLW_S)
        z += h
    if steps:
        face, u, w = steps
        e = s / 2
        n = tiers + 1
        for k in range(n):
            hk = z * (n - k) / n
            d = min(0.13, (HALF - 0.03 - e) / n)   # Stufen bleiben im Grundriss
            c = (e + d * (k + 0.5), u, hk / 2) if face == 'x' else (u, e + d * (k + 0.5), hk / 2)
            sz = (d, w, hk) if face == 'x' else (w, d, hk)
            box(f"stufe{k}", c, sz, side, bev=0.02, olw=OLW_S)
        if path:
            ss = s - (tiers - 1) * shrink
            if face == 'x':
                box("weg", (ss / 2 - 0.45, u, z + 0.03), (0.75, w * 0.8, 0.04), path, olw=OLW_S)
            else:
                box("weg", (u, ss / 2 - 0.45, z + 0.03), (w * 0.8, 0.75, 0.04), path, olw=OLW_S)
    return z


def hall(name, x0, x1, y0, y1, z0, h, wall, base="stone_d", base_h=0.22, trim=None, bev=0.03):
    """Hauptbau; gibt die Wandoberkante zurueck."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if base:
        box(name + "_fuss", (cx, cy, z0 + base_h / 2), (x1 - x0 + 0.1, y1 - y0 + 0.1, base_h), base, bev=0.04)
    box(name, (cx, cy, z0 + h / 2), (x1 - x0, y1 - y0, h), wall, bev=bev)
    if trim:
        box(name + "_sims", (cx, cy, z0 + h - 0.05), (x1 - x0 + 0.1, y1 - y0 + 0.1, 0.1), trim, bev=0.02, olw=OLW_S)
    return z0 + h


def quoins(x, y, z0, z1, m="stone", w=0.16, name="eck"):
    """Eckquader an einer senkrechten Ecke (wechselnd lang)."""
    k, z = 0, z0
    hb = 0.2
    while z + hb <= z1 + 1e-3:
        lx, ly = (0.34, 0.2) if k % 2 == 0 else (0.2, 0.34)
        box(f"{name}{k}", (x - lx / 2 + 0.03, y - ly / 2 + 0.03, z + hb / 2), (lx, ly, hb - 0.03), m, bev=0.015,
            olw=OLW_S)
        z += hb; k += 1


def rd_tower(name, c, r, z0, h, wall, roof="roof", roof_h=0.9, over=0.1, rows=3, crenel=None, band=None,
             win=None, tip="gold", roof_m=None, n=20):
    """Runder Turm; gibt die Oberkante (Traufe) zurueck."""
    cyl(name, (c[0], c[1], z0), r, h, wall, n=n)
    if band:
        cyl(name + "_band", (c[0], c[1], z0 + h - 0.12), r + 0.04, 0.1, band, n=n, olw=OLW_S)
    if win:
        for a in (0.0, 90.0):
            d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            face = 'x' if a == 0 else 'y'
            u = c[1] if face == 'x' else c[0]
            plane = (c[0] if face == 'x' else c[1]) + r - 0.03
            window(face, plane, u, z0 + h * 0.62, r * 0.42, r * 0.7, frame="stone_d", glass=win, arch=True,
                   cross=False, name=f"{name}_f{int(a)}")
    top = z0 + h
    if crenel:
        crenels_round(name + "_zinne", c, r + 0.04, top, crenel, n=max(6, int(r * 14)))
    if roof:
        cone_roof(name + "_dach", (c[0], c[1], top - 0.04), r + over, roof_h, roof_m or roof, rows=rows, n=n,
                  tip=tip)
    return top


def sq_tower(name, c, s, z0, h, wall, roof="roof", roof_h=1.0, over=0.14, rows=3, crenel=None, trim=None,
             tip="gold", pyramid=True):
    box(name, (c[0], c[1], z0 + h / 2), (s, s, h), wall, bev=0.03)
    if trim:
        box(name + "_sims", (c[0], c[1], z0 + h - 0.05), (s + 0.1, s + 0.1, 0.1), trim, bev=0.02, olw=OLW_S)
    top = z0 + h
    if crenel:
        crenels_rect(name + "_zinne", c, s + 0.08, s + 0.08, top, crenel)
    if roof and pyramid:
        cone_roof(name + "_dach", (c[0], c[1], top - 0.04), (s / 2 + over) * math.sqrt(2), roof_h, roof, rows=rows,
                  n=4, a0=math.pi / 4, tip=tip)
    return top


def wing(name, pivot, side, span=1.5, rise=1.2, n=6, m="white", edge="gold", z_off=0.0):
    """Gefaecherter Fluegel zur Kamera gedreht; side -1 = Bild links, +1 = rechts."""
    P0 = Vector(pivot)
    for k in range(n):
        t = k / (n - 1)
        a = math.radians(8 + 72 * t)
        L = span * (1.0 - 0.42 * t)
        w = 0.17 + 0.05 * (1 - t)
        pts = []
        for i in range(11):
            q = i / 10
            pts.append((q * L, w * math.sin(math.pi * q) ** 0.7 * (1 - 0.35 * q)))
        for i in range(10, -1, -1):
            q = i / 10
            pts.append((q * L, -w * 0.5 * math.sin(math.pi * q) ** 0.7))
        rp = [(side * (u * math.cos(a) - v * math.sin(a)), u * math.sin(a) + v * math.cos(a)) for u, v in pts]
        if side < 0:
            rp = rp[::-1]
        cam_prism(f"{name}{k}", P0 - TO_CAM * (0.03 * k + z_off), rp, 0.04, m, olw=OLW_S, fx=True, shadow=False)
    cam_prism(name + "_schulter", P0 + TO_CAM * 0.05, circle(0, 0, 0.13, 20), 0.05, edge, olw=OLW_S, fx=True,
              shadow=False)
    cam_prism(name + "_stein", P0 + TO_CAM * 0.09, circle(0, 0, 0.065, 16), 0.04, "crystal", olw=None, fx=True,
              shadow=False)


def star_pts(r_out, r_in, k=4, rot=90.0):
    pts = []
    for i in range(2 * k):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + 180.0 * i / k)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def sun_disc(name, c, R, m_disc="gold", m_ray="sun"):
    cam_prism(name + "_strahlen", Vector(c) - TO_CAM * 0.05, star_pts(R * 1.55, R * 1.05, k=12, rot=90),
              0.04, m_ray, olw=OLW_S, fx=True, shadow=False)
    cam_prism(name + "_scheibe", c, circle(0, 0, R, 32), 0.06, m_disc, olw=OLW_S, fx=True, shadow=False)
    cam_prism(name + "_kern", Vector(c) + TO_CAM * 0.04, circle(0, 0, R * 0.7, 32), 0.05, m_ray, olw=None,
              fx=True, shadow=False)


def crescent(name, c, R, m="moon"):
    a = math.radians(40)
    ex, ey = R * math.cos(a), R * math.sin(a)
    cx_ = 0.25 * R
    ri = math.hypot(ex - cx_, ey)
    outer = [(R * math.cos(t), R * math.sin(t)) for t in
             [a + (2 * math.pi - 2 * a) * i / 28 for i in range(29)]]
    b0 = math.atan2(-ey, ex - cx_) + 2 * math.pi
    b1 = math.atan2(ey, ex - cx_)
    inner = [(cx_ + ri * math.cos(t), ri * math.sin(t)) for t in
             [b0 + (b1 - b0) * i / 24 for i in range(1, 24)]]
    cam_prism(name, c, outer + inner, 0.12, m, olw=OLW, fx=True)


def bolt(name, c, s=1.0, flip=1, m="glass_m"):
    pts = [(0.00, 0.0), (0.22, 0.42), (0.08, 0.44), (0.30, 0.95), (0.02, 0.50), (0.16, 0.48), (-0.06, 0.0)]
    pts = [(flip * u * s, -v * s) for u, v in pts]
    if flip < 0:
        pts = pts[::-1]
    cam_prism(name, c, pts, 0.05, m, olw=OLW_S, fx=True, shadow=False)


def island(name, c, r=0.42, depth=0.55):
    lathe(name + "_fels", c, [(0.0, -depth), (r * 0.55, -depth * 0.45), (r, -0.05), (r * 0.98, 0.0)], "stone_d",
          n=10, smooth=False, olw=OLW, fx=True)
    cyl(name + "_gras", (c[0], c[1], c[2] - 0.02), r * 1.02, 0.08, "leaf", n=14, olw=OLW_S, fx=True)


def onion(name, c, r, h, m="gold", tip=True):
    prof = [(r * 0.72, 0.0), (r * 0.95, h * 0.15), (r, h * 0.3), (r * 0.86, h * 0.5), (r * 0.52, h * 0.68),
            (r * 0.2, h * 0.84), (r * 0.08, h * 0.93), (0.0, h)]
    lathe(name, c, prof, m, n=28, olw=OLW)
    if tip:
        cyl(name + "_dorn", (c[0], c[1], c[2] + h * 0.96), 0.025, h * 0.3, "gold", n=8, olw=OLW_S)


def banner_wall(face, plane, u, z_top, w=0.34, h=0.7, m="flag", trim="gold", name="banner"):
    """Haengendes Wappenbanner an der Wand (Spitze unten)."""
    pts = [(u - w / 2, z_top), (u + w / 2, z_top), (u + w / 2, z_top - h), (u, z_top - h - 0.16),
           (u - w / 2, z_top - h)]
    fprism(name, face, plane, pts, 0.04, m, off=0.02, olw=OLW_S)
    box(name + "_stange", fp(face, plane, u, z_top + 0.02, 0.06), fs(face, w + 0.12, 0.05, 0.05), trim, olw=OLW_S)
    fprism(name + "_wappen", face, plane,
           [(u + px, z_top - h * 0.45 + pz) for px, pz in star_pts(0.1, 0.045, 4, 90)], 0.02, trim, off=0.06,
           olw=None)


def bricks(face, plane, u0, u1, z0, z1, seed=1, n=10, m="brick", avoid=()):
    """Einzelne Mauersteine als Akzent (Anime-Burg), nicht flaechig."""
    rnd = random.Random(seed)
    if "brick" not in PAL:
        hx = PAL["stone"][0].lstrip("#")
        c = [max(0, int(int(hx[i:i + 2], 16) * 0.86)) for i in (0, 2, 4)]
        PAL["brick"] = ("#%02X%02X%02X" % tuple(c), PAL["stone"][1], 0, False)
    placed = []
    tries = 0
    while len(placed) < n and tries < n * 30:
        tries += 1
        w, h = rnd.choice((0.26, 0.3, 0.2)), 0.12
        u = rnd.uniform(u0 + w / 2, u1 - w / 2); z = rnd.uniform(z0 + h / 2, z1 - h / 2)
        if any(abs(u - pu) < (w + pw) / 2 + 0.05 and abs(z - pz) < 0.2 for pu, pz, pw in placed):
            continue
        if any(a[0] - 0.05 < u < a[1] + 0.05 and a[2] - 0.05 < z < a[3] + 0.05 for a in avoid):
            continue
        placed.append((u, z, w))
        box(f"stein{face}{seed}_{len(placed)}", fp(face, plane, u, z, 0.0), fs(face, w, h, 0.05), m, bev=0.012,
            olw=None, shadow=False)


def level_1():
    """Holz: Fachwerkhaus mit blauem Schindeldach, Glockentuermchen, Fahne."""
    P = plinth(s=3.3, h=0.22)
    x0, x1, y0, y1 = -1.05, 1.0, -1.3, 1.22
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zf = P + 0.24
    box("fuss", (cx, cy, P + 0.12), (x1 - x0 + 0.1, y1 - y0 + 0.1, 0.24), "stone_d", bev=0.04)
    zt = zf + 1.32
    box("haus", (cx, cy, (zf + zt) / 2), (x1 - x0, y1 - y0, zt - zf), "plaster", bev=0.03)
    for (px, py) in ((x1, y1), (x1, y0), (x0, y1)):
        box("pfosten", (px, py, (zf + zt) / 2), (0.15, 0.15, zt - zf), "wood_d", olw=OLW_S)
    box("rahm_x", fp('x', x1, cy, zt - 0.06, 0.02), fs('x', y1 - y0, 0.12, 0.06), "wood_d", olw=OLW_S)
    box("rahm_y", fp('y', y1, cx, zt - 0.06, 0.02), fs('y', x1 - x0, 0.12, 0.06), "wood_d", olw=OLW_S)
    box("mitte_y", fp('y', y1, cx, zf + 0.62, 0.02), fs('y', x1 - x0, 0.10, 0.06), "wood_d", olw=OLW_S)
    beam('y', y1 + 0.02, (x0 + 0.1, zf + 0.66), (cx - 0.32, zt - 0.1), 0.09, "wood_d")
    beam('y', y1 + 0.02, (x1 - 0.1, zf + 0.66), (cx + 0.32, zt - 0.1), 0.09, "wood_d")
    door('x', x1, cy, zf - 0.02, 0.58, 0.92, wood="wood", frame="wood_d")
    for u in (y0 + 0.44, y1 - 0.44):
        window('x', x1, u, zf + 0.68, 0.36, 0.42, sill="wood", shutters="roof_l", name=f"fx{u:.1f}")
        sphere(f"blume{u:.1f}", fp('x', x1, u, zf + 0.34, 0.15), 0.12, "leaf", sx=0.7, sy=1.6, sz=0.6, seg=12,
               olw=OLW_S)
    window('y', y1, cx, zf + 0.32, 0.34, 0.30, name="fy")
    rh = 1.02
    gp = gable_roof("dach", (cx, cy, zt - 0.04), x1 - x0, y1 - y0, rh, "roof", axis='y', over=0.2, rows=3,
                    cap="wood_d", gable="plaster")
    beam('y', gp + 0.02, (x0 + 0.12, zt - 0.02), (cx, zt + rh - 0.3), 0.08, "wood_d", name="giebel_b1")
    beam('y', gp + 0.02, (x1 - 0.12, zt - 0.02), (cx, zt + rh - 0.3), 0.08, "wood_d", name="giebel_b2")
    window('y', gp + 0.03, cx, zt + 0.3, 0.22, 0.22, name="giebelfenster")
    box("kamin", (cx - 0.45, cy - 0.6, zt + 0.5), (0.3, 0.3, 0.9), "stone_d", bev=0.03)
    box("kamin_top", (cx - 0.45, cy - 0.6, zt + 0.97), (0.38, 0.38, 0.08), "stone")
    tz0 = zt + rh - 0.3
    tb = 0.52
    tc = (cx, cy + 0.15)
    box("turm_fuss", (tc[0], tc[1], tz0 + 0.06), (tb + 0.06, tb + 0.06, 0.12), "wood_d")
    box("turm", (tc[0], tc[1], tz0 + 0.36), (tb, tb, 0.48), "plaster", bev=0.02)
    for face, plane, u in (('x', tc[0] + tb / 2, tc[1]), ('y', tc[1] + tb / 2, tc[0])):
        fprism("turm_off" + face, face, plane, [(u - 0.13, tz0 + 0.17), (u + 0.13, tz0 + 0.17)]
               + arc(u, tz0 + 0.42, 0.13, 0, 180), 0.02, "dark", olw=None)
    lathe("glocke", (tc[0] + tb / 2 - 0.14, tc[1] + tb / 2 - 0.14, tz0 + 0.2),
          [(0.11, 0), (0.07, 0.08), (0.05, 0.18), (0.0, 0.2)], "gold", n=14, olw=OLW_S, shadow=False)
    cone_roof("turmdach", (tc[0], tc[1], tz0 + 0.6), 0.52, 0.66, "roof", rows=2, n=4, a0=math.pi / 4)
    fz = tz0 + 0.6 + 0.62
    flag("fahne", (tc[0], tc[1], fz), HMAX[1] - fz - 0.09, L=0.5, H=0.28)
    barrel("fass", (1.25, 1.25, P))
    box("kiste", (1.35, 0.76, P + 0.16), (0.32, 0.32, 0.32), "wood", bev=0.03, rz=12)
    lantern("laterne", (1.3, -1.25, P))


def level_2():
    """Stein: Steinsockelgeschoss + Fachwerk-Obergeschoss, Giebel zur Front, Uhrturm an der Ecke."""
    PAL["plaster"] = ("#F7EEDB", (0.70, 0.64, 0.86), 0, False)
    P = plinth(s=3.4, h=0.24)
    x0, x1, y0, y1 = -1.1, 1.0, -1.0, 1.2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    z1 = hall("eg", x0, x1, y0, y1, P, 0.92, "stone", base="stone_d")
    quoins(x1, y1, P + 0.22, z1, "stone_d", name="eck1")
    zt = z1 + 0.86
    box("og", (cx + 0.04, cy + 0.04, (z1 + zt) / 2), (x1 - x0 + 0.08, y1 - y0 + 0.08, zt - z1), "plaster", bev=0.03)
    box("og_schwelle", (cx + 0.04, cy + 0.04, z1 + 0.04), (x1 - x0 + 0.16, y1 - y0 + 0.16, 0.08), "wood_d", olw=OLW_S)
    X1, Y1 = x1 + 0.08, y1 + 0.08
    for u in (cy - 0.45, cy + 0.45, Y1 - 0.06):
        box("og_pf", fp('x', X1, u, (z1 + zt) / 2, 0.01), fs('x', 0.11, zt - z1, 0.05), "wood_d", olw=OLW_S)
    for u in (x0 + 0.05, cx, X1 - 0.06):
        box("og_pfy", fp('y', Y1, u, (z1 + zt) / 2, 0.01), fs('y', 0.11, zt - z1, 0.05), "wood_d", olw=OLW_S)
    door('x', x1, cy - 0.05, P + 0.2, 0.6, 0.72, wood="wood", frame="stone_d")
    bricks('x', x1, cy + 0.35, y1 - 0.1, P + 0.28, z1 - 0.1, seed=21, n=3, avoid=[(y1 - 0.6, y1 - 0.1, P + 0.3, P + 0.8)])
    bricks('y', y1, x0 + 0.1, x1 - 0.1, P + 0.28, z1 - 0.1, seed=22, n=5, avoid=[(cx - 0.6, cx - 0.1, P + 0.3, P + 0.8)])
    window('x', x1, y1 - 0.36, P + 0.55, 0.3, 0.32, frame="stone_d", sill="stone_d", name="eg1")
    window('x', X1, cy - 0.05, z1 + 0.44, 0.34, 0.34, sill="wood", shutters="roof_l", name="og1")
    window('x', X1, Y1 - 0.36, z1 + 0.44, 0.3, 0.34, sill="wood", name="og2")
    window('y', y1, cx - 0.35, P + 0.55, 0.3, 0.32, frame="stone_d", name="egy")
    window('y', Y1, cx + 0.05, z1 + 0.44, 0.34, 0.34, sill="wood", shutters="roof_l", name="ogy")
    rh = 0.98
    gp = gable_roof("dach", (cx + 0.04, cy + 0.04, zt - 0.04), x1 - x0 + 0.08, y1 - y0 + 0.08, rh, "roof", axis='x',
                    over=0.2, rows=3, cap="wood_d", gable="plaster")
    beam('x', gp + 0.02, (y0 + 0.08, zt - 0.02), (cy + 0.04, zt + rh - 0.3), 0.08, "wood_d", name="giebel_b1")
    beam('x', gp + 0.02, (Y1 - 0.08, zt - 0.02), (cy + 0.04, zt + rh - 0.3), 0.08, "wood_d", name="giebel_b2")
    window('x', gp + 0.03, cy + 0.04, zt + 0.3, 0.26, 0.24, arch=True, name="giebelfenster")
    box("kamin", (x0 + 0.4, cy + 0.5, zt + 0.5), (0.28, 0.28, 0.9), "stone_d", bev=0.03)
    # Uhrturm an der linken Bildecke (+X/-Y), frei sichtbar
    tc = (0.62, -1.2); ts = 0.74
    tt = sq_tower("uhrturm", tc, ts, P, 2.95, "stone", roof=None, trim="stone_d")
    quoins(tc[0] + ts / 2, tc[1] + ts / 2, P, tt - 0.12, "stone_d", name="t_eck")
    clock('x', tc[0] + ts / 2, tc[1], tt - 0.38, 0.27, name="uhr")
    bricks('x', tc[0] + ts / 2, tc[1] - ts / 2 + 0.05, tc[1] + ts / 2 - 0.25, P + 0.3, tt - 0.8, seed=23, n=5,
           avoid=[(tc[1] - 0.15, tc[1] + 0.15, P + 0.95, P + 1.45)])
    window('x', tc[0] + ts / 2, tc[1], P + 1.2, 0.2, 0.36, frame="stone_d", arch=True, cross=False, name="tfx")
    fprism("t_schall", 'y', tc[1] + ts / 2, [(tc[0] - 0.12, tt - 0.6), (tc[0] + 0.12, tt - 0.6)]
           + arc(tc[0], tt - 0.36, 0.12, 0, 180), 0.02, "dark", olw=None)
    cone_roof("uhrturm_dach", (tc[0], tc[1], tt - 0.04), (ts / 2 + 0.13) * math.sqrt(2), 0.78, "roof", rows=2, n=4,
              a0=math.pi / 4, tip="gold")
    fz = tt - 0.04 + 0.78 * 0.98
    flag("fahne", (tc[0], tc[1], fz), HMAX[2] - fz - 0.09, L=0.5, H=0.28, pole="iron")
    lantern("lat1", (1.32, -0.6, P))
    barrel("fass", (-0.2, 1.47, P))
    barrel("fass2", (0.2, 1.5, P), r=0.15, h=0.32)
    box("kiste", (-0.62, 1.5, P + 0.15), (0.3, 0.3, 0.3), "wood", bev=0.03, rz=-10)


def level_3():
    """Metall: Steinhalle mit Stahlbeschlaegen, Uhrturm mit Spitzhelm, zwei Rundtuerme."""
    PAL["stone"] = ("#D9D4CC", (0.62, 0.62, 0.86), 0, False)
    P = plinth(s=3.5, h=0.26)
    x0, x1, y0, y1 = -1.1, 1.0, -1.15, 1.1
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 1.4, "stone", base="stone_d", trim="steel")
    door('x', x1, cy, P + 0.2, 0.64, 0.86, wood="wood_d", frame="steel", band="steel")
    for u in (y0 + 0.4, y1 - 0.4):
        window('x', x1, u, P + 0.78, 0.3, 0.52, frame="iron", arch=True, cross=False, name=f"hx{u:.1f}")
    for u in (x0 + 0.5, x1 - 0.5):
        window('y', y1, u, P + 0.78, 0.3, 0.52, frame="iron", arch=True, cross=False, name=f"hy{u:.1f}")
    banner_wall('x', x1, cy - 0.62, zt - 0.2, name="ban1")
    banner_wall('x', x1, cy + 0.62, zt - 0.2, name="ban2")
    hip_roof("dach", (cx, cy, zt - 0.04), x1 - x0, y1 - y0, 0.72, "roof", ridge=0.5, over=0.16, rows=2)
    tc = (-0.3, -0.3); ts = 0.86
    tt = sq_tower("turm", tc, ts, zt - 0.3, 1.62, "stone", roof=None, trim="steel")
    clock('x', tc[0] + ts / 2, tc[1], tt - 0.42, 0.31, name="uhr")
    window('y', tc[1] + ts / 2, tc[0], tt - 0.45, 0.22, 0.44, frame="steel", arch=True, cross=False, name="tfy")
    for (qx, qy) in ((tc[0] + ts / 2, tc[1] + ts / 2), (tc[0] + ts / 2, tc[1] - ts / 2), (tc[0] - ts / 2, tc[1] + ts / 2)):
        box("stahlecke", (qx, qy, tt - 0.6), (0.1, 0.1, 1.1), "steel", olw=OLW_S)
    cone_roof("helm", (tc[0], tc[1], tt - 0.04), (ts / 2 + 0.16) * math.sqrt(2), 1.1, "roof", rows=3, n=4,
              a0=math.pi / 4, tip="steel")
    sp = tt - 0.04 + 1.1
    cyl("spitze", (tc[0], tc[1], sp - 0.05), 0.03, HMAX[3] - sp - 0.05, "steel", n=8, olw=OLW_S)
    sphere("spitze_k", (tc[0], tc[1], sp + 0.18), 0.06, "gold", seg=12, olw=OLW_S)
    for nm, (tx, ty) in (("rt1", (x1, y0)), ("rt2", (x0, y1))):
        rd_tower(nm, (tx, ty), 0.33, P, 1.85, "stone", roof="roof", roof_h=0.78, over=0.1, rows=2, band="steel",
                 tip="steel", win="glass")
    bricks('x', x1, y0 + 0.1, y1 - 0.1, P + 0.3, zt - 0.2, seed=31, n=9,
           avoid=[(cy - 0.45, cy + 0.45, P, P + 1.1)])
    bricks('y', y1, x0 + 0.1, x1 - 0.1, P + 0.3, zt - 0.2, seed=32, n=7)


def level_4():
    """Magie: Burg mit rundem Bergfried, schwebende Kristalle, magischer Ring."""
    P = plinth(s=3.44, h=0.22, tiers=2, trim=None)
    x0, x1, y0, y1 = -1.15, 1.0, -1.15, 1.05
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 1.18, "stone", base="stone_d", trim="stone_d")
    crenels_rect("zinne", (cx, cy), x1 - x0 + 0.08, y1 - y0 + 0.08, zt, "stone")
    door('x', x1, cy, P + 0.2, 0.62, 0.8, wood="wood_d", frame="stone_d", band="iron")
    for u in (y0 + 0.38, y1 - 0.38):
        window('x', x1, u, P + 0.74, 0.28, 0.46, frame="stone_d", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}")
    for u in (x0 + 0.45, x1 - 0.45):
        window('y', y1, u, P + 0.74, 0.28, 0.46, frame="stone_d", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}")
    bricks('x', x1, y0 + 0.1, y1 - 0.1, P + 0.28, zt - 0.15, seed=41, n=8, avoid=[(cy - 0.42, cy + 0.42, P, P + 1.05)])
    bricks('y', y1, x0 + 0.1, x1 - 0.1, P + 0.28, zt - 0.15, seed=42, n=7)
    kc = (-0.3, -0.3)
    kt = rd_tower("bergfried", kc, 0.68, P, 2.5, "stone", roof=None, band="stone_d", win="glass_m")
    crenels_round("bf_zinne", kc, 0.74, kt, "stone", n=10)
    cone_roof("bf_dach", (kc[0], kc[1], kt + 0.12), 0.78, 1.15, "roof", rows=3, n=20)
    crystal("spitzkristall", (kc[0], kc[1], kt + 1.25), 0.15, 0.12, HMAX[4] - (kt + 1.25) - 0.02, fx=True,
            shadow=False)
    torus("magiering", (kc[0], kc[1], kt + 0.58), 1.0, 0.045, "glass_m", rot=(14, -10, 0), olw=OLW_S, fx=True,
          shadow=False)
    for i, (du, dz, sc_) in enumerate(((-1.55, 3.1, 1.0), (1.5, 3.45, 0.85), (0.15, 4.15, 0.7))):
        p = Vector((kc[0], kc[1], 0)) + R_SCR * du
        crystal(f"schwebe{i}", (p.x, p.y, dz), 0.13 * sc_, 0.22 * sc_, 0.36 * sc_, tilt=(0, 18 * (1 - 2 * (i % 2)), 0),
                fx=True, shadow=False)
    rd_tower("eckturm", (x1, y0), 0.3, P, 1.75, "stone", roof="roof", roof_h=0.72, rows=2, tip="glass_m",
             win="glass_m")
    rd_tower("eckturm2", (x0, y1), 0.3, P, 1.75, "stone", roof="roof", roof_h=0.72, rows=2, tip="glass_m",
             win="glass_m")
    flag("fahne1", (1.45, -1.45, P), 1.0, L=0.42, H=0.26, pole="iron")
    flag("fahne2", (-1.45, 1.45, P), 1.0, L=0.42, H=0.26, pole="iron")


def level_5():
    """Legendaer: weisse Burg mit Gold, vier Ecktuerme, Kronen-Bergfried, kleine Goldfluegel."""
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)
    P = plinth(s=3.44, h=0.22, tiers=2, trim="gold", side="stone_d")
    x0, x1, y0, y1 = -1.1, 1.1, -1.1, 1.1
    zt = hall("halle", x0, x1, y0, y1, P, 1.25, "stone", base="stone_d", trim="gold")
    door('x', x1, 0.0, P + 0.2, 0.62, 0.86, wood="roof", frame="gold", band="gold")
    for u in (-0.6, 0.6):
        window('x', x1, u, P + 0.74, 0.26, 0.48, frame="gold", arch=True, cross=False, name=f"hx{u:.1f}")
        window('y', y1, u, P + 0.74, 0.26, 0.48, frame="gold", arch=True, cross=False, name=f"hy{u:.1f}")
    hip_roof("dach", (0, 0, zt - 0.04), x1 - x0, y1 - y0, 0.62, "roof", ridge=0.3, over=0.14, rows=2)
    for nm, (tx, ty) in (("et1", (x1, y0)), ("et2", (x0, y1)), ("et4", (x0, y0))):
        rd_tower(nm, (tx, ty), 0.34, P, 1.9, "stone", roof="roof", roof_h=0.9, rows=2, band="gold", tip="gold",
                 win="glass" if nm != "et4" else None)
    banner_wall('x', x1, -0.15, zt - 0.12, w=0.3, h=0.6, name="ban1")
    banner_wall('y', y1, -0.15, zt - 0.12, w=0.3, h=0.6, name="ban2")
    kc = (-0.15, -0.15); ks = 0.96
    kt = sq_tower("bergfried", kc, ks, zt - 0.4, 2.45, "stone", roof=None, trim="gold")
    for face, plane, u in (('x', kc[0] + ks / 2, kc[1]), ('y', kc[1] + ks / 2, kc[0])):
        window(face, plane, u, kt - 0.62, 0.26, 0.5, frame="gold", arch=True, cross=False, name="bf" + face)
        window(face, plane, u, kt - 1.45, 0.2, 0.34, frame="gold", arch=True, cross=False, name="bf2" + face)
    # Koenigskrone: achteckiger Goldreif mit Zacken und Edelsteinen, darin blaue Kuppel
    cz = kt
    lathe("kronreif", (kc[0], kc[1], cz), [(0.66, 0.0), (0.72, 0.1), (0.72, 0.3), (0.64, 0.34)], "gold", n=8,
          a0=math.pi / 8, smooth=False, olw=OLW)
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        px, py = kc[0] + 0.66 * math.cos(a), kc[1] + 0.66 * math.sin(a)
        lathe(f"kronzacke{k}", (px, py, cz + 0.3), [(0.1, 0.0), (0.0, 0.34)], "gold", n=6, smooth=False, olw=OLW_S)
        sphere(f"kronperle{k}", (px, py, cz + 0.66), 0.055, "gold", seg=10, olw=OLW_S)
        sphere(f"kronstein{k}", (kc[0] + 0.73 * math.cos(a), kc[1] + 0.73 * math.sin(a), cz + 0.18), 0.06,
               "flag" if k % 2 else "crystal", seg=10, olw=OLW_S, shadow=False)
    prof = [(0.6, 0.0)] + [(0.6 * math.cos(math.radians(a)), 0.72 * math.sin(math.radians(a)))
                           for a in range(15, 91, 15)]
    lathe("kronkuppel", (kc[0], kc[1], cz + 0.22), prof, "roof", n=24, olw=OLW)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        lathe(f"kronbuegel{k}", (kc[0], kc[1], cz + 0.22), [(0.62 * math.cos(math.radians(t)) + 0.0,
              0.74 * math.sin(math.radians(t))) for t in range(0, 91, 15)][:-1] + [(0.0, 0.74)], "gold", n=3,
              a0=a, smooth=False, olw=None)
    top = cz + 0.22 + 0.74
    sphere("reichsapfel", (kc[0], kc[1], top + 0.1), 0.12, "gold", seg=14, olw=OLW_S)
    cyl("kreuz_v", (kc[0], kc[1], top + 0.18), 0.03, 0.32, "gold", n=8, olw=OLW_S)
    cam_prism("stern", (kc[0], kc[1], top + 0.56), star_pts(0.2, 0.08, 4, 90), 0.06, "gold", olw=OLW_S,
              shadow=False)
    flag("fahne1", (1.45, -1.45, P), 0.95, L=0.4, H=0.24, pole="gold")
    flag("fahne2", (-1.45, 1.45, P), 0.95, L=0.4, H=0.24, pole="gold")


def level_6():
    """Himmel: Marmorburg, schwebender Turm ueber Lichtsaeule, Wolken, Himmelsinseln."""
    P = plinth(s=3.44, h=0.22, tiers=2, trim="gold", side="stone_d", top="pave", curb="marble")
    x0, x1, y0, y1 = -1.1, 1.1, -1.1, 1.1
    zt = hall("halle", x0, x1, y0, y1, P, 1.2, "marble", base="stone_d", trim="gold")
    door('x', x1, 0.0, P + 0.2, 0.62, 0.84, wood="roof", frame="gold", band="gold")
    for u in (-0.62, 0.62):
        window('x', x1, u, P + 0.72, 0.26, 0.46, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}")
        window('y', y1, u, P + 0.72, 0.26, 0.46, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}")
    hip_roof("dach", (0, 0, zt - 0.04), x1 - x0, y1 - y0, 0.55, "roof", ridge=0.3, over=0.14, rows=2)
    kc = (-0.15, -0.15)
    kt = rd_tower("turm", kc, 0.6, zt - 0.4, 1.05, "marble", roof=None, band="gold", win="glass_m")
    cyl("turm_kappe", (kc[0], kc[1], kt), 0.66, 0.08, "gold", n=20, olw=OLW_S)
    cyl("lichtsaeule", (kc[0], kc[1], kt + 0.08), 0.2, 0.62, "glass_m", n=16, olw=OLW_S, shadow=False)
    fz = kt + 0.62
    lathe("schwebe_fuss", (kc[0], kc[1], fz - 0.3), [(0.0, 0.0), (0.42, 0.28), (0.52, 0.34)], "gold", n=20, olw=OLW)
    ft = rd_tower("schwebeturm", kc, 0.5, fz + 0.04, 0.82, "marble", roof=None, band="gold", win="glass_m")
    cone_roof("schwebe_dach", (kc[0], kc[1], ft - 0.04), 0.66, HMAX[6] - ft - 0.04 - 0.28, "roof", rows=3, n=20,
              tip="gold")
    for i, (du, dz, s_) in enumerate(((-0.95, kt + 0.72, 0.6), (0.98, kt + 0.55, 0.56))):
        p = Vector((kc[0], kc[1], dz)) + R_SCR * du + TO_CAM * 0.35
        cloud(f"wolke{i}", p, s_, seed=i + 3, puffs=4)
    for side, nm in ((-1, "insel_l"), (1, "insel_r")):
        p = Vector((kc[0], kc[1], 0)) + R_SCR * (side * 2.1) - TO_CAM * 0.2
        iz = 2.55 if side < 0 else 2.95
        island(nm, (p.x, p.y, iz), r=0.36)
        rd_tower(nm + "_turm", (p.x, p.y), 0.16, iz + 0.04, 0.42, "marble", roof="roof", roof_h=0.42, rows=1,
                 tip="gold")
        for o in bpy.context.scene.objects:
            if o.name.startswith(nm):
                o["fx"] = 1


def level_7():
    """Sturm: dunkle Schieferburg, Blitzturm mit Gewitterwolke, Blitze."""
    PAL["stone"] = ("#8E97B5", (0.60, 0.62, 0.86), 0, False)
    PAL["stone_d"] = ("#5E6684", (0.62, 0.62, 0.86), 0, False)
    PAL["pave"] = ("#9AA0B2", (0.62, 0.62, 0.86), 0, False)
    PAL["roof"] = ("#24448E", (0.50, 0.55, 0.82), 0, False)
    PAL["roof_l"] = ("#3D66B8", (0.50, 0.55, 0.82), 0, False)
    PAL["cloud"] = ("#A9B2CC", (0.62, 0.66, 0.90), 0, False)
    P = plinth(s=3.44, h=0.22, tiers=2, side="stone_d", curb="stone")
    x0, x1, y0, y1 = -1.15, 1.05, -1.15, 1.05
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 1.25, "stone", base="stone_d", trim="steel")
    crenels_rect("zinne", (cx, cy), x1 - x0 + 0.08, y1 - y0 + 0.08, zt, "stone")
    door('x', x1, cy, P + 0.2, 0.62, 0.84, wood="iron", frame="steel", band="steel")
    for u in (y0 + 0.4, y1 - 0.4):
        window('x', x1, u, P + 0.76, 0.26, 0.48, frame="steel", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}")
    for u in (x0 + 0.45, x1 - 0.45):
        window('y', y1, u, P + 0.76, 0.26, 0.48, frame="steel", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}")
    bricks('x', x1, y0 + 0.1, y1 - 0.1, P + 0.28, zt - 0.15, seed=71, n=8, avoid=[(cy - 0.42, cy + 0.42, P, P + 1.05)])
    bricks('y', y1, x0 + 0.1, x1 - 0.1, P + 0.28, zt - 0.15, seed=72, n=7)
    kc = (-0.32, -0.32); ks = 0.9
    kt = sq_tower("blitzturm", kc, ks, P, 3.75, "stone", roof=None, trim="steel")
    bricks('x', kc[0] + ks / 2, kc[1] - ks / 2 + 0.1, kc[1] + ks / 2 - 0.1, zt + 0.3, kt - 0.9, seed=73, n=6)
    bricks('y', kc[1] + ks / 2, kc[0] - ks / 2 + 0.1, kc[0] + ks / 2 - 0.1, zt + 0.3, kt - 0.9, seed=74, n=5)
    for face, plane, u in (('x', kc[0] + ks / 2, kc[1]), ('y', kc[1] + ks / 2, kc[0])):
        window(face, plane, u, kt - 0.55, 0.24, 0.5, frame="steel", glass="glass_m", arch=True, cross=False,
               name="bt" + face)
    cone_roof("bt_dach", (kc[0], kc[1], kt - 0.04), (ks / 2 + 0.14) * math.sqrt(2), 1.25, "roof", rows=3, n=4,
              a0=math.pi / 4)
    rod = kt - 0.04 + 1.15
    cyl("blitzstab", (kc[0], kc[1], rod), 0.035, 0.62, "steel", n=8, olw=OLW_S)
    sphere("blitzkugel", (kc[0], kc[1], rod + 0.66), 0.1, "glass_m", seg=14, olw=OLW_S, shadow=False)
    cz = rod + 0.45
    for i, du in enumerate((-0.75, 0.75)):
        p = Vector((kc[0], kc[1], cz + 0.12 * i)) + R_SCR * du - TO_CAM * 0.2
        cloud(f"gewitter{i}", p, 0.7, seed=11 + i)
    for side in (-1, 1):
        tx, ty = (x1, y0) if side < 0 else (x0, y1)
        t2 = rd_tower(f"seitenturm{side}", (tx, ty), 0.3, P, 1.95, "stone", roof="roof", roof_h=0.72, rows=2,
                      tip="steel", win="glass_m")
        p = Vector((kc[0], kc[1], cz - 0.2)) + R_SCR * (side * 0.95) + TO_CAM * 0.6
        bolt(f"blitz{side}", (p.x, p.y, p.z), s=1.05, flip=side)


def level_8():
    """Sonne: Sandstein-Palast, goldene Zwiebelkuppeln, Sonnenscheibe."""
    PAL["stone"] = ("#F3E3C4", (0.70, 0.62, 0.84), 0, False)
    PAL["pave"] = ("#E2CFA8", (0.66, 0.60, 0.84), 0, False)
    PAL["sun"] = ("#FFB347", (0.80, 0.62, 0.70), 0, False)
    P = plinth(s=3.44, h=0.22, tiers=2, trim="gold", side="stone_d", curb="stone")
    x0, x1, y0, y1 = -1.1, 1.1, -1.1, 1.1
    zt = hall("palast", x0, x1, y0, y1, P, 1.22, "stone", base="stone_d", trim="gold")
    crenels_rect("brustwehr", (0, 0), x1 - x0 + 0.08, y1 - y0 + 0.08, zt, "stone", mer=0.14, gap=0.12, h=0.18)
    door('x', x1, 0.0, P + 0.2, 0.66, 0.88, wood="roof", frame="gold", band="gold")
    for u in (-0.62, 0.62):
        window('x', x1, u, P + 0.74, 0.28, 0.5, frame="gold", arch=True, cross=False, name=f"hx{u:.1f}")
        window('y', y1, u, P + 0.74, 0.28, 0.5, frame="gold", arch=True, cross=False, name=f"hy{u:.1f}")
    kc = (-0.12, -0.12)
    dt = rd_tower("trommel", kc, 0.66, zt - 0.3, 2.0, "roof", roof=None, band="gold", win="glass", n=24)
    cyl("trommel_kranz", (kc[0], kc[1], dt), 0.72, 0.1, "gold", n=24, olw=OLW_S)
    sun_disc("sonne", Vector((kc[0], kc[1], dt + 1.25)) - TO_CAM * 0.85, 0.98)
    onion("kuppel", (kc[0], kc[1], dt + 0.08), 0.84, 2.05, m="gold", tip=True)
    for side in (-1, 1):
        tx, ty = (x1, y0) if side < 0 else (x0, y1)
        t2 = rd_tower(f"minarett{side}", (tx, ty), 0.24, P, 2.0, "stone", roof=None, band="gold", win="glass")
        cyl(f"minarett{side}_kranz", (tx, ty, t2), 0.3, 0.08, "gold", n=16, olw=OLW_S)
        onion(f"minarett{side}_kuppel", (tx, ty, t2 + 0.06), 0.3, 0.68, m="roof", tip=True)
    flag("fahne", (1.45, -1.45, P), 1.0, L=0.42, H=0.26, pole="gold")


def level_9():
    """Kosmos: Sternenkuppel, Armillarsphaere, Mondsichel, Sterntuerme."""
    PAL["stone"] = ("#ECE7F6", (0.68, 0.64, 0.92), 0, False)
    PAL["stone_d"] = ("#9C93B8", (0.66, 0.62, 0.90), 0, False)
    PAL["pave"] = ("#D3CBE6", (0.66, 0.62, 0.90), 0, False)
    PAL["dome"] = ("#4B3FA8", (0.56, 0.52, 0.86), 0, False)
    PAL["roof"] = ("#2F5BC0", (0.50, 0.55, 0.84), 0, False)
    PAL["moon"] = ("#FFF0B8", (0.80, 0.74, 0.86), 0, False)
    PAL["planet"] = ("#5DA8FF", (0.52, 0.60, 0.90), 0, False)
    P = plinth(s=3.44, h=0.22, tiers=2, trim="gold", side="stone_d", curb="stone")
    x0, x1, y0, y1 = -1.1, 1.1, -1.1, 1.1
    zt = hall("halle", x0, x1, y0, y1, P, 1.2, "stone", base="stone_d", trim="gold")
    door('x', x1, 0.0, P + 0.2, 0.62, 0.86, wood="dome", frame="gold", band="gold")
    for u in (-0.62, 0.62):
        window('x', x1, u, P + 0.72, 0.26, 0.48, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}")
        window('y', y1, u, P + 0.72, 0.26, 0.48, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}")
    hip_roof("dach", (0, 0, zt - 0.04), x1 - x0, y1 - y0, 0.5, "roof", ridge=0.3, over=0.14, rows=2)
    kc = (-0.15, -0.15)
    dt = rd_tower("trommel", kc, 0.72, zt - 0.3, 2.3, "stone", roof=None, band="gold", win="glass_m", n=24)
    prof = [(0.8, 0.0)] + [(0.8 * math.cos(math.radians(a)), 0.98 * math.sin(math.radians(a)))
                           for a in range(10, 91, 10)]
    lathe("kuppel", (kc[0], kc[1], dt), prof, "dome", n=28, olw=OLW)
    for k in range(7):
        a = math.radians(-30 + 22 * k); el = math.radians(28 + 18 * (k % 3))
        p = Vector((kc[0] + 0.82 * math.cos(el) * math.cos(a + math.pi / 4),
                    kc[1] + 0.82 * math.cos(el) * math.sin(a + math.pi / 4), dt + 0.88 * math.sin(el)))
        cam_prism(f"kuppelstern{k}", p, star_pts(0.09, 0.035, 4, 90), 0.03, "gold", olw=None, shadow=False)
    cyl("laterne", (kc[0], kc[1], dt + 0.9), 0.14, 0.24, "gold", n=12, olw=OLW_S)
    pz = dt + 1.78
    sphere("planet", (kc[0], kc[1], pz), 0.27, "planet", seg=20, olw=OLW, fx=True)
    torus("ring1", (kc[0], kc[1], pz), 0.52, 0.03, "gold", rot=(70, 0, 45), olw=OLW_S, fx=True, shadow=False)
    torus("ring2", (kc[0], kc[1], pz), 0.5, 0.03, "gold", rot=(70, 0, -45), olw=OLW_S, fx=True, shadow=False)
    torus("ring3", (kc[0], kc[1], pz), 0.46, 0.025, "gold", rot=(12, 0, 0), olw=OLW_S, fx=True, shadow=False)
    cyl("armillar_stab", (kc[0], kc[1], dt + 1.1), 0.03, 0.45, "gold", n=8, olw=OLW_S)
    mc = Vector((kc[0], kc[1], dt + 2.3)) - TO_CAM * 0.7 + R_SCR * 1.02
    crescent("mond", mc, 0.56)
    for side in (-1, 1):
        tx, ty = (x1, y0) if side < 0 else (x0, y1)
        t2 = rd_tower(f"sternturm{side}", (tx, ty), 0.28, P, 1.95, "stone", roof="dome", roof_h=0.95, rows=3,
                      band="gold", tip=None, win="glass_m")
        cam_prism(f"sternturm{side}_stern", (tx, ty, t2 + 1.06), star_pts(0.17, 0.06, 4, 90), 0.05, "gold",
                  olw=OLW_S, shadow=False)


def level_10():
    """Goettlich: Marmor-Kathedralburg, Kristallkrone, Heiligenschein, grosse Fluegel."""
    PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)
    P = plinth(s=3.44, h=0.24, tiers=2, trim="gold", side="stone_d", curb="marble", top="pave")
    x0, x1, y0, y1 = -1.05, 1.05, -1.05, 1.05
    zt = hall("halle", x0, x1, y0, y1, P, 1.2, "marble", base="stone_d", trim="gold")
    door('x', x1, 0.0, P + 0.2, 0.64, 0.88, wood="roof", frame="gold", band="gold")
    for u in (-0.6, 0.6):
        window('x', x1, u, P + 0.72, 0.26, 0.48, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}")
        window('y', y1, u, P + 0.72, 0.26, 0.48, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}")
    hip_roof("dach", (0, 0, zt - 0.04), x1 - x0, y1 - y0, 0.5, "roof", ridge=0.3, over=0.14, rows=2)
    for nm, (tx, ty) in (("et1", (x1, y0)), ("et2", (x0, y1)), ("et4", (x0, y0))):
        rd_tower(nm, (tx, ty), 0.32, P, 1.9, "marble", roof="roof", roof_h=0.9, rows=2, band="gold", tip="gold",
                 win="glass_m" if nm != "et4" else None)
    kc = (-0.15, -0.15)
    for side in (-1, 1):
        p = Vector((kc[0], kc[1], zt + 1.75)) + R_SCR * (side * 0.55) - TO_CAM * 0.55
        wing(f"fluegel{side}", p, side, span=1.75, n=7, m="white", edge="gold")
    kt = rd_tower("bergfried", kc, 0.64, zt - 0.4, 1.95, "marble", roof=None, band="gold", win="glass_m", n=24)
    cyl("bf_ring", (kc[0], kc[1], kt - 0.95), 0.68, 0.08, "gold", n=24, olw=OLW_S)
    cone_roof("bf_dach", (kc[0], kc[1], kt - 0.04), 0.8, 1.05, "roof", rows=3, n=24)
    ct = kt - 0.04 + 1.0
    for k in range(6):
        a = 2 * math.pi * k / 6
        crystal(f"krone{k}", (kc[0] + 0.24 * math.cos(a), kc[1] + 0.24 * math.sin(a), ct + 0.12), 0.08, 0.08, 0.36,
                tilt=(18 * math.sin(a), -18 * math.cos(a), 0), shadow=False)
    crystal("hauptkristall", (kc[0], kc[1], ct + 0.3), 0.17, 0.2, HMAX[10] - (ct + 0.3) - 0.02, shadow=False)
    torus("heiligenschein", (kc[0], kc[1], ct + 0.95), 0.62, 0.05, "gold", rot=(18, -12, 0), olw=OLW_S,
          shadow=False, fx=True)
    flag("fahne1", (1.45, -0.95, P), 0.95, L=0.4, H=0.24, pole="gold")
    flag("fahne2", (-0.95, 1.45, P), 0.95, L=0.4, H=0.24, pole="gold")


LEVEL_FN = {1: level_1, 2: level_2, 3: level_3, 4: level_4, 5: level_5, 6: level_6, 7: level_7, 8: level_8,
            9: level_9, 10: level_10}


# ---------------------------------------------------------------- Lauf
os.makedirs(OUT, exist_ok=True)
for L in LEVELS:
    setup_scene()
    PAL.clear(); PAL.update(BASE_PAL)
    LEVEL_FN[L]()
    check_budget(L)
    add_outlines()
    p = os.path.join(OUT, f"menschen_town-hall_l{L:02d}_{TAG}.png")
    render(L, p)
    print("DONE", p)
