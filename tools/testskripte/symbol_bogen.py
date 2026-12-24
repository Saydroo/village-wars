"""symbol_bogen.py <ordner> <ausgabe.png> [namen]: alle ui_*.png als Kontrollbogen, gross und in Spielgroesse (40 px)."""
import glob, os, sys
from PIL import Image, ImageDraw
d, out = sys.argv[1:3]; nur = sys.argv[3].split(",") if len(sys.argv) > 3 else None
l = [f for f in sorted(glob.glob(d + "/ui_*.png")) if not nur or os.path.basename(f)[3:-4] in nur]
n = 9 if len(l) > 24 else 6; z = 190 if n == 9 else 290
im = Image.new("RGB", (n * z, -(-len(l) // n) * (z + 14)), "#F4E6C6"); dr = ImageDraw.Draw(im)
for i, f in enumerate(l):
    a = Image.open(f).convert("RGBA"); x, y = (i % n) * z, (i // n) * (z + 14)
    dr.rectangle((x + z - 52, y, x + z, y + 52), fill="#2A5AA0")
    g = a.resize((z - 44, z - 44), Image.LANCZOS); im.paste(g, (x + 2, y + 20), g)
    k = a.resize((44, 44), Image.LANCZOS); im.paste(k, (x + z - 48, y + 4), k)
    dr.text((x + 4, y + 4), os.path.basename(f)[3:-4], fill="#333")
im.save(out); print(len(l), im.size)
