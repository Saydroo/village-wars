#!/usr/bin/env python3
"""
size_check.py - prueft ART_STYLE.md 2.7: Keine Struktur ist groesser als das Rathaus.

Misst die sichtbare Groesse (Pixel bei Zoom 1, schwebende Teile und Fahnen mitgezaehlt)
und die Grundflaeche jedes Gebaeudes der Fraktion Menschen und vergleicht sie mit dem
Rathaus derselben Stufe. Gebaeude ohne Stufenbilder muessen kleiner als Rathaus Stufe 1 sein.

Nutzung: python tools/size_check.py     (Exit 1, wenn etwas zu gross ist)
"""
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "apps/mobile/src/assets/factions/humans"
GAME = ROOT / "packages/shared/src/game"
MASTER = 512  # SPRITE_MASTER_CANVAS


def visible(file, width, layers=()):
    """Sichtbare Breite und Hoehe in px, wenn das Bild `width` px breit gezeichnet wird."""
    im = Image.open(ASSETS / "buildings" / file).convert("RGBA")
    b = im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    boxes = [(b[0] / im.width, b[1] / im.height, b[2] / im.width, b[3] / im.height)] + [l["box"] for l in layers]
    w = max(q[2] for q in boxes) - min(q[0] for q in boxes)
    h = max(q[3] for q in boxes) - min(q[1] for q in boxes)
    return w * width, h * width * im.height / im.width


def main():
    scale_ts = (GAME / "worldScale.ts").read_text(encoding="utf-8")
    num = lambda name: float(re.search(rf"export const {name} = ([\d.]+)", scale_ts).group(1))
    base = MASTER / num("BUILDING_MASTER_PPU") * num("PX_PER_WORLD_UNIT")
    block = re.search(r"BUILDING_DISPLAY_SCALE[^{]*\{(.*?)\}", scale_ts, re.S).group(1)
    scale = {k: float(v) for k, v in re.findall(r"(\w+): ([\d.]+)", block)}
    foot_ts = (GAME / "footprints.ts").read_text(encoding="utf-8")
    foot = {k: int(a) * int(b) for k, a, b in re.findall(r"^\s+(\w+): \[(\d+), (\d+)\]", foot_ts, re.M)}
    foot |= {f"site_{n}": n * n for n in (2, 3)}   # Baustellen (constructionSite.ts)
    foot |= {"dungeon_portal": 11}                    # Tor auf der Portalinsel (portal_anime.py: 3,28 x 3,28 Felder)
    foot |= {f"ruin_{n}": n * n for n in (1, 2, 3)} | {"ruin_4": 0}   # Ruinen (battleRuin.tsx); ruin_4 liegt auf der Flaeche des Rathauses selbst

    man = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
    levels = {t: {int(L): visible(v["file"], v["display_width"], v.get("effects", {}).get("layers", ()))
                  for L, v in lv.items()} for t, lv in man["building_levels"].items()}
    hall = levels.pop("town_hall")

    rows = [(t, L, s) for t, lv in levels.items() for L, s in lv.items()]
    rows += [(t, 1, visible(v["file"], base * scale.get(t, 1.0)))
             for t, v in man["buildings"].items() if t != "town_hall" and t not in levels]
    bad = 0
    for t, L, (w, h) in sorted(rows, key=lambda r: -r[2][1]):
        W, H = hall[L]
        err = [n for n, x in (("Breite", w >= W), ("Hoehe", h >= H), ("Grundflaeche", foot["wall" if t.startswith("wall_") else t] >= foot["town_hall"])) if x]
        bad += bool(err)
        print(f"[{'ZU GROSS' if err else 'OK'}] {t} Stufe {L}: {w:.0f} x {h:.0f} px, Rathaus {W:.0f} x {H:.0f} px"
              + (f"  -> {', '.join(err)}" if err else ""))
    print(f"\n{len(rows)} Strukturen geprueft, {bad} zu gross.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
