"""blatt_video.py <video> <ziel.png> <von> <bis> <schritt> [spalten] [breite]: Einzelbilder ziehen (Blender, gedrosselt) und auf ein Blatt legen"""
import glob, os, shutil, subprocess, sys, tempfile
from PIL import Image, ImageDraw
v, z, a, b, s = sys.argv[1:6]; n = int(sys.argv[6]) if len(sys.argv) > 6 else 8; br = int(sys.argv[7]) if len(sys.argv) > 7 else 236
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.abspath(H + "/../../../Werkzeuge"); d = tempfile.mkdtemp()
subprocess.run([sys.executable, W + "/../Village-Wars/tools/leise.py", W + "/Blender/blender-5.2.6-windows-x64/blender.exe", "-b", "--factory-startup", "--python", H + "/vid_schritt.py", "--", os.path.abspath(v), d, a, b, s], capture_output=True)
l = sorted(glob.glob(d + "/t_*.png")); h = round((br - 4) * 1600 / 720) + 4
o = Image.new("RGB", (n * br, ((len(l) + n - 1) // n) * h))
for i, p in enumerate(l):
    im = Image.open(p).convert("RGB").resize((br - 4, h - 4), Image.LANCZOS); ImageDraw.Draw(im).text((4, 4), os.path.basename(p)[2:-4], fill="yellow"); o.paste(im, ((i % n) * br, (i // n) * h))
o.save(z); shutil.rmtree(d); print(len(l), "Bilder", o.size)
