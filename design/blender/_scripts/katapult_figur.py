# -*- coding: utf-8 -*-
"""KATAPULT (Menschen-Koenigreich, Einheit `catapult`) - Referenz-Figur (Anime-Look, ART_STYLE).

Fahrbares Katapult mit zwei Bedienern. Die Maenner baut katapult_bediener.py (gleicher Koerper-
Baukasten wie alle Einheiten), dieses Skript setzt sie neben die Maschine und macht Look und Bilder.
  * MASCHINE koenigsblau gestrichener Rahmen mit Goldkanten, blauer Schutzschild mit Goldstern vorn,
    vier Speichenraeder mit Stahlreifen, Seilbuendel mit Goldscheiben, Wurfarm mit Steinkugel im
    Loeffel, Prallbalken mit blauem Polster, Spannwinde hinten
  * LADER (Brasilianer) mit Steinkugel in der Trage, MEISTER (Araber) mit Ausloesehammer

Aufruf:
  blender -b --factory-startup --python katapult_figur.py -- <outdir> [stage] [res=<px>] [soft]
  stage: asserts | gesicht | rund | sheet
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix, Euler, Quaternion
from mathutils.bvhtree import BVHTree
HIER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HIER)
import cartoon_parts as cp

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, stage = argv[0], argv[1] if len(argv) >= 2 else "rund"
SOFT = "soft" in argv[2:]
RES = next((int(a.split("=", 1)[1]) for a in argv[2:] if a.startswith("res=")), 768)
ANIME = True
os.makedirs(OUT, exist_ok=True)


def must(cond, msg):
    if not cond:
        if SOFT:
            print("WARNUNG (soft):", msg)
        else:
            raise AssertionError(msg)


bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

# === BEDIENER =================================================================
# Kuerzel, Rolle, Standort (x, y), Drehung in Grad (+ = nach links)
# Bewegungen (katapult_geruest.py) reichen Werte ueber BEW, HALTUNGEN und NACH_MANN herein; ohne sie entsteht die Referenz-Haltung
BEW = globals().get("BEWEGUNG", {})
LEUTE = (("a_", "lader", (-1.64, -1.00), 0.0), ("b_", "meister", (1.64, 0.08), 0.0))
MANN = {}
with open(os.path.join(HIER, "katapult_bediener.py"), encoding="utf-8") as f_:
    _bed = compile(f_.read(), "katapult_bediener.py", "exec")
for kz, wer, (x_, y_), dreh in LEUTE:
    vorher = {o.name for o in bpy.data.objects}; mats = {m.name for m in bpy.data.materials}
    g = {"__name__": "bediener", "WER": wer, "HALTUNG": globals().get("HALTUNGEN", {}).get(kz, {})}
    exec(_bed, g)
    bpy.context.view_layer.update()
    W_ = Matrix.Translation((x_, y_, 0.0)) @ Matrix.Rotation(math.radians(dreh), 4, 'Z')
    if "NACH_MANN" in globals():
        NACH_MANN(kz, g, [o for o in bpy.data.objects if o.name not in vorher]); W_ = Matrix.Identity(4)
    for o in [o for o in bpy.data.objects if o.name not in vorher]:
        o.matrix_world = W_ @ o.matrix_world; o["teil"] = o.name.split(".")[0]; o["wer"] = kz; o.name = kz + o.name
    for m in [m for m in bpy.data.materials if m.name not in mats]:
        m["basis"] = m.name.split(".")[0]; m["wer"] = kz; m.name = kz + m["basis"]
    MANN[kz] = g; M = g["M"]
netz, stern, uv_sphere, ring, steinkugel = (MANN["b_"][k] for k in ("netz", "stern", "uv_sphere", "ring", "steinkugel"))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
_vor_maschine = {o.name for o in bpy.data.objects}

# === MASCHINE =================================================================
BX, HOLM_Z, HOLM_H = 0.56, 0.66, 0.40              # halbe Spur der Holme, Mitte und Hoehe der Seitenwangen
RAD_R, RAD_X, RAD_Y = 0.46, 0.80, (1.02, -1.42)
DREH = Vector((0.0, -0.10, 0.80))                  # Drehpunkt des Wurfarms im Seilbuendel
ARM_L, ARM_W = 2.30, BEW.get("arm", 25.0)                          # Laenge, Winkel ueber der Waagrechten nach hinten


def klotz(name, m, groesse, material, fase=0.035):
    """Balken mit gerundeten Kanten; m = Lage (Matrix), groesse = (x, y, z)."""
    bpy.ops.mesh.primitive_cube_add(size=1.0); o = bpy.context.active_object; o.name = name
    o.data.transform(Matrix.Diagonal((*groesse, 1.0))); o.data.materials.append(material)
    b = o.modifiers.new("b", 'BEVEL'); b.width = min(fase, min(groesse) * 0.45); b.segments = 3
    bpy.ops.object.modifier_apply(modifier="b"); bpy.ops.object.shade_smooth()
    n_ = o.modifiers.new("n", 'WEIGHTED_NORMAL'); n_.keep_sharp = False; bpy.ops.object.modifier_apply(modifier="n")
    o.matrix_world = m
    return o


def balken(name, p, q, breite, hoehe, material, quer=X, fase=0.030):
    """Balken von p nach q; quer = Richtung der Breite."""
    p, q = Vector(p), Vector(q); l_ = (q - p); t = l_.normalized(); b = (quer - t * quer.dot(t)).normalized(); h = t.cross(b)
    m = Matrix((b, t, h)).transposed().to_4x4(); m.translation = (p + q) / 2
    return klotz(name, m, (breite, l_.length, hoehe), material, fase)


def rad(name, c, sx):
    """Speichenrad: Holzfelge, Stahlreifen, sechs Speichen, Goldnabe."""
    c = Vector(c)
    ring(name + "_felge", c, RAD_R - 0.105, 0.062, M["WOOD"], Y, Z, n=48)
    n = 64; rows = []
    for q, r in ((-0.075, RAD_R - 0.055), (-0.075, RAD_R - 0.008), (-0.050, RAD_R), (0.050, RAD_R), (0.075, RAD_R - 0.008), (0.075, RAD_R - 0.055), (-0.075, RAD_R - 0.055)):
        rows.append([c + X * q + (Y * math.cos(2 * math.pi * k / n) + Z * math.sin(2 * math.pi * k / n)) * r for k in range(n)])
    netz(name + "_reifen", rows, M["STEEL"], closed=True)
    for j in range(6):
        a = math.pi * j / 3 + 0.26 - BEW.get("rad", 0.0); d_ = Y * math.cos(a) + Z * math.sin(a)
        cp.tube([(c + d_ * 0.06, 0.052), (c + d_ * 0.20, 0.044), (c + d_ * (RAD_R - 0.10), 0.050)], f"{name}_speiche{j}", M["WOOD"], bevres=6)
    cp.tube([(c - X * 0.10, 0.120), (c + X * (sx * 0.085), 0.120), (c + X * (sx * 0.130), 0.092)], name + "_nabe", M["GOLD"], bevres=10)


for sx, sd in ((1, "R"), (-1, "L")):
    # Seitenwange: blau gestrichenes Brett mit Goldkanten oben und unten, Stahlbeschlag an den Enden
    klotz(f"wange_{sd}", Matrix.Translation((sx * BX, -0.22, HOLM_Z)), (0.150, 3.30, HOLM_H), M["BLUE"], 0.045)
    for j, z in enumerate((HOLM_Z + HOLM_H / 2 - 0.028, HOLM_Z - HOLM_H / 2 + 0.028)):
        klotz(f"wange_gold_{sd}{j}", Matrix.Translation((sx * BX, -0.22, z)), (0.176, 3.22, 0.052), M["GOLD"], 0.018)
    for j, y in enumerate((1.36, -1.80)):
        klotz(f"wange_stahl_{sd}{j}", Matrix.Translation((sx * BX, y, HOLM_Z)), (0.190, 0.150, HOLM_H + 0.045), M["STEEL"], 0.030)
    for j, y in enumerate(RAD_Y):
        rad(f"rad_{sd}{j}", (sx * RAD_X, y, RAD_R), sx)
    # Staender mit Strebe nach vorn und hinten
    balken(f"staender_{sd}", (sx * BX, 0.34, 0.60), (sx * BX, 0.34, 2.02), 0.150, 0.215, M["BLUE"], fase=0.040)
    balken(f"strebe_v_{sd}", (sx * BX, 1.16, 0.80), (sx * BX, 0.42, 1.72), 0.110, 0.130, M["WOOD"])
    balken(f"strebe_h_{sd}", (sx * BX, -0.62, 0.80), (sx * BX, 0.25, 1.62), 0.110, 0.130, M["WOOD"])
    for j, z in enumerate((1.02, 1.66)):
        klotz(f"staender_band_{sd}{j}", Matrix.Translation((sx * BX, 0.34, z)), (0.182, 0.250, 0.075), M["GOLD"], 0.018)
    uv_sphere(f"staender_knauf_{sd}", (sx * BX, 0.34, 2.17), (0.095, 0.095, 0.105), M["GOLD"], segs=32, rings=20)
    klotz(f"staender_kappe_{sd}", Matrix.Translation((sx * BX, 0.34, 2.055)), (0.200, 0.265, 0.080), M["STEEL"], 0.022)
    # Spannscheibe des Seilbuendels
    cp.tube([(Vector((sx * (BX + 0.070), DREH.y, DREH.z)), 0.215), (Vector((sx * (BX + 0.115), DREH.y, DREH.z)), 0.215)], f"scheibe_{sd}", M["STEEL"], bevres=12)
    cp.tube([(Vector((sx * (BX + 0.100), DREH.y, DREH.z)), 0.120), (Vector((sx * (BX + 0.160), DREH.y, DREH.z)), 0.105)], f"scheibe_gold_{sd}", M["GOLD"], bevres=10)
# Prallbalken: Holzbalken, blaues Lederpolster mit Goldringen
balken("prallbalken", (-0.74, 0.34, 1.86), (0.74, 0.34, 1.86), 0.150, 0.150, M["WOOD"], quer=Y)
cp.tube([(Vector((x, 0.30, 1.86)), r) for x, r in ((-0.420, 0.120), (-0.380, 0.158), (-0.12, 0.168), (0.12, 0.168), (0.380, 0.158), (0.420, 0.120))], "polster", M["BLUE"], bevres=12)
for x in (-0.400, 0.0, 0.400):
    ring("polster_ring", Vector((x, 0.30, 1.86)), 0.163, 0.024, M["GOLD"], Y, Z)
# Querbalken, Achsen
for j, y in enumerate((1.30, -0.95, -1.74)):
    balken(f"quer_{j}", (-BX, y, HOLM_Z), (BX, y, HOLM_Z), 0.150, 0.170, M["WOOD"], quer=Y)
for j, y in enumerate(RAD_Y):
    cp.rod(Vector((-RAD_X, y, RAD_R)), Vector((RAD_X, y, RAD_R)), 0.055, M["STEEL_D"], f"achse_{j}", verts=20)
# Seilbuendel: gedrehte Straenge quer durch den Rahmen
for j in range(5):
    cp.tube([(DREH + X * (-0.50 + i / 24) + (Y * math.cos(2 * math.pi * j / 5 + 3.4 * (i / 24 - 0.5)) + Z * math.sin(2 * math.pi * j / 5 + 3.4 * (i / 24 - 0.5))) * 0.092, 0.072) for i in range(25)], f"buendel_{j}", M["SEIL"], bevres=8)

# --- Wurfarm (dreht um DREH), federt um `bieg` durch ----------------------------
BIEG = BEW.get("bieg", 0.0)


def arm_pt(q):
    return DREH + AD * q + AN * (BIEG * (max(0.0, q) / ARM_L) ** 2)


_a = math.radians(ARM_W); AD = Vector((0, -math.cos(_a), math.sin(_a))); AN = Vector((0, math.sin(_a), math.cos(_a)))    # laengs, nach oben
cp.tube([(arm_pt(q), r) for q, r in ((-0.30, 0.098), (0.0, 0.112), (0.50, 0.108), (1.10, 0.092), (ARM_L - 0.30, 0.080))], "arm_balken", M["WOOD"], bevres=12)
uv_sphere("arm_fuss", DREH - AD * 0.31, (0.115, 0.115, 0.115), M["STEEL"], segs=32, rings=20)
for q, r in ((0.42, 0.118), (0.86, 0.108), (1.30, 0.098)):
    ring("arm_band", arm_pt(q), r, 0.030, M["STEEL"], X, AN)
_ad, _an0 = AD, AN                                 # am Loeffel zeigt der gebogene Arm in eine etwas andere Richtung
if BIEG:
    AD = (AD + AN * (2 * BIEG / ARM_L)).normalized(); AN = X.cross(AD) * (1 if X.cross(AD).dot(AN) > 0 else -1)
LO = arm_pt(ARM_L - 0.02) + AN * 0.150; LR = 0.365           # Loeffel: offene Schale, Goldrand
_rows = [[LO + (X * math.cos(2 * math.pi * k / 56) + AD * math.sin(2 * math.pi * k / 56)) * (LR * math.sin(f)) - AN * (LR * 0.72 * math.cos(f)) for k in range(56)] for f in [math.radians(3 + 87 * i / 16) for i in range(17)]]
netz("loeffel", _rows, M["BLUE"], closed=True, dicke=0.040)
ring("loeffel_rand", LO, LR + 0.004, 0.034, M["GOLD"], X, AD, n=56)
if BEW.get("kugel", True):
    steinkugel("kugel", LO + AN * 0.060, 0.292, 1.1)
AD, AN = _ad, _an0

# --- Spannwinde hinten: Trommel, Kurbelraeder, Seil zum Arm --------------------
WI = Vector((0.0, -1.50, 1.02))
for sx, sd in ((1, "R"), (-1, "L")):
    balken(f"winde_bock_{sd}", (sx * BX, WI.y, 0.84), (sx * BX, WI.y, 1.16), 0.140, 0.230, M["BLUE"], fase=0.040)
    for j in range(4):
        a = math.pi * j / 2 + 0.55 + math.radians(BEW.get("winde", 0.0)); d_ = Y * math.cos(a) + Z * math.sin(a); c = Vector((sx * (BX + 0.150), WI.y, WI.z))
        cp.tube([(c, 0.036), (c + d_ * 0.300, 0.032)], f"winde_arm_{sd}{j}", M["WOOD"], bevres=6)
        uv_sphere(f"winde_knauf_{sd}{j}", c + d_ * 0.315, (0.050, 0.050, 0.050), M["GOLD"], segs=20, rings=14)
    cp.tube([(Vector((sx * (BX + 0.06), WI.y, WI.z)), 0.085), (Vector((sx * (BX + 0.200), WI.y, WI.z)), 0.085)], f"winde_nabe_{sd}", M["STEEL"], bevres=10)
cp.tube([(WI + X * q, 0.100) for q in (-0.50, 0.0, 0.50)], "winde_trommel", M["WOOD"], bevres=10)
for j in range(5):
    ring(f"winde_seil_{j}", WI + X * (-0.10 + 0.05 * j), 0.112, 0.030, M["SEIL"], Y, Z)
_an = arm_pt(1.46) - AN * 0.085; _wi = WI + Vector((0, 0.02, 0.115)); _hang = BEW.get("hang", 0.0)      # hang: loses Seil haengt durch
cp.tube([(_wi, 0.028), (_an, 0.028)] if _hang < 0.005 else [(_wi.lerp(_an, i / 14) - Z * (_hang * 4 * (i / 14) * (1 - i / 14)), 0.028) for i in range(15)], "winde_zugseil", M["SEIL"], bevres=6)
ring("arm_oese", arm_pt(1.46), 0.104, 0.036, M["SEIL"], X, AN)

# --- Schutzschild vorn: gewoelbte blaue Wand mit Goldrand, Goldstern, Stahlnieten --
SB, SH_, SM, SN = 0.860, 0.560, Vector((0.0, 1.62, 0.985)), Vector((0.0, 0.966, 0.259))
SV = Vector((0, -SN.z, SN.y))                      # nach oben in der Schildflaeche


def schild_pt(x, y, off=0.0):
    """x -1..1 quer, y -1..1 hoch: seitlich nach hinten gewoelbt."""
    return SM + X * (x * SB) + SV * (y * SH_) + SN * (off - 0.150 * x * x)


def schild_rand(n=96):
    """Umriss: Rechteck mit runden Ecken, oben in der Mitte zur Spitze gezogen."""
    r = []
    for i in range(n):
        a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); x = math.copysign(abs(c) ** 0.36, c); y = math.copysign(abs(s) ** 0.36, s)
        r.append((x, y + (0.20 * (1 - abs(x)) ** 1.2 * max(0.0, y))))
    return r


_sr = schild_rand()
netz("schild_wand", [[schild_pt(x * q, y * q) for x, y in _sr] for q in [i / 14 for i in range(15)]], M["BLUE"], closed=True, dicke=0.060)
_r = cp.tube([(schild_pt(x, y), 0.044) for x, y in _sr], "schild_kante", M["GOLD"], bevres=8); _r.data.splines[0].use_cyclic_u = True; _r.data.use_fill_caps = False
stern("schild_stern", lambda x, y: schild_pt(x / SB, y / SH_ + 0.04, 0.046), 0.400, 0.330, M["GOLD"], 0.026)
for sx in (1, -1):
    for y in (0.72, -0.72):
        uv_sphere("schild_niete", schild_pt(sx * 0.80, y, 0.050), (0.048, 0.048, 0.048), M["STEEL"], segs=20, rings=14)
    balken("schild_halter", (sx * BX, 1.30, 0.74), schild_pt(sx * 0.62, -0.30, -0.02), 0.110, 0.120, M["WOOD"])

# gezeichnete Bretterfugen und innere Zierlinie, Holzmaserung, Nieten
M["BLUE_L"] = cp.mat("k_line_blue", tuple(c * 0.30 for c in cp.COL_BLUE), rough=0.9); M["BLUE_L"]["basis"] = "line_blue"; M["BLUE_L"]["wer"] = "k_"
M["WOOD_L"] = cp.mat("k_line_wood", tuple(c * 0.34 for c in cp.COL_WOOD), rough=0.9); M["WOOD_L"]["basis"] = "line_wood"; M["WOOD_L"]["wer"] = "k_"


def strich(name, pts, r, material):
    """Gezeichnete Linie, laeuft an beiden Enden spitz aus."""
    n = len(pts) - 1; cp.tube([(p, r * max(0.18, math.sin(math.pi * (0.04 + 0.92 * i / n))) ** 0.6) for i, p in enumerate(pts)], "linie_" + name, material, bevres=3)


_z = cp.tube([(schild_pt(x * 0.86, y * 0.84, 0.034), 0.014) for x, y in _sr], "schild_zier", M["GOLD"], bevres=5); _z.data.splines[0].use_cyclic_u = True; _z.data.use_fill_caps = False
for x in (-0.52, 0.0, 0.52):                       # Bretterfugen ober- und unterhalb des Sterns
    for y0, y1 in (((-0.78, 0.72) if x else (-0.78, -0.62)),) + ((() if x else ((0.72, 0.92),))):
        strich("schild_fuge", [schild_pt(x, y0 + (y1 - y0) * i / 12, 0.033) for i in range(13)], 0.0095, M["BLUE_L"])
for sx, sd in ((1, "R"), (-1, "L")):
    for y in (0.72, -0.62, -1.02):                 # Fugen in der Seitenwange
        strich("wange_fuge", [Vector((sx * (BX + 0.077), y, HOLM_Z - 0.13 + 0.26 * i / 8)) for i in range(9)], 0.0095, M["BLUE_L"])
    for y in (1.36, -1.80):
        for z in (-0.13, 0.13):
            uv_sphere("wange_niete", Vector((sx * (BX + 0.098), y, HOLM_Z + z)), (0.030, 0.034, 0.034), M["GOLD"], segs=16, rings=10)
    for (y0, z0), (y1, z1), n_ in (((1.16, 0.80), (0.42, 1.72), "v"), ((-0.62, 0.80), (0.25, 1.62), "h")):      # Maserung auf den Streben
        for dq, a_, e_ in ((-0.022, 0.16, 0.62), (0.020, 0.34, 0.88)):
            d_ = Vector((0, y1 - y0, z1 - z0)); q_ = Vector((0, -d_.z, d_.y)).normalized()
            strich("strebe_" + n_, [Vector((sx * (BX + 0.057), y0, z0)) + d_ * (a_ + (e_ - a_) * i / 10) + q_ * (dq + 0.006 * math.sin(i * 1.1)) for i in range(11)], 0.0075, M["WOOD_L"])
for w_, a_, e_ in ((0.0, 0.95, 1.22), (0.55, 1.36, 1.84), (-0.50, 1.50, 1.96), (0.30, 0.50, 0.80), (-0.65, 0.92, 1.24), (1.45, 0.94, 1.22), (-1.45, 1.52, 1.92), (1.40, 1.40, 1.80)):      # Maserung auf dem Wurfarm
    strich("arm_maser", [arm_pt(a_ + (e_ - a_) * i / 10) + (X * math.sin(w_) + AN * math.cos(w_)) * ((0.112 - 0.0150 * (a_ + (e_ - a_) * i / 10)) + 0.001) for i in range(11)], 0.0075, M["WOOD_L"])

# --- Heckbanner: blaues Tuch mit Goldsaum und Stern, haengt am hinteren Querbalken --
def banner_pt(x, y, off=0.0):
    """x -1..1 quer, y 0 oben .. 1 unten, unten zwei Spitzen."""
    t = y * (1.0 - 0.16 * (1 - abs(x))); w = BEW.get("wind")      # wind = (nach hinten, seitlich, Phase): das Tuch weht
    p = Vector((x * 0.470, -1.905 - 0.045 * t - off + 0.018 * math.sin(6.0 * x) * t, 0.900 - 0.620 * t))
    if w:
        p += Vector((w[1] * t * t, -w[0] * t * t - 0.045 * t * (1 + math.sin(3.2 * x + 4.2 * t - w[2])), 0.45 * abs(w[0]) * t * t))
    return p


_bn = netz("banner", [[banner_pt(-1 + 2 * k / 32, i / 24) for k in range(33)] for i in range(25)], M["BLUE"], dicke=0.022); _bn.data.materials.append(M["GOLD"])
for i_, p_ in enumerate(_bn.data.polygons):
    p_.material_index = 1 if i_ // 32 >= 21 else 0
stern("banner_stern", lambda x, y: banner_pt(x / 0.470, 0.40 - y / 0.620, 0.026), 0.165, 0.135, M["GOLD"], 0.016)
balken("banner_stange", (-0.66, -1.890, 0.905), (0.66, -1.890, 0.905), 0.075, 0.075, M["WOOD"], quer=Y)

for o in [o for o in bpy.data.objects if o.name not in _vor_maschine]:
    o["teil"] = o.name.split(".")[0]; o["wer"] = "k_"; o.name = "k_" + o.name

# === MESSUNG + ASSERTS ========================================================
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
_netze = {}


def teile(wer, prefixe=None, ohne=()):
    return [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE') and o.get("wer") in wer
            and (prefixe is None or o["teil"].startswith(prefixe)) and not (ohne and o["teil"].startswith(ohne))]


def netz_von(o):
    if o.name not in _netze:
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        _netze[o.name] = ([o.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear()
    return _netze[o.name]


def punkte(obs):
    return [p for o in obs for p in netz_von(o)[0]]


def baum(obs):
    v, f = [], []
    for o in obs:
        a, b = netz_von(o); n = len(v); v += a; f += [[n + i for i in q] for q in b]
    return BVHTree.FromPolygons(v, f)


def frei(name, A, B, soll=0.01):
    """Abstand zweier Gruppen; meldet die beteiligten Teile."""
    ta, tb = baum(A), baum(B); d_ = 9.0
    if ta.overlap(tb):
        d_ = -1.0
        for a in A:
            t_ = baum([a]); hit = [b["teil"] for b in B if t_.overlap(baum([b]))]
            if hit:
                print(f"  KONTAKT {name}: {a.name} ~ {sorted(set(hit))[:6]}")
    else:
        for q, t_ in ((punkte(A), tb), (punkte(B), ta)):
            d_ = min([d_] + [h[3] for h in (t_.find_nearest(p) for p in q[::3]) if h[0] is not None])
    print(f"FREI {name}: {d_:+.3f} (>= {soll:+.2f})")
    must(d_ >= soll, f"{name} beruehren sich")


WERKZEUG = ("trage", "hammer", "seilrolle", "linie_trage")
T = 0.0
for kz, wer, _o, _d in LEUTE:
    kopf = punkte(teile((kz,), ("kopf",))); haar = punkte(teile((kz,), ("kopf", "haar", "bueschel_scheitel")))
    ganz = punkte(teile((kz,), None, WERKZEUG)); t_ = max(p.z for p in ganz) - min(p.z for p in ganz); kh = max(p.z for p in haar) - min(p.z for p in kopf); T = max(T, t_)
    print(f"FIGUR {wer}: Hoehe {t_:.3f} | Kopf {kh:.3f} -> KOPFHOEHEN {t_ / kh:.2f} (ART_STYLE 2.0-3.0)")
    must(2.0 <= t_ / kh <= 3.0, f"{wer}: Kopfverhaeltnis")
    sohle = {s: min(p.z for p in punkte(teile((kz,), (f"stiefel_sohle_{s}",)))) for s in "RL"}
    print(f"FUESSE {wer}: {sohle['R']:+.3f} {sohle['L']:+.3f} (0)"); must(max(abs(v) for v in sohle.values()) <= 0.01, f"{wer}: Fuss nicht auf dem Boden")
    werk = teile((kz,), WERKZEUG)
    koerper = teile((kz,), None, WERKZEUG + ("hand", "arm_", "armschiene", "linie"))
    frei(f"{wer} Werkzeug-Koerper", [o for o in werk if not o["teil"].startswith("linie")], koerper)
    frei(f"{wer} Haende-Koerper", teile((kz,), ("hand",)), teile((kz,), ("rumpf", "tunika", "rock", "guertel", "bein", "stiefel", "kopf", "platte")))
frei("Lader-Maschine", teile(("a_",), None, ("linie",)), teile(("k_",), None, ("linie",)), 0.02)
frei("Meister-Maschine", teile(("b_",), None, ("linie",)), teile(("k_",), None, ("linie",)), 0.02)
raeder = [min(p.z for p in punkte(teile(("k_",), (f"rad_{s}{j}",)))) for s in "RL" for j in (0, 1)]
print("RAEDER auf dem Boden:", [round(r, 3) for r in raeder]); must(max(abs(r) for r in raeder) <= 0.01, "Rad nicht auf dem Boden")
b_ = baum(teile(("k_",), ("schild", "wange", "quer", "winde_bock", "winde_trommel", "banner"))); frei("Wurfarm-Rahmen", teile(("k_",), ("arm_balken", "loeffel", "kugel")), teile(("k_",), ("wange", "staender", "strebe", "prall", "polster", "winde_bock", "winde_trommel", "banner", "schild")), 0.02)


def blick(az, el=30.0):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))


for kz, wer, _o, _d in LEUTE:                      # Gesicht in allen Vorderansichten frei (ART_STYLE)
    eigen = baum(teile((kz,), ("kopf", "nase", "sklera", "iris")))
    stoert = baum([o for o in teile(("a_", "b_", "k_")) if not (o["wer"] == kz and o["teil"].startswith(("kopf", "nase", "sklera", "iris", "Braue", "wimper", "glanz", "haar", "ohr", "linie", "mund", "lippe", "schnauzer", "bart")))])
    haar_b = baum(teile((kz,), ("haar_locke", "bueschel")) or teile((kz,), ("haar",)))
    for az in (0, 45, 315):
        c = blick(az); r_ = {}
        for nm_, pr in (("Augen", ("sklera", "iris")), ("Brauen", ("Braue",)), ("Mund", ("lippe", "mund_hoehle"))):
            ps = [p for p in punkte(teile((kz,), pr)) if eigen.ray_cast(p + c * 0.004, c)[0] is None]
            r_[nm_] = (sum(stoert.ray_cast(p + c * 0.004, c)[0] is not None for p in ps), sum(haar_b.ray_cast(p + c * 0.004, c)[0] is not None for p in ps), len(ps))
        print(f"GESICHT-FREI {wer} az{az}: " + " | ".join(f"{k} verdeckt {a}, vom Haar {h} von {n}" for k, (a, h, n) in r_.items()))
        must(all(a == 0 for a, h, n in r_.values()) and r_["Augen"][1] == 0 and r_["Brauen"][1] <= 0.2 * max(1, r_["Brauen"][2]), f"{wer}: Gesicht verdeckt (az{az})")
allp = punkte([o for o in teile(("a_", "b_", "k_"))])
print(f"GRUPPE: x {min(p.x for p in allp):.2f}..{max(p.x for p in allp):.2f} y {min(p.y for p in allp):.2f}..{max(p.y for p in allp):.2f} z ..{max(p.z for p in allp):.2f}")
if stage == "asserts":
    print("DONE"); sys.stdout.flush(); os._exit(0)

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


sc = bpy.context.scene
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
        "beard": dict(tint=(0.52, 0.46, 0.58), hi=0.0, rim=0.0, band=True, thr=0.10, bent=True),
        "blue":  dict(tint=(0.50, 0.52, 0.78), hi=0.0, rim=0.22),
        "blue_d": dict(tint=(0.50, 0.52, 0.78), hi=0.0, rim=0.22),
        "leath": dict(tint=(0.56, 0.48, 0.56), hi=0.45, hi_thr=0.70, rim=0.10),
        "leath_d": dict(tint=(0.56, 0.48, 0.56), hi=0.45, hi_thr=0.70, rim=0.10),
        "wood":  dict(tint=(0.56, 0.48, 0.56), hi=0.30, hi_thr=0.75, rim=0.0),
        "steel": dict(tint=(0.60, 0.64, 0.82), hi=0.90, hi_thr=0.50, rim=0.0),
        "steel_matt": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.35),
        "steel_d": dict(tint=(0.60, 0.64, 0.82), hi=0.0, rim=0.0),
        "hair_silber": dict(tint=(0.56, 0.58, 0.70), hi=0.0, rim=0.0, thr=0.10),
        "hair_kurz": dict(tint=(0.62, 0.52, 0.60), hi=0.0, rim=0.0, thr=0.10),
        "hair_hell": dict(tint=(0.52, 0.46, 0.58), hi=0.0, rim=0.0, thr=0.10),
        "stein": dict(tint=(0.56, 0.55, 0.68), hi=0.45, hi_thr=0.70, rim=0.12),
        "seil":  dict(tint=(0.58, 0.48, 0.52), hi=0.0, rim=0.0),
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
            hc = Vector(MANN[mat_["wer"]]["GLANZ"])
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
        iris = {"a_": ((0.46, 0.190, 0.045), (0.170, 0.062, 0.018), (0.040, 0.015, 0.008)),      # warmes Braun
                "b_": ((0.46, 0.400, 0.100), (0.160, 0.150, 0.040), (0.035, 0.036, 0.014))}[mat_["wer"]]     # Haselnuss
        e[0].position, e[0].color = 0.0, (*iris[0], 1)
        e[1].position, e[1].color = 0.38, (*iris[1], 1)
        e3 = e.new(0.78); e3.color = (*iris[2], 1)
        L.new(mr.outputs["Result"], rp.inputs[0])
        em = N.new("ShaderNodeEmission"); L.new(rp.outputs[0], em.inputs["Color"])
        L.new(em.outputs[0], N["Material Output"].inputs["Surface"])

    for m_ in list(bpy.data.materials):
        if not m_.use_nodes or "Principled BSDF" not in m_.node_tree.nodes:
            continue
        if "basis" not in m_:
            continue
        if m_["basis"] == "iris_anime":
            iris_grad(m_)
        elif m_["basis"].startswith(("eye_white", "iris", "line")):
            flat(m_)
        else:
            cel(m_, **CEL.get(m_["basis"], {}))

    # --- Konturen (Inverted Hull): Huelle entlang der Normalen aufgeblasen,
    # Flaechen umgedreht, Rueckseiten-Culling -> sichtbar nur als Rand um
    # Silhouette und vor anderen Teilen. Farbe = dunkler Ton der Lokalfarbe.
    OL_W = 0.016
    OL_K = 1.0
    OL_SMALL = {"sklera": 0.006, "Braue": 0.007, "nase": 0.007, "schnauzer": 0.008, "lippe": 0.005, "ohr": 0.007, "bart": 0.010,
                "haar_locke": 0.009, "haar": 0.010, "bueschel": 0.008, "bruststern": 0.007, "mund_hoehle": 0.005, "schild_stern": 0.009,
                "banner_stern": 0.007, "wange_gold": 0.009, "winde_seil": 0.008, "buendel": 0.009, "trage_wicklung": 0.008, "seilrolle": 0.010}
    OL_SKIP = ("glanz", "iris", "ohr_innen", "nase_ruecken", "wimper", "linie_", "mund_zaehne", "mund_zunge")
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
        if ob.get("teil", ob.name).startswith(("schnauzer", "lippe", "nase", "Braue", "wimper", "sklera", "iris",
                               "glanz", "ohr", "bartlinie", "bueschel", "linie_", "mund_")):
            ob.visible_shadow = False
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE')]:
        # Kopfhaar-Kalotte ohne Huelle: ihr duenner Schalenrand ergibt sonst eine
        # Saegezahn-Kontur am Haaransatz (Pony/Koteletten haben eigene Konturen)
        if ob.get("teil", ob.name).startswith(OL_SKIP) or ob.get("teil") == "haar":
            continue
        w = next((v for k_, v in OL_SMALL.items() if ob.get("teil", ob.name).startswith(k_)), OL_W) * OL_K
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



def achsen(az_deg, el_deg=60):
    e, a = math.radians(el_deg), math.radians(az_deg); C = Vector((math.sin(e) * math.sin(a), math.sin(e) * math.cos(a), math.cos(e)))
    u = Vector((0, 0, 1)).cross(C).normalized(); return C, u, C.cross(u).normalized()


def reihe(ansichten, praefix, rand):
    """Alle Ansichten im selben Massstab und mit gemeinsamer Bodenlinie."""
    m = {}
    for nm_, az in ansichten:
        C, u, w = achsen(az); cu = [p.dot(u) for p in allp]; cw = [p.dot(w) for p in allp]; m[nm_] = (az, C, u, w, min(cu), max(cu), min(cw), max(cw))
    w0, w1 = min(v[6] for v in m.values()), max(v[7] for v in m.values())
    cam_data.ortho_scale = rand * max(w1 - w0, max(v[5] - v[4] for v in m.values())); print(f"ORTHO {praefix}: {cam_data.ortho_scale:.4f}")
    for nm_, (az, C, u, w, u0, u1, _x, _y) in m.items():
        shoot(u * (u0 + u1) / 2 + w * (w0 + w1) / 2 + C * C.dot(Vector((0, 0, 1.2))), 60, az, os.path.join(OUT, f"{praefix}_{nm_}.png"))


sc.render.resolution_x = sc.render.resolution_y = RES
if stage == "sheet":
    reihe((("front", 0), ("threequarter", 315), ("side", 270), ("back", 180)), "sheet", 1.04)
elif stage == "rund":
    reihe(tuple((str(a), a) for a in (45, 135, 225, 315)), "rund", 1.04)
if stage in ("sheet", "gesicht"):
    cam_data.ortho_scale = 1.36
    for kz, wer, (x_, y_), dreh in LEUTE:
        for nm_, el, az in (("front", 72, 0),) + ((("az315", 60, 315), ("az45", 60, 45), ("hinten", 60, 135)) if stage == "gesicht" else ()):
            shoot(Vector((x_, y_, 2.08)), el, az, os.path.join(OUT, f"gesicht_{wer}_{nm_}.png"))
print("DONE")
