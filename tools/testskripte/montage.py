"""montage.py <ordner> <ziel.png> <breite je bild> name name ...: Handy-Fotos nebeneinander."""
import sys
from PIL import Image
o, z, b = sys.argv[1], sys.argv[2], int(sys.argv[3])
ims = [Image.open(f"{o}/{n}.png").convert("RGB") for n in sys.argv[4:]]
ims = [i.resize((b, round(i.height * b / i.width)), Image.LANCZOS) for i in ims]
out = Image.new("RGB", (sum(i.width + 12 for i in ims) - 12, max(i.height for i in ims)), (40, 40, 40)); x = 0
for i in ims: out.paste(i, (x, 0)); x += i.width + 12
out.save(z); print(out.size)
