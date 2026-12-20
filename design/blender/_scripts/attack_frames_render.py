# -*- coding: utf-8 -*-
"""ANGRIFFS-BILDFOLGE des Menschen-Archers rendern (alle vier Facings).

Pro Facing:
  1. Standbild VOLLSPANNUNG rendern (menschen_archer_attack_az<AZ>.png = Ziel-
     Frame der Folge) -> Kamera-Ziel (CAMTARGET) und Fusspunkt-Anker.
  2. f00 (Loesen) und f01 (Nachladen) mit DIESEM Kamera-Ziel rendern -> die Figur
     steht in allen Frames pixelgenau an derselben Stelle.
  3. Kontrolle: der Anker jedes Frames muss dem Standbild-Anker gleichen (die
     Fuesse bewegen sich beim Schiessen nicht), sonst Abbruch.

Option --ohne-standbild: Standbild NICHT neu rendern (nur Referenzlauf ohne Bild
fuer Kamera-Ziel/Anker) — wenn sich nur die Zwischenframes aendern.
Seit 2026-12-19 wird das Standbild standardmaessig mitgerendert: Geometrie-
Korrekturen (Aermelkappen, az225-Spiegelung) betreffen alle drei Frames, und
eine Folge aus altem Standbild + neuen Zwischenframes wuerde springen.
Danach: `node tools/build_unit_facings.js` (768 -> 512, lanczos3).

Aufruf (System-Python, kein Blender-Python noetig):
  python design/blender/_scripts/attack_frames_render.py [az ...]
"""
import os
import re
import subprocess
import sys

from blender_exe import BLENDER  # zentraler Pfad (Standard 5.2 LTS, Ueberschreiben per VW_BLENDER)

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "archer_export_facing.py")
OUT = os.path.normpath(os.path.join(HERE, "..", "units", "archer"))
FRAMES = (0, 1)                       # f02 = Vollspannung = Standbild (Schritt 1)
SHOW = ("ANGRIFF-PHASE", "ZUGHAND-VORN", "SEHNE-FREI", "NOCK-KOPPLUNG", "GESICHT-FREI",
        "PFEIL-FREI", "ARM-FLUCHT", "ANCHOR", "RENDERED")


def run(az, extra_env):
    env = dict(os.environ)
    for k in ("ATTACK_FRAME", "ATTACK_CAM_TARGET", "ARCHER_NORENDER"):
        env.pop(k, None)
    env.update(extra_env)
    p = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", SCRIPT,
                        "--", "attack", OUT, str(az)],
                       env=env, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    out = p.stdout + p.stderr
    # Blender meldet gelegentlich Exit-Code 255 trotz Erfolg -> am Text pruefen.
    if "Traceback" in out or "AssertionError" in out or "DONE attack" not in out:
        print(out[-3000:])
        raise SystemExit(f"FEHLER az{az} {extra_env}")
    return out


def grab(out, key):
    m = re.search(key + r"[^\n]*", out)
    return m.group(0) if m else None


def anchor(out):
    m = re.search(r"ANCHOR attack az\d+ = \[([\d.]+), ([\d.]+)\]", out)
    return (float(m.group(1)), float(m.group(2)))


def main():
    args = sys.argv[1:]
    mit_standbild = "--ohne-standbild" not in args
    azs = [int(a) for a in args if not a.startswith("--")] or [45, 135, 225, 315]
    print(f"Blender: {BLENDER}")
    for az in azs:
        ref = run(az, {} if mit_standbild else {"ARCHER_NORENDER": "1"})
        target = re.search(r"CAMTARGET ([-\d.,]+)", ref).group(1)
        a_ref = anchor(ref)
        art = "Standbild gerendert" if mit_standbild else "Referenz ohne Bild"
        print(f"=== az{az}: Vollspannung ({art}) CAMTARGET {target} | ANCHOR {a_ref}")
        if mit_standbild:
            for key in SHOW:
                line = grab(ref, key)
                if line:
                    print("   ", line)
        for f in FRAMES:
            out = run(az, {"ATTACK_FRAME": str(f), "ATTACK_CAM_TARGET": target})
            for key in SHOW:
                line = grab(out, key)
                if line:
                    print("   ", line)
            a = anchor(out)
            drift = max(abs(a[0] - a_ref[0]), abs(a[1] - a_ref[1]))
            print(f"    ANKER-DRIFT f{f:02d} gegen Vollspannung: {drift:.4f} (muss 0 sein)")
            if drift > 1e-4:
                raise SystemExit(f"Anker wandert az{az} f{f:02d}: {a} vs {a_ref}")
    print("FERTIG — jetzt: node tools/build_unit_facings.js")


if __name__ == "__main__":
    main()
