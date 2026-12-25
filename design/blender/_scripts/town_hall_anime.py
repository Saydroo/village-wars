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

v02 (Nutzer 2026-12-22: "viel detaillierter", Wolken/Blitze animiert):
- Details: Dachziegel als einzelne Zungen, Gratkappen, Mauerwerk aus Quadern,
  Pflaster, Buesche/Blumen, Holzstapel, Fensterkaesten, Fensterboegen mit
  Schlussstein, Stuerze, Tuerbretter mit Beschlaegen, Wandlampen.
- Effekt-Ebenen: was in `with fx_layer(...)` entsteht, wird separat gerendert
  (eigenes Bild, die App bewegt es). Das Grundbild enthaelt diese Teile nicht.
  Je Stufe entsteht zusaetzlich <name>.json mit Ebenen, Bewegung und Blitzpunkten
  fuer town_hall_export.py (Zuschnitt + App-Bilder). Blitze, Kaminrauch und
  Lampenschein zeichnet die App selbst (apps/mobile/src/rendering/buildingEffects.tsx)
  an den Punkten aus dieser JSON.
v03 (Nutzer 2026-12-22: "alles, was moeglich ist, animieren", "auffallen, nicht uebertrieben"):
- Stoff (Fahnen, Banner) und Buesche sind eigene Ebenen mit cloth=...; die App verformt sie im Wind.
- Lichtebenen licht_* (alle leuchtenden Scheiben) und glanz (Gold/Stahl-Maske) entstehen automatisch.
- Register fuer die App: CLOCKS (Zeiger mit echter Uhrzeit), TWINKLES (Glanzsterne), ORBITS (kreisende
  Lichter/Voegel, hinter dem Turm verdeckt), PARTS (Funken, Federn, Regen ...), ARCS (Funken am Blitzstab).
- Ebenen mit z='front_cut' werden mit den davor liegenden Teilen als Maske gerendert (exakte Verdeckung).
- Farbverlauf unten kuehl/dunkler -> oben warm/heller, waermere Goldschatten, neue Sonne, Fluegel, Kristalle.
- Master in 2560 px rendern (App bekommt 1280 px Leinwand, zugeschnitten):
  bisher wurde das 512er-Bild auf dem Geraet ca. 2,4-fach hochskaliert.
"""
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Matrix, Euler

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import lib_iso

# Als Modul importiert (gebaeude_anime.py) liefert das Skript nur die Bausteine; run() rendert.
argv = sys.argv[sys.argv.index("--") + 1:] if __name__ == "__main__" and "--" in sys.argv else []
LEVELS = [int(x) for x in (argv[0] if argv else "1").split(",")]
OUT = argv[1] if len(argv) > 1 else os.path.dirname(os.path.abspath(__file__))
RES = int(argv[2]) if len(argv) > 2 else 1024
TAG = argv[3] if len(argv) > 3 else "v01"
ONLY = argv[4] if len(argv) > 4 else ""    # nur Ebenen mit diesem Namensanfang neu rendern (Rest liegt schon in OUT)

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
CAMD = Vector((math.cos(math.radians(EL)) / math.sqrt(2), math.cos(math.radians(EL)) / math.sqrt(2),
               math.sin(math.radians(EL))))   # Blickrichtung zur Kamera (mit Hoehe)
OLW = 0.034           # Konturbreite grosse Teile (Kacheln) ~1,5 px bei Zoom 1
OLW_S = 0.020         # kleine Teile
TILE_W = 0.2          # Breite einer Dachziegel-Zunge (Kacheln)
TILE_ROW = 0.27       # Ziel-Laenge einer Ziegelreihe entlang der Dachschraege

# ---------------------------------------------------------------- Register je Stufe
CUR_LAYER = [None]    # aktuelle Effekt-Ebene (neue Objekte bekommen ob["layer"])
FX = []               # Effekt-Ebenen: dict(name, z, motion)
POINTS = {}           # benannte Weltpunkte (Blitz-Start/-Ziel) -> im JSON als Bildkoordinaten
LIGHTNING = {}        # Blitz-Beschreibung der Stufe (Weltpunkte), leer = keine Blitze
WALLS = []            # Mauerwerk auf Flaechen: (face, plane, u0, u1, z0, z1, seed, style, key)
RINGS = []            # Mauerwerk auf Rundtuermen: (c, r, z0, z1, seed, style, key)
OPEN = []             # Oeffnungen (Fenster, Tueren ...): (face, plane, u0, u1, z0, z1)
FOOT = []             # belegte Grundflaechen (x0, x1, y0, y1) -> dort kein Pflaster
GLOWS = []            # Leuchtpunkte (Laternen, Kristalle): dict(at=Weltpunkt, r, color) -> Flackern in der App
SMOKE = []            # Rauchquellen (Kaminoberkante) als Weltpunkte
CLOCKS = []           # Uhren: dict(c, u, v) Mitte, 3-Uhr- und 12-Uhr-Vektor (Weltkoordinaten)
TWINKLES = []         # Glanzsterne: dict(at, r, color)
ORBITS = []           # Kreisbahnen: dict(c, u, v, n, period, r, color, kind='dot'|'star'|'bird'|'ball')
PARTS = []            # Teilchen: dict(at, w, h, n, period, kind, color), Flaeche um at (Kacheln)
ARCS = []             # Funkenbogen an einer Kugel: dict(at, r, color)
WAFFE = {}            # drehbare Waffe der Stufe (class waffe) bzw. nur der Schuss (def schuss)
RICHTUNGEN = 24       # Bilder je drehbarer Waffe, 15 Grad Schritt
CUR_H = [4.0]         # Hoehe der aktuellen Stufe (Farbverlauf)
LIT = ("glass", "glass_m")          # leuchtende Scheiben -> Lichtebenen
SHINY = ("gold", "gold_l", "steel", "crystal")  # -> Glanzmaske


def reset_registers():
    for reg in (FX, WALLS, RINGS, OPEN, FOOT, GLOWS, SMOKE, CLOCKS, TWINKLES, ORBITS, PARTS, ARCS):
        reg.clear()
    POINTS.clear(); LIGHTNING.clear(); WAFFE.clear()
    CUR_LAYER[0] = None


class fx_layer:
    """Alles im with-Block wird eine eigene Effekt-Ebene (eigenes Bild, die App bewegt es).
    z: 'front' = vor dem Gebaeude, 'back' = hinter dem Gebaeude (das Grundbild verdeckt sie),
       'front_cut' = vor dem Gebaeude, aber von davor liegenden Teilen ausgeschnitten.
    motion: fuer die App, Amplituden in Weltpixeln bei Zoom 1, Zeiten in Sekunden;
       pivot als Weltpunkt (wird ins Bild projiziert)."""

    def __init__(self, name, z="front", **motion):
        self.name = name
        FX.append(dict(name=name, z=z, motion=motion))

    def __enter__(self):
        CUR_LAYER[0] = self.name
        return self

    def __exit__(self, *a):
        CUR_LAYER[0] = None


class waffe:
    """Drehbare Waffe: alles im with-Block dreht sich um die senkrechte Achse durch pivot (Bild 0 zielt nach +X).
    Gerendert werden RICHTUNGEN Bilder; feststehende Teile davor schneiden sie aus. Leuchtpunkte, Glanzsterne und
    Funken im Block wuerden an ihrer Stelle stehen bleiben und entfallen; der Lichtschein sitzt in der App an der Muendung.
    traeger = Effekt-Ebene, auf der die Waffe steht (schwebendes Teil): sie bewegt sich mit und verdeckt auch.
    Teile mit laden() liegen auf einer zweiten Ebene (Bolzen: nach dem Schuss kurz weg)."""

    def __init__(self, pivot, traeger=None):
        self.pivot, self.traeger = Vector(pivot), traeger

    def __enter__(self):
        self.vorher = CUR_LAYER[0]
        self.n = [(reg, len(reg)) for reg in (TWINKLES, GLOWS, ARCS, PARTS, OPEN)]
        CUR_LAYER[0] = "waffe"
        WAFFE.update(pivot=self.pivot, traeger=self.traeger)
        return self

    def __exit__(self, *a):
        CUR_LAYER[0] = self.vorher
        for reg, k in self.n:
            del reg[k:]


class laden:
    """Teile im Block gehoeren zur Ladung (Bolzen), sofern gerade eine Waffe gebaut wird."""

    def __enter__(self):
        self.vorher = CUR_LAYER[0]
        if self.vorher == "waffe":
            CUR_LAYER[0] = "bolzen"

    def __exit__(self, *a):
        CUR_LAYER[0] = self.vorher


def schuss(art, muendung, farbe, kern="#FFFFFF", r=0.1):
    """Was die Stufe verschiesst (die App zeichnet es): art = bolzen | kugel | licht | blitz | strahl,
    muendung = Weltpunkt bei Bild 0, r = Radius des Geschosses in Kacheln."""
    WAFFE.update(schuss=dict(art=art, farbe=farbe, kern=kern, r=r), muendung=Vector(muendung))


class _nolayer:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def must(cond, msg):
    if not cond:
        raise SystemExit("ABBRUCH: " + msg)


def twinkle(p, r=0.16, color="#FFFFFF"):
    TWINKLES.append(dict(at=Vector(p) + CAMD * 0.1, r=r, color=color))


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
    "gold":    ("#F0BE4E", (0.84, 0.64, 0.52), 1.0, False),
    "gold_l":  ("#FFDF8A", (0.86, 0.70, 0.56), 1.0, False),
    "wing":    ("#FFFFFF", None, 0, True),
    "wing_s":  ("#D5E6FF", None, 0, True),
    "schatten": ("#8C867F", (0.8, 0.8, 0.95), 0, False),
    "steel":   ("#B4BAC4", (0.60, 0.64, 0.84), 0.9, False),
    "iron":    ("#5E6472", (0.66, 0.66, 0.84), 0.6, False),
    "glass":   ("#FFD36E", None, 0, True),
    "glass_m": ("#8DEBFF", None, 0, True),
    "dark":    ("#3B2B24", (0.80, 0.80, 0.90), 0, False),
    "flag":    ("#2F64B8", (0.50, 0.55, 0.82), 0, False),
    "crystal": ("#86E9FF", (0.42, 0.66, 0.96), 1.0, False),
    "cloud":   ("#FFFFFF", (0.78, 0.84, 1.00), 0, False),
    "leaf":    ("#55A84A", (0.60, 0.72, 0.80), 0, False),
    "leaf_l":  ("#9AD45C", (0.66, 0.78, 0.76), 0, False),
    "leaf_d":  ("#2F7B47", (0.70, 0.78, 0.90), 0, False),
    "flower":  ("#F27A8A", (0.70, 0.55, 0.80), 0, False),
    "white":   ("#FBF8F2", (0.72, 0.72, 0.92), 0, False),
    "clockf":  ("#FFF6DE", (0.78, 0.74, 0.90), 0, False),
    "sun":     ("#FFA63A", None, 0, True),
    "sun_l":   ("#FFD978", None, 0, True),
    "moon":    ("#FFF0B8", (0.92, 0.84, 0.86), 0, False),
    "dome":    ("#4B3FA8", (0.56, 0.52, 0.86), 0, False),
    "planet":  ("#5DA8FF", (0.52, 0.60, 0.90), 0, False),
}
PAL = dict(BASE_PAL)
_MATS = {}

# Oberflaechen-Muster (Material "farbe:muster"), in Kacheln. Linien sind weicher als
# die Umrisslinie (Faktor statt 22 %), damit die Silhouette fuehrend bleibt.
PATTERNS = {
    "ziegel":   dict(kind="tile",  w=0.19, h=0.15, lw=0.020, var=0.035),
    "mauer":    dict(kind="block", w=0.40, h=0.19, lw=0.020, var=0.06),
    "mauer_k":  dict(kind="block", w=0.30, h=0.16, lw=0.018, var=0.06),
    "quader":   dict(kind="block", w=0.60, h=0.30, lw=0.015, var=0.035),
    "pflaster": dict(kind="block", w=0.17, h=0.13, lw=0.024, var=0.10),
    "planken":  dict(kind="plank", w=0.105, lw=0.018, var=0.07),
}
WALL_PAT = {"stone": "mauer", "stone_d": "mauer", "marble": "quader"}
TOWER_PAT = {"stone": "mauer_k", "stone_d": "mauer_k", "marble": "quader"}


def wallmat(key, table=None):
    """Wandmaterial mit passendem Mauerwerk (falls es fuer die Farbe eines gibt)."""
    p = (table or WALL_PAT).get(key)
    return f"{key}:{p}" if p else key


def _pattern_factor(nt, spec):
    """Helligkeitsfaktor des Musters (1 = Flaeche, < 1 = Fuge/Linie), aus der UV in Kacheln."""
    N, Lk = nt.nodes, nt.links

    def M(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = float(x)
            else:
                Lk.new(x, n.inputs[i])
        return n.outputs[0]

    def noise(a, b, var):
        cm = N.new("ShaderNodeCombineXYZ"); Lk.new(a, cm.inputs[0])
        if isinstance(b, (int, float)):
            cm.inputs[1].default_value = float(b)
        else:
            Lk.new(b, cm.inputs[1])
        wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = '3D'
        Lk.new(cm.outputs[0], wn.inputs["Vector"])
        return M('ADD', 1.0 - var, M('MULTIPLY', wn.outputs["Value"], 2 * var))

    def mixf(sel, a, b):            # sel ? b : a  (sel 0/1)
        return M('ADD', a, M('MULTIPLY', sel, M('SUBTRACT', b, a)))

    uvn = N.new("ShaderNodeUVMap")
    sep = N.new("ShaderNodeSeparateXYZ"); Lk.new(uvn.outputs["UV"], sep.inputs[0])
    lw = spec["lw"]
    u = M('DIVIDE', sep.outputs[0], spec["w"])
    if spec["kind"] == "plank":
        pid = M('FLOOR', u); ul = M('FRACT', u)
        line = M('LESS_THAN', ul, lw / spec["w"])
        return mixf(line, noise(pid, 0.0, spec["var"]), 0.64)
    v = M('DIVIDE', sep.outputs[1], spec["h"])
    r = M('FLOOR', v); vl = M('FRACT', v)
    lu, lv = lw / spec["w"], lw / spec["h"]
    if spec["kind"] == "block":
        uu = M('ADD', u, M('FRACT', M('MULTIPLY', r, 0.618)))
        bid = M('FLOOR', uu); ul = M('FRACT', uu)
        mortar = M('MAXIMUM', M('LESS_THAN', ul, lu), M('LESS_THAN', vl, lv))
        hil = M('GREATER_THAN', vl, 0.87)                       # Lichtkante oben am Stein
        body = M('MULTIPLY', noise(bid, r, spec["var"]), M('ADD', 1.0, M('MULTIPLY', hil, 0.06)))
        return mixf(mortar, body, 0.68)
    # Dachziegel (Zungen mit runder Unterkante, Reihen versetzt)
    C = 0.42
    par = M('MODULO', r, 2.0)

    def vb_of(parity):
        ul_ = M('FRACT', M('ADD', u, M('MULTIPLY', parity, 0.5)))
        x = M('SUBTRACT', M('MULTIPLY', ul_, 2.0), 1.0)
        rt = M('SQRT', M('MAXIMUM', M('SUBTRACT', 1.0, M('MULTIPLY', x, x)), 0.0))
        return ul_, M('MULTIPLY', M('SUBTRACT', 1.0, rt), C)
    ul, vb = vb_of(par)
    below = M('LESS_THAN', vl, vb)                       # gehoert zur Reihe darunter
    par_o = M('ABSOLUTE', M('SUBTRACT', par, below))
    ul_o = M('FRACT', M('ADD', u, M('MULTIPLY', par_o, 0.5)))
    r_o = M('SUBTRACT', r, below)
    d = M('SUBTRACT', vl, vb)
    curve = M('MULTIPLY', M('GREATER_THAN', d, -1e-4), M('LESS_THAN', d, lv))
    edge = M('MAXIMUM', M('LESS_THAN', ul_o, lu * 0.5), M('GREATER_THAN', ul_o, 1.0 - lu * 0.5))
    line = M('MAXIMUM', curve, M('MULTIPLY', M('SUBTRACT', 1.0, below), edge))
    hil = M('MULTIPLY', M('GREATER_THAN', d, lv), M('LESS_THAN', d, lv + 0.17))
    _, vb_up = vb_of(M('SUBTRACT', 1.0, par))
    sh_lo = M('MULTIPLY', below, M('GREATER_THAN', d, -0.15))
    sh_hi = M('MULTIPLY', M('SUBTRACT', 1.0, below), M('GREATER_THAN', vl, M('ADD', vb_up, 0.85)))
    shade = M('MAXIMUM', sh_lo, sh_hi)
    tone = noise(M('FLOOR', M('ADD', u, M('MULTIPLY', par_o, 0.5))), r_o, spec["var"])
    body = M('MULTIPLY', tone, M('SUBTRACT', M('ADD', 1.0, M('MULTIPLY', hil, 0.09)), M('MULTIPLY', shade, 0.10)))
    return mixf(line, body, 0.60)


def mat(key):
    if key in _MATS:
        return _MATS[key]
    ckey, _, pat = key.partition(":")
    hexcol, tint, hi, glow = PAL[ckey]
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
    if pat:
        sc_ = N.new("ShaderNodeVectorMath"); sc_.operation = 'SCALE'
        Lk.new(col, sc_.inputs[0]); Lk.new(_pattern_factor(nt, PATTERNS[pat]), sc_.inputs["Scale"])
        col = sc_.outputs[0]
        m["pattern"] = pat
    # Farbverlauf ueber die Gebaeudehoehe: unten kuehl und etwas dunkler, oben warm und heller
    geo = N.new("ShaderNodeNewGeometry"); sx = N.new("ShaderNodeSeparateXYZ"); Lk.new(geo.outputs["Position"], sx.inputs[0])
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = 'SMOOTHSTEP'
    mr.inputs["From Min"].default_value = 0.1; mr.inputs["From Max"].default_value = CUR_H[0] * 0.8
    Lk.new(sx.outputs["Z"], mr.inputs["Value"])
    gm = N.new("ShaderNodeMix"); gm.data_type = 'RGBA'; Lk.new(mr.outputs["Result"], gm.inputs["Factor"])
    gm.inputs["A"].default_value = (0.80, 0.84, 0.96, 1); gm.inputs["B"].default_value = (1.12, 1.08, 1.02, 1)
    mu = N.new("ShaderNodeMix"); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs["Factor"].default_value = 1.0
    Lk.new(col, mu.inputs["A"]); Lk.new(gm.outputs["Result"], mu.inputs["B"])
    col = mu.outputs["Result"]
    Lk.new(col, em.inputs["Color"])
    _MATS[key] = m
    return m


# ---------------------------------------------------------------- Bauteile
def _uv_apply(bm, mode):
    """UV in Kacheln fuer die Oberflaechen-Muster.
    ('planar', z0)                  senkrechte Flaechen: u entlang der Wand, v = Hoehe ueber z0
    ('cyl', cx, cy, R, z0)          Rundturm: u = Bogenlaenge, v = Hoehe ueber z0
    ('slope', z0, z1, RH, cyl)      Dachflaechen: v entlang der Schraege ab Traufe z0, je Flaeche
                                    auf ganze Ziegelreihen gestreckt; cyl = (cx, cy, R) oder None
    Waagrechte Flaechen bekommen immer (x, y)."""
    lay = bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    Z = Vector((0, 0, 1))
    if callable(mode):                    # eigene Abbildung: (Flaeche, Punkt) -> (u, v)
        for f in bm.faces:
            for l in f.loops:
                l[lay].uv = mode(f, l.vert.co)
        return
    kind = mode[0]

    def angles(f, cx, cy):
        ok = [l for l in f.loops if math.hypot(l.vert.co.x - cx, l.vert.co.y - cy) > 1e-4]
        a = {l: math.atan2(l.vert.co.y - cy, l.vert.co.x - cx) for l in ok}
        if a and max(a.values()) - min(a.values()) > math.pi:
            a = {l: (x + 2 * math.pi if x < 0 else x) for l, x in a.items()}
        mean = sum(a.values()) / max(1, len(a))
        return [a.get(l, mean) for l in f.loops]

    for f in bm.faces:
        n = f.normal
        flat_lim = 0.985 if kind == "slope" else 0.7
        if abs(n.z) > flat_lim:
            for l in f.loops:
                l[lay].uv = (l.vert.co.x, l.vert.co.y)
            continue
        if kind == "planar":
            t = Z.cross(n).normalized()
            for l in f.loops:
                p = l.vert.co; l[lay].uv = (p.dot(t), p.z - mode[1])
        elif kind == "cyl":
            _, cx, cy, R, z0 = mode
            for l, a in zip(f.loops, angles(f, cx, cy)):
                l[lay].uv = (a * R, l.vert.co.z - z0)
        else:
            _, z0, z1, RH, cyl_ = mode
            e = Z.cross(n).normalized(); s = n.cross(e).normalized()
            if s.z < 0:
                s = -s
            Lf = (z1 - z0) / max(s.z, 1e-3)
            kv = max(1, round(Lf / RH)) * RH / max(Lf, 1e-4)
            us = angles(f, cyl_[0], cyl_[1]) if cyl_ else None
            for i, l in enumerate(f.loops):
                p = l.vert.co
                u = us[i] * cyl_[2] if cyl_ else p.dot(e)
                l[lay].uv = (u, (p.z - z0) / max(s.z, 1e-3) * kv)


def mk(name, bm, m, olw=None, smooth=True, sharp=35.0, shadow=True, fx=False, uv=None):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if isinstance(m, str) and ":" in m:
        _uv_apply(bm, uv or ("planar", 0.0))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat(m) if isinstance(m, str) else m)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob["mkey"] = m.partition(":")[0] if isinstance(m, str) else ""
    if olw is not None:
        ob["olw"] = olw
    if fx:
        ob["fx"] = 1
    ob.visible_shadow = shadow
    if CUR_LAYER[0]:                 # Effekt-Ebene: eigenes Bild, darf aus dem Grundriss ragen,
        ob["layer"] = CUR_LAYER[0]   # wirft keinen Schatten (er wuerde sich nicht mitbewegen)
        ob["fx"] = 1
        ob.visible_shadow = False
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
    if isinstance(m, str) and ":" in m and "uv" not in kw:
        kw["uv"] = ("planar", c[2] - s[2] / 2)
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
    if isinstance(m, str) and ":" in m and "uv" not in kw:
        kw["uv"] = ("cyl", c[0], c[1], max(p_[0] for p_ in prof), c[2])
    return mk(name, bm, m, **kw)


def rod(name, a, b, r, m, n=8, **kw):
    """Stab von a nach b (z. B. Gratziegel)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r, depth=d.length)
    bmesh.ops.translate(bm, vec=Vector((0, 0, d.length / 2)), verts=bm.verts)
    rq = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
    bmesh.ops.rotate(bm, cent=Vector(), matrix=rq, verts=bm.verts)
    bmesh.ops.translate(bm, vec=a, verts=bm.verts)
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


def torus(name, c, R, r, m, n=48, k=10, rot=(0, 0, 0), part=None, **kw):
    """Ring; part = 'front'/'back' baut nur die zur Kamera bzw. von ihr weg liegende Haelfte."""
    bm = bmesh.new(); g = []
    for i in range(n):
        a = 2 * math.pi * i / n; ring = []
        for j in range(k):
            b = 2 * math.pi * j / k
            ring.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a),
                                      (R + r * math.cos(b)) * math.sin(a), r * math.sin(b))))
        g.append(ring)
    use = [True] * n
    if part:
        rm = Euler([math.radians(x) for x in rot]).to_matrix()
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            front = (rm @ Vector((math.cos(a), math.sin(a), 0))).dot(CAMD) > 0
            use[i] = front if part == "front" else not front
    for i in range(n):
        if not use[i]:
            continue
        for j in range(k):
            bm.faces.new((g[i][j], g[(i + 1) % n][j], g[(i + 1) % n][(j + 1) % k], g[i][(j + 1) % k]))
        if part and not use[(i - 1) % n]:
            bm.faces.new(list(reversed(g[i])))
        if part and not use[(i + 1) % n]:
            bm.faces.new(g[(i + 1) % n])
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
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


def arch_ring(name, face, plane, u, zc, r0, r1, m, n=7, key=None, d=0.075):
    """Bogensteine um eine Rundbogen-Oeffnung; das mittlere Stueck ist der Schlussstein."""
    gap = 1.6
    for k in range(n):
        a0, a1 = 180.0 * k / n + gap, 180.0 * (k + 1) / n - gap
        ro = r1 + (0.045 if k == n // 2 else 0.0)
        pts = arc(u, zc, ro, a0, a1, 4) + arc(u, zc, r0, a1, a0, 4)
        fprism(f"{name}{k}", face, plane, pts, d + (0.015 if k == n // 2 else 0.0),
               (key or m) if k == n // 2 else m, olw=OLW_S, shadow=False)


def flowerbox(name, face, plane, u, z, w, seed=0, cols=("flower", "white")):
    box(name, fp(face, plane, u, z, 0.09), fs(face, w, 0.1, 0.14), "wood_d", bev=0.015, olw=OLW_S)
    rnd = random.Random(seed)
    k = max(3, int(w / 0.09))
    for i in range(k):
        uu = u - w / 2 + w * (i + 0.5) / k
        sphere(f"{name}_b{i}", fp(face, plane, uu, z + 0.08, 0.13), 0.05, "leaf", seg=8, olw=None, shadow=False)
        if i % 2 == 0:
            sphere(f"{name}_f{i}", fp(face, plane, uu + rnd.uniform(-0.02, 0.02), z + 0.12, 0.16), 0.032,
                   cols[(i // 2) % len(cols)], seg=8, olw=None, shadow=False)


def window(face, plane, u, z, w, h, frame="wood_d", glass="glass", arch=False, cross=True,
           sill=None, shutters=None, name="win", vous=None, key=None, lintel=None, box_=False):
    """Fenster auf einer Wand: Rahmen, leuchtendes Glas, Sprossenkreuz, optional Bogen.
    vous = Bogensteine (Rundbogen) mit Schlussstein key, lintel = Sturz (Rechteck), box_ = Blumenkasten."""
    OPEN.append((face, plane, u - w / 2 - 0.1, u + w / 2 + 0.1, z - h / 2 - 0.1, z + h / 2 + 0.15))
    f = max(0.06, w * 0.16)
    if arch and vous:
        arch_ring(name + "_bogen", face, plane, u, z + h / 2 - w / 2, w / 2 + f, w / 2 + f + 0.075, vous, key=key)
    if not arch and lintel:
        box(name + "_sturz", fp(face, plane, u, z + h / 2 + f + 0.045, 0.04), fs(face, w + 2 * f + 0.1, 0.09, 0.08),
            lintel, bev=0.012, olw=OLW_S)
    if not arch and not sill and box_:
        flowerbox(name + "_kasten", face, plane, u, z - h / 2 - f - 0.05, w + 2 * f, seed=len(OPEN))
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
    if arch and not cross and w >= 0.22:
        box(name + "_sprosse", fp(face, plane, u, z - w * 0.15, 0.05), fs(face, 0.04, h - w / 2, 0.10), frame,
            olw=None, shadow=False)
        box(name + "_kaempfer", fp(face, plane, u, z + h / 2 - w / 2, 0.05), fs(face, w, 0.04, 0.10), frame,
            olw=None, shadow=False)
    if sill:
        box(name + "_bank", fp(face, plane, u, z - h / 2 - f - 0.03, 0.06), fs(face, w + 2 * f + 0.08, 0.07, 0.14),
            sill, olw=OLW_S)
        if box_:
            flowerbox(name + "_kasten", face, plane, u, z - h / 2 - f - 0.1, w + 2 * f, seed=len(OPEN))
    if shutters:
        for s in (-1, 1):
            box(name + "_laden", fp(face, plane, u + s * (w / 2 + f + 0.11), z, 0.04),
                fs(face, 0.2, h + 0.06, 0.05), shutters, olw=OLW_S)


def wall_lamp(name, face, plane, u, z, glass="glass", metal="iron"):
    """Wandlaterne: Halter, leuchtender Kasten, Dach. Leuchtpunkt fuer das Flackern in der App."""
    box(name + "_halter", fp(face, plane, u, z + 0.1, 0.07), fs(face, 0.04, 0.04, 0.14), metal, olw=OLW_S)
    box(name + "_glas", fp(face, plane, u, z, 0.15), fs(face, 0.11, 0.15, 0.11), glass, olw=OLW_S, shadow=False)
    box(name + "_boden", fp(face, plane, u, z - 0.085, 0.15), fs(face, 0.14, 0.03, 0.14), metal, olw=None)
    c = Vector(fp(face, plane, u, z + 0.1, 0.15))
    lathe(name + "_dach", c, [(0.1, 0.0), (0.0, 0.08)], metal, n=4, a0=math.pi / 4, smooth=False, olw=OLW_S)
    GLOWS.append(dict(at=Vector(fp(face, plane, u, z, 0.2)), r=0.2, color=PAL[glass][0]))


def door(face, plane, u, z0, w, h, wood="wood_d", frame="stone_d", band="iron", name="tuer", vous=None,
         key=None, lamps=None, studs=None, lamp_sides=(-1, 1)):
    """Rundbogentuer mit Plankenblatt; vous = Bogensteine, lamps = Wandlaternen (Glasfarbe), studs = Nieten."""
    OPEN.append((face, plane, u - w / 2 - 0.5, u + w / 2 + 0.5, z0 - 0.1, z0 + h + 0.3))
    r = w / 2
    zc = z0 + h - r
    fprism(name + "_rahmen", face, plane, [(u - r - 0.1, z0), (u + r + 0.1, z0)] + arc(u, zc, r + 0.1, 0, 180),
           0.07, frame, olw=OLW)
    if vous:
        arch_ring(name + "_bogen", face, plane, u, zc, r + 0.1, r + 0.21, vous, n=9, key=key, d=0.085)
    fprism(name + "_blatt", face, plane, [(u - r, z0), (u + r, z0)] + arc(u, zc, r, 0, 180), 0.09, f"{wood}:planken",
           olw=OLW_S)
    for k in (0.3, 0.7):
        box(name + "_band", fp(face, plane, u, z0 + h * k * 0.8, 0.10), fs(face, w * 0.92, 0.05, 0.04), band,
            shadow=False)
        if studs:
            for j in range(4):
                sphere(f"{name}_niet{k}{j}", fp(face, plane, u - w * 0.36 + w * 0.24 * j, z0 + h * k * 0.8, 0.125),
                       0.022, studs, seg=8, olw=None, shadow=False)
    sphere(name + "_knauf", fp(face, plane, u + r * 0.45, z0 + h * 0.45, 0.12), 0.04, "gold", seg=10, shadow=False)
    if lamps:
        for sgn in lamp_sides:
            wall_lamp(f"{name}_lampe{sgn}", face, plane, u + sgn * (r + 0.36), z0 + h * 0.72, glass=lamps)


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


def hip_roof(name, c, lx, ly, h, m, ridge=0.45, over=0.22, rows=3, lip=0.05, band=None, cap="roof_l", **kw):
    """Walmdach in Reihen mit Ziegelmuster. c = (x, y, z Traufe). ridge = Firstanteil der laengeren Seite.
    cap = Material der Gratziegel (sichtbare Grate) und des Firsts."""
    bx, by = lx + 2 * over, ly + 2 * over
    long_x = bx >= by
    fl = (bx if long_x else by) * ridge
    RH = PATTERNS["ziegel"]["h"]

    def size(t):
        if long_x:
            return (bx + (fl - bx) * t, by * (1 - t))
        return (bx * (1 - t), by + (fl - by) * t)
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        s0, s1 = size(t0), size(t1)
        e = 2 * lip * (i > 0)
        z0, z1 = c[2] + h * t0, c[2] + h * t1
        bm = bmesh.new()
        rect_frustum(bm, c[:2], (s0[0] + e, s0[1] + e), s1, z0, z1)
        mk(f"{name}{i}", bm, f"{m}:ziegel", uv=("slope", z0, z1, RH, None), **kw)
        _band(f"{name}{i}", c, s0, s1, z0, h / rows, lip, band, i)
        if cap:
            for sx, sy in ((1, 1), (1, -1), (-1, 1)):
                rod(f"{name}{i}_grat{sx}{sy}", (c[0] + sx * (s0[0] + e) / 2, c[1] + sy * (s0[1] + e) / 2, z0 + 0.01),
                    (c[0] + sx * s1[0] / 2, c[1] + sy * s1[1] / 2, z1), 0.038, cap, olw=OLW_S, shadow=False)
    if cap:
        L = fl if fl > 0.05 else 0.0
        if L > 0:
            box(name + "_first", (c[0], c[1], c[2] + h), (L + 0.1, 0.1, 0.1) if long_x else (0.1, L + 0.1, 0.1),
                cap, bev=0.02, olw=OLW_S)


def gable_roof(name, c, lx, ly, h, m, axis='y', over=0.22, rows=3, lip=0.05, band=None, cap=None,
               gable=None, verge=None, **kw):
    """Satteldach (First entlang axis) in Reihen mit Ziegelmuster. c = (x, y, z Traufe).
    gable = Material der sichtbaren Giebelwand am +axis-Ende; verge = Ortgangbretter dort.
    Rueckgabe: Ebene dieses Giebels."""
    bx, by = lx + 2 * over, ly + 2 * over
    RH = PATTERNS["ziegel"]["h"]
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        e = 2 * lip * (i > 0)
        if axis == 'y':
            s0, s1 = (bx * (1 - t0), by), (bx * (1 - t1), by)
            sb0 = (s0[0] + e, by)
        else:
            s0, s1 = (bx, by * (1 - t0)), (bx, by * (1 - t1))
            sb0 = (bx, s0[1] + e)
        z0, z1 = c[2] + h * t0, c[2] + h * t1
        bm = bmesh.new()
        rect_frustum(bm, c[:2], sb0, s1, z0, z1)
        mk(f"{name}{i}", bm, f"{m}:ziegel", uv=("slope", z0, z1, RH, None), **kw)
        if band:
            t = min(1.0, 0.07 / max(h / rows, 1e-3))
            if axis == 'y':
                b0, b1 = (s0[0] + e + 0.03, by + 0.02), (s0[0] + (s1[0] - s0[0]) * t + e * 0.6 + 0.02, by + 0.02)
            else:
                b0, b1 = (bx + 0.02, s0[1] + e + 0.03), (bx + 0.02, s0[1] + (s1[1] - s0[1]) * t + e * 0.6 + 0.02)
            bm = bmesh.new()
            rect_frustum(bm, c[:2], b0, b1, z0, z0 + 0.07)
            mk(f"{name}{i}_kante", bm, band, olw=OLW_S, shadow=False)
    if cap:
        box(name + "_first", (c[0], c[1], c[2] + h), (0.1, by + 0.06, 0.1) if axis == 'y' else (bx + 0.06, 0.1, 0.1),
            cap, bev=0.02, olw=OLW_S)
    face = 'y' if axis == 'y' else 'x'
    plane = (c[1] + by / 2 if axis == 'y' else c[0] + bx / 2) + 0.012
    u, half = (c[0], lx / 2) if axis == 'y' else (c[1], ly / 2)
    if gable:
        fprism(name + "_giebel", face, plane, [(u - half, c[2]), (u + half, c[2]), (u, c[2] + h - 0.17)], 0.02,
               gable, olw=None)
    if verge:
        hb = (bx if axis == 'y' else by) / 2
        for sgn in (-1, 1):
            rod(f"{name}_ortgang{sgn}", fp(face, plane + 0.03, u + sgn * hb, c[2] - 0.02),
                fp(face, plane + 0.03, u, c[2] + h + 0.02), 0.045, verge, n=6, olw=OLW_S, shadow=False)
    return plane


def cone_roof(name, c, r, h, m, rows=3, lip=0.045, n=24, a0=0.0, band=None, tip=None, cap="roof_l", **kw):
    """Kegeldach (n > 6) bzw. Pyramide (n = 4) in Reihen mit Ziegelmuster, c = Mitte unten (Traufe);
    tip = Material der Spitze, cap = Gratziegel der Pyramide."""
    RH = PATTERNS["ziegel"]["h"]
    for i in range(rows):
        t0, t1 = i / rows, (i + 1) / rows
        r0 = r * (1 - t0) + (lip if i > 0 else 0.0)
        r1 = r * (1 - t1)
        prof = [(r0, h * t0), (r1, h * t1)] if r1 > 1e-4 else [(r0, h * t0), (0.0, h)]
        z0, z1 = c[2] + h * t0, c[2] + h * t1
        cyl_ = (c[0], c[1], (r0 + r1) / 2) if n > 6 else None
        lathe(f"{name}{i}", c, prof, f"{m}:ziegel", n=n, a0=a0, uv=("slope", z0, z1, RH, cyl_), **kw)
        if band:
            rb = r0 + 0.025
            dt = min(1.0, 0.07 / max(h, 1e-3))
            lathe(f"{name}{i}_kante", c, [(rb, h * t0), (rb - r * dt, h * t0 + 0.07)], band, n=n, a0=a0,
                  olw=OLW_S, shadow=False)
        if n == 4 and cap:
            for ang in (45.0, -45.0, 135.0):
                a_ = math.radians(ang) - math.pi / 4 + a0
                d = Vector((math.cos(a_), math.sin(a_), 0))
                rod(f"{name}{i}_grat{int(ang)}", Vector(c) + d * r0 + Vector((0, 0, h * t0 + 0.01)),
                    Vector(c) + d * max(r1, 0.0) + Vector((0, 0, h * t1)), 0.036, cap, olw=OLW_S, shadow=False)
    if tip:
        if tip in SHINY:
            twinkle((c[0], c[1], c[2] + h * 1.08), 0.13)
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
    twinkle((x, y, z + pole_h + 0.05), 0.15)
    zc = z + pole_h - 0.05 - H / 2
    with fx_layer(name + "_tuch", "front_cut", cloth="flag", amp=2.6 * L / 0.6):
        P0 = Vector((x, y, zc)) + R_SCR * 0.03
        cut = L * 0.80                              # Schwalbenschwanz mit goldenem Saum
        cam_prism(name + "_tuch", P0, [(0, -H / 2), (L, -H * 0.40), (cut, 0), (L, H * 0.40), (0, H / 2)], 0.03, m,
                  olw=OLW_S)
        cam_prism(name + "_saum", P0 + TO_CAM * 0.03, [(L * 0.86, -H * 0.36), (L * 0.97, -H * 0.36), (cut + 0.02, 0),
                  (L * 0.97, H * 0.36), (L * 0.86, H * 0.36), (cut - 0.07, 0)], 0.02, "gold", olw=None)
        cam_prism(name + "_stern", P0 + TO_CAM * 0.03 + R_SCR * (L * 0.33), star_pts(H * 0.27, H * 0.11, 4, 90), 0.02,
                  "gold_l", olw=None)


def clock(face, plane, u, z, r, name="uhr"):
    fprism(name + "_ring", face, plane, circle(u, z, r, 28), 0.06, "gold", olw=OLW_S)
    fprism(name + "_blatt", face, plane, circle(u, z, r * 0.78, 28), 0.08, "clockf", olw=None, shadow=False)
    for k in range(0, 12, 3):
        t = math.radians(30 * k)
        sphere(f"{name}_std{k}", fp(face, plane, u + r * 0.64 * math.sin(t), z + r * 0.64 * math.cos(t), 0.085),
               r * 0.07, "dark", seg=8, olw=None, shadow=False)
    sg = -1 if face == 'x' else 1                   # Bild-rechts auf der Wand: x-Seite laeuft +Y, y-Seite -X
    c = Vector(fp(face, plane, u, z, 0.10))
    CLOCKS.append(dict(c=c, u=Vector(fp(face, plane, u - sg * r * 0.6, z, 0.10)) - c,
                       v=Vector(fp(face, plane, u, z + r * 0.6, 0.10)) - c))


def crystal(name, c, r, h1, h2, m="crystal", tilt=(0, 0, 0), **kw):
    return lathe(name, c, [(0.0, -h1), (r, 0.0), (r * 0.8, h2 * 0.25), (0.0, h2)], m, n=6, smooth=False,
                 rot=tilt, olw=OLW_S, **kw)


def cloud(name, c, s, m="cloud", seed=1, puffs=7, flat=0.16):
    """Anime-Kumuluswolke: dichte Reihe grosser Bausche, darauf zwei, drei hohe Kuppen,
    dahinter ein Fuellbausch; flach abgeschnittene Unterseite. Gibt den Weltpunkt der
    Unterseite (Mitte) zurueck."""
    rnd = random.Random(seed)
    pts = []
    for k in range(puffs):
        a = (k / (puffs - 1) - 0.5) * 2.0
        pts.append((a * 0.95, rnd.uniform(-0.1, 0.1), rnd.uniform(-0.02, 0.04),
                    (0.29 + 0.11 * (1 - abs(a))) * rnd.uniform(0.92, 1.08)))
    for du, dz, r in ((-0.38, 0.26, 0.34), (0.12, 0.36, 0.42), (0.52, 0.22, 0.3)):
        pts.append((du + rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.06), dz, r * rnd.uniform(0.92, 1.08)))
    pts.append((rnd.uniform(-0.15, 0.15), -0.3, 0.12, 0.44))
    for i, (du, dv, dz, rr) in enumerate(pts):
        p = Vector(c) + R_SCR * (du * s) + TO_CAM * (dv * s) + Vector((0, 0, dz * s))
        sphere(f"{name}{i}", p, rr * s, m, sz=0.86, seg=22, olw=OLW_S, fx=True, shadow=False)
    zb = c[2] - flat * s
    if flat:
        for i in range(len(pts)):
            _cut_below(bpy.data.objects[f"{name}{i}"], zb)
    return Vector((c[0], c[1], zb))


def _cut_below(ob, z):
    """Schneidet ein Netz waagrecht bei z ab (alles darunter weg) und schliesst die Schnittflaeche."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True)
    edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if edges:
        bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bm.to_mesh(ob.data); bm.free()


def bush(name, c, s=1.0, seed=0, flowers=None):
    """Busch aus Blattbueschel-Kugeln in drei Gruentoenen (oben hell), optional mit fuenfblaettrigen Blueten."""
    FOOT.append((c[0] - 0.2 * s, c[0] + 0.2 * s, c[1] - 0.2 * s, c[1] + 0.2 * s))
    rnd = random.Random(seed)
    R = 0.155 * s
    m0 = Vector((c[0], c[1], c[2] + 0.115 * s))
    sphere(name + "_kern", m0, R, "leaf_d", sz=0.9, seg=16, olw=OLW_S)
    n = 26
    for i in range(n):                             # Sonnenblumen-Verteilung auf der Halbkugel
        z = 1 - 1.25 * (i + 0.5) / n
        a = i * 2.39996 + rnd.uniform(-0.25, 0.25)
        q = math.sqrt(max(0.0, 1 - z * z))
        d = Vector((q * math.cos(a), q * math.sin(a), z))
        hell = z * 0.75 + d.dot(CAMD) * 0.35 + rnd.uniform(-0.12, 0.12)
        sphere(f"{name}{i}", m0 + Vector((d.x * R, d.y * R, d.z * R * 0.9)), rnd.uniform(0.044, 0.062) * s,
               "leaf_l" if hell > 0.62 else ("leaf" if hell > 0.12 else "leaf_d"), sz=0.9, seg=10, olw=OLW_S * 0.7,
               shadow=False)
    if flowers:
        for k in range(5):
            a = math.radians(45 + (k - 2) * 34 + rnd.uniform(-9, 9))
            e = math.radians(rnd.uniform(18, 62))
            d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
            p = m0 + d * (R + 0.05 * s) + CAMD * 0.04
            r = 0.026 * s
            for j in range(5):
                t = 2 * math.pi * j / 5 + k
                cam_prism(f"{name}_bl{k}{j}", p, circle(r * 1.15 * math.cos(t), r * 1.15 * math.sin(t), r, 8), 0.01,
                          flowers, olw=OLW_S * 0.6, shadow=False)
            cam_prism(f"{name}_bm{k}", p + CAMD * 0.012, circle(0, 0, r * 0.75, 8), 0.01, "gold_l", olw=None, shadow=False)


def woodpile(name, c, rz=0.0):
    """Holzstapel aus liegenden Stammstuecken."""
    for i, (du, dz) in enumerate(((-0.11, 0.0), (0.0, 0.0), (0.11, 0.0), (-0.055, 0.095), (0.055, 0.095), (0.0, 0.19))):
        d = Vector((math.cos(math.radians(rz)), math.sin(math.radians(rz)), 0))
        q = Vector(c) + Vector((-d.y, d.x, 0)) * du + Vector((0, 0, 0.055 + dz))
        rod(f"{name}{i}", q - d * 0.2, q + d * 0.2, 0.052, "wood", n=10, olw=OLW_S)


def barrel(name, c, r=0.17, h=0.36):
    lathe(name, c, [(r * 0.86, 0), (r, h * 0.5), (r * 0.86, h)], "wood", n=16, olw=OLW_S)
    for z in (h * 0.2, h * 0.8):
        cyl(name + "_reif", (c[0], c[1], c[2] + z - 0.02), r * 0.97, 0.04, "iron", n=16, shadow=False)


def lantern(name, c, h=0.75, glass="glass"):
    cyl(name + "_pfahl", c, 0.035, h, "iron", n=8, olw=OLW_S)
    box(name + "_kopf", (c[0], c[1], c[2] + h + 0.08), (0.14, 0.14, 0.16), glass, olw=OLW_S, shadow=False)
    GLOWS.append(dict(at=Vector((c[0], c[1], c[2] + h + 0.08)), r=0.22, color=PAL[glass][0]))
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
        me.polygons.foreach_set("material_index", [0] * len(me.polygons))
        o2 = bpy.data.objects.new("OL_" + ob.name, me); o2.matrix_world = ob.matrix_world
        o2.visible_shadow = False
        for k in ("layer", "fx"):
            if k in ob:
                o2[k] = ob[k]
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


def _alpha(path):
    import numpy as np
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1, :, 3]


def _holdout(cull):
    """Maske; bei den umgedrehten Umrisslinien-Huellen mit Rueckseiten-Culling, also genau die sichtbaren Pixel."""
    key = f"_HOLD{int(cull)}"
    if key not in _MATS:
        m = bpy.data.materials.new(key); m.use_nodes = True
        N = m.node_tree.nodes; N.clear()
        o = N.new("ShaderNodeOutputMaterial"); h = N.new("ShaderNodeHoldout")
        m.node_tree.links.new(h.outputs[0], o.inputs["Surface"])
        m.use_backface_culling = cull
        _MATS[key] = m
    return _MATS[key]


def select_layer(ob, fxd):
    """'show', 'mask' oder None (ausblenden) fuer ein Objekt in dieser Ebene."""
    lay = ob.get("layer")
    if fxd is None:
        return "show" if lay is None else None
    sel_ = fxd.get("select")
    if sel_:                                       # automatische Licht-/Glanzebene
        if lay != sel_["layer"]:
            return None
        return "show" if ob.name in sel_["names"] else "mask"
    if lay == fxd["name"]:
        return "show"
    if lay in fxd.get("maske", ()):
        return "mask"
    return "mask" if fxd["z"] == "front_cut" and lay is None else None


def add_auto_layers():
    """Lichtebenen je Gruppe (zwei fuers Gebaeude, je eine fuer schwebende Teile) und die Glanzmaske."""
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith("OL_")]
    new = []
    groups = {}
    for o in obs:
        if o.get("mkey") in LIT:
            groups.setdefault(o.get("layer"), []).append(o.name)
    for lay, names in groups.items():
        if lay in ("waffe", "bolzen"):             # leuchtet im Bild selbst, flackert nicht
            continue
        mo = {}
        if lay is not None:
            src = next(f for f in FX if f["name"] == lay)
            if src["z"] == "back":
                continue
            mo = dict(src["motion"])
        parts = [names[0::2], names[1::2]] if lay is None and len(names) > 3 else [names]
        for i, nm in enumerate(parts):
            new.append(dict(name=f"licht_{lay or 'abc'[i]}", z="front", motion=dict(mo, kind="light", tone=i),
                            select=dict(layer=lay, names=set(nm))))
    shiny = [o.name for o in obs if o.get("mkey") in SHINY and o.get("layer") is None]
    if len(shiny) > 5:
        new.append(dict(name="glanz", z="front", motion=dict(kind="shine"), select=dict(layer=None, names=set(shiny))))
    cloth = [f for f in FX if "cloth" in f["motion"] or "ring" in f["motion"]]
    FX[:] = cloth + [n for n in new if n["select"]["layer"] is None] + [f for f in FX if f not in cloth] \
        + [n for n in new if n["select"]["layer"] is not None]
    if "pivot" not in WAFFE:
        return
    # Waffe vor Fahnen, Licht und Glanz des Gebaeudes, hinter schwebenden Teilen; auf einem Traeger direkt darueber
    tr = WAFFE["traeger"]
    at = next(i + 1 for i, f in enumerate(FX) if f["name"] == tr) if tr else len(cloth) + sum(n["select"]["layer"] is None for n in new)
    mo = dict(next(f for f in FX if f["name"] == tr)["motion"]) if tr else {}
    vor = [tr] if tr else []
    neu = [dict(name="waffe", z="front_cut", motion=dict(mo, turn=RICHTUNGEN), maske=vor)]
    if any(o.get("layer") == "bolzen" for o in obs):
        neu.append(dict(name="bolzen", z="front_cut", motion=dict(mo, turn=RICHTUNGEN, ladung=True), maske=vor + ["waffe"]))
    FX[at:at] = neu


def drehen(k):
    """Waffe in Richtung k stellen (0 = +X, weiter gegen den Uhrzeigersinn von oben gesehen)."""
    p = WAFFE["pivot"]
    M = Matrix.Translation(p) @ Matrix.Rotation(2 * math.pi * k / RICHTUNGEN, 4, 'Z') @ Matrix.Translation(-p)
    for ob in bpy.context.scene.objects:
        if ob.get("layer") in ("waffe", "bolzen"):
            if "ruhe" not in ob:
                ob["ruhe"] = [x for row in ob.matrix_world for x in row]
            r = list(ob["ruhe"])
            ob.matrix_world = M @ Matrix((r[0:4], r[4:8], r[8:12], r[12:16]))
    bpy.context.view_layer.update()
    return M


def check_drehung(L, frei=()):
    """Stoesst die Waffe beim Drehen gegen feststehende Teile? Verglichen werden Abstand und Hoehe zur Drehachse:
    je Abstandsring zaehlt die Hoehe von der tiefsten bis zur hoechsten Stelle der Waffe."""
    if "pivot" not in WAFFE:
        return
    p, tr, B = WAFFE["pivot"], WAFFE["traeger"], 0.03
    def punkte(ob):
        me = ob.data; me.calc_loop_triangles(); V = [ob.matrix_world @ v.co - p for v in me.vertices]
        for t in me.loop_triangles:
            a, b, c = (V[i] for i in t.vertices)
            n = max(1, int(max((b - a).length, (c - a).length, (c - b).length) / 0.05))
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    yield a + (b - a) * (i / n) + (c - a) * (j / n)
    ring, fest = {}, []
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH' or ob.name.startswith("OL_"):
            continue
        lay = ob.get("layer")
        if lay in ("waffe", "bolzen"):
            for q in punkte(ob):
                k = int(math.hypot(q.x, q.y) / B); lo, hi = ring.get(k, (9, -9)); ring[k] = (min(lo, q.z), max(hi, q.z))
        elif (lay is None or lay == tr) and not ob.name.startswith(frei or ("\0",)):
            fest.append(ob)
    bad = {}
    for ob in fest:
        for q in punkte(ob):
            k = int(math.hypot(q.x, q.y) / B)
            if k in ring and ring[k][0] + 0.03 < q.z < ring[k][1] - 0.03:
                n = ob.name.split(".")[0]; bad[n] = max(bad.get(n, 0), min(q.z - ring[k][0], ring[k][1] - q.z))
    print(f"DREHUNG L{L}: Reichweite {max(ring) * B + B:.2f} Kacheln, " + ("STOSS " + str({k: round(v, 2) for k, v in bad.items()}) if bad else "frei"))
    must(not bad or "stoss_ok" in sys.argv, f"L{L}: Waffe stoesst beim Drehen an {sorted(bad)}")


def render(L, path, fxd=None):
    """Rendert nur das Grundbild (fxd=None) bzw. nur eine Effekt-Ebene."""
    sc = bpy.context.scene
    layer = fxd["name"] if fxd else None
    swapped = []
    for ob in sc.objects:
        if ob.type != 'MESH':
            continue
        st = select_layer(ob, fxd)
        ob.hide_render = st is None
        if st == "mask":
            swapped.append((ob, list(ob.data.materials)))
            for i in range(len(ob.data.materials)):      # Felsen haben mehrere Farbtoene
                ob.data.materials[i] = _holdout(ob.name.startswith("OL_"))
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for ob, ms in swapped:
        for i, m_ in enumerate(ms):
            ob.data.materials[i] = m_
    import numpy as np
    a = _alpha(path)
    ys, xs = np.where(a > 0.08)
    if len(xs) == 0 and fxd and fxd["z"] == "front_cut":
        return False                               # ganz verdeckt -> Ebene entfaellt
    must(len(xs) > 0, f"L{L} {layer or 'Grundbild'}: leer")
    top, bot, lft, rgt = ys.min() / RES, ys.max() / RES, xs.min() / RES, xs.max() / RES
    if layer is None:
        print(f"BBOX L{L}: x {lft:.3f}..{rgt:.3f}  y {top:.3f}..{bot:.3f}  "
              f"Hoehe bei Zoom 1: {(0.7768 + 64 / 484 - top) * 484:.0f} px ueber Vorderkante bis Spitze")
    must(top > 0.01 and lft > 0.01 and rgt < 0.99 and bot < 0.99, f"L{L} {layer or ''} beruehrt den Bildrand")
    return True


def proj(p):
    """Weltpunkt -> Bildkoordinaten (0..1, y nach unten) der vollen Leinwand."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    q = world_to_camera_view(sc, sc.camera, Vector(p))
    return [round(q.x, 5), round(1.0 - q.y, 5)]


# ---------------------------------------------------------------- Stufen
def plinth(s=3.4, h=0.22, top="pave", side="stone_d", curb="stone", trim=None, steps=('x', 0.0, 0.95),
           tiers=1, path="stone", shrink=0.30):
    """Sockel (Platz mit Randsteinen); gibt die Oberkante zurueck."""
    z = 0.0
    for t in range(tiers):
        ss = s - t * shrink
        box(f"sockel{t}", (0, 0, z + h / 2), (ss, ss, h), wallmat(side), bev=0.04)
        box(f"sockel{t}_rand", (0, 0, z + h - 0.02), (ss - 0.06, ss - 0.06, 0.05), curb)
        if t == tiers - 1:
            box(f"sockel{t}_platz", (0, 0, z + h + 0.0), (ss - 0.36, ss - 0.36, 0.05), f"{top}:pflaster", olw=OLW_S)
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
    FOOT.append((x0 - 0.05, x1 + 0.05, y0 - 0.05, y1 + 0.05))
    if base:
        box(name + "_fuss", (cx, cy, z0 + base_h / 2), (x1 - x0 + 0.1, y1 - y0 + 0.1, base_h), wallmat(base), bev=0.04)
    box(name, (cx, cy, z0 + h / 2), (x1 - x0, y1 - y0, h), wallmat(wall), bev=bev)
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
             win=None, tip="gold", roof_m=None, n=20, vous=None):
    """Runder Turm; gibt die Oberkante (Traufe) zurueck."""
    FOOT.append((c[0] - r, c[0] + r, c[1] - r, c[1] + r))
    cyl(name, (c[0], c[1], z0), r, h, wallmat(wall, TOWER_PAT), n=max(n, 24))
    if band:
        cyl(name + "_band", (c[0], c[1], z0 + h - 0.12), r + 0.04, 0.1, band, n=n, olw=OLW_S)
    if win:
        for a in (0.0, 90.0):
            d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            face = 'x' if a == 0 else 'y'
            u = c[1] if face == 'x' else c[0]
            plane = (c[0] if face == 'x' else c[1]) + r - 0.03
            window(face, plane, u, z0 + h * 0.62, r * 0.42, r * 0.7, frame="stone_d", glass=win, arch=True,
                   cross=False, name=f"{name}_f{int(a)}", vous=vous)
    top = z0 + h
    if crenel:
        crenels_round(name + "_zinne", c, r + 0.04, top, crenel, n=max(6, int(r * 14)))
    if roof:
        cone_roof(name + "_dach", (c[0], c[1], top - 0.04), r + over, roof_h, roof_m or roof, rows=rows, n=n,
                  tip=tip)
    return top


def sq_tower(name, c, s, z0, h, wall, roof="roof", roof_h=1.0, over=0.14, rows=3, crenel=None, trim=None,
             tip="gold", pyramid=True):
    FOOT.append((c[0] - s / 2, c[0] + s / 2, c[1] - s / 2, c[1] + s / 2))
    box(name, (c[0], c[1], z0 + h / 2), (s, s, h), wallmat(wall, TOWER_PAT), bev=0.03)
    if trim:
        box(name + "_sims", (c[0], c[1], z0 + h - 0.05), (s + 0.1, s + 0.1, 0.1), trim, bev=0.02, olw=OLW_S)
    top = z0 + h
    if crenel:
        crenels_rect(name + "_zinne", c, s + 0.08, s + 0.08, top, crenel)
    if roof and pyramid:
        cone_roof(name + "_dach", (c[0], c[1], top - 0.04), (s / 2 + over) * math.sqrt(2), roof_h, roof, rows=rows,
                  n=4, a0=math.pi / 4, tip=tip)
    return top


def strahlenkranz(c, R, kristalle=True, tief=0.5, spin=5.0, hoehe=-0.35, weit=1.12, q=1.0):
    """Himmlisches Zeichen der Stufe 10 (Ufuk, 2026-12-25: keine Fluegel an Strukturen): feiner Goldring mit Strahlen aus
    Eiskristall, dreht sich langsam hinter dem Bauteil; links und rechts schwebt je ein gefasster Kristall."""
    hoch = CAMD.cross(R_SCR); m = Vector(c) - CAMD * tief
    def flach(name, pts, d, stoff, vor=0.0, **kw):
        prism(name, m + CAMD * vor, R_SCR, hoch, CAMD, pts, d, stoff, fx=True, shadow=False, smooth=False, **kw)
    def strahl(a, r0, rm, r1, b):
        s, k = math.sin(a), math.cos(a); return [(r * k - w * s, r * s + w * k) for r, w in ((r0, 0), (rm, -b), (r1, 0), (rm, b))]
    with fx_layer("kranz", "back", spin=spin, pivot=m):
        for k in range(16):
            a = 2 * math.pi * k / 16 + math.pi / 4
            if k % 4 == 0:
                flach(f"kranz_l{k}", strahl(a, R * 0.96, R * 1.17, R * 1.62, R * 0.115), 0.02, "crystal", olw=OLW_S)
            elif k % 2 == 0:
                flach(f"kranz_m{k}", strahl(a, R * 0.98, R * 1.12, R * 1.38, R * 0.075), 0.02, "gold_l", olw=OLW_S)
            else:
                flach(f"kranz_k{k}", strahl(a, R * 0.98, R * 1.06, R * 1.20, R * 0.05), 0.02, "gold", olw=OLW_S)
        flach("kranz_ring", [(R * 1.05 * math.cos(math.radians(g)), R * 1.05 * math.sin(math.radians(g))) for g in [6 * i for i in range(60)] + [359.9]] +
              [(R * 0.91 * math.cos(math.radians(g)), R * 0.91 * math.sin(math.radians(g))) for g in [359.9] + [354 - 6 * i for i in range(60)]], 0.02, "gold", vor=0.03, olw=OLW_S)
        for k in range(4):
            a = 2 * math.pi * k / 4 + math.pi / 4; x, y = R * 0.98 * math.cos(a), R * 0.98 * math.sin(a)
            flach(f"kranz_s{k}", [(x + u, y + v) for u, v in star_pts(R * 0.17, R * 0.07, 4, 90 + math.degrees(a))], 0.02, "white", vor=0.06, olw=OLW_S)
    if kristalle:
        for i, sg in enumerate((-1, 1)):
            p = Vector(c) + R_SCR * sg * R * weit + hoch * R * hoehe - CAMD * tief * 0.6; g = R * 0.17 * q
            with fx_layer(f"schwebkristall{i}", "back", move=(0, -4), period=3.8, phase=0.5 * i):
                crystal(f"sk{i}", p, g, g * 1.7, g * 2.3, fx=True, shadow=False); cyl(f"sk{i}_r", p - Vector((0, 0, g * 0.16)), g * 1.12, g * 0.36, "gold", n=6, olw=OLW_S * 0.8, fx=True, shadow=False)
            twinkle(p + Vector((0, 0, g * 1.3)), 0.12, "#E8FCFF")


def star_pts(r_out, r_in, k=4, rot=90.0):
    pts = []
    for i in range(2 * k):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + 180.0 * i / k)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def sun_disc(name, c, R, m_disc="gold", m_ray="sun", spin=None):
    with fx_layer(name + "_strahlen", "back", spin=spin, pivot=Vector(c)) if spin else _nolayer():
        cam_prism(name + "_strahlen", Vector(c) - TO_CAM * 0.05, star_pts(R * 1.55, R * 1.05, k=12, rot=90),
                  0.04, m_ray, olw=OLW_S, fx=True, shadow=False)
    if spin:
        with fx_layer(name + "_strahlen2", "back", spin=-spin * 0.7, pivot=Vector(c)):
            cam_prism(name + "_strahlen2", Vector(c) - TO_CAM * 0.02, star_pts(R * 1.34, R * 1.0, k=12, rot=75), 0.03,
                      "sun_l", olw=OLW_S, fx=True, shadow=False)
    cam_prism(name + "_scheibe", c, circle(0, 0, R, 32), 0.06, m_disc, olw=OLW_S, fx=True, shadow=False)
    cam_prism(name + "_kern", Vector(c) + TO_CAM * 0.04, circle(0, 0, R * 0.78, 32), 0.05, "sun_l", olw=None,
              fx=True, shadow=False)


def crescent(name, c, R, m="moon"):
    a = math.radians(58)                           # spitze, geschlossene Hoerner
    ex, ey = R * math.cos(a), R * math.sin(a)
    cx_ = 0.34 * R
    ri = math.hypot(ex - cx_, ey)
    outer = [(R * math.cos(t), R * math.sin(t)) for t in
             [a + (2 * math.pi - 2 * a) * i / 28 for i in range(29)]]
    b0 = math.atan2(-ey, ex - cx_) + 2 * math.pi
    b1 = math.atan2(ey, ex - cx_)
    inner = [(cx_ + ri * math.cos(t), ri * math.sin(t)) for t in
             [b0 + (b1 - b0) * i / 24 for i in range(1, 24)]]
    cam_prism(name, c, outer + inner, 0.012, m, olw=OLW * 0.8, fx=True)   # duenn: Dicke waere an den Hoernern als Kante sichtbar


def island(name, c, r=0.42, depth=0.55):
    lathe(name + "_fels", c, [(0.0, -depth), (r * 0.55, -depth * 0.45), (r, -0.05), (r * 0.98, 0.0)], "stone_d",
          n=10, smooth=False, olw=OLW, fx=True)
    cyl(name + "_gras", (c[0], c[1], c[2] - 0.02), r * 1.02, 0.08, "leaf", n=14, olw=OLW_S, fx=True)


def onion(name, c, r, h, m="gold", tip=True):
    prof = [(r * 0.72, 0.0), (r * 0.95, h * 0.15), (r, h * 0.3), (r * 0.86, h * 0.5), (r * 0.52, h * 0.68),
            (r * 0.2, h * 0.84), (r * 0.08, h * 0.93), (0.0, h)]
    lathe(name, c, prof, m, n=28, olw=OLW)
    if r > 0.5:                                    # grosse Kuppel: helle Rippen und Edelsteinband
        for k in range(10):
            a = 2 * math.pi * k / 10
            q = [Vector((c[0] + (pr + 0.012) * math.cos(a), c[1] + (pr + 0.012) * math.sin(a), c[2] + pz)) for pr, pz in prof[:-1]]
            for i in range(len(q) - 1):
                rod(f"{name}_rippe{k}{i}", q[i], q[i + 1], 0.026, "gold_l", n=6, olw=None, shadow=False)
        for k in range(10):
            a = 2 * math.pi * (k + 0.5) / 10
            sphere(f"{name}_stein{k}", (c[0] + r * 0.985 * math.cos(a), c[1] + r * 0.985 * math.sin(a), c[2] + h * 0.26), 0.065,
                   "crystal" if k % 2 else "roof_l", seg=10, olw=OLW_S, shadow=False)
    if tip:
        twinkle((c[0], c[1], c[2] + h * 1.2), 0.2 if r > 0.5 else 0.13)
        cyl(name + "_dorn", (c[0], c[1], c[2] + h * 0.96), 0.025, h * 0.3, "gold", n=8, olw=OLW_S)


def banner_wall(face, plane, u, z_top, w=0.34, h=0.7, m="flag", trim="gold", name="banner"):
    """Haengendes Wappenbanner an der Wand (Spitze unten)."""
    pts = [(u - w / 2, z_top), (u + w / 2, z_top), (u + w / 2, z_top - h), (u, z_top - h - 0.16),
           (u - w / 2, z_top - h)]
    OPEN.append((face, plane, u - w / 2 - 0.08, u + w / 2 + 0.08, z_top - h - 0.2, z_top + 0.08))
    with fx_layer(name, "front_cut", cloth="banner", amp=1.7):
        fprism(name, face, plane, pts, 0.04, m, off=0.03, olw=OLW_S)
        k = 0.05                                   # goldener Saum unten
        fprism(name + "_saum", face, plane, [(u - w / 2, z_top - h), (u, z_top - h - 0.16), (u + w / 2, z_top - h),
               (u + w / 2, z_top - h + k), (u, z_top - h - 0.16 + k), (u - w / 2, z_top - h + k)], 0.015, trim, off=0.07,
               olw=None)
        fprism(name + "_wappen", face, plane,
               [(u + px, z_top - h * 0.45 + pz) for px, pz in star_pts(0.12, 0.05, 4, 90)], 0.02, trim, off=0.07,
               olw=None)
    box(name + "_stange", fp(face, plane, u, z_top + 0.02, 0.08), fs(face, w + 0.12, 0.05, 0.05), trim, olw=OLW_S)


def garden(P, spots):
    """Buesche an freien Stellen des Platzes: (x, y, Groesse, Bluetenfarbe oder None)."""
    for i, (x, y, s_, fl) in enumerate(spots):
        cyl(f"busch{i}_schatten", (x + 0.03, y - 0.03, P + 0.026), 0.2 * s_ * 1.2, 0.006, "schatten", n=16, olw=0, shadow=False)
        with fx_layer(f"busch{i}", "front_cut", cloth="bush", amp=1.3):
            bush(f"busch{i}", (x, y, P), s_ * 1.3, seed=100 + i, flowers=fl)


def level_1():
    """Holz: Fachwerkhaus mit blauem Schindeldach, Glockentuermchen, Fahne."""
    P = plinth(s=3.3, h=0.22)
    x0, x1, y0, y1 = -1.05, 1.0, -1.3, 1.22
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zf = P + 0.24
    FOOT.append((x0, x1, y0, y1))
    box("fuss", (cx, cy, P + 0.12), (x1 - x0 + 0.1, y1 - y0 + 0.1, 0.24), wallmat("stone_d"), bev=0.04)
    zt = zf + 1.32
    box("haus", (cx, cy, (zf + zt) / 2), (x1 - x0, y1 - y0, zt - zf), "plaster", bev=0.03)
    for (px, py) in ((x1, y1), (x1, y0), (x0, y1)):
        box("pfosten", (px, py, (zf + zt) / 2), (0.15, 0.15, zt - zf), "wood_d", olw=OLW_S)
    box("rahm_x", fp('x', x1, cy, zt - 0.06, 0.02), fs('x', y1 - y0, 0.12, 0.06), "wood_d", olw=OLW_S)
    box("rahm_y", fp('y', y1, cx, zt - 0.06, 0.02), fs('y', x1 - x0, 0.12, 0.06), "wood_d", olw=OLW_S)
    box("mitte_y", fp('y', y1, cx, zf + 0.62, 0.02), fs('y', x1 - x0, 0.10, 0.06), "wood_d", olw=OLW_S)
    beam('y', y1 + 0.02, (x0 + 0.1, zf + 0.66), (cx - 0.32, zt - 0.1), 0.09, "wood_d")
    beam('y', y1 + 0.02, (x1 - 0.1, zf + 0.66), (cx + 0.32, zt - 0.1), 0.09, "wood_d")
    door('x', x1, cy, zf - 0.02, 0.58, 0.92, wood="wood", frame="wood_d", studs="iron")
    for u in (y0 + 0.44, y1 - 0.44):
        window('x', x1, u, zf + 0.68, 0.36, 0.42, sill="wood", shutters="roof_l", name=f"fx{u:.1f}", box_=True)
    window('y', y1, cx, zf + 0.32, 0.34, 0.30, name="fy")
    rh = 1.02
    gp = gable_roof("dach", (cx, cy, zt - 0.04), x1 - x0, y1 - y0, rh, "roof", axis='y', over=0.2, rows=3,
                    cap="wood_d", gable="plaster")
    beam('y', gp + 0.02, (x0 + 0.12, zt - 0.02), (cx, zt + rh - 0.3), 0.08, "wood_d", name="giebel_b1")
    beam('y', gp + 0.02, (x1 - 0.12, zt - 0.02), (cx, zt + rh - 0.3), 0.08, "wood_d", name="giebel_b2")
    window('y', gp + 0.03, cx, zt + 0.3, 0.22, 0.22, name="giebelfenster")
    box("kamin", (cx - 0.45, cy - 0.6, zt + 0.5), (0.3, 0.3, 0.9), "stone_d", bev=0.03)
    box("kamin_top", (cx - 0.45, cy - 0.6, zt + 0.97), (0.38, 0.38, 0.08), "stone")
    SMOKE.append(Vector((cx - 0.45, cy - 0.6, zt + 1.04)))
    tz0 = zt + rh - 0.3
    tb = 0.52
    tc = (cx, cy + 0.15)
    box("turm_fuss", (tc[0], tc[1], tz0 + 0.06), (tb + 0.06, tb + 0.06, 0.12), "wood_d")
    box("turm", (tc[0], tc[1], tz0 + 0.36), (tb, tb, 0.48), "plaster", bev=0.02)
    for face, plane, u in (('x', tc[0] + tb / 2, tc[1]), ('y', tc[1] + tb / 2, tc[0])):
        fprism("turm_off" + face, face, plane, [(u - 0.13, tz0 + 0.17), (u + 0.13, tz0 + 0.17)]
               + arc(u, tz0 + 0.42, 0.13, 0, 180), 0.02, "dark", olw=None)
    # Glocke haengt vor der Tueroeffnung des Tuermchens und laeutet ab und zu
    for face, q in (('x', (tc[0] + tb / 2 + 0.03, tc[1], tz0 + 0.24)), ('y', (tc[0], tc[1] + tb / 2 + 0.03, tz0 + 0.24))):
        with fx_layer("glocke_" + face, "front_cut", swing=13.0, period=1.1, ring=9.0, pivot=(q[0], q[1], q[2] + 0.24)):
            lathe("glocke_" + face, q, [(0.10, 0), (0.075, 0.06), (0.055, 0.15), (0.0, 0.19)], "gold", n=14, olw=OLW_S,
                  shadow=False)
            sphere("kloeppel_" + face, (q[0], q[1], q[2] - 0.015), 0.03, "gold_l", seg=8, olw=None, shadow=False)
    cone_roof("turmdach", (tc[0], tc[1], tz0 + 0.6), 0.52, 0.66, "roof", rows=2, n=4, a0=math.pi / 4)
    fz = tz0 + 0.6 + 0.62
    flag("fahne", (tc[0], tc[1], fz), HMAX[1] - fz - 0.09, L=0.74, H=0.36)
    barrel("fass", (1.25, 1.25, P))
    box("kiste", (1.35, 0.76, P + 0.16), (0.32, 0.32, 0.32), "wood", bev=0.03, rz=12)
    lantern("laterne", (1.3, -1.25, P))
    woodpile("holz", (1.32, -0.8, P), rz=90)
    garden(P, [(0.42, 1.37, 0.85, "flower"), (-1.28, 1.36, 0.8, None)])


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
    door('x', x1, cy - 0.05, P + 0.2, 0.6, 0.72, wood="wood", frame="stone_d", vous="stone", key="stone_d",
         studs="iron", lamps="glass", lamp_sides=(-1,))
    window('x', x1, y1 - 0.36, P + 0.55, 0.3, 0.32, frame="stone_d", sill="stone_d", name="eg1", lintel="stone_d")
    window('x', X1, cy - 0.05, z1 + 0.44, 0.34, 0.34, sill="wood", shutters="roof_l", name="og1", box_=True)
    window('x', X1, Y1 - 0.36, z1 + 0.44, 0.3, 0.34, sill="wood", name="og2")
    window('y', y1, cx - 0.35, P + 0.55, 0.3, 0.32, frame="stone_d", name="egy", lintel="stone_d")
    window('y', Y1, cx + 0.05, z1 + 0.44, 0.34, 0.34, sill="wood", shutters="roof_l", name="ogy", box_=True)
    rh = 0.98
    gp = gable_roof("dach", (cx + 0.04, cy + 0.04, zt - 0.04), x1 - x0 + 0.08, y1 - y0 + 0.08, rh, "roof", axis='x',
                    over=0.2, rows=3, cap="wood_d", gable="plaster")
    beam('x', gp + 0.02, (y0 + 0.08, zt - 0.02), (cy + 0.04, zt + rh - 0.3), 0.08, "wood_d", name="giebel_b1")
    beam('x', gp + 0.02, (Y1 - 0.08, zt - 0.02), (cy + 0.04, zt + rh - 0.3), 0.08, "wood_d", name="giebel_b2")
    window('x', gp + 0.03, cy + 0.04, zt + 0.3, 0.26, 0.24, arch=True, name="giebelfenster")
    box("kamin", (x0 + 0.4, cy + 0.5, zt + 0.5), (0.28, 0.28, 0.9), "stone_d", bev=0.03)
    box("kamin_top", (x0 + 0.4, cy + 0.5, zt + 0.96), (0.36, 0.36, 0.07), "stone")
    SMOKE.append(Vector((x0 + 0.4, cy + 0.5, zt + 1.02)))
    # Uhrturm an der linken Bildecke (+X/-Y), frei sichtbar
    tc = (0.62, -1.2); ts = 0.74
    tt = sq_tower("uhrturm", tc, ts, P, 2.95, "stone", roof=None, trim="stone_d")
    quoins(tc[0] + ts / 2, tc[1] + ts / 2, P, tt - 0.12, "stone_d", name="t_eck")
    clock('x', tc[0] + ts / 2, tc[1], tt - 0.38, 0.27, name="uhr")
    window('x', tc[0] + ts / 2, tc[1], P + 1.2, 0.2, 0.36, frame="stone_d", arch=True, cross=False, name="tfx",
           vous="stone_d")
    fprism("t_schall", 'y', tc[1] + ts / 2, [(tc[0] - 0.12, tt - 0.6), (tc[0] + 0.12, tt - 0.6)]
           + arc(tc[0], tt - 0.36, 0.12, 0, 180), 0.02, "dark", olw=None)
    cone_roof("uhrturm_dach", (tc[0], tc[1], tt - 0.04), (ts / 2 + 0.13) * math.sqrt(2), 0.78, "roof", rows=2, n=4,
              a0=math.pi / 4, tip="gold")
    fz = tt - 0.04 + 0.78 * 0.98
    flag("fahne", (tc[0], tc[1], fz), HMAX[2] - fz - 0.09, L=0.74, H=0.36, pole="iron")
    lantern("lat1", (1.32, -0.6, P))
    barrel("fass", (-0.2, 1.47, P))
    barrel("fass2", (0.2, 1.5, P), r=0.15, h=0.32)
    box("kiste", (-0.62, 1.5, P + 0.15), (0.3, 0.3, 0.3), "wood", bev=0.03, rz=-10)
    garden(P, [(1.38, 0.98, 0.8, "flower"), (-1.32, 1.42, 0.75, None)])


def level_3():
    """Metall: Steinhalle mit Stahlbeschlaegen, Uhrturm mit Spitzhelm, zwei Rundtuerme."""
    PAL["stone"] = ("#D9D4CC", (0.62, 0.62, 0.86), 0, False)
    P = plinth(s=3.5, h=0.26)
    x0, x1, y0, y1 = -1.1, 1.0, -1.15, 1.1
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 1.4, "stone", base="stone_d", trim="steel")
    door('x', x1, cy, P + 0.2, 0.64, 0.86, wood="wood_d", frame="steel", band="steel", vous="stone_d", key="steel",
         studs="steel")
    for u in (y0 + 0.4, y1 - 0.4):
        window('x', x1, u, P + 0.78, 0.3, 0.52, frame="iron", arch=True, cross=False, name=f"hx{u:.1f}",
               vous="stone_d", key="steel")
    for u in (x0 + 0.5, x1 - 0.5):
        window('y', y1, u, P + 0.78, 0.3, 0.52, frame="iron", arch=True, cross=False, name=f"hy{u:.1f}",
               vous="stone_d", key="steel")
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
    # Schmiede-Esse: Rauch und Funken
    ec = (0.55, 0.62)
    box("esse", (ec[0], ec[1], zt + 0.42), (0.3, 0.3, 0.84), wallmat("stone_d"), bev=0.03)
    box("esse_top", (ec[0], ec[1], zt + 0.86), (0.38, 0.38, 0.08), "steel", olw=OLW_S)
    SMOKE.append(Vector((ec[0], ec[1], zt + 0.93)))
    PARTS.append(dict(at=Vector((ec[0], ec[1], zt + 1.45)), w=0.35, h=1.0, n=6, period=1.7, kind="ember", color="#FF9A3C"))
    banner_wall('y', y1, 0.0, zt - 0.2, w=0.32, h=0.66, name="ban3")
    garden(P, [(1.42, 0.78, 0.75, "flower"), (1.42, -0.62, 0.7, None), (0.35, 1.45, 0.75, "white")])


def level_4():
    """Magie: Burg mit rundem Bergfried, schwebende Kristalle, magischer Ring."""
    P = plinth(s=3.44, h=0.22, tiers=2, trim=None)
    x0, x1, y0, y1 = -1.15, 1.0, -1.15, 1.05
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    zt = hall("halle", x0, x1, y0, y1, P, 1.18, "stone", base="stone_d", trim="stone_d")
    crenels_rect("zinne", (cx, cy), x1 - x0 + 0.08, y1 - y0 + 0.08, zt, "stone")
    door('x', x1, cy, P + 0.2, 0.62, 0.8, wood="wood_d", frame="stone_d", band="iron", vous="stone", key="crystal",
         studs="iron")
    for u in (y0 + 0.38, y1 - 0.38):
        window('x', x1, u, P + 0.74, 0.28, 0.46, frame="stone_d", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}", vous="stone", key="crystal")
    for u in (x0 + 0.45, x1 - 0.45):
        window('y', y1, u, P + 0.74, 0.28, 0.46, frame="stone_d", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}", vous="stone", key="crystal")
    kc = (-0.3, -0.3)
    kt = rd_tower("bergfried", kc, 0.68, P, 2.5, "stone", roof=None, band="stone_d", win="glass_m")
    crenels_round("bf_zinne", kc, 0.74, kt, "stone", n=10)
    cone_roof("bf_dach", (kc[0], kc[1], kt + 0.12), 0.78, 1.15, "roof", rows=3, n=20)
    with fx_layer("spitzkristall", "front", move=(0, -3), period=3.4, phase=0.0):
        crystal("spitzkristall", (kc[0], kc[1], kt + 1.25), 0.15, 0.12, HMAX[4] - (kt + 1.25) - 0.08, fx=True,
                shadow=False)
    torus("magiering", (kc[0], kc[1], kt + 0.58), 1.0, 0.045, "glass_m", rot=(14, -10, 0), olw=OLW_S, fx=True,
          shadow=False)
    for i, (du, dz, sc_) in enumerate(((-1.55, 3.1, 1.0), (1.5, 3.45, 0.85), (0.15, 4.15, 0.7))):
        p = Vector((kc[0], kc[1], 0)) + R_SCR * du
        with fx_layer(f"schwebe{i}", "front", move=(0, -5), period=2.8 + 0.6 * i, phase=0.31 * i):
            crystal(f"schwebe{i}", (p.x, p.y, dz), 0.13 * sc_, 0.22 * sc_, 0.36 * sc_,
                    tilt=(0, 18 * (1 - 2 * (i % 2)), 0), fx=True, shadow=False)
    rc = Vector((kc[0], kc[1], kt + 0.58)); rm = Euler((math.radians(14), math.radians(-10), 0)).to_matrix()
    ORBITS.append(dict(c=rc, u=rm @ Vector((1.0, 0, 0)), v=rm @ Vector((0, 1.0, 0)), n=5, period=7.0, r=0.13,
                       color="#FFFFFF", kind="star"))
    PARTS.append(dict(at=Vector((kc[0], kc[1], kt + 0.3)), w=2.6, h=2.6, n=9, period=4.6, kind="mote", color="#A5F3FF"))
    twinkle((kc[0], kc[1], HMAX[4] - 0.15), 0.22, "#D9FBFF")
    banner_wall('y', y1, cx, zt - 0.1, w=0.32, h=0.62, name="ban1")
    rd_tower("eckturm", (x1, y0), 0.3, P, 1.75, "stone", roof="roof", roof_h=0.72, rows=2, tip="glass_m",
             win="glass_m")
    rd_tower("eckturm2", (x0, y1), 0.3, P, 1.75, "stone", roof="roof", roof_h=0.72, rows=2, tip="glass_m",
             win="glass_m")
    flag("fahne1", (1.52, -1.0, P), 1.05, L=0.58, H=0.32, pole="iron")
    flag("fahne2", (-1.45, 1.45, P), 1.0, L=0.58, H=0.32, pole="iron")
    garden(P, [(1.28, 0.78, 0.7, "flower"), (0.3, 1.28, 0.7, None)])


def level_5():
    """Legendaer: weisse Burg mit Gold, vier Ecktuerme, Kronen-Bergfried."""
    PAL["stone"] = ("#ECE8E1", (0.66, 0.66, 0.90), 0, False)
    P = plinth(s=3.44, h=0.22, tiers=2, trim="gold", side="stone_d")
    x0, x1, y0, y1 = -1.1, 1.1, -1.1, 1.1
    zt = hall("halle", x0, x1, y0, y1, P, 1.25, "stone", base="stone_d", trim="gold")
    door('x', x1, 0.0, P + 0.2, 0.62, 0.86, wood="roof", frame="gold", band="gold", vous="stone_d", key="gold",
         studs="gold")
    for u in (-0.6, 0.6):
        window('x', x1, u, P + 0.74, 0.26, 0.48, frame="gold", arch=True, cross=False, name=f"hx{u:.1f}",
               vous="stone_d", key="gold")
        window('y', y1, u, P + 0.74, 0.26, 0.48, frame="gold", arch=True, cross=False, name=f"hy{u:.1f}",
               vous="stone_d", key="gold")
    hip_roof("dach", (0, 0, zt - 0.04), x1 - x0, y1 - y0, 0.62, "roof", ridge=0.3, over=0.14, rows=2)
    for nm, (tx, ty) in (("et1", (x1, y0)), ("et2", (x0, y1)), ("et4", (x0, y0))):
        rd_tower(nm, (tx, ty), 0.34, P, 1.9, "stone", roof="roof", roof_h=0.9, rows=2, band="gold", tip="gold",
                 win="glass" if nm != "et4" else None)
    banner_wall('y', y1, 0.0, zt - 0.12, w=0.3, h=0.6, name="ban2")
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
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        if math.cos(a - math.pi / 4) > 0.3:
            twinkle((kc[0] + 0.74 * math.cos(a), kc[1] + 0.74 * math.sin(a), cz + 0.18), 0.14)
    twinkle((kc[0], kc[1], top + 0.56), 0.24, "#FFF3C4")
    PARTS.append(dict(at=Vector((kc[0], kc[1], cz + 0.5)), w=2.4, h=1.9, n=7, period=4.2, kind="star", color="#FFE08A"))
    flag("fahne1", (1.52, -1.0, P), 1.05, L=0.56, H=0.31, pole="gold")
    flag("fahne2", (-1.45, 1.45, P), 0.95, L=0.56, H=0.31, pole="gold")
    garden(P, [(1.3, 0.95, 0.7, "flower"), (0.95, 1.3, 0.7, "white")])


def level_6():
    """Himmel: Marmorburg, schwebender Turm ueber Lichtsaeule, Wolken, Himmelsinseln."""
    P = plinth(s=3.44, h=0.22, tiers=2, trim="gold", side="stone_d", top="pave", curb="marble")
    x0, x1, y0, y1 = -1.1, 1.1, -1.1, 1.1
    zt = hall("halle", x0, x1, y0, y1, P, 1.2, "marble", base="stone_d", trim="gold")
    door('x', x1, 0.0, P + 0.2, 0.62, 0.84, wood="roof", frame="gold", band="gold", vous="stone", key="gold",
         studs="gold", lamps="glass_m")
    for u in (-0.62, 0.62):
        window('x', x1, u, P + 0.72, 0.26, 0.46, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}", vous="stone", key="gold")
        window('y', y1, u, P + 0.72, 0.26, 0.46, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}", vous="stone", key="gold")
    hip_roof("dach", (0, 0, zt - 0.04), x1 - x0, y1 - y0, 0.55, "roof", ridge=0.3, over=0.14, rows=2)
    kc = (-0.15, -0.15)
    kt = rd_tower("turm", kc, 0.6, zt - 0.4, 1.05, "marble", roof=None, band="gold", win="glass_m")
    cyl("turm_kappe", (kc[0], kc[1], kt), 0.66, 0.08, "gold", n=20, olw=OLW_S)
    cyl("lichtsaeule", (kc[0], kc[1], kt + 0.08), 0.2, 0.62, "glass_m", n=16, olw=OLW_S, shadow=False)
    fz = kt + 0.62
    # schwebender Turm: eigene Ebene, schwebt sanft ueber der Lichtsaeule
    with fx_layer("schwebeturm", "front", move=(0, -3), period=4.2, phase=0.0):
        lathe("schwebe_fuss", (kc[0], kc[1], fz - 0.3), [(0.0, 0.0), (0.42, 0.28), (0.52, 0.34)], "gold", n=20,
              olw=OLW)
        ft = rd_tower("schwebeturm", kc, 0.5, fz + 0.04, 0.82, "marble", roof=None, band="gold", win="glass_m")
        cone_roof("schwebe_dach", (kc[0], kc[1], ft - 0.04), 0.66, HMAX[6] - ft - 0.04 - 0.34, "roof", rows=3,
                  n=20, tip="gold")
    # Wolken: zwei vor dem Turm, eine dahinter; sie ziehen langsam hin und her
    with fx_layer("wolke_h", "back", move=(-10, 0), period=13.0, phase=0.4):
        cloud("wolke_h", Vector((kc[0], kc[1], kt + 1.45)) + R_SCR * 0.55 - TO_CAM * 0.7, 0.5, seed=9)
    for i, (du, dz, s_, mv, per) in enumerate(((-0.95, kt + 0.72, 0.62, 9, 10.0), (0.98, kt + 0.55, 0.58, -8, 11.5))):
        p = Vector((kc[0], kc[1], dz)) + R_SCR * du + TO_CAM * 0.35
        with fx_layer(f"wolke{i}", "front", move=(mv, 0), period=per, phase=0.25 * i):
            cloud(f"wolke{i}", p, s_, seed=i + 3)
    for side, nm in ((-1, "insel_l"), (1, "insel_r")):
        p = Vector((kc[0], kc[1], 0)) + R_SCR * (side * 2.1) - TO_CAM * 0.2
        iz = 2.55 if side < 0 else 2.95
        with fx_layer(nm, "back", move=(0, -4), period=5.0 + side * 0.7, phase=0.5 if side > 0 else 0.0):
            island(nm, (p.x, p.y, iz), r=0.36)
            rd_tower(nm + "_turm", (p.x, p.y), 0.16, iz + 0.04, 0.42, "marble", roof="roof", roof_h=0.42, rows=1,
                     tip="gold")
    # Weisse Voegel kreisen um den Turm
    ORBITS.append(dict(c=Vector((kc[0], kc[1], kt + 1.05)), u=Vector((1.55, 0, 0)), v=Vector((0, 1.55, 0.25)), n=3, period=11.0,
                       r=0.2, color="#FFFFFF", kind="bird"))
    PARTS.append(dict(at=Vector((kc[0], kc[1], kt + 0.4)), w=0.7, h=0.9, n=5, period=2.4, kind="mote", color="#C8FAFF"))
    banner_wall('y', y1, 0.0, zt - 0.12, w=0.34, h=0.62, name="ban1")
    garden(P, [(1.3, 0.95, 0.7, "white"), (0.95, 1.3, 0.7, "flower")])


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
    door('x', x1, cy, P + 0.2, 0.62, 0.84, wood="iron", frame="steel", band="steel", vous="stone_d", key="glass_m",
         studs="steel")
    for u in (y0 + 0.4, y1 - 0.4):
        window('x', x1, u, P + 0.76, 0.26, 0.48, frame="steel", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}", vous="stone_d", key="glass_m")
    for u in (x0 + 0.45, x1 - 0.45):
        window('y', y1, u, P + 0.76, 0.26, 0.48, frame="steel", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}", vous="stone_d", key="glass_m")
    kc = (-0.32, -0.32); ks = 0.9
    kt = sq_tower("blitzturm", kc, ks, P, 3.75, "stone", roof=None, trim="steel")
    for face, plane, u in (('x', kc[0] + ks / 2, kc[1]), ('y', kc[1] + ks / 2, kc[0])):
        window(face, plane, u, kt - 0.55, 0.24, 0.5, frame="steel", glass="glass_m", arch=True, cross=False,
               name="bt" + face)
    cone_roof("bt_dach", (kc[0], kc[1], kt - 0.04), (ks / 2 + 0.14) * math.sqrt(2), 1.25, "roof", rows=3, n=4,
              a0=math.pi / 4)
    rod = kt - 0.04 + 1.15
    cyl("blitzstab", (kc[0], kc[1], rod), 0.035, 0.62, "steel", n=8, olw=OLW_S)
    sphere("blitzkugel", (kc[0], kc[1], rod + 0.66), 0.1, "glass_m", seg=14, olw=OLW_S, shadow=False)
    POINTS["stab"] = Vector((kc[0], kc[1], rod + 0.66))
    # Gewitterwolken hinter dem Blitzturm: ziehen langsam; Blitze zeichnet die App (verzweigt, flackernd)
    cz = rod + 0.45
    for i, du in enumerate((-0.75, 0.75)):
        p = Vector((kc[0], kc[1], cz + 0.12 * i)) + R_SCR * du - TO_CAM * 0.2
        with fx_layer(f"gewitter{i}", "back", move=(6 if i == 0 else -6, 0), period=9.0 + 1.3 * i, phase=0.3 * i):
            bot = cloud(f"gewitter{i}", p, 0.78, seed=11 + i, puffs=8)
        POINTS[f"w{i}"] = bot + R_SCR * (0.28 if i == 0 else -0.28) + TO_CAM * 0.1
    for side in (-1, 1):
        tx, ty = (x1, y0) if side < 0 else (x0, y1)
        t2 = rd_tower(f"seitenturm{side}", (tx, ty), 0.3, P, 1.95, "stone", roof="roof", roof_h=0.72, rows=2,
                      tip="steel", win="glass_m")
        POINTS[f"turm{side}"] = Vector((tx, ty, t2 - 0.04 + 0.72 * 1.12))
    LIGHTNING.update(every=3.4, color="#C9F6FF", bolts=[
        dict(a="w0", b="stab", layer="gewitter0"), dict(a="w1", b="stab", layer="gewitter1"),
        dict(a="w0", b="turm-1", layer="gewitter0"), dict(a="w1", b="turm1", layer="gewitter1")])
    ARCS.append(dict(at=POINTS["stab"], r=0.34, color="#C9F6FF"))
    PARTS.append(dict(at=Vector((kc[0], kc[1], cz - 1.75)), w=2.9, h=3.5, n=22, period=1.15, kind="rain",
                      color="#BFD9FF"))
    banner_wall('y', y1, cx, zt - 0.12, w=0.32, h=0.62, m="roof", trim="steel", name="ban1")
    for k, y in enumerate((-0.78, 0.72)):
        lantern(f"laterne{k}", (1.32, y, P), glass="glass_m")


def level_8():
    """Sonne: Sandstein-Palast, goldene Zwiebelkuppeln, Sonnenscheibe."""
    PAL["stone"] = ("#F3E3C4", (0.70, 0.62, 0.84), 0, False)
    PAL["pave"] = ("#E2CFA8", (0.66, 0.60, 0.84), 0, False)
    P = plinth(s=3.44, h=0.22, tiers=2, trim="gold", side="stone_d", curb="stone")
    x0, x1, y0, y1 = -1.1, 1.1, -1.1, 1.1
    zt = hall("palast", x0, x1, y0, y1, P, 1.22, "stone", base="stone_d", trim="gold")
    crenels_rect("brustwehr", (0, 0), x1 - x0 + 0.08, y1 - y0 + 0.08, zt, "stone", mer=0.14, gap=0.12, h=0.18)
    door('x', x1, 0.0, P + 0.2, 0.66, 0.88, wood="roof", frame="gold", band="gold", vous="stone_d", key="gold",
         studs="gold")
    for u in (-0.62, 0.62):
        window('x', x1, u, P + 0.74, 0.28, 0.5, frame="gold", arch=True, cross=False, name=f"hx{u:.1f}",
               vous="stone_d", key="gold")
        window('y', y1, u, P + 0.74, 0.28, 0.5, frame="gold", arch=True, cross=False, name=f"hy{u:.1f}",
               vous="stone_d", key="gold")
    kc = (-0.12, -0.12)
    dt = rd_tower("trommel", kc, 0.66, zt - 0.3, 2.0, "roof", roof=None, band="gold", win="glass", n=24)
    cyl("trommel_kranz", (kc[0], kc[1], dt), 0.72, 0.1, "gold", n=24, olw=OLW_S)
    for k in range(10):                            # goldene Lisenen gliedern die blaue Trommel
        a = 2 * math.pi * (k + 0.5) / 10 + math.pi / 4
        rod(f"lisene{k}", (kc[0] + 0.665 * math.cos(a), kc[1] + 0.665 * math.sin(a), zt),
            (kc[0] + 0.665 * math.cos(a), kc[1] + 0.665 * math.sin(a), dt), 0.032, "gold", n=8, olw=OLW_S, shadow=False)
    PARTS.append(dict(at=Vector((kc[0], kc[1], dt + 1.1)), w=3.0, h=2.4, n=8, period=4.4, kind="star", color="#FFE38C"))
    sun_disc("sonne", Vector((kc[0], kc[1], dt + 1.25)) - TO_CAM * 0.85, 0.98, spin=7.0)
    onion("kuppel", (kc[0], kc[1], dt + 0.08), 0.84, 2.05, m="gold", tip=True)
    for side in (-1, 1):
        tx, ty = (x1, y0) if side < 0 else (x0, y1)
        t2 = rd_tower(f"minarett{side}", (tx, ty), 0.24, P, 2.0, "stone", roof=None, band="gold", win="glass")
        cyl(f"minarett{side}_kranz", (tx, ty, t2), 0.3, 0.08, "gold", n=16, olw=OLW_S)
        onion(f"minarett{side}_kuppel", (tx, ty, t2 + 0.06), 0.3, 0.68, m="roof", tip=True)
    banner_wall('y', y1, 0.0, zt - 0.1, w=0.34, h=0.62, name="ban1")
    flag("fahne2", (-1.45, 1.45, P), 1.0, L=0.58, H=0.32, pole="gold")
    flag("fahne", (1.52, -1.0, P), 1.05, L=0.58, H=0.32, pole="gold")
    garden(P, [(1.3, 0.95, 0.7, "flower"), (0.95, 1.3, 0.7, "flower")])


def level_9():
    """Kosmos: Sternenkuppel, Armillarsphaere, Mondsichel, Sterntuerme."""
    PAL["stone"] = ("#ECE7F6", (0.68, 0.64, 0.92), 0, False)
    PAL["stone_d"] = ("#9C93B8", (0.66, 0.62, 0.90), 0, False)
    PAL["pave"] = ("#D3CBE6", (0.66, 0.62, 0.90), 0, False)
    PAL["dome"] = ("#4B3FA8", (0.56, 0.52, 0.86), 0, False)
    PAL["roof"] = ("#2F5BC0", (0.50, 0.55, 0.84), 0, False)
    PAL["planet"] = ("#5DA8FF", (0.52, 0.60, 0.90), 0, False)
    P = plinth(s=3.44, h=0.22, tiers=2, trim="gold", side="stone_d", curb="stone")
    x0, x1, y0, y1 = -1.1, 1.1, -1.1, 1.1
    zt = hall("halle", x0, x1, y0, y1, P, 1.2, "stone", base="stone_d", trim="gold")
    door('x', x1, 0.0, P + 0.2, 0.62, 0.86, wood="dome", frame="gold", band="gold", vous="stone_d", key="gold",
         studs="gold", lamps="glass_m")
    for u in (-0.62, 0.62):
        window('x', x1, u, P + 0.72, 0.26, 0.48, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}", vous="stone_d", key="gold")
        window('y', y1, u, P + 0.72, 0.26, 0.48, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}", vous="stone_d", key="gold")
    hip_roof("dach", (0, 0, zt - 0.04), x1 - x0, y1 - y0, 0.5, "roof", ridge=0.3, over=0.14, rows=2)
    kc = (-0.15, -0.15)
    dt = rd_tower("trommel", kc, 0.72, zt - 0.3, 2.3, "stone", roof=None, band="gold", win="glass_m", n=24)
    prof = [(0.8, 0.0)] + [(0.8 * math.cos(math.radians(a)), 0.98 * math.sin(math.radians(a)))
                           for a in range(10, 91, 10)]
    lathe("kuppel", (kc[0], kc[1], dt), prof, "dome", n=28, olw=OLW)
    for k, (az, el, q) in enumerate(((-52, 22, 0.11), (-24, 40, 0.09), (-14, 10, 0.12), (10, 27, 0.14), (32, 46, 0.09),
                                     (40, 14, 0.11), (66, 28, 0.09), (-44, 50, 0.07))):
        a, e = math.radians(45 + az), math.radians(el)
        p = Vector((kc[0] + 0.8 * math.cos(e) * math.cos(a), kc[1] + 0.8 * math.cos(e) * math.sin(a),
                    dt + 0.98 * math.sin(e))) + CAMD * 0.13
        cam_prism(f"kuppelstern{k}", p, star_pts(q, q * 0.36, 4, 90), 0.02, "gold_l", olw=None, shadow=False)
        if k % 3 == 0:
            TWINKLES.append(dict(at=p, r=0.13, color="#FFF6D0"))
    cyl("laterne", (kc[0], kc[1], dt + 0.9), 0.14, 0.24, "gold", n=12, olw=OLW_S)
    pz = dt + 1.78
    # Armillarsphaere: Planet mit Ringen schwebt auf und ab, der Stab reicht bis in den Planeten
    with fx_layer("planet", "front", move=(0, -3), period=4.6, phase=0.0):
        sphere("planet", (kc[0], kc[1], pz), 0.27, "planet", seg=20, olw=OLW, fx=True)
        torus("ring1", (kc[0], kc[1], pz), 0.52, 0.03, "gold", rot=(70, 0, 45), olw=OLW_S, fx=True, shadow=False)
        torus("ring2", (kc[0], kc[1], pz), 0.5, 0.03, "gold", rot=(70, 0, -45), olw=OLW_S, fx=True, shadow=False)
        torus("ring3", (kc[0], kc[1], pz), 0.46, 0.025, "gold", rot=(12, 0, 0), olw=OLW_S, fx=True, shadow=False)
    cyl("armillar_stab", (kc[0], kc[1], dt + 1.1), 0.03, 0.56, "gold", n=8, olw=OLW_S)
    mc = Vector((kc[0], kc[1], dt + 2.3)) - TO_CAM * 0.7 + R_SCR * 1.02
    with fx_layer("mond", "back", move=(0, -4), period=6.0, phase=0.5):
        crescent("mond", mc, 0.56)
    for side in (-1, 1):
        tx, ty = (x1, y0) if side < 0 else (x0, y1)
        t2 = rd_tower(f"sternturm{side}", (tx, ty), 0.28, P, 1.95, "stone", roof="dome", roof_h=0.95, rows=3,
                      band="gold", tip=None, win="glass_m")
        cam_prism(f"sternturm{side}_stern", (tx, ty, t2 + 1.06), star_pts(0.17, 0.06, 4, 90), 0.05, "gold",
                  olw=OLW_S, shadow=False)
        GLOWS.append(dict(at=Vector((tx, ty, t2 + 1.06)) + TO_CAM * 0.05, r=0.26, color="#FFF0B8"))
    pc = Vector((kc[0], kc[1], pz))
    ORBITS.append(dict(c=pc, u=R_SCR * 0.78, v=TO_CAM * 0.70 + Vector((0, 0, 0.22)), n=1, period=6.5, r=0.12,
                       color="#FFE9A6", kind="ball"))
    ORBITS.append(dict(c=pc, u=R_SCR * 1.0, v=TO_CAM * -0.9 + Vector((0, 0, 0.3)), n=3, period=9.0, r=0.1,
                       color="#BFE3FF", kind="star"))
    for du, dz_, rr in ((-1.5, 0.2, 0.17), (-1.1, 0.85, 0.12), (-1.75, -0.45, 0.12), (1.75, -0.35, 0.16), (0.72, 0.62, 0.11)):
        TWINKLES.append(dict(at=pc + R_SCR * du + Vector((0, 0, dz_)), r=rr, color="#FFF6D0"))
    PARTS.append(dict(at=pc + Vector((0, 0, -0.2)), w=3.6, h=1.4, n=1, period=7.5, kind="meteor", color="#EAF6FF"))
    banner_wall('y', y1, 0.0, zt - 0.12, w=0.34, h=0.62, m="dome", name="ban1")
    garden(P, [(1.3, 0.95, 0.7, "white"), (0.95, 1.3, 0.7, None)])


def level_10():
    """Goettlich: Marmor-Kathedralburg, Kristallkrone, Heiligenschein, Strahlenkranz."""
    PAL["crystal"] = ("#BFF4FF", (0.50, 0.72, 0.96), 1.0, False)
    P = plinth(s=3.44, h=0.24, tiers=2, trim="gold", side="stone_d", curb="marble", top="pave")
    x0, x1, y0, y1 = -1.05, 1.05, -1.05, 1.05
    zt = hall("halle", x0, x1, y0, y1, P, 1.2, "marble", base="stone_d", trim="gold")
    door('x', x1, 0.0, P + 0.2, 0.64, 0.88, wood="roof", frame="gold", band="gold", vous="stone", key="gold",
         studs="gold")
    for u in (-0.6, 0.6):
        window('x', x1, u, P + 0.72, 0.26, 0.48, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hx{u:.1f}", vous="stone", key="gold")
        window('y', y1, u, P + 0.72, 0.26, 0.48, frame="gold", glass="glass_m", arch=True, cross=False,
               name=f"hy{u:.1f}", vous="stone", key="gold")
    hip_roof("dach", (0, 0, zt - 0.04), x1 - x0, y1 - y0, 0.5, "roof", ridge=0.3, over=0.14, rows=2)
    for nm, (tx, ty) in (("et1", (x1, y0)), ("et2", (x0, y1)), ("et4", (x0, y0))):
        rd_tower(nm, (tx, ty), 0.32, P, 1.9, "marble", roof="roof", roof_h=0.9, rows=2, band="gold", tip="gold",
                 win="glass_m" if nm != "et4" else None)
    kc = (-0.15, -0.15)
    strahlenkranz((kc[0], kc[1], zt + 2.3), 1.16, tief=1.1, hoehe=-0.05, weit=1.66, q=1.05)
    kt = rd_tower("bergfried", kc, 0.64, zt - 0.4, 1.95, "marble", roof=None, band="gold", win="glass_m", n=24)
    cyl("bf_ring", (kc[0], kc[1], kt - 0.95), 0.68, 0.08, "gold", n=24, olw=OLW_S)
    cone_roof("bf_dach", (kc[0], kc[1], kt - 0.04), 0.8, 1.05, "roof", rows=3, n=24)
    ct = kt - 0.04 + 1.0
    for k in range(6):
        a = 2 * math.pi * k / 6
        crystal(f"krone{k}", (kc[0] + 0.24 * math.cos(a), kc[1] + 0.24 * math.sin(a), ct + 0.12), 0.11, 0.1, 0.52,
                tilt=(18 * math.sin(a), -18 * math.cos(a), 0), shadow=False)
    crystal("hauptkristall", (kc[0], kc[1], ct + 0.3), 0.27, 0.24, HMAX[10] - (ct + 0.3) - 0.85, shadow=False)
    for part in ("back", "front"):
        with fx_layer(f"schein_{part}", part, move=(0, -3), period=4.0, phase=0.0):
            torus(f"heiligenschein_{part}", (kc[0], kc[1], ct + 0.95), 0.62, 0.05, "gold", rot=(18, -12, 0),
                  olw=OLW_S, shadow=False, fx=True, part=part)
    GLOWS.append(dict(at=Vector((kc[0], kc[1], ct + 0.75)) + TO_CAM * 0.3, r=0.55, color="#BFF4FF"))
    hm = Euler((math.radians(18), math.radians(-12), 0)).to_matrix()
    ORBITS.append(dict(c=Vector((kc[0], kc[1], ct + 0.95)), u=hm @ Vector((0.62, 0, 0)), v=hm @ Vector((0, 0.62, 0)), n=4,
                       period=5.5, r=0.12, color="#FFF6D0", kind="star"))
    PARTS.append(dict(at=Vector((kc[0], kc[1], zt + 1.0)), w=3.4, h=3.0, n=7, period=5.0, kind="mote", color="#FFF3C4"))
    PARTS.append(dict(at=Vector((kc[0], kc[1], ct + 0.6)), w=1.6, h=2.0, n=6, period=3.6, kind="star", color="#E8FCFF"))
    twinkle((kc[0], kc[1], HMAX[10] - 0.95), 0.26, "#E8FCFF")
    banner_wall('y', y1, 0.0, zt - 0.12, w=0.34, h=0.62, name="ban1")
    flag("fahne1", (1.45, -0.95, P), 0.95, L=0.56, H=0.31, pole="gold")
    flag("fahne2", (-0.95, 1.45, P), 0.95, L=0.56, H=0.31, pole="gold")
    garden(P, [(1.3, 0.62, 0.7, "white"), (0.62, 1.3, 0.7, "white")])


def projv(c, v):
    """Weltvektor v am Punkt c -> Bildvektor (0..1 der Leinwand) und Tiefe zur Kamera."""
    a, b = proj(c), proj(Vector(c) + Vector(v))
    return [round(b[0] - a[0], 5), round(b[1] - a[1], 5)]


LEVEL_FN = {1: level_1, 2: level_2, 3: level_3, 4: level_4, 5: level_5, 6: level_6, 7: level_7, 8: level_8,
            9: level_9, 10: level_10}


# ---------------------------------------------------------------- Lauf
import json


def run(slug, level_fn, levels):
  """Rendert die Stufen eines Gebaeudes: Grundbild, Effekt-Ebenen und <name>.json nach OUT."""
  os.makedirs(OUT, exist_ok=True)
  for L in levels:
      setup_scene()
      if RES >= 2000:
          bpy.context.scene.eevee.taa_render_samples = 32   # 2-fach verkleinert -> weiter glatt
      PAL.clear(); PAL.update(BASE_PAL)
      reset_registers()
      CUR_H[0] = HMAX[L]
      level_fn[L]()
      if "pivot" in WAFFE:                          # auch schraeg gestellt muss die Waffe ins Budget passen
          for k in (0, RICHTUNGEN // 8, RICHTUNGEN // 4):
              drehen(k); check_budget(L)
          drehen(0)
      else:
          check_budget(L)
      check_drehung(L, WAFFE.get("frei", ()))
      add_auto_layers()
      add_outlines()
      stem = os.path.join(OUT, f"menschen_{slug}_l{L:02d}_{TAG}")
      # Kamera auswerten, BEVOR Punkte projiziert werden (sonst erst beim ersten Rendern -> falsche Lage bei ONLY)
      bpy.context.view_layer.update()
      must(proj((0, 0, 1))[1] < proj((0, 0, 0))[1] - 0.01, f"L{L}: Kamera nicht ausgewertet, Punkte waeren falsch")
      if not (ONLY and os.path.exists(stem + ".png")):
          render(L, stem + ".png")
      meta = dict(level=L, res=RES, frame_display_width=484, anchor=[0.5, 0.7768], layers=[],
                  glows=[dict(at=proj(g["at"]), r=g["r"], color=g["color"], offen=g.get("offen", False)) for g in GLOWS],
                  smoke=[proj(p_) for p_ in SMOKE], points={k: proj(v) for k, v in POINTS.items()},
                  lightning=None,
                  clocks=[dict(c=proj(k["c"]), u=projv(k["c"], k["u"]), v=projv(k["c"], k["v"])) for k in CLOCKS],
                  twinkles=[dict(at=proj(t["at"]), r=t["r"], color=t["color"]) for t in TWINKLES],
                  orbits=[dict(c=proj(o["c"]), u=projv(o["c"], o["u"]), v=projv(o["c"], o["v"]),
                               du=round(Vector(o["u"]).dot(CAMD), 3), dv=round(Vector(o["v"]).dot(CAMD), 3),
                               n=o["n"], period=o["period"], r=o["r"], color=o["color"], kind=o["kind"]) for o in ORBITS],
                  parts=[dict(at=proj(q["at"]), w=q["w"], h=q["h"], n=q["n"], period=q["period"], kind=q["kind"],
                              color=q["color"], offen=q.get("offen", False)) for q in PARTS],
                  arcs=[dict(at=proj(q["at"]), r=q["r"], color=q["color"]) for q in ARCS])
      if "schuss" in WAFFE:
          q = WAFFE["muendung"]
          meta["schuss"] = dict(WAFFE["schuss"], muendung=[proj(drehen(k) @ q) for k in range(RICHTUNGEN)] if "pivot" in WAFFE else [proj(q)])
      for fxd in FX:
          if "turn" in fxd["motion"]:
              bilder = []
              for k in range(RICHTUNGEN):
                  bilder.append(f"{stem}_fx_{fxd['name']}_r{k:02d}.png")
                  if ONLY and os.path.exists(bilder[-1]) and not fxd["name"].startswith(ONLY):
                      continue
                  drehen(k)
                  if not render(L, bilder[-1], fxd):
                      print(f"L{L} {fxd['name']} Richtung {k}: ganz verdeckt")
              drehen(0)
              meta["layers"].append(dict(name=fxd["name"], files=[os.path.basename(b) for b in bilder], z="front", **fxd["motion"]))
              continue
          lp = f"{stem}_fx_{fxd['name']}.png"
          if ONLY and os.path.exists(lp) and not fxd["name"].startswith(ONLY):
              pass                                   # Bild vom letzten Lauf bleibt gueltig
          elif not render(L, lp, fxd):
              os.remove(lp)
              continue
          mo = dict(fxd["motion"])
          if "pivot" in mo:
              mo["pivot"] = proj(mo["pivot"])
          meta["layers"].append(dict(name=fxd["name"], file=os.path.basename(lp), z="back" if fxd["z"] == "back" else "front", **mo))
      if LIGHTNING:
          meta["lightning"] = dict(LIGHTNING)
      with open(stem + ".json", "w", encoding="utf-8") as fh:
          json.dump(meta, fh, indent=1)
      print("DONE", stem + ".png", "Ebenen:", [f["name"] for f in FX])


if __name__ == "__main__":
    run("town-hall", LEVEL_FN, LEVELS)
