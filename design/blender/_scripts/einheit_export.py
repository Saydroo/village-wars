# -*- coding: utf-8 -*-
"""EXPORT der Einheiten-Bewegungen in die App.

  python einheit_export.py <einheit> rendern [clip[:i,i..] ..]   alle (oder genannte) Bilder rendern, parallel
  python einheit_export.py <einheit> packen                      zuschneiden, Sammelbilder + bewegung.json schreiben

Einzelbilder liegen ausserhalb des Projekts (Werkzeuge/Einheiten-Einzelbilder/<einheit>), ins Projekt kommen nur die
Sammelbilder: apps/mobile/src/assets/factions/humans/units/<einheit>_az<az>.webp, je Richtung EIN Bild mit
allen Clips, dazu bewegung.json: je Bild Ausschnitt (x y b h) und Lage des Fusspunkts darin.
"""
import json, os, subprocess, sys, time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HIER, os.path.join(HIER, "..", "..", "..", "tools")]
import bewegung_daten as daten
from blender_exe import BLENDER
from leise import gleichzeitig, starten

PROJEKT = os.path.abspath(os.path.join(HIER, "..", "..", ".."))
ARBEIT = os.path.join(os.path.dirname(PROJEKT), "Werkzeuge", "Einheiten-Einzelbilder")
ZIEL = os.path.join(PROJEKT, "apps", "mobile", "src", "assets", "factions", "humans", "units")
PARALLEL = 6             # laeuft ein Spiel, wird daraus 1 (tools/leise.py)
HAPPEN = 6               # Bilder je Blender-Start: so klein, dass ein Spielstart schnell beruecksichtigt wird
PPU_ALLG = 96            # App-Pixel je Figur-Einheit (Anzeige: 45 dp je Einheit im Grundzoom)
RAND = 2                 # Luft um jedes Teilbild, damit beim Skalieren nichts vom Nachbarn durchscheint
BREITE = 2048


def rendern(u, wahl):
    out = os.path.join(ARBEIT, u); os.makedirs(out, exist_ok=True)
    jobs = []
    for w in wahl or list(daten.CLIPS[u]):
        c, _, l = w.partition(":")
        jobs += [(c, i) for i in ([int(x) for x in l.split(",")] if l else range(daten.CLIPS[u][c]["n"]))]
    offen = [jobs[k:k + HAPPEN] for k in range(0, len(jobs), HAPPEN)]
    laufend, befunde, nr = [], [], 0
    while offen or laufend:
        while offen and len(laufend) < gleichzeitig(PARALLEL):
            log = os.path.join(out, f"log{nr}.txt"); nr += 1
            f = open(log, "w", encoding="utf-8")
            p = starten([BLENDER, "-b", "--factory-startup", "--python", os.path.join(HIER, "einheit_bewegung.py"), "--", u, out,
                         *[f"{c}:{i}" for c, i in offen.pop(0)]], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
            laufend.append((p, f, log))
        time.sleep(1)
        for e in [e for e in laufend if e[0].poll() is not None]:
            laufend.remove(e); e[1].close()
            z = open(e[2], encoding="utf-8", errors="replace").read()
            if "FERTIG" not in z:
                print(f"FEHLER in {e[2]}:\n" + z[-1500:])
            befunde += [l for l in z.splitlines() if l.startswith(("PRUEFUNG", "HINWEIS")) and not l.endswith("OK")]
    print(f"{u}: {len(jobs)} Bilder gerendert, {len(befunde)} mit Hinweis")
    with open(os.path.join(out, "befunde.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(befunde)))


def packen(u):
    from PIL import Image
    out = os.path.join(ARBEIT, u)
    meta = {c: json.load(open(os.path.join(out, f"anker_{c}.json"))) for c in daten.CLIPS[u]}
    anzeige = dict(daten.ANZEIGE.get(u, {})); PPU = anzeige.pop("ppu", PPU_ALLG)
    js_pfad = os.path.join(ZIEL, "bewegung.json")
    js = json.load(open(js_pfad, encoding="utf-8")) if os.path.exists(js_pfad) else {}
    e = {"ppu": PPU, "clips": {}, "richtungen": {}, **anzeige}
    for c, k in daten.CLIPS[u].items():
        e["clips"][c] = {"fps": k["fps"], "n": k["n"], "loop": k.get("loop", True)}
        if "schuss" in k:
            e["clips"][c]["schuss"] = [round(t * k["n"] / k["fps"], 3) for t in k["schuss"]]
            if k.get("pfeil"):
                e["clips"][c]["pfeil"] = True
    summe = 0
    for az in (45, 135, 225, 315):
        teile = []
        for c, k in daten.CLIPS[u].items():
            if az not in k.get("richtungen", (45, 135, 225, 315)):
                continue
            for i in range(k["n"]):
                im = Image.open(os.path.join(out, f"{c}_{i:02d}_az{az}.png")).convert("RGBa")
                m = meta[c]; n = round(PPU * m["ortho"])
                im = im.resize((n, n), Image.LANCZOS).convert("RGBA")
                a = im.getchannel("A").point(lambda v: 0 if v < 6 else v); im.putalpha(a)
                b = im.getbbox()
                assert b[0] > 0 and b[1] > 0 and b[2] < n and b[3] < n, f"{c} {i} az{az}: Figur stoesst an den Bildrand"
                ax, ay = m["anker"][str(az)]
                teile.append((c, i, im.crop(b), round(ax * n - b[0], 2), round(ay * n - b[1], 2)))
        # Regale: nach Hoehe sortiert dicht nebeneinander
        x = y = h = 0; lage = {}
        for t in sorted(teile, key=lambda t: -t[2].height):
            w_, h_ = t[2].width + 2 * RAND, t[2].height + 2 * RAND
            if x + w_ > BREITE:
                x, y, h = 0, y + h, 0
            lage[(t[0], t[1])] = (x + RAND, y + RAND); x += w_; h = max(h, h_)
        H = y + h
        assert H <= 4096, f"{u} az{az}: Sammelbild zu hoch ({H})"
        atlas = Image.new("RGBA", (BREITE, H), (0, 0, 0, 0)); r = {}
        for c, i, im, ax, ay in teile:
            px, py = lage[(c, i)]; atlas.paste(im, (px, py))
            r.setdefault(c, []).append([px, py, im.width, im.height, ax, ay])
        name = f"{u}_az{az}.webp"
        atlas.save(os.path.join(ZIEL, name), quality=92, alpha_quality=100, method=6)
        e["richtungen"][f"az{az}"] = r; summe += BREITE * H * 4
        print(f"{name}: {BREITE}x{H}, {len(teile)} Bilder, {os.path.getsize(os.path.join(ZIEL, name)) // 1024} KB")
    js[u] = e
    with open(js_pfad, "w", encoding="utf-8", newline="\n") as f:
        json.dump(js, f, separators=(",", ":"), sort_keys=True)
    print(f"{u}: {summe / 1e6:.1f} MB im Speicher")


if __name__ == "__main__":
    u, was = sys.argv[1], sys.argv[2]
    (rendern(u, sys.argv[3:]) if was == "rendern" else packen(u))
