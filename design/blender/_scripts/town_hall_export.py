"""Rathaus-Stufen (v02+) aus den 2560er-Renders von town_hall_anime.py fuer die App aufbereiten.

  python design/blender/_scripts/town_hall_export.py <render_dir> <tag>

Je Stufe liest es <render_dir>/menschen_town-hall_lNN_<tag>.png (+ _fx_<ebene>.png, + .json) und
- verkleinert alles auf 1280 px (vormultipliziertes Alpha, keine hellen Raender),
- schneidet das Grundbild auf die gemeinsame Flaeche von Grundbild, Ebenen und deren Bewegung zu,
- schneidet jede Effekt-Ebene auf ihre eigene Flaeche zu,
- schreibt die App-Bilder  apps/mobile/src/assets/factions/humans/buildings/town_hall_lNN[_fx_<ebene>]_<tag>.png,
- schreibt das Design-Master (Ruhebild aller Ebenen) design/blender/buildings/town_hall_anime/menschen_town-hall_lNN_<tag>.png
  und den Uebersichtsbogen menschen_town-hall_stufen_<tag>.png,
- ersetzt im Manifest building_levels.town_hall (Anker, Anzeigebreite, content_box, effects).

Koordinaten im Manifest: Punkte und Boxen in 0..1 des zugeschnittenen Grundbilds; Bewegungen,
Radien in Weltpixeln bei Zoom 1 (wie display_width); Zeiten in Sekunden, Drehung in Grad.
"""
import json
import math
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
APP_DIR = os.path.join(ROOT, "apps", "mobile", "src", "assets", "factions", "humans", "buildings")
DESIGN_DIR = os.path.join(ROOT, "design", "blender", "buildings", "town_hall_anime")
MANIFEST = os.path.join(ROOT, "apps", "mobile", "src", "assets", "factions", "humans", "manifest.json")

OUT_RES = 1280            # App-Leinwand (volle Kamera-Flaeche)
FRAME_DW = 484            # Weltpixel, in denen die volle Leinwand bei Zoom 1 erscheint
GROUND_Y = 0.7768         # Bodenmitte im Bild (x = 0,5)
ORTHO = 10.7              # Kacheln Bildbreite (wie town_hall_anime.py)
PAD = 6                   # px Rand um jeden Zuschnitt (sprite_qa: nichts am Rand)
K = OUT_RES / FRAME_DW    # Bildpixel je Weltpixel
WPX_PER_TILE = FRAME_DW / ORTHO
THEMES = {1: "Holz", 2: "Stein", 3: "Metall", 4: "Magie", 5: "Legendär", 6: "Himmel", 7: "Sturm", 8: "Sonne",
          9: "Kosmos", 10: "Göttlich"}


def load_small(path):
    im = Image.open(path).convert("RGBA")
    if im.width != OUT_RES:
        im = im.convert("RGBa").resize((OUT_RES, OUT_RES), Image.LANCZOS).convert("RGBA")
    return im


def alpha_bbox(im):
    return im.getchannel("A").point(lambda a: 255 if a > 3 else 0).getbbox()


def union(a, b):
    if a is None:
        return b
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def rot_bbox(bb, piv, deg):
    out = None
    for d in (-deg, 0.0, deg):
        r = math.radians(d)
        for x, y in ((bb[0], bb[1]), (bb[2], bb[1]), (bb[0], bb[3]), (bb[2], bb[3])):
            dx, dy = x - piv[0], y - piv[1]
            q = (piv[0] + dx * math.cos(r) - dy * math.sin(r), piv[1] + dx * math.sin(r) + dy * math.cos(r))
            out = union(out, (q[0], q[1], q[0], q[1]))
    return out


def motion_bbox(bb, ly):
    """Flaeche, die eine Ebene waehrend ihrer Bewegung ueberstreicht (Bildpixel 1280)."""
    mv = ly.get("move")
    if mv:
        bb = (bb[0] - abs(mv[0]) * K, bb[1] - abs(mv[1]) * K, bb[2] + abs(mv[0]) * K, bb[3] + abs(mv[1]) * K)
    piv = ly.get("pivot")
    if piv is not None:
        p = (piv[0] * OUT_RES, piv[1] * OUT_RES)
        if ly.get("spin"):
            rad = max(math.hypot(x - p[0], y - p[1]) for x in (bb[0], bb[2]) for y in (bb[1], bb[3]))
            bb = union(bb, (p[0] - rad, p[1] - rad, p[0] + rad, p[1] + rad))
        if ly.get("swing"):
            bb = union(bb, rot_bbox(bb, p, abs(ly["swing"])))
    return bb


def r4(v):
    return round(v, 4)


def export_level(src, tag, L):
    stem = os.path.join(src, f"menschen_town-hall_l{L:02d}_{tag}")
    meta = json.load(open(stem + ".json", encoding="utf-8"))
    base = load_small(stem + ".png")
    layers = []
    for ly in meta["layers"]:
        im = load_small(os.path.join(src, ly["file"]))
        bb = alpha_bbox(im)
        assert bb, f"L{L} Ebene {ly['name']} leer"
        layers.append((ly, im, bb))
    bb_base = alpha_bbox(base)
    content = bb_base
    for ly, im, bb in layers:
        content = union(content, motion_bbox(bb, ly))
    X0 = max(0, int(math.floor(content[0])) - PAD)
    Y0 = max(0, int(math.floor(content[1])) - PAD)
    X1 = min(OUT_RES, int(math.ceil(content[2])) + PAD)
    Y1 = min(OUT_RES, int(math.ceil(content[3])) + PAD)
    cw, ch = X1 - X0, Y1 - Y0
    assert X0 > 0 and Y0 > 0 and X1 < OUT_RES and Y1 < OUT_RES, f"L{L}: Zuschnitt stoesst an die Leinwand"

    def nx(px):
        return r4((px - X0) / cw)

    def ny(py):
        return r4((py - Y0) / ch)

    def npt(fr):  # Bildkoordinate 0..1 der vollen Leinwand -> 0..1 des Zuschnitts
        return [nx(fr[0] * OUT_RES), ny(fr[1] * OUT_RES)]

    name = f"town_hall_l{L:02d}_{tag}.png"
    base.crop((X0, Y0, X1, Y1)).save(os.path.join(APP_DIR, name), optimize=True)
    files = [name]
    fx_layers = []
    for ly, im, bb in layers:
        lx0, ly0 = max(0, bb[0] - PAD), max(0, bb[1] - PAD)
        lx1, ly1 = min(OUT_RES, bb[2] + PAD), min(OUT_RES, bb[3] + PAD)
        fname = f"town_hall_l{L:02d}_fx_{ly['name']}_{tag}.png"
        im.crop((lx0, ly0, lx1, ly1)).save(os.path.join(APP_DIR, fname), optimize=True)
        files.append(fname)
        e = {"file": fname, "box": [nx(lx0), ny(ly0), nx(lx1), ny(ly1)], "z": ly["z"]}
        for k in ("move", "period", "phase", "spin", "swing"):
            if ly.get(k) is not None:
                e[k] = list(ly[k]) if isinstance(ly[k], (list, tuple)) else ly[k]
        if ly.get("pivot") is not None:
            e["pivot"] = npt(ly["pivot"])
        fx_layers.append(e)
    effects = {}
    if fx_layers:
        effects["layers"] = fx_layers
    if meta.get("glows"):
        effects["glows"] = [{"at": npt(g["at"]), "r": round(g["r"] * WPX_PER_TILE, 1), "color": g["color"]}
                            for g in meta["glows"]]
    if meta.get("smoke"):
        effects["smoke"] = [npt(p) for p in meta["smoke"]]
    lt = meta.get("lightning")
    if lt:
        names = [ly["name"] for ly in meta["layers"]]
        effects["lightning"] = {
            "every": lt["every"], "color": lt["color"],
            "bolts": [{"a": npt(meta["points"][b["a"]]), "b": npt(meta["points"][b["b"]]),
                       "layer": names.index(b["layer"])} for b in lt["bolts"]]}
    entry = {"file": name, "theme": THEMES[L], "anchor": [r4((OUT_RES / 2 - X0) / cw), r4((GROUND_Y * OUT_RES - Y0) / ch)],
             "display_width": round(FRAME_DW * cw / OUT_RES, 2),
             "content_box": [nx(content[0]), ny(content[1]), nx(content[2]), ny(content[3])]}
    if effects:
        entry["effects"] = effects
    # Design-Master: Ruhebild (hintere Ebenen, Grundbild, vordere Ebenen)
    rest = Image.new("RGBA", base.size, (0, 0, 0, 0))
    for ly, im, bb in layers:
        if ly["z"] == "back":
            rest.alpha_composite(im)
    rest.alpha_composite(base)
    for ly, im, bb in layers:
        if ly["z"] != "back":
            rest.alpha_composite(im)
    rest = rest.crop((X0, Y0, X1, Y1))
    rest.save(os.path.join(DESIGN_DIR, f"menschen_town-hall_l{L:02d}_{tag}.png"), optimize=True)
    return entry, files, rest


def write_manifest(entries):
    raw = open(MANIFEST, encoding="utf-8").read()
    m = re.search(r'\n(\s*)"town_hall": \{\n', raw[raw.index('"building_levels"'):])
    start = raw.index('"building_levels"') + m.start() + 1
    ind = m.group(1)
    depth, i = 0, raw.index("{", start)
    while True:
        c = raw[i]
        depth += c == "{"
        depth -= c == "}"
        i += 1
        if depth == 0:
            break
    lines = [f'{ind}"town_hall": {{']
    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(", ", ": "))
    keys = sorted(entries)
    for n, L in enumerate(keys):
        e = entries[L]
        head = ", ".join(f'"{k}": {dump(e[k])}' for k in ("file", "theme", "anchor", "display_width", "content_box"))
        comma = "," if n < len(keys) - 1 else ""
        if "effects" not in e:
            lines.append(f'{ind}  "{L}": {{ {head} }}{comma}')
            continue
        lines.append(f'{ind}  "{L}": {{ {head},')
        fx = e["effects"]
        fxl = []
        for k in ("layers", "glows", "smoke", "lightning"):
            if k not in fx:
                continue
            if k == "layers" or k == "glows":
                items = ",\n".join(f"{ind}        {dump(x)}" for x in fx[k])
                fxl.append(f'{ind}      "{k}": [\n{items}\n{ind}      ]')
            else:
                fxl.append(f'{ind}      "{k}": {dump(fx[k])}')
        lines.append(f'{ind}    "effects": {{\n' + ",\n".join(fxl) + f"\n{ind}    }}")
        lines.append(f"{ind}  }}{comma}")
    lines.append(f"{ind}}}")
    new = raw[:start] + "\n".join(lines) + raw[i:]
    json.loads(new)  # muss gueltig bleiben
    open(MANIFEST, "w", encoding="utf-8").write(new)


def sheet(rests, tag):
    h = 640
    tiles = [r.resize((max(1, round(r.width * h / r.height)), h), Image.LANCZOS) for r in rests]
    W = sum(t.width for t in tiles) + 20 * (len(tiles) + 1)
    out = Image.new("RGBA", (W, h + 90), (236, 228, 205, 255))
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    d = ImageDraw.Draw(out)
    x = 20
    for L, t in enumerate(tiles, start=1):
        out.alpha_composite(t, (x, 20))
        d.text((x + t.width / 2, h + 50), f"Stufe {L} · {THEMES[L]}", fill=(60, 50, 40, 255), font=font, anchor="mm")
        x += t.width + 20
    out.save(os.path.join(DESIGN_DIR, f"menschen_town-hall_stufen_{tag}.png"), optimize=True)


def main():
    src, tag = sys.argv[1], sys.argv[2]
    levels = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else list(range(1, 11))
    entries, all_files, rests = {}, [], []
    for L in levels:
        e, files, rest = export_level(src, tag, L)
        entries[L] = e
        all_files += files
        rests.append(rest)
        print(f"L{L}: {e['file']}  Anzeige {e['display_width']} px  Ebenen {len(e.get('effects', {}).get('layers', []))}")
    if levels == list(range(1, 11)):
        write_manifest(entries)
        sheet(rests, tag)
    print("APP-DATEIEN", " ".join(all_files))


if __name__ == "__main__":
    main()
