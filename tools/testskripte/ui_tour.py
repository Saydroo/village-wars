"""ui_tour.py <ordner> <name:Text1>Text2 ...>: tippt sich ueber Beschriftungen durch die App und fotografiert.
Beispiel: ui_tour.py ausgabe/ui_neu "05_shop:Menü>Shop" ; "@x,y" tippt auf eine Stelle, "<" = Zurueck-Knopf der App (‹ Dorf / Zurück)."""
import html, os, re, subprocess, sys, time
ADB = [os.path.expanduser("~/AppData/Local/Android/Sdk/platform-tools/adb.exe"), "-s", "emulator-5554"]
def adb(*a, roh=False):
    r = subprocess.run(ADB + list(a), capture_output=True, timeout=60).stdout
    return r if roh else r.decode("utf-8", "replace")
def knoten():
    for _ in range(4):
        adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
        x = adb("exec-out", "cat", "/sdcard/ui.xml")
        out = []
        for n in re.findall(r"<node [^>]*>", x):
            t = html.unescape(re.search(r' text="([^"]*)"', n).group(1)); d = html.unescape(re.search(r'content-desc="([^"]*)"', n).group(1))
            b = list(map(int, re.findall(r"\d+", re.search(r'bounds="([^"]*)"', n).group(1))))
            if t or d: out.append((t, d, b))
        if out: return out
        time.sleep(0.6)
    return []
def tippe(ziel):
    if ziel.startswith("@"):
        x, y = ziel[1:].split(","); adb("shell", "input", "tap", x, y); return True
    if ziel == "<": ziel = "zurück|‹ Dorf"
    alt = [z.strip().lower() for z in ziel.split("|")]
    for _ in range(3):
        k = knoten()
        for genau in (True, False):
            for t, d, b in k:
                for z in alt:
                    if any((s.lower() == z) if genau else (z in s.lower()) for s in (t, d) if s):
                        adb("shell", "input", "tap", str((b[0] + b[2]) // 2), str((b[1] + b[3]) // 2)); return True
        time.sleep(0.8)
    print("   nicht gefunden:", ziel); return False
def foto(p):
    open(p, "wb").write(adb("exec-out", "screencap", "-p", roh=True))
if __name__ == "__main__":
    ordner = sys.argv[1]; os.makedirs(ordner, exist_ok=True)
    for s in sys.argv[2:]:
        name, _, weg = s.partition(":")
        ok = all([tippe(z) or False for z in weg.split(">") if z and not time.sleep(0.7)]); time.sleep(1.6)
        if name: foto(os.path.join(ordner, name + ".png")); print(name, "ok" if ok else "FEHLT")
