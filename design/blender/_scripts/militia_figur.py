# -*- coding: utf-8 -*-
"""MILIZIONAER (Menschen-Koenigreich) — Referenz-Figur, Sheet v09 (2026-12-20).

Modus "anime" (argv): Cel-Shading + Konturen + Anime-Gesicht (v06) und
Bueschel-Haare mit Glanzstreifen (v07), Haar in Lagen mit Linien,
Zacken-Glanz und zweiter Schattenstufe (v08). Bart neu (v09): symmetrische
Straehnen mit Spitze in der Mitte, Licht aus geglaetteter Normale. Ohne "anime" entsteht der Soft-Look v05.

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

STIL v02 (Nutzer 2026-12-20: v01 wirkt "veraltet, zu sehr wie eine Lego-
Figur"). Nur dieser Milizionaer, der Archer bleibt unberuehrt:
  * Formen statt Roehren: gepolsterter Gambeson-Rumpf (breitere Brust,
    leichter Bauch), breitere Schultern + Polster-Aermelkappen, verjuengte
    Beine mit Wade, weiterer Stand mit nach aussen gedrehten Fuessen,
    klobige Stiefel mit umgeschlagener Stulpe, Rock mit gewelltem Saum
    (ART_STYLE: Stoff nur als gewellte Silhouettenkante), groessere Haende
  * Charakter: groessere Nase, Kinnbart-Bausch, Eisenhut mit Kamm und
    gerollter Krempe, wuchtigeres Schwert, gewoelbter Schild
  * Material + Licht statt Plastik: Haut mit Subsurface, Stoff mit Sheen und
    ohne Glanz, gemalte Verschattung (AO in Ritzen + Hoehenverlauf hell oben/
    dunkel unten), Metallkanten-Licht, kuehles Kantenlicht von hinten

Aufruf:
  blender -b --factory-startup --python militia_figur.py -- <outdir> [stage]
  stage: check (Front+Seite) | sheet (4 Ansichten + Gesicht) | spiel (az315)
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
ANIME = "anime" in argv[2:]
# Posen (PROMPT_TEMPLATES 2 Schritt B): "pose=idle|walk|attack|victory".
# Ohne Argument entsteht unveraendert die Referenz-Figur (Sheet v09).
POSE = next((a.split("=", 1)[1] for a in argv[2:] if a.startswith("pose=")), "ref")
# "rolle=bauarbeiter" (2026-12-23): dieselbe abgenommene Figur als Bauarbeiter der
# Baustellen: Hammer statt Schwert, kein Schild, Strohhut statt Eisenhut, rotbraunes
# Haar. Eigene Pose "hammer" mit key=0 (Ausholen) .. 4 (Schlag). Ohne das Argument
# bleibt der Milizionaer unveraendert.
BAU = "rolle=bauarbeiter" in argv[2:]
def _arg(n, d):
    return next((q.split("=", 1)[1] for q in argv[2:] if q.startswith(n + "=")), d)


assert POSE in ("ref", "idle", "walk", "attack", "victory") or (BAU and POSE == "hammer"), f"unbekannte Pose {POSE}"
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
assert KEY == 0 or POSE in ("attack", "hammer"), "key= nur mit pose=attack/hammer"


def must(cond, msg):
    if not cond:
        if SOFT:
            print("WARNUNG (soft):", msg)
        else:
            raise AssertionError(msg)
os.makedirs(OUT, exist_ok=True)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
if BAU:
    cp.COL_HAIR = (0.33, 0.105, 0.022)           # rotbraun, damit er kein Zwilling des Milizionaers ist
M = cp.make_materials()
if BAU:
    M["STROH"] = cp.mat("stroh", (0.80, 0.53, 0.17), rough=0.9)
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
G_SH = Vector((0, 0, 1))          # Schild-Griffachse (Ref: senkrecht)

# === POSEN ====================================================================
# Je Pose: Faustmitten, Ellbogen-Richtung (Pol), Schwertachse + Breitenrichtung,
# Handflaechen-Richtung rechts, Schild-Normale + Griffachse, Beinstellung
# (Ausfallschritt/Grätsche als Scherung ab der Huefte, Stiefel folgen), Mund.
# Arme in Posen: Oberarm LU + Unterarm LF (bis Faustmitte) = Referenz-Armlaenge,
# Ellbogen per Zwei-Knochen-IK -> Schwert/Schild lassen sich halten, ohne dass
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
if POSE != "ref":
    P = {
        # Wache: Schwert ruht auf der rechten Schulter (Faust vor der Schulter,
        # Klinge flach ueber die Schulter nach hinten), Schild locker seitlich
        "idle": dict(fist={"R": (0.64, 0.48, 1.28), "L": (-0.74, 0.16, 0.80)},
                     pole={"R": (0.35, -0.25, -1.0), "L": (-0.6, -0.6, -1.0)},
                     sword=(0.0, -0.81, 0.58), width=(1.0, 0.0, 0.0), palm=(-1.0, 0.0, -0.3),
                     shield=(-0.25, 0.97, 0.0), grip=(0.0, 0.0, 1.0)),
        # Marsch: rechtes Bein vor, Schwert gesenkt, Schild vorn
        # (Faust an der Huefte, Klinge waagrecht zur Seite, leicht nach oben:
        # nur so liegt sie in BEIDEN Spielansichten az45/az135 quer im Bild
        # (je ~75 % sichtbar) und bleibt ueber der Fusslinie (ART_STYLE 2.6).
        # Nach unten reicht eine Klinge dieser Laenge (1.53) unter die Fuesse,
        # nach vorn zeigt sie in az45 direkt auf die Kamera.)
        "walk": dict(fist={"R": (0.80, 0.20, 1.02), "L": (-0.42, 0.50, 1.10)},
                     pole={"R": (0.3, -1.0, 0.0), "L": (-0.5, -0.4, -1.0)},
                     sword=(1.0, 0.0, 0.10), width=(0.0, 0.0, 1.0), palm=(0.0, 1.0, 0.0),
                     shield=(-0.20, 0.98, 0.0), grip=(0.0, 0.0, 1.0),
                     stride={"R": 0.30, "L": -0.30}),
        # Angriff: Schwert ueber dem Kopf ausgeholt (Klinge nach hinten),
        # Schild vorn erhoben, breiter Stand, Kampfschrei
        "attack": dict(fist={"R": (0.66, 0.05, 1.92), "L": (-0.36, 0.52, 1.24)},
                       pole={"R": (1.0, 0.2, -0.3), "L": (-0.6, -0.3, -1.0)},
                       sword=(-0.25, -0.90, 0.35), width=(0.5, 0.0, 1.0), palm=(-0.4, 0.2, 1.0),
                       shield=(-0.30, 0.95, 0.10), grip=(0.0, 0.0, 1.0),
                       stride={"R": -0.14, "L": 0.20}, spread=0.20, toe=20.0, mouth=True),
        # Sieg: Schwert in den Himmel, Schild erhoben, jubelnd
        # (Arm 40 Grad ueber der Waagrechten nach aussen gestreckt, Klinge fast
        # senkrecht: steigt NEBEN dem Hut auf statt quer darueber, Knauf zeigt
        # vom Unterarm weg)
        "victory": dict(fist={"R": (0.953, 0.04, 1.83), "L": (-0.93, 0.14, 1.79)},
                        pole={"R": (1.0, 0.0, -0.5), "L": (-1.0, -0.3, -0.6)},
                        sword=(-0.15, 0.03, 0.99), width=(0.0, 1.0, 0.0), palm=(-1.0, 0.0, 0.3),
                        shield=(-0.55, 0.65, 0.52), grip=(0.0, 0.0, 1.0), mouth=True),
    }
    if POSE == "hammer":
        # Hammerschlag: 0 Ausholen neben dem Kopf, 2 Hammer oben, 4 Schlag nach vorn
        # unten; 1 und 3 sind Zwischenbilder. Der Hammer schwingt senkrecht vor der
        # rechten Koerperseite, die linke Faust ruht an der Huefte. Handhaltung wie
        # im abgenommenen Ausholen (Lage der Handflaeche zum Griff).
        _A = P["attack"]
        _D0 = Vector(_A["sword"]).normalized()
        _W0 = Vector(_A["width"]); _W0 = (_W0 - _D0 * _W0.dot(_D0)).normalized()
        _N0 = _D0.cross(_W0).normalized()
        _pc = tuple(Vector(_A["palm"]).dot(a) for a in (_D0, _W0, _N0))
        _K = (((0.72, 0.10, 1.84), (1.0, 0.2, -0.3), (0.10, -0.62, 0.78)),
              ((0.74, 0.34, 1.68), (0.9, -0.6, 0.0), (0.06, 0.30, 0.95)),
              ((0.52, 0.53, 1.16), (1.0, -0.3, 0.6), (-0.12, 0.97, -0.10)))
        _i = min(1, KEY // 2); _f = KEY / 2 - _i
        _mixv = lambda n: Vector(_K[_i][n]).lerp(Vector(_K[_i + 1][n]), _f)
        _D = _mixv(2).normalized()
        _W = Vector((-1.0, 0.0, 0.0)).cross(_D).normalized()
        _N = _D.cross(_W).normalized()
        P["hammer"] = dict(fist={"R": tuple(_mixv(0)), "L": (-0.66, 0.24, 0.90)},
                           pole={"R": tuple(_mixv(1)), "L": (-1.0, -0.5, -0.2)},
                           sword=tuple(_D), width=tuple(_W),
                           palm=tuple(_D * _pc[0] + _W * _pc[1] + _N * _pc[2]),
                           shield=(-0.25, 0.97, 0.0), grip=(0.0, 0.0, 1.0),
                           stride={"R": -0.12, "L": 0.16}, spread=0.12, toe=16.0)
    P = P[POSE]
    if POSE == "walk" and PHASE is not None:
        # Laufzyklus auf der Stelle (das Spiel bewegt die Einheit): t=0 = die
        # abgenommene Laufpose (rechter Fuss vorn). Das Schwungbein hebt ab,
        # der Rumpf ist beim Aufsetzen am tiefsten, die Arme pendeln gegengleich
        # zu den Beinen; Schwert und Schild bleiben in der abgenommenen Haltung.
        _c, _s = math.cos(2 * math.pi * PHASE), math.sin(2 * math.pi * PHASE)
        P = dict(P, stride={"R": 0.30 * _c, "L": -0.30 * _c},
                 fist={"R": (0.80, 0.20 - 0.06 * _c, 1.02), "L": (-0.42, 0.50 + 0.04 * _c, 1.10)})
        DZ = -WALK_BOB * (1 + math.cos(4 * math.pi * PHASE)) / 2
        LIFT = {"R": WALK_LIFT * max(0.0, -_s) - DZ, "L": WALK_LIFT * max(0.0, _s) - DZ}
    if POSE == "attack" and KEY > 0:
        # Angriffsfolge: 0 Ausholen (abgenommen) -> 1 Schwung ueber dem Kopf ->
        # 2 Schlag nach vorn unten. Senkrechter Hieb: die Klingenflaeche zeigt
        # zur Seite (-x, stetig zum Ausholen), damit liegt sie in az45 UND az135
        # schraeg zur Kamera. Die Faust bleibt starr am Griff: ihre Lage zur
        # Klinge wird aus dem Ausholen uebernommen. Fuesse bleiben stehen.
        _D0 = Vector(P["sword"]).normalized()
        _W0 = Vector(P["width"]); _W0 = (_W0 - _D0 * _W0.dot(_D0)).normalized()
        _N0 = _D0.cross(_W0).normalized()
        _pa = Vector(P["palm"])
        _pc = (_pa.dot(_D0), _pa.dot(_W0), _pa.dot(_N0))
        _K = {
            # Arm schwingt nach vorn, die Klinge steht noch nach oben (haengt
            # nach). Winkel Klinge/Unterarm 68 Grad: der Knauf bleibt frei
            # (Faust = Griff quer zum Unterarm; abgenommene Posen 53..123 Grad).
            # Faust aussen neben dem Kopf: die Klinge steigt NEBEN dem Hut auf
            # statt quer vor der Krempe (Bildlage Klingenmitte -0.51 statt -0.25).
            1: dict(fist={"R": (0.74, 0.28, 1.76), "L": (-0.40, 0.50, 1.20)},
                    pole={"R": (0.8, -1.0, 0.2), "L": (-0.6, -0.3, -1.0)},
                    sword=(0.18, -0.25, 0.95), shield=(-0.35, 0.93, 0.05)),
            # Schlag: Arm vorn auf Schulterhoehe, Klinge nach vorn unten (69 Grad
            # zum Unterarm, Spitze ueber der Fusslinie); der Schildarm weicht
            # nach links aus, damit Faust/Parierstange nicht an den Schild stossen.
            2: dict(fist={"R": (0.40, 0.60, 1.62), "L": (-0.62, 0.30, 1.10)},
                    pole={"R": (1.0, -0.3, -1.0), "L": (-0.6, -0.3, -1.0)},
                    sword=(-0.25, 0.80, -0.55), shield=(-0.55, 0.83, 0.0)),
        }[KEY]
        _D = Vector(_K["sword"]).normalized()
        _W = Vector((-1.0, 0.0, 0.0)).cross(_D).normalized()
        _N = _D.cross(_W).normalized()
        _K["width"] = tuple(_W)
        _K["palm"] = tuple(_D * _pc[0] + _W * _pc[1] + _N * _pc[2])
        P = dict(P, **_K)
    FIST_C = {k: Vector(v) for k, v in P["fist"].items()}
    POLE = {k: Vector(v) for k, v in P["pole"].items()}
    D_SW = Vector(P["sword"]).normalized()
    _w0 = Vector(P["width"])
    W_SW = (_w0 - D_SW * _w0.dot(D_SW)).normalized()
    N_SW = D_SW.cross(W_SW).normalized()
    N_SH = Vector(P["shield"]).normalized()
    G_SH = Vector(P["grip"])
    G_SH = (G_SH - N_SH * G_SH.dot(N_SH)).normalized()
    PALM_R = Vector(P["palm"])
    ROT = {"R": cp.orient_matrix(-D_SW, PALM_R, mirror=True),
           "L": cp.orient_matrix(-G_SH, -N_SH)}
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


# --- BART: EINE geschlossene dunkle Form um Kinn + Kiefer. Oberkante vorne
# knapp UNTER dem Mund (z -0.27), zu den Seiten ansteigend (Koteletten-
# Ansatz), hinten offen (kein Nackenbart). Leicht voluminoeser als der Kopf,
# damit er bei 80 px als eigene Flaeche liest.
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


# v09 Anime-Bart: symmetrisch gestaltete Straehnen statt Zufall -> Mitte
# am laengsten, nach aussen kuerzer (Spaten-Bart mit 5 Spitzen vorn)
BEARD_W = 0.62
BEARD_TIPS = (1.0, 0.78, 0.55, 0.34, 0.20)


def beard_lock(u, s_):
    """(Wulst, Spitze, Index) der Bart-Straehne; Index 0 = Mitte. Straehnen
    laufen nach unten zur Kinnspitze zusammen (u-Skalierung mit s_)."""
    phi = u * (1.0 + 0.30 * s_) / BEARD_W + 0.5
    k = math.floor(phi); f = phi - k
    return math.sin(math.pi * f) ** 0.55, (1.0 - abs(2.0 * f - 1.0)) ** 1.5, k


def ell_normal(p, c, r):
    d = p - c
    return Vector((d.x / r[0] ** 2, d.y / r[1] ** 2, d.z / r[2] ** 2)).normalized()


BEARD_TOP_FRONT, BEARD_RISE = -0.240, 0.38      # v04: Bart beginnt direkt unter der Unterlippe
BEARD_R = (HR * HSX * 1.035, HR * HSY * 1.075, HR * HSZ * 1.05)
beard = uv_sphere("bart", (0.0, 0.012, -0.030), BEARD_R, M["HAIR"], segs=192, rings=120)
# z + RISE*y < c  <=>  Ebene mit Normale (0, RISE, 1); Innenseite behalten
_c = BEARD_TOP_FRONT + BEARD_RISE * (HR * HSY)
bisect_keep(beard, (0, 0, _c), (0, BEARD_RISE, 1.0), keep_positive=False)
# hinten offen, Hinterkante schraeg wie eine Kieferlinie: oben am Kotelett
# weiter hinten, unten zum Kinn hin weiter vorn (keine senkrechte Schnittkante)
bisect_keep(beard, (0, -0.10, -0.05), (0, 1.0, 0.35), keep_positive=True)
_sb = beard.modifiers.new("s", 'SOLIDIFY'); _sb.thickness = 0.022; _sb.offset = -1
# v02 Bart-Unterkante: statt glatter Schale (wirkte wie ein Maulkorb) haengt
# der Bart unten in 5 breiten Straehnen-Lappen und laeuft am Kinn zu einer
# leichten Spitze aus -> liest als Haar, nicht als Maske. Nur die untere
# Haelfte wird verformt; die Mundlinie (Oberkante) bleibt unberuehrt.
# v05: Straehnen laufen von oben nach unten zur Kinnspitze zusammen; jede
# Straehne endet unten in einer eigenen Spitze (Laenge leicht variiert).
_BC = Vector((0.0, 0.012, -0.030)); _BRZ = HR * HSZ * 1.05
_beard_hd = {}; _beard_dk = {}; _beard_bn = {}
for v in beard.data.vertices:
    p0 = v.co.copy()
    nz = (p0.z - _BC.z) / _BRZ
    # v09 Licht-Normale: Ellipsoid-Normale (ohne Straehnen-Buckel), nach
    # vorn-oben gebogen -> Bart liegt vorn im Licht, Schatten als sauberer
    # Halbmond unten/abgewandt (Anime-Normalen-Trick)
    _beard_bn[v.index] = (ell_normal(p0, _BC, BEARD_R) + Vector((0.0, 0.25, 0.55))).normalized()
    # Anime-Glanzband: aus der UNverformten Hoehe (sonst doppeltes Band, weil
    # die Spitzen unter die Kerben gezogen werden), zackig je Straehne
    _s0 = max(0.0, min(1.0, (-nz - 0.30) / 0.70)) ** 1.4
    if ANIME:
        _r0, _tri0, _k0 = beard_lock(math.atan2(p0.x, p0.y - _BC.y), _s0)
        # v09 schmaleres Band, spitze Zacken je Straehne, tiefer (nicht als
        # heller Ring direkt unter dem Mund)
        _beard_hd[v.index] = -_tri0      # Band erst nach der Verformung (unten)
    else:
        _r0, _tri0, _k0 = lock_at(math.atan2(p0.x, p0.y - _BC.y) * (1.0 + 0.30 * _s0), p0.z)
        # v08 wie Kopfhaar: Oberkante glatt, Unterkante mit Zacken je Straehne
        _hw = 0.028 + 0.060 * _tri0
        _beard_hd[v.index] = 10.0 + 0.030 * ((-nz) - 0.40 - _hw) / _hw
    # v08 zweite Schattenstufe: dunkle Keile zwischen den Bart-Straehnen
    # (unten, wo sie sich trennen) -> Tiefe statt flacher Flaeche
    # v09: V-Keile, die aus den Kerben zwischen den Spitzen nach oben laufen
    _dep = max(0.0, min(1.0, (-nz - 0.56) / 0.40))
    _beard_dk[v.index] = 0.5 + (0.30 * _dep - _tri0) * 9.0 if _dep > 0.0 else 0.0
    s_ = max(0.0, min(1.0, (-nz - 0.30) / 0.70)) ** 1.4
    u = math.atan2(p0.x, p0.y - _BC.y)               # 0 = vorne
    ridge, tri, k = beard_lock(u, s_) if ANIME else lock_at(u * (1.0 + 0.30 * s_), p0.z)
    v.co += ell_normal(p0, _BC, BEARD_R) * LOCK_A * (0.8 + 0.4 * _hash(k)) * ridge
    # Wangen-Oberkante: kleine Haarspitzen statt glatter Schalenkante; nur
    # seitlich (|u| > 0.55, ausserhalb Schnauzer/Lippe)
    _d = _c - (p0.z + BEARD_RISE * p0.y)
    _sw = max(0.0, min(1.0, (abs(u) - 0.52) / 0.25))
    if _d < 0.08 and _sw > 0.0:
        v.co.z += (1.0 - _d / 0.08) ** 1.5 * 0.070 * (0.0 if ANIME else 1.0) * _sw * tri * (0.7 + 0.6 * _hash(k + 11))
    if s_ <= 0.0:
        continue
    tip = tri * (1.15 * BEARD_TIPS[min(abs(k), 4)] if ANIME else (0.75 + 0.5 * _hash(k + 7)))
    chin = math.exp(-(u / 0.55) ** 2)
    v.co.x *= 1.0 + 0.10 * s_ * abs(math.sin(u))     # v03 breiterer, kantiger Kiefer
    v.co.z -= s_ * (0.095 * TIP_K * tip + 0.085 * chin)
    v.co.y += s_ * 0.050 * chin
if ANIME:
    # v09 Glanzband aus der VERFORMTEN Hoehe -> Oberkante liegt waagerecht
    # (nicht wellig), spitze Zacken laufen je Straehne nach unten
    for v in beard.data.vertices:
        _t = -_beard_hd[v.index]
        _hw = 0.020 + 0.120 * _t ** 3.0
        _beard_hd[v.index] = 10.0 + 0.030 * (-(v.co.z - _BC.z) / _BRZ - 0.54 - _hw) / _hw
    beard.data.materials[0] = M["BEARD"]
    _hd = beard.data.attributes.new("hd", 'FLOAT', 'POINT')
    _dk = beard.data.attributes.new("dk", 'FLOAT', 'POINT')
    _bn = beard.data.attributes.new("bn", 'FLOAT_VECTOR', 'POINT')
    for i_, val in _beard_hd.items():
        _hd.data[i_].value = val
        _dk.data[i_].value = _beard_dk[i_]
        _bn.data[i_].vector = _beard_bn[i_]
head_objs.append(beard)

# v02 NACKENHAAR: die Haar-Kalotte endet hinten auf Ohrhoehe -> in den
# Rueckansichten (Spiel az135/az225) sah man einen kahlen Hinterkopf. Die
# hintere Kopfschale wird bis zum Nacken mit Haar belegt; vorne schliesst sie
# mit kleiner Ueberlappung an die Bart-Hinterkante an (gleiche Neigung).
NACKEN_R = (HR * HSX * 1.024, HR * HSY * 1.024, HR * HSZ * 1.024)
nacken = uv_sphere("haar_nacken", (0, 0, 0), NACKEN_R, M["HAIR_BASE"] if ANIME else M["HAIR"],
                   segs=192, rings=120)
bisect_keep(nacken, (0, -0.07, -0.05), (0, 1.0, 0.35), keep_positive=False)
# Anime: Fuellung endet hoeher, darunter zeichnen die Bueschel-Spitzen die Kante
bisect_keep(nacken, (0, -0.5, -0.22 if ANIME else -0.37), (0, 0.35, 1.0), keep_positive=True)
# v05: gleiches Straehnen-Raster wie das Kopfhaar (laeuft durch), unten
# haengen die Straehnen in Spitzen in den Nacken
for v in nacken.data.vertices:
    p0 = v.co.copy()
    ridge, tri, k = lock_at(math.atan2(p0.x, p0.y), p0.z)
    v.co += ell_normal(p0, Vector(), NACKEN_R) * LOCK_A * (0.8 + 0.4 * _hash(k)) * ridge
    g = max(0.0, 1.0 - (0.35 * (p0.y + 0.5) + (p0.z + 0.37)) / 0.07)
    v.co.z -= g * 0.055 * (0.0 if ANIME else TIP_K) * tri * (0.7 + 0.6 * _hash(k + 5))
# echte Dicke statt hauchduenner Schale: sonst liegt an Schlaefe/Ohr ein
# dunkler Spalt zwischen Haarkante und Kopfhaut frei
_sn = nacken.modifiers.new("s", 'SOLIDIFY'); _sn.thickness = 0.016; _sn.offset = -1
head_objs.append(nacken)

# v05 KOPFHAAR: die glatte Kalotte aus cartoon_parts (Archer) wird fuer den
# Milizionaer ersetzt: gleiche Form und Schnittebene, aber hochaufgeloest mit
# Straehnen und einem gezackten Haaransatz (Straehnen-Spitzen ueber der Stirn).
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
# === v04 CHARAKTERKOPF (Nutzer 2026-12-20: v03-Gesicht "gefaellt mir immer
# noch nicht"). Formsprache "harter Kerl" statt Kulleraugen-Kugel:
#  - kleine, schmale Augen (runde Riesenaugen lesen kindlich), von dicken
#    Brauen schraeg angeschnitten -> grimmiger Blick ohne aufgeklebte Lider
#  - grosse Knollnase mit Nasenruecken + Nasenfluegeln (waechst aus dem
#    Gesicht statt als Kugel davor zu kleben), leicht waermer als die Haut
#  - voller Walross-Schnauzer als VOLUMEN, Enden laufen in den Vollbart
#  - ernster, leicht nach unten gezogener Mund (Laecheln passte nicht zu
#    den Brauen); MUND-FREI prueft, dass er sichtbar bleibt
M["NOSE"] = cp.mat("nose", (0.81, 0.46, 0.32), rough=0.95)


def drop(prefixes):
    for o in [o for o in head_objs if o.name.startswith(prefixes)]:
        head_objs.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)


drop(("sklera", "iris", "glanz", "Braue_", "nase", "MundDecal"))

EYE_X, EYE_Z, EYE_R = 0.170, 0.030, 0.112
for sgn in (1, -1):
    ex = sgn * EYE_X
    ey = cp.yface(ex, EYE_Z) - 0.035
    head_objs.append(cp.sphere("sklera", (ex, ey, EYE_Z), EYE_R, M["WHITE"], scale=(1.12, 0.62, 0.92)))
    head_objs.append(cp.sphere("iris", (ex - sgn * 0.006, ey + EYE_R * 0.55, EYE_Z - 0.008),
                               EYE_R * 0.64, M["IRIS"], scale=(1.0, 0.6, 1.0)))
    head_objs.append(cp.sphere("glanz", (ex + sgn * EYE_R * 0.14, ey + EYE_R * 0.86, EYE_Z + EYE_R * 0.16),
                               EYE_R * 0.16, M["WHITE"]))

# Dicke Brauen: innen tief und breit (schneiden das Auge schraeg an), aussen
# hoeher und schmaler. Liegen VOR der Augenflaeche -> echter Ueberhang.
BROW_PTS = 15
for sgn in (1, -1):
    bpts = []
    for i in range(BROW_PTS):
        xn = -1 + 2 * i / (BROW_PTS - 1)                  # -1 innen .. +1 aussen
        x = sgn * (0.172 + 0.128 * xn)
        z = 0.128 + 0.050 * xn + 0.012 * (1 - xn ** 2)
        r = 0.054 - 0.020 * (xn + 1) / 2
        _e = (abs(xn) - 0.72) / 0.28                      # Enden rund auslaufen (keine Schnittkante)
        if _e > 0:
            r *= max(0.18, math.sqrt(max(0.0, 1.0 - _e ** 2)))
        bpts.append((Vector((x, cp.yface(x, z) + 0.004, z)), r))
    head_objs.append(cp.tube(bpts, f"Braue_dick_{'R' if sgn > 0 else 'L'}", M["HAIR"], bevres=8))

# Knollnase + Nasenruecken + Nasenfluegel
NZ = -0.070
_ny = cp.yface(0, NZ)
head_objs.append(cp.sphere("nase", (0, _ny - 0.002, NZ), 0.098, M["NOSE"], scale=(1.05, 0.92, 0.86)))
for sgn in (1, -1):
    _fx, _fz = sgn * 0.066, NZ - 0.034
    head_objs.append(cp.sphere("nase_fluegel", (_fx, cp.yface(_fx, _fz) - 0.016, _fz), 0.044, M["NOSE"]))
# Nasenruecken: Anfang tief IM Kopf versenkt (keine sichtbare Kappe)
head_objs.append(cp.tube([(Vector((0, cp.yface(0, 0.080) - 0.050, 0.080)), 0.022),
                          (Vector((0, cp.yface(0, 0.030) - 0.018, 0.030)), 0.036),
                          (Vector((0, cp.yface(0, -0.020) - 0.004, -0.020)), 0.048),
                          (Vector((0, _ny + 0.010, NZ + 0.020)), 0.060)],
                         "nase_ruecken", M["NOSE"], bevres=8))


def build_schnauzer():
    """Voller Walross-Schnauzer: je Seite EINE pralle Roehre direkt unter der
    Nase, nach aussen und unten geschwungen; die Spitzen laufen in den Bart.
    Mitte unter der Nase verbunden -> liest bei 80 px als ein dunkler Block."""
    prof = [(0.000, -0.132, 0.046), (0.048, -0.138, 0.060), (0.100, -0.155, 0.062),
            (0.162, -0.184, 0.055), (0.204, -0.230, 0.043), (0.226, -0.280, 0.028),
            (0.234, -0.315, 0.013)]
    # v05: je Seite DREI gebuendelte Straehnen statt einer glatten Wurst
    # (oben/mitte/unten, leicht versetzt und unterschiedlich lang)
    STR = ((+0.027, -0.006, 0.60, 0.90), (0.000, +0.008, 0.72, 1.00), (-0.027, -0.004, 0.58, 0.95))
    if ANIME:
        STR = ((0.000, 0.000, 1.00, 1.00),)     # Anime: EINE klare Form je Seite
    objs = []
    for sgn in (1, -1):
        for j, (dz, dy, rs, ls) in enumerate(STR):
            n_ = len(prof)
            pts = []
            for i, (x, z, r) in enumerate(prof):
                f = i / (n_ - 1)
                x_ = x * (ls if f > 0.3 else 1.0)
                z_ = z + 0.010 + dz * (1.0 - 0.6 * f)
                # aussen tiefer eingebettet: die herabhaengenden Enden stehen
                # weniger vor und schatten die Lippe aus der Spielkamera nicht ab
                pts.append((Vector((sgn * x_, cp.yface(sgn * x_, z_) + 0.010 + dy - 0.11 * x_, z_)),
                            r * rs))
            objs.append(cp.tube(pts, f"schnauzer_{'R' if sgn > 0 else 'L'}{j}", M["HAIR"], bevres=8))
    return objs


head_objs.extend(build_schnauzer())

# Mund: unter dem Walross-Schnauzer verborgen; nur eine trotzige Unterlippe
# schaut zwischen Schnauzer und Bart hervor -> Bart + Schnauzer lesen als EINE
# geschlossene Form (ART_STYLE 2.4), ohne Hautfenster am Kinn.
LIP_Z = -0.205
head_objs.append(cp.sphere("lippe", (0, cp.yface(0, LIP_Z) + 0.020, LIP_Z), 0.070, M["NOSE"],
                           scale=(1.0, 0.50, 0.42)))

# Ohren: ohne sie las der Kopf in der 3/4-Ansicht als glatte Kugel (grosse
# kahle Flaeche zwischen Kotelett und Haar). Einfache Cartoon-Muschel: flache
# Hautschale, leicht nach hinten geneigt, Innenmulde waermer abgesetzt;
# sitzt knapp ueber der Bart-Oberkante (Kotelett laeuft davor hoch).
EAR_Y, EAR_Z = -0.035, 0.010
for sgn in (1, -1):
    _ex = sgn * (HR * HSX - 0.012)
    _rot = Euler((math.radians(-12), sgn * math.radians(-14), 0)).to_matrix()
    ear = cp.sphere("ohr", (_ex + sgn * 0.022, EAR_Y, EAR_Z), 1.0, M["SKIN"], scale=(0.034, 0.070, 0.112))
    inner = cp.sphere("ohr_innen", (_ex + sgn * 0.044, EAR_Y + 0.006, EAR_Z - 0.004), 1.0, M["NOSE"],
                      scale=(0.014, 0.042, 0.074))
    for _o in (ear, inner):                     # Neigung direkt ins Mesh (um den eigenen Mittelpunkt)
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
    M["IRIS_A"] = cp.mat("iris_anime", (0.16, 0.075, 0.03), rough=0.3)
    M["PUPIL"] = cp.mat("iris_pupil", (0.025, 0.010, 0.005), rough=0.3)
    M["BROW"] = cp.mat("hair_brow", cp.COL_HAIR, rough=0.95)
    AEX, AEZ = 0.168, 0.030
    ARX, ARY, ARZ = 0.122, 0.058, 0.118
    LID_SLOPE, LID_H = 0.38, 0.42          # Lidkante: Steigung nach aussen, Hoehe (x ARZ)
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
            z = 0.118 + (0.026 if BAU else 0.068) * xn - (0.022 if BAU else 0.010) * xn ** 2   # Bauarbeiter: freundlicher
            r = 0.030 * (1.0 - 0.80 * (xn + 1) / 2) + 0.004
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

    # Pony (u = 0 vorne): Mitte am laengsten, Spitzen ueber den Brauen
    PONY = ((0.05, -0.04, 0.165, 0.125, 0.00), (0.44, 0.30, 0.200, 0.120, 0.05),
            (-0.40, -0.27, 0.212, 0.118, -0.05), (0.86, 0.78, 0.240, 0.105, 0.05),
            (-0.84, -0.74, 0.248, 0.105, -0.05))
    LN2 = ((-0.38, 0.40, 0.90), (0.30, 0.50, 0.94))
    for j, (u0, u1, z1, w0, sw) in enumerate(PONY):
        bueschel(f"bueschel_pony_{j}", u0, 0.420, u1, z1, w0, sway=sw, hl_t=0.64, ol_t=0.50,
                 lines=LN2, dk_t=0.36)
    # v08 Deckschicht: kuerzere Straehnen zwischen den Pony-Buescheln, liegen
    # obenauf -> Haar in Lagen statt einer Reihe Zacken
    for j, (u0, z1, sw) in enumerate(((0.245, 0.232, 0.03), (-0.175, 0.226, -0.03),
                                      (0.650, 0.262, 0.05), (-0.620, 0.268, -0.05))):
        bueschel(f"bueschel_pony_deck_{j}", u0, 0.410, u0 + sw, z1, 0.080, off0=0.016, off1=0.046,
                 th0=0.024, sway=sw, hl_t=0.60, ol_t=0.40, lines=((0.05, 0.45, 0.90),), teeth=2)
    for sgn in (1, -1):
        sd = 'R' if sgn > 0 else 'L'
        # Schlaefe + Kotelett vor dem Ohr bis an den Bart
        bueschel(f"bueschel_schlaefe_{sd}", sgn * 1.12, 0.400, sgn * 1.22, 0.150, 0.095, sway=sgn * 0.04,
                 hl_t=0.50, ol_t=0.45, lines=((0.10, 0.40, 0.90),), dk_t=0.34)
        bueschel(f"bueschel_kotelett_{sd}", sgn * 1.36, 0.390, sgn * 1.34, -0.075, 0.080, off1=0.020,
                 hl_t=0.30, ol_t=0.25, lines=((-0.20, 0.30, 0.92),), dk_t=0.22)
        # ueber dem Ohr
        bueschel(f"bueschel_ohr_{sd}", sgn * 1.72, 0.390, sgn * 1.66, 0.130, 0.105, sway=-sgn * 0.05,
                 hl_t=0.55, ol_t=0.45, lines=LN2, dk_t=0.36)
        # v08 Deckschicht an der Seite (zwischen Schlaefe und Ohr)
        bueschel(f"bueschel_seite_deck_{sd}", sgn * 1.46, 0.400, sgn * 1.52, 0.205, 0.078,
                 off0=0.016, off1=0.044, th0=0.024, sway=sgn * 0.03, hl_t=0.55, ol_t=0.40,
                 lines=((0.0, 0.45, 0.90),), teeth=2)
    # Kranz am Hinterkopf: haengt unter der Krempe in Spitzen in den Nacken
    BACK = ((2.10, -0.24, 0.10), (2.42, -0.36, -0.06), (2.74, -0.30, 0.06), (math.pi, -0.40, 0.0),
            (-2.74, -0.31, -0.06), (-2.42, -0.37, 0.06), (-2.10, -0.25, -0.10))
    for j, (u0, z1, sw) in enumerate(BACK):
        bueschel(f"bueschel_hinten_{j}", u0, 0.380, u0 + sw * 0.6, z1, 0.130,
                 flick=0.030, sway=sw, th0=0.034, hl_t=0.36, ol_t=0.32,
                 lines=((-0.40, 0.36, 0.92), (0.28, 0.46, 0.95)), dk_t=0.26)
    # v08 Deckschicht hinten: kuerzere Straehnen in den Luecken, Spitzen leicht
    # abstehend; aussen je eine kleine Gabel-Straehne
    for j in range(len(BACK) - 1):
        u0 = 0.5 * (BACK[j][0] + BACK[j + 1][0]) if BACK[j][0] * BACK[j + 1][0] > 0 else (
            0.5 * (BACK[j][0] + BACK[j + 1][0] + 2.0 * math.pi))
        sw = 0.08 if j % 2 else -0.08
        z1 = -0.14 - 0.06 * _hash(j + 31)
        bueschel(f"bueschel_hinten_deck_{j}", u0, 0.370, u0 + sw * 0.5, z1, 0.092,
                 off0=0.018, off1=0.056, flick=0.045, sway=sw, th0=0.026, hl_t=0.42, ol_t=0.30,
                 lines=((0.0, 0.42, 0.92),), teeth=2)
    for sgn in (1, -1):
        bueschel(f"bueschel_hinten_gabel_{'R' if sgn > 0 else 'L'}", sgn * 1.90, 0.360, sgn * 1.80, -0.02,
                 0.070, off0=0.016, off1=0.034, flick=0.012, sway=sgn * 0.06, th0=0.022,
                 hl_t=0.48, ol_t=0.30, teeth=2)
    # Bart: gezeichnete Trennlinien zwischen den Bueschel-Straehnen (laufen
    # in die Kerben zwischen den Bart-Spitzen) -> Bart liest als Haar-Buschel
    def beard_pt(u, nz):
        """Punkt auf der verformten Bart-Oberflaeche an einer Straehnen-Grenze
        (dort ist Wulst = Spitze = 0) -> gleiche Verformung wie der Bart."""
        rh = math.sqrt(max(0.0, 1.0 - nz * nz))
        p_ = Vector((BEARD_R[0] * rh * math.sin(u), _BC.y + BEARD_R[1] * rh * math.cos(u), _BC.z + _BRZ * nz))
        s_ = max(0.0, min(1.0, (-nz - 0.30) / 0.70)) ** 1.4
        chin = math.exp(-(u / 0.55) ** 2)
        q = p_.copy()
        q.x *= 1.0 + 0.10 * s_ * abs(math.sin(u))
        q.z -= s_ * 0.085 * chin
        q.y += s_ * 0.050 * chin
        return q + ell_normal(p_, _BC, BEARD_R) * 0.004

    def boundary_u(kk, nz, lo, hi):
        """u der Straehnen-Grenze phi = kk auf Hoehe nz (Bisektion)."""
        s_ = max(0.0, min(1.0, (-nz - 0.30) / 0.70)) ** 1.4
        z_ = _BC.z + _BRZ * nz

        def phi(u):
            uu = u * (1.0 + 0.30 * s_)
            if ANIME:
                return uu / BEARD_W + 0.5
            return uu / LOCK_W + 0.5 + 0.28 * math.sin(2.0 * uu + 1.1) + 0.32 * math.sin(4.5 * z_ + 0.7)
        a, b = lo, hi
        if (phi(a) - kk) * (phi(b) - kk) > 0:
            return None
        for _ in range(40):
            m = 0.5 * (a + b)
            if (phi(a) - kk) * (phi(m) - kk) <= 0:
                b = m
            else:
                a = m
        return 0.5 * (a + b)

    _cut = BEARD_TOP_FRONT + BEARD_RISE * (HR * HSY)
    for kk in (range(-2, 4) if ANIME else range(-3, 4)):
        pts = []
        for i in range(19):
            nz = -0.20 - 0.66 * i / 18
            u = boundary_u(kk, nz, -1.75, 1.75)
            if u is None:
                continue
            q = beard_pt(u, nz)
            # nur unterhalb Mund/Schnauzer und der Wangen-Oberkante
            if q.z + BEARD_RISE * q.y > _cut - 0.05 or (abs(u) < 0.55 and q.z > -0.31):
                continue
            pts.append(q)
        if len(pts) < 5:
            continue
        n_ = len(pts)
        head_objs.append(cp.tube([(q, 0.0075 * max(0.12, math.sin(math.pi * (i + 0.5) / n_)) ** 0.7)
                                  for i, q in enumerate(pts)], f"bartlinie_{kk + 3}", M["HAIR_LINE"],
                                 bevres=4))
    # v08 kurze Mittel-Linien unten in jeder Bart-Straehne (Straehne teilt sich
    # zur Spitze hin); auf die echte, verformte Bart-Oberflaeche projiziert
    from mathutils.bvhtree import BVHTree
    _bme = beard.data
    _bvh = BVHTree.FromPolygons([v.co.copy() for v in _bme.vertices], [tuple(pg.vertices) for pg in _bme.polygons])
    for kk in (range(-1, 2) if ANIME else range(-3, 3)):
        pts = []
        for i in range(15):
            nz = -0.50 - 0.40 * i / 14
            u = boundary_u(kk + 0.5, nz, -1.75, 1.75)
            if u is None:
                continue
            rh = math.sqrt(max(0.0, 1.0 - nz * nz))
            p_ = Vector((BEARD_R[0] * rh * math.sin(u), _BC.y + BEARD_R[1] * rh * math.cos(u), _BC.z + _BRZ * nz))
            nrm = ell_normal(p_, _BC, BEARD_R)
            hit, hn, _fi, _dd = _bvh.ray_cast(p_ + nrm * 0.30, -nrm, 0.60)
            if hit is None:
                break
            pts.append(hit + hn.normalized() * 0.0035)
        if len(pts) < 5:
            continue
        n_ = len(pts)
        head_objs.append(cp.tube([(q, 0.0058 * max(0.12, math.sin(math.pi * (i + 0.5) / n_)) ** 0.7)
                                  for i, q in enumerate(pts)], f"linie_bart_mitte_{kk + 3}", M["HAIR_LINE"],
                                 bevres=3))
    # v08 Schnauzer: je Seite zwei gezeichnete Straehnenlinien
    _prof = [(0.000, -0.132, 0.046), (0.048, -0.138, 0.060), (0.100, -0.155, 0.062),
             (0.162, -0.184, 0.055), (0.204, -0.230, 0.043), (0.226, -0.280, 0.028),
             (0.234, -0.315, 0.013)]
    for sgn in (1, -1):
        for li, th_ in enumerate((0.55, -0.30)):
            pts = []
            for i, (x, z, r) in enumerate(_prof):
                f = i / (len(_prof) - 1)
                if f < 0.15:
                    continue
                z_ = z + 0.010
                c_ = Vector((sgn * x, cp.yface(sgn * x, z_) + 0.010 - 0.11 * x, z_))
                ua = math.asin(max(-1.0, min(1.0, sgn * x / (HR * HSX))))
                d_ = Vector((math.sin(ua), math.cos(ua), 0.0))
                q = c_ + d_ * ((r + 0.003) * math.cos(th_)) + Vector((0, 0, 1)) * ((r + 0.003) * math.sin(th_))
                pts.append((q, 0.0040 * max(0.2, math.sin(math.pi * min(1.0, (f - 0.15) / 0.80))) ** 0.6))
            head_objs.append(cp.tube(pts, f"linie_schnauzer_{'R' if sgn > 0 else 'L'}{li}", M["HAIR_LINE"],
                                     bevres=3))
    # kleine Anime-Nase
    _nz = -0.070
    head_objs.append(cp.sphere("nase", (0, cp.yface(0, _nz) - 0.010, _nz), 1.0, M["NOSE"],
                               scale=(0.050, 0.060, 0.056)))

# --- EISENHUT ------------------------------------------------------------------
_HUT = M["STROH"] if BAU else M["STEEL"]
HAT_TILT = 15.0 if BAU else 11.0                    # Grad: Krempe vorne HOEHER (Augen frei)
HAT_C = Vector((0.0, -0.02, 0.21))  # Kuppel-Zentrum (kopf-lokal)
HAT_RAD = (0.50, 0.49, 0.38)
BRIM_Z = 0.335                      # Krempen-Mitte (seitlich)
BRIM_MAJ, BRIM_MIN, BRIM_FLAT = 0.505, 0.052, 0.50
_ta = math.radians(HAT_TILT)
_bn = Vector((0.0, -math.sin(_ta), math.cos(_ta)))
_bc = Vector((0.0, HAT_C.y, BRIM_Z))
dome = uv_sphere("hut_kuppel", HAT_C, HAT_RAD, _HUT)
bisect_keep(dome, _bc, _bn, keep_positive=True)
_sd = dome.modifiers.new("s", 'SOLIDIFY'); _sd.thickness = 0.03; _sd.offset = -1

# v02 Krempe: flaches, leicht abfallendes Blech (statt dickem Torus-Wulst) mit
# gerolltem Rand — liest als geschmiedeter Eisenhut, nicht als Steckteil.
BRIM_RIN, BRIM_ROUT, BRIM_DROP, BRIM_ROLL = 0.40, 0.535, 0.045, 0.026
if BAU:                             # Strohhut: breite Krempe, seitlich und hinten haengend
    BRIM_ROUT, BRIM_DROP = float(_arg("krempe", 0.70)), 0.13
_BRIM_Y = HAT_RAD[1] / HAT_RAD[0]


def brim_drop(a):
    """Abfall der Krempe je Azimut: vorne fast flach (Augen frei aus der
    30-Grad-Spielkamera), seitlich/hinten haengt sie wie beim Eisenhut."""
    return BRIM_DROP * (0.10 + 0.90 * (1.0 - math.sin(a)) / 2.0)


def brim_local_to_world(p):
    """Krempen-lokal (Ebene z=0) -> kopf-lokal: Neigung HAT_TILT, Mitte _bc."""
    return Matrix.Translation(_bc) @ Matrix.Rotation(_ta, 4, 'X') @ p


_bmb = bmesh.new()
_NU, _NRB = 96, 6
_rows = []
for ir in range(_NRB):
    t = ir / (_NRB - 1)
    r = BRIM_RIN + (BRIM_ROUT - BRIM_RIN) * t
    _rows.append([_bmb.verts.new(brim_local_to_world(
        Vector((r * math.cos(2 * math.pi * k / _NU), _BRIM_Y * r * math.sin(2 * math.pi * k / _NU),
                -brim_drop(2 * math.pi * k / _NU) * t * t))))
        for k in range(_NU)])
for a_, b_ in zip(_rows, _rows[1:]):
    for k in range(_NU):
        _bmb.faces.new((a_[k], a_[(k + 1) % _NU], b_[(k + 1) % _NU], b_[k]))
bmesh.ops.recalc_face_normals(_bmb, faces=_bmb.faces)
_mb = bpy.data.meshes.new("hut_krempe"); _bmb.to_mesh(_mb); _bmb.free()
brim = bpy.data.objects.new("hut_krempe", _mb); bpy.context.collection.objects.link(brim)
for p_ in _mb.polygons:
    p_.use_smooth = True
brim.data.materials.append(_HUT)
_sbr = brim.modifiers.new("s", 'SOLIDIFY'); _sbr.thickness = 0.026; _sbr.offset = 0
# gerollter Rand: Roehre entlang der Aussenkante
_roll = [(brim_local_to_world(Vector((BRIM_ROUT * math.cos(2 * math.pi * k / 48),
                                     _BRIM_Y * BRIM_ROUT * math.sin(2 * math.pi * k / 48),
                                     -brim_drop(2 * math.pi * k / 48)))), BRIM_ROLL)
         for k in range(48)]
roll = cp.tube(_roll, "hut_krempe_rand", _HUT, bevres=8)
roll.data.splines[0].use_cyclic_u = True          # geschlossener Ring
roll.data.use_fill_caps = False
if BAU:       # Strohhut: blaues Band statt Kamm und Knauf
    _bd = [(brim_local_to_world(Vector((0.462 * math.cos(2 * math.pi * k / 48),
                                        _BRIM_Y * 0.462 * math.sin(2 * math.pi * k / 48), 0.060))), 0.040)
           for k in range(48)]
    band = cp.tube(_bd, "hut_band", M["BLUE"], bevres=8)
    band.data.splines[0].use_cyclic_u = True
    band.data.use_fill_caps = False
# Kamm: schmaler Grat laengs ueber die Kuppel (Silhouetten-Akzent oben)
kamm = uv_sphere("hut_kamm", HAT_C, (0.068, HAT_RAD[1] + 0.016, HAT_RAD[2] + 0.050),
                 _HUT, segs=40, rings=32)
bisect_keep(kamm, _bc, _bn, keep_positive=True)
knob = uv_sphere("hut_knauf", (0.0, HAT_C.y, HAT_C.z + HAT_RAD[2] + 0.040), (0.052,) * 3,
                 M["GOLD"], segs=24, rings=16)
head_objs += [dome, brim, roll, kamm, knob]
if BAU:
    for _o in (kamm, knob):
        head_objs.remove(_o); bpy.data.objects.remove(_o)
    head_objs.append(band)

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
            x = 0.30 + (-0.31 - 0.30) * t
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


if not BAU:                         # traegt das Schwert; ohne ihn bleibt das Hemd des Bauarbeiters EINE blaue Flaeche (2.2)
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

# === ARMSCHIENEN an BEIDEN Unterarmen (koaxial, Archer-Bauweise) ===============
BR_T = ((0.2437, arm_r_at_t(0.2437) + 0.004), (0.3066, 0.147), (0.409, 0.145),
        (0.495, 0.136), (0.558, 0.118))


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
        for tA, tB in ((0.327, 0.365), (0.443, 0.481)):
            cp.rod(line_pt(side, tA), line_pt(side, tB), brac_r_at_t((tA + tB) / 2) + 0.003,
                   M["LEATH_D"], f"armschiene_{side}_riemen", verts=24)
    else:
        cp.tube([(fore_pt(side, q), r) for q, r in BRP], f"armschiene_{side}", M["LEATH"], bevres=16)
        for qA, qB in ((0.270, 0.330), (0.454, 0.514)):
            cp.rod(fore_pt(side, qA), fore_pt(side, qB), brp_r((qA + qB) / 2) + 0.003,
                   M["LEATH_D"], f"armschiene_{side}_riemen", verts=24)

# === SCHWERT (rechte Faust, aufrecht) ==========================================
# Achse s ab Faustmitte; Griff steckt koaxial im Faustvolumen (Verbund-Prinzip
# wie der Bogen-Griffstab). Klinge = EINE graue Form (kein Hohlschliff).
# v02 wuchtiger: breitere Klinge, laengere Parierstange, groesserer Knauf
S_POMMEL, S_GRIP0, S_GRIP1, S_GUARD = -0.255, -0.235, 0.24, 0.27
BLADE_L, BLADE_HW, BLADE_HT = 1.15, 0.112, 0.028
GUARD_HL = 0.19
SF = FIST_C["R"]


def sp(s):
    return SF + D_SW * s


if not BAU:
    cp.tube([(sp(S_GRIP0), 0.040), (sp((S_GRIP0 + S_GRIP1) / 2), 0.042), (sp(S_GRIP1), 0.040)],
            "schwert_griff", M["LEATH_D"], bevres=10)
    uv_sphere("schwert_knauf", sp(S_POMMEL), (0.072, 0.072, 0.072), M["GOLD"], segs=24, rings=16)
    _g0, _g1 = sp(S_GUARD) - W_SW * GUARD_HL, sp(S_GUARD) + W_SW * GUARD_HL
    cp.tube([(_g0, 0.040), (sp(S_GUARD), 0.047), (_g1, 0.040)], "schwert_parier",
            M["GOLD"], bevres=10)
    for gp in (_g0, _g1):
        uv_sphere("schwert_parier_end", gp, (0.053, 0.053, 0.053), M["GOLD"], segs=20, rings=12)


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




def build_hammer():
    """Grosser Hammer: Holzstiel, blaue Griffwicklung, Stahlkopf; geschlagen wird entlang W_SW."""
    HL = float(_arg("stiel", 1.27))            # Faustmitte -> Mitte des Kopfes
    cp.tube([(sp(-0.12), 0.044), (sp(0.24), 0.044)], "schwert_griff", M["BLUE"], bevres=10)
    cp.tube([(sp(0.23), 0.040), (sp(HL + 0.19), 0.044)], "schwert_stiel", M["WOOD"], bevres=10)
    R_ = Matrix((N_SW, D_SW, W_SW)).transposed().to_4x4()
    for name, z, size in (("schwert_klinge", 0.0, (0.28, 0.30, 0.46)),
                          ("schwert_klinge_bahn", 0.25, (0.33, 0.35, 0.12)),
                          ("schwert_klinge_bahn2", -0.25, (0.33, 0.35, 0.12))):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=0.028, segments=3, affect='EDGES', profile=0.6)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        me.materials.append(M["STEEL"])
        ob.matrix_world = Matrix.Translation(sp(HL) + W_SW * z) @ R_


if BAU:
    build_hammer()
else:
    build_blade("schwert_klinge", sp(S_GUARD + 0.02), D_SW, W_SW, N_SW,
                BLADE_L, BLADE_HW, BLADE_HT, M["STEEL"])

# === RUNDSCHILD (linke Faust, Mittelgriff) =====================================
SH_R_, SH_T, SH_OFF = 0.42, 0.05, 0.150      # Radius, Brettstaerke, Abstand Faust->Brettmitte
SC = FIST_C["L"] + N_SH * SH_OFF
_up = G_SH                                    # Griffachse (Ref: senkrecht)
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


if not BAU:
    disc("schild_brett", SH_R_ - 0.02, SH_T * 0.70, 0.0, M["WOOD"])               # Holzkern
    # v02: GEWOELBTE blaue Front (flache Kugelkappe) statt flacher Scheibe
    SH_DOME = 0.075
    _front = uv_sphere("schild_front", (0, 0, 0), (SH_R_ - 0.035, SH_R_ - 0.035, SH_DOME), M["BLUE"],
                       segs=64, rings=32)
    bisect_keep(_front, (0, 0, 0), (0, 0, 1), keep_positive=True)
    _front.matrix_world = Matrix.Translation(SC + N_SH * (SH_T * 0.35 - 0.004)) @ SHM
    bpy.ops.mesh.primitive_torus_add(major_radius=SH_R_ - 0.03, minor_radius=SH_T * 0.62,
                                     major_segments=72, minor_segments=14)
    _rim = bpy.context.active_object; _rim.name = "schild_rand"
    bpy.ops.object.shade_smooth(); _rim.data.materials.append(M["WOOD"])
    _rim.matrix_world = Matrix.Translation(SC) @ SHM
    # EIN Goldbuckel mittig (Halbkugel, flach)
    _boss = uv_sphere("schild_buckel", (0, 0, 0), (0.105, 0.105, 0.072), M["GOLD"], segs=32, rings=16)
    bisect_keep(_boss, (0, 0, 0), (0, 0, 1), keep_positive=True)
    _boss.matrix_world = Matrix.Translation(SC + N_SH * (SH_T * 0.35 + SH_DOME - 0.030)) @ SHM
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
allp = obj_pts(FIG)                   # inkl. Waffen (Bild-Rahmung der Posen)
# Figurenhoehe OHNE Waffen (in Posen ragt das Schwert ueber den Hut; bei der
# Referenz liegen Schwert/Schild innerhalb -> identischer Wert)
_bodyp = obj_pts(tuple(p for p in FIG if p not in ("schwert", "schild")))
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

# --- SCHWERT: Laenge >= 60 % T (entlang der Achse, Knauf bis Spitze)
sw_pts = obj_pts(("schwert",))
_s = [(p - SF).dot(D_SW) for p in sw_pts]
sw_len = max(_s) - min(_s)
print(f"SCHWERT: Laenge {sw_len:.3f} = {100 * sw_len / T:.0f}% von T (>= 60%) | "
      f"Spitze z {max(p.z for p in sw_pts):.3f} x {max(p.x for p in sw_pts):+.3f}")
assert sw_len >= 0.60 * T, f"Schwert zu kurz ({100 * sw_len / T:.0f}% von T)"

# --- SCHWERT-FREI: kein Teil des Schwerts (ausser dem Griff IN der Faust)
# beruehrt Arm, Armschiene, Aermel, Koerper oder Kopf
SW_PARTS = ("schwert_klinge", "schwert_stiel") if BAU else ("schwert_klinge", "schwert_parier", "schwert_knauf")
BODY_R = ("arm_R", "armschiene_R", "aermel_R", "aermel_kappe_R", "schulter_R",
          "rumpf", "tunika", "rock", "guertel", "kopf", "hut", "bart", "bein", "stiefel")
# Posen: Schwert/Schild bewegen sich frei -> auch gegen die andere Koerperseite,
# Haar/Ohren/Kragen und die jeweils andere Waffe pruefen
POSE_EXTRA = ("haar", "bueschel", "ohr", "schnauzer", "kragen", "hals", "riemen")
if POSE != "ref":
    BODY_R = BODY_R + POSE_EXTRA + ("arm_L", "armschiene_L", "aermel_L", "aermel_kappe_L",
                                    "schulter_L", "handL_", "schild")
c_sw = clearance(SW_PARTS, BODY_R)
c_sw_hand = clearance(("schwert_klinge", "schwert_parier"), ("handR_",))
if POSE != "ref" and c_sw < 0.01:
    # Diagnose: welches Schwertteil trifft welches Koerperteil
    for _a in SW_PARTS:
        for _b in BODY_R:
            _c = clearance((_a,), (_b,))
            if _c < 0.01:
                print(f"  SCHWERT-KONTAKT {_a} -> {_b}: {_c:+.3f}")
print(f"SCHWERT-FREI: Klinge/Parier/Knauf -> Koerper {c_sw:+.3f} (>= +0.01) | "
      f"Klinge/Parier -> Faust {c_sw_hand:+.3f} (>= 0)")
must(c_sw >= 0.01, f"Schwert beruehrt/durchdringt den Koerper ({c_sw:+.3f})")
must(c_sw_hand >= 0.0, f"Parierstange/Klinge steckt in der Faust ({c_sw_hand:+.3f})")

# --- SCHILD-FREI: Brett/Front/Rand/Buckel beruehren den Koerper nicht; die
# Faust (Handruecken) sticht NICHT durch das Brett
SH_PARTS = ("schild_brett", "schild_front", "schild_rand", "schild_buckel")
BODY_L = ("arm_L", "armschiene_L", "aermel_L", "aermel_kappe_L", "schulter_L",
          "rumpf", "tunika", "rock", "guertel", "kopf", "hut", "bart", "bein", "stiefel")
if POSE != "ref":
    BODY_L = BODY_L + POSE_EXTRA + ("arm_R", "armschiene_R", "aermel_R", "aermel_kappe_R",
                                    "schulter_R", "handR_", "schwert")
c_sh = clearance(SH_PARTS, BODY_L)
c_sh_hand = clearance(SH_PARTS, ("handL_",))
if POSE != "ref" and c_sh < 0.01:
    for _b in BODY_L:
        _c = clearance(SH_PARTS, (_b,))
        if _c < 0.01:
            print(f"  SCHILD-KONTAKT -> {_b}: {_c:+.3f}")
print(f"SCHILD-FREI: Schild -> Koerper {c_sh:+.3f} (>= +0.01) | "
      f"Schild -> Faust {c_sh_hand:+.3f} (>= +0.005)")
must(c_sh >= 0.01, f"Schild beruehrt/durchdringt den Koerper ({c_sh:+.3f})")
must(c_sh_hand >= 0.005, f"Faust sticht durch das Schildbrett ({c_sh_hand:+.3f})")


# --- AUGEN-FREI + MUND-FREI in der SPIELKAMERA (30 Grad von oben) -----------
# Echte Sichtpruefung per Strahl: von jedem Gesichtsmerkmal zur Kamera. Zaehlt
# nur, was der Kopf selbst nicht ohnehin verdeckt (Rueckseite/Unterseite).
# Sicherheitsabstand: der Strahl startet MARGIN oberhalb der Brauen bzw.
# MARGIN unterhalb der Mundlinie — bleibt auch DER frei, ist Luft da.
OCC_HEAD = bvh_of(("kopf", "nase", "sklera", "iris", "haar"))
OCC_HAT = bvh_of(("hut",))
OCC_BEARD = bvh_of(("bart",))
OCC_SCHNAUZER = bvh_of(("schnauzer_",))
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
    bb, bv = blocked(brauen, OCC_HAT, c, dz=+MARGIN)
    ab, av = blocked(augen, OCC_HAT, c)
    mb, mv = blocked(mund, OCC_BEARD, c)
    ms, msv = blocked(mund, OCC_SCHNAUZER, c)
    print(f"AUGEN-FREI az{az}: Brauen (+{MARGIN}) vom Hut verdeckt {bb}/{bv} | "
          f"Augen verdeckt {ab}/{av} (alle 0)")
    print(f"LIPPE-SICHTBAR az{az}: vom Bart verdeckt {mb}/{mv} | vom Schnauzer verdeckt "
          f"{ms}/{msv} = {100*ms/max(msv,1):.0f}% (Bart 0, Schnauzer <= 50%)")
    assert ms / max(msv, 1) <= 0.50, f"Schnauzer verdeckt die Unterlippe (az{az})"
    # IRIS-SICHTBAR: Brauen duerfen die Augen anschneiden, aber nicht schliessen
    ib, iv = blocked(iris, OCC_BROWS, c)
    print(f"IRIS-SICHTBAR az{az}: von den Brauen verdeckt {ib}/{iv} = {100*ib/max(iv,1):.0f}% (<= 40%)")
    assert iv > 0 and ib / iv <= 0.40, f"Brauen verdecken die Iris zu stark (az{az})"
    assert bv > 0 and av > 0 and mv > 0, f"Gesicht aus az{az} nicht sichtbar?"
    assert bb == 0 and ab == 0, f"Hutkrempe verdeckt Brauen/Augen (az{az})"
    assert mb == 0, f"Bart verdeckt die Unterlippe (az{az})"
    if ANIME:
        OCC_BANGS = bvh_of(("bueschel_",))
        pb, pv = blocked(brauen, OCC_BANGS, c)
        pa, pav = blocked(augen, OCC_BANGS, c)
        print(f"PONY-FREI az{az}: Brauen vom Haar verdeckt {pb}/{pv} = {100*pb/max(pv,1):.0f}% "
              f"(<= 20%) | Augen {pa}/{pav} (0)")
        assert pa == 0 and pb / max(pv, 1) <= 0.20, f"Pony verdeckt Augen/Brauen (az{az})"

if POSE != "ref":
    # --- GESICHT-FREI (Posen): Schwert, Schild, Arme, Faeuste verdecken weder
    # Augen noch Brauen; den Mund hoechstens zu 20 % (Spielkamera + Front)
    OCC_GEAR = bvh_of(("schwert", "schild", "hand", "arm_", "armschiene", "aermel", "schulter"))
    for az in ((0, 315) if BAU else (0, 45, 315)):      # der Bauarbeiter ist nur aus az315 zu sehen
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
    _sp = obj_pts(("schwert",))
    print(f"POSE {POSE}: Schwert z {min(p.z for p in _sp):.3f}..{max(p.z for p in _sp):.3f} | "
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
        "wood":  dict(tint=(0.56, 0.48, 0.56), hi=0.30, hi_thr=0.75, rim=0.0),
        "steel": dict(tint=(0.60, 0.64, 0.82), hi=0.90, hi_thr=0.50, rim=0.0),
        "gold":  dict(tint=(0.70, 0.46, 0.36), hi=1.10, hi_thr=0.45, rim=0.0),
        "stroh": dict(tint=(0.72, 0.52, 0.44), hi=0.0, rim=0.12),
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
    OL_K = float(_arg("linie", 1.0))      # Bauarbeiter: kraeftigere Linien, passend zur Baustelle
    OL_SMALL = {"sklera": 0.006, "Braue": 0.007, "nase": 0.007, "schnauzer": 0.008,
                "lippe": 0.005, "ohr": 0.007, "bart": 0.010, "haar": 0.010, "bueschel": 0.008,
                "hut_knauf": 0.010, "hut_kamm": 0.008, "mund_hoehle": 0.005}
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
                               "glanz", "ohr", "bartlinie", "bueschel", "linie_", "mund_")):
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
if BAU:
    GAME_VIEW = {45: (315, False)}       # blickt im Bild nach links unten, Hammer vor dem Koerper; nie gespiegelt
FACINGS = (45,) if BAU else (45, 135, 225, 315)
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
