# -*- coding: utf-8 -*-
"""Bogenschuetze: Bildfolgen in alle vier Richtungen exportieren (2026-12-21).

Grundlage sind die abgenommenen Posen v10 (Stehen/Laufen) und v08 (Angriff)
aus archer_figur.py (Anime-Look). Gleiches Verfahren wie beim Milizionaer
(militia_export_clips.py), ersetzt die alten Bogenschuetzen-Clips (Mixamo-Lauf
mit Bogen am Ruecken + Custom-Angriff):
  idle    1 Frame  (abgenommene Standpose, Bogen in der Hand)
  walk   10 Frames (Laufzyklus auf der Stelle, t=0 = abgenommene Laufpose)
  attack  3 Schluesselbilder (0 Zielen = abgenommen, 1 Loesen, 2 Spannen),
          Abspielreihenfolge ATTACK_SEQ (Halten = Wiederholen)

Ablauf je Clip:
  1. Blender "measure" je Frame: Ausdehnung je Facing inkl. Bogen/Pfeil/Spiegelung
  2. EIN Ausschnitt je Clip: ortho = 1.13 x groesste Ausdehnung ueber alle
     Frames UND Facings, Mitte je Facing. Gleiche Kamera fuer alle Frames ->
     der Fusspunkt-Anker steht still.
  3. Blender "clip" je Frame, benannt nach SPIEL-Facing (az45 = Blick unten-
     links, az315 = unten-rechts, az135 = oben-rechts, az225 = oben-links):
     nach rechts schauend = Originalfigur, nach links = Spiegelbild. Beim
     Angriff steht die Figur um YAW gedreht (Pfeil zum Ziel); das erledigt
     archer_figur.py (game_cam) ueber die Kamera.
  4. 512er Master -> 256er App-Assets (Lanczos, PNG optimiert)
  5. manifest.json -> unit_poses.archer (Anker, master, fps, Reihenfolge)
  6. Kontaktbogen + GIF-Vorschau (Arbeitsordner)

master = logische Breite fuer die Groessenrechnung (unitDisplayWidth), derselbe
Massstab wie der Milizionaer (512 px <-> ortho 3.10): master = ortho * 512 / 3.10.

  python archer_export_clips.py [--only idle,walk,attack] [--work <ordner>]
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
from blender_exe import BLENDER  # noqa: E402

UNIT = "archer"
DST = os.path.join(ROOT, "apps", "mobile", "src", "assets", "factions", "humans", "units")
MANIFEST = os.path.join(ROOT, "apps", "mobile", "src", "assets", "factions", "humans", "manifest.json")
SHEET = os.path.join(ROOT, "design", "blender", "units", "archer", "menschen_archer_bildfolgen_v01.png")

FACINGS = (45, 135, 225, 315)
WALK_N = 10
ATTACK_N = 3
CLIPS = {
    "idle": [["pose=idle"]],
    "walk": [["pose=walk", f"phase={k / WALK_N:.4f}"] for k in range(WALK_N)],
    "attack": [["pose=attack", f"key={k}"] for k in range(ATTACK_N)],
}
FPS = 10
# 1,0 s: Loesen (Pfeil fliegt, Zughand schwingt nach), Spannen (neuer Pfeil,
# Bogen wird hinausgeschoben), Zielen halten (voller Auszug)
ATTACK_SEQ = [1, 1, 2, 2, 0, 0, 0, 0, 0, 0]
MARGIN = 1.13          # wie die abgenommenen Posen-Bilder (Figur ~88 %)
RENDER_PX = 512
APP_PX = 256
PX_PER_UNIT = 512 / 3.10   # Massstab wie der Milizionaer


def blender(out_dir, stage, args):
    os.makedirs(out_dir, exist_ok=True)
    cmd = [BLENDER, "-b", "--factory-startup", "--python-exit-code", "1",
           "--python", os.path.join(HERE, "archer_figur.py"), "--", out_dir, stage, *args]
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    log = r.stdout + r.stderr
    with open(os.path.join(out_dir, f"{stage}.log"), "w", encoding="utf-8") as f:
        f.write(log)
    if r.returncode != 0 or "Traceback" in log:
        tail = "\n".join(log.splitlines()[-25:])
        raise SystemExit(f"Blender-Fehler ({stage} {' '.join(args)}):\n{tail}")
    return log


def _fmt_entry(key, e):
    """Ein Facing-Eintrag im kompakten Stil des militia-Blocks (3 Zeilen)."""
    anc = lambda a: f"[{a[0]:.4f}, {a[1]:.4f}]"
    fr = e["frames"]
    seq = f', "sequence": [{", ".join(str(i) for i in fr["sequence"])}]' if "sequence" in fr else ""
    k = f'"{key}":'
    return (f'        {k:<8} {{ "file": "{e["file"]}", "anchor": {anc(e["anchor"])},\n'
            f'                   "frames": {{ "count": {fr["count"]}, "fps": {fr["fps"]}, '
            f'"master": {fr["master"]}, "pattern": "{fr["pattern"]}",\n'
            f'                               "anchor": {anc(fr["anchor"])}{seq} }} }}')


def splice_unit(raw, data):
    """Ersetzt unit_poses.<UNIT> im Manifest-Text; der Rest bleibt Byte fuer Byte."""
    order = [c for c in ("idle", "walk", "attack") if c in data]
    clips = []
    for c in order:
        rows = [_fmt_entry(f"az{az}", data[c][f"az{az}"]) for az in (45, 315, 135, 225)]
        clips.append(f'      "{c}": {{\n' + ",\n".join(rows) + "\n      }")
    block = f'    "{UNIT}": {{\n' + ",\n".join(clips) + "\n    }"
    up = raw.index('"unit_poses"')
    m = re.compile(r'\n    "' + UNIT + r'": \{').search(raw, up)
    assert m, f"unit_poses.{UNIT} nicht gefunden"
    end = re.compile(r"\n    \}(?=,?\n)").search(raw, m.end())
    raw = raw[:m.start() + 1] + block + raw[end.end():]
    json.loads(raw)  # muss gueltiges JSON bleiben
    return raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="idle,walk,attack")
    ap.add_argument("--work", default=os.path.join(tempfile.gettempdir(), "vw_archer_clips"))
    a = ap.parse_args()
    clips = [c for c in a.only.split(",") if c]
    for c in clips:
        assert c in CLIPS, f"unbekannter Clip {c}"
    t0 = time.time()
    result = {}
    for clip in clips:
        frames = CLIPS[clip]
        # 1) vermessen
        meas = []
        for i, args in enumerate(frames):
            d = os.path.join(a.work, clip, f"f{i:02d}")
            blender(d, "measure", args)
            with open(os.path.join(d, "measure.json")) as f:
                meas.append(json.load(f))
            print(f"  gemessen {clip} f{i:02d}", flush=True)
        # 2) ein Ausschnitt je Clip
        ext = 0.0
        box = {}
        for az in FACINGS:
            k = str(az)
            umin = min(m[k]["umin"] for m in meas); umax = max(m[k]["umax"] for m in meas)
            wmin = min(m[k]["wmin"] for m in meas); wmax = max(m[k]["wmax"] for m in meas)
            box[k] = (umin, umax, wmin, wmax)
            ext = max(ext, umax - umin, wmax - wmin)
        ortho = MARGIN * ext
        rahmen = {k: dict(ortho=ortho, cu=(b[0] + b[1]) / 2, cw=(b[2] + b[3]) / 2) for k, b in box.items()}
        rpath = os.path.join(a.work, clip, "rahmen.json")
        with open(rpath, "w") as f:
            json.dump(rahmen, f, indent=1)
        print(f"{clip}: ortho {ortho:.4f} -> master {ortho * PX_PER_UNIT:.0f}", flush=True)
        # 3) rendern + 4) App-Assets
        anchors = {}
        for i, args in enumerate(frames):
            d = os.path.join(a.work, clip, f"f{i:02d}")
            log = blender(d, "clip", [*args, f"rahmen={rpath}", f"res={RENDER_PX}"])
            for az, x, y in re.findall(r"ANCHOR az(\d+) = \[([\d.]+), ([\d.]+)\]", log):
                anchors.setdefault(az, set()).add((float(x), float(y)))
            for az in FACINGS:
                im = Image.open(os.path.join(d, f"clip_az{az}.png")).convert("RGBA")
                im = im.resize((APP_PX, APP_PX), Image.LANCZOS)
                im.save(os.path.join(DST, f"{UNIT}_{clip}_az{az}_f{i:02d}.png"), optimize=True)
            print(f"  gerendert {clip} f{i:02d}", flush=True)
        for az, s in anchors.items():
            assert len(s) == 1, f"Anker wandert in {clip} az{az}: {s}"
        result[clip] = dict(ortho=ortho, master=round(ortho * PX_PER_UNIT),
                            anchor={az: list(next(iter(s))) for az, s in anchors.items()},
                            count=len(frames))
    # 5) Manifest: nur den archer-Block ersetzen; der Rest bleibt Byte fuer Byte
    with open(MANIFEST, encoding="utf-8") as f:
        raw = f.read()
    old = json.loads(raw)["unit_poses"].get(UNIT, {})
    data = {}
    for clip in ("idle", "walk", "attack"):
        if clip not in result:
            # nicht neu exportiert: nur uebernehmen, wenn schon im neuen Format
            assert old.get(clip, {}).get("az45", {}).get("file") == f"{UNIT}_{clip}_az45_f00.png", \
                f"{clip} liegt noch im alten Format vor -> mit exportieren"
            data[clip] = old[clip]
            continue
        r = result[clip]
        data[clip] = {}
        for az in FACINGS:
            anc = [round(v, 4) for v in r["anchor"][str(az)]]
            fr = {"count": r["count"], "fps": FPS, "master": r["master"],
                  "pattern": f"{UNIT}_{clip}_az{az}_f%02d.png", "anchor": anc}
            if clip == "attack":
                fr["sequence"] = ATTACK_SEQ
            data[clip][f"az{az}"] = {"file": f"{UNIT}_{clip}_az{az}_f00.png", "anchor": anc, "frames": fr}
    raw = splice_unit(raw, data)
    with open(MANIFEST, "w", encoding="utf-8") as f:
        f.write(raw)
    # 6) Kontaktbogen + GIF
    contact_sheet()
    gifs(a.work)
    print(json.dumps({c: {k: v for k, v in r.items() if k != "anchor"} | {"anchor45": r["anchor"]["45"]}
                      for c, r in result.items()}, indent=1))
    print(f"FERTIG in {time.time() - t0:.0f} s")


def contact_sheet():
    """Alle Frames je Richtung (Zeilen) + 80-px-Spielgroesse auf Gras."""
    cols = [("idle", 0)] + [("walk", i) for i in range(WALK_N)] + [("attack", i) for i in range(ATTACK_N)]
    names = {("attack", 0): "Zielen", ("attack", 1): "Loesen", ("attack", 2): "Spannen"}
    cell, small = 150, 80
    W = 70 + len(cols) * cell
    H = 40 + len(FACINGS) * (cell + small + 20)
    sh = Image.new("RGBA", (W, H), (238, 234, 222, 255))
    dr = ImageDraw.Draw(sh)
    for j, (clip, i) in enumerate(cols):
        dr.text((70 + j * cell + 8, 12), names.get((clip, i), f"{clip} {i}"), fill=(40, 40, 40, 255))
    for r, az in enumerate(FACINGS):
        y0 = 40 + r * (cell + small + 20)
        dr.text((8, y0 + cell // 2), f"az{az}", fill=(40, 40, 40, 255))
        dr.rectangle((70, y0 + cell, W, y0 + cell + small + 10), fill=(0x6A, 0x99, 0x4E, 255))
        for j, (clip, i) in enumerate(cols):
            im = Image.open(os.path.join(DST, f"{UNIT}_{clip}_az{az}_f{i:02d}.png"))
            sh.alpha_composite(im.resize((cell, cell), Image.LANCZOS), (70 + j * cell, y0))
            bb = im.getbbox()
            if bb:
                c = im.crop(bb)
                c = c.resize((max(1, round(c.width * small / c.height)), small), Image.LANCZOS)
                sh.alpha_composite(c, (70 + j * cell + (cell - c.width) // 2, y0 + cell + 5))
    os.makedirs(os.path.dirname(SHEET), exist_ok=True)
    sh.save(SHEET, optimize=True)
    print("Kontaktbogen:", SHEET)


def gifs(work):
    """Lauf- und Angriffs-Vorschau (4 Richtungen nebeneinander, 10 fps)."""
    for clip, order in (("walk", list(range(WALK_N))), ("attack", ATTACK_SEQ)):
        frames = []
        for idx in order * 3:
            bg = Image.new("RGBA", (4 * APP_PX, APP_PX), (0x6A, 0x99, 0x4E, 255))
            for c, az in enumerate((225, 135, 45, 315)):
                bg.alpha_composite(Image.open(os.path.join(DST, f"{UNIT}_{clip}_az{az}_f{idx:02d}.png")),
                                   (c * APP_PX, 0))
            frames.append(bg.convert("RGB"))
        out = os.path.join(work, f"vorschau_{clip}.gif")
        frames[0].save(out, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
        print("GIF:", out)


if __name__ == "__main__":
    main()
