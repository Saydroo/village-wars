"""Bewegungsbilder des Bauarbeiters (Hammerschlag) fuer die Baustellen, aus dem Figur-Skript militia_figur.py.

  python design/blender/_scripts/bauarbeiter_export.py [tag]

Rendert die fuenf Schlagbilder (key 0..4) aus der Spielkamera mit EINEM Ausschnitt, der Fusspunkt bleibt also
stehen, und legt sie mit dem Massstab in design/blender/units/bauarbeiter/ ab. baustelle_anime.py stellt sie auf.
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from blender_exe import BLENDER

HERE = os.path.dirname(os.path.abspath(__file__))
MARGIN = 1.13                                      # Figur fuellt ~88 % der Bildhoehe
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from leise import gleichzeitig

TAG = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = os.path.normpath(os.path.join(HERE, "..", "units", "bauarbeiter"))
WORK = os.path.join(tempfile.gettempdir(), "vw_bauarbeiter")
KEYS, AZ, RES = range(5), "45", 768


def lauf(k, stage, *extra):
    d = os.path.join(WORK, f"k{k}"); os.makedirs(d, exist_ok=True)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.join(HERE, "militia_figur.py"),
                        "--", d, stage, "anime", "rolle=bauarbeiter", "pose=hammer", f"key={k}", "linie=1.7", *extra],
                       cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = r.stdout + r.stderr
    if r.returncode or "Traceback" in log or "WARNUNG" in log:
        raise SystemExit(f"Blender-Fehler {stage} key={k}:\n" + "\n".join(log.splitlines()[-20:]))
    return d, log


def main():
    os.makedirs(OUT, exist_ok=True)
    with ThreadPoolExecutor(gleichzeitig(3)) as ex:
        ms = [json.load(open(os.path.join(d, "measure.json"))) for d, _ in ex.map(lambda k: lauf(k, "measure"), KEYS)]
        g = lambda f, n: f(m[AZ][n] for m in ms)
        u0, u1, w0, w1 = g(min, "umin"), g(max, "umax"), g(min, "wmin"), g(max, "wmax")
        ortho = MARGIN * max(u1 - u0, w1 - w0)
        rp = os.path.join(WORK, "rahmen.json")
        json.dump({AZ: dict(ortho=ortho, cu=(u0 + u1) / 2, cw=(w0 + w1) / 2)}, open(rp, "w"))
        erg = list(ex.map(lambda k: lauf(k, "clip", f"rahmen={rp}", f"res={RES}"), KEYS))
    anker = {re.search(r"ANCHOR az\d+ = \[([\d.]+), ([\d.]+)\]", log).groups() for _, log in erg}
    assert len(anker) == 1, f"Fusspunkt wandert: {anker}"
    for k, (d, _) in zip(KEYS, erg):
        os.replace(os.path.join(d, f"clip_az{AZ}.png"), os.path.join(OUT, f"menschen_bauarbeiter_hammer_f{k}_{TAG}.png"))
    info = dict(ortho=round(ortho, 5), anchor=[float(v) for v in anker.pop()], hoehe=round(ms[0]["T"], 4), bilder=len(KEYS))
    json.dump(info, open(os.path.join(OUT, f"menschen_bauarbeiter_hammer_{TAG}.json"), "w"), indent=1)
    print(info)


if __name__ == "__main__":
    main()
