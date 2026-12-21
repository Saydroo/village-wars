# -*- coding: utf-8 -*-
"""BOGENSCHUETZE (Menschen-Koenigreich) - Anime-Referenz-Figur, Sheet v12 (2026-12-21).

Anime-Look wie der abgenommene Milizionaer v09 (militia_figur.py): gleicher
Koerper (Gambeson-Rumpf, Polster-Schultern, verjuengte Beine, Stiefel mit
Stulpe, Rock mit gewelltem Saum, Faeustlings-Faeuste), gleiche Cel-Shader,
Konturen und Anime-Augen/-Haar-Bauweise. Anders sind nur Ausruestung und Gesicht:

  v12 (Nutzer 2026-12-21, Referenzbild "mach den Bogenschuetzen eher so"):
  * KAPUZE "robinhood" ohne Feder, vorne bis unten offen; darunter Pony,
    Seitenstraehnen und dunkles Haar
  * ernstes Gesicht: schmalere Augen (Lidkante innen tiefer), gerade Brauen,
    kurzer dunkler Bart + schmaler Schnauzer (Bauweise Milizionaer v09, kurz)
  * SCHULTERUMHANG in Koenigsblau mit Zackensaum und Goldborte, Brosche vorne
  * LEDERWAMS statt blauer Tunika, helle Leinenaermel mit Aufschlag,
    Armschienen an BEIDEN Unterarmen, Gurt mit Stahlschnalle + Guerteltasche
  * RECURVEBOGEN aufrecht in der linken Faust (>= 60 % der Koerperhoehe),
    Spitzen nach aussen geschwungen, Ledergriff, Goldspitzen
  * KOECHER ueber der LINKEN Schulter, Pfeile mit heller Befiederung;
    Koecherriemen schraeg ueber die Brust (linke Schulter -> rechte Huefte)

Aufruf:
  blender -b --factory-startup --python archer_figur.py -- <outdir> [stage]
  stage: check | asserts | sheet (4 Ansichten + Gesicht) | gesicht | spiel (az315)
Posen und Bildfolgen folgen nach Abnahme des Referenz-Sheets.
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cartoon_parts as cp

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
assert argv, "Ausgabeordner fehlt: -- <outdir> [stage]"
OUT = argv[0]
stage = argv[1] if len(argv) >= 2 else "check"
# v06: "anime" als drittes Argument -> Anime-Look (Cel-Shading, Konturen, Anime-
# Gesicht/-Haar). Ohne das Argument entsteht unveraendert der Soft-Look v05.
ANIME = True   # Bogenschuetze gibt es nur im Anime-Look (ART_STYLE 2026-12-21)
# Posen (PROMPT_TEMPLATES 2 Schritt B): "pose=idle|walk|attack|victory".
# Ohne Argument entsteht unveraendert die Referenz-Figur (Sheet v09).
POSE = next((a.split("=", 1)[1] for a in argv[2:] if a.startswith("pose=")), "ref")
assert POSE in ("ref", "idle", "walk", "attack", "victory"), f"unbekannte Pose {POSE}"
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
# v12 dunkleres Haar (Referenzbild); gilt nur in diesem Prozess
cp.COL_HAIR = (0.085, 0.050, 0.028)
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
M["STEEL"] = cp.mat("steel", (0.35, 0.385, 0.43), rough=0.62, metal=0.35, spec=0.3)  # v02 etwas dunkler (Hut las weiss)
# v12 (Referenzbild): dunkles Lederwams, helle Leinenaermel, helle Befiederung
M["JERKIN"] = cp.mat("leath_wams", (0.105, 0.042, 0.020), rough=0.7)
M["LINEN"] = cp.mat("linen", (0.80, 0.70, 0.52), rough=0.9)
M["FLETCH"] = cp.mat("fletch", (0.86, 0.82, 0.72), rough=0.9)

# === KONSTANTEN (identisch zum abgenommenen Archer) ===========================
HEAD_S = 0.90
CHIN_Z = 1.57
WRIST_Z = 0.97
HAND_S = 0.98                              # v02: groessere Haende (ART_STYLE 2.1)
SH = {"R": Vector((+0.39, 0.0, 1.36)), "L": Vector((-0.39, 0.0, 1.36))}  # v02 breiter
END_R = 0.085                              # Arm-Ende im Faust-Blob (wie Archer)
BLOB_SEMI = Vector((0.130, 0.103, 0.170)) * HAND_S

# === POSE: ruhiger Stand (Referenz-Sheet) =====================================
# Faustmitten wie beim abgenommenen Milizionaer v09 (gleiche Armlaenge).
# Links = Bogenfaust: Ringmitte = Bogenachse (aufrecht).
FIST_C = {"R": Vector((0.80, -0.02, 0.75)), "L": Vector((-0.795, 0.06, 0.745))}
# Faust-Orientierung (Faeustlings-Faust W4, lokal z = Griffachse): rechts wie
# die abgenommene Milizionaer-Faust (leer, Knoechel aussen-vorn); links die
# Bogenfaust: Griffachse senkrecht, Handruecken aussen-vorn zur Spielkamera
# az315 (gleiche Lage wie die Schildfaust des Milizionaers).
HAND_AX_R = Vector((math.sin(math.radians(20.0)), math.sin(math.radians(4.0)),
                    math.cos(math.radians(20.0)))).normalized()
ROT = {
    "R": cp.orient_matrix(-HAND_AX_R, Vector((-0.5, -0.866, 0.0)), mirror=True),
    "L": cp.orient_matrix(Vector((0, 0, -1)), Vector((0.707, -0.707, 0.0))),
}
LU, LF = 0.28, 0.46
STRIDE = {"R": 0.0, "L": 0.0}     # Fuss-Versatz nach vorn (+y) am Boden
SPREAD = 0.0                      # Fuss-Versatz nach aussen am Boden
TOE_OUT_P = None
MOUTH_OPEN = False
MOUTH_CURVE = -0.010              # Mundlinie: < 0 ernst (Referenz), > 0 Laecheln
LIFT = {"R": 0.0, "L": 0.0}
DZ = 0.0
WALK_LIFT, WALK_BOB = 0.10, 0.03
POLE = {}
PALM_R = None
# Faust folgt dem Unterarm (Handgelenk -> Knoechel = Ellbogen -> Faust), Wert
# = Richtung der Handflaeche (Zughand beim Spannen, Jubelfaust beim Sieg)
ROT_FOLLOW = {}
# Bogen: Achse der Wurfarme, Kruemmungsrichtung (Sehne -> Holz), Sehnenabstand
# am Griff, Griff-Lage TAU0 (Anteil der Bogenlaenge unter der Faustmitte; None
# = Referenz: untere Spitze auf z 0.06). Angriff: AIM = Schussrichtung, NOCK =
# Nockpunkt (Sehne in der Zughand), YAW = Koerperdrehung fuer den Export.
BOW_AX = Vector((0, 0, 1))
E_OUT = -Vector((0.22, 0.165, 0.0)).normalized()
D_EFF = Vector((0.22, 0.165, 0.0)).length
TAU0 = None
AIM = NOCK = ARROW_Q = None
YAW = 0.0
# Auszug des Schusspfeils (Angriff): voller Auszug der abgenommenen Pose und
# Auszug des aktuellen Schluesselbilds (Bildfolge)
DRAW_FULL = DRAW = 0.0
# Loesen: Zughand schwingt um REL_BACK entgegen der Schussrichtung nach hinten
# und um REL_OFF (Welt) zur Seite
REL_BACK, REL_OFF = 0.22, (0.0, 0.04, -0.02)
# Spannen: neuer Pfeil eingelegt, Zughand schon am Kinn (wie beim Zielen -
# weiter vorn schnitte der kurze Chibi-Arm den Umhang), der Bogenarm schiebt
# den Bogen erst noch hinaus (gebeugt, Bogen um den fehlenden Auszug naeher)
SPANN_DRAW = 0.70
SPANN_POLE_L = (-1.0, -0.3, -0.3)   # Ellbogenrichtung des Bogenarms beim Spannen (None = wie Zielen)


def bow_frame(ax, out):
    """Bogenachse + Kruemmungsrichtung, out senkrecht zur Achse gemacht."""
    ax = Vector(ax).normalized()
    out = Vector(out)
    return ax, (out - ax * out.dot(ax)).normalized()


if POSE != "ref":
    # PROMPT_TEMPLATES 1 Schritt B (Archer-Posenbibliothek):
    #   idle    "relaxed standing pose, bow held loosely at the side, slight smile"
    #   walk    "mid-stride walking pose, bow in left hand"
    #   attack  "drawing the bow, arrow nocked, aiming slightly upward ..., both
    #            eyes open and visible"
    #   victory "raising bow overhead with one arm, cheering"
    # Spielkameras az45/az135 (Spiegelbilder fuer az315/az225, wie beim
    # Milizionaer). Der Bogen haengt links (Kamera-ferne Seite) und steht seitlich
    # ueber die Silhouette hinaus; seine Ebene steht zu beiden Kameras ~45 Grad
    # (Kruemmung nach aussen -x), damit der Schwung in beiden Ansichten liest.
    P = {
        # Stand: Bogen locker in der linken Faust, fast senkrecht, oben leicht
        # nach aussen geneigt. Gehalten wie beim Schuss (v10): Holzbogen nach
        # VORN, Sehne nach HINTEN. Von vorn (az45) liest das als D mit Holz
        # aussen und Sehne zum Koerper, von hinten (az135) liegt die Sehne zur
        # Kamera und das Holz woelbt sich nach vorn. (v09 hatte das Holz rein
        # seitlich nach aussen - von hinten sah das weiter verkehrt aus.)
        "idle": dict(fist={"R": (0.79, 0.02, 0.77), "L": (-0.90, 0.10, 0.92)},
                     pole={"R": (0.6, -0.8, 0.0), "L": (-0.5, -1.0, 0.0)},
                     bow_ax=(-0.28, 0.0, 1.0), bow_out=(-0.3, 1.0, 0.0), tau0=0.40,
                     smile=0.012),
        "walk": dict(fist={"R": (0.79, 0.04, 0.78), "L": (-0.90, 0.13, 0.92)},
                     pole={"R": (0.6, -0.8, 0.0), "L": (-0.5, -1.0, 0.0)},
                     bow_ax=(-0.28, 0.0, 1.0), bow_out=(-0.3, 1.0, 0.0), tau0=0.40,
                     stride={"R": 0.30, "L": -0.30}),
        # Sieg: linker Arm schraeg hochgereckt, Bogen senkrecht in der Faust
        # (wie die Referenz, nur nach oben gespiegelt: Unterarm kommt schraeg von
        # innen, Sehne aussen, Wurfarme biegen vom Arm weg) und ueberragt die
        # Kapuze; rechte Faust zum Jubel hochgereckt (V-Pose); Jubelmund
        "victory": dict(fist={"R": (0.90, 0.10, 1.84), "L": (-0.95, 0.08, 1.80)},
                        pole={"R": (1.0, -0.3, -0.6), "L": (-1.0, -0.2, -0.6)},
                        follow={"R": (-1.0, 0.0, 0.2)},
                        bow_ax=(0.15, 0.0, 1.0), bow_out=(1.0, 0.0, 0.0), tau0=0.42,
                        grip_up=True, mouth=True),
        # Angriff: seitlicher Schuetzenstand (Koerper um YAW gedreht, im Spiel zeigt
        # der Pfeil zum Ziel), Bogenarm gestreckt, Pfeil vor Brust/Kinn gespannt
        "attack": dict(yaw=90.0, elev=8.0, grip=(-0.92, 0.50, 1.34), cant=25.0, draw=0.95,
                       pole={"R": (1.0, 0.0, 0.0), "L": (-0.6, -0.5, -1.0)},
                       follow={"R": (0.0, -1.0, 0.0)},
                       spread=0.10, stride={"R": -0.10, "L": 0.12}, toe=20.0),
    }[POSE]
    if POSE == "walk" and PHASE is not None:
        # Laufzyklus auf der Stelle: t=0 = abgenommene Laufpose (rechter Fuss
        # vorn); Schwungbein hebt ab, Rumpf wippt, die Arme pendeln gegengleich
        _c, _s = math.cos(2 * math.pi * PHASE), math.sin(2 * math.pi * PHASE)
        _fR, _fL = P["fist"]["R"], P["fist"]["L"]
        P = dict(P, stride={"R": 0.30 * _c, "L": -0.30 * _c},
                 fist={"R": (_fR[0], _fR[1] - 0.10 * _c, _fR[2]), "L": (_fL[0], _fL[1] + 0.08 * _c, _fL[2])})
        DZ = -WALK_BOB * (1 + math.cos(4 * math.pi * PHASE)) / 2
        LIFT = {"R": WALK_LIFT * max(0.0, -_s) - DZ, "L": WALK_LIFT * max(0.0, _s) - DZ}
    POLE = {k: Vector(v) for k, v in P["pole"].items()}
    ROT_FOLLOW = {k: Vector(v) for k, v in P.get("follow", {}).items()}
    if POSE == "attack":
        YAW = P["yaw"]
        _y, _e = math.radians(YAW), math.radians(P["elev"])
        AIM = Vector((-math.sin(_y) * math.cos(_e), math.cos(_y) * math.cos(_e), math.sin(_e)))
        # Bogenachse senkrecht zum Pfeil, um den Pfeil gekippt (cant > 0: obere
        # Spitze in Brustrichtung nach vorn, weg vom Gesicht)
        _ax0 = Vector((0, 0, 1)) - AIM * AIM.z
        BOW_AX = (Matrix.Rotation(math.radians(P["cant"]), 3, AIM) @ _ax0).normalized()
        E_OUT = AIM.copy()
        # Bildfolge (Export): KEY 0 = Zielen (abgenommen, voller Auszug),
        # 1 = Loesen (Pfeil fort, Sehne gerade, Wurfarme entspannt, die Zughand
        # schwingt am Kinn vorbei nach hinten), 2 = Spannen (neuer Pfeil
        # eingelegt, Bogenarm noch gebeugt). Die Wurfarme biegen mit dem Auszug.
        DRAW_FULL = P["draw"]
        DRAW = {0: DRAW_FULL, 1: DRAW_FULL, 2: SPANN_DRAW}[KEY]
        D_EFF = {0: 0.34, 1: 0.26, 2: 0.26 + 0.08 * DRAW / DRAW_FULL}[KEY]
        TAU0 = 0.45
        GRIP_P = Vector(P["grip"])
        if KEY == 2:
            # Nock + Zughand bleiben wie beim Zielen, der Bogen sitzt naeher
            GRIP_P = GRIP_P + AIM * (DRAW - DRAW_FULL)
        # Pfeil liegt auf der Bogenfaust (0.19 ueber der Faustmitte) und seitlich
        # neben dem Griffstueck (Kameraseite); Nock = Auszug hinter dem Bogen
        _lat = AIM.cross(BOW_AX).normalized()
        if _lat.y < 0:
            _lat = -_lat
        ARROW_Q = GRIP_P + BOW_AX * 0.215 + _lat * 0.062
        NOCK = ARROW_Q - AIM * DRAW - _lat * 0.062
        FIST_C = {"L": GRIP_P, "R": NOCK - AIM * 0.04 - BOW_AX * 0.03}
        if KEY == 2 and SPANN_POLE_L is not None:
            POLE["L"] = Vector(SPANN_POLE_L)
        if KEY == 1:
            # Loesen: kein Pfeil, Sehne gerade; Zughand schwingt nach hinten
            FIST_C["R"] = FIST_C["R"] - AIM * REL_BACK + Vector(REL_OFF)
            NOCK = None
        ROT = {"L": cp.orient_matrix(-BOW_AX, Vector((0.707, -0.707, 0.0))),
               "R": cp.orient_matrix(-BOW_AX, Vector((0.0, -1.0, 0.0)), mirror=True)}
    else:
        FIST_C = {k: Vector(v) for k, v in P["fist"].items()}
        BOW_AX, E_OUT = bow_frame(P["bow_ax"], P["bow_out"])
        D_EFF = 0.26
        TAU0 = P["tau0"]
        # Bogenfaust: Ringachse = Bogenachse; kommt der Unterarm von unten
        # (grip_up), zeigt Handgelenk -> Knoechel nach oben
        ROT = {"L": cp.orient_matrix(BOW_AX if P.get("grip_up") else -BOW_AX,
                                     Vector((0.707, -0.707, 0.0))),
               "R": ROT["R"]}
    STRIDE = P.get("stride", STRIDE)
    SPREAD = P.get("spread", 0.0)
    TOE_OUT_P = P.get("toe")
    MOUTH_OPEN = P.get("mouth", False)
    MOUTH_CURVE = P.get("smile", MOUTH_CURVE)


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
    if POSE != "ref":
        ELBOW[side] = ik_elbow(side)
    if side in ROT_FOLLOW:
        ROT[side] = cp.orient_matrix((FIST_C[side] - ELBOW[side]).normalized(), ROT_FOLLOW[side],
                                     mirror=(side == "R"))
    BLOB_C[side] = FIST_C[side] + ROT[side] @ (Vector((0.0, -0.010, 0.0)) * HAND_S)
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
head, head_objs = cp.build_head(M, with_hair=True, with_neck=False, brow_tilt=0.0)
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


# === v05 HAAR-STRAEHNEN (Nutzer 2026-12-20: Bart, Kopf- und Nackenhaar
# "viel zu glatt"). Grobe, plastische Straehnen statt glatter Schalen:
# runde Wuelste mit schmaler V-Rille dazwischen + gezackte Spitzen an den
# Kanten. ART_STYLE 2.3 (keine Einzelhaare, nichts unter 4 px): Straehnen-
# breite LOCK_W ~0.15 Einheiten = ~4 px bei 80 px Figurhoehe.
LOCK_W = 2 * math.pi / 14   # Straehnenbreite (rad, ~6 px bei 80 px); ganze Zahl
                            # Straehnen rundum -> keine Naht am Hinterkopf
LOCK_A = 0.018         # Wulsthoehe
TIP_K = 1.0            # Laenge der Straehnen-Spitzen
if ANIME:
    # v06 Anime-Haar: wenige grosse, glatte Bueschel mit langen Spitzen statt
    # feiner Rillen (die werden im Cel-Shading zu unruhigem Gekritzel)
    LOCK_W = 2 * math.pi / 8
    LOCK_A = 0.005
    TIP_K = 2.0


def _hash(k):
    x = math.sin(k * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)


def lock_at(u, z, w=LOCK_W):
    """Winkel u (rad) + Hoehe z -> (Wulst 0..1, Spitze 0..1, Straehnen-Index).
    Ungleich breite Straehnen (sin-Verzerrung in u) und S-Schwung (sin in z),
    damit es nicht wie Cord oder ein Kuerbis aussieht. Spitze = Dreieck
    (spitz zulaufende Straehnen-Enden an Kanten)."""
    phi = u / w + 0.5 + 0.28 * math.sin(2.0 * u + 1.1) + 0.32 * math.sin(4.5 * z + 0.7)
    k = math.floor(phi); f = phi - k
    return math.sin(math.pi * f) ** 0.55, (1.0 - abs(2.0 * f - 1.0)) ** 1.5, k


def ell_normal(p, c, r):
    d = p - c
    return Vector((d.x / r[0] ** 2, d.y / r[1] ** 2, d.z / r[2] ** 2)).normalized()


# === v12 KURZER BART + SCHNAUZER (Referenzbild: ernstes Gesicht, kurzer
# dunkler Bart). Bauweise Milizionaer v09 (Kugelschale unter dem Mund,
# Straehnen laufen zur Kinnspitze, Glanzband mit Zacken), aber KURZ: Spitzen
# nur BEARD_LEN der Milizionaer-Laenge, kein breiter Kiefer. Was unter dem
# Kapuzenstoff liegt, faellt nach dem Kapuzenbau weg. Nacken: unter der Kapuze.
BEARD_W = 0.62
BEARD_TIPS = (1.0, 0.78, 0.55, 0.34, 0.20)
BEARD_LEN = 0.15


def beard_lock(u, s_):
    """(Wulst, Spitze, Index) der Bart-Straehne; Index 0 = Mitte. Straehnen
    laufen nach unten zur Kinnspitze zusammen (u-Skalierung mit s_)."""
    phi = u * (1.0 + 0.30 * s_) / BEARD_W + 0.5
    k = math.floor(phi); f = phi - k
    return math.sin(math.pi * f) ** 0.55, (1.0 - abs(2.0 * f - 1.0)) ** 1.5, k


BEARD_TOP_FRONT, BEARD_RISE = -0.250, -0.06     # Oberkante knapp unter der Mundlinie,
# seitlich etwas TIEFER: Wangen frei, Bart nur an Kinn und Kieferlinie
# (kurzer, gepflegter Bart statt Vollbart-Band)
BEARD_R = (HR * HSX * 1.020, HR * HSY * 1.040, HR * HSZ * 1.025)
_BC = Vector((0.0, 0.012, -0.030)); _BRZ = BEARD_R[2]
beard = uv_sphere("bart", tuple(_BC), BEARD_R, M["HAIR"], segs=192, rings=120)
_c = BEARD_TOP_FRONT + BEARD_RISE * (HR * HSY)
bisect_keep(beard, (0, 0, _c), (0, BEARD_RISE, 1.0), keep_positive=False)
bisect_keep(beard, (0, -0.10, -0.05), (0, 1.0, 0.35), keep_positive=True)
_sb = beard.modifiers.new("s", 'SOLIDIFY'); _sb.thickness = 0.020; _sb.offset = -1
_beard_hd = {}; _beard_dk = {}; _beard_bn = {}
for v in beard.data.vertices:
    p0 = v.co.copy()
    nz = (p0.z - _BC.z) / _BRZ
    # Licht aus geglaetteter, nach vorn-oben gebogener Normale (wie v09)
    _beard_bn[v.index] = (ell_normal(p0, _BC, BEARD_R) + Vector((0.0, 0.25, 0.55))).normalized()
    s_ = max(0.0, min(1.0, (-nz - 0.30) / 0.70)) ** 1.4
    u = math.atan2(p0.x, p0.y - _BC.y)               # 0 = vorne
    ridge, tri, k = beard_lock(u, s_)
    _beard_hd[v.index] = -tri                        # Band erst nach der Verformung
    _dep = max(0.0, min(1.0, (-nz - 0.62) / 0.34))   # dunkle Keile zwischen den Spitzen
    _beard_dk[v.index] = 0.5 + (0.30 * _dep - tri) * 9.0 if _dep > 0.0 else 0.0
    v.co += ell_normal(p0, _BC, BEARD_R) * LOCK_A * (0.8 + 0.4 * _hash(k)) * ridge
    if s_ <= 0.0:
        continue
    tip = tri * 1.15 * BEARD_TIPS[min(abs(k), 4)]
    chin = math.exp(-(u / 0.55) ** 2)
    v.co.z -= s_ * BEARD_LEN * (0.095 * TIP_K * tip + 0.085 * chin)
    v.co.y += s_ * BEARD_LEN * 0.050 * chin
for v in beard.data.vertices:
    _t = -_beard_hd[v.index]
    _hw = 0.020 + 0.120 * _t ** 3.0
    _beard_hd[v.index] = 10.0 + 0.030 * (-(v.co.z - _BC.z) / _BRZ - 0.62 - _hw) / _hw
beard.data.materials[0] = M["BEARD"]
_hd = beard.data.attributes.new("hd", 'FLOAT', 'POINT')
_dk = beard.data.attributes.new("dk", 'FLOAT', 'POINT')
_bn = beard.data.attributes.new("bn", 'FLOAT_VECTOR', 'POINT')
for i_, val in _beard_hd.items():
    _hd.data[i_].value = val
    _dk.data[i_].value = _beard_dk[i_]
    _bn.data[i_].vector = _beard_bn[i_]
head_objs.append(beard)

# Schmaler Schnauzer: unter der Nase, an den Mundwinkeln vorbei in den Bart
SCHN_PROF = [(0.000, -0.138, 0.019), (0.034, -0.144, 0.023), (0.068, -0.158, 0.022),
             (0.096, -0.182, 0.018), (0.114, -0.212, 0.014), (0.124, -0.244, 0.011),
             (0.128, -0.272, 0.008)]
for sgn in (1, -1):
    head_objs.append(cp.tube([(Vector((sgn * x, cp.yface(sgn * x, z) + 0.008 - 0.04 * x, z)), r)
                              for x, z, r in SCHN_PROF],
                             f"schnauzer_{'R' if sgn > 0 else 'L'}", M["HAIR"], bevres=8))

# KOPFHAAR-Kalotte (Bauweise Milizionaer v05, glatt im Anime-Modus); unter der
# Kapuze wird sie nach dem Kapuzenbau entfernt, sichtbar bleibt der Haaransatz.
for _o in [o for o in head_objs if o.name == "haar"]:
    head_objs.remove(_o)
    bpy.data.objects.remove(_o, do_unlink=True)
HAIR_R = (HR * HSX * 1.02, HR * HSY * 1.02, HR * HSZ * 1.02)
haar = uv_sphere("haar", (0, 0, 0), HAIR_R, M["HAIR_BASE"] if ANIME else M["HAIR"], segs=192, rings=120)
_hb = bmesh.new(); _hb.from_mesh(haar.data)
_res = bmesh.ops.bisect_plane(_hb, geom=list(_hb.verts) + list(_hb.edges) + list(_hb.faces),
                              plane_co=(0, 0, 0.17), plane_no=(0, -0.30, 1), clear_inner=True)
for el in _res['geom_cut']:
    if isinstance(el, bmesh.types.BMVert):
        t = max(0.0, el.co.y) / HAIR_R[1]              # 1 vorne, 0 seitlich/hinten
        if t > 0.05:
            xn = max(-1.0, min(1.0, el.co.x / (HR * HSX)))
            el.co.z += t * (0.055 * abs(xn) - 0.020)   # wie Archer: Schlaefen hoch
_hb.normal_update(); _hb.to_mesh(haar.data); _hb.free()
for v in haar.data.vertices:
    p0 = v.co.copy()
    ridge, tri, k = lock_at(math.atan2(p0.x, p0.y), p0.z)
    # Anime: Kappe glatt (Struktur kommt von den Buescheln); die Wuelste schnitten
    # sonst am Haaransatz in die Haut -> ausgefranste Kante unter der Krempe
    v.co += ell_normal(p0, Vector(), HAIR_R) * LOCK_A * (0.8 + 0.4 * _hash(k)) * ridge * (0.0 if ANIME else 1.0)
    g = max(0.0, 1.0 - (p0.z - 0.17 - 0.30 * p0.y) / 0.07)       # Naehe zum Haaransatz
    v.co.z -= g * 0.042 * (0.0 if ANIME else TIP_K) * tri * (0.7 + 0.6 * _hash(k + 3))
_sh = haar.modifiers.new("s", 'SOLIDIFY'); _sh.thickness = 0.016; _sh.offset = -1
if ANIME:
    # Schale nach aussen statt in den Kopf -> kein Durchstossen der Haut am Rand
    _sh.thickness = 0.008; _sh.offset = 1
head_objs.append(haar)
# Nasen-Material (Anime-Nase unten) und Hilfsfunktion zum Entfernen von Kopfteilen
M["NOSE"] = cp.mat("nose", (0.81, 0.46, 0.32), rough=0.95)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)



# === v06 ANIME-GESICHT (nur mit Argument "anime") ============================
# Scharfe Anime-Augen: Augapfel oben schraeg abgeschnitten (innen tiefer ->
# entschlossener Blick, keine Kulleraugen), dicker Wimpernstrich mit Schwung
# am Aussenwinkel, hochovale Iris mit Verlauf + Pupille + zwei Glanzpunkte;
# schmale, spitz auslaufende Brauen; kleine Anime-Nase.
if ANIME:
    drop(("sklera", "iris", "glanz", "Braue_", "nase"))
    M["LASH"] = cp.mat("line_lash", (0.040, 0.020, 0.012), rough=0.9)
    M["IRIS_A"] = cp.mat("iris_anime", (0.16, 0.075, 0.03), rough=0.3)
    M["PUPIL"] = cp.mat("iris_pupil", (0.025, 0.010, 0.005), rough=0.3)
    M["BROW"] = cp.mat("hair_brow", cp.COL_HAIR, rough=0.95)
    # v12 ernster Blick (Referenzbild): Lidkante innen tiefer, Augen schmaler
    # als v11 -- zwischen freundlichem Archer v11 und grimmigem Milizionaer
    AEX, AEZ = 0.170, 0.030
    ARX, ARY, ARZ = 0.126, 0.058, 0.124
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

        ix, iz = ex - sgn * 0.012, AEZ - 0.012
        iy = eye_y(ix, iz) - 0.010
        head_objs.append(cp.sphere("iris", (ix, iy, iz), 1.0, M["IRIS_A"], scale=(0.066, 0.021, 0.090)))
        head_objs.append(cp.sphere("iris_pupille", (ix, iy + 0.009, iz - 0.006), 1.0, M["PUPIL"],
                                   scale=(0.029, 0.012, 0.044)))
        # Glanz: gross oben auf der Lichtseite (+x = Bild links), klein unten
        head_objs.append(cp.sphere("glanz", (ix + 0.025, iy + 0.020, iz + 0.030), 0.022, M["WHITE"]))
        head_objs.append(cp.sphere("glanz_klein", (ix - 0.023, iy + 0.016, iz - 0.044), 0.010, M["WHITE"]))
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
        # v12 Brauen: gerade und ernst, innen tiefer und kraeftiger, aussen
        # schmal auslaufend (weniger steil als beim Milizionaer)
        bpts = []
        for i in range(13):
            xn = -1 + 2 * i / 12
            x = sgn * (0.168 + 0.122 * xn)
            z = 0.142 + 0.026 * xn - 0.006 * xn * xn
            r = 0.020 * (1.0 - 0.60 * (xn + 1) / 2) + 0.004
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

    # === ARCHER-HAAR: unter der Kapuze schauen nur Pony und Seitenstraehnen
    # hervor (Kranz/Nacken liegen unter dem Stoff und entfallen). Ansatz unter
    # dem Kapuzenrand, Spitzen ueber den Brauen bzw. zwischen ihnen; flick hebt
    # die Spitzen leicht von der Stirn ab (Haar faellt unter dem Rand hervor).
    PONY = ((0.03, -0.02, 0.205, 0.118, 0.00), (0.40, 0.30, 0.244, 0.112, 0.05),
            (-0.38, -0.28, 0.250, 0.110, -0.05), (0.80, 0.74, 0.256, 0.100, 0.05),
            (-0.78, -0.72, 0.262, 0.100, -0.05))
    LN2 = ((-0.38, 0.40, 0.90), (0.30, 0.50, 0.94))
    for j, (u0, u1, z1, w0, sw) in enumerate(PONY):
        bueschel(f"bueschel_pony_{j}", u0, 0.420, u1, z1, w0, sway=sw, hl_t=0.64, ol_t=0.50,
                 lines=LN2, dk_t=0.36, flick=0.020)
    for j, (u0, z1, sw) in enumerate(((0.215, 0.268, 0.03), (-0.200, 0.264, -0.03),
                                      (0.610, 0.278, 0.05), (-0.590, 0.282, -0.05))):
        bueschel(f"bueschel_pony_deck_{j}", u0, 0.410, u0 + sw, z1, 0.080, off0=0.016, off1=0.046,
                 th0=0.024, sway=sw, hl_t=0.60, ol_t=0.40, lines=((0.05, 0.45, 0.90),), teeth=2)
    for sgn in (1, -1):
        sd = 'R' if sgn > 0 else 'L'
        # Seitenstraehne vor dem Ohr: rahmt das Gesicht, endet auf Wangenhoehe
        bueschel(f"bueschel_schlaefe_{sd}", sgn * 1.10, 0.400, sgn * 1.20, 0.020, 0.100, sway=sgn * 0.04,
                 hl_t=0.50, ol_t=0.45, lines=((0.10, 0.40, 0.90),), dk_t=0.34)
    # kleine Anime-Nase
    _nz = -0.070
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.010, _nz), 1.0, M["NOSE"],
                               scale=(0.050, 0.060, 0.056)))
    # v12 Mund: ernste, gerade Linie zwischen Schnauzer und Bart, Mundwinkel
    # leicht nach unten
    drop(("MundDecal",))
    _mz = -0.212
    head_objs.append(cp.decal_strip("MundDecal", [((-1 + 2 * i / 16) * 0.056,
                                                   _mz + MOUTH_CURVE * (-1 + 2 * i / 16) ** 2)
                                                  for i in range(17)],
                                    0.010, M["LINE"], head, offset=0.010))

# --- KAPUZE + GOLDFEDER (abgenommen, cartoon_parts.build_hood "robinhood") ----
# Kopf-lokal gebaut wie der Eisenhut des Milizionaers; der Kragen kommt separat
# (build_collar). build_hood prueft Sitz, sichtbare Stirn und Wandstaerke.
head_objs += cp.build_hood(M, head, style="robinhood", with_collar=False, op_bot=-0.70)
drop(("feder",))      # v12: Referenzbild ohne Feder (las im Anime-Look als Dorn)

# === OFFENER MUND (Sieg: Jubel) - Bauweise Milizionaer ========================
# Ersetzt die Mundlinie: dunkle Mundhoehle zwischen Schnauzer und Bart, oben
# Zahnreihe, unten Zunge; flach in den Bart eingesetzt (Rand steckt im Bart).
if MOUTH_OPEN:
    drop(("MundDecal",))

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

    MO_Z, MO_HX, MO_HZ, MO_HY = -0.234, 0.074, 0.056, 0.026
    _yf = max(_front_y(("kopf", "bart"), x_, z_) for x_ in (-0.04, 0.0, 0.04)
              for z_ in (MO_Z - MO_HZ * 0.8, MO_Z, MO_Z + MO_HZ * 0.8))
    MO_Y = _yf - 0.010
    head_objs.append(cp.sphere("mund_hoehle", (0, MO_Y, MO_Z), 1.0, M["MOUTH"],
                               scale=(MO_HX, MO_HY, MO_HZ)))
    head_objs.append(cp.sphere("mund_zaehne", (0, MO_Y + 0.015, MO_Z + 0.036), 1.0, M["WHITE"],
                               scale=(0.056, 0.011, 0.013)))
    head_objs.append(cp.sphere("mund_zunge", (0, MO_Y + 0.015, MO_Z - 0.032), 1.0, M["TONGUE"],
                               scale=(0.046, 0.011, 0.019)))
    print(f"MUND offen: Front y {_yf:.3f} -> Hoehle y {MO_Y:.3f}")

for o in list(head_objs):
    if o.type == 'MESH' and o.modifiers:
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=md.name)
            except Exception as e:
                print("modifier_apply skip", o.name, md.name, e)

# Haar-Kalotte unter der Kapuze entfernen: sie sitzt 0.018 ueber der Haut, die
# Kapuze nur 0.010 -> sie stiesse hinten und seitlich durch den Stoff. Jeder
# Kalotten-Punkt, dessen Strahl vom Kopfmittelpunkt nach aussen die Kapuze
# trifft, liegt unter dem Stoff (unsichtbar) und faellt weg; sichtbar bleibt
# nur der Haaransatz in der Kapuzenoeffnung.
_kap = next(o for o in head_objs if o.name == "kapuze")
_kbvh = BVHTree.FromPolygons([_kap.matrix_world @ v.co for v in _kap.data.vertices],
                             [list(p_.vertices) for p_ in _kap.data.polygons])
_hr = next(o for o in head_objs if o.name == "haar")
_hbm = bmesh.new(); _hbm.from_mesh(_hr.data)
_hdel = [v for v in _hbm.verts
         if _kbvh.ray_cast(Vector((0, 0, 0)), (_hr.matrix_world @ v.co).normalized(),
                           (_hr.matrix_world @ v.co).length + 0.08)[0] is not None]
bmesh.ops.delete(_hbm, geom=_hdel, context='VERTS')
_hbm.to_mesh(_hr.data); _hbm.free()
print(f"HAAR-KALOTTE: {len(_hdel)} Punkte unter der Kapuze entfernt, {len(_hr.data.vertices)} bleiben")
# v12 Bart ebenso: seitlich/unten liegt er unter dem Kapuzenstoff (unsichtbar)
# und stiesse sonst am Kiefer durch die Schale
_bd = next(o for o in head_objs if o.name == "bart")
_bbm = bmesh.new(); _bbm.from_mesh(_bd.data)
_bdel = [v for v in _bbm.verts
         if _kbvh.ray_cast(Vector((0, 0, 0)), (_bd.matrix_world @ v.co).normalized(),
                           (_bd.matrix_world @ v.co).length + 0.08)[0] is not None]
bmesh.ops.delete(_bbm, geom=_bdel, context='VERTS')
_bbm.to_mesh(_bd.data); _bbm.free()
print(f"BART: {len(_bdel)} Punkte unter der Kapuze entfernt, {len(_bd.data.vertices)} bleiben | "
      f"Attribute {sorted(a.name for a in _bd.data.attributes if a.name in ('hd', 'dk', 'bn'))}")

# (Offener Mund fuer Angriff/Sieg folgt mit den Posen.)

_loc_chin = min((head.matrix_world @ v.co).z for v in head.data.vertices)
head_cz = CHIN_Z - HEAD_S * _loc_chin
HEADM = Matrix.Translation((0, 0, head_cz)) @ Matrix.Scale(HEAD_S, 4)
cp.place(head_objs, HEADM)

# === KLEIDUNG v12 (Referenzbild): Lederwams statt blauer Tunika, helle
# Leinenaermel bis zum Ellbogen mit Aufschlag; statt Kragen ein Schulterumhang
# (unten, nach Armen und Riemen gebaut, weil er auf ihnen aufliegt).
if POSE == "ref":
    _sleeve_to = {"R": line_pt("R", 0.645), "L": line_pt("L", 0.645)}   # Rohr endet t 0.40
else:
    # Aermel endet wie beim Referenz-Arm ~0.17 unter der Schulter, entlang
    # des Oberarms (build_outfit: Rohr bis 0.62 * sleeve_to)
    _sleeve_to = {s: SH[s] + (ELBOW[s] - SH[s]).normalized() * (0.24 / 0.62) for s in ("R", "L")}
_outfit = cp.build_outfit(M, sleeve_to=_sleeve_to, shoulders={"R": SH["R"], "L": SH["L"]})

# --- v02: Rock + Stiefel aus build_outfit ersetzen, Aermelkappen polstern -------
def set_mat(o_, m_):
    o_.data.materials.clear()
    o_.data.materials.append(m_)


for _o in _outfit:
    if _o.name.startswith(("rock", "stiefel")):
        bpy.data.objects.remove(_o, do_unlink=True)
        continue
    if _o.name.startswith("aermel_kappe"):
        _o.scale = (1.10, 1.10, 1.06)             # gepolsterte Gambeson-Schulter
    if _o.name.startswith("aermel"):
        set_mat(_o, M["LINEN"])
    elif _o.name.startswith("tunika"):
        set_mat(_o, M["JERKIN"])
    elif _o.name.startswith("schnalle"):
        set_mat(_o, M["STEEL"])                    # Referenzbild: silberne Vierkantschnalle

# Umgeschlagener Aermelaufschlag (Rolle) am Aermelende, etwas dicker als der Aermel
for side in ("R", "L"):
    if POSE == "ref":
        _ra, _rb = line_pt(side, 0.375), line_pt(side, 0.415)
    else:
        _ue_ = (ELBOW[side] - SH[side]).normalized()
        _ra, _rb = SH[side] + _ue_ * 0.220, SH[side] + _ue_ * 0.260
    cp.rod(_ra, _rb, 0.141, M["LINEN"], f"aermel_rolle_{side}", verts=24)


def build_rock():
    """Rock mit GEWELLTEM Saum (6 Stoff-Lappen): Saumhoehe und Ausstellung
    wellen gemeinsam -> Falten nur als Silhouettenkante (ART_STYLE 2.3)."""
    evr = cp._steffen_eval(cp.TORSO_PROFILE)
    evF = cp._steffen_eval(cp.TORSO_FRONT)
    evB = cp._steffen_eval(cp.TORSO_BACK)
    Z0, NU, NR, LOBES = 0.83, 120, 12, 6
    bm = bmesh.new()
    grid = []
    for ir in range(NR):
        t = ir / (NR - 1)
        ring = []
        for iu in range(NU):
            u = 2 * math.pi * iu / NU
            w = math.cos(LOBES * u)
            hem = 0.565 - 0.022 * w
            z = Z0 + (hem - Z0) * t
            r = (cp._surf_r(evr, evF, evB, u, 0.82) + 0.028 + 0.10 * t ** 1.3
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
    o.data.materials.append(M["BLUE_D"])
    s_ = o.modifiers.new("s", 'SOLIDIFY'); s_.thickness = 0.018; s_.offset = 0
    return o


build_rock()

# v02 Hose statt nackter hautfarbener Beine (das las als Puppe/Steckfigur)
for side in ("R", "L"):
    _b = bpy.data.objects.get(f"bein_{side}")
    if _b is not None:
        _b.data.materials.clear()
        _b.data.materials.append(M["BLUE_D"])


def build_guertelriemen():
    """Schraeger Leder-Schulterriemen (rechte Schulter -> linke Huefte), vorne
    UND hinten auf der Rumpfoberflaeche: bricht die glatte Tonne, gibt der
    Figur eine Diagonale. Breite 0.075 -> bei 80 px ~2.5 px Kante, die Flaeche
    liest als Band (ART_STYLE: keine Muster, nur grosse Formen)."""
    evr = cp._steffen_eval(cp.TORSO_PROFILE)
    evF = cp._steffen_eval(cp.TORSO_FRONT)
    evB = cp._steffen_eval(cp.TORSO_BACK)
    HW, LIFT = 0.040, 0.030
    out = []
    for front, nm in ((True, "riemen_vorn"), (False, "riemen_hinten")):
        pts = []
        for i in range(25):
            t = i / 24
            x = -0.30 + (0.31 + 0.30) * t     # Archer: linke Schulter -> rechte Huefte
            z = 1.40 + (0.90 - 1.40) * t
            lo, hi = (0.0, math.pi) if front else (math.pi, 2 * math.pi)
            # u so suchen, dass die Oberflaeche bei x liegt (cos faellt monoton
            # vorne von 0..pi, hinten steigt er von pi..2pi)
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                xm = cp._surf_r(evr, evF, evB, mid, z) * math.cos(mid)
                if (xm > x) == front:
                    lo = mid
                else:
                    hi = mid
            u = 0.5 * (lo + hi)
            r = cp._surf_r(evr, evF, evB, u, z) + 0.022 + LIFT   # 0.022 = Tunika-Abstand
            pts.append((Vector((r * math.cos(u), r * math.sin(u), z)),
                        Vector((math.cos(u), math.sin(u), 0.0))))
        bm = bmesh.new(); rows = []
        for i, (P, n_) in enumerate(pts):
            T = (pts[min(i + 1, len(pts) - 1)][0] - pts[max(i - 1, 0)][0]).normalized()
            W = n_.cross(T).normalized()
            rows.append((bm.verts.new(P + W * HW), bm.verts.new(P - W * HW)))
        for a_, b_ in zip(rows, rows[1:]):
            bm.faces.new((a_[0], a_[1], b_[1], b_[0]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(nm, me); bpy.context.collection.objects.link(o)
        for p_ in me.polygons:
            p_.use_smooth = True
        o.data.materials.append(M["LEATH"])
        s_ = o.modifiers.new("s", 'SOLIDIFY'); s_.thickness = 0.020; s_.offset = 0
        bv = o.modifiers.new("b", 'BEVEL'); bv.width = 0.008; bv.segments = 2
        out.append(o)
    return out


build_guertelriemen()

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
            f"stiefel_stulpe_{side}", M["LEATH_D"], bevres=12)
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

# === ARMSCHIENEN an BEIDEN Unterarmen (v12 Referenzbild; koaxial, Archer-
# Bauweise). Beginnen knapp unter dem Aermelaufschlag (t 0.415), damit
# zwischen Umhangsaum und Schiene der helle Leinenaermel sichtbar bleibt.
BR_T = ((0.430, arm_r_at_t(0.430) + 0.004), (0.462, 0.140), (0.500, 0.135),
        (0.530, 0.128), (0.558, 0.118))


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
        cp.tube(ch, f"armschiene_{side}", M["LEATH"], bevres=16)
        for tA, tB in ((0.466, 0.490), (0.530, 0.554)):
            cp.rod(line_pt(side, tA), line_pt(side, tB), brac_r_at_t((tA + tB) / 2) + 0.003,
                   M["LEATH_D"], f"armschiene_{side}_riemen", verts=24)
    else:
        cp.tube([(fore_pt(side, q), r) for q, r in BRP], f"armschiene_{side}", M["LEATH"], bevres=16)
        for qA, qB in ((0.270, 0.330), (0.454, 0.514)):
            cp.rod(fore_pt(side, qA), fore_pt(side, qB), brp_r((qA + qB) / 2) + 0.003,
                   M["LEATH_D"], f"armschiene_{side}_riemen", verts=24)

# === v12 GUERTELTASCHE rechts vorn an der Huefte (Referenzbild) =============
def build_beutel():
    evr = cp._steffen_eval(cp.TORSO_PROFILE)
    evF = cp._steffen_eval(cp.TORSO_FRONT)
    evB = cp._steffen_eval(cp.TORSO_BACK)
    u = math.radians(38.0)
    zc = 0.722
    w = math.cos(6 * u)
    hem = 0.565 - 0.022 * w
    t = (0.83 - zc) / (0.83 - hem)
    r_rock = cp._surf_r(evr, evF, evB, u, 0.82) + 0.028 + 0.10 * t ** 1.3 + 0.016 * w * t * t
    hx, hy, hz = 0.065, 0.040, 0.060
    rc = r_rock + 0.009 + 0.008 + hy               # Rockschale aussen + Luft + halbe Tiefe
    out = []
    for nm, (dx, dy, dz), (sx, sy, sz), m_ in (
            ("beutel", (0.0, 0.0, 0.0), (hx, hy, hz), M["LEATH"]),
            ("beutel_klappe", (0.0, 0.006, hz - 0.012), (hx + 0.006, hy + 0.006, 0.026), M["LEATH_D"])):
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0, 0, 0))
        o = bpy.context.active_object; o.name = nm
        o.scale = (sx, sy, sz)
        bpy.ops.object.transform_apply(scale=True)
        bv = o.modifiers.new("b", 'BEVEL'); bv.width = 0.018; bv.segments = 3
        o.matrix_world = (Matrix.Translation((rc * math.cos(u), rc * math.sin(u), zc))
                          @ Matrix.Rotation(u - math.pi / 2, 4, 'Z')
                          @ Matrix.Translation((dx, dy, dz)))
        o.data.materials.append(m_)
        bpy.ops.object.shade_smooth()
        out.append(o)
    return out


build_beutel()

# === v12 SCHULTERUMHANG (Referenzbild): kurzer Umhang in Koenigsblau mit
# Zackensaum und Goldborte, vorne von einer Brosche gehalten. Form aus den
# ECHTEN Mesh-Punkten (Rumpf, Wams, Aermel, Arme, Riemen, Kapuzen-Unterkante):
# je Winkel faellt der Stoff vom hoechsten Auflagepunkt im Fenster darueber
# senkrecht nach unten -> liegt auf Schultern/Oberarmen, nichts stoesst durch.
UM_NDAG, UM_DAG, UM_TRIM = 12, 0.085, 0.055
UM_GAP, UM_FLARE, UM_TH, UM_WIN, UM_BELOW = 0.034, 0.012, 0.018, 0.30, 0.03
UM_GAP_TOP = 0.018
UM_SUP = ("rumpf", "tunika", "schulter", "aermel", "arm_", "armschiene", "riemen", "hals", "kapuze")
# Posen: der Umhang liegt nur auf Rumpf, Schulterkappen und dem Arm-Ansatz
# (UM_ARM_R um das Schultergelenk); wo ein Arm den Stoff kreuzt, hebt sich
# der Saum ueber den Arm (UM_LIFT Luft), mindestens UM_MIN_H Stoff bleibt.
# Kreuzt ein hoch gereckter Arm den Stoff ueber dieser Grenze, oeffnet sich
# dort ein Armschlitz (keine Flaeche in diesen Spalten).
UM_ARM = ("aermel", "arm_", "armschiene", "hand", "aermel_rolle")
UM_ARM_R, UM_LIFT, UM_MIN_H = 0.20, 0.03, 0.07
# haengender Arm (Faust deutlich unter der Schulter): Stoff liegt wie in der
# Referenz auf dem ganzen Arm; gehobener Arm: nur Ansatz + Saum-Anhebung
UM_RAISED = {s_: POSE != "ref" and FIST_C[s_].z > SH[s_].z - 0.35 for s_ in ("R", "L")}


def um_arm_side(name):
    """Seite eines Arm-Objekts ("R"/"L") aus dem Namen, sonst None."""
    for s_ in ("R", "L"):
        if name.endswith("_" + s_) or name.startswith(("hand" + s_, "arm_" + s_, "armschiene_" + s_,
                                                       "aermel_" + s_, "aermel_rolle_" + s_)):
            return s_
    return None


def um_top(u):
    """Oberkante am Hals (ueber den Schulterkappen, 1.51) -- so liegt der Umhang
    oben an und faellt ueber die Schultern ab; von oben sieht man nicht mehr
    hinein. Vorne begrenzt build_umhang die Kante zusaetzlich unter dem Bart
    (geschlossener Halsausschnitt, kein nackter Hals zwischen Bart und Stoff)."""
    sp = max(0.0, math.sin(u))
    return 1.62 - 0.04 * sp ** 3


def um_hem(u):
    """Zackensaum: Grundlinie vorne 1.20, ueber den Armen 1.26 (der Stoff liegt
    dort auf dem Oberarm, Bogen/Sehne bleiben frei), hinten 1.12; je Zacke eine
    Spitze nach unten (Spitze vorne in der Mitte), Kerben gerundet."""
    sp, sn = max(0.0, math.sin(u)), max(0.0, -math.sin(u))
    base = 1.26 - 0.06 * sp * sp - 0.14 * sn * sn
    f = ((u - math.pi / 2) * UM_NDAG / (2 * math.pi) + 0.5) % 1.0
    return base - UM_DAG * (1.0 - abs(2.0 * f - 1.0)) ** 1.3


def _hull2d(pts):
    """Konvexe Huelle (monotone Kette), gegen den Uhrzeigersinn."""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cr(o, a_, b_):
        return (a_[0] - o[0]) * (b_[1] - o[1]) - (a_[1] - o[1]) * (b_[0] - o[0])
    lo, hi = [], []
    for q in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(pts):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], q) <= 0:
            hi.pop()
        hi.append(q)
    return lo[:-1] + hi[:-1]


def _ray_hull(hull, cu, su):
    """Abstand vom Ursprung bis zum Huellenrand in Richtung (cu, su); 0 = kein Treffer."""
    best = 0.0
    n = len(hull)
    for i in range(n):
        px, py = hull[i]
        qx, qy = hull[(i + 1) % n]
        ex, ey = qx - px, qy - py
        den = su * ex - cu * ey
        if abs(den) < 1e-12:
            continue
        t = (ex * py - px * ey) / den
        s_ = (cu * py - su * px) / den
        if -1e-9 <= s_ <= 1.0 + 1e-9 and t > best:
            best = t
    return best


def build_umhang():
    """Stoff wie ein echter Umhang: je Hoehe z spannt er sich als konvexe Huelle
    ueber alles, worauf er von oben faellt (Auflage im Fenster [z, z + UM_WIN]),
    plus Luft UM_GAP. Die Auflage wird auf den ECHTEN Oberflaechen dicht
    abgetastet (Dreiecke im 2-cm-Raster) -- Stab-Aermel haben nur Endringe."""
    bpy.context.view_layer.update()
    dg_ = bpy.context.evaluated_depsgraph_get()
    ZLO, ZHI, DZB, STEP = 0.95, 1.75, 0.01, 0.02
    nzb = int(round((ZHI - ZLO) / DZB)) + 1
    bands = [[] for _ in range(nzb)]
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.name.startswith(UM_SUP):
            continue
        ev = o.evaluated_get(dg_); me = ev.to_mesh(); me.calc_loop_triangles()
        W = [o.matrix_world @ v.co for v in me.vertices]
        hood = o.name.startswith("kapuze")
        _sd = um_arm_side(o.name)
        arm_lim = (o.name.startswith(("aermel", "arm_", "armschiene"))
                   and not o.name.startswith("aermel_kappe") and _sd is not None and UM_RAISED[_sd])

        def add(q):
            if not (ZLO <= q.z < ZHI):
                return
            if hood and q.z > um_top(math.atan2(q.y, q.x)) + 0.04:
                return                         # nur der Kapuzen-Saum stuetzt den Umhang
            if arm_lim and (q - SH[_sd]).length > UM_ARM_R:
                return                         # gehobener Arm: nur der Ansatz stuetzt
            bands[int((q.z - ZLO) / DZB)].append((round(q.x, 4), round(q.y, 4)))
        for q in W:
            add(q)
        for tri in me.loop_triangles:
            a_, b_, c_ = (W[i] for i in tri.vertices)
            if max(a_.z, b_.z, c_.z) < ZLO or min(a_.z, b_.z, c_.z) >= ZHI:
                continue
            e = max((b_ - a_).length, (c_ - b_).length, (a_ - c_).length)
            if e <= STEP:
                continue
            n = int(math.ceil(e / STEP))
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    add(a_ + (b_ - a_) * (i / n) + (c_ - a_) * (j / n))
        ev.to_mesh_clear()
    bh = [_hull2d(b_) for b_ in bands]
    nw = int(round(UM_WIN / DZB))
    nb_ = int(round(UM_BELOW / DZB))   # auch knapp UNTER der Reihe: zwischen zwei
    # Stoffreihen ist die Flaeche gerade, Kanten/Rundungen darunter (Wams-Oberkante,
    # Schulterkappe) stiessen sonst durch
    NU, NR = UM_NDAG * 14, 22
    us = [2 * math.pi * iu / NU for iu in range(NU)]
    R = []
    for k in range(nzb):
        hull = _hull2d([q for kk in range(max(0, k - nb_), min(nzb, k + nw + 1)) for q in bh[kk]])
        row_ = [_ray_hull(hull, math.cos(u), math.sin(u)) if len(hull) >= 3 else 0.0 for u in us]
        if k > 0:
            row_ = [r_ if r_ > 0.0 else R[-1][iu] for iu, r_ in enumerate(row_)]
        R.append(row_)

    def support(iu, z):
        f = min(max((z - ZLO) / DZB, 0.0), nzb - 1.001)
        k = int(f); w_ = f - k
        return R[k][iu] * (1.0 - w_) + R[k + 1][iu] * w_

    # Oberkante unter dem Bart: je Winkel hoechstens 2.5 cm unter dem tiefsten
    # Bart-/Schnauzerpunkt nahe am Hals (+-10 Grad), dann geglaettet -> keine
    # Kante im Bart, aber auch kein nackter Hals darunter
    NBB = 180
    bmin = [9.0] * NBB
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(("bart", "schnauzer")):
            ev = o.evaluated_get(dg_); me = ev.to_mesh()
            for v in me.vertices:
                q = o.matrix_world @ v.co
                if not (0.17 < math.hypot(q.x, q.y) < 0.32):
                    continue           # im Hals: unsichtbare Bartunterseite; weit vorn:
                    # Bartspitzen haengen VOR dem Halsausschnitt
                b_ = int((math.atan2(q.y, q.x) % (2 * math.pi)) / (2 * math.pi) * NBB) % NBB
                bmin[b_] = min(bmin[b_], q.z)
            ev.to_mesh_clear()
    bwin = [min(bmin[(b_ + d) % NBB] for d in range(-5, 6)) for b_ in range(NBB)]
    tops = []
    for u in us:
        b_ = int(u / (2 * math.pi) * NBB) % NBB
        lim = sum(bwin[(b_ + d) % NBB] for d in range(-3, 4)) / 7.0 - 0.025
        tops.append(min(um_top(u), lim))
    hems = [um_hem(u) for u in us]
    cut = set()
    if any(UM_RAISED.values()):
        # Saum ueber gehobenen Armen anheben: jeder Armpunkt, der die Stoff-
        # flaeche kreuzt (nicht klar darunter, nicht weit davor), verlangt den
        # Saum UM_LIFT ueber sich; ueber +-3 Spalten verbreitert, weich auslaufend
        need = [-9.0] * NU
        for o in bpy.data.objects:
            if o.type != 'MESH' or not o.name.startswith(UM_ARM) or o.name.startswith("aermel_kappe"):
                continue
            _sd = um_arm_side(o.name)
            if _sd is None or not UM_RAISED[_sd]:
                continue
            ev = o.evaluated_get(dg_); me = ev.to_mesh()
            for v in me.vertices:
                q = o.matrix_world @ v.co
                if (q - SH[_sd]).length <= UM_ARM_R:
                    continue
                iu = int(round((math.atan2(q.y, q.x) % (2 * math.pi)) / (2 * math.pi) * NU)) % NU
                if not (hems[iu] - 0.02 <= q.z <= tops[iu]):
                    continue
                _rc = support(iu, q.z) + UM_GAP
                if _rc - 0.03 <= math.hypot(q.x, q.y) <= _rc + 0.12:
                    need[iu] = max(need[iu], q.z + UM_LIFT)
            ev.to_mesh_clear()
        need = [max(need[(iu + d) % NU] for d in range(-3, 4)) for iu in range(NU)]
        for iu in range(NU):
            if need[iu] > tops[iu] - UM_MIN_H:
                cut.add(iu)
        need = [max(need[(iu + d) % NU] - 0.012 * abs(d) for d in range(-8, 9)) for iu in range(NU)]
        n_hit = 0
        for iu in range(NU):
            if need[iu] > hems[iu]:
                n_hit += 1
                hems[iu] = min(need[iu], tops[iu] - UM_MIN_H)
        print(f"UMHANG-SAUM: ueber Armen angehoben in {n_hit}/{NU} Spalten, hoechster Saum "
              f"{max(hems):.3f} | Armschlitz {len(cut)} Spalten")
    rows = []
    for ir in range(NR + 1):
        row = []
        for iu, u in enumerate(us):
            zt, zh = tops[iu], hems[iu]
            if ir <= NR - 2:
                z = zt + (zh + UM_TRIM - zt) * ir / (NR - 2)
            else:
                z = zh + UM_TRIM * (NR - ir) / 2
            t = (zt - z) / max(1e-3, zt - zh)
            # oben eng anliegend (kein Spalt zum Hals/Kapuzenrand), weiter unten Luft
            gap = UM_GAP_TOP + (UM_GAP - UM_GAP_TOP) * min(1.0, t / 0.25)
            row.append((u, z, support(iu, z) + gap + UM_FLARE * t * t))
        rows.append(row)
    bm = bmesh.new()
    grid = [[bm.verts.new((r * math.cos(u), r * math.sin(u), z)) for u, z, r in row] for row in rows]
    for ir in range(NR):
        for iu in range(NU):
            if iu in cut or (iu + 1) % NU in cut:
                continue                                  # Armschlitz
            f = bm.faces.new((grid[ir][iu], grid[ir + 1][iu], grid[ir + 1][(iu + 1) % NU],
                              grid[ir][(iu + 1) % NU]))
            f.material_index = 1 if ir >= NR - 2 else 0       # Goldborte am Saum
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("umhang"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("umhang", me); bpy.context.collection.objects.link(o)
    o.data.materials.append(M["BLUE"])
    o.data.materials.append(M["GOLD"])
    s_ = o.modifiers.new("s", 'SOLIDIFY'); s_.thickness = UM_TH; s_.offset = 0
    # Brosche vorne auf der Brust (Gold, blauer Stein)
    zb_, iu_f = 1.40, NU // 4                           # u = 90 Grad = vorne
    tb_ = (tops[iu_f] - zb_) / (tops[iu_f] - um_hem(math.pi / 2))
    rb_ = support(iu_f, zb_) + UM_GAP + UM_FLARE * tb_ * tb_
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.052, depth=0.022,
                                        location=(0, rb_ + UM_TH / 2 + 0.013, zb_),
                                        rotation=(math.pi / 2, 0, 0))
    br = bpy.context.active_object; br.name = "brosche"
    br.data.materials.append(M["GOLD"])
    bpy.ops.object.shade_smooth()
    cp.sphere("brosche_stein", (0, rb_ + UM_TH / 2 + 0.026, zb_), 0.022, M["BLUE"], scale=(1.0, 0.55, 1.0))
    print(f"UMHANG: {sum(len(b_) for b_ in bands)} Auflagepunkte | Oberkante vorne/schraeg/hinten "
          f"{tops[iu_f]:.3f}/{tops[NU // 8]:.3f}/{tops[3 * NU // 4]:.3f}, Saum vorne {um_hem(math.pi / 2):.3f} | "
          f"Radius Saum seitlich {support(0, um_hem(0)):.3f}, vorne {support(iu_f, um_hem(math.pi / 2)):.3f} | "
          f"Brosche y {rb_:.3f}")
    return o


build_umhang()

# === RECURVEBOGEN (linke Faust, aufrecht) - Lage wie Referenz v10 ==============
# Gleichmaessige Sinus-Kurve, Riser in der Faust (Ringmitte = Bogenachse),
# Sehne gerade auf der Koerperseite und VOR dem Arm: so zeigt die Bogenebene
# fast frontal zur Spielkamera az315 (ART_STYLE 2.5). Sehnenversatz zur Faust
# wie v10; untere Spitze knapp ueber der Fusslinie (ART_STYLE 2.6).
BOW_LEN = 1.80
# Referenz: Faustmitte -> Sehne (0.22, 0.165, 0) innen-vorn, Kruemmung aussen-
# hinten, Achse senkrecht (D_EFF/E_OUT/BOW_AX im Posen-Block); Posen: eigene
# Achse/Kruemmung, Griff bei TAU0 der Bogenlaenge
GRIP = Vector(FIST_C["L"])
s_lo = 0.06 - GRIP.z if TAU0 is None else -TAU0 * BOW_LEN
s_hi = s_lo + BOW_LEN
tau0 = -s_lo / BOW_LEN
# v12 Recurve: der Wurfarm laeuft bis zum Wendepunkt REC_A an die Sehnenlinie,
# danach schwingt die Spitze um REC_F nach aussen (vom Schuetzen weg). sin^1.3
# und (1-e/a)^2 haben am Wendepunkt beide Steigung 0 -> glatter Uebergang.
REC_A, REC_F = 0.085, 0.075


def bow_shape(tau):
    e = min(tau, 1.0 - tau)
    if e < REC_A:
        return 0.0
    return math.sin(math.pi * (e - REC_A) / (1.0 - 2.0 * REC_A)) ** 1.3


BOW_DEPTH = D_EFF / bow_shape(tau0)
P_CHORD = GRIP - E_OUT * D_EFF


def bow_d(tau):
    e = min(tau, 1.0 - tau)
    return BOW_DEPTH * bow_shape(tau) + REC_F * max(0.0, 1.0 - e / REC_A) ** 2


bow_pts = []
for i in range(33):
    tau = i / 32
    bow_pts.append((P_CHORD + BOW_AX * (s_lo + BOW_LEN * tau) + E_OUT * bow_d(tau),
                    0.026 + 0.020 * math.sin(math.pi * tau)))
cp.tube(bow_pts, "bogen_holz", M["WOOD"], bevres=12)
# Ledergriff ober- und unterhalb der Faust
_g0, _g1 = tau0 - 0.17 / BOW_LEN, tau0 + 0.17 / BOW_LEN
cp.tube([(P_CHORD + BOW_AX * (s_lo + BOW_LEN * tau) + E_OUT * bow_d(tau),
          0.026 + 0.020 * math.sin(math.pi * tau) + 0.010)
         for tau in (_g0 + (_g1 - _g0) * i / 8 for i in range(9))], "bogen_griff", M["LEATH_D"], bevres=12)
for pa, pb, nm in ((bow_pts[1][0], bow_pts[0][0], "bogen_tip_u"),
                   (bow_pts[-2][0], bow_pts[-1][0], "bogen_tip_o")):
    d_ = (pb - pa).normalized()
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.034, radius2=0.002,
                                    depth=0.07, location=pb + d_ * 0.025)
    _c = bpy.context.active_object; _c.name = nm
    _c.rotation_euler = Vector((0, 0, 1)).rotation_difference(d_).to_euler()
    _c.data.materials.append(M["GOLD"])
M["STRING"] = cp.mat("sehne", (0.055, 0.045, 0.038), rough=0.8)
STR_LO = P_CHORD + BOW_AX * (s_lo + BOW_LEN * REC_A)
STR_HI = P_CHORD + BOW_AX * (s_lo + BOW_LEN * (1.0 - REC_A))
if NOCK is None:
    cp.rod(STR_LO, STR_HI, 0.020, M["STRING"], "sehne", verts=10)
else:
    # gespannt: Sehne als V von beiden Spitzen zum Nockpunkt in der Zughand
    cp.rod(STR_LO, NOCK, 0.020, M["STRING"], "sehne_u", verts=10)
    cp.rod(NOCK, STR_HI, 0.020, M["STRING"], "sehne_o", verts=10)


def build_fletching(a1, ax, rot0, name):
    """Drei flache Federfahnen (unten breit, oben spitz) knapp unter a1."""
    ax = ax.normalized()
    e1 = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
    e2 = ax.cross(e1)
    for kv in range(3):
        ph = math.radians(kv * 120 + rot0)
        rd = e1 * math.cos(ph) + e2 * math.sin(ph)
        bmf = bmesh.new(); ins, outs = [], []
        for i in range(9):
            sv = i / 8
            pc = a1 - ax * (0.115 - 0.105 * sv)
            w_ = 0.030 * math.sin(math.pi * (0.10 + 0.80 * sv)) ** 0.6 * (1.0 - 0.45 * sv)
            ins.append(bmf.verts.new(pc + rd * 0.008))
            outs.append(bmf.verts.new(pc + rd * (0.010 + w_)))
        for i in range(8):
            bmf.faces.new((ins[i], ins[i + 1], outs[i + 1], outs[i]))
        mef = bpy.data.meshes.new(name); bmf.to_mesh(mef); bmf.free()
        of = bpy.data.objects.new(name, mef); bpy.context.collection.objects.link(of)
        of.data.materials.append(M["FLETCH"])
        sf = of.modifiers.new("s", 'SOLIDIFY'); sf.thickness = 0.005; sf.offset = 0


if NOCK is not None:
    # Schusspfeil: Schaft vom Nock (in der Zughand) ueber die Bogenfaust hinaus,
    # Goldspitze vorn, helle Befiederung hinten (Federfahnen zeigen zur Nock).
    # Gleiche Pfeillaenge bei jedem Auszug: halb gezogen ragt er weiter vor.
    _n0 = ARROW_Q - AIM * (ARROW_Q - NOCK).dot(AIM)
    _tip = ARROW_Q + AIM * (0.20 + DRAW_FULL - DRAW)
    cp.rod(_n0 - AIM * 0.02, _tip, 0.012, M["WOOD"], "pfeil_schuss", verts=8)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.030, radius2=0.002, depth=0.09,
                                    location=_tip + AIM * 0.040)
    _c = bpy.context.active_object; _c.name = "pfeil_schuss_spitze"
    _c.rotation_euler = Vector((0, 0, 1)).rotation_difference(AIM).to_euler()
    _c.data.materials.append(M["GOLD"])
    build_fletching(_n0 + AIM * 0.17, -AIM, 30.0, "pfeil_schuss_feder")
print(f"BOGEN: GRIP ({GRIP.x:+.3f},{GRIP.y:+.3f},{GRIP.z:+.3f}) Sehnenabstand {D_EFF:.3f} "
      f"Tiefe {BOW_DEPTH:.3f} | Enden z {bow_pts[0][0].z:.3f}..{bow_pts[-1][0].z:.3f}")
if NOCK is not None:
    print(f"PFEIL: Nock {tuple(round(k, 3) for k in NOCK)} | Auszug {(ARROW_Q - NOCK).dot(AIM):.3f} "
          f"| Ziel {tuple(round(k, 3) for k in AIM)}")

# === KOECHER (Ruecken, ueber der LINKEN Schulter) =============================
# Lage aus den ECHTEN Mesh-Punkten von Rumpf, Gambeson, Kragen, Riemen,
# Kapuze und Arm abgeleitet (das reine Rumpfprofil unterschaetzt Polster und
# Kragen): Achse schraeg nach links oben (ueber die linke Schulter); y so nah
# wie moeglich am Ruecken, aber jeder Koerperpunkt bleibt ausserhalb von
# Koecher (Q_R) bzw. Pfeilbuendel (Q_ARROW_R) plus Luft Q_GAP.
Q_R, Q_GAP = 0.080, 0.012
Q_ARROW, Q_ARROW_R = 0.26, 0.066
_qb, _qt = Vector((-0.05, 0.0, 1.00)), Vector((-0.27, 0.0, 1.44))
_dgq = bpy.context.evaluated_depsgraph_get()
_qbody = []
for _o in bpy.data.objects:
    if _o.type == 'MESH' and _o.name.startswith(("rumpf", "tunika", "kragen", "schulter", "aermel",
                                                 "riemen", "guertel", "rock", "hals", "kopf",
                                                 "kapuze", "feder", "arm_", "haar", "bueschel",
                                                 "umhang", "brosche", "bart", "schnauzer")):
        _ev = _o.evaluated_get(_dgq); _me = _ev.to_mesh()
        _qbody += [_o.matrix_world @ v.co for v in _me.vertices]
        _ev.to_mesh_clear()
_ax2 = Vector((_qt.x - _qb.x, _qt.z - _qb.z)); _L2 = _ax2.length; _ax2n = _ax2 / _L2
_t_max = 1.0 + Q_ARROW / _L2
_cons = []                      # (t, Obergrenze fuer y der Achse bei t)
for p_ in _qbody:
    _d2 = Vector((p_.x - _qb.x, p_.z - _qb.z))
    t_ = _d2.dot(_ax2n) / _L2
    if t_ < 0.0 or t_ > _t_max:
        continue
    _R = (Q_R if t_ <= 1.0 else Q_ARROW_R) + Q_GAP
    _perp = abs(_d2.x * _ax2n.y - _d2.y * _ax2n.x)
    if _perp < _R:
        _cons.append((t_, p_.y - math.sqrt(_R * _R - _perp * _perp)))
_best = None
for _i in range(161):           # Neigung y(t=1)-y(t=0) in [-0.30, +0.50]
    _s = -0.30 + 0.005 * _i
    _c = min(b_ - _s * t_ for t_, b_ in _cons)
    _sc = _c + 0.5 * _s         # Achs-y in der Mitte: so nah am Ruecken wie moeglich
    if _best is None or _sc > _best[0]:
        _best = (_sc, _c, _s)
_, _c, _s = _best
q_base = Vector((_qb.x, _c, _qb.z))
q_top = Vector((_qt.x, _c + _s, _qt.z))
print(f"KOECHER-LAGE: {len(_cons)} bindende Koerperpunkte | Achse y {_c:+.3f} -> {_c + _s:+.3f}")
q_dir = (q_top - q_base).normalized()
cp.rod(q_base, q_top, Q_R, M["LEATH_D"], "koecher", verts=18)
cp.rod(q_top - q_dir * 0.02, q_top + q_dir * 0.015, Q_R + 0.006, M["LEATH"],
       "koecher_rand", verts=18)
_qs1 = q_dir.cross(Vector((0, 0, 1))).normalized()
_qs2 = q_dir.cross(_qs1).normalized()
for k in range(3):
    phi = math.radians(k * 120 + 30)
    off = (_qs1 * math.cos(phi) + _qs2 * math.sin(phi)) * 0.034
    a1 = q_top + q_dir * 0.19 + off
    cp.rod(q_top + off, a1, 0.012, M["WOOD"], "pfeil_schaft", verts=8)
    # v12 helle Befiederung oben (Referenzbild) statt Goldspitzen; die
    # Goldspitzen zeigen im Koecher nach unten (Schusspfeil der Posen: Gold)
    build_fletching(a1, q_dir, 15 + k * 40, "pfeil_feder")
print(f"KOECHER: Basis {tuple(round(k, 3) for k in q_base)} -> Oben {tuple(round(k, 3) for k in q_top)}")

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


WEAPON = ("bogen", "sehne", "koecher", "pfeil")
FIG = ("rumpf", "bein", "arm", "schulter", "hals", "kopf", "haar", "bueschel", "kapuze", "feder",
       "kragen", "hand", "sklera", "iris", "nase", "tunika", "rock", "guertel",
       "schnalle", "aermel", "stiefel", "armschiene", "riemen",
       "bart", "schnauzer", "umhang", "brosche", "beutel") + WEAPON
allp = obj_pts(FIG)                   # inkl. Bogen/Koecher (Bild-Rahmung)
# Figurenhoehe OHNE Waffen und Feder (bei der Referenz bleibt der Bogen unter
# dem Kopf; die Feder ist ein duenner Akzent, keine Silhouettenhoehe)
_bodyp = obj_pts(tuple(p for p in FIG if p not in WEAPON + ("feder",)))
T = max(p.z for p in _bodyp) - min(p.z for p in _bodyp)
kopf_haut = obj_pts(("kopf",))
hut_pts = obj_pts(("kapuze",))
scheitel = max(p.z for p in hut_pts + kopf_haut)
kinn = min(p.z for p in kopf_haut)
kopf_h = scheitel - kinn
kopf_h_ohne = max(p.z for p in obj_pts(("kopf", "haar"))) - kinn
hut_b = max(p.x for p in hut_pts) - min(p.x for p in hut_pts)
schulter_pts = [p for p in obj_pts(("schulter", "aermel_kappe")) if p.z > 1.25]
schulter_b = max(p.x for p in schulter_pts) - min(p.x for p in schulter_pts)
print(f"FIGUR: T {T:.3f} | Kopf+Kapuze h {kopf_h:.3f} -> KOPFHOEHEN {T / kopf_h:.2f} "
      f"(ART_STYLE 2.0-3.0, Ziel ~2.5) | ohne Kapuze {T / kopf_h_ohne:.2f}")
assert 2.0 <= T / kopf_h <= 3.0, f"Kopfhoehen {T / kopf_h:.2f} ausserhalb ART_STYLE 2.0-3.0"
print(f"BREITEN: Kapuze {hut_b:.3f} | Schulter {schulter_b:.3f} -> Kapuze/Schulter "
      f"{hut_b / schulter_b:.2f}")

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

# --- BOGEN: Hoehe >= 60 % T (ART_STYLE / PROMPT_TEMPLATES Archer), Spitze
# ueber der Fusslinie (ART_STYLE 2.6)
bw_pts = obj_pts(("bogen",))
bow_h = max(p.z for p in bw_pts) - min(p.z for p in bw_pts)
if POSE != "ref":
    # Posen: Laenge entlang der (geneigten) Bogenachse
    bow_h = max(p.dot(BOW_AX) for p in bw_pts) - min(p.dot(BOW_AX) for p in bw_pts)
print(f"BOGEN: Hoehe {bow_h:.3f} = {100 * bow_h / T:.0f}% von T (>= 60%) | "
      f"unten z {min(p.z for p in bw_pts):+.3f} (>= 0) | oben z {max(p.z for p in bw_pts):.3f}")
assert bow_h >= 0.60 * T, f"Bogen zu kurz ({100 * bow_h / T:.0f}% von T)"
assert min(p.z for p in bw_pts) >= 0.0, "Bogenspitze unter der Fusslinie"


def contact_diag(tag, parts, bodies):
    for _b in bodies:
        _c = clearance(parts, (_b,))
        if _c < 0.01:
            print(f"  {tag}-KONTAKT -> {_b}: {_c:+.3f}")


# --- BOGEN-FREI: Holz/Spitzen beruehren Koerper, Kopf und Koecher nicht (die
# linke Faust umgreift den Riser absichtlich -> ausgenommen)
BOW_PARTS = ("bogen_holz", "bogen_tip")
BODY_B = ("aermel", "schulter", "rumpf", "tunika", "rock", "guertel",
          "schnalle", "kopf", "kapuze", "feder", "bueschel", "bein", "stiefel", "kragen", "hals",
          "riemen", "handR_", "koecher", "pfeil_schaft", "pfeil_feder", "umhang", "brosche", "beutel",
          "bart", "schnauzer", "sklera", "iris", "nase", "mund")
if POSE != "ref":
    BODY_B += ("arm_R", "armschiene_R")
c_bow = clearance(BOW_PARTS, BODY_B)
if c_bow < 0.01:
    contact_diag("BOGEN", BOW_PARTS, BODY_B)
print(f"BOGEN-FREI: Holz/Spitzen -> Koerper (ohne Bogenarm) {c_bow:+.3f} (>= +0.01)")
must(c_bow >= 0.01, f"Bogen beruehrt/durchdringt den Koerper ({c_bow:+.3f})")
# Bogenarm (Regel Referenz v10): in der Faust und unter der Armschiene liegt
# der Riser konstruktiv am Unterarm (unsichtbar). Geprueft wird: das Holz
# schneidet die Armschiene nicht an, und die SICHTBARE Arm-Haut (ueber der
# Schiene sowie im Spalt Schiene -> Faust) bleibt frei.
c_bow_br = clearance(BOW_PARTS, ("armschiene",))
_wood_pts = [(q, r) for q, r in bow_pts]
if POSE == "ref":
    _hand_top = max(p.z for p in obj_pts(("handL_",)))
    _brz = [p.z for p in obj_pts(("armschiene",))]
    _br_lo, _br_hi = min(_brz), max(_brz)
    _vis_arm = [p for p in obj_pts(("arm_L",)) if p.z > _hand_top and not (_br_lo <= p.z <= _br_hi)]
    _vis_txt = f"z > Faust {_hand_top:.3f}, ausserhalb Schiene {_br_lo:.3f}..{_br_hi:.3f}"
else:
    # Posen: der Arm laeuft nicht am Riser entlang -> der ganze linke Arm
    # ausserhalb der Faust (Abstand zur Faustmitte > 0.16) bleibt frei
    _vis_arm = [p for p in obj_pts(("arm_L",)) if (p - FIST_C["L"]).length > 0.16]
    _vis_txt = "Arm ausserhalb der Faust"
d_holz_haut = min((min((p - q).length - r for q, r in _wood_pts) for p in _vis_arm), default=9.0)
print(f"BOGEN-ARM: Holz -> Armschiene {c_bow_br:+.3f} (>= 0) | sichtbare Arm-Haut "
      f"({_vis_txt}, {len(_vis_arm)} Punkte) {d_holz_haut:+.3f} (>= +0.02)")
must(c_bow_br >= 0.0, f"Bogenholz schneidet die Armschiene ({c_bow_br:+.3f})")
must(d_holz_haut >= 0.02, f"Bogenholz beruehrt sichtbare Arm-Haut ({d_holz_haut:+.3f})")

# --- SEHNE-FREI: Haut, Aermel, Faeuste, Koerper unberuehrt; an der Leder-
# armschiene darf sie anliegen, aber nicht eindringen (Entscheidung v10)
BODY_S = tuple(p for p in BODY_B if p != "armschiene" and not (NOCK is not None and p == "handR_")) + ("handL_",)
c_str = clearance(("sehne",), BODY_S)
c_str_br = clearance(("sehne",), ("armschiene",))
if c_str < 0.005:
    contact_diag("SEHNE", ("sehne",), BODY_S)
print(f"SEHNE-FREI: Sehne -> Koerper {c_str:+.3f} (>= +0.005) | -> Armschiene {c_str_br:+.3f} (>= 0)")
must(c_str >= 0.005, f"Sehne beruehrt den Koerper ({c_str:+.3f})")
must(c_str_br >= 0.0, f"Sehne dringt in die Armschiene ({c_str_br:+.3f})")

# --- KOECHER-FREI: Koecher + Pfeile schneiden Rumpf, Kragen, Kapuze, Arm nicht;
# auf dem Riemen darf er aufliegen (>= 0)
Q_PARTS = ("koecher", "pfeil_schaft", "pfeil_feder")
BODY_Q = ("rumpf", "tunika", "rock", "guertel", "schnalle", "kragen", "hals", "kopf", "kapuze",
          "feder", "arm_", "aermel", "schulter", "armschiene", "hand", "umhang", "brosche",
          "bart", "schnauzer")
c_q = clearance(Q_PARTS, BODY_Q)
c_q_r = clearance(Q_PARTS, ("riemen",))
if c_q < 0.005:
    contact_diag("KOECHER", Q_PARTS, BODY_Q)
print(f"KOECHER-FREI: Koecher -> Koerper {c_q:+.3f} (>= +0.005) | -> Riemen {c_q_r:+.3f} (>= 0)")
must(c_q >= 0.005, f"Koecher schneidet den Koerper ({c_q:+.3f})")
must(c_q_r >= 0.0, f"Koecher schneidet den Riemen ({c_q_r:+.3f})")

# --- PFEIL-FREI (Angriff): der Schusspfeil liegt frei vor dem Koerper; er
# beruehrt nur die Zughand (Nock) und liegt am Bogen an, ohne ihn zu schneiden
if NOCK is not None:
    A_PARTS = ("pfeil_schuss",)
    A_BODY = tuple(p for p in BODY_B if p != "handR_") + ("handL_", "bogen_griff", "armschiene")
    c_ar = clearance(A_PARTS, A_BODY)
    c_ar_b = clearance(A_PARTS, BOW_PARTS)
    if c_ar < 0.01:
        contact_diag("PFEIL", A_PARTS, A_BODY)
    print(f"PFEIL-FREI: Schusspfeil -> Koerper {c_ar:+.3f} (>= +0.01) | -> Bogenholz {c_ar_b:+.3f} (>= 0)")
    must(c_ar >= 0.01, f"Schusspfeil beruehrt den Koerper ({c_ar:+.3f})")
    must(c_ar_b >= 0.0, f"Schusspfeil schneidet den Bogen ({c_ar_b:+.3f})")

# --- HAAR-KAPUZE: Pony/Seitenstraehnen stossen nicht durch den Kapuzenstoff
c_hk = clearance(("bueschel_", "haar"), ("kapuze",))
print(f"HAAR-KAPUZE: Bueschel + Kalotte -> Kapuze {c_hk:+.3f} (>= 0)")
must(c_hk >= 0.0, f"Haar stoesst durch die Kapuze ({c_hk:+.3f})")

# --- v12 BART-KAPUZE: Bart + Schnauzer stossen nicht durch den Kapuzenstoff
c_bk = clearance(("bart", "schnauzer"), ("kapuze",))
print(f"BART-KAPUZE: Bart + Schnauzer -> Kapuze {c_bk:+.3f} (>= 0)")
must(c_bk >= 0.0, f"Bart stoesst durch die Kapuze ({c_bk:+.3f})")

# --- v12 UMHANG-FREI: Umhang + Brosche schneiden weder Koerper, Arme, Kapuze
# noch Bart (der Umhang liegt auf, Luft >= 0)
UM_PARTS = ("umhang", "brosche")
UM_BODY = ("rumpf", "tunika", "schulter", "aermel", "arm_", "armschiene", "hand", "riemen", "hals",
           "kapuze", "bart", "schnauzer", "kopf", "guertel", "rock", "beutel", "bueschel")
c_um = clearance(UM_PARTS, UM_BODY)
if c_um < 0.005:
    contact_diag("UMHANG", UM_PARTS, UM_BODY)
print(f"UMHANG-FREI: Umhang + Brosche -> Koerper {c_um:+.3f} (>= 0)")
must(c_um >= 0.0, f"Umhang schneidet den Koerper ({c_um:+.3f})")


# --- AUGEN-FREI + MUND-FREI in der SPIELKAMERA (30 Grad von oben) -----------
# Echte Sichtpruefung per Strahl: von jedem Gesichtsmerkmal zur Kamera. Zaehlt
# nur, was der Kopf selbst nicht ohnehin verdeckt (Rueckseite/Unterseite).
# Sicherheitsabstand: der Strahl startet MARGIN oberhalb der Brauen bzw.
# MARGIN unterhalb der Mundlinie — bleibt auch DER frei, ist Luft da.
OCC_HEAD = bvh_of(("kopf", "nase", "sklera", "iris", "haar"))
OCC_HAT = bvh_of(("kapuze", "feder"))
OCC_BROWS = bvh_of(("Braue_",))
OCC_BANGS = bvh_of(("bueschel_",))
OCC_BEARD = bvh_of(("bart",))
OCC_SCHN = bvh_of(("schnauzer",))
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
    _mp = obj_pts(("mund_hoehle",))
    _y0, _y1 = min(p.y for p in _mp), max(p.y for p in _mp)
    mund = [p for p in _mp if p.y >= _y0 + 0.75 * (_y1 - _y0)]
else:
    mund = obj_pts(("MundDecal",))
iris = obj_pts(("iris",))
for az in (0, 315, 45):
    c = cam_dir(az)
    bb, bv = blocked(brauen, OCC_HAT, c, dz=+MARGIN)
    if bb:
        _xs = [q[0] for q in BLOCKED_AT]; _zs = [q[2] for q in BLOCKED_AT]
        print(f"  DIAG az{az}: verdeckte Brauenpunkte x {min(_xs):+.3f}..{max(_xs):+.3f} "
              f"z {min(_zs):.3f}..{max(_zs):.3f} (Welt, inkl. +{MARGIN})")
    ab, av = blocked(augen, OCC_HAT, c)
    mb, mv = blocked(mund, OCC_HAT, c)
    print(f"AUGEN-FREI az{az}: Brauen (+{MARGIN}) von der Kapuze verdeckt {bb}/{bv} | "
          f"Augen {ab}/{av} | Mund {mb}/{mv} (alle 0)")
    # IRIS-SICHTBAR: Brauen duerfen die Augen anschneiden, aber nicht schliessen
    ib, iv = blocked(iris, OCC_BROWS, c)
    print(f"IRIS-SICHTBAR az{az}: von den Brauen verdeckt {ib}/{iv} = {100*ib/max(iv,1):.0f}% (<= 40%)")
    assert iv > 0 and ib / iv <= 0.40, f"Brauen verdecken die Iris zu stark (az{az})"
    assert bv > 0 and av > 0 and mv > 0, f"Gesicht aus az{az} nicht sichtbar?"
    assert bb == 0 and ab == 0 and mb == 0, f"Kapuze verdeckt Brauen/Augen/Mund (az{az})"
    pb, pv = blocked(brauen, OCC_BANGS, c)
    pa, pav = blocked(augen, OCC_BANGS, c)
    pm, pmv = blocked(mund, OCC_BANGS, c)
    print(f"PONY-FREI az{az}: Brauen vom Haar verdeckt {pb}/{pv} = {100*pb/max(pv,1):.0f}% "
          f"(<= 20%) | Augen {pa}/{pav} | Mund {pm}/{pmv} (0)")
    assert pa == 0 and pm == 0 and pb / max(pv, 1) <= 0.20, f"Haar verdeckt das Gesicht (az{az})"
    # v12 MUND-SICHTBAR: der Bart laesst die Mundlinie frei, der Schnauzer
    # verdeckt hoechstens die Haelfte
    bm_, bmv = blocked(mund, OCC_BEARD, c)
    sm_, smv = blocked(mund, OCC_SCHN, c)
    print(f"MUND-SICHTBAR az{az}: vom Bart verdeckt {bm_}/{bmv} (0) | vom Schnauzer {sm_}/{smv} "
          f"= {100 * sm_ / max(smv, 1):.0f}% (<= 50%)")
    assert bm_ == 0 and sm_ / max(smv, 1) <= 0.50, f"Bart/Schnauzer verdecken den Mund (az{az})"

if POSE != "ref":
    # --- GESICHT-FREI (Posen): Schwert, Schild, Arme, Faeuste verdecken weder
    # Augen noch Brauen; den Mund hoechstens zu 20 % (Spielkamera + Front)
    OCC_GEAR = bvh_of(("bogen", "sehne", "pfeil", "hand", "arm_", "armschiene", "aermel", "schulter"))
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
    _sp = obj_pts(("bogen",))
    print(f"POSE {POSE}: Bogen z {min(p.z for p in _sp):.3f}..{max(p.z for p in _sp):.3f} | "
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
        "leath_wams": dict(tint=(0.56, 0.48, 0.56), hi=0.35, hi_thr=0.72, rim=0.10),
        "linen": dict(tint=(0.74, 0.68, 0.80), hi=0.0, rim=0.15),
        "fletch": dict(tint=(0.74, 0.68, 0.80), hi=0.0, rim=0.0),
        "wood":  dict(tint=(0.56, 0.48, 0.56), hi=0.30, hi_thr=0.75, rim=0.0),
        "steel": dict(tint=(0.60, 0.64, 0.82), hi=0.90, hi_thr=0.50, rim=0.0),
        "gold":  dict(tint=(0.70, 0.46, 0.36), hi=1.10, hi_thr=0.45, rim=0.0),
        # v12 Hals + Rumpf-Oberkante: immer in einer dunklen Schattenstufe
        # (Anime-Halsschatten unter Kinn/Kapuze), sonst blitzt zwischen Bart,
        # Kapuze und Umhang ein heller Hautstreifen
        "skin_hals": dict(tint=(0.40, 0.25, 0.26), hi=0.0, rim=0.0, thr=2.0),
    }
    _hm = None
    for _nm in ("hals", "rumpf"):
        _o = bpy.data.objects.get(_nm)
        if _o is not None and _o.active_material is not None:
            if _hm is None:
                _hm = _o.active_material.copy(); _hm.name = "skin_hals"
            _o.material_slots[0].material = _hm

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
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.085, 0.072
        L.new(sx.outputs["Z"], mr.inputs["Value"])
        rp = N.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = 'CONSTANT'
        e = rp.color_ramp.elements
        e[0].position, e[0].color = 0.0, (0.46, 0.24, 0.07, 1)
        e[1].position, e[1].color = 0.38, (0.20, 0.095, 0.035, 1)
        e3 = e.new(0.78); e3.color = (0.07, 0.032, 0.014, 1)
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
    OL_SMALL = {"sklera": 0.006, "Braue": 0.007, "nase": 0.007, "schnauzer": 0.008,
                "lippe": 0.005, "ohr": 0.007, "bart": 0.010, "haar": 0.010, "bueschel": 0.008,
                "feder": 0.006, "sehne": 0.006, "pfeil": 0.006, "bogen_tip": 0.006, "bogen_holz": 0.011,
                "mund_hoehle": 0.005, "brosche": 0.006, "beutel": 0.010, "bogen_griff": 0.010}
    OL_SKIP = ("glanz", "iris", "ohr_innen", "nase_fluegel", "nase_ruecken", "wimper", "bartlinie", "linie_",
               "mund_zaehne", "mund_zunge", "MundDecal")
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
                               "glanz", "ohr", "bartlinie", "bueschel", "linie_", "mund_",
                               "MundDecal", "sehne", "pfeil")):
            ob.visible_shadow = False
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE')]:
        # Kopfhaar-Kalotte ohne Huelle: ihr duenner Schalenrand ergibt sonst eine
        # Saegezahn-Kontur am Haaransatz (Pony/Koteletten haben eigene Konturen)
        if ob.name.startswith(OL_SKIP) or ob.name == "haar":
            continue
        w = next((v for k_, v in OL_SMALL.items() if ob.name.startswith(k_)), OL_W)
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

    def game_cam(az):
        # Kamera-Azimut + Spiegelung je SPIEL-Facing. Angriff: die Figur steht
        # im Spiel um YAW gedreht (Pfeil zum Ziel) = Kamera um -YAW um die
        # ungedrehte Figur; beim Spiegelbild dreht die Kamera gegengleich
        cam_az, mir = GAME_VIEW[az]
        return (cam_az + YAW if mir else cam_az - YAW), mir

    def view_axes(az_deg):
        el_, az_ = math.radians(60), math.radians(az_deg)
        Cdir = Vector((math.sin(el_) * math.sin(az_), math.sin(el_) * math.cos(az_), math.cos(el_)))
        u_ax = Vector((0, 0, 1)).cross(Cdir).normalized()
        w_ax = Cdir.cross(u_ax).normalized()
        return Cdir, u_ax, w_ax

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
        # Angriff: die Figur steht im Spiel um YAW gedreht (Pfeil zum Ziel) ->
        # gleichwertig: Kamera um -YAW um die ungedrehte Figur
        cam_az = az_deg - YAW
        el_, az_ = math.radians(60), math.radians(cam_az)
        Cdir = Vector((math.sin(el_) * math.sin(az_), math.sin(el_) * math.cos(az_), math.cos(el_)))
        u_ax = Vector((0, 0, 1)).cross(Cdir).normalized()
        w_ax = Cdir.cross(u_ax).normalized()
        cu = [p.dot(u_ax) for p in allp]; cw = [p.dot(w_ax) for p in allp]
        target = (u_ax * (max(cu) + min(cu)) / 2 + w_ax * (max(cw) + min(cw)) / 2
                  + Cdir * Cdir.dot(Vector((0, 0, T * 0.5))))
        cam_data.ortho_scale = 1.13 * max(max(cu) - min(cu), max(cw) - min(cw))
        print(f"ORTHO {POSE} az{az_deg} (Kamera {cam_az:.0f}): {cam_data.ortho_scale:.4f} (Figur T {T:.3f})")
        shoot(target, 60, cam_az, os.path.join(OUT, f"pose_{POSE}_az{az_deg}.png"))
elif stage == "measure":
    # Ausdehnung je Facing in Bild-Achsen (u quer, w hoch) inkl. Waffen und
    # Spiegelung -> der Treiber bildet daraus EINEN Ausschnitt je Clip
    import json
    res_ = {"T": T, "DZ": DZ}
    for az in FACINGS:
        cam_az, mir = game_cam(az)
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
        cam_az, mir = game_cam(az)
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
