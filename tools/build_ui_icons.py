"""Baut die App-Symbole aus den Blender-Renders: zuschneiden, quadratisch einpassen, verkleinern, Quellliste schreiben.

  python tools/build_ui_icons.py            alle Symbole aus design/blender/ui
Quelle: design/blender/ui/ui_symbol_<name>_vNN.png (design/blender/_scripts/ui_symbole.py), je Name zaehlt die hoechste Fassung.
Ziel:   apps/mobile/src/assets/ui/<name>.webp und apps/mobile/src/components/ui/iconSources.ts
"""
import glob, os, re
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC, DST = os.path.join(ROOT, "design/blender/ui"), os.path.join(ROOT, "apps/mobile/src/assets/ui")
PX, RAND = 192, 0.02

os.makedirs(DST, exist_ok=True)
neu = {}
for f in sorted(glob.glob(SRC + "/ui_symbol_*_v*.png")):
    neu[re.match(r"ui_symbol_(.+)_v\d+\.png", os.path.basename(f)).group(1)] = f
for name, f in sorted(neu.items()):
    im = Image.open(f).convert("RGBA")
    l, t, r, b = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    k = int(max(r - l, b - t) * (1 + 2 * RAND))
    q = Image.new("RGBA", (k, k)); q.paste(im.crop((l, t, r, b)), ((k - (r - l)) // 2, (k - (b - t)) // 2))
    q.resize((PX, PX), Image.LANCZOS).save(os.path.join(DST, name + ".webp"), quality=90, method=6, alpha_quality=100)
zeilen = "\n".join(f"  {n}: require('../../assets/ui/{n}.webp')," for n in sorted(neu))
with open(os.path.join(ROOT, "apps/mobile/src/components/ui/iconSources.ts"), "w", encoding="utf-8", newline="\n") as o:
    o.write("// Erzeugt von tools/build_ui_icons.py, nicht von Hand aendern.\nexport const ICONS = {\n" + zeilen + "\n} as const;\nexport type IconName = keyof typeof ICONS;\n")
print(len(neu), "Symbole,", sum(os.path.getsize(os.path.join(DST, n + ".webp")) for n in neu) // 1024, "KB")
