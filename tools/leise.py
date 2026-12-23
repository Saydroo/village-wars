# -*- coding: utf-8 -*-
"""SCHONBETRIEB: schwere Arbeit (Blender, Tests, Typpruefungen) so starten, dass nebenbei gespielt werden kann.

  python tools/leise.py <befehl> [argumente ..]      Befehl samt aller Unterprozesse schonend ausfuehren
  python tools/leise.py --emulator                   den laufenden Emulator nachtraeglich schonend stellen

In Skripten: gleichzeitig(3) = wie viele Prozesse gerade erlaubt sind, starten(cmd) = schonender Popen.
Laeuft ein Spiel: 1 Prozess, 4 Threads, niedrigste Prioritaet auf CPU und Grafikkarte.
Sonst: hoechstens halber Prozessor und niedrigere Prioritaet als normale Programme.
"""
import ctypes, os, shutil, subprocess, sys

SPIELE = ("arkascended.exe", "cs2.exe")            # weitere Spiele hier ergaenzen (klein geschrieben)
IDLE, BELOW_NORMAL = 0x40, 0x4000                   # Windows-Prioritaetsklassen, Unterprozesse erben sie


def spiel_laeuft():
    if os.name != "nt":
        return False
    r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace").stdout.lower()
    return any(f'"{s}"' in r for s in SPIELE)


def gleichzeitig(normal):
    """Erlaubte Zahl gleichzeitiger Prozesse; vor jedem Start neu fragen, dann wirkt ein Spielstart sofort."""
    return 1 if spiel_laeuft() else normal


def _drosseln(griff, spiel):
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    n = os.cpu_count() or 4
    frei = min(4, n) if spiel else max(2, n // 2)
    maske = ((1 << frei) - 1) << (n - frei)         # die hinteren Threads, vorne bleibt Platz fuer das Spiel
    h = ctypes.c_void_p(griff)
    ok = k.SetPriorityClass(h, IDLE if spiel else BELOW_NORMAL) and k.SetProcessAffinityMask(h, ctypes.c_size_t(maske))
    # Grafikkarte: 0 = nur wenn sonst niemand rechnet, 1 = unter normal (gilt je Prozess, wird nicht vererbt)
    gpu = ctypes.WinDLL("gdi32").D3DKMTSetProcessSchedulingPriorityClass(h, 0 if spiel else 1)
    return bool(ok), gpu == 0


def starten(cmd, **kw):
    p = subprocess.Popen(cmd, creationflags=(IDLE if os.name == "nt" else 0), **kw)
    if os.name == "nt":
        p.leise = _drosseln(int(p._handle), spiel_laeuft())
    return p


def emulator():
    """Der Emulator startet als geplante Aufgabe, deshalb wird er im Lauf gedrosselt: halbe Threads, niedrige Prioritaet."""
    r = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace").stdout
    pids = [int(z.split('","')[1]) for z in r.splitlines() if z.lower().startswith('"qemu-system')]
    k = ctypes.WinDLL("kernel32", use_last_error=True); k.OpenProcess.restype = ctypes.c_void_p
    for pid in pids:
        h = k.OpenProcess(0x0200 | 0x0400, False, pid)   # Einstellungen setzen und lesen
        print("Emulator", pid, "schonend (Prozessor, Grafik):", _drosseln(h, False) if h else "kein Zugriff")
        k.CloseHandle(ctypes.c_void_p(h))
    return 0 if pids else "Emulator laeuft nicht"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--emulator":
        raise SystemExit(emulator())
    raise SystemExit(starten([shutil.which(sys.argv[1]) or sys.argv[1], *sys.argv[2:]]).wait())
