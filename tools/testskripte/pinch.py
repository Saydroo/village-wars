"""pinch.py <auf|zu> [y]: zwei Finger auf dem Emulator auseinander- oder zusammenziehen (Emulator-Konsole, Bereich 0..32767)."""
import os, subprocess, sys, time
ADB = [os.path.expanduser("~/AppData/Local/Android/Sdk/platform-tools/adb.exe"), "-s", "emulator-5554", "emu", "event", "send"]
richtung = sys.argv[1]; Y = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
d = (110, 400) if richtung == "auf" else (400, 110); N = 10
def sende(*ev):
    r = subprocess.run(ADB + list(ev), capture_output=True, text=True, timeout=10); t = (r.stdout + r.stderr).strip()
    if t != "OK": print(t[:200])
for i in range(N + 1):
    h = d[0] + (d[1] - d[0]) * i / N; ev = []
    for slot, x in ((0, 540 - h), (1, 540 + h)):
        ev.append(f"EV_ABS:ABS_MT_SLOT:{slot}")
        if i == 0: ev.append(f"EV_ABS:ABS_MT_TRACKING_ID:{slot + 10}")
        ev += [f"EV_ABS:ABS_MT_POSITION_X:{int(x * 32767 / 1080)}", f"EV_ABS:ABS_MT_POSITION_Y:{int(Y * 32767 / 2400)}", "EV_ABS:ABS_MT_PRESSURE:1024"]
    if i == 0: ev.append("EV_KEY:BTN_TOUCH:1")
    sende(*ev, "EV_SYN:0:0"); time.sleep(0.03)
sende("EV_ABS:ABS_MT_SLOT:0", "EV_ABS:ABS_MT_TRACKING_ID:-1", "EV_ABS:ABS_MT_SLOT:1", "EV_ABS:ABS_MT_TRACKING_ID:-1", "EV_KEY:BTN_TOUCH:0", "EV_SYN:0:0")
