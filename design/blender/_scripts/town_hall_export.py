"""Gebaeude-Stufen aus den 2560er-Renders von town_hall_anime.py / gebaeude_anime.py fuer die App aufbereiten.

  python design/blender/_scripts/town_hall_export.py <render_dir> <tag> [stufen] [--typ=storage_gold] [--entwurf]
  Nur einzelne Stufen: sie ersetzen ihre Vorgaenger im Manifest, alte Bilder dieser Stufen werden geloescht
  Baustelle: --typ=site_3 | site_2 (drei Bauabschnitte), Ruinen: --typ=ruin_1 .. ruin_4 (Seitenlaenge in Feldern)
  Mauer: einmal je Teil, --typ=wall_run_n | wall_run_w | wall_lamp_n | wall_lamp_w | wall_tower[_n|_w|_nw]

Ohne --typ das Rathaus. --entwurf schreibt nur Design-Master und Uebersichtsbogen (nichts in der App) und
vergleicht die Groesse mit dem Rathaus derselben Stufe (ART_STYLE 2.7).

Je Stufe liest es <render_dir>/menschen_town-hall_lNN_<tag>.png (+ _fx_<ebene>.png, + .json) und
- verkleinert alles auf 1280 px (vormultipliziertes Alpha, keine hellen Raender),
- schneidet das Grundbild auf die gemeinsame Flaeche von Grundbild, Ebenen und deren Bewegung zu,
- schneidet jede Effekt-Ebene auf ihre eigene Flaeche zu,
- schreibt die App-Bilder  apps/mobile/src/assets/factions/humans/buildings/town_hall_lNN[_fx_<ebene>]_<tag>.png,
- schreibt das Design-Master (Ruhebild aller Ebenen) design/blender/buildings/town_hall_anime/menschen_town-hall_lNN_<tag>.png
  und den Uebersichtsbogen menschen_town-hall_stufen_<tag>.png,
- ersetzt im Manifest building_levels.<typ> (Anker, Anzeigebreite, content_box, effects),
- schreibt die require()-Liste der App neu (apps/mobile/src/rendering/buildingLevelSources.ts).

v03: Lichtebenen (kind=light) werden aufgehellt und in halber Aufloesung gespeichert, dazu je Fenster ein
Punkt fuer den Lichtschein (windows); die Glanzmaske (kind=shine) ist weiss mit Alpha. Uhren, Glanzsterne,
Kreisbahnen, Teilchen und Funkenboegen gehen als reine Zahlen ins Manifest.

Drehbare Waffen (Wachturm, Kanone): die Richtungsbilder einer Ebene kommen als EIN Sammelbild (cols Spalten,
Bild 0 zielt nach links unten, dann gegen den Uhrzeigersinn von oben gesehen); `shot` sagt, was die Stufe
verschiesst und wo je Richtung die Muendung liegt.

Koordinaten im Manifest: Punkte und Boxen in 0..1 des zugeschnittenen Grundbilds; Bewegungen,
Radien in Weltpixeln bei Zoom 1 (wie display_width); Zeiten in Sekunden, Drehung in Grad.
"""
import json
import math
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from leise import gleichzeitig
APP_DIR = os.path.join(ROOT, "apps", "mobile", "src", "assets", "factions", "humans", "buildings")
OPT = [a for a in sys.argv[1:] if a.startswith("--")]
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
TYP = next((a[6:] for a in OPT if a.startswith("--typ=")), "town_hall")
ENTWURF = "--entwurf" in OPT
SLUG = TYP.replace("_", "-")
DESIGN_DIR = os.path.join(ROOT, "design", "blender", "buildings", (TYP.split("_")[0] if TYP.startswith(("wall_", "ruin_")) else TYP) + "_anime")
MANIFEST = os.path.join(ROOT, "apps", "mobile", "src", "assets", "factions", "humans", "manifest.json")
SOURCES = os.path.join(ROOT, "apps", "mobile", "src", "rendering", "buildingLevelSources.ts")

MAUER = TYP.startswith("wall_")   # Mauerteile (mauer_anime.py) liegen auf einer kleineren Leinwand
ORTHO = 3.4 if MAUER else 10.7    # Kacheln Bildbreite (wie im Render-Skript)
OUT_RES = 408 if MAUER else 1280  # App-Leinwand (volle Kamera-Flaeche), gleiche Pixeldichte
FRAME_DW = 484 * ORTHO / 10.7     # Weltpixel, in denen die volle Leinwand bei Zoom 1 erscheint
GROUND_Y = 0.7802 if MAUER else 0.7768    # Bodenmitte im Bild (x = 0,5)
PAD = 6                   # px Rand um jeden Zuschnitt (sprite_qa: nichts am Rand)
K = OUT_RES / FRAME_DW    # Bildpixel je Weltpixel
WPX_PER_TILE = FRAME_DW / ORTHO
TURN_COLS = 6             # Spalten im Sammelbild einer drehbaren Waffe
SHOTS = {"bolzen": "bolt", "kugel": "ball", "licht": "orb", "blitz": "lightning", "strahl": "beam"}
THEMES = {1: "Holz", 2: "Stein", 3: "Metall", 4: "Magie", 5: "Legendär", 6: "Himmel", 7: "Sturm", 8: "Sonne",
          9: "Kosmos", 10: "Göttlich"}


BAUSTELLE = TYP.startswith("site_")       # drei Bauabschnitte statt zehn Stufen (baustelle_anime.py)
if BAUSTELLE:
    THEMES = {1: "Baugrube", 2: "Rohbau", 3: "Dachstuhl"}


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
    if ly.get("cloth"):
        a = ly.get("amp", 2.0) * 1.5 * K
        bb = (bb[0] - a, bb[1] - a, bb[2] + a, bb[3] + a)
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


def lighten(im, k):
    """Farben Richtung Weiss, Alpha bleibt."""
    r, g, b, a = im.split()
    f = [c.point(lambda v: int(v + (255 - v) * k)) for c in (r, g, b)]
    return Image.merge("RGBA", (*f, a))


def half(im):
    w, h = max(1, round(im.width / 2)), max(1, round(im.height / 2))
    return im.convert("RGBa").resize((w, h), Image.LANCZOS).convert("RGBA")


def windows_of(im):
    """Mitten der leuchtenden Scheiben: Sprossen schliessen, dann zusammenhaengende Flecken suchen."""
    f = 4
    m = im.getchannel("A").resize((OUT_RES // f, OUT_RES // f), Image.BOX).filter(ImageFilter.MaxFilter(5))
    px = m.load()
    seen, out = set(), []
    bb = m.point(lambda a: 255 if a > 40 else 0).getbbox()
    if not bb:
        return out
    for y in range(bb[1], bb[3]):
        for x in range(bb[0], bb[2]):
            if px[x, y] <= 40 or (x, y) in seen:
                continue
            todo, pts = [(x, y)], []
            seen.add((x, y))
            while todo:
                cx, cy = todo.pop()
                pts.append((cx, cy))
                for q in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= q[0] < m.width and 0 <= q[1] < m.height and q not in seen and px[q] > 40:
                        seen.add(q)
                        todo.append(q)
            if len(pts) >= 12:
                xs, ys = [q[0] for q in pts], [q[1] for q in pts]
                out.append((sum(xs) / len(xs) * f, sum(ys) / len(ys) * f, max(max(xs) - min(xs), max(ys) - min(ys)) * f / 2))
    return out


def turn_sheet(ims, bb):
    """Richtungsbilder mit gemeinsamem Ausschnitt bb zu einem Sammelbild zusammensetzen."""
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    out = Image.new("RGBA", (w * TURN_COLS, h * math.ceil(len(ims) / TURN_COLS)), (0, 0, 0, 0))
    for k, im in enumerate(ims):
        out.paste(im.crop(bb), (k % TURN_COLS * w, k // TURN_COLS * h))
    return out


def export_level(src, tag, L):
    stem = os.path.join(src, f"menschen_{SLUG}_l{L:02d}_{tag}")
    meta = json.load(open(stem + ".json", encoding="utf-8"))
    base = load_small(stem + ".png")
    layers = []
    turns = {}                                       # Ebenenname -> alle Richtungsbilder (Ruhebild = Richtung 0)
    for ly in meta["layers"]:
        im = load_small(os.path.join(src, ly["files"][0] if "files" in ly else ly["file"]))
        bb = alpha_bbox(im)
        if "files" in ly:
            turns[ly["name"]] = [im] + [load_small(os.path.join(src, f)) for f in ly["files"][1:]]
            for q in turns[ly["name"]]:
                bq = alpha_bbox(q)
                bb = union(bb, bq) if bq else bb
        if not bb and ly.get("kind"):
            continue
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

    name = f"{TYP}_l{L:02d}_{tag}.png"
    if not ENTWURF:
        base.crop((X0, Y0, X1, Y1)).save(os.path.join(APP_DIR, name), optimize=True)
    files = [name]
    fx_layers = []
    for ly, im, bb in layers:
        kind = ly.get("kind")
        pad = PAD * 3 if kind else PAD
        lx0, ly0 = max(0, bb[0] - pad), max(0, bb[1] - pad)
        lx1, ly1 = min(OUT_RES, bb[2] + pad), min(OUT_RES, bb[3] + pad)
        out = im.copy()                            # Rechenreste vom Verkleinern (Alpha 1-3, unsichtbar) entfernen
        out.putalpha(im.getchannel("A").point(lambda a: a if a > 3 else 0))
        if kind == "light":
            out = lighten(im, 0.62)
        elif kind == "shine":
            out = Image.merge("RGBA", (*[Image.new("L", im.size, 255)] * 3, im.getchannel("A")))
        fname = f"{TYP}_l{L:02d}_fx_{ly['name']}_{tag}.png"
        if ly["name"] in turns:
            clean = [Image.merge("RGBA", (*q.split()[:3], q.getchannel("A").point(lambda a: a if a > 3 else 0))) for q in turns[ly["name"]]]
            out = turn_sheet(clean, (lx0, ly0, lx1, ly1))
        else:
            out = out.crop((lx0, ly0, lx1, ly1))
        if kind:
            out = half(out)
        if kind == "shine":                          # Maske: duenne Staebe behalten beim Verkleinern klare Raender
            out.putalpha(out.getchannel("A").point(lambda v: min(255, max(0, round((v - 64) * 2)))))
        if not ENTWURF:
            out.save(os.path.join(APP_DIR, fname), optimize=True)
        files.append(fname)
        e = {"file": fname, "box": [nx(lx0), ny(ly0), nx(lx1), ny(ly1)], "z": ly["z"]}
        for k in ("move", "period", "phase", "spin", "swing", "ring", "cloth", "amp", "kind", "slots", "rest"):
            if ly.get(k) is not None:
                e[k] = list(ly[k]) if isinstance(ly[k], (list, tuple)) else ly[k]
        if ly["name"].startswith("offen_"):          # nur bei offenem Dungeon-Tor (portal_anime.py)
            e["open"] = True
        if ly.get("pivot") is not None:
            e["pivot"] = npt(ly["pivot"])
        if ly["name"] in turns:
            e.update(turn=len(turns[ly["name"]]), cols=TURN_COLS)
            if ly.get("ladung"):
                e["load"] = True
        if kind == "light":
            e["windows"] = [[nx(x), ny(y), round(r / K * 2.6, 1)] for x, y, r in windows_of(im)]
            r_, g_, b_ = im.crop(bb).convert("RGB").resize((1, 1), Image.BOX).getpixel((0, 0))
            e["warm"] = r_ > b_
        fx_layers.append(e)
    effects = {}
    if fx_layers:
        effects["layers"] = fx_layers
    if meta.get("glows"):
        effects["glows"] = [{"at": npt(g["at"]), "r": round(g["r"] * WPX_PER_TILE, 1), "color": g["color"], **({"open": True} if g.get("offen") else {})}
                            for g in meta["glows"]]
    if meta.get("smoke"):
        effects["smoke"] = [npt(p) for p in meta["smoke"]]
    lt = meta.get("lightning")
    if lt:
        names = [ly["name"] for ly, _, _ in layers]
        effects["lightning"] = {
            "every": lt["every"], "color": lt["color"],
            "bolts": [{"a": npt(meta["points"][b["a"]]), "b": npt(meta["points"][b["b"]]),
                       "layer": names.index(b["layer"])} for b in lt["bolts"]]}
    vec = lambda v: [round(v[0] * FRAME_DW, 2), round(v[1] * FRAME_DW, 2)]
    tl = lambda v: round(v * WPX_PER_TILE, 1)
    if meta.get("clocks"):
        effects["clocks"] = [{"c": npt(k["c"]), "u": vec(k["u"]), "v": vec(k["v"])} for k in meta["clocks"]]
    if meta.get("twinkles"):
        effects["twinkles"] = [{"at": npt(t["at"]), "r": tl(t["r"]), "color": t["color"]} for t in meta["twinkles"]]
    if meta.get("orbits"):
        effects["orbits"] = [{"c": npt(o["c"]), "u": vec(o["u"]), "v": vec(o["v"]), "du": o["du"], "dv": o["dv"], "n": o["n"],
                              "period": o["period"], "r": tl(o["r"]), "color": o["color"], "kind": o["kind"]}
                             for o in meta["orbits"]]
    if meta.get("parts"):
        effects["parts"] = [{"at": npt(q["at"]), "w": tl(q["w"]), "h": tl(q["h"]), "n": q["n"], "period": q["period"],
                             "kind": q["kind"], "color": q["color"], **({"open": True} if q.get("offen") else {})} for q in meta["parts"]]
    if meta.get("arcs"):
        effects["arcs"] = [{"at": npt(q["at"]), "r": tl(q["r"]), "color": q["color"]} for q in meta["arcs"]]
    if meta.get("schuss"):
        q = meta["schuss"]
        effects["shot"] = {"kind": SHOTS[q["art"]], "color": q["farbe"], "core": q["kern"], "r": tl(q["r"]),
                           "muzzles": [npt(m) for m in q["muendung"]]}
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
        if ly["z"] != "back" and not ly.get("kind") and (ly.get("rest") or not ly.get("slots")):
            rest.alpha_composite(im)
    for k in meta.get("clocks", []):               # Uhrzeiger zeichnet sonst die App (hier 10:10); doppelt gross -> glatt
        rk = math.hypot(*k["v"]) * OUT_RES         # Zeigerlaenge = Massstab fuer die Strichstaerke
        big = Image.new("RGBA", (rest.width * 2, rest.height * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        for turn, ln, wd in ((10.17 / 12, 0.62, 0.36), (10 / 60, 0.95, 0.24)):
            t = 2 * math.pi * turn
            p = [(k["c"][i] + (k["u"][i] * math.sin(t) + k["v"][i] * math.cos(t)) * ln) * OUT_RES * 2 for i in (0, 1)]
            d.line([k["c"][0] * OUT_RES * 2, k["c"][1] * OUT_RES * 2, *p], fill=(59, 43, 36, 255), width=max(5, round(rk * wd * 2)))
        rest.alpha_composite(big.convert("RGBa").resize(rest.size, Image.LANCZOS).convert("RGBA"))
    rest = rest.crop((X0, Y0, X1, Y1))
    rest.save(os.path.join(DESIGN_DIR, f"menschen_{SLUG}_l{L:02d}_{tag}.png"), optimize=True)
    return entry, files, rest


def write_manifest(entries):
    raw = open(MANIFEST, encoding="utf-8").read()

    def block_end(i):
        """Index hinter der Klammer, die das bei i beginnende Objekt schliesst."""
        depth = 0
        while True:
            depth += (raw[i] == "{") - (raw[i] == "}")
            i += 1
            if depth == 0:
                return i
    top = raw.index("{", raw.index('"building_levels":'))
    top_end = block_end(top)
    ind = re.match(r"\{\n(\s*)", raw[top:]).group(1)
    m = re.search(rf'\n{ind}"{TYP}": \{{\n', raw[top:top_end])
    if m:
        start = top + m.start() + 1
        i = block_end(raw.index("{", start))
    else:                                            # neuer Typ: hinter den letzten Eintrag
        start = i = raw.rindex("}", top, top_end - 1) + 1
    lines = [f'{ind}"{TYP}": {{']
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
        for k in ("layers", "glows", "smoke", "lightning", "clocks", "twinkles", "orbits", "parts", "arcs", "shot"):
            if k not in fx:
                continue
            if k in ("layers", "orbits", "parts"):
                items = ",\n".join(f"{ind}        {dump(x)}" for x in fx[k])
                fxl.append(f'{ind}      "{k}": [\n{items}\n{ind}      ]')
            else:
                fxl.append(f'{ind}      "{k}": {dump(fx[k])}')
        lines.append(f'{ind}    "effects": {{\n' + ",\n".join(fxl) + f"\n{ind}    }}")
        lines.append(f"{ind}  }}{comma}")
    lines.append(f"{ind}}}")
    new = raw[:start] + ("" if m else ",\n") + "\n".join(lines) + raw[i:]
    levels = json.loads(new)["building_levels"]      # muss gueltig bleiben
    open(MANIFEST, "w", encoding="utf-8").write(new)
    write_sources(levels)


def write_sources(levels):
    """Metro braucht je Bild ein require() mit festem Text; die Liste folgt deshalb dem Manifest."""
    files = sorted({f for lv in levels.values() for e in lv.values()
                    for f in (e["file"], *(ly["file"] for ly in e.get("effects", {}).get("layers", [])))})
    missing = [f for f in files if not os.path.exists(os.path.join(APP_DIR, f))]
    assert not missing, f"Bilder fehlen: {missing}"
    rows = "\n".join(f"  '{f}': require('../assets/factions/humans/buildings/{f}')," for f in files)
    with open(SOURCES, "w", encoding="utf-8") as out:
        out.write("// ERZEUGT von design/blender/_scripts/town_hall_export.py aus manifest.json (building_levels).\n"
                  "// Nicht von Hand aendern: Export neu laufen lassen.\n"
                  f"export const LEVEL_SOURCES: Record<string, number> = {{\n{rows}\n}};\n")


def sheet(rests, tag):
    """Uebersichtsbogen: Rathaus in einer Reihe, andere Gebaeude in zwei Reihen (gemeinsamer Massstab)."""
    n = len(rests) if TYP == "town_hall" else 5
    k = None if TYP == "town_hall" else 640 / max(r.height for r in rests)
    tiles = [r.resize((max(1, round(r.width * (k or 640 / r.height))), round(r.height * k) if k else 640), Image.LANCZOS) for r in rests]
    rows = [tiles[i:i + n] for i in range(0, len(tiles), n)]
    cw = max(t.width for t in tiles) if k else 0
    W = max(sum(max(t.width, cw) for t in row) + 20 * (len(row) + 1) for row in rows)
    heights = [max(t.height for t in row) + 90 for row in rows]
    out = Image.new("RGBA", (W, sum(heights)), (236, 228, 205, 255))
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    d = ImageDraw.Draw(out)
    y, L = 0, 1
    for row, hh in zip(rows, heights):
        x = 20
        for t in row:
            w = max(t.width, cw)
            out.alpha_composite(t, (x + (w - t.width) // 2, y + 20 + hh - 90 - t.height))
            d.text((x + w / 2, y + hh - 40), f"{'Abschnitt' if BAUSTELLE else 'Stufe'} {L} · {THEMES[L]}", fill=(60, 50, 40, 255), font=font, anchor="mm")
            x += w + 20
            L += 1
        y += hh
    out.save(os.path.join(DESIGN_DIR, f"menschen_{SLUG}_stufen_{tag}.png"), optimize=True)


def compare_size(entries):
    """ART_STYLE 2.7: sichtbare Groesse (px bei Zoom 1, inkl. Bewegung) gegen das Rathaus derselben Stufe."""
    hall = json.load(open(MANIFEST, encoding="utf-8"))["building_levels"]["town_hall"]

    def size(e):
        c = e["content_box"]
        im = Image.open(os.path.join(DESIGN_DIR, e["master"]) if "master" in e else os.path.join(APP_DIR, e["file"]))
        return (c[2] - c[0]) * e["display_width"], (c[3] - c[1]) * e["display_width"] * im.height / im.width
    bad = 0
    for L, e in sorted(entries.items()):
        (w, h), (W, H) = size(e), size(hall[str(L)])
        bad += w >= W or h >= H
        print(f"[{'ZU GROSS' if w >= W or h >= H else 'OK'}] {TYP} Stufe {L}: {w:.0f} x {h:.0f} px, Rathaus {W:.0f} x {H:.0f} px")
    return bad


def main():
    src, tag = ARGS[0], ARGS[1]
    alle = sorted(THEMES)
    levels = [int(x) for x in ARGS[2].split(",")] if len(ARGS) > 2 else alle
    os.makedirs(DESIGN_DIR, exist_ok=True)
    entries, all_files, rests = {}, [], []
    with ProcessPoolExecutor(max_workers=gleichzeitig(4)) as pool:      # Stufen sind voneinander unabhaengig
        fertig = list(pool.map(export_level, [src] * len(levels), [tag] * len(levels), levels))
    for L, (e, files, rest) in zip(levels, fertig):
        entries[L] = e
        all_files += files
        rests.append(rest)
        print(f"L{L}: {e['file']}  Anzeige {e['display_width']} px  Ebenen {len(e.get('effects', {}).get('layers', []))}")
    if levels != alle and not ENTWURF:               # einzelne Stufen ersetzen: die uebrigen bleiben, wie sie sind
        vorher = {int(L): e for L, e in json.load(open(MANIFEST, encoding="utf-8"))["building_levels"][TYP].items()}
        weg = {f for L in levels for f in (vorher[L]["file"], *(ly["file"] for ly in vorher[L].get("effects", {}).get("layers", [])))} - set(all_files)
        master = lambda L, e: os.path.join(DESIGN_DIR, f"menschen_{SLUG}_l{L:02d}_{re.search(r'_(v[0-9]+)[.]png$', e['file']).group(1)}.png")
        neu, alt = dict(zip(levels, rests)), [master(L, vorher[L]) for L in levels]
        entries = {**vorher, **entries}
        rests = [neu[L] if L in neu else Image.open(master(L, entries[L])).convert("RGBA") for L in alle]
        levels = alle
    else:
        weg, alt = set(), []
    if levels == alle:
        if not MAUER:                                # die Mauer bekommt ihren Bogen als Ring (mauer_bogen.py)
            sheet(rests, tag)
        if not ENTWURF:
            write_manifest(entries)
            for f in [os.path.join(APP_DIR, f) for f in weg] + [f for f in alt if not f.endswith(f"_{tag}.png")]:
                os.path.exists(f) and os.remove(f)
    if ENTWURF:
        for L, e in entries.items():
            e["master"] = f"menschen_{SLUG}_l{L:02d}_{tag}.png"
        sys.exit(1 if compare_size(entries) else 0)
    print("APP-DATEIEN", " ".join(all_files))


if __name__ == "__main__":
    main()
