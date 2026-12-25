# -*- coding: utf-8 -*-
"""BEWEGUNGSDATEN der Einheiten fuer einheit_bewegung.py.

Alle Werte gelten in Brust-Koordinaten (Blick +y, rechts +x, Masse in Figur-Einheiten, Grad):
  R, L     Faustmitten            pR, pL  Ellbogen-Richtung
  sw       Schwertrichtung        n       Normale der Schwungebene (Schneide laeuft in n x sw)
  pc       Handflaeche im Schwert-System (Klinge, Breite, Normale): die Faust sitzt starr am Griff
  sh       Schild-Normale
  d v s    Brust: Drehung (+ = rechte Schulter vor), Beugung vor, Neigung nach rechts
  k        Kopf zusaetzlich (Drehung, Heben, Neigung); er gleicht die Brust sonst zu `blick` aus
  h        Huefte (rechts, vor, hoch)
  fR fL    Fussversatz (rechts, vor, hoch)     tR tL  Fuss (+ Ferse hoch, - Spitze hoch)
  o j y    ganze Figur: Ort, Sprung, Drehung   q      Strecken > 1, Stauchen < 1    kipp  Umfallen
  wind     Grundauslenkung des Umhangs         mund   offener Mund (Kampfschrei)
Speerkaempfer: gr  Griffstelle am Schaft (+ = naeher am Blatt)    wi  Richtung des Wimpels (dazu kommt der Schwung)
Schildtraegerin: ramme  Zeitraum des Druckrings beim Schildstoss (statt der Klingenspur)
Axtkaempfer:   gr  Griffstelle rechts, gl  links (gleitet), zw  0 linke Faust frei .. 1 am Schaft    la li  freie linke Faust: Griffachse, Innenseite
Bogenschuetze: ba bo  Bogenachse, Kruemmung (Tragen)   tau  Griff-Lage   ca  Kippung um den Pfeil   el  Zielhoehe
  zielen  Bogen im Anschlag    seil  0..1 Zughand an der Sehne    zug  Auszug    pf  Pfeil auf der Sehne
Armbrustschuetze: sw n  Schaftrichtung und Oberseite im KOERPERRAUM (Drehen und Beugen verreissen sie nicht), siehe _ziel()
  gl lp zw  linke Faust: Stelle am Schaft, 0 stuetzt von unten .. 1 greift die Sehne, 0 frei .. 1 an der Armbrust    la li  freie linke Faust
  sp  Sehne 1 in der Nuss .. 0 entspannt    zieht  Sehne folgt der linken Faust    pf  Bolzen liegt auf    hb  Bolzen in der linken Faust
Heilerin: R L sw n fl li im KOERPERRAUM (der Stab bleibt am Boden stehen, auch wenn sie atmet)    gr  Griffstelle am Stab (+ = naeher am Ring)
  fl li  Flaschenachse (Korken), Handruecken links    licht  (Quelle stab/flasche, Beginn, Hoehepunkt, Ende, Radius) je Heilzauber, `schuss` = Abflug
Magier: wie die Heilerin, aber fl Buchflaeche (Seiten zeigen dorthin), li Finger und Buchruecken    bh  Buch hoeher ueber der Hand    bd  Buch dreht sich (Grad)
  ba  Bart rueckt vor die Brust (0..0.4)    licht "boden" = Ringe am Stabfuss beim Aufstossen, `stern` = Zauberstern fliegt ab
Erzengel: wie der Ritter (Brust-Koordinaten), dazu fl li Handflaeche und Finger der offenen linken Hand im KOERPERRAUM    fo fu  grosses und
  kleines Fluegelpaar (Winkel nach hinten, Heben, Faecher 1 offen .. 0 zu)    fg sg  Feuer in der Hand und an der Klinge (0 erloschen)
  fz  Fahrtwind im Feuer    ab  Startpunkte der Flammensichel je `schuss` (`flamme`)    segen  Zeitpunkte, zu denen Heil-Licht aus der Hand fliegt
Lanzenreiterin: sw im RAUM (Drehen, Beugen und Steigen verreissen den Stoss nicht), dazu das Pferd (ph pn ps pr bVR.. hg kg oR oL wm ws wd),
  siehe reiter_geruest.py. h v s d gelten fuer die Reiterin im Sattel, kipp legt beide auf die linke Seite
Katapult: drei Spuren m a b am Ende dieser Datei, Werte siehe katapult_geruest.py
Nicht genannte Werte gelten weiter wie im Schluesselbild davor.
"""
import math

_ALLG = dict(d=0.0, v=0.0, s=0.0, k=(0, 0, 0), h=(0, 0, 0), fR=(0, 0, 0), fL=(0, 0, 0), tR=0.0, tL=0.0,
             o=(0, 0), j=0.0, y=0.0, q=1.0, kipp=0.0, wind=(0, -0.03, 0), mund=False, blick=0.8)

GRUND = {
    "knight": dict(_ALLG, R=(0.94, 0.16, 1.03), L=(-0.90, 0.14, 0.96), pR=(0.2, -1.0, -0.3), pL=(-0.5, -1.0, -0.4),
                   sw=(0.32, -0.02, 0.95), n=(-1, 0, 0), pc=(0, 0, 1), sh=(-0.32, 0.95, 0.0)),
    "militia": dict(_ALLG, R=(0.80, 0.34, 1.30), L=(-0.62, 0.46, 1.14), pR=(0.8, -1.0, 0.0), pL=(-0.6, -0.3, -1.0),
                    sw=(0.20, 0.10, 0.97), n=(-1, 0, 0), pc=(0.27, 0.675, 0.82), sh=(-0.35, 0.93, 0.0)),
    "archer": dict(_ALLG, R=(0.79, 0.02, 0.77), L=(-0.90, 0.10, 0.92), pR=(0.6, -0.8, 0.0), pL=(-0.5, -1.0, 0.0),
                   ba=(-0.28, 0.0, 1.0), bo=(-0.3, 1.0, 0.0), tau=0.40, auf=False, folgt=False, fo=(0, -1, 0),
                   zielen=False, ca=25.0, el=8.0, seil=0.0, zug=0.95, pf=False, mk=-0.010),
    "spearman": dict(_ALLG, R=(0.95, 0.16, 1.04), L=(-0.90, 0.14, 0.98), pR=(0.2, -1.0, -0.3), pL=(-0.5, -1.0, -0.4),
                     sw=(0.20, -0.02, 0.98), n=(-1, 0, 0), pc=(0, 0, 1), sh=(-0.32, 0.95, 0.0), gr=0.30, wi=(1.0, 0.0, 0.0)),
    "axeman": dict(_ALLG, R=(0.93, 0.18, 1.07), L=(-0.70, 0.20, 0.96), pR=(0.2, -1.0, -0.3), pL=(-1.0, -0.45, 0.1),
                   sw=(0.20, 0.02, 0.98), n=(-1, 0, 0), pc=(0, 0, 1), gr=0.36, gl=-0.27, zw=0.0, la=(0.25, 0.75, -0.6), li=(0.9, -0.3, 0.0)),
    "shieldbearer": dict(_ALLG, R=(0.95, 0.16, 1.03), L=(-0.72, 0.32, 0.80), pR=(0.2, -1.0, -0.3), pL=(-0.8, -0.8, -0.4),
                         sw=(0.32, -0.02, 0.95), n=(-1, 0, 0), pc=(0, 0, 1), sh=(-0.20, 0.98, 0.0), gr=0.0),
    "crossbowman": dict(_ALLG, R=(0.94, 0.06, 0.88), L=(-0.79, 0.10, 0.80), pR=(0.3, -1.0, 0.0), pL=(-0.5, -1.0, 0.0),
                        sw=(0.42, 0.03, 0.91), n=(1.0, 0.0, 0.0), pc=(0.0, 0.866, -0.5), la=(0.0, 0.0, -1.0), li=(0.707, -0.707, 0.0),
                        gl=0.50, lp=0.0, zw=0.0, sp=1.0, zieht=False, pf=True, hb=False),
    "healer": dict(_ALLG, R=(0.97, 0.18, 0.88), L=(-0.88, 0.33, 0.90), pR=(0.3, -1.0, -0.2), pL=(-0.6, -0.9, -0.2),
                   sw=(0.29, -0.14, 0.95), n=(1, 0, 0), pc=(0, 0.5, -0.866), gr=0.10, fl=(0.08, -0.06, 0.99), li=(-0.90, 0.43, 0.0)),
    "mage": dict(_ALLG, R=(0.92, 0.17, 0.90), L=(-0.80, 0.40, 0.95), pR=(0.3, -1.0, -0.2), pL=(-0.6, -0.9, -0.3),
                 sw=(0.20, -0.02, 0.98), n=(-0.38, 0.92, 0.0), pc=(0, -0.789, -0.607), gr=0.10, fl=(-0.20, 0.30, 0.93), li=(-0.80, 0.60, 0.0), bh=0.0, bd=0.0, ba=0.0),
    "archangel": dict(_ALLG, R=(0.93, 0.27, 0.95), L=(-0.80, 0.39, 0.95), pR=(0.3, -1.0, -0.2), pL=(-0.6, -0.9, -0.3),
                      sw=(0.30, 0.12, 0.95), n=(-0.38, 0.92, 0.0), pc=(0, -0.789, -0.607), fl=(-0.20, 0.30, 0.93), li=(-0.80, 0.60, 0.0),
                      fo=(18.0, 0.0, 1.0), fu=(24.0, 0.0, 1.0), fg=1.0, sg=1.0, fz=(0, 0, 0)),
    "lancer": dict(_ALLG, R=(0.93, 0.15, 0.91), L=(-0.40, 0.56, 0.99), pR=(0.4, -1.0, 0.0), pL=(-1.0, -0.5, -0.4),
                   sw=(0.20, -0.11, 0.97), n=(-1.0, 0.0, 0.0), pc=(0.0, -0.866, 0.5), gr=0.0, wi=(0.52, -0.85, 0.0),
                   ph=(0, 0, 0), pn=0.0, ps=0.0, pr=0.0, hg=(0, 0), kg=(0, 0), oR=0.0, oL=0.0, bkV=0.0, bkH=0.0,
                   bVR=(0, 0, 0), bVL=(0, 0, 0), bHR=(0, 0, 0), bHL=(0, 0, 0), wm=(0, 0, 0), ws=(0, 0, 0), wd=(0, 0, 0)),
}


# Nur wo die App von den Grundwerten abweicht: ppu App-Pixel je Figur-Einheit; in Figur-Einheiten: oben Scheitel im Bild
# (die aufrechte Waffe zaehlt nicht), schatten halbe Breite des Bodenschattens, stich Reichweite des Treffers,
# abstand so weit weicht sie beim Schlagen zurueck, damit das Pferd nicht im Gebaeude steckt,
# platz Platzbedarf neben anderen Figuren (Fusssoldat = 1)
ANZEIGE = {"lancer": dict(ppu=84, oben=3.10, schatten=0.62, stich=1.9, abstand=0.6, platz=1.6)}


def gang(p, weit=0.36, hoch=0.17):
    """Fuss im Laufzyklus: p 0 = Ferse setzt vorn auf, bis 0.5 Stand, danach Schwung."""
    p %= 1.0
    if p < 0.5:
        q = p / 0.5
        y, z = weit * (1 - 2 * q), 0.0
        t = -16.0 * max(0.0, 1 - q / 0.22) + 30.0 * max(0.0, (q - 0.62) / 0.38) ** 1.5
    else:
        q = (p - 0.5) / 0.5
        g = q * q * (3 - 2 * q)
        y, z = weit * (-1 + 2 * g), hoch * math.sin(math.pi * q) ** 0.9
        t = 30.0 * (1 - q / 0.45) if q < 0.45 else -16.0 * ((q - 0.45) / 0.55)
    return (0.0, y, z), t


def _ritter_lauf(t):
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w)
    fR, tR = gang(t); fL, tL = gang(t + 0.5)
    auf = -math.cos(2 * w + 0.5)
    return dict(R=(0.86, 0.24 - 0.13 * c, 1.08 + 0.03 * abs(s)), L=(-0.88, 0.24 + 0.10 * c, 1.03 + 0.02 * abs(s)),
                pR=(0.2, -1.0, -0.3), pL=(-0.6, -0.8, -0.6),
                sw=(0.96, -0.10 * c, 0.22 + 0.05 * s), n=(0, -1, 0.3), pc=(0, 1, 0), sh=(-0.30, 0.95, 0.05),
                d=-15 * c, v=9 + 2.5 * auf, s=-4.0 * s, k=(0, 2.0 * auf, 2.5 * s),
                h=(0.035 * s, 0.02, -0.070 + 0.048 * auf), fR=fR, fL=fL, tR=tR, tL=tL,
                q=1.0 + 0.022 * auf, wind=(0.03, -0.17, 0.05))


def _ritter_ruhe(t):
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.94, 0.16, 1.03 + 0.016 * s), L=(-0.90, 0.14, 0.96 + 0.014 * s), sw=(0.32 + 0.02 * c, -0.02, 0.95),
                d=2.5 * c, v=1.2 + 1.4 * s, s=1.4 * c, k=(3.0 * c, 1.0 * s, 0), h=(0.014 * c, 0.0, -0.022 + 0.012 * s),
                fR=(0.05, -0.05, 0), fL=(-0.05, 0.07, 0), wind=(0.03 * c, -0.05, 0.0))


def _miliz_lauf(t):
    """Leichter, federnder Laufschritt (schneller und hoeher als beim Ritter)."""
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w)
    fR, tR = gang(t, 0.38, 0.20); fL, tL = gang(t + 0.5, 0.38, 0.20)
    auf = -math.cos(2 * w + 0.5)
    return dict(R=(0.82, 0.18 - 0.16 * c, 1.04 + 0.05 * abs(s)), L=(-0.50, 0.44 + 0.10 * c, 1.12 + 0.03 * auf),
                pR=(0.3, -1.0, 0.0), pL=(-0.5, -0.4, -1.0), sw=(0.98, -0.12 * c, 0.24 + 0.08 * s), n=(0, -1, 0.1), pc=(0, 0, -1),
                sh=(-0.24, 0.97, 0.05), d=-17 * c, v=12 + 3 * auf, s=-4.5 * s, k=(0, 3.0 * auf, 3.0 * s),
                h=(0.035 * s, 0.03, -0.065 + 0.055 * auf), fR=fR, fL=fL, tR=tR, tL=tL, q=1.0 + 0.03 * auf)


def _miliz_ruhe(t):
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.64, 0.48, 1.28 + 0.018 * s), L=(-0.74, 0.16, 0.80 + 0.016 * s), pR=(0.35, -0.25, -1.0), pL=(-0.6, -0.6, -1.0),
                sw=(0.0, -0.81, 0.58), n=(0, 0.58, 0.81), pc=(0, -1, 0), sh=(-0.25, 0.97, 0.0),
                d=3 * c, v=1.0 + 1.6 * s, s=1.8 * c, k=(4 * c, 1.5 * s, 0), h=(0.018 * c, 0, -0.024 + 0.014 * s),
                fR=(0.05, -0.04, 0), fL=(-0.05, 0.06, 0))


def _speer_lauf(t):
    """Sturmlauf: Speer schraeg vor dem Koerper, das Blatt wippt aussen mit, Schild vorn."""
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w)
    fR, tR = gang(t, 0.37, 0.19); fL, tL = gang(t + 0.5, 0.37, 0.19)
    auf = -math.cos(2 * w + 0.5)
    return dict(R=(0.86, 0.43 - 0.05 * c, 1.08 + 0.03 * abs(s)), L=(-0.92, 0.29 + 0.07 * c, 1.11 + 0.02 * abs(s)), pL=(-0.6, -0.8, -0.6),
                sw=(0.42, -0.10 - 0.06 * c, 0.90 + 0.05 * auf), n=(0, 1, 0), pc=(0, -1, 0), sh=(-0.30, 0.95, 0.03), gr=0.05, wi=(0.8, -0.3, -0.5),
                d=-14 * c, v=10 + 3 * auf, s=-4.0 * s, k=(0, 2.5 * auf, 2.5 * s), h=(0.034 * s, 0.03, -0.068 + 0.052 * auf),
                fR=fR, fL=fL, tR=tR, tL=tL, q=1.0 + 0.026 * auf, wind=(0.02, -0.30, 0.26))


def _speer_ruhe(t):
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.95, 0.16, 1.05 + 0.012 * s), L=(-0.90, 0.14, 0.98 + 0.015 * s), sw=(0.20 + 0.012 * c, -0.02, 0.98),
                d=2.5 * c, v=1.0 + 1.4 * s, s=1.4 * c, k=(4.0 * c, 1.3 * s, 0), h=(0.015 * c, 0.0, -0.022 + 0.012 * s),
                fR=(0.05, -0.05, 0), fL=(-0.05, 0.07, 0), wind=(0.05 * c, -0.05, 0.02 * s))


# --- Lanzenreiterin -----------------------------------------------------------
def _buckel(t, a, b):
    """0 ausserhalb von a..b, dazwischen ein weicher Hoecker bis 1."""
    return math.sin(math.pi * (t - a) / (b - a)) ** 2 if a < t < b else 0.0


def _reit_ruhe(t):
    """Wartet ungeduldig: das Pferd schnaubt, spielt mit den Ohren, schlaegt mit dem Schweif und scharrt; sie sieht sich um."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    nick, sch = _buckel(t, 0.10, 0.48), _buckel(t, 0.50, 0.92)
    return dict(ph=(0.010 * c, 0.0, 0.004 + 0.012 * s), pn=0.6 * s, pr=0.8 * c, hg=(3.0 + 9.0 * nick - 3.0 * sch, 3.0 * c), kg=(-2.0 - 12.0 * nick + 3.0 * sch, 7.0 * s),
                oR=26.0 * _buckel(t, 0.30, 0.62), oL=26.0 * _buckel(t, 0.62, 0.90), ws=(0.24 * s, -0.02, 0.05 + 0.05 * abs(s)),
                bVL=(0.05 * sch - 0.10 * _buckel(t, 0.68, 0.98), 0.17 * sch, 38.0 * sch),
                R=(0.93, 0.15, 0.91 + 0.014 * s), sw=(0.20 + 0.015 * c, -0.11 + 0.020 * s, 0.97), L=(-0.40, 0.56 + 0.03 * nick, 0.99 - 0.02 * nick),
                d=2.0 * c, v=1.0 + 1.4 * s, s=-1.2 * c, k=(8.0 * c, 1.5 * s, 0), h=(0.0, 0.0, 0.006 + 0.006 * s), wind=(0.03 * c, -0.03, 0.0))


def _huf(p, vor=0.36, rueck=-0.42, hoch=0.30, stand=0.30):
    """Ein Galoppsprung je Huf: p 0 = setzt vorn auf, bis `stand` schiebt er nach hinten durch, danach faltet er sich nach vorn."""
    p %= 1.0
    if p < stand:
        q = p / stand
        return (vor + (rueck - vor) * q, 0.0, 28.0 * max(0.0, (q - 0.60) / 0.40) ** 1.5)
    q = (p - stand) / (1 - stand); g = q * q * (3 - 2 * q)
    z = hoch * math.sin(math.pi * q ** 0.85) ** 0.9
    a = 28.0 + 50.0 * math.sin(math.pi * min(1.0, q / 0.55) / 2) if q < 0.55 else 78.0 * (1 - (q - 0.55) / 0.45) ** 1.2
    return (rueck + (vor - rueck) * g, z, a)


def _reit_lauf(t):
    """Galopp: Hinterhand, Vorhand, Schwebephase. Sie steht im Buegel und faengt jeden Sprung mit Huefte und Knien ab."""
    w = 2 * math.pi * t; nick = math.cos(w - 0.55); auf = math.cos(w - 5.55)      # nick: + Vorderhand hoch, auf: hoechster Punkt in der Schwebe
    return dict(bHL=_huf(t, 0.40, -0.40, 0.24), bHR=_huf(t - 0.11, 0.40, -0.40, 0.24), bVL=_huf(t - 0.42, 0.40, -0.38, 0.28), bVR=_huf(t - 0.53, 0.40, -0.38, 0.28),
                ph=(0, 0.02, 0.010 + 0.075 * auf), pn=6.5 * nick, hg=(9.0 - 9.0 * nick, 0), kg=(5.0 + 7.0 * nick, 0), oR=22.0, oL=26.0,
                ws=(0.05 * math.sin(w), -0.34, 0.42 + 0.06 * auf), wm=(0, -0.11, 0.09), wd=(0, -0.08, 0.12 + 0.03 * auf),
                R=(0.78, 0.14 + 0.03 * nick, 1.00 - 0.03 * auf), sw=(0.13, 0.98, -0.01 + 0.05 * nick), pR=(0.7, -1.0, 0.1), wi=(0.12, -1.0, -0.80 + 0.25 * math.sin(2 * w)),
                L=(-0.42, 0.53 - 0.04 * nick, 1.10 - 0.02 * auf), d=-3.0, v=16.0 + 5.5 * nick, s=0.0, k=(0, 5.0 + 2.5 * nick, 0),
                h=(0, 0.03, 0.055 - 0.045 * auf), wind=(0.0, -0.17, 0.13), q=1.0 + 0.012 * auf)


# Lanze unter dem Arm eingelegt: `bereit` zurueckgenommen, `stoss` ganz durchgestreckt
_BEREIT = dict(R=(0.74, 0.06, 1.00), sw=(0.05, 0.99, 0.04), pR=(0.7, -1.0, 0.1))
_STOSS = dict(R=(0.78, 0.53, 1.26), sw=(-0.03, 1.0, -0.05), pR=(0.8, -0.6, -0.4))


# --- Bogenschuetze ------------------------------------------------------------
VOLL = 0.95                       # voller Auszug der abgenommenen Zielpose


def _axt_ruhe(t):
    """Auf die Axt gestuetzt: tiefer Atem, Gewicht wandert, der Blick streift umher."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.93, 0.18, 1.08 + 0.012 * s), sw=(0.20, 0.02, 0.98), L=(-0.70 - 0.012 * s, 0.20, 0.96 + 0.018 * s),
                d=2.5 * c, v=1.5 - 2.0 * s, s=1.6 * c, k=(6 * c, 2.0 * s, 0), h=(0.018 * c, 0, -0.024 + 0.014 * s),
                fR=(0.05, -0.02, 0), fL=(-0.05, 0.06, 0), q=1.0 + 0.008 * s, wind=(0.05 * c, -0.05, 0.02 + 0.02 * s))


def _axt_lauf(t):
    """Sturmlauf: weit vorgebeugt, die Axt wippt neben dem Kopf, die linke Faust pumpt."""
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w)
    fR, tR = gang(t, 0.40, 0.21); fL, tL = gang(t + 0.5, 0.40, 0.21)
    auf = -math.cos(2 * w + 0.5)
    return dict(R=(0.96, 0.13 - 0.08 * c, 1.13 + 0.03 * auf), sw=(0.40 + 0.05 * s, -0.10 + 0.08 * c, 0.90), gr=0.12,
                L=(-0.78, 0.31 + 0.23 * c, 1.02 + 0.16 * max(0.0, c) + 0.02 * abs(s)), pL=(-0.55, -1.0, -0.35), la=(0.2, -0.3 - 0.4 * c, -1.0), li=(1.0, 0.2, 0.0),
                d=-13 * c, v=14 + 3.0 * auf, s=-5.0 * s, k=(0, 3.0 * auf, 2.5 * s),
                h=(0.040 * s, 0.03, -0.070 + 0.056 * auf), fR=fR, fL=fL, tR=tR, tL=tL, q=1.0 + 0.026 * auf, wind=(0.02, -0.20, 0.16))


def _schild_ruhe(t):
    """Wache hinter dem abgestellten Schild: ruhiger, tiefer Atem, der Kolben wippt, sie sucht das Feld ab."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.95, 0.16, 1.04 + 0.020 * s), sw=(0.30 + 0.035 * c, -0.02 + 0.02 * s, 0.95), L=(-0.72, 0.32, 0.812 - 0.006 * s),
                d=2.0 * c, v=1.5 + 1.8 * s, s=1.2 * c, k=(7.0 * c, 1.5 * s, 0), h=(0.014 * c, 0, -0.022 + 0.012 * s),
                fR=(0.05, -0.05, 0), fL=(-0.05, 0.04, 0), q=1.0 + 0.007 * s, wind=(0.03 * c, -0.04, 0.01 * s))


def _schild_lauf(t):
    """Schwerer Vormarsch hinter dem Schild: kurze kraeftige Schritte, jeder Tritt federt durch den ganzen Koerper."""
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w)
    fR, tR = gang(t, 0.33, 0.18); fL, tL = gang(t + 0.5, 0.33, 0.18)
    auf = -math.cos(2 * w + 0.5)
    return dict(R=(0.95, 0.20 - 0.12 * c, 1.10 + 0.04 * auf), sw=(0.18 + 0.05 * s, -0.06 + 0.12 * c, 0.98),
                L=(-0.69, 0.56 + 0.02 * c, 1.05 + 0.025 * auf), pL=(-0.8, -0.7, -0.6), sh=(-0.10, 0.99, 0.03),
                d=-9 * c, v=11 + 3.0 * auf, s=-5.5 * s, k=(0, 2.5 * auf, 3.5 * s),
                h=(0.045 * s, 0.02, -0.075 + 0.056 * auf), fR=fR, fL=fL, tR=tR, tL=tL, q=1.0 + 0.030 * auf, wind=(0.02, -0.18, 0.18))


def _am_stab(x, y, butt, gr):
    """Faust am Stab, der mit dem Fuss bei `butt` (x, y, z) steht: Hoehe und Richtung ergeben sich aus der Stablaenge."""
    L_ = 0.80 + gr; dx, dy = x - butt[0], y - butt[1]; dz = math.sqrt(L_ * L_ - dx * dx - dy * dy)
    return dict(R=(x, y, butt[2] + dz), sw=(dx / L_, dy / L_, dz / L_), gr=gr)


def _heil_ruhe(t):
    """Steht am aufgestellten Stab, atmet ruhig und schaut sich nach Verletzten um; der Trank pendelt."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(_am_stab(0.965 + 0.006 * c, 0.17, (0.700, 0.300, 0.020), 0.10), L=(-0.87, 0.36 + 0.012 * c, 0.91 + 0.018 * s), fl=(0.08 + 0.04 * c, -0.06 + 0.05 * s, 0.99),
                d=2.0 * c, v=0.5 + 1.7 * s, s=1.4 * c, k=(8.0 * c, 1.5 * s, 1.5 * c), h=(0.016 * c, 0, -0.020 + 0.012 * s),
                fR=(0.02, -0.04, 0), fL=(-0.02, 0.05, 0), q=1.0 + 0.007 * s, wind=(0.03 * c, -0.03, 0.01 * s))


def _heil_lauf(t):
    """Eilt der Truppe nach: der Stab setzt mit dem linken Fuss auf und wandert mit dem Boden nach hinten, Trank und Zopf schwingen."""
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w); auf = -math.cos(2 * w + 0.5)
    fR, tR = gang(t, 0.27, 0.14); fL, tL = gang(t + 0.5, 0.27, 0.14); (_, y, z), _t = gang(t + 0.46, 0.27, 0.15)
    return dict(_am_stab(0.955, 0.22 + 0.42 * y, (0.720, 0.32 + y, 0.020 + z), 0.12 + 0.02 * c), L=(-0.86, 0.36 + 0.10 * c, 0.95 + 0.03 * auf), pL=(-0.6, -0.8, -0.3),
                fl=(0.10, -0.10 - 0.16 * s, 0.98), d=-8 * c, v=7 + 2.2 * auf, s=-3.5 * s, k=(0, 2.0 * auf, 2.5 * s),
                h=(0.035 * s, 0.02, -0.050 + 0.040 * auf), fR=fR, fL=fL, tR=tR, tL=tL, q=1.0 + 0.025 * auf, wind=(0.0, -0.15, 0.10))


def _engel_ruhe(t):
    """Steht wachsam, die Fluegel atmen, das Feuer lodert."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.93, 0.27, 0.95 + 0.014 * s), sw=(0.30 + 0.015 * c, 0.12, 0.95), L=(-0.80, 0.39 + 0.010 * c, 0.95 + 0.022 * s), fg=1.0 + 0.08 * math.sin(w - 0.8),
                d=2.0 * c, v=0.8 + 1.6 * s, s=1.2 * c, k=(3.5 * c, 1.0 * s, 0), h=(0.012 * c, 0.0, -0.020 + 0.012 * s), fR=(0.05, -0.05, 0), fL=(-0.05, 0.07, 0), q=1.0 + 0.006 * s,
                fo=(19.0 + 4.0 * c, 1.0 - 6.0 * math.sin(w - 0.6), 1.0), fu=(25.0 + 4.0 * c, -5.0 * math.sin(w - 1.1), 1.0), wind=(0.02 * c, -0.03, 0.0))


def _engel_flug(t):
    """Gleitet mit kraeftigen Fluegelschlaegen dicht ueber dem Boden, das Schwert voran; ein Schlag je Durchlauf."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w); hoch = math.sin(w - 0.5)
    return dict(R=(0.95, 0.26, 1.03 + 0.02 * hoch), sw=(0.46, -0.10 + 0.04 * s, 0.88), L=(-0.90, 0.46, 1.00 + 0.03 * math.sin(w - 0.9)), fl=(-0.16, 0.16, 0.97), fg=1.0 + 0.10 * s,
                j=0.27 + 0.08 * hoch, d=-6.0 + 2.0 * c, v=10.0 - 3.0 * hoch, s=1.5 * c, k=(0, -4.0 + 2.0 * hoch, 0), h=(0, 0.02, 0),
                fR=(0.02, -0.27 - 0.03 * c, 0.03), fL=(-0.02, -0.05 + 0.03 * c, -0.03), tR=56.0 + 5.0 * s, tL=44.0 - 5.0 * s, q=1.0 + 0.022 * hoch,
                fo=(30.0 + 8.0 * s + 6.0 * c, -32.0 + 24.0 * c, 0.94 + 0.06 * c), fu=(30.0 + 9.0 * math.sin(w - 0.5), -8.0 + 18.0 * math.cos(w - 0.5), 1.0), fz=(0, -0.24, 0), wind=(0, -0.24, 0.07))


def _engel_jubel(t):
    """Schwebt mit ausgebreiteten Fluegeln und reckt das Flammenschwert in den Himmel; ein grosser Fluegelschlag je Durchlauf."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w); auf = 0.5 - 0.5 * math.cos(w - 0.4); hoch = math.sin(w - 0.9)
    return dict(R=(0.96 - 0.05 * auf, 0.14 - 0.05 * auf, 1.60 + 0.22 * auf), sw=(0.33 - 0.03 * auf, 0.02, 0.94), L=(-1.00, 0.34, 1.36 + 0.18 * auf), fl=(-0.16, 0.12, 0.98),
                pR=(0.6, -0.4, -0.8), pL=(-0.8, -0.4, -0.7), fg=1.0 + 0.45 * auf, sg=1.0 + 0.12 * auf, mund=True,
                j=0.34 + 0.10 * hoch, d=4.0 * s, v=-4.0 - 5.0 * auf, s=-2.0 * s, k=(0, 5.0 + 3.0 * auf, 0), fR=(0.03, -0.17, 0.0), fL=(-0.03, 0.0, -0.03), tR=50.0, tL=40.0, q=1.0 + 0.025 * auf,
                fo=(14.0 + 9.0 * s, -20.0 + 27.0 * c, 1.0), fu=(20.0 + 7.0 * math.sin(w - 0.5), -8.0 + 17.0 * math.cos(w - 0.5), 1.0), wind=(0, -0.05, -0.02 * s))


def _mag_ruhe(t):
    """Steht wuerdevoll am Stab, atmet; das Buch schwebt auf und ab und dreht sich ein wenig, er liest kurz mit."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(_am_stab(0.930 + 0.005 * c, 0.17, (0.760, 0.200, 0.010), 0.10), L=(-0.80, 0.41 + 0.010 * c, 0.955 + 0.014 * s), fl=(-0.20 + 0.05 * c, 0.30 + 0.05 * s, 0.93),
                bh=0.055 * math.sin(w - 0.9), bd=9.0 * math.sin(w - 0.5), d=2.0 * c, v=0.5 + 1.5 * s, s=1.0 * c, k=(5.0 + 5.0 * c, -1.5 * s, 1.0 * c), h=(0.012 * c, 0, -0.018 + 0.010 * s),
                fR=(0.03, -0.05, 0), fL=(-0.03, 0.06, 0), q=1.0 + 0.006 * s, wind=(0.03 * c, -0.03, 0.01 * s))


def _mag_lauf(t):
    """Schreitet kraeftig aus: der Stab setzt mit dem linken Fuss auf, das Buch schwebt nach, Bart, Hutspitze und Gewand schwingen."""
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w); auf = -math.cos(2 * w + 0.5)
    fR, tR = gang(t, 0.28, 0.13); fL, tL = gang(t + 0.5, 0.28, 0.13); (_, y, z), _t = gang(t + 0.46, 0.28, 0.15)
    return dict(_am_stab(0.940, 0.22 + 0.42 * y, (0.780, 0.32 + y, 0.015 + z), 0.12 + 0.02 * c), L=(-0.80, 0.42 + 0.06 * c, 0.97 + 0.02 * auf), pL=(-0.6, -0.8, -0.3),
                fl=(-0.18, 0.26 - 0.08 * s, 0.94), bh=0.050 * math.sin(2 * w - 0.7), bd=8.0 * math.sin(w - 0.6), d=-8 * c, v=6 + 2.0 * auf, s=-3.0 * s, k=(0, 1.0 + 2.0 * auf, 2.0 * s),
                h=(0.035 * s, 0.02, -0.050 + 0.038 * auf), fR=fR, fL=fL, tR=tR, tL=tL, q=1.0 + 0.022 * auf, wind=(0.0, -0.15, 0.09), ba=0.06)


def setze_bogen(g, st, cp):
    """Bogen, Sehne, Pfeil und Fausthaltung wie im Posen-Block von archer_figur.py, aber stufenlos."""
    from mathutils import Vector, Matrix
    g["MOUTH_CURVE"], g["ROT_FOLLOW"], g["NOCK"] = st["mk"], {}, None
    g["DRAW_FULL"], g["DRAW"] = VOLL, st["zug"]
    grip = g["FIST_C"]["L"]
    if st["zielen"]:
        e = math.radians(st["el"])
        aim = Vector((-math.cos(e), 0.0, math.sin(e)))
        hoch = (Vector((0, 0, 1)) - aim * aim.z)
        ax = (Matrix.Rotation(math.radians(st["ca"]), 3, aim) @ hoch).normalized()
        lat = aim.cross(ax).normalized()
        if lat.y < 0:
            lat = -lat
        q = grip + ax * 0.215 + lat * 0.062
        nock = q - aim * st["zug"] - lat * 0.062
        hand = nock - aim * 0.04 - ax * 0.03
        g["AIM"], g["BOW_AX"], g["E_OUT"], g["TAU0"], g["ARROW_Q"] = aim, ax, aim.copy(), 0.45, q
        w = st["seil"]
        g["D_EFF"] = 0.26 + (0.08 * st["zug"] / VOLL if w > 0.98 else 0.0)
        R = g["FIST_C"]["R"] * (1 - w) + hand * w
        v = R - g["SH"]["R"]; m = g["LU"] + g["LF"] - 0.004
        if v.length > m:
            if w > 0.98:
                print(f"HINWEIS Zughand {v.length:.3f} > {m:.3f}")
            R = g["SH"]["R"] + v * (m / v.length)
        g["FIST_C"]["R"] = R
        if w > 0.98:
            g["NOCK"] = nock
        g["ROT"] = {"L": cp.orient_matrix(-ax, Vector((0.707, -0.707, 0.0))),
                    "R": cp.orient_matrix(-ax, Vector((0.0, -1.0, 0.0)), mirror=True)}
        g["ROT_FOLLOW"] = {"R": Vector(st["fo"])}
        return
    ax = Vector(st["ba"]).normalized(); o = Vector(st["bo"])
    g["BOW_AX"], g["E_OUT"] = ax, (o - ax * o.dot(ax)).normalized()
    g["D_EFF"], g["TAU0"] = 0.26, st["tau"]
    g["ROT"] = {"L": cp.orient_matrix(ax if st["auf"] else -ax, Vector((0.707, -0.707, 0.0))), "R": g["ROT"]["R"]}
    if st["folgt"]:
        g["ROT_FOLLOW"] = {"R": Vector(st["fo"])}


def _bogen_lauf(t):
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w)
    fR, tR = gang(t, 0.38, 0.19); fL, tL = gang(t + 0.5, 0.38, 0.19)
    auf = -math.cos(2 * w + 0.5)
    return dict(R=(0.80, 0.17 - 0.17 * c, 0.82 + 0.05 * abs(c)), L=(-0.90, 0.13 + 0.09 * c, 0.93 + 0.03 * auf),
                ba=(-0.28, 0.05 * c, 1.0), d=-16 * c, v=11 + 3 * auf, s=-4.0 * s, k=(0, 2.5 * auf, 2.5 * s),
                h=(0.032 * s, 0.03, -0.060 + 0.052 * auf), fR=fR, fL=fL, tR=tR, tL=tL, q=1.0 + 0.026 * auf)


def _bogen_ruhe(t):
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.79, 0.02 + 0.015 * c, 0.77 + 0.016 * s), L=(-0.90, 0.10, 0.92 + 0.016 * s), ba=(-0.28 + 0.03 * c, 0, 1), mk=0.012,
                d=3 * c, v=0.8 + 1.5 * s, s=1.8 * c, k=(5 * c, 1.5 * s, 0), h=(0.018 * c, 0, -0.022 + 0.013 * s),
                fR=(0.05, -0.04, 0), fL=(-0.05, 0.06, 0))


def _arm_ruhe(t):
    """Wachsam: ruhiger Atem, das Gewicht wandert, er sucht mit den Augen das Feld ab; die Armbrust wippt mit."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.94, 0.06, 0.885 + 0.018 * s), L=(-0.79, 0.10 + 0.012 * c, 0.805 + 0.016 * s), sw=(0.42 + 0.03 * c, 0.03 + 0.03 * s, 0.91),
                d=3.0 * c, v=1.0 + 1.6 * s, s=1.6 * c, k=(8.0 * c, 1.5 * s, 0), h=(0.018 * c, 0, -0.022 + 0.013 * s),
                fR=(0.05, -0.05, 0), fL=(-0.05, 0.06, 0), q=1.0 + 0.007 * s, wind=(0.025 * c, -0.02, 0))


def _arm_lauf(t):
    """Geduckter Laufschritt: Armbrust waagerecht an der Seite, der linke Arm pumpt, der Mantel weht nach hinten."""
    w = 2 * math.pi * t; c, s = math.cos(w), math.sin(w)
    fR, tR = gang(t, 0.37, 0.19); fL, tL = gang(t + 0.5, 0.37, 0.19)
    auf = -math.cos(2 * w + 0.5)
    return dict(R=(0.90, 0.15 - 0.09 * c, 0.95 + 0.03 * auf), pR=(0.5, -1.0, 0.2), sw=(0.12, 0.93, 0.33 + 0.05 * auf), n=(0.10, -0.1, 1.0), pc=(0.0, 1.0, 0.2),
                L=(-0.74, 0.20 + 0.24 * c, 1.00 + 0.07 * abs(c)), pL=(-0.5, -1.0, -0.2), la=(0.0, -0.45 - 0.2 * c, -0.9), li=(0.9, -0.35, 0.0),
                d=-12 * c, v=12 + 3 * auf, s=-4.0 * s, k=(0, 3.0 * auf, 2.5 * s), h=(0.032 * s, 0.03, -0.075 + 0.052 * auf),
                fR=fR, fL=fL, tR=tR, tL=tL, q=1.0 + 0.026 * auf, wind=(0.0, -0.12, 0.05))


def _ziel(az, el, roll=0.0):
    """Schaftrichtung und Oberseite: az Grad links von vorn, el Grad ueber waagerecht, roll dreht die Oberseite nach vorn."""
    a, e, r = math.radians(az), math.radians(el), math.radians(roll)
    return dict(sw=(-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)),
                n=(math.cos(a) * math.sin(r) + math.sin(a) * math.sin(e) * math.cos(r), math.sin(a) * math.sin(r) - math.cos(a) * math.sin(e) * math.cos(r), math.cos(e) * math.cos(r)))


# Linke Hand an der Armbrust (von phasenweiser Suche: Arme, Bogen und Mantel beruehren sich dabei nicht)
_ANLEGEN = dict(zw=1.0, lp=0.0, gl=0.54, L=(-0.30, 0.66, 1.30), pL=(-1.0, 0.0, 0.17))
_GREIFEN = dict(zw=1.0, lp=1.0, gl=0.62, L=(-0.20, 0.66, 1.34), pL=(-0.47, 0.89, 0.9))
_GEZOGEN = dict(zw=1.0, lp=1.0, gl=0.28, pL=(-0.98, 0.18, 1.17))


CLIPS = {
    "lancer": {
        "idle": dict(basis="idle", n=12, fps=7, formel=_reit_ruhe),
        "walk": dict(basis="walk", n=12, fps=17, ortho=7.4, formel=_reit_lauf, wellen=2),
        # 0..0.5 Ansturm: sammeln, Sprung nach vorn, Stoss mit dem ganzen Gewicht. 0.5..1 Steigen: das Pferd geht hoch,
        # die Vorhufe schlagen, dann stoesst die Lanze von oben herab, waehrend es wieder aufsetzt
        "attack": dict(basis="attack", n=32, fps=16, ortho=9.6, schuss=(0.235, 0.775), stoss=((0.170, 0.250), (0.715, 0.790)), wellen=2,
                       start=dict(L=(-0.42, 0.52, 1.08), wi=(0.15, -0.8, -0.80), wind=(0.0, -0.04, 0.0), **_BEREIT),
                       keys=[
            (0.000, dict(ph=(0, -0.03, -0.02), pn=2, hg=(-2, 0), kg=(-4, 0), oR=12, oL=12, v=6, k=(0, 0, 0), h=(0, 0, 0.01), bVR=(0.06, 0, 0), bHL=(-0.06, 0, 0))),
            (0.075, dict(R=(0.76, -0.06, 1.04), sw=(0.06, 0.99, 0.09), ph=(0, -0.13, -0.09), pn=5, hg=(-13, 0), kg=(-12, 0), oR=34, oL=34, v=-3, h=(0, -0.04, -0.01), k=(0, -3, 0), q=0.965, bHL=(0.02, 0, 0), bHR=(0.08, 0, 0), ws=(0, 0.02, 0))),
            (0.135, dict(sw=(0.05, 0.99, 0.07), ph=(0, 0.02, 0.05), ps=15, pn=0, o=(0, 0.12), hg=(-4, 0), kg=(0, 0), v=12, h=(0, 0.02, 0.05), q=1.035, mund=True, bkV=0.75,
                         bVR=(0.16, 0.20, 62), bVL=(0.08, 0.26, 78), bHL=(-0.14, 0, 8), bHR=(-0.08, 0, 4), ws=(0, -0.16, 0.20))),
            (0.190, dict(R=(0.75, 0.32, 1.16), sw=(0.00, 1.0, 0.02), o=(0, 0.46), j=0.13, ph=(0, 0.04, 0.05), ps=3, pn=1, hg=(12, 0), kg=(12, 0), v=20, k=(0, 2, 0), bkV=0.2,
                         bVR=(0.40, 0.10, 6), bVL=(0.34, 0.17, 26), bHL=(-0.46, 0.05, 44), bHR=(-0.42, 0.02, 36), wm=(0, -0.10, 0.08), ws=(0, -0.34, 0.40), wind=(0, -0.16, 0.12))),
            (0.235, dict(**_STOSS, o=(0, 0.66), j=0.0, ph=(0, 0.02, -0.02), ps=0, pn=-4, hg=(20, 0), kg=(16, 0), v=26, d=12, k=(0, 2, 0), h=(0, 0.06, 0.03), q=0.975, bkV=0.0,
                         bVR=(0.30, 0.0, -6), bVL=(0.18, 0.0, 0), bHL=(-0.30, 0.10, 52), bHR=(-0.22, 0.14, 58))),
            (0.285, dict(o=(0, 0.70), ph=(0, -0.02, -0.08), pn=-6, hg=(14, 0), kg=(6, 0), v=22, q=0.955, bVR=(0.22, 0, 0), bVL=(0.10, 0, 0), bHL=(0.10, 0.06, 22), bHR=(0.16, 0.10, 30), wm=(0, -0.02, 0.02), ws=(0, -0.12, 0.14), wind=(0, -0.04, 0.02))),
            (0.335, dict(o=(0, 0.64), ph=(0, -0.05, -0.05), pn=0, v=14, d=8, q=1.0, bHL=(0.20, 0, 0), bHR=(0.24, 0, 0), mund=False, h=(0, 0.02, 0.01))),
            (0.400, dict(R=(0.76, 0.20, 1.06), sw=(0.05, 0.98, 0.10), o=(0, 0.40), ph=(0, 0, 0.0), pn=2, hg=(-4, 0), kg=(-6, 0), v=4, d=0, k=(0, 0, 0), h=(0, 0, 0.02),
                         bVR=(0.02, 0.13, 34), bVL=(0.10, 0, 0), bHL=(0.02, 0.10, 26), bHR=(0.12, 0, 0), ws=(0, 0.0, 0.04))),
            (0.460, dict(o=(0, 0.17), ph=(0, 0, 0.0), pn=0, bVR=(-0.10, 0, 0), bVL=(0.0, 0.13, 32), bHL=(-0.08, 0, 0), bHR=(0.0, 0.10, 24), v=3)),
            (0.520, dict(R=(0.78, 0.00, 1.08), sw=(0.06, 0.98, 0.10), o=(0, 0.03), ph=(0, -0.06, -0.09), pn=-3, hg=(9, 0), kg=(4, 0), v=9, q=0.955, bVR=(0.04, 0, 0), bVL=(0.0, 0, 0), bHL=(0.04, 0, 0), bHR=(0.10, 0, 0))),
            (0.590, dict(R=(0.84, -0.08, 1.24), sw=(0.07, 0.95, 0.26), o=(0, 0.0), ph=(0, 0.02, 0.02), ps=24, pn=0, hg=(-9, 0), kg=(-8, 0), oR=36, oL=36, v=16, h=(0, 0.02, 0.02), k=(0, 4, 0), q=1.03, bkV=1.0, mund=True,
                         bVR=(0.10, 0.22, 66), bVL=(0.16, 0.30, 82), bHL=(-0.02, 0, 0), bHR=(0.04, 0, 0), ws=(0, 0.06, 0.24))),
            (0.640, dict(ps=35, ph=(0, 0.03, 0.03), v=22, h=(0, 0.03, 0.03), hg=(-5, 0), kg=(-12, 0), bVR=(0.26, 0.32, 34), bVL=(0.04, 0.20, 84), ws=(0, 0.08, 0.36))),
            (0.690, dict(R=(0.84, -0.12, 1.30), sw=(0.07, 0.95, 0.24), ps=36, v=24, hg=(0, 0), kg=(-2, 0), bVR=(0.06, 0.18, 84), bVL=(0.28, 0.34, 30))),
            (0.735, dict(R=(0.80, 0.30, 1.26), sw=(0.02, 0.98, 0.02), ps=17, ph=(0, 0.06, 0.02), o=(0, 0.14), v=24, d=8, hg=(12, 0), kg=(10, 0), bkV=0.6, bVR=(0.28, 0.20, 34), bVL=(0.30, 0.24, 20), wm=(0, -0.06, 0.10))),
            (0.775, dict(**{**_STOSS, "sw": (-0.03, 0.95, -0.24)}, ps=0, pn=-5, ph=(0, 0.03, -0.06), o=(0, 0.24), v=27, d=13, h=(0, 0.06, 0.03), k=(0, 4, 0), hg=(20, 0), kg=(12, 0), q=0.955, bkV=0.0,
                         bVR=(0.24, 0, 0), bVL=(0.14, 0, 0), bHL=(0.02, 0, 10), bHR=(0.08, 0, 14), ws=(0, -0.12, 0.30))),
            (0.835, dict(ph=(0, 0.0, -0.09), pn=-6, v=23, q=0.965, hg=(15, 0), kg=(4, 0), ws=(0, -0.04, 0.12), wm=(0, 0, 0.02))),
            (0.905, dict(R=(0.76, 0.26, 1.08), sw=(0.03, 0.99, 0.03), o=(0, 0.14), ph=(0, -0.02, -0.02), pn=0, v=10, d=4, h=(0, 0.02, 0.01), k=(0, 0, 0), hg=(2, 0), kg=(-4, 0), q=1.01, mund=False,
                         bVR=(0.12, 0.10, 26), bVL=(0.04, 0, 0), bHL=(-0.02, 0, 0), bHR=(0.02, 0.07, 18), oR=20, oL=20)),
            (1.000, dict(**_BEREIT, o=(0, 0), ph=(0, -0.03, -0.02), pn=2, hg=(-2, 0), kg=(-4, 0), oR=12, oL=12, v=6, d=0, h=(0, 0, 0.01), q=1.0, bVR=(0.06, 0, 0), bVL=(0, 0, 0), bHL=(-0.06, 0, 0), bHR=(0, 0, 0), ws=(0, 0, 0), wm=(0, 0, 0), wind=(0, -0.04, 0))),
        ]),
        # Jubel: das Pferd steigt, die Lanze geht in den Himmel, dann ein uebermuetiger Hopser
        "victory": dict(basis="victory", richtungen=(45, 315), n=16, fps=14, ortho=9.2, wellen=2,
                        start=dict(L=(-0.42, 0.52, 1.08), pR=(0.8, -0.6, -0.6), mund=True, wi=(0.45, -0.9, 0.0)),
                        keys=[
            (0.00, dict(R=(0.92, 0.10, 1.40), sw=(0.37, -0.22, 0.92), v=2, hg=(-4, 0), kg=(-6, 0), ph=(0, 0, -0.01))),
            (0.11, dict(R=(0.90, 0.16, 1.18), sw=(0.35, -0.12, 0.92), ph=(0, -0.06, -0.10), pn=-3, v=9, hg=(8, 0), kg=(2, 0), q=0.955, k=(0, -4, 0), bHL=(0.05, 0, 0), bHR=(0.09, 0, 0))),
            (0.24, dict(R=(0.90, 0.08, 1.62), sw=(0.39, -0.12, 0.92), ps=27, pn=0, ph=(0, 0.02, 0.03), v=17, h=(0, 0.02, 0.03), hg=(-9, 0), kg=(-10, 0), oR=10, oL=10, q=1.03, k=(0, 8, 0), bkV=1.0,
                         bVR=(0.12, 0.24, 66), bVL=(0.20, 0.32, 80), ws=(0, 0.06, 0.26))),
            (0.34, dict(ps=37, v=22, bVR=(0.28, 0.34, 30), bVL=(0.04, 0.20, 84), ws=(0, 0.08, 0.38), k=(-6, 9, 0))),
            (0.44, dict(R=(0.91, 0.12, 1.64), sw=(0.35, -0.06, 0.92), ps=38, v=23, bVR=(0.05, 0.20, 84), bVL=(0.30, 0.35, 28), k=(4, 9, 0))),
            (0.55, dict(R=(0.90, 0.10, 1.55), sw=(0.37, -0.14, 0.92), ps=19, v=13, bkV=0.6, bVR=(0.18, 0.20, 50), bVL=(0.24, 0.22, 34), hg=(2, 0), kg=(0, 0))),
            (0.64, dict(R=(0.89, 0.15, 1.24), sw=(0.33, -0.13, 0.93), ps=0, pn=-4, ph=(0, 0.02, -0.09), v=8, h=(0, 0, 0), hg=(12, 0), kg=(3, 0), q=0.955, bkV=0.0, bVR=(0.14, 0, 0), bVL=(0.06, 0, 0), k=(0, -3, 0), ws=(0, -0.05, 0.16))),
            (0.77, dict(R=(0.90, 0.10, 1.50), sw=(0.39, -0.18, 0.92), pn=5, ph=(0, 0, 0.05), j=0.10, v=0, hg=(-6, 0), kg=(-8, 0), q=1.02, bVR=(0.10, 0.12, 40), bVL=(0.02, 0.05, 20), bHL=(-0.04, 0.02, 20), bHR=(0.0, 0.0, 14), k=(6, 5, 0), h=(0, 0, 0.04))),
            (0.88, dict(R=(0.88, 0.12, 1.32), sw=(0.31, -0.18, 0.93), pn=-1, ph=(0, 0, -0.06), j=0.0, v=5, hg=(4, 0), kg=(-2, 0), q=0.975, bVR=(0.02, 0, 0), bVL=(0.0, 0, 0), bHL=(0, 0, 0), bHR=(0, 0, 0), k=(2, 0, 0), h=(0, 0, 0), ws=(0, 0, 0.06))),
            (1.00, dict(R=(0.92, 0.10, 1.40), sw=(0.37, -0.22, 0.92), v=2, pn=0, hg=(-4, 0), kg=(-6, 0), oR=0, oL=0, ph=(0, 0, -0.01), q=1.0, k=(0, 0, 0), ws=(0, 0, 0))),
        ]),
        # Besiegt: getroffen, das Pferd steigt schief an, knickt ein und faellt mit ihr auf die Seite
        "death": dict(basis="victory", ortho=9.6, n=10, fps=14, loop=False,
                      start=dict(L=(-0.44, 0.48, 1.12), mund=True, wi=(0.4, -0.8, 0.2), pR=(0.8, -0.6, -0.3)),
                      keys=[
            (0.00, dict(R=(0.94, 0.12, 1.02), sw=(0.30, -0.06, 0.95), ps=6, v=-12, hg=(-14, 6), kg=(12, 0), oR=34, oL=34, k=(0, 10, 0), bVR=(0.06, 0.08, 40), bVL=(0.0, 0.0, 10))),
            (0.22, dict(R=(1.02, 0.12, 1.22), sw=(0.48, 0.02, 0.88), ps=20, pr=-4, v=-16, d=-10, s=-6, hg=(-18, 10), kg=(16, 0), k=(-8, 14, 0), kipp=9, bkV=1.0, bVR=(0.18, 0.24, 60), bVL=(0.10, 0.16, 74), ws=(0, 0.05, 0.24))),
            (0.48, dict(wi=(1.7, -0.3, -1.8), R=(1.00, 0.24, 0.96), sw=(0.38, 0.72, 0.10), ps=10, v=-4, s=-10, kipp=40, j=0.10, bkH=0.8, bHL=(0.10, 0.10, 40), bHR=(0.02, 0.06, 30), bVR=(0.20, 0.22, 66), bVL=(0.08, 0.14, 80), hg=(4, 6), kg=(4, 0))),
            (0.74, dict(wi=(1.7, -0.2, -1.6), R=(0.93, 0.30, 0.76), sw=(-0.10, 0.96, -0.22), ps=2, v=8, s=-6, kipp=79, j=0.26, bkH=1.0, bHL=(0.14, 0.05, 36), bHR=(-0.10, 0.10, 40), bVR=(0.24, 0.12, 50), bVL=(0.04, 0.12, 70), hg=(18, 0), kg=(-4, 0), k=(0, -10, 0), q=0.97, ws=(0, -0.1, 0.3))),
            (0.87, dict(sw=(-0.16, 0.95, -0.24), kipp=74, j=0.28, hg=(12, 0), kg=(2, 0), q=1.0, bHR=(-0.06, 0.16, 46), bVR=(0.26, 0.18, 44))),
            (1.00, dict(wi=(1.2, -0.1, -1.0), R=(0.90, 0.30, 0.72), sw=(-0.24, 0.93, -0.26), kipp=79, j=0.26, hg=(20, 0), kg=(-6, 0), v=11, k=(0, -14, 0), bHR=(-0.12, 0.08, 38), bVR=(0.20, 0.10, 54))),
        ]),
    },
    "crossbowman": {
        "idle": dict(basis="idle", n=8, fps=6, formel=_arm_ruhe),
        "walk": dict(basis="walk", n=12, fps=15, formel=_arm_lauf, wellen=2),
        # Halb seitlich zum Ziel (yaw 48), die Brust dreht weiter ein (d -34): der Schaft liegt im Koerperraum bei az 48.
        # 0..0.5 Schuss im Stand, 0.5..1 Schuss aus dem Knien. Dazwischen echtes Nachladen: Sehne von oben greifen und mit dem
        # ganzen Koerper in die Nuss ziehen, Bolzen aus dem Koecher holen, auflegen, anlegen
        "attack": dict(basis="attack", n=36, fps=16, yaw=48.0, ortho=6.0, pfeil=True, schuss=(0.070, 0.570), wellen=2,
                       start=dict(R=(0.41, 0.65, 1.29), pR=(1.0, 0.06, -1.5), pc=(0.0, 0.90, 0.35), fR=(0.14, -0.14, 0), fL=(-0.12, 0.18, 0), blick=0.8,
                                  la=(-0.5, 0.5, 0.2), li=(0.6, 0.2, -0.7), **_ANLEGEN),
                       keys=[
            (0.000, dict(**_ziel(48, 2, 35), d=-34, v=3, s=-3, h=(-0.02, 0.02, -0.07), k=(42, -4, -4))),
            (0.058, dict(**_ziel(48, 1, 35), v=4, h=(-0.02, 0.03, -0.08), q=0.985)),
            (0.068, dict(sp=1.0, pf=True)),
            (0.076, dict(sp=0.0, pf=False)),
            (0.085, dict(**_ziel(47, 14, 24), R=(0.45, 0.58, 1.32), v=-7, s=6, d=-35, h=(0.05, -0.07, -0.06), o=(0.02, -0.04), q=1.03, k=(44, 5, 4), tL=-8)),
            # linke Hand aussen am Bogenarm vorbei, oben drueber auf die Sehne
            (0.112, dict(**_ziel(47, 8, 18), R=(0.45, 0.60, 1.32), v=0, s=3, d=-33, h=(0.03, -0.04, -0.08), o=(0.01, -0.02), q=1.0, tL=-3, zw=0.0, L=(-0.62, 0.45, 1.26), pL=(-1.0, 0.0, -0.1))),
            (0.150, dict(**_ziel(47, -3, 6), R=(0.46, 0.62, 1.34), v=5, s=0, d=-29, h=(0.0, 0.0, -0.10), o=(0, 0), q=0.98, k=(31, -8, 0), tL=0, L=(-0.50, 0.56, 1.60), pL=(-0.9, 0.3, 0.7), la=(-0.6, 0.6, -0.4), li=(0.4, 0.0, -0.9))),
            (0.195, dict(**_ziel(48, -13, 2), R=(0.47, 0.62, 1.36), v=12, d=-26, h=(-0.03, 0.03, -0.13), k=(25, -14, 0), q=0.96, sp=0.0, zieht=True, **_GREIFEN)),
            (0.212, dict(gl=0.61, v=12)),
            (0.285, dict(**_ziel(48, 2, -10), R=(0.35, 0.70, 1.35), v=-6, s=5, d=-36, h=(0.06, -0.06, -0.03), k=(33, -8, 4), q=1.04, tL=-6, **_GEZOGEN)),
            (0.300, dict(gl=0.28, zieht=False, sp=1.0)),
            (0.318, dict(**_ziel(48, 0, -8), R=(0.40, 0.70, 1.22), zw=0.0, L=(-0.52, 0.52, 1.44), pL=(-1.0, 0.0, 0.5), v=1, s=1, d=-30, h=(0.02, -0.03, -0.06), k=(25, -10, 0), q=1.0, tL=0)),
            (0.340, dict(L=(-0.84, 0.06, 1.26), pL=(-1.0, -0.6, 0.2), v=5, s=-2, d=-26, h=(-0.02, 0.0, -0.08), k=(17, -10, -4), q=0.98, R=(0.43, 0.67, 1.10), la=(0.0, 0.1, -1.0), li=(0.7, 0.6, 0.0))),
            (0.358, dict(L=(-0.58, -0.30, 1.20), hb=False)),
            (0.366, dict(L=(-0.60, -0.29, 1.24), hb=True)),
            (0.382, dict(L=(-0.76, -0.16, 1.40), la=(-0.2, 0.3, -0.9), li=(0.7, 0.3, -0.2))),
            (0.405, dict(**_ziel(48, 5, -8), R=(0.43, 0.67, 1.06), L=(-0.82, 0.30, 1.46), pL=(-1.0, 0.2, 0.3), la=(-0.8, 0.6, 0.0), li=(0.2, 0.2, -0.9), d=-30, v=7, k=(19, -13, 0))),
            (0.438, dict(L=(-0.20, 0.68, 1.36), pL=(-0.46, 0.89, 0.55), la=(-0.97, 0.20, 0.14), li=(0.1, 0.1, -1.0), d=-31, k=(21, -14, 0))),
            (0.448, dict(L=(-0.18, 0.69, 1.33), hb=False, pf=True)),
            # aufs Knie und anlegen
            (0.468, dict(**_ziel(48, 5, 2), R=(0.43, 0.72, 1.10), L=(-0.50, 0.56, 1.60), pL=(-0.9, 0.3, 0.7), la=(-0.6, 0.6, -0.4), li=(0.4, 0.0, -0.9), v=6, d=-32, h=(-0.02, 0.0, -0.13), tR=14, k=(25, -10, -1), q=0.97)),
            (0.492, dict(**_ziel(48, 5, 16), R=(0.43, 0.64, 1.22), zw=0.0, L=(-0.62, 0.45, 1.26), pL=(-1.0, 0.0, -0.1), la=(-0.5, 0.5, 0.2), li=(0.6, 0.2, -0.7), v=7, d=-33, h=(-0.02, 0.0, -0.21), fL=(-0.16, 0.26, 0), fR=(0.15, -0.24, 0), tR=32, k=(31, -8, -2), q=0.95)),
            (0.522, dict(**_ziel(48, 4, 35), R=(0.41, 0.65, 1.29), v=6, s=-3, d=-34, h=(-0.02, 0.0, -0.28), fL=(-0.18, 0.30, 0), fR=(0.16, -0.30, 0), tR=44, k=(40, -6, -4), q=0.97, **_ANLEGEN)),
            (0.558, dict(**_ziel(48, 3, 35), v=5, h=(-0.02, 0.01, -0.29), k=(42, -5, -4), q=0.98)),
            (0.568, dict(sp=1.0, pf=True)),
            (0.576, dict(sp=0.0, pf=False)),
            (0.585, dict(**_ziel(47, 12, 24), R=(0.44, 0.65, 1.31), v=-8, s=6, d=-35, h=(0.04, -0.06, -0.26), q=1.03, k=(44, 6, 4))),
            (0.612, dict(**_ziel(47, 9, 18), R=(0.45, 0.60, 1.32), v=0, s=3, d=-33, h=(0.02, -0.03, -0.27), q=1.0, zw=0.0, L=(-0.62, 0.45, 1.26), pL=(-1.0, 0.0, -0.1))),
            (0.650, dict(**_ziel(47, -4, 7), R=(0.46, 0.62, 1.34), v=9, s=0, d=-29, h=(0.0, 0.0, -0.30), q=0.97, k=(29, -8, 0), L=(-0.50, 0.56, 1.60), pL=(-0.9, 0.3, 0.7), la=(-0.6, 0.6, -0.4), li=(0.4, 0.0, -0.9))),
            (0.695, dict(**_ziel(48, -17, 5), R=(0.47, 0.62, 1.36), v=16, d=-26, h=(-0.02, 0.03, -0.31), k=(21, -16, 0), q=0.94, sp=0.0, zieht=True, mund=True, **_GREIFEN)),
            (0.712, dict(gl=0.61, v=17)),
            # im Aufstehen spannen
            (0.785, dict(**_ziel(48, 5, -12), R=(0.35, 0.70, 1.35), v=-8, s=6, d=-36, h=(0.04, -0.04, 0.0), fL=(-0.14, 0.24, 0), fR=(0.15, -0.20, 0), tR=18, k=(31, -4, 4), q=1.06, **_GEZOGEN)),
            (0.800, dict(gl=0.28, zieht=False, sp=1.0, mund=False)),
            (0.818, dict(**_ziel(48, 0, -8), R=(0.40, 0.70, 1.22), zw=0.0, L=(-0.52, 0.52, 1.44), pL=(-1.0, 0.0, 0.5), v=1, s=1, d=-30, h=(0.02, -0.03, -0.05), k=(25, -10, 0), q=1.0, fL=(-0.13, 0.20, 0), fR=(0.14, -0.16, 0), tR=6)),
            (0.840, dict(L=(-0.84, 0.06, 1.26), pL=(-1.0, -0.6, 0.2), v=5, s=-2, d=-26, h=(-0.02, 0.0, -0.08), k=(17, -10, -4), q=0.98, R=(0.43, 0.67, 1.10), la=(0.0, 0.1, -1.0), li=(0.7, 0.6, 0.0), fL=(-0.12, 0.18, 0), fR=(0.14, -0.14, 0), tR=0)),
            (0.858, dict(L=(-0.58, -0.30, 1.20), hb=False)),
            (0.866, dict(L=(-0.60, -0.29, 1.24), hb=True)),
            (0.882, dict(L=(-0.76, -0.16, 1.40), la=(-0.2, 0.3, -0.9), li=(0.7, 0.3, -0.2))),
            (0.905, dict(**_ziel(48, 5, -8), R=(0.43, 0.67, 1.06), L=(-0.82, 0.30, 1.46), pL=(-1.0, 0.2, 0.3), la=(-0.8, 0.6, 0.0), li=(0.2, 0.2, -0.9), d=-30, v=7, k=(19, -13, 0))),
            (0.938, dict(L=(-0.20, 0.68, 1.36), pL=(-0.46, 0.89, 0.55), la=(-0.97, 0.20, 0.14), li=(0.1, 0.1, -1.0), d=-31, k=(21, -14, 0))),
            (0.948, dict(L=(-0.18, 0.69, 1.33), hb=False, pf=True)),
            (0.966, dict(**_ziel(48, 4, 2), R=(0.43, 0.72, 1.10), L=(-0.50, 0.56, 1.60), pL=(-0.9, 0.3, 0.7), la=(-0.6, 0.6, -0.4), li=(0.4, 0.0, -0.9), v=5, d=-32, k=(27, -10, -1), q=0.98)),
            (0.983, dict(**_ziel(48, 3, 16), R=(0.43, 0.64, 1.22), zw=0.0, L=(-0.62, 0.45, 1.26), pL=(-1.0, 0.0, -0.1), la=(-0.5, 0.5, 0.2), li=(0.6, 0.2, -0.7), v=4, s=-2, d=-33, k=(33, -8, -2), q=0.98, h=(-0.02, 0.01, -0.08))),
            (1.000, dict(**_ziel(48, 2, 35), R=(0.41, 0.65, 1.29), la=(-0.5, 0.5, 0.2), li=(0.6, 0.2, -0.7), v=3, s=-3, d=-34, h=(-0.02, 0.02, -0.07), k=(42, -4, -4), q=1.0, **_ANLEGEN)),
        ]),
        # Jubel: Armbrust in den Himmel, in die Knie, hoch in den Sprung, linke Faust pumpt
        "victory": dict(basis="victory", richtungen=(45, 315), n=16, fps=14, ortho=6.4,
                        start=dict(pR=(0.2, -0.3, -1.0), pL=(-1.0, -0.2, -0.6), pc=(0.0, 0.6, -0.8), la=(0.0, 0.0, -1.0), li=(0.6, -0.8, 0.0), fR=(0.08, 0.0, 0), fL=(-0.08, 0.02, 0)),
                        keys=[
            (0.00, dict(R=(1.08, 0.06, 1.50), sw=(0.10, -0.03, 0.99), L=(-0.98, 0.10, 1.64), v=2, h=(0, 0, -0.05), mund=True)),
            (0.13, dict(R=(1.02, 0.16, 1.30), sw=(0.22, 0.08, 0.97), L=(-0.86, 0.26, 1.34), v=12, h=(0, -0.02, -0.19), q=0.92, k=(0, -4, 0))),
            (0.25, dict(R=(1.08, 0.04, 1.56), sw=(0.06, -0.06, 0.99), L=(-0.98, 0.06, 1.72), v=-7, h=(0, 0, 0), j=0.08, q=1.09, tR=36, tL=36, k=(0, 4, 0))),
            (0.36, dict(j=0.30, v=-9, k=(0, 5, 0), fR=(0.07, -0.16, 0.13), fL=(-0.05, 0.06, 0.05), tR=42, tL=18, q=1.03)),
            (0.47, dict(j=0.07, v=-3, k=(0, 2, 0), fR=(0.08, 0.0, 0.0), fL=(-0.08, 0.02, 0.0), tR=12, tL=12, q=1.05)),
            (0.54, dict(R=(1.05, 0.12, 1.36), sw=(0.18, 0.04, 0.98), L=(-0.92, 0.18, 1.46), j=0.0, v=10, h=(0, 0, -0.19), q=0.90, tR=0, tL=0)),
            (0.66, dict(R=(1.08, 0.05, 1.54), sw=(0.04, -0.05, 0.99), L=(-0.92, 0.22, 1.42), d=8, s=-5, v=-3, h=(0.03, 0, 0), q=1.03)),
            (0.76, dict(R=(1.07, 0.07, 1.47), sw=(0.12, -0.02, 0.99), L=(-0.97, 0.06, 1.70), d=-6, s=3, v=1, h=(-0.02, 0, -0.04), q=1.01)),
            (0.88, dict(R=(1.08, 0.06, 1.53), sw=(0.08, -0.04, 0.99), L=(-0.94, 0.18, 1.48), d=4, s=-2, v=0, h=(0.01, 0, -0.03), q=1.01)),
            (1.00, dict(R=(1.08, 0.06, 1.50), sw=(0.10, -0.03, 0.99), L=(-0.98, 0.10, 1.64), d=0, s=0, v=2, h=(0, 0, -0.05), q=1.0, k=(0, 0, 0))),
        ]),
        # Besiegt: getroffen zurueckgerissen, faellt auf den Ruecken, die Armbrust liegt neben ihm
        "death": dict(basis="victory", ortho=8.0, n=9, fps=14, loop=False,
                      start=dict(pR=(0.4, -1.0, 0.1), pL=(-1.0, -0.4, -0.5), pc=(0.0, 0.6, -0.8), la=(0.0, 0.0, -1.0), li=(0.6, -0.8, 0.0), fR=(0.10, -0.05, 0), fL=(-0.10, 0.08, 0), mund=True),
                      keys=[
            (0.00, dict(R=(0.96, 0.18, 1.14), sw=(0.34, 0.12, 0.93), L=(-0.88, 0.20, 1.08), v=-8, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.96)),
            (0.22, dict(R=(1.06, 0.12, 1.42), sw=(0.42, 0.06, 0.90), L=(-0.98, 0.16, 1.44), v=-22, d=-14, s=7, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=11, tR=-14, tL=-22, q=1.04)),
            (0.50, dict(R=(1.09, 0.10, 1.44), sw=(0.50, 0.04, 0.86), L=(-1.02, 0.16, 1.46), v=-16, kipp=50, j=0.24, fL=(-0.10, 0.24, 0.12))),
            (0.74, dict(R=(1.09, 0.06, 1.42), sw=(0.55, 0.0, 0.83), v=-6, kipp=84, j=0.47, h=(0, 0, 0), q=0.96, d=-6, k=(10, -12, 0))),
            (0.86, dict(kipp=78, j=0.50, v=-10, q=1.0)),
            (1.00, dict(kipp=84, j=0.47, v=-5, k=(14, -10, 0))),
        ]),
    },
    "knight": {
        "idle": dict(basis="idle", n=8, fps=6, formel=_ritter_ruhe),
        "walk": dict(basis="walk", n=12, fps=15, formel=_ritter_lauf),
        # Zwei Angriffe in einem Lauf: 0..0.5 Diagonalhieb mit Ausfallschritt, 0.5..1 Wirbelhieb (360 Grad)
        "attack": dict(basis="attack", n=30, fps=16, ortho=6.6, schuss=(0.285, 0.70), spur=((0.165, 0.300), (0.555, 0.760)),
                       start=dict(pR=(0.2, -1.0, -0.6), pL=(-0.6, -0.7, -0.7), fR=(0.16, -0.14, 0), fL=(-0.18, 0.16, 0),
                                  wind=(-0.02, -0.08, 0.02)),
                       keys=[
            (0.00, dict(R=(0.84, 0.32, 1.36), sw=(0.22, 0.02, 0.97), n=(-1, 0, 0), L=(-0.82, 0.38, 1.12), sh=(-0.32, 0.94, 0.05),
                        d=-8, v=5, h=(0, 0.02, -0.06), q=1.0)),
            (0.09, dict(R=(0.92, 0.18, 1.74), sw=(0.34, -0.46, 0.82), L=(-0.76, 0.44, 1.18), d=-12, v=-7, s=6, h=(0.03, -0.08, -0.05), o=(0, -0.05),
                        fL=(-0.18, 0.24, 0.09), tL=-12, q=1.03)),
            (0.16, dict(R=(0.93, 0.18, 1.80), sw=(0.40, -0.58, 0.71), L=(-0.74, 0.46, 1.20), d=-18, v=-9, s=7, h=(0.04, -0.11, -0.05), o=(0, -0.03),
                        fL=(-0.18, 0.32, 0.10), tL=-16, q=1.05, mund=True)),
            (0.215, dict(R=(0.76, 0.40, 1.70), sw=(0.12, 0.45, 0.88), L=(-0.80, 0.30, 1.14), d=-4, v=10, s=0, h=(0, 0.06, -0.08), o=(0, 0.12),
                         fL=(-0.18, 0.36, 0.0), tL=0, q=1.02)),
            (0.255, dict(R=(0.46, 0.64, 1.25), sw=(-0.16, 0.96, -0.18), n=(-0.94, -0.2, 0.25), L=(-0.88, 0.10, 1.10), d=26, v=28, s=-5, o=(0, 0.17),
                         h=(-0.02, 0.13, -0.13), tR=14, q=0.96)),
            (0.31, dict(R=(0.24, 0.65, 1.02), sw=(-0.58, 0.80, -0.14), n=(-0.6, -0.35, 0.7), L=(-0.90, 0.02, 1.08), d=46, v=30, s=-7,
                        h=(-0.03, 0.15, -0.15), tR=22, q=0.95)),
            (0.40, dict(R=(0.24, 0.65, 1.02), sw=(-0.62, 0.77, -0.12), d=48, v=26, h=(-0.03, 0.13, -0.14), tR=20, q=0.97, mund=False)),
            # Wirbelhieb: Schwung holen, abspringen, einmal um die eigene Achse
            (0.49, dict(R=(0.64, 0.46, 1.20), sw=(0.45, 0.72, 0.30), n=(-0.4, 0, 0.9), L=(-0.86, 0.24, 1.14), d=-18, v=16, s=4, o=(0, 0.08),
                        h=(0.02, 0.02, -0.17), fL=(-0.18, 0.22, 0), tR=0, y=0, j=0, q=0.92)),
            (0.545, dict(R=(0.96, 0.16, 1.24), sw=(0.98, -0.12, 0.14), n=(0, 0, 1), L=(-0.84, 0.30, 1.18), d=-12, v=8, s=6,
                         h=(0.03, 0.0, -0.18), y=-6, q=0.92, mund=True)),
            (0.62, dict(R=(1.02, 0.12, 1.30), sw=(0.97, 0.10, 0.12), d=-10, v=4, s=0, h=(0, 0, -0.02), y=92, j=0.16, q=1.05,
                        fR=(0.02, -0.10, 0), fL=(-0.05, 0.14, 0), tR=28, tL=22)),
            (0.695, dict(R=(1.02, 0.18, 1.30), sw=(0.95, 0.28, 0.08), d=8, v=4, h=(0, 0, -0.03), y=262, j=0.15, q=1.04, tR=26, tL=20)),
            (0.76, dict(R=(0.90, 0.46, 1.26), sw=(0.62, 0.78, 0.02), d=22, v=14, s=-3, h=(0, 0.06, -0.15), y=352, j=0.0, q=0.92,
                        fR=(0.16, -0.14, 0), fL=(-0.18, 0.22, 0), tR=8, tL=0)),
            (0.83, dict(R=(0.62, 0.62, 1.22), sw=(0.10, 0.98, 0.10), n=(-0.4, 0, 0.9), d=30, v=16, s=-4, h=(0, 0.07, -0.16), y=360, q=0.95,
                        mund=False)),
            (0.93, dict(R=(0.82, 0.40, 1.32), sw=(0.22, 0.30, 0.92), n=(-1, 0, 0), L=(-0.82, 0.36, 1.12), d=4, v=8, s=0, h=(0, 0.03, -0.08),
                        fL=(-0.18, 0.18, 0), tR=0, q=1.01)),
            (1.00, dict(R=(0.84, 0.32, 1.36), sw=(0.22, 0.02, 0.97), n=(-1, 0, 0), L=(-0.82, 0.38, 1.12), sh=(-0.32, 0.94, 0.05),
                        d=-8, v=5, s=0, h=(0, 0.02, -0.06), fR=(0.16, -0.14, 0), fL=(-0.18, 0.16, 0), tR=0, tL=0, y=360, j=0, q=1.0, o=(0, 0))),
        ]), 
        # Jubel nach dem Sieg: Sprung mit hochgerissenem Schwert, landen, noch einmal recken
        "victory": dict(basis="victory", richtungen=(45, 315), n=14, fps=14,
                        start=dict(pR=(0.3, -0.3, -1.0), pL=(-0.3, -0.3, -1.0), n=(-1, 0, 0), fR=(0.07, 0.02, 0), fL=(-0.07, 0.02, 0),
                                   wind=(0, -0.05, 0)),
                        keys=[
            (0.00, dict(R=(1.00, 0.10, 1.52), sw=(0.02, -0.10, 0.99), L=(-0.97, 0.14, 1.52), sh=(-0.25, 0.92, 0.30), v=2, h=(0, 0, -0.05), mund=True)),
            (0.15, dict(R=(0.92, 0.20, 1.30), sw=(0.12, 0.02, 0.99), L=(-0.92, 0.24, 1.28), sh=(-0.30, 0.94, 0.10), v=12, h=(0, -0.02, -0.18), q=0.93)),
            (0.27, dict(R=(1.045, 0.02, 1.66), sw=(-0.05, -0.14, 0.99), L=(-1.00, 0.08, 1.68), sh=(-0.20, 0.90, 0.38), v=-7, h=(0, 0, 0), j=0.06, q=1.08,
                        tR=34, tL=34)),
            (0.39, dict(j=0.26, v=-9, k=(0, 5, 0), fR=(0.05, -0.08, 0.10), fL=(-0.05, 0.06, 0.05), tR=30, tL=16, q=1.03)),
            (0.51, dict(j=0.05, v=-3, k=(0, 2, 0), fR=(0.07, 0.02, 0.0), fL=(-0.07, 0.02, 0.0), tR=12, tL=12, q=1.04)),
            (0.58, dict(R=(1.00, 0.10, 1.50), L=(-0.96, 0.14, 1.50), j=0.0, v=10, h=(0, 0, -0.18), q=0.91, tR=0, tL=0)),
            (0.74, dict(R=(1.045, 0.03, 1.66), sw=(-0.10, -0.10, 0.99), L=(-0.95, 0.18, 1.46), d=12, s=-5, v=-3, h=(0.02, 0, -0.01), q=1.03)),
            (0.87, dict(R=(1.01, 0.09, 1.55), sw=(0.0, -0.08, 0.99), L=(-0.97, 0.14, 1.52), d=4, s=-2, v=2, h=(0, 0, -0.04), q=0.99)),
            (1.00, dict(R=(1.00, 0.10, 1.52), sw=(0.02, -0.10, 0.99), L=(-0.97, 0.14, 1.52), sh=(-0.25, 0.92, 0.30), d=0, s=0, v=2, h=(0, 0, -0.05), q=1.0, k=(0, 0, 0))),
        ]),
        # Besiegt: taumelt zurueck und faellt auf den Ruecken
        "death": dict(basis="victory", ortho=7.8, n=9, fps=14, loop=False,
                      start=dict(pR=(0.3, -0.6, -0.8), pL=(-0.3, -0.6, -0.8), n=(-1, 0, 0), fR=(0.10, -0.05, 0), fL=(-0.10, 0.08, 0), mund=True),
                      keys=[
            (0.00, dict(R=(0.94, 0.24, 1.20), sw=(0.40, 0.10, 0.90), L=(-0.90, 0.24, 1.10), sh=(-0.35, 0.93, 0.05), v=-6, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.97)),
            (0.22, dict(R=(1.04, 0.10, 1.55), sw=(0.70, 0.10, 0.70), L=(-1.00, 0.12, 1.50), v=-20, d=-14, s=6, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=10, tR=-14, tL=-20, q=1.03)),
            (0.50, dict(R=(1.05, 0.16, 1.62), sw=(0.88, 0.20, 0.42), v=-16, kipp=48, j=0.20, fL=(-0.10, 0.20, 0.10))),
            (0.74, dict(v=-6, kipp=84, j=0.47, h=(0, 0, 0), q=0.96, d=-6, k=(8, -16, 0))),
            (0.86, dict(kipp=78, j=0.50, v=-10, q=1.0)),
            (1.00, dict(kipp=84, j=0.47, v=-5, k=(14, -14, 0))),
        ]),
    },
    "militia": {
        "idle": dict(basis="idle", n=8, fps=7, formel=_miliz_ruhe),
        "walk": dict(basis="walk", n=12, fps=17, formel=_miliz_lauf),
        # 0..0.46 Sprunghieb von oben, 0.46..1 Schildstoss und waagrechter Hieb
        "attack": dict(basis="attack", n=30, fps=17, ortho=6.6, schuss=(0.27, 0.745), spur=((0.165, 0.30), (0.655, 0.81)),
                       start=dict(fR=(0.16, -0.14, 0), fL=(-0.16, 0.16, 0)),
                       keys=[
            (0.00, dict(v=5, d=-6, h=(0, 0.02, -0.06))),
            (0.08, dict(R=(0.90, 0.18, 1.58), sw=(0.28, -0.36, 0.89), L=(-0.60, 0.48, 1.12), v=14, d=-8, h=(0, 0.0, -0.20), q=0.91)),
            (0.165, dict(R=(0.90, 0.20, 1.84), sw=(0.38, -0.56, 0.74), L=(-0.58, 0.52, 1.28), v=-9, d=-14, s=5, h=(0, 0, 0), j=0.24, q=1.09,
                         fR=(0.12, -0.18, 0.06), fL=(-0.12, 0.16, 0.14), tR=36, tL=10, o=(0, 0.04), mund=True)),
            (0.225, dict(R=(0.80, 0.42, 1.70), sw=(0.10, 0.45, 0.88), L=(-0.70, 0.36, 1.16), v=8, d=-6, s=0, j=0.14, q=1.05, fL=(-0.14, 0.28, 0.06), tL=-10, o=(0, 0.13))),
            (0.27, dict(R=(0.48, 0.63, 1.22), sw=(-0.06, 0.97, -0.22), L=(-0.84, 0.10, 1.08), v=32, d=22, h=(0, 0.10, -0.21), j=0.0, q=0.89,
                        fR=(0.16, -0.18, 0), fL=(-0.16, 0.34, 0), tR=20, tL=0, o=(0, 0.18))),
            (0.33, dict(R=(0.42, 0.64, 1.10), sw=(-0.12, 0.95, -0.28), v=34, d=26, h=(0, 0.11, -0.20), q=0.94)),
            (0.42, dict(R=(0.46, 0.60, 1.10), sw=(-0.06, 0.95, -0.12), v=26, d=26, h=(0, 0.08, -0.16), q=0.98, mund=False)),
            (0.51, dict(R=(0.76, 0.34, 1.04), sw=(0.55, 0.45, 0.70), n=(-0.6, 0, 0.6), L=(-0.78, 0.12, 1.14), sh=(-0.45, 0.89, 0.0), v=14, d=32, s=-3,
                        h=(0, -0.02, -0.14), q=0.95, tR=8)),
            (0.575, dict(R=(0.93, 0.18, 1.12), sw=(0.94, -0.10, 0.34), n=(-0.2, 0, 1), L=(-0.34, 0.69, 1.26), sh=(0.0, 1.0, 0.0), v=18, d=-14, s=3,
                         h=(0, 0.13, -0.12), q=1.05, fL=(-0.16, 0.42, 0), tR=26, o=(0, 0.22), mund=True)),
            (0.63, dict(R=(0.95, 0.14, 1.16), sw=(0.97, -0.12, 0.20), n=(0, 0, 1), L=(-0.36, 0.69, 1.26), v=17, d=-18, q=1.0)),
            (0.70, dict(R=(0.86, 0.46, 1.22), sw=(0.78, 0.62, 0.06), L=(-0.76, 0.26, 1.10), sh=(-0.40, 0.91, 0), v=18, d=-6, s=0)),
            (0.745, dict(R=(0.46, 0.66, 1.18), sw=(-0.20, 0.97, 0.0), L=(-0.88, 0.08, 1.06), v=20, d=26, s=-4, h=(0, 0.13, -0.14))),
            (0.80, dict(R=(0.26, 0.64, 1.12), sw=(-0.86, 0.50, 0.08), v=20, d=44, s=-6)),
            (0.88, dict(R=(0.30, 0.62, 1.14), sw=(-0.70, 0.66, 0.26), n=(-0.4, 0, 0.9), v=14, d=36, h=(0, 0.08, -0.12), fL=(-0.16, 0.30, 0), tR=10, o=(0, 0.12), mund=False)),
            (0.95, dict(R=(0.70, 0.46, 1.26), sw=(0.05, 0.35, 0.93), n=(-1, 0, 0), L=(-0.70, 0.36, 1.12), v=8, d=8, s=0, h=(0, 0.04, -0.08), fL=(-0.16, 0.20, 0), tR=0, o=(0, 0.04))),
            (1.00, dict(R=(0.80, 0.34, 1.30), sw=(0.20, 0.10, 0.97), n=(-1, 0, 0), L=(-0.62, 0.46, 1.14), sh=(-0.35, 0.93, 0.0), v=5, d=-6, h=(0, 0.02, -0.06),
                        fR=(0.16, -0.14, 0), fL=(-0.16, 0.16, 0), q=1.0, o=(0, 0))),
        ]),
        "victory": dict(basis="victory", richtungen=(45, 315), n=14, fps=15,
                        start=dict(pR=(1.0, 0.0, -0.5), pL=(-1.0, -0.3, -0.6), pc=(0, 0, 1), fR=(0.07, 0.02, 0), fL=(-0.07, 0.02, 0)),
                        keys=[
            (0.00, dict(R=(0.98, 0.10, 1.66), sw=(-0.05, 0.03, 0.99), L=(-0.95, 0.18, 1.60), sh=(-0.50, 0.75, 0.42), v=2, h=(0, 0, -0.05), mund=True)),
            (0.14, dict(R=(0.93, 0.24, 1.36), sw=(0.15, 0.05, 0.98), L=(-0.90, 0.30, 1.30), sh=(-0.42, 0.88, 0.20), v=14, h=(0, -0.02, -0.20), q=0.92)),
            (0.26, dict(R=(0.953, 0.04, 1.83), sw=(-0.15, -0.05, 0.99), L=(-0.93, 0.14, 1.79), sh=(-0.55, 0.65, 0.52), v=-9, h=(0, 0, 0), j=0.08, q=1.10, tR=36, tL=36)),
            (0.38, dict(j=0.34, v=-12, k=(0, 6, 0), fR=(0.07, -0.18, 0.14), fL=(-0.05, 0.06, 0.05), tR=44, tL=18, q=1.03)),
            (0.50, dict(j=0.08, v=-4, k=(0, 2, 0), fR=(0.07, 0.02, 0.0), fL=(-0.07, 0.02, 0.0), tR=12, tL=12, q=1.05)),
            (0.57, dict(R=(0.99, 0.12, 1.60), L=(-0.95, 0.18, 1.56), j=0.0, v=12, h=(0, 0, -0.20), q=0.90, tR=0, tL=0)),
            (0.73, dict(R=(0.953, 0.05, 1.83), sw=(-0.20, 0.0, 0.98), L=(-0.93, 0.22, 1.50), d=16, s=-7, v=-4, h=(0.03, 0, 0), q=1.04)),
            (0.87, dict(R=(0.99, 0.10, 1.64), sw=(-0.02, 0.03, 0.99), L=(-0.95, 0.18, 1.60), d=4, s=-2, v=3, h=(0, 0, -0.05), q=0.98)),
            (1.00, dict(R=(0.98, 0.10, 1.66), sw=(-0.05, 0.03, 0.99), L=(-0.95, 0.18, 1.60), sh=(-0.50, 0.75, 0.42), d=0, s=0, v=2, h=(0, 0, -0.05), q=1.0, k=(0, 0, 0))),
        ]),
        "death": dict(basis="victory", ortho=6.6, n=9, fps=15, loop=False,
                      start=dict(pR=(1.0, -0.4, -0.5), pL=(-1.0, -0.4, -0.5), pc=(0, 0, 1), fR=(0.10, -0.05, 0), fL=(-0.10, 0.08, 0), mund=True),
                      keys=[
            (0.00, dict(R=(0.92, 0.26, 1.26), sw=(0.40, 0.10, 0.90), L=(-0.86, 0.30, 1.16), sh=(-0.40, 0.91, 0.05), v=-8, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.96)),
            (0.22, dict(R=(1.02, 0.12, 1.64), sw=(0.75, 0.10, 0.65), L=(-0.98, 0.14, 1.58), v=-24, d=-18, s=8, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=12, tR=-14, tL=-22, q=1.04)),
            (0.50, dict(R=(1.03, 0.16, 1.62), sw=(0.90, 0.20, 0.38), v=-18, kipp=50, j=0.26, fL=(-0.10, 0.24, 0.14))),
            (0.74, dict(v=-6, kipp=86, j=0.42, h=(0, 0, 0), q=0.95, d=-6, k=(10, -10, 0))),
            (0.86, dict(kipp=78, j=0.46, v=-10, q=1.0)),
            (1.00, dict(kipp=86, j=0.42, v=-5, k=(16, -8, 0))),
        ]),
    },
    "archer": {
        "idle": dict(basis="idle", n=8, fps=6, formel=_bogen_ruhe),
        "walk": dict(basis="walk", n=12, fps=16, formel=_bogen_lauf),
        # Die Figur steht quer zum Ziel (Ziel liegt bei -x, im Export um 90 Grad gedreht).
        # 0..0.5 Schuss im Stand, 0.5..1 Sprungschuss. schuss = Zeitpunkte des Treffers, mit pfeil=True fliegt dann ein Pfeil ab, mit heil=True ein Heil-Licht
        "attack": dict(basis="attack", n=32, fps=16, yaw=90.0, pfeil=True, schuss=(0.07, 0.635),
                       start=dict(zielen=True, seil=1.0, pf=True, L=(-0.92, 0.50, 1.34), R=(0.30, 0.55, 1.48), pR=(1.0, 0.0, 0.0),
                                  pL=(-0.6, -0.5, -1.0), fR=(0.16, -0.08, 0), fL=(-0.16, 0.10, 0), blick=0.6, k=(48, 0, 0)),
                       keys=[
            (0.000, dict(s=10, v=0, d=-3, h=(0.04, 0, -0.04))),
            (0.066, dict(s=11, h=(0.045, 0, -0.045), q=1.01)),
            (0.075, dict(seil=0.0, R=(0.16, 0.56, 1.50))),
            (0.100, dict(R=(0.50, 0.53, 1.30), pR=(1.0, -0.2, 0.0), L=(-0.95, 0.46, 1.32), s=-11, d=-10, ca=34, el=4, h=(-0.06, 0, -0.06), q=0.97, k=(48, 4, 0))),
            (0.150, dict(R=(0.70, 0.47, 1.06), L=(-0.94, 0.50, 1.28), ca=42, el=-7, s=-7, d=-6, v=6, h=(-0.04, 0.02, -0.08), q=0.97, k=(44, 0, 0))),
            (0.230, dict(R=(0.72, 0.45, 1.02), L=(-0.84, 0.56, 1.30), ca=38, el=-7, pR=(1.0, -0.3, 0.0), s=2, d=-6, v=4, h=(0.02, 0, -0.06), q=1.0, k=(30, -6, 0))),
            (0.290, dict(R=(0.66, 0.50, 1.12), L=(-0.70, 0.60, 1.36), ca=30, el=-3, pR=(1.0, -0.2, 0.0), d=-4, v=7, k=(22, -12, 0), h=(0.0, 0.02, -0.08), zug=0.68)),
            (0.345, dict(seil=1.0, L=(-0.62, 0.55, 1.37), ca=29, el=1, pL=(-1.0, -0.3, -0.3), pR=(1.0, 0.0, 0.0), d=3, v=6, k=(24, -10, 0))),
            (0.375, dict(L=(-0.65, 0.55, 1.36), ca=29, el=2, zug=0.70)),
            (0.450, dict(L=(-0.86, 0.51, 1.33), ca=27, el=7, zug=0.89, pL=(-0.7, -0.45, -0.8), s=8, d=0, v=2, h=(0.03, 0, -0.04), k=(44, 0, 0))),
            (0.500, dict(L=(-0.92, 0.50, 1.34), ca=25, el=8, zug=0.95, pL=(-0.6, -0.5, -1.0), s=10, d=-3, v=0, h=(0.04, 0, -0.04), k=(48, 0, 0))),
            # Sprungschuss
            (0.560, dict(s=12, v=4, h=(0.03, 0, -0.20), q=0.92, el=12, fR=(0.22, -0.08, 0), fL=(-0.22, 0.10, 0))),
            (0.610, dict(s=5, v=0, h=(0, 0, 0), j=0.22, q=1.08, el=4, tR=34, tL=34, mund=True)),
            (0.632, dict(j=0.28, q=1.05, el=0, fR=(0.26, -0.12, 0.14), fL=(-0.14, 0.10, 0.02))),
            (0.645, dict(seil=0.0, R=(0.16, 0.56, 1.50), j=0.28)),
            (0.675, dict(R=(0.52, 0.52, 1.32), pR=(1.0, -0.2, 0.0), L=(-0.95, 0.46, 1.30), s=-12, d=-8, ca=36, el=-2, j=0.21, q=1.02)),
            (0.725, dict(R=(0.70, 0.47, 1.06), L=(-0.94, 0.50, 1.28), ca=42, el=-7, s=-8, d=-6, v=9, h=(-0.04, 0.02, -0.21), j=0.0, q=0.90, fR=(0.20, -0.08, 0),
                         fL=(-0.20, 0.10, 0), tR=0, tL=0, mund=False, k=(44, 0, 0))),
            (0.785, dict(R=(0.72, 0.45, 1.02), L=(-0.84, 0.56, 1.30), ca=38, el=-7, pR=(1.0, -0.3, 0.0), s=2, d=-6, v=4, h=(0.02, 0, -0.09), q=1.0, k=(30, -6, 0))),
            (0.840, dict(R=(0.66, 0.50, 1.12), L=(-0.70, 0.60, 1.36), ca=30, el=-3, pR=(1.0, -0.2, 0.0), d=-4, v=7, k=(22, -12, 0), h=(0.0, 0.02, -0.08), zug=0.68)),
            (0.885, dict(seil=1.0, L=(-0.62, 0.55, 1.37), ca=29, el=1, pL=(-1.0, -0.3, -0.3), pR=(1.0, 0.0, 0.0), d=3, v=6, k=(24, -10, 0))),
            (0.910, dict(L=(-0.65, 0.55, 1.36), ca=29, el=2, zug=0.70)),
            (0.960, dict(L=(-0.86, 0.51, 1.33), ca=27, el=7, zug=0.89, pL=(-0.7, -0.45, -0.8), s=8, d=0, v=2, h=(0.03, 0, -0.04), k=(44, 0, 0))),
            (1.000, dict(L=(-0.92, 0.50, 1.34), R=(0.30, 0.55, 1.48), ca=25, el=8, zug=0.95, pL=(-0.6, -0.5, -1.0), s=10, d=-3, v=0, h=(0.04, 0, -0.04), k=(48, 0, 0),
                         fR=(0.16, -0.08, 0), fL=(-0.16, 0.10, 0))),
        ]),
        # Die abgenommene Siegerhaltung bleibt, dazu kommen Sprung und Nachfedern
        "victory": dict(basis="victory", richtungen=(45, 315), n=14, fps=14,
                        start=dict(pR=(1.0, -0.3, -0.6), pL=(-1.0, -0.2, -0.6), folgt=True, fo=(-1.0, 0.0, 0.2), ba=(0.15, 0, 1), bo=(1, 0, 0), tau=0.42, auf=True,
                                   fR=(0.07, 0.02, 0), fL=(-0.07, 0.02, 0)),
                        keys=[
            (0.00, dict(R=(0.93, 0.14, 1.70), L=(-0.95, 0.08, 1.74), v=2, h=(0, 0, -0.05), mund=True)),
            (0.14, dict(R=(0.92, 0.22, 1.48), L=(-0.95, 0.14, 1.60), v=12, h=(0, -0.02, -0.19), q=0.92)),
            (0.26, dict(R=(0.90, 0.10, 1.84), L=(-0.95, 0.08, 1.80), v=-7, h=(0, 0, 0), j=0.08, q=1.09, tR=36, tL=36)),
            (0.38, dict(j=0.31, v=-9, k=(0, 5, 0), fR=(0.07, -0.16, 0.13), fL=(-0.05, 0.06, 0.05), tR=42, tL=18, q=1.03)),
            (0.50, dict(j=0.07, v=-3, k=(0, 2, 0), fR=(0.07, 0.02, 0.0), fL=(-0.07, 0.02, 0.0), tR=12, tL=12, q=1.05)),
            (0.57, dict(R=(0.94, 0.16, 1.62), L=(-0.95, 0.10, 1.70), j=0.0, v=10, h=(0, 0, -0.19), q=0.90, tR=0, tL=0)),
            (0.73, dict(R=(0.90, 0.10, 1.84), L=(-0.95, 0.08, 1.78), d=10, s=-6, v=-3, h=(0.03, 0, 0), q=1.03)),
            (0.87, dict(R=(0.94, 0.15, 1.66), L=(-0.95, 0.08, 1.74), d=3, s=-2, v=2, h=(0, 0, -0.05), q=0.98)),
            (1.00, dict(R=(0.93, 0.14, 1.70), L=(-0.95, 0.08, 1.74), d=0, s=0, v=2, h=(0, 0, -0.05), q=1.0, k=(0, 0, 0))),
        ]),
        "death": dict(basis="victory", ortho=6.6, n=9, fps=14, loop=False,
                      start=dict(pR=(1.0, -0.4, -0.5), pL=(-1.0, -0.4, -0.5), ba=(-0.20, 0, 1), bo=(-0.3, 1, 0), tau=0.40,
                                 folgt=True, fo=(-1.0, 0.0, 0.2), fR=(0.10, -0.05, 0), fL=(-0.10, 0.08, 0), mund=True),
                      keys=[
            (0.00, dict(R=(0.88, 0.20, 1.10), L=(-0.92, 0.14, 1.06), v=-8, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.96)),
            (0.22, dict(R=(0.98, 0.12, 1.58), L=(-1.00, 0.14, 1.42), v=-22, d=-16, s=8, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=12, tR=-14, tL=-22, q=1.04)),
            (0.50, dict(R=(1.02, 0.16, 1.60), L=(-1.03, 0.16, 1.44), v=-16, kipp=50, j=0.24, fL=(-0.10, 0.24, 0.12))),
            (0.74, dict(v=-6, kipp=84, j=0.45, h=(0, 0, 0), q=0.96, d=-6, k=(10, -12, 0))),
            (0.86, dict(kipp=78, j=0.48, v=-10, q=1.0)),
            (1.00, dict(kipp=84, j=0.45, v=-5, k=(14, -10, 0))),
        ]),
    },
    "spearman": {
        "idle": dict(basis="idle", n=8, fps=6, formel=_speer_ruhe),
        "walk": dict(basis="walk", n=12, fps=16, formel=_speer_lauf, wellen=2),
        # 0..0.46 Ausfallschritt mit geradem Stoss, 0.46..1 Sprung und Stoss von oben
        "attack": dict(basis="attack", n=30, fps=16, ortho=7.4, wellen=3, schuss=(0.25, 0.70), stoss=((0.175, 0.275),), spur=((0.615, 0.715),),
                       start=dict(gr=0.25, wi=(0.45, -0.35, -0.60), pR=(0.4, -0.6, 0.6), pL=(-0.6, -0.7, -0.7), fR=(0.16, -0.20, 0), fL=(-0.16, 0.18, 0),
                                  wind=(0.0, -0.10, 0.06)),
                       keys=[
            (0.00, dict(R=(0.78, 0.30, 1.02), sw=(0.05, 0.97, 0.22), L=(-0.80, 0.40, 1.12), sh=(-0.32, 0.94, 0.05), d=-6, v=6, h=(0, 0.02, -0.07))),
            (0.10, dict(R=(0.82, 0.18, 1.04), sw=(-0.20, 0.96, 0.16), L=(-0.74, 0.50, 1.16), d=-16, v=2, s=5, h=(0.03, -0.08, -0.10), fL=(-0.16, 0.26, 0.09), tL=-12, q=0.98)),
            (0.165, dict(R=(0.82, 0.15, 1.06), sw=(-0.28, 0.95, 0.12), gr=0.42, d=-18, v=0, s=6, h=(0.04, -0.12, -0.11), o=(0, -0.04), fL=(-0.16, 0.34, 0.12), tL=-18, q=1.02, mund=True)),
            (0.215, dict(R=(0.76, 0.36, 1.02), sw=(0.06, 0.98, 0.18), gr=0.15, L=(-0.90, 0.24, 1.18), sh=(-0.42, 0.90, 0.05), d=4, v=12, s=0, h=(0, 0.08, -0.14), o=(0, 0.14), fL=(-0.16, 0.42, 0), tL=0, q=1.03)),
            (0.25, dict(R=(0.72, 0.48, 1.04), sw=(0.24, 0.93, 0.28), gr=-0.14, L=(-0.95, 0.14, 1.20), sh=(-0.50, 0.86, 0.05), d=16, v=20, s=-4, h=(-0.02, 0.16, -0.18), o=(0, 0.26), tR=24, q=0.96)),
            (0.30, dict(R=(0.72, 0.49, 1.03), sw=(0.26, 0.92, 0.29), gr=-0.18, d=18, v=22, h=(-0.02, 0.17, -0.19), o=(0, 0.28), tR=26, q=0.95)),
            (0.38, dict(R=(0.73, 0.46, 1.04), sw=(0.22, 0.93, 0.28), gr=-0.08, d=15, v=19, h=(-0.02, 0.15, -0.17), q=0.97, mund=False)),
            (0.46, dict(R=(0.80, 0.22, 1.08), sw=(-0.05, 0.97, 0.22), gr=0.25, L=(-0.82, 0.38, 1.16), sh=(-0.32, 0.94, 0.05), d=-6, v=8, s=2, h=(0, 0.02, -0.10), o=(0, 0.12), fL=(-0.16, 0.26, 0), tR=0, q=1.0)),
            # Sprung: tief in die Knie, abspringen, den Speer neben dem Kopf nach unten stossen
            (0.525, dict(R=(0.86, 0.16, 1.38), sw=(-0.25, 0.80, 0.55), pR=(0.6, -0.7, -0.5), L=(-0.72, 0.50, 1.14), d=-14, v=15, s=3, h=(0, -0.02, -0.21), q=0.90)),
            (0.60, dict(R=(0.88, 0.16, 1.72), sw=(-0.16, 0.97, 0.10), gr=0.55, L=(-0.70, 0.52, 1.24), d=-16, v=-10, s=5, h=(0, 0, 0), j=0.30, o=(0, 0.16), q=1.08,
                        fR=(0.10, -0.22, 0.08), fL=(-0.12, 0.14, 0.16), tR=38, tL=8, mund=True)),
            (0.655, dict(R=(0.84, 0.26, 1.80), sw=(0.0, 0.99, -0.02), gr=0.42, L=(-0.84, 0.24, 1.14), d=2, v=6, s=0, j=0.22, o=(0, 0.24), q=1.04, fL=(-0.14, 0.30, 0.10), tL=-10)),
            (0.70, dict(R=(0.80, 0.32, 1.78), sw=(0.10, 0.98, -0.10), gr=0.14, L=(-0.95, 0.16, 1.24), sh=(-0.50, 0.86, 0.05), d=7, v=25, s=-4, h=(0, 0.12, -0.21), j=0.0, o=(0, 0.30), q=0.89,
                        fR=(0.16, -0.24, 0), fL=(-0.16, 0.40, 0), tR=22, tL=0)),
            (0.767, dict(R=(0.80, 0.33, 1.77), sw=(0.12, 0.98, -0.08), gr=0.12, d=9, v=26, h=(0, 0.13, -0.20), q=0.94)),
            (0.80, dict(R=(0.86, 0.24, 1.50), sw=(0.45, 0.20, 0.87), gr=-0.10, pR=(0.7, -0.6, 0.0), d=4, v=16, h=(0, 0.10, -0.16), q=0.98, tR=16, mund=False)),
            (0.865, dict(R=(0.82, 0.22, 1.24), sw=(0.0, 0.95, 0.30), gr=0.25, pR=(1.0, -0.3, 0.5), d=0, v=12, h=(0, 0.06, -0.12), tR=8)),
            (0.92, dict(R=(0.80, 0.28, 1.10), sw=(0.04, 0.96, 0.24), pR=(0.4, -0.6, 0.6), L=(-0.82, 0.38, 1.14), sh=(-0.32, 0.94, 0.05), d=-3, v=10, s=0, h=(0, 0.04, -0.10), o=(0, 0.14), fL=(-0.16, 0.26, 0), tR=4)),
            (1.00, dict(R=(0.78, 0.30, 1.02), sw=(0.05, 0.97, 0.22), L=(-0.80, 0.40, 1.12), d=-6, v=6, h=(0, 0.02, -0.07), fR=(0.16, -0.20, 0), fL=(-0.16, 0.18, 0), tR=0, q=1.0, o=(0, 0))),
        ]),
        # Jubel: Sprung mit hochgestossenem Speer, landen, noch einmal recken
        "victory": dict(basis="victory", richtungen=(45, 315), n=14, fps=14, ortho=6.6, wellen=2,
                        start=dict(gr=0.35, wi=(1.0, 0.0, -0.1), pR=(0.3, -0.3, -1.0), pL=(-0.3, -0.3, -1.0), fR=(0.07, 0.02, 0), fL=(-0.07, 0.02, 0), wind=(0, -0.06, 0.04)),
                        keys=[
            (0.00, dict(R=(1.00, 0.10, 1.52), sw=(0.04, -0.05, 0.99), L=(-0.97, 0.14, 1.52), sh=(-0.25, 0.92, 0.30), v=2, h=(0, 0, -0.05), mund=True)),
            (0.15, dict(R=(0.94, 0.20, 1.34), sw=(0.12, 0.02, 0.99), L=(-0.92, 0.24, 1.28), sh=(-0.30, 0.94, 0.10), v=12, h=(0, -0.02, -0.18), q=0.93)),
            (0.27, dict(R=(1.045, 0.02, 1.66), sw=(0.02, -0.08, 0.99), L=(-1.00, 0.08, 1.66), sh=(-0.20, 0.90, 0.38), v=-7, h=(0, 0, 0), j=0.06, q=1.08, tR=34, tL=34)),
            (0.39, dict(j=0.28, v=-9, k=(0, 5, 0), fR=(0.05, -0.10, 0.11), fL=(-0.05, 0.06, 0.05), tR=34, tL=16, q=1.03)),
            (0.51, dict(j=0.05, v=-3, k=(0, 2, 0), fR=(0.07, 0.02, 0.0), fL=(-0.07, 0.02, 0.0), tR=12, tL=12, q=1.04)),
            (0.58, dict(R=(1.00, 0.10, 1.50), sw=(0.06, -0.04, 0.99), L=(-0.96, 0.14, 1.50), j=0.0, v=10, h=(0, 0, -0.18), q=0.91, tR=0, tL=0)),
            (0.74, dict(R=(1.045, 0.03, 1.66), sw=(0.0, -0.08, 0.99), L=(-0.95, 0.18, 1.46), d=12, s=-5, v=-3, h=(0.02, 0, -0.01), q=1.03)),
            (0.87, dict(R=(1.01, 0.09, 1.55), sw=(0.04, -0.06, 0.99), L=(-0.97, 0.14, 1.52), d=4, s=-2, v=2, h=(0, 0, -0.04), q=0.99)),
            (1.00, dict(R=(1.00, 0.10, 1.52), sw=(0.04, -0.05, 0.99), L=(-0.97, 0.14, 1.52), sh=(-0.25, 0.92, 0.30), d=0, s=0, v=2, h=(0, 0, -0.05), q=1.0, k=(0, 0, 0))),
        ]),
        # Besiegt: taumelt, faellt auf den Ruecken, der Speer rutscht durch die Hand und liegt neben ihm
        "death": dict(basis="victory", ortho=8.2, n=9, fps=14, loop=False,
                      start=dict(gr=0.30, wi=(1.0, 0.0, -0.2), pR=(0.3, -0.6, -0.8), pL=(-0.3, -0.6, -0.8), fR=(0.10, -0.05, 0), fL=(-0.10, 0.08, 0), mund=True),
                      keys=[
            (0.00, dict(R=(0.94, 0.24, 1.22), sw=(0.22, 0.06, 0.97), L=(-0.90, 0.24, 1.10), sh=(-0.35, 0.93, 0.05), v=-6, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.97)),
            (0.22, dict(R=(1.03, 0.12, 1.52), sw=(0.18, 0.06, 0.97), gr=0.45, L=(-1.00, 0.12, 1.50), v=-20, d=-14, s=6, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=10, tR=-14, tL=-20, q=1.03)),
            (0.50, dict(R=(1.05, 0.14, 1.55), sw=(0.14, 0.04, 0.98), gr=0.70, v=-16, kipp=48, j=0.20, fL=(-0.10, 0.20, 0.10))),
            (0.74, dict(gr=0.90, v=-6, kipp=84, j=0.47, h=(0, 0, 0), q=0.96, d=-6, k=(8, -16, 0))),
            (0.86, dict(kipp=78, j=0.50, v=-10, q=1.0)),
            (1.00, dict(kipp=84, j=0.47, v=-5, k=(14, -14, 0))),
        ]),
    },    "axeman": {
        "idle": dict(basis="idle", n=8, fps=6, formel=_axt_ruhe),
        "walk": dict(basis="walk", n=12, fps=16, formel=_axt_lauf, wellen=2),
        # 0..0.46 beidhaendiger Rundhieb wie beim Baumfaellen, 0.46..1 Sprung und Spalthieb von oben
        "attack": dict(basis="attack", n=30, fps=16, ortho=7.6, wellen=2, schuss=(0.25, 0.70), spur=((0.170, 0.335), (0.615, 0.725)), spur_s=0.16,
                       start=dict(pR=(0.7, -0.8, -0.5), pL=(-0.6, -0.6, -0.8), la=(0.2, -0.2, -1.0), li=(1.0, 0.2, 0.0), fR=(0.16, -0.16, 0), fL=(-0.16, 0.18, 0),
                                  wind=(0.0, -0.06, 0.04)),
                       keys=[
            (0.00, dict(R=(0.93, 0.16, 1.16), sw=(0.30, -0.06, 0.95), n=(-1, 0, 0), gr=0.12, zw=0.0, L=(-0.70, 0.50, 1.04), d=-6, v=8, h=(0, 0.02, -0.08))),
            (0.045, dict(R=(0.68, 0.64, 1.24), sw=(0.70, 0.02, 0.70), n=(-0.6, 0.1, 0.8), gr=0.24, gl=-0.22, zw=0.7, d=-16, v=5)),
            (0.09, dict(R=(0.42, 0.59, 1.24), sw=(0.92, 0.0, 0.40), n=(-0.3, 0.1, 0.95), gr=0.33, zw=1.0, d=-30, v=2, s=5, h=(0.03, -0.06, -0.10), fL=(-0.16, 0.24, 0.08), tL=-12, q=0.98)),
            (0.165, dict(R=(0.45, 0.58, 1.22), sw=(0.94, -0.02, 0.33), n=(0, 0, 1), d=-54, v=-3, s=7, h=(0.05, -0.10, -0.10), o=(0, -0.05), y=-16, fL=(-0.16, 0.34, 0.12), tL=-18, q=1.03, mund=True)),
            (0.215, dict(R=(0.45, 0.62, 1.14), sw=(0.98, 0.05, 0.14), d=-2, v=12, s=0, h=(0, 0.06, -0.14), o=(0, 0.14), y=2, fL=(-0.16, 0.42, 0), tL=0, q=1.02)),
            (0.25, dict(R=(0.44, 0.65, 1.10), sw=(0.98, 0.14, 0.04), d=34, v=18, s=-4, h=(-0.02, 0.13, -0.17), o=(0, 0.24), y=14, tR=20, q=0.96)),
            (0.30, dict(R=(0.43, 0.66, 1.10), sw=(0.97, 0.17, 0.02), d=50, v=19, h=(-0.02, 0.15, -0.18), o=(0, 0.27), y=22, tR=26, q=0.95, blick=0.95)),
            (0.36, dict(d=52, v=17, y=25, q=0.97, mund=False)),
            (0.44, dict(R=(0.44, 0.62, 1.16), sw=(0.96, 0.06, 0.24), n=(-0.2, 0.4, 0.9), d=16, v=14, s=2, h=(0, 0.04, -0.14), o=(0, 0.14), y=10, fL=(-0.16, 0.28, 0), tR=4, q=0.98, blick=0.8)),
            # Sprung: tief in die Knie, mit beiden Haenden hochreissen, von oben spalten
            (0.525, dict(R=(0.44, 0.60, 1.22), sw=(0.95, 0.0, 0.32), n=(-0.1, 0.9, 0.33), d=-30, v=18, s=4, h=(0, -0.02, -0.24), o=(0, 0.12), y=-8, fR=(0.16, -0.16, 0), tR=0, q=0.89)),
            (0.60, dict(R=(0.44, 0.61, 1.51), sw=(0.82, -0.04, 0.57), d=-38, v=-14, s=6, h=(0, 0, 0), j=0.34, o=(0, 0.18), y=-12, q=1.09, fR=(0.10, -0.24, 0.10), fL=(-0.12, 0.16, 0.18), tR=40, tL=8, mund=True)),
            (0.655, dict(R=(0.42, 0.66, 1.38), sw=(0.90, 0.02, 0.44), d=-8, v=6, s=2, j=0.24, o=(0, 0.26), y=2, q=1.05, fL=(-0.14, 0.32, 0.10), tL=-10)),
            (0.70, dict(R=(0.44, 0.65, 1.25), sw=(0.97, 0.12, 0.18), d=38, v=26, s=-4, h=(0, 0.12, -0.20), j=0.0, o=(0, 0.32), y=20, q=0.88, fR=(0.16, -0.26, 0), fL=(-0.16, 0.42, 0), tR=22, tL=0)),
            (0.767, dict(R=(0.44, 0.65, 1.25), sw=(0.97, 0.13, 0.18), d=40, v=26, y=21, h=(0, 0.13, -0.19), q=0.93)),
            (0.83, dict(R=(0.45, 0.64, 1.22), sw=(0.95, 0.05, 0.30), n=(-0.5, 0.6, 0.5), d=20, v=19, s=0, h=(0, 0.09, -0.17), y=12, q=0.98, tR=12, mund=False)),
            (0.885, dict(R=(0.68, 0.64, 1.28), sw=(0.78, 0.02, 0.60), n=(-0.8, 0.2, 0.4), gr=0.24, zw=0.6, L=(-0.70, 0.52, 1.04), d=8, v=14, h=(0, 0.06, -0.13), y=6)),
            (0.94, dict(R=(0.88, 0.30, 1.19), sw=(0.42, -0.03, 0.90), n=(-1, 0.1, 0.1), gr=0.15, zw=0.0, d=0, v=12, h=(0, 0.04, -0.11), o=(0, 0.10), y=3, fL=(-0.16, 0.24, 0), tR=4)),
            (1.00, dict(R=(0.93, 0.16, 1.16), sw=(0.30, -0.06, 0.95), n=(-1, 0, 0), gr=0.12, L=(-0.70, 0.50, 1.04), d=-6, v=8, h=(0, 0.02, -0.08), fR=(0.16, -0.16, 0), fL=(-0.16, 0.18, 0), tR=0, q=1.0, o=(0, 0), y=0)),
        ]),
        # Jubel: Sprung mit hochgereckter Axt, landen, zweimal die linke Faust ballen
        "victory": dict(basis="victory", richtungen=(45, 315), n=14, fps=14, ortho=6.8, wellen=2,
                        start=dict(gr=0.05, pR=(0.3, -0.3, -1.0), pL=(-0.3, -0.3, -1.0), la=(0.3, 0.9, -0.2), li=(1.0, -0.3, 0.0), fR=(0.07, 0.02, 0), fL=(-0.07, 0.02, 0), wind=(0, -0.05, 0.03)),
                        keys=[
            (0.00, dict(R=(1.00, 0.10, 1.54), sw=(-0.08, -0.05, 0.99), L=(-0.95, 0.18, 1.52), v=2, h=(0, 0, -0.05), mund=True)),
            (0.15, dict(R=(0.94, 0.22, 1.32), sw=(0.10, 0.04, 0.99), L=(-0.80, 0.36, 1.20), v=13, h=(0, -0.02, -0.19), q=0.92)),
            (0.27, dict(R=(1.045, 0.02, 1.66), sw=(-0.12, -0.10, 0.99), L=(-1.00, 0.08, 1.68), v=-7, h=(0, 0, 0), j=0.06, q=1.09, tR=34, tL=34)),
            (0.39, dict(j=0.30, v=-9, k=(0, 5, 0), fR=(0.05, -0.12, 0.13), fL=(-0.05, 0.06, 0.05), tR=36, tL=16, q=1.03)),
            (0.51, dict(j=0.05, v=-3, k=(0, 2, 0), fR=(0.07, 0.02, 0.0), fL=(-0.07, 0.02, 0.0), tR=12, tL=12, q=1.04)),
            (0.58, dict(R=(1.00, 0.10, 1.50), sw=(-0.04, -0.04, 0.99), L=(-0.86, 0.28, 1.34), j=0.0, v=11, h=(0, 0, -0.19), q=0.90, tR=0, tL=0)),
            (0.74, dict(R=(1.03, 0.05, 1.62), sw=(-0.12, -0.08, 0.99), L=(-0.98, 0.14, 1.68), d=-12, s=5, v=-4, h=(-0.02, 0, -0.01), q=1.03)),
            (0.87, dict(R=(1.01, 0.09, 1.56), L=(-0.95, 0.18, 1.52), d=-4, s=2, v=2, h=(0, 0, -0.04), q=0.99)),
            (1.00, dict(R=(1.00, 0.10, 1.54), sw=(-0.08, -0.05, 0.99), L=(-0.95, 0.18, 1.52), d=0, s=0, v=2, h=(0, 0, -0.05), q=1.0, k=(0, 0, 0))),
        ]),
        # Besiegt: taumelt, faellt auf den Ruecken, die Axt kippt nach aussen und liegt flach neben ihm
        "death": dict(basis="victory", ortho=8.2, n=9, fps=14, loop=False,
                      start=dict(gr=0.10, pR=(0.3, -0.6, -0.8), pL=(-0.3, -0.6, -0.8), la=(0.2, 0.3, -1.0), li=(1.0, 0.0, 0.0), fR=(0.10, -0.05, 0), fL=(-0.10, 0.08, 0), mund=True),
                      keys=[
            (0.00, dict(R=(0.94, 0.24, 1.22), sw=(0.24, 0.06, 0.97), n=(-1, 0, 0), L=(-0.86, 0.26, 1.10), v=-6, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.97)),
            (0.22, dict(R=(1.03, 0.12, 1.50), sw=(0.26, 0.02, 0.96), n=(-0.7, 0.7, 0), L=(-1.00, 0.12, 1.50), v=-20, d=-14, s=6, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=10, tR=-14, tL=-20, q=1.03)),
            (0.50, dict(R=(1.08, 0.10, 1.46), sw=(0.26, -0.04, 0.96), n=(0, 1, 0), v=-16, kipp=48, j=0.20, fL=(-0.10, 0.20, 0.10))),
            (0.74, dict(R=(1.09, 0.02, 1.42), sw=(0.26, -0.08, 0.96), v=-6, kipp=84, j=0.47, h=(0, 0, 0), q=0.96, d=-6, k=(8, -16, 0))),
            (0.86, dict(kipp=78, j=0.50, v=-10, q=1.0)),
            (1.00, dict(kipp=84, j=0.47, v=-5, k=(14, -14, 0))),
        ]),
    },
    "shieldbearer": {
        "idle": dict(basis="idle", n=8, fps=6, formel=_schild_ruhe),
        "walk": dict(basis="walk", n=12, fps=15, formel=_schild_lauf, wellen=2),
        # 0..0.46 Schildstoss mit ganzem Gewicht, 0.46..1 Stampfschritt und Hammerschlag von oben
        "attack": dict(basis="attack", n=30, fps=16, ortho=7.0, wellen=2, schuss=(0.25, 0.71), ramme=((0.235, 0.375),), spur=((0.635, 0.745),), spur_s=0.15,
                       start=dict(pR=(0.2, -1.0, -0.5), pL=(-0.9, -0.5, -0.7), sh=(0.0, 1.0, 0.03), fR=(0.17, -0.18, 0), fL=(-0.17, 0.18, 0), wind=(0.0, -0.06, 0.03)),
                       keys=[
            (0.00, dict(R=(0.94, 0.16, 1.20), sw=(0.24, -0.10, 0.96), L=(-0.62, 0.55, 1.08), d=-4, v=8, h=(0, 0.02, -0.08))),
            (0.09, dict(R=(0.93, 0.24, 1.16), sw=(0.26, -0.02, 0.96), L=(-0.69, 0.55, 1.12), d=10, v=14, s=-4, h=(0.02, -0.08, -0.16), o=(0, -0.04), fL=(-0.17, 0.18, 0.04), tL=-10, q=0.95)),
            (0.165, dict(R=(0.92, 0.28, 1.14), sw=(0.28, 0.02, 0.96), L=(-0.70, 0.55, 1.13), d=14, v=15, s=-6, h=(0.03, -0.12, -0.17), o=(0, -0.08), fL=(-0.17, 0.18, 0.08), tL=-14, q=0.93, mund=True)),
            (0.215, dict(R=(0.97, 0.12, 1.14), sw=(0.26, -0.16, 0.95), L=(-0.56, 0.62, 1.18), d=-12, v=16, s=0, h=(0, 0.10, -0.13), o=(0, 0.18), fL=(-0.17, 0.44, 0), tL=0, tR=16, q=1.05)),
            (0.25, dict(R=(0.98, 0.10, 1.12), sw=(0.26, -0.22, 0.94), L=(-0.46, 0.70, 1.26), d=-32, v=20, s=4, h=(-0.02, 0.20, -0.16), o=(0, 0.32), tR=30, q=0.97)),
            (0.31, dict(L=(-0.46, 0.69, 1.24), d=-34, v=19, h=(-0.02, 0.21, -0.17), o=(0, 0.35), tR=32, q=0.96)),
            (0.39, dict(R=(0.96, 0.12, 1.14), sw=(0.26, -0.16, 0.95), L=(-0.54, 0.62, 1.16), d=-22, v=15, s=2, h=(0, 0.14, -0.13), o=(0, 0.30), tR=22, q=0.99, mund=False)),
            # Stampfschritt: Kolben weit hinter den Kopf, linkes Knie hoch, mit dem Tritt niederschmettern
            (0.49, dict(R=(0.92, 0.16, 1.48), sw=(0.24, -0.20, 0.95), pR=(0.4, -1.0, -0.3), L=(-0.66, 0.58, 1.12), d=-14, v=6, s=4, h=(0.03, 0.0, -0.10), o=(0, 0.20), fL=(-0.17, 0.30, 0.06), tR=4, tL=6)),
            (0.575, dict(R=(0.92, 0.18, 1.82), sw=(0.12, -0.36, 0.92), L=(-0.68, 0.59, 1.15), d=-22, v=-10, s=9, h=(0.08, -0.06, -0.03), o=(0, 0.18), fL=(-0.16, 0.34, 0.27), tR=0, tL=14, q=1.06, mund=True)),
            (0.625, dict(R=(0.90, 0.24, 1.83), sw=(0.12, -0.28, 0.95), d=-18, v=-8, s=8, h=(0.07, -0.02, 0.0), o=(0, 0.21), fL=(-0.16, 0.42, 0.25), tL=4, q=1.08)),
            (0.67, dict(R=(0.76, 0.44, 1.60), sw=(0.12, 0.66, 0.74), pR=(0.6, -0.8, 0.8), L=(-0.70, 0.56, 1.19), d=4, v=12, s=0, h=(0.01, 0.10, -0.08), o=(0, 0.29), fL=(-0.17, 0.44, 0.08), tR=14, tL=0, q=1.02)),
            (0.71, dict(R=(0.68, 0.46, 1.14), sw=(0.04, 0.97, 0.24), pR=(0.5, -0.6, 0.9), n=(-1, 0, 0), L=(-0.76, 0.50, 1.24), sh=(-0.30, 0.95, 0.03), d=20, k=(10, 0, 0), v=30, s=-4, h=(0, 0.15, -0.22), o=(0, 0.34), fL=(-0.17, 0.44, 0), tR=24, q=0.88)),
            (0.77, dict(R=(0.68, 0.46, 1.12), sw=(0.04, 0.97, 0.24), d=22, v=31, h=(0, 0.16, -0.21), q=0.94)),
            (0.84, dict(R=(0.74, 0.42, 1.16), sw=(0.12, 0.86, 0.50), d=17, v=24, s=-2, h=(0, 0.12, -0.17), o=(0, 0.28), tR=16, q=0.98, mund=False)),
            (0.92, dict(R=(0.86, 0.34, 1.24), sw=(0.20, 0.40, 0.89), pR=(0.2, -1.0, -0.5), L=(-0.72, 0.44, 1.08), sh=(-0.08, 1.0, 0.03), d=3, k=(0, 0, 0), v=14, s=0, h=(0, 0.06, -0.12), o=(0, 0.12), fL=(-0.17, 0.27, 0.02), tR=6)),
            (1.00, dict(R=(0.94, 0.16, 1.20), sw=(0.24, -0.10, 0.96), L=(-0.62, 0.55, 1.08), sh=(0.0, 1.0, 0.03), d=-4, v=8, h=(0, 0.02, -0.08), fR=(0.17, -0.18, 0), fL=(-0.17, 0.18, 0), tR=0, tL=0, q=1.0, o=(0, 0))),
        ]),
        # Jubel: Kolben in den Himmel, einmal gegen den Schild schlagen, mit einem Sprung wieder hochreissen
        "victory": dict(basis="victory", richtungen=(45, 315), n=16, fps=14, ortho=6.4, wellen=2,
                        start=dict(pR=(0.3, -0.3, -1.0), pL=(-0.5, -0.6, -1.0), fR=(0.08, 0.0, 0), fL=(-0.08, 0.02, 0), wind=(0, -0.05, 0.08)),
                        keys=[
            (0.00, dict(R=(1.05, 0.06, 1.62), sw=(0.03, -0.06, 0.99), L=(-0.95, 0.24, 1.10), sh=(-0.25, 0.96, 0.10), v=2, h=(0, 0, -0.05), mund=True)),
            (0.12, dict(R=(1.00, 0.24, 1.44), sw=(0.10, 0.10, 0.99), L=(-0.84, 0.40, 1.12), sh=(-0.05, 0.99, 0.08), d=-10, v=5, h=(0, -0.02, -0.09), q=0.97)),
            (0.22, dict(R=(0.66, 0.63, 1.30), sw=(-0.50, 0.78, 0.37), L=(-0.65, 0.60, 1.15), sh=(0.22, 0.97, 0.05), d=16, v=11, h=(0, 0.03, -0.12), q=0.96)),
            (0.29, dict(R=(0.86, 0.40, 1.34), sw=(0.02, 0.44, 0.90), L=(-0.70, 0.56, 1.14), d=2, v=10, h=(0, 0.0, -0.13), q=0.97)),
            (0.40, dict(R=(1.00, 0.18, 1.36), sw=(0.12, 0.02, 0.99), L=(-0.82, 0.44, 1.11), sh=(-0.22, 0.97, 0.08), d=-3, v=13, h=(0, -0.02, -0.20), q=0.91, mund=False)),
            (0.50, dict(R=(1.05, 0.05, 1.68), sw=(0.0, -0.08, 0.99), L=(-0.98, 0.26, 1.15), sh=(-0.30, 0.95, 0.12), d=0, v=-7, h=(0, 0, 0), j=0.06, q=1.08, tR=34, tL=34, mund=True)),
            (0.60, dict(j=0.24, v=-9, k=(0, 5, 0), fR=(0.06, -0.10, 0.10), fL=(-0.06, 0.06, 0.04), tR=32, tL=16, q=1.03)),
            (0.70, dict(j=0.05, v=-3, k=(0, 2, 0), fR=(0.08, 0.0, 0.0), fL=(-0.08, 0.02, 0.0), tR=12, tL=12, q=1.04)),
            (0.77, dict(R=(1.03, 0.10, 1.54), sw=(0.05, -0.04, 0.99), L=(-0.93, 0.26, 1.06), sh=(-0.25, 0.96, 0.10), j=0.0, v=11, h=(0, 0, -0.20), q=0.89, tR=0, tL=0)),
            (0.88, dict(R=(1.05, 0.06, 1.66), sw=(0.02, -0.08, 0.99), L=(-0.95, 0.24, 1.14), d=8, s=-4, v=-2, h=(0.02, 0, -0.02), q=1.03)),
            (1.00, dict(R=(1.05, 0.06, 1.62), sw=(0.03, -0.06, 0.99), L=(-0.95, 0.24, 1.10), sh=(-0.25, 0.96, 0.10), d=0, s=0, v=2, h=(0, 0, -0.05), q=1.0, k=(0, 0, 0))),
        ]),
        # Besiegt: taumelt, faellt auf den Ruecken, der Schild deckt sie halb zu, der Kolben liegt neben ihr
        "death": dict(basis="victory", ortho=8.0, n=9, fps=14, loop=False,
                      start=dict(pR=(0.2, -1.0, 0.1), pL=(-0.5, -0.6, -0.8), fR=(0.10, -0.05, 0), fL=(-0.10, 0.08, 0), mund=True),
                      keys=[
            (0.00, dict(R=(0.95, 0.22, 1.22), sw=(0.26, 0.06, 0.96), L=(-0.82, 0.36, 1.06), sh=(-0.22, 0.97, 0.05), v=-6, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.97)),
            (0.22, dict(R=(1.03, 0.12, 1.52), sw=(0.30, 0.04, 0.95), L=(-0.96, 0.28, 1.06), v=-20, d=-14, s=6, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=10, tR=-14, tL=-20, q=1.03)),
            (0.50, dict(R=(1.06, 0.12, 1.50), sw=(0.40, 0.02, 0.92), L=(-0.90, 0.38, 1.05), sh=(-0.10, 0.99, 0.05), v=-16, kipp=48, j=0.22, fL=(-0.10, 0.20, 0.10))),
            (0.74, dict(R=(1.08, 0.06, 1.44), sw=(0.45, -0.04, 0.89), L=(-0.80, 0.44, 1.10), v=-6, kipp=84, j=0.52, h=(0, 0, 0), q=0.96, d=-6, k=(8, -16, 0))),
            (0.86, dict(kipp=78, j=0.55, v=-10, q=1.0)),
            (1.00, dict(kipp=84, j=0.52, v=-5, k=(14, -14, 0))),
        ]),
    },
    "healer": {
        "idle": dict(basis="idle", n=8, fps=6, formel=_heil_ruhe),
        "walk": dict(basis="walk", n=12, fps=14, formel=_heil_lauf, wellen=2),
        # 0..0.52 Lichtwurf: Stab weit nach hinten, grosser Bogen ueber den Kopf, die Spitze zeigt aufs Ziel
        # 0.52..1 Segen: Trank schwungvoll von unten in die Hoehe, der Stab steht derweil am Boden
        "attack": dict(basis="attack", n=30, fps=16, ortho=7.2, wellen=2, schuss=(0.3334, 0.7667), heil=True, spur=((0.225, 0.335),), spur_s=0.14,
                       licht=(("stab", 0.10, 0.3334, 0.56, 0.62), ("flasche", 0.60, 0.7667, 0.98, 0.50)),
                       start=dict(pR=(0.4, -1.0, -0.4), pL=(-0.8, -0.6, -0.5), fR=(0.05, -0.10, 0), fL=(-0.05, 0.12, 0), wind=(0, -0.04, 0.02)),
                       keys=[
            (0.00, dict(R=(0.95, 0.20, 0.92), sw=(0.28, -0.12, 0.95), gr=0.10, L=(-0.80, 0.42, 0.98), v=3, h=(0, 0, -0.05))),
            (0.10, dict(R=(0.98, 0.02, 1.10), sw=(0.38, -0.28, 0.88), L=(-0.68, 0.60, 1.14), fl=(0.12, -0.25, 0.96), d=-16, v=5, s=4, h=(0.04, -0.05, -0.12), q=0.96, gr=0.04)),
            (0.20, dict(R=(0.96, -0.14, 1.46), sw=(0.44, -0.46, 0.77), L=(-0.60, 0.66, 1.26), fl=(0.14, -0.32, 0.94), d=-26, v=-8, s=4, h=(0.06, -0.08, -0.02), fL=(-0.05, 0.20, 0.10), tL=8, q=1.04, mund=True)),
            (0.262, dict(R=(0.94, 0.20, 1.62), sw=(0.30, 0.02, 0.95), d=-6, v=0, s=4, h=(0.03, 0.02, -0.03), o=(0, 0.06), fL=(-0.05, 0.22, 0.03), tL=0, tR=8, L=(-0.76, 0.46, 1.14))),
            (0.300, dict(R=(1.00, 0.36, 1.34), sw=(0.50, 0.66, 0.56), gr=-0.10, d=12, v=6)),      # aussen herum: der Ring laeuft nie vor dem Gesicht
            (0.3334, dict(R=(0.80, 0.58, 1.12), sw=(0.10, 0.99, 0.08), pR=(0.8, -0.6, -0.2), L=(-0.90, 0.06, 1.02), fl=(0.18, 0.14, 0.97), d=24, v=11, s=-3, k=(2, 12, 0), h=(0, 0.13, -0.13), o=(0, 0.14), fL=(-0.05, 0.34, 0), tR=24, q=0.96)),
            (0.42, dict(R=(0.80, 0.59, 1.14), sw=(0.10, 0.98, 0.13), d=25, v=10, h=(0, 0.13, -0.12), o=(0, 0.14), tR=22, q=1.0)),
            (0.46, dict(R=(0.92, 0.50, 1.12), sw=(0.45, 0.85, 0.27), d=21, v=10)),
            (0.50, dict(R=(0.98, 0.38, 1.10), sw=(0.55, 0.55, 0.63), pR=(0.4, -1.0, -0.4), L=(-0.90, 0.12, 0.96), d=14, v=9, s=0, k=(0, 4, 0), h=(0, 0.08, -0.08), o=(0, 0.10), tR=10, mund=False, gr=-0.08)),
            (0.55, dict(R=(1.00, 0.28, 1.02), sw=(0.40, 0.18, 0.90), gr=0.02)),
            (0.60, dict(R=(0.95, 0.24, 0.90), sw=(0.27, -0.02, 0.96), L=(-0.92, 0.0, 0.88), fl=(0.16, -0.24, 0.96), k=(0, 0, 0), d=12, v=12, s=-4, h=(-0.02, 0.0, -0.17), o=(0, 0.04), fL=(-0.05, 0.20, 0), tR=0, q=0.95, gr=0.10)),
            (0.68, dict(R=(0.95, 0.24, 0.98), L=(-0.92, 0.42, 1.26), fl=(0.34, 0.20, 0.92), pL=(-0.6, -0.4, -0.9), d=-8, v=2, s=2, h=(0, 0.05, -0.04), q=1.03, mund=True)),
            (0.7667, dict(R=(0.95, 0.20, 1.02), sw=(0.27, -0.06, 0.96), L=(-1.02, 0.06, 1.76), fl=(0.56, -0.06, 0.83), pL=(-0.4, -0.3, -1.0), d=-20, v=-9, s=6, k=(-4, 8, 0), h=(0.02, 0.05, 0.02), tR=18, tL=14, q=1.05)),
            (0.85, dict(L=(-1.02, 0.08, 1.73), fl=(0.50, -0.02, 0.86), v=-8, h=(0.02, 0.04, 0.0), tR=12, tL=8, q=1.02)),
            (0.93, dict(R=(0.95, 0.20, 0.95), L=(-0.92, 0.36, 1.30), fl=(0.24, -0.18, 0.95), pL=(-0.7, -0.6, -0.6), d=-7, v=2, s=1, k=(0, 0, 0), h=(0, 0, -0.07), o=(0, 0), fL=(-0.05, 0.14, 0), tR=0, tL=0, q=0.98, mund=False)),
            (1.00, dict(R=(0.95, 0.20, 0.92), sw=(0.28, -0.12, 0.95), L=(-0.80, 0.42, 0.98), fl=(0.10, -0.12, 0.98), d=0, v=3, s=0, h=(0, 0, -0.05), fL=(-0.05, 0.12, 0), q=1.0)),
        ]),
        # Jubel: Stab und Trank in die Hoehe, ein froher Sprung, dann wiegt sie sich
        "victory": dict(basis="victory", richtungen=(45, 315), n=16, fps=13, ortho=6.8, wellen=2, licht=(("stab", 0.34, 0.52, 0.86, 0.50),),
                        start=dict(pR=(0.6, -0.4, -0.8), pL=(-0.8, -0.4, -0.7), fR=(0.05, 0.0, 0), fL=(-0.05, 0.02, 0), wind=(0, -0.03, 0.04), gr=0.10),
                        keys=[
            (0.00, dict(R=(0.96, 0.10, 1.56), sw=(0.26, -0.12, 0.96), L=(-1.02, 0.12, 1.54), fl=(0.50, -0.08, 0.86), v=-2, h=(0, 0, -0.04), k=(0, 4, 0), mund=True)),
            (0.16, dict(R=(0.98, 0.16, 1.26), sw=(0.28, -0.06, 0.96), L=(-0.96, 0.28, 1.22), fl=(0.24, -0.20, 0.95), v=6, h=(0, -0.02, -0.12), q=0.97, k=(0, 0, 0))),
            (0.30, dict(R=(0.98, 0.22, 1.12), L=(-0.90, 0.32, 1.06), fl=(0.18, -0.04, 0.98), v=11, h=(0, -0.03, -0.21), q=0.91, mund=False)),
            (0.44, dict(R=(1.00, 0.10, 1.78), sw=(0.24, -0.16, 0.96), L=(-1.00, 0.06, 1.78), fl=(0.56, 0.10, 0.82), v=-7, h=(0, 0, 0.02), j=0.10, q=1.07, k=(0, 9, 0), tR=30, tL=30, mund=True)),
            (0.54, dict(j=0.24, v=-9, fR=(0.04, -0.12, 0.12), fL=(-0.04, 0.04, 0.05), tR=34, tL=20, q=1.03)),
            (0.65, dict(R=(0.95, 0.06, 1.76), L=(-1.02, 0.08, 1.72), fl=(0.54, -0.06, 0.84), j=0.05, v=-4, fR=(0.05, 0.0, 0), fL=(-0.05, 0.02, 0), tR=14, tL=14)),
            (0.73, dict(R=(0.97, 0.14, 1.44), sw=(0.27, -0.08, 0.96), L=(-1.00, 0.18, 1.48), fl=(0.36, -0.10, 0.93), j=0.0, v=8, h=(0, 0, -0.17), q=0.92, tR=0, tL=0, k=(0, 2, 0))),
            (0.87, dict(R=(0.96, 0.08, 1.64), sw=(0.25, -0.14, 0.96), L=(-1.02, 0.10, 1.62), fl=(0.54, 0.0, 0.84), d=8, s=-4, v=-4, h=(-0.02, 0, -0.01), q=1.02, k=(6, 6, 0))),
            (1.00, dict(R=(0.96, 0.10, 1.56), sw=(0.26, -0.12, 0.96), L=(-1.02, 0.12, 1.54), fl=(0.50, -0.08, 0.86), d=0, s=0, v=-2, h=(0, 0, -0.04), q=1.0, k=(0, 4, 0))),
        ]),
        # Besiegt: taumelt, faellt auf den Ruecken, Stab und Flasche liegen neben ihr
        "death": dict(basis="victory", ortho=8.0, n=9, fps=14, loop=False,
                      start=dict(pR=(0.4, -1.0, 0.0), pL=(-0.6, -0.6, -0.6), fR=(0.06, -0.05, 0), fL=(-0.06, 0.08, 0), gr=0.10, mund=True),
                      keys=[
            (0.00, dict(R=(0.96, 0.22, 1.10), sw=(0.30, 0.04, 0.95), L=(-0.86, 0.34, 1.06), fl=(0.24, -0.16, 0.95), v=-6, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.97)),
            (0.22, dict(R=(1.02, 0.06, 1.36), sw=(0.34, 0.02, 0.94), L=(-1.00, 0.16, 1.30), fl=(0.20, 0.20, 0.96), v=-20, d=-12, s=6, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=10, tR=-14, tL=-20, q=1.03)),
            (0.50, dict(R=(1.05, 0.04, 1.40), sw=(0.42, 0.0, 0.91), L=(-1.04, 0.16, 1.30), fl=(0.15, 0.20, 0.97), v=-16, kipp=48, j=0.24, fL=(-0.06, 0.20, 0.10))),
            (0.74, dict(R=(1.08, 0.0, 1.30), sw=(0.46, -0.02, 0.89), L=(-1.06, 0.08, 1.24), fl=(0.10, 0.20, 0.97), v=-6, kipp=84, j=0.54, h=(0, 0, 0), q=0.96, d=-5, k=(8, -14, 0))),
            (0.86, dict(kipp=78, j=0.57, v=-10, q=1.0)),
            (1.00, dict(kipp=84, j=0.54, v=-5, k=(14, -12, 0))),
        ]),
    },
    "archangel": {
        "idle": dict(basis="idle", n=8, fps=6, ortho=7.6, formel=_engel_ruhe, flackern=1, segen=(0.5,)),
        "walk": dict(basis="walk", n=12, fps=14, ortho=7.6, formel=_engel_flug, segen=(0.25,)),
        # 0..0.45 Himmelsschlag: duckt sich, ein Fluegelschlag traegt sie hoch, das Schwert faehrt von oben herab
        # 0.45..1 Feuerkreis: das Schwert schwingt ueber die Schulter nach hinten, die linke Hand reckt das heilige Feuer (Heil-Licht), dann zieht sie von unten durch und steigt auf
        "attack": dict(basis="attack", n=32, fps=16, ortho=9.6, flackern=4, schuss=(0.3125, 0.7813), flamme=True, ab=("klinge", "klinge"), segen=(0.5938,),
                       spur=((0.225, 0.325), (0.675, 0.815)), spur_s=0.12, licht=(("boden", 0.26, 0.3125, 0.56, 1.15), ("feuer", 0.46, 0.5938, 0.76, 0.60)),
                       start=dict(n=(-1, 0, 0), pc=(0, 0, 1), pR=(0.2, -1.0, -0.6), pL=(-0.6, -0.7, -0.7), fR=(0.10, -0.12, 0), fL=(-0.10, 0.14, 0), wind=(0, -0.05, 0.0)),
                       keys=[
            (0.00, dict(R=(0.89, 0.31, 1.32), sw=(0.32, 0.04, 0.95), L=(-0.80, 0.40, 1.02), d=-8, v=5, h=(0, 0.02, -0.05), fo=(18, -4, 1.0), fu=(24, 0, 1.0))),
            (0.09, dict(R=(0.97, 0.14, 1.58), sw=(0.46, -0.32, 0.83), L=(-0.82, 0.36, 1.00), d=-12, v=13, s=3, h=(0, -0.02, -0.21), q=0.92, fo=(40, 7, 0.88), fu=(40, 14, 0.9), k=(0, 4, 0))),
            (0.19, dict(R=(0.92, 0.10, 1.84), sw=(0.50, -0.50, 0.71), L=(-0.90, 0.22, 1.20), d=-16, v=-13, s=5, h=(0, 0, 0), j=0.50, q=1.06, fR=(0.08, -0.24, 0.14), tR=46, fL=(-0.08, 0.08, 0.08), tL=26,
                        fo=(6, -58, 1.0), fu=(12, -30, 1.0), mund=True)),
            (0.255, dict(R=(1.00, 0.34, 1.54), sw=(0.60, 0.36, 0.71), L=(-0.92, 0.12, 1.14), d=-2, v=6, s=1, j=0.44, q=1.03, fo=(14, -34, 1.0), fu=(20, -14, 1.0))),
            (0.3125, dict(R=(0.75, 0.54, 1.04), sw=(0.0, 0.99, 0.04), n=(-0.96, -0.08, 0.10), pR=(0.8, -0.3, 0.5), L=(-0.95, 0.22, 1.06), d=16, v=19, s=-4, h=(0, 0.12, -0.20), j=0.0, q=0.91, fR=(0.12, -0.22, 0), tR=20,
                          fL=(-0.12, 0.34, 0), tL=0, fo=(40, -15, 1.0), fu=(37, 8, 1.0), k=(0, 0, 0), fg=0.85)),
            (0.39, dict(R=(0.75, 0.54, 1.05), sw=(0.01, 0.99, 0.06), d=17, v=17, h=(0, 0.12, -0.17), q=0.98, tR=18, fo=(30, -10, 1.0), fu=(28, 0, 1.0), mund=False)),
            (0.45, dict(R=(0.84, 0.42, 1.30), sw=(0.42, 0.60, 0.68), n=(-1, 0, 0), pR=(0.2, -1.0, -0.6), L=(-0.93, 0.26, 1.12), d=8, v=15, s=0, h=(0, 0.07, -0.10), tR=8, fL=(-0.11, 0.28, 0), q=1.0, fg=1.0)),
            (0.52, dict(R=(0.91, 0.16, 1.36), sw=(0.50, -0.12, 0.86), L=(-0.88, 0.32, 1.36), d=-12, v=6, s=2, h=(0, 0.01, -0.08), fo=(32, 0, 0.97), fu=(32, 6, 1.0), tR=0, fg=1.2)),
            (0.5938, dict(R=(0.95, -0.06, 1.18), sw=(0.80, -0.46, 0.34), L=(-0.86, 0.34, 1.62), fl=(-0.06, 0.10, 0.99), pL=(-0.8, -0.3, -0.8), d=-22, v=0, s=4, k=(4, 6, 0), h=(0, -0.02, -0.07), fL=(-0.10, 0.22, 0),
                          fo=(36, 3, 0.94), fu=(36, 11, 0.95), fg=1.55, mund=True)),
            (0.665, dict(R=(0.97, -0.02, 0.98), sw=(0.88, -0.38, -0.24), L=(-0.96, 0.30, 1.34), fl=(-0.18, 0.24, 0.95), pL=(-0.7, -0.6, -0.7), d=-20, v=13, s=5, k=(2, 3, 0), h=(0, 0.03, -0.21), q=0.92,
                         fo=(43, 0, 0.88), fu=(41, 15, 0.9), fg=1.1)),
            (0.725, dict(R=(0.92, 0.38, 0.95), sw=(0.70, 0.60, -0.24), L=(-0.96, 0.24, 1.14), d=2, v=9, s=1, h=(0, 0.05, -0.08), j=0.06, q=1.0, fo=(20, -28, 1.0), fu=(24, -8, 1.0), tR=16)),
            (0.7813, dict(R=(0.98, 0.42, 1.22), sw=(0.66, 0.74, 0.12), L=(-0.97, 0.20, 1.08), d=22, v=-1, s=-3, k=(0, 4, 0), h=(0, 0.05, 0), j=0.27, q=1.06, fR=(0.08, -0.22, 0.12), tR=46, fL=(-0.08, 0.10, 0.06), tL=28,
                          fo=(5, -58, 1.0), fu=(10, -30, 1.0))),
            (0.835, dict(R=(1.04, 0.24, 1.58), sw=(0.70, 0.20, 0.68), d=10, v=-7, j=0.36, q=1.03, fo=(8, -50, 1.0), fu=(14, -24, 1.0))),
            (0.91, dict(R=(0.96, 0.24, 1.52), sw=(0.42, 0.00, 0.91), L=(-0.86, 0.26, 1.04), d=-4, v=4, s=0, j=0.12, h=(0, 0.03, -0.03), fR=(0.10, -0.15, 0.03), tR=20, fL=(-0.10, 0.13, 0.0), tL=12, q=1.0,
                        fo=(20, -18, 1.0), fu=(24, -6, 1.0), mund=False)),
            (0.96, dict(R=(0.90, 0.30, 1.36), j=0.0, h=(0, 0.02, -0.12), v=9, q=0.95, fR=(0.10, -0.12, 0), tR=0, fL=(-0.10, 0.14, 0), tL=0, fo=(24, 2, 1.0), fu=(28, 4, 1.0))),
            (1.00, dict(R=(0.89, 0.31, 1.32), sw=(0.32, 0.04, 0.95), L=(-0.80, 0.40, 1.02), fl=(-0.20, 0.30, 0.93), d=-8, v=5, k=(0, 0, 0), h=(0, 0.02, -0.05), q=1.0, fo=(18, -4, 1.0), fu=(24, 0, 1.0), fg=1.0)),
        ]),
        "victory": dict(basis="victory", richtungen=(45, 315), n=16, fps=12, ortho=9.6, formel=_engel_jubel, flackern=3),
        # Besiegt: der Treffer reisst sie zurueck, dann sinkt sie auf die Knie, die Fluegel haengen herab, das Feuer erlischt. Ein Sturz auf den Ruecken wuerde die Fluegel in den Boden druecken.
        "death": dict(basis="victory", ortho=9.0, n=12, fps=14, loop=False, flackern=2,
                      start=dict(n=(-1, 0, 0), pc=(0, 0, 1), pR=(0.4, -1.0, 0.0), pL=(-0.6, -0.8, -0.3), fR=(0.06, -0.05, 0), fL=(-0.06, 0.08, 0)),
                      keys=[
            (0.00, dict(R=(0.92, 0.26, 1.16), sw=(0.34, 0.12, 0.93), L=(-0.86, 0.32, 1.06), v=-6, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.97, fo=(16, -12, 1.0), fu=(22, -6, 1.0))),
            (0.20, dict(R=(1.00, 0.10, 1.40), sw=(0.56, 0.06, 0.83), L=(-1.06, 0.20, 1.36), v=-20, d=-12, s=5, h=(0, -0.12, -0.06), k=(0, 12, 0), tR=-10, fL=(-0.06, 0.14, 0.02), tL=-14, q=1.03, fo=(6, 8, 1.0), fu=(12, 6, 1.0), fg=1.2, mund=True)),
            (0.42, dict(R=(0.92, 0.32, 1.12), sw=(0.60, 0.52, 0.60), L=(-0.90, 0.28, 1.04), v=6, d=-4, s=3, h=(0, 0.02, -0.24), k=(0, -4, 0), tR=30, fR=(0.02, -0.20, 0), fL=(-0.02, -0.10, 0), tL=20, q=0.98, fo=(20, -26, 0.85), fu=(26, -14, 0.9), fg=0.7, sg=0.75)),
            (0.62, dict(R=(0.90, 0.32, 0.90), sw=(0.30, 0.90, 0.30), L=(-0.84, 0.34, 0.82), v=20, d=2, s=0, h=(0, 0.10, -0.42), k=(0, -8, 0), tR=62, fR=(0.0, -0.36, 0), tL=62, fL=(0.0, -0.32, 0), q=0.93, fo=(30, -50, 0.62), fu=(34, -22, 0.7), fg=0.3, sg=0.35)),
            (0.78, dict(R=(0.90, 0.32, 0.90), sw=(0.30, 0.90, 0.32), L=(-0.84, 0.34, 0.80), v=17, h=(0, 0.10, -0.39), k=(0, -9, 2), q=1.01, fo=(42, -50, 0.56), fu=(37, -26, 0.6), fg=0.0, sg=0.0, mund=False)),
            (1.00, dict(v=22, h=(0, 0.10, -0.41), k=(-4, -6, 4), q=0.99, sw=(0.30, 0.90, 0.35), fo=(46, -53, 0.52), fu=(40, -28, 0.55), L=(-0.84, 0.36, 0.79))),
        ]),
    },
    "mage": {
        "idle": dict(basis="idle", n=8, fps=6, formel=_mag_ruhe),
        "walk": dict(basis="walk", n=12, fps=14, formel=_mag_lauf, wellen=2),
        # 0..0.5 Sternenstoss: Stab hoch ueber die Schulter, dann mit Wucht auf den Boden; Ringe laufen aus, der Stern schiesst aus dem Kristall
        # 0.5..1 Buchzauber: er holt das Buch zu sich, schwingt es wirbelnd seitlich hoch (vor der Brust waere es von hinten verdeckt), der Stern kommt aus den Seiten
        "attack": dict(basis="attack", n=32, fps=16, ortho=7.4, wellen=2, schuss=(0.3125, 0.7813), stern=True,
                       licht=(("stab", 0.12, 0.3125, 0.50, 0.58), ("buch", 0.60, 0.7813, 0.97, 0.58), ("boden", 0.28, 0.3125, 0.54, 1.05)),
                       start=dict(pR=(0.4, -1.0, -0.4), pL=(-0.8, -0.6, -0.5), fR=(0.05, -0.10, 0), fL=(-0.05, 0.12, 0), wind=(0, -0.04, 0.02)),
                       keys=[
            (0.00, dict(R=(0.93, 0.18, 0.93), sw=(0.20, -0.02, 0.98), gr=0.10, L=(-0.80, 0.42, 0.98), v=3, h=(0, 0, -0.05))),
            (0.09, dict(R=(0.93, 0.22, 0.98), sw=(0.22, 0.02, 0.97), gr=0.06, L=(-0.78, 0.44, 0.92), v=9, d=6, h=(0, 0.0, -0.13), q=0.95, bh=-0.04, k=(0, 4, 0))),
            (0.20, dict(R=(0.98, 0.10, 1.55), sw=(0.24, -0.20, 0.95), gr=0.0, L=(-0.84, 0.36, 1.22), bh=0.10, d=-12, v=-9, s=3, k=(0, -4, 0), h=(0.02, -0.05, 0.0), fL=(-0.05, 0.22, 0.12), tL=10, tR=6, q=1.05, mund=True)),
            (0.255, dict(R=(0.97, 0.18, 1.56), sw=(0.23, -0.08, 0.97), d=-6, v=-4, h=(0.02, 0.0, 0.0), fL=(-0.05, 0.28, 0.08))),
            (0.3125, dict(R=(0.97, 0.38, 0.85), sw=(0.24, 0.04, 0.97), gr=0.07, L=(-0.90, 0.24, 1.10), bh=-0.02, bd=0, d=10, v=15, s=-2, k=(0, 9, 0), h=(0, 0.08, -0.17), fL=(-0.05, 0.32, 0), tL=0, tR=14, q=0.93, ba=0.10)),
            (0.37, dict(R=(0.97, 0.38, 0.86), sw=(0.24, 0.08, 0.97), v=13, h=(0, 0.08, -0.13), q=1.01, bh=0.05)),
            (0.45, dict(R=(0.97, 0.37, 0.87), v=11, h=(0, 0.07, -0.10), tR=10, q=1.0)),
            (0.52, dict(R=(0.96, 0.35, 0.87), sw=(0.23, 0.04, 0.97), gr=0.05, L=(-0.84, 0.28, 0.98), d=12, v=8, k=(0, 2, 0), h=(0, 0.04, -0.09), tR=6, mund=False, ba=0.04)),
            (0.60, dict(R=(0.93, 0.32, 0.86), sw=(0.16, 0.0, 0.98), gr=0.07, L=(-0.72, 0.52, 1.00), fl=(-0.20, 0.22, 0.95), li=(-0.78, 0.62, 0.0), bh=0.0, bd=40, d=-14, v=11, s=4, h=(-0.02, -0.02, -0.14), fL=(-0.05, 0.26, 0), tR=0, q=0.96)),
            (0.69, dict(R=(0.93, 0.26, 0.93), L=(-0.96, 0.24, 1.36), fl=(-0.18, 0.34, 0.92), li=(-0.90, 0.28, 0.20), bh=0.13, bd=230, d=4, v=-6, s=0, k=(0, 2, 0), h=(0, 0.02, -0.02), q=1.04, mund=True)),
            (0.7813, dict(R=(0.94, 0.20, 0.90), sw=(0.20, -0.04, 0.98), gr=0.10, L=(-1.02, 0.06, 1.42), fl=(-0.28, 0.76, 0.60), li=(-0.90, -0.20, 0.32), pL=(-0.5, -0.4, -0.9), bh=0.04, bd=360, d=14, v=10, s=-5, k=(0, 7, 0), h=(0, 0.11, -0.11), fL=(-0.05, 0.36, 0), tR=15, q=0.97, ba=0.08)),
            (0.86, dict(L=(-1.02, 0.07, 1.44), v=9, bh=0.08, h=(0, 0.11, -0.10), tR=13, q=1.0)),
            (0.93, dict(R=(0.93, 0.20, 0.92), L=(-0.90, 0.30, 1.22), fl=(-0.20, 0.46, 0.86), li=(-0.85, 0.36, 0.15), pL=(-0.8, -0.5, -0.6), bh=0.04, d=6, v=4, s=0, k=(0, 2, 0), h=(0, 0.04, -0.07), fL=(-0.05, 0.20, 0), tR=6, mund=False, ba=0.02)),
            (1.00, dict(R=(0.93, 0.18, 0.93), sw=(0.20, -0.02, 0.98), L=(-0.80, 0.42, 0.98), fl=(-0.20, 0.30, 0.93), li=(-0.80, 0.60, 0.0), bh=0.0, d=0, v=3, k=(0, 0, 0), h=(0, 0, -0.05), fL=(-0.05, 0.12, 0), tR=0, q=1.0, ba=0.0)),
        ]),
        # Jubel: reckt den Stab in die Hoehe, der Kristall strahlt, das Buch wirbelt ueber der erhobenen Hand
        "victory": dict(basis="victory", richtungen=(45, 315), n=16, fps=12, ortho=7.4, wellen=2, licht=(("stab", 0.30, 0.50, 0.90, 0.66),),
                        start=dict(pR=(0.6, -0.4, -0.8), pL=(-0.8, -0.4, -0.7), fR=(0.05, 0.0, 0), fL=(-0.05, 0.02, 0), wind=(0, -0.03, 0.04), gr=0.10),
                        keys=[
            (0.00, dict(R=(0.93, 0.10, 1.74), sw=(0.20, -0.08, 0.98), L=(-0.96, 0.24, 1.44), fl=(-0.16, 0.26, 0.95), bh=0.06, v=-3, h=(0, 0, -0.03), k=(0, 5, 0), mund=True)),
            (0.16, dict(R=(0.97, 0.17, 1.30), sw=(0.23, -0.03, 0.97), L=(-0.92, 0.34, 1.12), bh=0.0, bd=0, v=5, h=(0, -0.02, -0.11), q=0.97, k=(0, 0, 0))),
            (0.29, dict(R=(0.95, 0.22, 1.06), sw=(0.22, 0.0, 0.98), L=(-0.88, 0.38, 1.00), bh=-0.04, bd=40, v=10, h=(0, -0.02, -0.18), q=0.93, mund=False)),
            (0.44, dict(R=(0.84, 0.06, 1.90), sw=(0.17, -0.10, 0.98), L=(-0.98, 0.18, 1.62), fl=(-0.12, 0.22, 0.97), bh=0.16, bd=250, v=-8, h=(0, 0, 0.03), q=1.06, k=(0, 9, 0), tR=26, tL=26, mund=True)),
            (0.56, dict(R=(0.84, 0.06, 1.92), bh=0.20, bd=360, v=-9, h=(0, 0, 0.03), q=1.03, tR=22, tL=22)),
            (0.72, dict(R=(0.94, 0.12, 1.66), sw=(0.21, -0.08, 0.97), L=(-0.97, 0.25, 1.40), bh=0.08, bd=360, v=2, h=(0, 0, -0.10), q=0.96, tR=0, tL=0, k=(0, 3, 0))),
            (0.86, dict(R=(0.91, 0.08, 1.78), L=(-0.97, 0.22, 1.50), bh=0.08, bd=360, d=6, s=-3, v=-4, h=(-0.02, 0, -0.01), q=1.02, k=(5, 6, 0))),
            (1.00, dict(R=(0.93, 0.10, 1.74), sw=(0.20, -0.08, 0.98), L=(-0.96, 0.24, 1.44), fl=(-0.16, 0.26, 0.95), bh=0.06, bd=360, d=0, s=0, v=-3, h=(0, 0, -0.03), q=1.0, k=(0, 5, 0))),
        ]),
        # Besiegt: taumelt, faellt auf den Ruecken, Stab und Buch sinken neben ihm nieder
        "death": dict(basis="victory", ortho=8.2, n=9, fps=14, loop=False,
                      start=dict(pR=(0.4, -1.0, 0.0), pL=(-0.6, -0.6, -0.6), fR=(0.06, -0.05, 0), fL=(-0.06, 0.08, 0), gr=0.10, mund=True),
                      keys=[
            (0.00, dict(R=(0.95, 0.22, 1.10), sw=(0.28, 0.04, 0.96), L=(-0.86, 0.36, 1.10), fl=(-0.20, 0.20, 0.96), bh=0.05, v=-6, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.97)),
            (0.22, dict(R=(1.02, 0.08, 1.36), sw=(0.34, 0.02, 0.94), L=(-0.96, 0.08, 1.36), fl=(-0.30, 0.10, 0.95), bh=0.12, bd=40, ba=0.18, v=-20, d=-12, s=6, h=(0, -0.10, -0.03), k=(0, 14, 0), kipp=10, tR=-10, tL=-14, q=1.03)),
            (0.50, dict(R=(1.05, 0.05, 1.40), sw=(0.42, 0.0, 0.91), L=(-1.00, 0.06, 1.34), fl=(-0.30, 0.50, 0.80), li=(-0.80, 0.10, 0.50), bh=0.14, bd=90, ba=0.20, v=-16, kipp=48, j=0.24, fL=(-0.06, 0.20, 0.10))),
            (0.74, dict(R=(1.08, 0.02, 1.30), sw=(0.46, -0.02, 0.89), L=(-1.03, 0.04, 1.28), fl=(-0.15, 0.97, 0.20), li=(-0.90, -0.05, 0.40), bh=-0.06, bd=110, ba=0.08, v=-6, kipp=84, j=0.54, h=(0, 0, 0), q=0.96, d=-5, k=(8, -14, 0))),
            (0.86, dict(kipp=78, j=0.57, v=-10, q=1.0, bh=-0.02)),
            (1.00, dict(kipp=84, j=0.54, v=-5, bh=-0.10, k=(14, -12, 0))),
        ]),
    },
}


# === KATAPULT =================================================================
# Drei Spuren je Clip: m Maschine, a Lader, b Meister (Bedeutung der Werte: katapult_geruest.py). Zeiten in Takten.
# `bilder` = gerenderte Takte: schnelle Stellen Bild fuer Bild, ruhige jeder zweite Takt (spart Speicher im Spiel)
_MANN = dict(_ALLG, halt=0.0, cR=(0, 0, 0), cL=(0, 0, 0), kurbel=0.0, ph=31.5, treffer=0.0)
GRUND_KATAPULT = {
    "a": dict(_MANN, R=(0.455, 0.43, 0.985), L=(-0.455, 0.43, 0.985), pR=(1.0, -0.7, -0.5), pL=(-1.0, -0.7, -0.5), aR=(0, 1, 0.10), aL=(0, 1, 0.10), hR=(-1, 0, 0), hL=(1, 0, 0),
              fR=(0.05, 0.05, 0), fL=(-0.05, -0.05, 0), stein=1.0, rutsch=0.0, laden=0.0, ablage=False, tp=(0, 0, 0), tr=(0, 0, 0)),
    "b": dict(_MANN, R=(0.93, 0.16, 1.03), L=(-0.74, 0.12, 0.80), pR=(0.3, -1.0, -0.3), pL=(-0.6, -1.0, 0.0), aR=(0.235, -0.02, 0.972), aL=(-0.10, 0.35, 0.93), hR=(-1, 0, 0.1), hL=(1, 0, 0.1),
              fR=(0, 0.04, 0), fL=(0, -0.04, 0), gr=0.0, zw=0.0, gl=-0.20, rolle=0.0),
    "m": dict(arm=25.0, bieg=0.0, kugel=True, winde=0.0, hang=0.0, fy=0.0, hz=0.0, nick=0.0, roll=0.0, rad=0.0, wind=(0.04, 0.0), kaputt=False, ab=False,
              R0=(0.80, 1.02, 0.46, 0, 0, 0), R1=(0.80, -1.42, 0.46, 0, 0, 0), schild=0.0, ku=(0, -2.08, 1.85, 0, 0, 0)),
}


def _kat_ruhe_m(t):
    w = 2 * math.pi * t
    return dict(wind=(0.05 + 0.03 * math.sin(w), 0.03 * math.cos(w)))


def _kat_ruhe_a(t):
    """Der Lader wiegt die schwere Kugel in den Haenden und schaut sich neugierig um."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w)
    return dict(R=(0.455, 0.45, 0.985 + 0.028 * s), L=(-0.455, 0.45, 0.985 + 0.028 * s), d=1.2 * c, v=-2.0 + 1.6 * s, s=1.5 * c, k=(8.0 * c, 2.0 * s, 0), h=(0.024 * c, 0, -0.024 + 0.014 * s))


def _kat_ruhe_b(t):
    """Der Meister steht aufrecht am Hammer und behaelt das Feld im Auge."""
    w = 2 * math.pi * t + 1.1; s, c = math.sin(w), math.cos(w)
    return dict(L=(-0.74, 0.12 + 0.01 * c, 0.80 + 0.014 * s), d=2.5 * c, v=1.0 + 1.4 * s, s=1.2 * c, k=(9.0 * c, 1.0 * s, 0), h=(0.014 * c, 0, -0.022 + 0.012 * s))


KAT_WEG = 2 * math.pi / 3 * 0.46                           # so weit rollt die Maschine je Laufzyklus (ein Drittel Radumdrehung, sechs Speichen)


def _kat_fahrt_m(t):
    w = 2 * math.pi * t
    return dict(rad=KAT_WEG * t, hz=0.012 * abs(math.sin(2 * w)), nick=1.1 * math.sin(2 * w), arm=25 + 0.9 * math.sin(2 * w - 0.8), bieg=0.035 * math.sin(2 * w - 1.3), wind=(0.15 + 0.03 * math.sin(w), 0.03 * math.cos(w)))


def _kat_fahrt_a(t):
    """Schiebt hinten links mit ganzem Gewicht; die Trage mit der Kugel liegt so lange vorn im Rahmen."""
    w = 2 * math.pi * t; s, c = math.sin(w), math.cos(w); auf = -math.cos(2 * w + 0.5)
    (rx_, ry_, rz_), tR = gang(t, KAT_WEG / 4, 0.13); (lx, ly, lz), tL = gang(t + 0.5, KAT_WEG / 4, 0.13)
    return dict(o=(0.54, -1.65), y=-7.0, v=27 + 2.0 * auf, d=-22 - 2 * c, s=-3.0 * s, k=(3 * s, 9 + 2 * auf, 2 * s), h=(0.03 * s, 0.02, -0.095 + 0.030 * auf), fR=(0.03, ry_ - 0.12, rz_), fL=(-0.03, ly - 0.12, lz), tR=tR, tL=tL,
                halt=1.0, cR=(-0.60, -2.00, 0.92), cL=(-0.85, -1.77, 1.22), aR=(-1, 0, 0), aL=(1, 0, 0.2), hR=(0, 0.6, -0.8), hL=(0, 0.6, -0.8), pR=(1.0, -0.4, -0.6), pL=(-1.0, -0.4, -0.5),
                ablage=True, tp=(0.0, 0.86, 0.87 + 0.012 * abs(math.sin(2 * w))), tr=(1.1 * math.sin(2 * w), 0, 0))


def _kat_fahrt_b(t):
    """Geht rechts neben dem Rahmen, schiebt mit der linken Hand an der Strebe, der Hammer schwingt als Stab mit."""
    t2 = t + 0.18; w = 2 * math.pi * t2; s, c = math.sin(w), math.cos(w); auf = -math.cos(2 * w + 0.5)
    (rx_, ry_, rz_), tR = gang(t2, KAT_WEG / 4, 0.13); (lx, ly, lz), tL = gang(t2 + 0.5, KAT_WEG / 4, 0.13)
    return dict(o=(-0.12, -0.52), v=13 + 2.0 * auf, d=-6 * c - 4, s=-3.0 * s - 3, k=(2 * s, 2 + 2 * auf, 2 * s), h=(0.03 * s, 0.02, -0.060 + 0.030 * auf), fR=(0.0, ry_ - 0.03, rz_), fL=(0.0, ly - 0.03, lz), tR=tR, tL=tL,
                R=(0.92, 0.24 - 0.10 * c, 1.12 + 0.03 * auf), aR=(0.235, 0.05 - 0.10 * c, 0.96), halt=1.0, cR=(2.44, -0.28 - 0.10 * c, 1.12 + 0.03 * auf), cL=(0.775, -0.10, 1.27), aL=(0, 0.45, 0.85), hL=(-1, 0.2, 0), pL=(-0.7, -0.6, -0.6), rolle=1.0)


CLIPS["catapult"] = {
    "idle": dict(n=8, fps=6, ortho=7.8, m=_kat_ruhe_m, a=_kat_ruhe_a, b=_kat_ruhe_b),
    "walk": dict(n=12, fps=11, ortho=7.8, m=_kat_fahrt_m, a=_kat_fahrt_a, b=_kat_fahrt_b, wellen=2),
    # Ein Schuss je Durchlauf (3,75 s): der Meister holt aus und schlaegt den Wurfarm los (8), der Arm schnellt hoch, die Kugel fliegt (11),
    # der Rahmen ruckt. Dann zieht der Meister an der Winde den Arm in drei Zuegen herunter, der Lader kommt an den Loeffel,
    # legt die Kugel hinein (37), holt eine neue vom Boden und beide gehen auf ihre Plaetze
    "attack": dict(n=60, fps=16, ortho=8.8, schuss=(11 / 60,), pfeil=True, stein=True, wellen=3,
                   bilder=(0, 2, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 46, 48, 50, 52, 54, 56, 58),
                   schritte={"a": (("R", 13, 16), ("L", 15.5, 18.5), ("R", 18, 21), ("L", 20.5, 23.5), ("R", 23, 26), ("L", 25.5, 28.2), ("L", 48.2, 50.6), ("R", 50.2, 52.8), ("L", 52.4, 55), ("R", 54.6, 57), ("L", 56.6, 58.8)),
                             "b": (("R", 0.8, 3.2), ("L", 3.2, 5.4), ("R", 12.2, 15), ("L", 14.6, 17.2), ("R", 16.8, 19.2), ("L", 36, 38.6), ("R", 38.2, 40.8), ("L", 40.4, 43), ("R", 42.6, 45.2), ("L", 44.8, 47.4))},
                   m=[
        (0, dict()),
        (7.6, dict(arm=25.0, nick=0.0)),
        (9, dict(arm=42.0, bieg=-0.16, winde=-90.0, hang=0.12, nick=2.0)),
        (10, dict(arm=70.0, bieg=-0.18, winde=-190.0, hang=0.26)),
        (10.6, dict(kugel=False)),
        (11, dict(arm=94.0, bieg=0.04, winde=-270.0, hang=0.32, nick=-2.0)),
        (12, dict(arm=95.0, bieg=0.20, nick=-5.0, fy=0.09, rad=0.09, hz=0.035, wind=(-0.10, 0.04))),
        (13, dict(arm=85.0, bieg=-0.12, nick=-2.5, hz=0.015, fy=0.12, rad=0.12)),
        (14.5, dict(arm=70.0, bieg=-0.05, nick=2.2, hz=0.0, wind=(0.14, -0.04))),      # federt zurueck, sonst steht der Loeffel vor dem Gesicht des Meisters
        (16, dict(arm=74.0, bieg=0.04, nick=-0.8)),
        (18, dict(arm=71.5, bieg=0.0, nick=0.0, hang=0.20, wind=(0.02, 0.02))),
        (19.5, dict(arm=72.0, winde=-270.0, hang=0.0, fy=0.12, rad=0.12)),
        (23, dict(arm=61.0, winde=-180.0, nick=0.8)),
        (25, dict(arm=61.0, winde=-180.0, nick=0.0)),
        (28.5, dict(arm=43.0, winde=-90.0, nick=1.0)),
        (30.5, dict(arm=43.0, winde=-90.0, nick=0.2)),
        (34, dict(arm=21.5, winde=0.0, nick=1.0, fy=0.0, rad=0.0)),
        (36.6, dict(nick=0.0, bieg=0.0)),
        (37.5, dict(kugel=True)),
        (38.4, dict(bieg=-0.07, nick=0.7)),
        (41, dict(bieg=0.0, nick=0.0, wind=(0.05, -0.02), arm=21.5)),
        (54, dict(arm=25.0)),
        (60, dict(wind=(0.04, 0.0))),
    ], a=[
        (0, dict()),
        (6, dict(v=-3.0, h=(0, -0.02, -0.05), k=(-36, 8, 0))),
        (9, dict(v=13.0, h=(0, -0.04, -0.15), k=(-30, 12, 0), R=(0.455, 0.56, 0.88), L=(-0.455, 0.56, 0.88), q=0.98)),
        (12, dict(v=1.0, h=(0, 0, -0.04), k=(-26, 16, 0), R=(0.455, 0.50, 0.985), L=(-0.455, 0.50, 0.985), q=1.0)),
        (16, dict(o=(-0.10, -0.22), y=80.0, k=(20, 4, 0), v=3.0)),
        (19, dict(o=(-0.06, -0.72), y=165.0, k=(16, 4, 0), v=5.0, h=(0, 0, -0.04))),
        (24, dict(o=(0.26, -1.56), y=235.0, k=(20, 4, 0), v=4.0)),
        (28, dict(o=(0.55, -1.48), y=288.0, k=(0, 6, 0), v=2.0, h=(0, 0, -0.03), R=(0.455, 0.51, 1.20), L=(-0.455, 0.51, 1.20))),
        # Schwung holen, ueber Kopf heben, Kugel in den Loeffel senken
        (31, dict(R=(0.455, 0.52, 1.12), L=(-0.455, 0.52, 1.12), v=9.0, h=(0, -0.04, -0.14), k=(0, 8, 0), q=0.96)),
        (34.4, dict(R=(0.455, 0.63, 1.76), L=(-0.455, 0.63, 1.76), aR=(0, 1, 0.12), aL=(0, 1, 0.12), pR=(1.0, 0.3, -0.7), pL=(-1.0, 0.3, -0.7), v=6.0, h=(0, 0.02, 0.04), k=(0, 0, 0), q=1.03, laden=0.0, rutsch=0.0, tR=16.0, tL=16.0)),
        (36.6, dict(laden=1.0, rutsch=0.24, aR=(0, 1, -0.06), aL=(0, 1, -0.06), v=9.0, h=(0, 0.02, 0.05), q=1.02)),
        (37.4, dict(stein=1.0, laden=1.0)),
        (37.6, dict(stein=0.0, laden=1.0)),
        (39.6, dict(tR=0.0, tL=0.0, R=(0.455, 0.52, 1.62), L=(-0.455, 0.52, 1.62), aR=(0, 1, 0.25), aL=(0, 1, 0.25), laden=0.0, rutsch=0.0, v=-2.0, h=(0, -0.02, -0.03), k=(0, 0, 0), q=1.0)),
        (41.4, dict(R=(0.455, 0.46, 1.02), L=(-0.455, 0.46, 1.02), aR=(0, 1, 0.05), aL=(0, 1, 0.05), pR=(1.0, -0.7, -0.5), pL=(-1.0, -0.7, -0.5), y=258.0, o=(0.50, -1.62), v=14.0, h=(0, -0.05, -0.12))),
        # neue Kugel vom Boden holen
        (44, dict(R=(0.455, 0.76, 0.27), L=(-0.455, 0.76, 0.27), aR=(0, 1, -0.02), aL=(0, 1, -0.02), y=226.0, o=(0.46, -1.66), v=47.0, h=(0, -0.09, -0.35), k=(0, 14, 0), stein=0.0)),
        (45.6, dict(stein=1.0)),
        (46.4, dict(R=(0.455, 0.75, 0.29), L=(-0.455, 0.75, 0.29), v=46.0, h=(0, -0.09, -0.35), o=(0.46, -1.66), y=226.0)),
        (49.4, dict(R=(0.455, 0.48, 0.98), L=(-0.455, 0.48, 0.98), aR=(0, 1, 0.12), aL=(0, 1, 0.12), y=286.0, v=4.0, h=(0, -0.02, -0.05), k=(0, 4, 0), q=1.02, o=(0.36, -1.66))),
        (52, dict(y=342.0, o=(0.00, -1.30), q=1.0)),
        (57, dict(o=(0, 0), y=360.0, v=1.0, h=(0, 0, -0.03), k=(-8, 0, 0), R=(0.455, 0.48, 0.985), L=(-0.455, 0.48, 0.985), aR=(0, 1, 0.10), aL=(0, 1, 0.10), q=1.0)),
        (60, dict(v=0.0, h=(0, 0, 0), k=(0, 0, 0), R=(0.455, 0.43, 0.985), L=(-0.455, 0.43, 0.985))),
    ], b=[
        (0, dict()),
        # ausholen: der Hammer schwingt nach rechts hinten hoch, der ganze Koerper dreht mit
        (2.5, dict(o=(0.14, -0.50), y=4.0, R=(1.04, 0.10, 1.32), aR=(0.34, -0.10, 0.93), L=(-0.52, 0.44, 1.12), d=-10.0, v=2.0, s=3.0, h=(0.03, 0, -0.08), rolle=0.6, fR=(0.10, -0.06, 0), fL=(-0.08, 0.10, 0))),
        (5.4, dict(o=(0.21, -0.85), y=8.0, R=(0.86, 0.16, 1.62), aR=(0.52, -0.30, 0.80), d=-26.0, v=-9.0, s=9.0, h=(0.06, -0.03, 0.0), k=(16, 4, 0), L=(-0.10, 0.62, 1.36), pL=(-1.0, 0.0, -0.5), rolle=1.0, q=1.04, fR=(0.10, -0.06, 0), fL=(-0.10, 0.08, 0))),
        (6.8, dict(R=(0.46, 0.64, 1.42), aR=(0.10, 0.14, 0.98), hR=(0, -1, 0), v=2.0, d=-8.0, s=0.0, mund=True, treffer=0.0, zw=0.0, gr=-0.10)),
        (8, dict(R=(0.10, 0.60, 1.00), treffer=1.0, pR=(1.0, -0.5, 0.3), pL=(-0.4, 0.8, 0.5), gr=-0.22, gl=0.31, zw=1.0, v=17.0, d=1.0, s=-5.0, h=(-0.05, 0.02, -0.12), k=(12, 8, 0), q=0.97)),
        (9.1, dict(treffer=1.0, v=15.0, q=1.0, zw=1.0)),
        # Hammer unten vor dem Koerper nach rechts zurueck, nie am Gesicht vorbei
        (10.4, dict(R=(0.34, 0.68, 0.98), aR=(-0.52, 0.85, 0.05), treffer=0.0, zw=0.0, L=(-0.36, 0.60, 1.12), v=12.0)),
        (12, dict(R=(0.82, 0.44, 1.00), aR=(0.05, 0.93, 0.34), treffer=0.0, zw=0.0, L=(-0.56, 0.42, 1.10), pL=(-1.0, 0.0, -0.5), v=5.0, d=0.0, s=0.0, h=(0, 0, -0.04), gr=0.0, k=(-4, 14, 0))),
        (13.6, dict(R=(0.88, 0.36, 1.05), aR=(0.24, 0.60, 0.76), hR=(-1, 0, 0.1), pR=(0.5, -0.9, -0.2))),
        (15.4, dict(R=(0.90, 0.24, 1.12), aR=(0.22, 0.04, 0.97), pR=(0.3, -1.0, -0.3), o=(0.10, -0.94), y=50.0, v=6.0, mund=False, k=(0, 4, 0), kurbel=0.0, ph=31.5, fR=(0, 0.04, 0), fL=(0, -0.04, 0))),
        (19.2, dict(o=(-0.12, -1.30), y=90.0, R=(0.93, 0.16, 1.03), aR=(0.235, -0.02, 0.972), kurbel=1.0, pL=(-1.0, -0.2, -0.3), aL=(0.85, 0, 0.52), hL=(0, 1, 0), v=10.0, d=8.0, s=5.0, h=(0.03, 0.03, -0.05), k=(4, 2, 0))),
        (23, dict(ph=121.5, aL=(-0.52, 0, 0.85), v=17.0, d=-8.0, s=-8.0, h=(-0.06, 0.03, -0.11), q=0.98)),
        (25, dict(ph=31.5, aL=(0.85, 0, 0.52), v=9.0, d=8.0, s=5.0, h=(0.03, 0.03, -0.05), q=1.0)),
        (28.5, dict(ph=121.5, aL=(-0.52, 0, 0.85), v=18.0, d=-8.0, s=-8.0, h=(-0.06, 0.03, -0.12), q=0.98)),
        (30.5, dict(ph=31.5, aL=(0.85, 0, 0.52), v=9.0, d=8.0, s=5.0, h=(0.03, 0.03, -0.05), q=1.0)),
        (34, dict(ph=121.5, aL=(-0.52, 0, 0.85), v=18.0, d=-8.0, s=-8.0, h=(-0.06, 0.03, -0.12), q=0.98, kurbel=1.0)),
        (36.2, dict(kurbel=0.0, L=(-0.62, 0.42, 1.05), aL=(-0.10, 0.35, 0.93), hL=(1, 0, 0.1), v=2.0, d=0.0, s=0.0, h=(0, 0, -0.03), q=1.0, o=(-0.02, -1.26), y=80.0)),
        (47, dict(o=(0, 0), y=0.0, R=(0.93, 0.16, 1.03), L=(-0.66, 0.24, 0.92), v=1.0, k=(-6, 0, 0), rolle=0.4)),
        # Achtung, naechster Schuss: er zeigt aufs Ziel
        (50, dict(L=(-0.47, 0.70, 1.40), pL=(-0.8, -0.2, -0.8), aL=(0.2, 0.3, 0.93), hL=(1, 0, 0), v=5.0, d=-9.0, k=(0, 4, 0), mund=True, rolle=0.6)),
        (54, dict(L=(-0.47, 0.71, 1.43), v=6.0, d=-10.0, rolle=0.6)),
        (57, dict(L=(-0.70, 0.28, 0.98), pL=(-0.6, -1.0, 0.0), v=1.0, d=-2.0, mund=False, rolle=0.1)),
        (60, dict(L=(-0.74, 0.12, 0.80), aL=(-0.10, 0.35, 0.93), hL=(1, 0, 0.1), v=0.0, d=0.0, h=(0, 0, 0), k=(0, 0, 0), rolle=0.0)),
    ]),
    # Jubel: der Lader hat die Trage abgelegt, springt und reisst beide Faeuste hoch, der Meister reckt den Hammer
    "victory": dict(n=14, fps=13, ortho=8.4, richtungen=(45, 315), wellen=1,
                    m=[(0, dict(wind=(0.05, 0.0))), (4, dict(bieg=0.03, wind=(0.10, 0.04))), (7.5, dict(hz=0.0, bieg=-0.08, nick=0.0)), (8.5, dict(hz=0.03, nick=1.2, bieg=0.03)), (10, dict(hz=0.0, nick=-0.6)), (12, dict(nick=0.0, bieg=0.0, wind=(0.02, -0.04))), (14, dict(wind=(0.05, 0.0)))],
                    a=[
        (0, dict(ablage=True, tp=(-1.80, 0.14, 0.262), tr=(-3, 5, 16), R=(0.80, 0.26, 1.56), L=(-0.80, 0.26, 1.56), aR=(0.2, 0.1, 0.97), aL=(-0.2, 0.1, 0.97), hR=(-0.2, 1, 0), hL=(0.2, 1, 0), pR=(1.0, -0.4, -0.6), pL=(-1.0, -0.4, -0.6), v=0.0, h=(0, 0, -0.05), k=(0, 4, 0), mund=True)),
        (2, dict(R=(0.72, 0.42, 1.12), L=(-0.72, 0.42, 1.12), v=12.0, h=(0, -0.03, -0.18), q=0.94, k=(0, 0, 0))),
        (4.4, dict(R=(0.80, 0.04, 1.96), L=(-0.80, 0.04, 1.96), v=-7.0, h=(0, 0, 0.02), j=0.26, q=1.06, k=(0, 12, 0), tR=28.0, tL=22.0, fR=(0.06, -0.06, 0.10), fL=(-0.06, 0.06, 0.03))),
        (6, dict(j=0.17, tR=18.0, tL=16.0, q=1.02)),
        (7.6, dict(R=(0.82, 0.20, 1.66), L=(-0.82, 0.20, 1.66), j=0.0, v=8.0, h=(0, 0, -0.16), q=0.93, tR=0.0, tL=0.0, k=(0, 2, 0), fR=(0.05, 0.05, 0), fL=(-0.05, -0.05, 0))),
        (9.6, dict(R=(0.86, 0.06, 1.90), L=(-0.76, 0.30, 1.50), v=-3.0, h=(0.03, 0, -0.01), s=6.0, d=-10.0, q=1.02, k=(6, 8, 4))),
        (11.8, dict(R=(0.76, 0.30, 1.50), L=(-0.86, 0.06, 1.90), v=-3.0, s=-6.0, d=10.0, h=(-0.03, 0, -0.02), q=1.01, k=(-6, 8, -4))),
        (14, dict(R=(0.80, 0.26, 1.56), L=(-0.80, 0.26, 1.56), v=0.0, s=0.0, d=0.0, h=(0, 0, -0.05), q=1.0, k=(0, 4, 0))),
    ], b=[
        (0, dict(R=(0.94, 0.12, 1.50), aR=(0.20, -0.04, 0.98), gr=0.0, L=(-0.80, 0.34, 1.24), pL=(-1.0, -0.4, -0.6), aL=(-0.1, 0.1, 1.0), hL=(1, 0.2, 0), rolle=1.0, mund=True, v=1.0, h=(0, 0, -0.06))),
        (2.6, dict(R=(0.98, 0.18, 1.20), aR=(0.24, 0.06, 0.97), L=(-0.78, 0.44, 1.02), v=9.0, h=(0, 0, -0.17), q=0.95, k=(0, -4, 0))),
        (5, dict(R=(0.80, 0.04, 1.95), aR=(0.24, -0.12, 0.96), L=(-0.84, 0.10, 1.78), v=-8.0, d=8.0, h=(0, 0, 0.03), q=1.05, k=(-4, 8, 0), tR=18.0, tL=18.0)),
        (7, dict(R=(0.84, 0.08, 1.80), L=(-0.86, 0.20, 1.56), v=-2.0, d=2.0, h=(0, 0, -0.04), q=0.99, tR=0.0, tL=0.0)),
        (9.2, dict(R=(0.96, 0.18, 1.30), aR=(0.22, 0.04, 0.97), L=(-0.80, 0.40, 1.10), v=7.0, d=0.0, h=(0, 0, -0.14), q=0.96, k=(0, -2, 0))),
        (11.6, dict(R=(0.80, 0.04, 1.93), aR=(0.24, -0.12, 0.96), L=(-0.84, 0.10, 1.74), v=-7.0, d=-6.0, h=(0, 0, 0.03), q=1.04, k=(4, 8, 0), tR=16.0, tL=16.0)),
        (14, dict(R=(0.94, 0.12, 1.50), aR=(0.20, -0.04, 0.98), L=(-0.80, 0.34, 1.24), v=1.0, d=0.0, h=(0, 0, -0.06), q=1.0, k=(0, 0, 0), tR=0.0, tL=0.0)),
    ]),
    # Zerstoert: die rechten Raeder brechen weg, der Rahmen sackt ab, das Schild kippt nach vorn, die Kugel rollt davon, beide fallen auf den Ruecken
    "death": dict(n=11, fps=13, loop=False, ortho=10.4, bilder=(0, 1, 2, 3, 4, 5, 6, 7, 8, 10),
                  m=[
        (0, dict(kaputt=True, nick=2.0, arm=27.0, ab=False)),
        (1, dict(ab=True, kugel=True, ku=(0.0, -2.02, 1.95, 0, 0, 0), arm=32.0, hang=0.05)),
        (3, dict(arm=60.0, bieg=0.12, hang=0.25, hz=0.06, roll=3.0, nick=-3.0, schild=16.0, R0=(1.04, 1.36, 0.50, -40, 24, -10), R1=(1.00, -1.72, 0.48, 40, 22, 8), ku=(0.18, -2.40, 2.20, 60, 0, 0))),
        (5.5, dict(arm=34.0, bieg=-0.15, hang=0.15, hz=-0.07, roll=13.0, nick=-2.0, schild=62.0, R0=(1.34, 1.98, 0.36, -110, 62, -22), R1=(1.10, -2.20, 0.34, 90, 64, 14), ku=(0.42, -2.85, 0.85, 160, 0, 0))),
        (7, dict(arm=19.5, bieg=-0.04, hang=0.06, hz=-0.10, roll=11.0, nick=-1.0, schild=85.0, R0=(1.44, 2.20, 0.14, -130, 88, -26), R1=(1.14, -2.40, 0.14, 105, 88, 16), ku=(0.58, -3.05, 0.30, 240, 0, 0))),
        (8.5, dict(arm=23.0, bieg=0.02, hz=-0.09, roll=12.0, schild=80.0, ku=(0.70, -3.16, 0.34, 300, 0, 0))),
        (10, dict(arm=20.0, bieg=0.0, hz=-0.10, roll=11.5, schild=85.0, ku=(0.80, -3.24, 0.29, 340, 0, 0))),
    ], a=[
        (0, dict(ablage=False, v=-8.0, h=(0, -0.03, -0.05), k=(0, -8, 0), R=(0.455, 0.46, 1.06), L=(-0.455, 0.46, 1.06), q=0.96)),
        (0.8, dict(ablage=True, tp=(-1.64, -0.30, 1.05), tr=(4, 0, 0))),
        (2.4, dict(tp=(-1.72, -0.02, 0.86), tr=(-14, 10, 10), y=-10.0, R=(0.86, 0.02, 1.62), L=(-0.86, 0.02, 1.62), aR=(0.5, 0.2, 0.8), aL=(-0.5, 0.2, 0.8), pR=(1, -0.4, -0.4), pL=(-1, -0.4, -0.4), v=-22.0, d=10.0, s=-6.0, kipp=11.0, h=(0, -0.08, -0.03), k=(0, 14, 0), o=(0.0, 0.20), q=1.04, tR=-14.0, tL=-20.0)),
        (5.2, dict(tp=(-1.84, 0.58, 0.30), tr=(-24, 14, 24), y=-18.0, R=(0.94, -0.04, 1.64), L=(-0.94, -0.04, 1.64), v=-15.0, kipp=50.0, j=0.22, o=(-0.05, 0.62), fL=(-0.10, 0.22, 0.12), fR=(0.10, 0.10, 0.06))),
        (7.6, dict(tp=(-1.82, 0.52, 0.285), tr=(-14, 8, 28), v=-5.0, kipp=84.0, j=0.47, o=(-0.10, 0.80), h=(0, 0, 0), d=5.0, k=(-10, -10, 0), R=(1.02, 0.06, 1.50), L=(-1.02, 0.06, 1.50), q=0.97, fL=(-0.10, 0.10, 0.05), fR=(0.10, 0.04, 0.02))),
        (8.8, dict(kipp=78.0, j=0.50, v=-9.0, q=1.0)),
        (10, dict(kipp=84.0, j=0.47, v=-5.0, k=(-14, -8, 0), R=(1.03, 0.06, 1.44), L=(-1.03, 0.06, 1.44))),
    ], b=[
        (0, dict(R=(0.97, 0.18, 1.16), aR=(0.26, 0.06, 0.96), L=(-0.80, 0.24, 1.10), rolle=0.5, v=-8.0, h=(0, -0.03, -0.05), k=(0, -8, 0), q=0.96, mund=True)),
        (2.4, dict(R=(0.96, -0.04, 1.44), aR=(0.22, 0.0, 0.97), hR=(-1, 0, 0.4), L=(-0.96, 0.18, 1.46), pL=(-1, -0.4, -0.4), rolle=1.0, v=-22.0, d=-12.0, s=6.0, kipp=11.0, y=12.0, o=(0.12, 0.16), h=(0, -0.08, -0.03), k=(0, 14, 0), q=1.04, tR=-14.0, tL=-20.0)),
        (5.2, dict(R=(1.00, -0.04, 1.44), aR=(0.24, 0.0, 0.97), L=(-1.00, 0.16, 1.50), v=-15.0, kipp=50.0, j=0.24, y=20.0, o=(0.30, 0.46), fL=(-0.10, 0.22, 0.12), fR=(0.10, 0.10, 0.06))),
        (7.6, dict(R=(1.04, 0.0, 1.40), aR=(0.26, 0.0, 0.96), v=-5.0, kipp=84.0, j=0.50, o=(0.36, 0.60), h=(0, 0, 0), d=-5.0, k=(10, -10, 0), q=0.97, fL=(-0.10, 0.10, 0.05), fR=(0.10, 0.04, 0.02))),
        (8.8, dict(kipp=78.0, j=0.53, v=-9.0, q=1.0)),
        (10, dict(kipp=84.0, j=0.50, v=-5.0, k=(14, -8, 0))),
    ]),
}
ANZEIGE["mage"] = dict(platz=1.6)   # breite Krempe, Stab und Buch: sonst verschmelzen zwei Magier zu einer Figur
ANZEIGE["archangel"] = dict(ppu=72, oben=2.95, schatten=0.50, platz=1.9)      # vier Fluegel; Schwert, Strahlenkranz und Fluegelspitzen zaehlen nicht zum Scheitel
ANZEIGE["catapult"] = dict(ppu=68, oben=3.05, schatten=1.75, stich=2.0, platz=3.6)
