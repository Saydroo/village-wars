"""Kleine Inseln fuer die Gegnersuche: gleicher Boden, gleiche Klippe und Baeume wie die Dorfkarte, je Jahreszeit.

  blender -b --factory-startup --python suche_inseln.py -- insel <a,b,c> <ausgabeordner> [fruehling|herbst|winter]

Die Doerfer darauf setzt die App aus den Stufenbildern der Gebaeude zusammen; Standorte: PLAETZE in tools/build_ui_szenen.py.
"""
import json, os, sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from boden_anime import *
import boden_anime as B
import town_hall_anime as T

ORT, RES_, TZ_ = 14.6, 1460, -0.15                 # 100 px je Kachel
WIESE = {"fruehling": ("#8CD058", "#A6DF68", "#78C04E", "#8AE2E4", "#F6FEFF"), "sommer": ("#82C250", "#97D05C", "#6DB046", "#74D6DF", "#F2FDFF"),
         "herbst": ("#B5B04A", "#DBBB54", "#9B9F41", "#82CBD0", "#FBFAF0"), "winter": ("#DEEAF9", "#F0F7FF", "#C9DAF1", "#A6DDED", "#FFFFFF")}[JAHR]
for k, h in zip(("w_base", "w_hell", "w_dunkel"), WIESE):
    BASE_PAL[k] = (h, (0.62, 0.72, 0.90) if JAHR == "winter" else (0.62, 0.74, 0.82), 0, False)
BASE_PAL["flach"] = (WIESE[3], None, 0, True); BASE_PAL["schaum"] = (WIESE[4], None, 0, True)

# (Teil aus DEKO, Bild-rechts, zur Kamera) in Kacheln ab Inselmitte; die Mitte bleibt frei fuer das Dorf
FORM = {
    "a": dict(r=5.1, seed=3, deko=[("tanne_a", -3.5, -2.6), ("tanne_b", -2.4, -3.5), ("baum_a", 3.0, -3.0), ("tanne_c", 4.1, -1.7), ("baum_c", -4.3, -0.7), ("busch_a", 4.2, 0.9),
                                   ("fels_b", -3.9, 1.7), ("blumen_w", 2.9, 2.9), ("busch_b", -2.4, 3.4), ("gras_a", 0.4, 4.2), ("tanne_c", 0.6, -4.3)]),
    "b": dict(r=5.0, seed=8, deko=[("baum_b", -3.3, -2.8), ("kirsche", 3.5, -2.4), ("tanne_a", 0.9, -4.0), ("tanne_b", 2.2, -3.7), ("busch_c", -4.3, 0.4), ("fels_c", 4.2, 0.6),
                                   ("stamm", 2.5, 3.2), ("blumen_r", -3.3, 2.5), ("gras_b", -1.2, 4.0), ("tanne_c", -4.2, -1.3)]),
    "c": dict(r=5.0, seed=12, deko=[("tanne_a", -2.6, -3.4), ("tanne_a", -3.8, -2.0), ("tanne_b", -1.4, -4.1), ("tanne_b", 3.6, -2.4), ("baum_c", 2.4, -3.5), ("fels_a", 4.2, 0.3), ("tanne_c", 4.4, -1.0),
                                    ("busch_b", 3.3, 2.6), ("blumen_b", -3.6, 2.2), ("fels_b", -4.3, 0.2), ("gras_a", 1.0, 4.1)]),
}


def setze(fn, c):
    alt = set(bpy.data.objects.keys()); fn()
    for ob in bpy.data.objects:
        if ob.name not in alt and ob.type == "MESH":
            ob.data.transform(Matrix.Translation(Vector(c)))


def insel_bauen(f):
    P = insel(GRID / 2, GRID / 2, f["r"], f["seed"])
    klippe(P, 0, 60 + f["seed"])
    w = bpy.data.objects["k0_wiese"]; w.data.materials[0] = mat("w_base")
    rnd = random.Random(f["seed"])
    for i in range(7):                             # Farbflecken der Wiese
        a, q = rnd.uniform(0, 2 * math.pi), f["r"] * math.sqrt(rnd.uniform(0.02, 0.5))
        flach(f"fleck{i}", R_SCR * q * math.cos(a) + TO_CAM * q * math.sin(a), rnd.uniform(0.9, 1.7), rnd.uniform(0.6, 1.1), "w_hell" if i % 2 else "w_dunkel", seed=i + f["seed"] * 9, z=0.006 + 0.002 * i, n=17, olw=0, zack=0.22)
    N = [normale(P, i) for i in range(len(P))]
    for n, d, z, m in (("flach", 0.95, -HK - 0.02, "flach"), ("schaum", 0.40, -HK, "schaum"), ("innen", 0.24, -HK + 0.01, "flach")):   # Flachwasser und Schaumkante
        w = wellen(f["seed"] + len(n), (3, 5, 8), 0.10); bm = bmesh.new()
        bm.faces.new([bm.verts.new(b3((x + nx * (d + w(i / len(P))), y + ny * (d + w(i / len(P)))), z)) for i, ((x, y), (nx, ny)) in enumerate(zip(P, N))])
        mk("w_" + n, bm, m, smooth=False, olw=0, shadow=False)
    for name, u, v in f["deko"]:
        setze(DEKO[name], R_SCR * u + TO_CAM * v)


if __name__ == "__main__":
    os.makedirs(ARGV[2], exist_ok=True)
    for k in ARGV[1].split(","):
        sc = szene(ORT, RES_, TZ_, hoehe=3.0)
        insel_bauen(FORM[k]); add_outlines(); bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(ARGV[2], f"ui_szene_insel_{k}_{JAHR}_v01.png"); bpy.ops.render.render(write_still=True)
        print("INSEL", k, JAHR)
