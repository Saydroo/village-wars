# -*- coding: utf-8 -*-
"""ANGRIFFS-BILDFOLGE des Menschen-Archers rendern (alle vier Facings).

Pro Facing:
  1. Referenzlauf VOLLSPANNUNG ohne Bild (ARCHER_NORENDER) -> Kamera-Ziel
     (CAMTARGET) und Fusspunkt-Anker. Das ist exakt die Kamera des abgenommenen
     Standbilds.
  2. f00 (Loesen) und f01 (Nachladen) mit DIESEM Kamera-Ziel rendern -> die Figur
     steht in allen Frames pixelgenau an derselben Stelle.
  3. Kontrolle: der Anker jedes Frames muss dem Referenz-Anker gleichen (die Fuesse
     bewegen sich beim Schiessen nicht), sonst Abbruch.

Das Ziel-Frame (Vollspannung) ist das bestehende Standbild
menschen_archer_attack_az<AZ>.png — es wird NICHT neu gerendert.
Danach: `node tools/build_unit_facings.js` (768 -> 512, lanczos3).

Aufruf (System-Python, kein Blender-Python noetig):
  python design/blender/_scripts/attack_frames_render.py [az ...]
"""
import os
import re
import subprocess
import sys

BLENDER = r"C:\Users\Ufuk\vw_blender\blender-4.2.3-windows-x64\blender.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "archer_export_facing.py")
OUT = os.path.normpath(os.path.join(HERE, "..", "units", "archer"))
FRAMES = (0, 1)                       # f02 = Vollspannung = bestehendes Standbild
SHOW = ("ANGRIFF-PHASE", "SEHNE-FREI", "NOCK-KOPPLUNG", "GESICHT-FREI",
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
    azs = [int(a) for a in sys.argv[1:]] or [45, 135, 225, 315]
    for az in azs:
        ref = run(az, {"ARCHER_NORENDER": "1"})
        target = re.search(r"CAMTARGET ([-\d.,]+)", ref).group(1)
        a_ref = anchor(ref)
        print(f"=== az{az}: Referenz (Vollspannung) CAMTARGET {target} | ANCHOR {a_ref}")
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
