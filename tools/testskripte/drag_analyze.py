import sys, glob
from PIL import Image, ImageChops, ImageStat
d = sys.argv[1]; fps = float(sys.argv[2]) if len(sys.argv) > 2 else 30
fs = sorted(glob.glob(d + "/f_*.png"))
prev = None; series = []
for i, f in enumerate(fs):
    im = Image.open(f).convert("L")
    w, h = im.size
    im = im.crop((0, int(h * 0.22), w, int(h * 0.88))).resize((w // 4, int(h * 0.66) // 4))
    if prev is not None:
        series.append(ImageStat.Stat(ImageChops.difference(im, prev)).mean[0])
    prev = im
thr = 4.0
moving = [i for i, v in enumerate(series) if v > thr]
print("frames", len(fs), "fps", fps)
print("diff:", " ".join(f"{v:.0f}" for v in series))
if moving:
    print(f"Bewegung von Frame {moving[0]+1} ({(moving[0]+1)/fps:.2f}s) bis {moving[-1]+1} ({(moving[-1]+1)/fps:.2f}s), Dauer {(moving[-1]-moving[0]+1)/fps:.2f}s, bewegte Frames {len(moving)}")
