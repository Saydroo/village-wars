"""ui_schnell.py <ordner> <name ...>: oeffnet Bildschirme ueber feste Tipp-Punkte (1080x2400) und fotografiert sie, etwa 3 s je Bild.
name = labor shop quests erfolge pass schritte clan rang dungeon einst menue bauen armee dorf; "+s" am Namen scrollt vorher nach unten."""
import io, os, subprocess, sys, time
from PIL import Image
ADB = [os.path.expanduser("~/AppData/Local/Android/Sdk/platform-tools/adb.exe"), "-s", "emulator-5554"]
MENUE = {"labor": (157, 1538), "held": (411, 1538), "inventar": (667, 1538), "shop": (923, 1538), "quests": (157, 1855), "erfolge": (411, 1855), "pass": (667, 1855), "schritte": (923, 1855),
         "clan": (157, 2175), "rang": (411, 2175), "dungeon": (667, 2175), "einst": (923, 2175)}
DORF = {"menue": (742, 2205), "bauen": (965, 2205), "armee": (330, 2205), "clan2": (535, 2205)}
adb = lambda *a: subprocess.run(ADB + list(a), capture_output=True, timeout=30).stdout
tap = lambda p, w: (adb("shell", "input", "tap", str(p[0]), str(p[1])), time.sleep(w))
def dorf_da():
    """Nur tippen, wenn die Dorf-Leiste frei liegt (Angriff orange, Bauen gruen). Sonst trifft der Tipp Knoepfe offener Fenster, etwa "Einlagern"."""
    for _ in range(3):
        i = Image.open(io.BytesIO(adb("exec-out", "screencap", "-p"))).convert("RGB")
        (r1, g1, b1), (r2, g2, b2) = i.getpixel((48, 2230)), i.getpixel((860, 2230))
        if r1 > 200 and r1 > g1 + 60 > b1 + 60 and g2 > 120 and g2 > r2 + 40 and g2 > b2 + 40: return
        time.sleep(0.7)
    sys.exit(f"\nABBRUCH: Dorf-Leiste nicht frei {(r1, g1, b1)} {(r2, g2, b2)}, nichts getippt")
o = sys.argv[1]; os.makedirs(o, exist_ok=True)
for n in sys.argv[2:]:
    n, s, _ = n.partition("+")
    if n != "dorf": dorf_da()
    if n in MENUE: tap(DORF["menue"], 0.7); tap(MENUE[n], 1.5)
    elif n in DORF: tap(DORF[n], 1.0)
    if s: adb("shell", "input", "swipe", "540", "1700", "540", "900", "250"); time.sleep(0.9)
    open(f"{o}/{n}{'_s' if s else ''}.png", "wb").write(adb("exec-out", "screencap", "-p")); print(n, end=" ", flush=True)
    if n != "dorf": adb("shell", "input", "keyevent", "4"); time.sleep(0.7)
print()
