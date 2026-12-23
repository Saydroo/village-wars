"""Baut Kopfbilder der Bildschirme, Schmuckteile und das Hintergrundmuster der Oberflaeche.

  python tools/build_ui_kopfbilder.py
Kopfbild = Insel der Jahreszeit (suche_inseln.py) mit dem passenden abgenommenen Gebaeude und unseren Figuren,
dazu Schmuckteile aus ui_schmuck.py. Es zaehlt immer die hoechste Fassung eines Bilds.
Ziel: apps/mobile/src/assets/ui/kopf/*.webp und apps/mobile/src/components/ui/headerSources.ts
"""
import glob, math, os, re, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageChops, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D, DST = ROOT + "/design/blender", ROOT + "/apps/mobile/src/assets/ui/kopf"
W, H, UE = 1080, 540, 2                    # Ausgabe und Ueberabtastung
ZEITEN = {"fruehling": "spring", "sommer": "summer", "herbst": "autumn", "winter": "winter"}
HIMMEL = {"tag": ("#3F86DE", "#BFE6FA"), "abend": ("#3B4FA8", "#FFC98F"), "gold": ("#3A66B8", "#FFE3A0"), "lila": ("#3A2A78", "#C9A2F0"), "nacht": ("#170F38", "#5A3A9C")}
MEER = {"spring": "#3DB2D4", "summer": "#36A9CE", "autumn": "#3A9ABD", "winter": "#3E95C2"}
SPAN = 15.0                                # so viele Kacheln breit ist das Bild


def neu(muster):
    f = sorted(glob.glob(f"{D}/{muster}"), key=lambda p: int(re.search(r"_v(\d+)\.png$", p).group(1)))
    assert f, muster
    im = Image.open(f[-1]).convert("RGBA")
    return im.crop(im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox())


geb = lambda typ, n: neu(f"buildings/{typ}_anime/menschen_{typ.replace('_', '-')}_l{n:02d}_v*.png")
fig = lambda typ, pose: neu(f"units/{typ}/menschen_{typ}_{pose}_v*.png")
schmuck = lambda n: neu(f"ui/schmuck/ui_schmuck_{n}_v*.png")
wolke = lambda n: neu(f"ui/szenen/ui_szene_wolke_{n}_v*.png")
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def setze(bild, im, x, y, b=None, h=None, spiegel=False, schatten=0.0, deck=1.0):
    """Mitte unten bei (x, y) in Ausgabepunkten, Breite oder Hoehe in Ausgabepunkten."""
    f = (b * UE / im.width) if b else (h * UE / im.height)
    im = im.resize((max(1, round(im.width * f)), max(1, round(im.height * f))), Image.LANCZOS)
    if spiegel:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if deck < 1:
        im.putalpha(im.getchannel("A").point(lambda a: round(a * deck)))
    if schatten:
        s = Image.new("RGBA", bild.size); r = im.width * schatten / 2
        ImageDraw.Draw(s).ellipse((x * UE - r, y * UE - r * 0.36 - 3 * UE, x * UE + r, y * UE + r * 0.36 - 3 * UE), fill=(20, 28, 60, 74)); bild.alpha_composite(s)
    px, py = round(x * UE - im.width / 2), round(y * UE - im.height)
    ebene = Image.new("RGBA", bild.size); ebene.paste(im, (px, py)); bild.alpha_composite(ebene)


def himmel(art, meer):
    o, u = map(rgb, HIMMEL[art]); im = Image.new("RGBA", (W * UE, H * UE)); d = ImageDraw.Draw(im); hz = round(0.60 * H * UE)
    for y in range(hz):
        k = (y / hz) ** 0.9; d.line((0, y, W * UE, y), fill=tuple(round(a + (b - a) * k) for a, b in zip(o, u)) + (255,))
    d.rectangle((0, hz, W * UE, H * UE), fill=rgb(meer) + (255,))
    st = Image.new("RGBA", im.size); ds = ImageDraw.Draw(st); cx, cy, r = W * UE / 2, 0.52 * H * UE, W * UE
    for i in range(14):                     # Strahlen hinter dem Gebaeude
        a = math.pi * 2 * i / 14 + 0.1; ds.polygon([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a)), (cx + r * math.cos(a + 0.20), cy + r * math.sin(a + 0.20))], fill=(255, 255, 255, 30))
    ds.rectangle((0, hz, W * UE, H * UE), fill=(0, 0, 0, 0)); im.alpha_composite(st)
    return im


INSEL = {k: {z: neu(f"ui/szenen/ui_szene_insel_{k}_{z}_v*.png") for z in ZEITEN} for k in "abc"}


def szene(insel, zeit, art, teile):
    im = himmel(art, MEER[ZEITEN[zeit]]); nacht = art == "nacht"
    for n, x, y, b in (("a", 120, 250, 360), ("c", 975, 215, 400), ("b", 640, 150, 250)):
        setze(im, wolke(n), x, y, b=b, deck=0.45 if nacht else 0.95)
    setze(im, INSEL[insel][zeit], W / 2, H + 118, b=W * 1.04)
    for fn in teile:
        fn(im)
    return im.resize((W, H), Image.LANCZOS).convert("RGB")


G = lambda typ, n, x=540, y=470, b=330: lambda im: setze(im, geb(typ, n), x, y, b=b)
F = lambda typ, pose, x, y=480, h=190, sp=False: lambda im: setze(im, fig(typ, pose), x, y, h=h, spiegel=sp, schatten=0.62)
X = lambda n, x, y, b, s=0.9: lambda im: setze(im, schmuck(n), x, y, b=b, schatten=s)
SZENEN = {
    "shop": ("a", "tag", [G("trade_post", 5), F("militia", "victory-az45", 300, 474), X("truhe_auf", 780, 478, 150)]),
    "labor": ("c", "lila", [G("research_lab", 6, y=476, b=290), F("archer", "idle-az45", 312, 478), F("militia", "idle-az45", 770, 480, 184, True)]),
    "clan": ("b", "abend", [G("clan_castle", 5, y=474, b=320), F("knight", "idle-az45", 300, 482, 206), F("archer", "idle-az45", 780, 480, 188, True)]),
    "held": ("a", "gold", [G("hero_hall", 5, y=474, b=350), F("knight", "victory-az45", 292, 484, 226), F("militia", "victory-az45", 796, 482, 210, True)]),
    "armee": ("a", "tag", [G("barracks", 5, y=474, b=330), F("knight", "idle-az45", 268, 482, 206), F("militia", "victory-az45", 372, 492, 186), F("archer", "idle-az45", 786, 482, 192, True)]),
    "quests": ("b", "tag", [G("barracks", 3, y=472, b=340), F("militia", "idle-az45", 300, 480, 194), X("truhe_zu", 782, 478, 140)]),
    "pass": ("c", "gold", [X("lorbeer", 540, 470, 330, 0), X("truhe_auf", 540, 474, 210), F("archer", "victory-az45", 320, 482, 214), F("knight", "victory-az45", 766, 484, 218, True)]),
    "erfolge": ("a", "gold", [X("lorbeer", 540, 476, 330, 0), F("knight", "victory-az45", 540, 470, 246), F("militia", "victory-az45", 312, 482, 190), F("archer", "victory-az45", 772, 482, 196, True)]),
    "rangliste": ("b", "abend", [X("podest", 540, 486, 470, 0), F("knight", "victory-az45", 540, 356, 200), F("archer", "victory-az45", 392, 400, 176), F("militia", "victory-az45", 690, 428, 172, True)]),
    "dungeon": ("c", "nacht", [X("dungeontor", 540, 462, 330, 0), F("knight", "idle-az135", 330, 492, 200), F("archer", "idle-az135", 750, 492, 186)]),
    "event": ("a", "tag", [G("town_hall", 4, y=474, b=330), F("archer", "victory-az45", 300, 480, 204), X("truhe_zu", 792, 480, 140)]),
}


def kopfbild(name):
    """Ein Bildschirm in allen vier Jahreszeiten."""
    insel, art, teile = SZENEN[name]
    for z, season in ZEITEN.items():
        szene(insel, z, art, teile).save(f"{DST}/{name}_{season}.webp", quality=80, method=6)


if __name__ == "__main__":
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from leise import gleichzeitig              # nur so viele Prozesse, wie neben einem Spiel vertretbar sind
    os.makedirs(DST, exist_ok=True)
    with ProcessPoolExecutor(gleichzeitig(5)) as pool:
        list(pool.map(kopfbild, SZENEN))
    masse = {}
    for n, b in (("band_blau", 760), ("band_rot", 760), ("band_grau", 760), ("ecke", 132), ("truhe_zu", 420), ("truhe_auf", 420), ("lorbeer", 640), ("podest", 700), ("dungeontor", 520)):
        im = schmuck(n); im = im.resize((b, round(im.height * b / im.width)), Image.LANCZOS); im.save(f"{DST}/{n}.webp", quality=88, method=6, alpha_quality=95); masse[n] = im.size
    for n, typ, pose, sp in (("jubel_ritter", "knight", "victory-az45", True), ("jubel_miliz", "militia", "victory-az45", False), ("jubel_schuetze", "archer", "victory-az45", False)):
        im = fig(typ, pose); im = im.transpose(Image.FLIP_LEFT_RIGHT) if sp else im
        im = im.resize((round(im.width * 330 / im.height), 330), Image.LANCZOS); im.save(f"{DST}/{n}.webp", quality=88, method=6, alpha_quality=95); masse[n] = im.size
    n = 900; q = Image.new("L", (n, n)); d = ImageDraw.Draw(q)      # Strahlenkranz hinter Belohnungen, nach aussen auslaufend
    for i in range(12):
        a = math.pi * 2 * i / 12; d.polygon([(n / 2, n / 2)] + [(n / 2 + n * math.cos(a + b), n / 2 + n * math.sin(a + b)) for b in (-0.13, 0.13)], fill=255)
    q = q.resize((n // 2, n // 2), Image.LANCZOS); g = Image.radial_gradient("L").resize((n // 2, n // 2)).point(lambda v: max(0, min(255, round((178 - v) * 1.9))))
    p = Image.new("RGBA", q.size, (255, 241, 190, 0)); p.putalpha(ImageChops.multiply(q, g)); p.save(f"{DST}/strahlen.webp", quality=80, method=6, alpha_quality=90); masse["strahlen"] = p.size
    k = 168; q = Image.new("L", (k * 4, k * 4)); d = ImageDraw.Draw(q); m = k * 2      # Hintergrundmuster: Rauten mit Sternen, nahtlos
    for a, b in (((0, m), (m, 0)), ((m, 0), (4 * k, m)), ((4 * k, m), (m, 4 * k)), ((m, 4 * k), (0, m))):
        d.line((a, b), fill=26, width=10)
    stern = lambda cx, cy, r: [(cx + (r if i % 2 == 0 else r * 0.42) * math.sin(math.pi * i / 4), cy - (r if i % 2 == 0 else r * 0.42) * math.cos(math.pi * i / 4)) for i in range(8)]
    d.polygon(stern(m, m, 74), fill=30)
    for x in (0, 4 * k):
        for y in (0, 4 * k):
            d.polygon(stern(x, y, 74), fill=30)
    p = Image.new("RGBA", (k, k), (190, 215, 255, 0)); p.putalpha(q.resize((k, k), Image.LANCZOS)); p.save(f"{DST}/muster.webp", lossless=True)
    z = ["// Erzeugt von tools/build_ui_kopfbilder.py, nicht von Hand aendern.", "import type { MapSeason } from '@village-wars/shared';", "", "export type HeaderArt = " + " | ".join(f"'{n}'" for n in SZENEN) + ";",
         "export const HEADERS: Record<HeaderArt, Record<MapSeason, number>> = {"]
    pfad = "../../assets/ui/kopf/"
    z += [f"  {n}: {{ " + ", ".join(f"{s}: require('{pfad}{n}_{s}.webp') as number" for s in ZEITEN.values()) + " }," for n in SZENEN] + ["};", "", "/** Schmuckteile: Bild und Seitenverhaeltnis (Breite / Hoehe). */", "export const DECOR = {"]
    z += [f"  {n}: {{ src: require('{pfad}{n}.webp') as number, ratio: {b / h:.3f} }}," for n, (b, h) in masse.items()] + ["} as const;", "", f"export const PATTERN = require('{pfad}muster.webp') as number;"]
    open(ROOT + "/apps/mobile/src/components/ui/headerSources.ts", "w", encoding="utf-8", newline="\n").write("\n".join(z) + "\n")
    print(len(glob.glob(DST + "/*.webp")), "Bilder,", sum(os.path.getsize(f) for f in glob.glob(DST + "/*.webp")) // 1024, "KB")
