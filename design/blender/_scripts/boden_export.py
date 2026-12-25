"""Boden fuer die App aufbereiten (nach boden_anime.py): Sammelbild, Graskachel, Landkarte und Bepflanzung.

  python boden_export.py <basis_dir> <tag>        erwartet <basis_dir>/{sommer,fruehling,herbst,winter}/

Schreibt apps/mobile/src/assets/terrain/meadow/{atlas_<season>,karte,gras}_<tag>.png und
apps/mobile/src/rendering/groundLayout.ts (je Jahreszeit: Ausschnitte im Sammelbild + Liste, was wo steht).
Insel und Bepflanzung sind in allen Jahreszeiten gleich, dazu kommen Extras (Schneemann, Kuerbisse, Laub ...).
Zeichenreihenfolge der Liste = von hinten nach vorn. Alles ist mit festem Startwert gewuerfelt.
"""
import json, math, os, random, sys

from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
APP = os.path.join(ROOT, "apps", "mobile", "src", "assets", "terrain", "meadow")
LAYOUT = os.path.join(ROOT, "apps", "mobile", "src", "rendering", "groundLayout.ts")
BASIS, TAG = sys.argv[1], sys.argv[2]
SCHATTENTON = {"spring": (28, 78, 44), "summer": (24, 66, 48), "autumn": (72, 48, 30), "winter": (52, 82, 150)}
SAISON = {"spring": "fruehling", "summer": "sommer", "autumn": "herbst", "winter": "winter"}
KA = json.load(open(f"{BASIS}/sommer/karte.json")); DK = json.load(open(f"{BASIS}/sommer/deko.json"))
G = KA["grid"]; PXK = 45.2548
DPX = DK["px_je_kachel"] / 2 / PXK   # Bildpunkte je Weltpixel der Einzelbilder
KPX = 2.0                            # ... und der Kueste
ATLAS_W = 2048
RAND = 3
KACHEL = dict(w=512, h=256, px=3)    # Graskachel in Weltpixeln, Bildpunkte je Weltpixel


def welt(gx, gy):
    return (gx - gy) * 32, (gx + gy) * 16


def halb(im):
    return im.convert("RGBa").resize((im.width // 2, im.height // 2), Image.LANCZOS).convert("RGBA")


def sauber(im):
    """Rechenreste (Alpha 1-3) entfernen."""
    im.putalpha(im.getchannel("A").point(lambda a: a if a > 3 else 0)); return im


# ---------------------------------------------------------------- Bildteile
def teile(SRC, ton):
    """-> {name: (Bild, Fusspunkt im Bild, Bildpunkte je Weltpixel)}, dazu die Kuestenstuecke mit Weltlage."""
    T_ = {}
    for name, (ax, ay) in json.load(open(f"{SRC}/deko.json"))["fuss"].items():
        im = sauber(halb(Image.open(f"{SRC}/deko_{name}.png").convert("RGBA"))); b = im.getbbox(); b = (b[0] - 2, b[1] - 2, b[2] + 2, b[3] + 2)
        assert b[0] > 0 and b[1] > 0 and b[2] < im.width and b[3] < im.height, name
        T_[name] = (im.crop(b), (ax * im.width - b[0], ay * im.height - b[1]), DPX)
    k = 4; w, h = 200, 100               # Schatten: flache Ellipse mit klarer Kante (Cel-Look)
    im = Image.new("L", (w * k, h * k), 0); ImageDraw.Draw(im).ellipse((4 * k, 4 * k, (w - 4) * k, (h - 4) * k), fill=78)
    s = Image.new("RGBA", (w, h), (*ton, 0)); s.putalpha(im.resize((w, h), Image.LANCZOS)); T_["schatten"] = (s, (w / 2, h / 2), 2.0)
    kueste = []
    for i in range(5):
        m = json.load(open(f"{SRC}/kueste_{i}.json")); im = sauber(halb(Image.open(f"{SRC}/kueste_{i}.png").convert("RGBA")))
        sp = 256
        for c in range(0, im.width, sp):
            q = im.crop((c, 0, min(im.width, c + sp + 1), im.height))
            a = q.getchannel("A").resize((1, q.height), Image.BOX).point(lambda v: 255 if v else 0); px = a.load()
            voll = q.getchannel("A").point(lambda v: 255 if v else 0); y = 0; laeufe = []
            zeile = [voll.crop((0, yy, q.width, yy + 1)).getbbox() is not None for yy in range(q.height)]
            while y < q.height:
                if zeile[y]:
                    e = y
                    while e < q.height and any(zeile[e:e + 24]):
                        e += 1
                    laeufe.append((y, e)); y = e
                y += 1
            for y0, y1 in laeufe:
                b = voll.crop((0, y0, q.width, y1)).getbbox(); n = f"kueste{len(kueste)}"
                # RAND Bildpunkte Nachbarbild ringsum: an den Schnittkanten scheint sonst eine Haarlinie durch
                T_[n] = (im.crop((c + b[0] - RAND, y0 - RAND, c + b[2] + RAND, y1 + RAND)), (0, 0), KPX); kueste.append((n, m["x0"] + (c + b[0]) / KPX, m["y0"] + y0 / KPX))
    return T_, kueste


def packen(T_):
    """Regal-Packung; -> Sammelbild und Ausschnitte."""
    x = y = zeile = 0; pos = {}
    for n in sorted(T_, key=lambda n: -T_[n][0].height):
        im = T_[n][0]
        if x + im.width + 2 > ATLAS_W:
            x, y, zeile = 0, y + zeile + 2, 0
        pos[n] = (x, y, im.width, im.height); x += im.width + 2; zeile = max(zeile, im.height)
    A = Image.new("RGBA", (ATLAS_W, y + zeile), (0, 0, 0, 0))
    for n, (x, y, b, h) in pos.items():
        A.paste(T_[n][0], (x, y))
        if n.startswith("kueste"):
            pos[n] = (x + RAND, y + RAND, b - 2 * RAND, h - 2 * RAND)
    return A, pos


# ---------------------------------------------------------------- Bepflanzung
def im_poly(p, Q):
    x, y = p; r = False
    for (ax, ay), (bx, by) in zip(Q, Q[1:] + Q[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            r = not r
    return r


def rand_abstand(p, Q):
    return min(math.hypot(p[0] - q[0], p[1] - q[1]) for q in Q)


def bepflanzen(saison):
    rnd = random.Random(4711); H = [tuple(p) for p in KA["kuesten"][0]]; HQ = H[::2]; out = []
    SCHATTEN = {"baum_a": 1.25, "baum_b": 1.3, "baum_c": 1.05, "kirsche": 1.15, "tanne_a": 1.35, "tanne_b": 1.1, "tanne_c": 0.8, "busch_a": 0.78, "busch_b": 0.62,
                "busch_c": 0.62, "schneemann": 0.72, "kuerbisse": 0.86, "fels_a": 1.05, "fels_b": 1.0, "fels_c": 1.3, "stumpf": 0.66, "stamm": 1.1}
    def setze(name, p, s=1.0):
        out.append((name, p, s))
    def frei(p, ab, liste):
        return all(math.hypot(p[0] - q[0], p[1] - q[1]) > ab + r for q, r in liste)
    belegt = []
    def streue(n, namen, ab, erlaubt, s=(0.9, 1.1), versuche=60, r=0.0):
        k = 0
        for _ in range(n * versuche):
            if k >= n:
                break
            p = (rnd.uniform(-5.5, G + 4), rnd.uniform(-5.5, G + 4))
            if erlaubt(p) and frei(p, ab, belegt):
                setze(rnd.choice(namen), p, rnd.uniform(*s)); belegt.append((p, r)); k += 1
        return k
    drin = lambda p, m=0.0: m <= p[0] <= G - m and m <= p[1] <= G - m
    hinten = lambda p: (p[0] < 0 or p[1] < 0) and p[0] < G + 0.2 and p[1] < G + 0.2
    land = lambda p, m: im_poly(p, H) and rand_abstand(p, HQ) > m
    # Wald an den hinteren Seiten: Baeume dicht, davor Buesche und Felsen; vorn nur Niedriges (verdeckt keine Gebaeude)
    wald = lambda p: hinten(p) and (p[0] < -1.0 or p[1] < -1.0) and land(p, 0.55)
    print("Baeume", streue(80, ["tanne_a", "tanne_a", "tanne_b", "tanne_b", "tanne_c", "baum_a", "baum_a", "baum_b", "baum_c", "kirsche"], 0.92, wald, (0.92, 1.12), 160),
          "Saum", streue(70, ["busch_a", "busch_a", "busch_b", "busch_c", "fels_b", "fels_a", "fels_c", "stumpf", "stamm", "pilze"], 0.62, lambda p: hinten(p) and not drin(p, -0.35) and land(p, 0.4), (0.85, 1.05), 160),
          "vorn", streue(64, ["busch_a", "busch_b", "busch_c", "fels_b", "fels_b", "fels_a", "stumpf", "gras_b", "gras_a", "blumen_g", "blumen_w", "tanne_c"], 1.0, lambda p: not hinten(p) and not drin(p, -0.7) and land(p, 0.5) and abs(p[0] - KA["steg"]) > 1.0, (0.85, 1.05), 160))
    # Kleine Inseln
    for i, (c, was) in enumerate(((KA["kuesten"][1], ("tanne_b", "fels_b", "blumen_w")), (KA["kuesten"][2], ("baum_c", "tanne_c", "blumen_r")), (KA["kuesten"][3], ("tanne_a", "tanne_c", "busch_a")))):
        m = (sum(p[0] for p in c) / len(c), sum(p[1] for p in c) / len(c))
        for n, d in zip(was, ((-0.35, -0.35), (0.65, -0.35), (-0.1, 0.75))):
            setze(n, (m[0] + d[0], m[1] + d[1]), 1.0)
    for n, dx, dy, s in (("tanne_c", -1.75, 0.55, 0.95), ("busch_a", -1.25, 1.30, 0.9), ("fels_b", -0.55, 1.90, 0.85), ("blumen_w", 0.35, 2.05, 1.0), ("blumen_b", 1.05, 1.75, 1.0)):
        setze(n, (KA["portal"][0] + dx, KA["portal"][1] + dy), s)      # Portalinsel: rund um das Tor, der Weg bleibt frei
    # Wiese: Blumen in kleinen Gruppen, Grasbueschel, Kiesel, Pilze (alles niedrig, liegt unter den Gebaeuden)
    for _ in range(46):
        c = (rnd.uniform(0.6, G - 0.6), rnd.uniform(0.6, G - 0.6)); f = rnd.choice(["blumen_w", "blumen_w", "blumen_r", "blumen_b", "blumen_g"])
        for _ in range(rnd.choice((1, 2, 2, 3))):
            p = (c[0] + rnd.uniform(-1.1, 1.1), c[1] + rnd.uniform(-1.1, 1.1))
            if drin(p, 0.3) and frei(p, 0.55, belegt):
                setze(f, p, rnd.uniform(0.85, 1.05)); belegt.append((p, 0.0))
    print("Wiese", streue(230, ["gras_a", "gras_a", "gras_b", "gras_b", "gras_b", "kiesel"], 0.9, lambda p: drin(p, 0.2), (0.8, 1.05)), streue(9, ["pilze"], 1.6, lambda p: drin(p, 1.0), (0.8, 0.95)))
    # Extras der Jahreszeit: eigener Startwert, damit die Bepflanzung oben immer dieselbe bleibt
    rnd = random.Random(1200 + len(saison)); vorn = lambda p: not hinten(p) and not drin(p, -0.75) and land(p, 0.62) and abs(p[0] - KA["steg"]) > 1.4
    saum = lambda p: hinten(p) and not drin(p, -0.4) and land(p, 0.45)
    ab = KA["hk"] * 1.225                             # Wasser liegt tiefer: im Bild um so viele Felder nach vorn versetzt
    weg = lambda p: not im_poly(p, H) and rand_abstand(p, HQ) > 1.3 and all(math.hypot(p[0] - q[0], p[1] - q[1]) > 1.6 and not im_poly(p, [tuple(k) for k in K]) for K in KA["kuesten"][1:] for q in K[::3])
    see = lambda p: weg(p) and weg((p[0] + ab, p[1] + ab)) and rand_abstand(p, HQ) < 7.5 and all(math.hypot(p[0] - f[0], p[1] - f[1]) > 2.2 for f in KA["seefelsen"]) and not (abs(p[0] - KA["steg"]) < 3.5 and p[1] > G)
    def streue_see(n):
        k = 0
        for _ in range(n * 200):
            p = (rnd.uniform(-11, G + 9), rnd.uniform(-11, G + 9))
            if k < n and see(p) and frei(p, 2.1, belegt):
                setze(rnd.choice(("scholle_a", "scholle_b", "scholle_b")), (p[0] + ab, p[1] + ab), rnd.uniform(0.75, 1.15)); belegt.append((p, 0.0)); k += 1
        return k
    EX = {"summer": lambda: (),
          "spring": lambda: (streue(26, ["blumen_r", "blumen_g", "pilze", "pilze"], 0.8, lambda p: drin(p, 0.3), (0.9, 1.05)), streue(70, ["blaetter"], 0.7, lambda p: land(p, 0.6) and not drin(p, 5.0), (0.85, 1.05))),
          "autumn": lambda: (streue(6, ["kuerbisse"], 0.72, vorn, (0.95, 1.05), 400, r=0.3), streue(3, ["kuerbisse"], 0.75, saum, (0.95, 1.05), r=0.3), streue(150, ["blaetter", "blaetter_b"], 0.7, lambda p: land(p, 0.6), (0.85, 1.05))),
          "winter": lambda: (streue(3, ["schneemann"], 1.1, vorn, (0.95, 1.0), 300, r=0.4), streue(2, ["schneemann"], 0.8, saum, (0.95, 1.0), 300, r=0.4), streue_see(26))}
    print(saison, "Extras", EX[saison]())
    im_weg = lambda n, p: not n.startswith("gras") and abs(p[0] - KA["bruecke"]) < 1.9 and 43.0 < p[1] < 49.6     # Weg zur Bruecke frei
    print("Weg frei:", [(n, round(p[0], 2), round(p[1], 2)) for n, p, _ in out if im_weg(n, p)]); out = [e for e in out if not im_weg(*e[:2])]
    out.sort(key=lambda e: e[1][0] + e[1][1])
    items = []
    for n, p, s in out:
        x, y = welt(*p)
        if n in SCHATTEN:
            items.append(("schatten", x + 5 * s, y + 1.5, SCHATTEN[n] * s * PXK / 100))
    for n, p, s in out:
        x, y = welt(*p); items.append((n, x, y, s))
    return items


# ---------------------------------------------------------------- Graskachel
def graskachel():
    """Kurze Halmbueschel als Masken: rot = dunkel, gruen = hell; waagrecht nahtlos, senkrecht frei (der Shader versetzt die Reihen)."""
    k = 2; w, h, px = KACHEL["w"], KACHEL["h"], KACHEL["px"] * k; rnd = random.Random(99)
    ch = [Image.new("L", (w * px, h * px), 0) for _ in range(2)]; dr = [ImageDraw.Draw(c) for c in ch]; punkte = []
    def halm(d, x, y, hh, nei, b):
        pts = [(x - b, y), (x + b, y), (x + b * 0.6 + nei * 0.5, y - hh * 0.55), (x + nei, y - hh), (x - b * 0.6 + nei * 0.35, y - hh * 0.5)]
        for ox in (-w, 0, w):
            d.polygon([((qx + ox) * px, qy * px) for qx, qy in pts], fill=255)
    while len(punkte) < 74:
        p = (rnd.uniform(0, w), rnd.uniform(14, h - 3))
        if all(min(abs(p[0] - q[0]), w - abs(p[0] - q[0])) ** 2 + (2 * min(abs(p[1] - q[1]), h - abs(p[1] - q[1]))) ** 2 > 46 ** 2 for q in punkte):
            punkte.append(p); d = dr[0] if rnd.random() < 0.62 else dr[1]; s = rnd.uniform(0.85, 1.2)
            for i in rnd.choice(((-1, 0, 1), (-1, 0, 1), (0, 1), (-1, 0))):
                halm(d, p[0] + i * 4.6 * s, p[1] + abs(i) * 1.0, (9.5 - 2.6 * abs(i)) * s, i * 3.4 * s, 2.1 * s)
    r, g = (c.resize((w * px // k, h * px // k), Image.LANCZOS) for c in ch)
    return Image.merge("RGB", (r, g, Image.new("L", r.size, 0)))


def main():
    os.makedirs(APP, exist_ok=True); zahl = lambda v, n=2: f"{round(v, n):g}"; bloecke = []
    graskachel().save(f"{APP}/gras_{TAG}.png", optimize=True)
    Image.open(f"{BASIS}/sommer/karte.png").convert("RGB").save(f"{APP}/karte_{TAG}.png", optimize=True)
    for saison, ordner in SAISON.items():
        T_, kueste = teile(f"{BASIS}/{ordner}", SCHATTENTON[saison]); A, pos = packen(T_); namen = list(pos); datei = f"{APP}/atlas_{saison}_{TAG}.png"; A.save(datei, optimize=True)
        items = [(namen.index(n), x, y, 1 / KPX) for n, x, y in kueste]
        for n, x, y, s in bepflanzen(saison):
            _, (ax, ay), px = T_[n]; items.append((namen.index(n), x - ax * s / px, y - ay * s / px, s / px))
        bloecke.append(f"  // Teile: {', '.join(n for n in namen if not n.startswith('kueste'))}, Kueste\n  {saison}: {{\n    sprites: {json.dumps([list(pos[n]) for n in namen], separators=(',', ':'))},\n"
                       f"    items: [{','.join(f'{i},{zahl(x, 1)},{zahl(y, 1)},{zahl(s, 4)}' for i, x, y, s in items)}],\n  }},\n")
        print(saison, "Sammelbild", A.size, "Teile", len(namen), "Stuecke", len(items), "KB", os.path.getsize(datei) // 1024)
    ecken = [welt(*p) for K in KA["kuesten"] for p in K]
    sicht = dict(minX=round(min(x for x, _ in ecken)) - 60, maxX=round(max(x for x, _ in ecken)) + 60, minY=round(min(y for _, y in ecken)) - 130, maxY=round(max(y for _, y in ecken)) + 130)
    with open(LAYOUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("// ERZEUGT von design/blender/_scripts/boden_export.py. Nicht von Hand aendern: Export neu laufen lassen.\n"
                f"/** Kartengroesse in Feldern, fuer die die Insel gebaut ist. */\nexport const GROUND_GRID = {G};\n"
                f"/** Insel samt Baeumen, Klippe und etwas Meer (Weltpixel): so weit laesst sich die Karte ziehen. */\nexport const GROUND_VIEW = {json.dumps(sicht).replace(chr(34), '')};\n"
                f"/** Portalinsel vor der Kueste (Kartenfeld der Mitte): dort steht das Dungeon-Tor. */\nexport const PORTAL_SPOT = {{ x: {KA['portal'][0]}, y: {KA['portal'][1]} }};\n"
                f"/** Lage der Landkarte: linke obere Ecke in Weltpixeln, Weltpixel je Bildpunkt. */\n"
                f"export const GROUND_MAP = {{ x0: {KA['x0']}, y0: {KA['y0']}, q: {KA['q']} }};\n"
                f"export const GROUND_TILE = {{ w: {KACHEL['w']}, h: {KACHEL['h']}, px: {KACHEL['px']} }};\n"
                "export interface GroundLayout {\n  /** Teile im Sammelbild der Jahreszeit: [x, y, Breite, Hoehe]. */\n  sprites: readonly (readonly [number, number, number, number])[];\n"
                "  /** Was wo steht, von hinten nach vorn: je vier Zahlen Teil, x, y (linke obere Ecke, Weltpixel), Massstab. */\n  items: readonly number[];\n}\n"
                "/** Je Jahreszeit: dieselbe Insel und Bepflanzung, eigenes Sammelbild, dazu Extras wie Schneemann oder Kuerbisse. */\n"
                f"export const GROUND_LAYOUTS: Record<'spring' | 'summer' | 'autumn' | 'winter', GroundLayout> = {{\n{''.join(bloecke)}}};\n")


if __name__ == "__main__":
    main()
