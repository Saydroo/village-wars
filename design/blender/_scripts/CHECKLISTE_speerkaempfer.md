# Checkliste — Speerkämpfer (Menschen Königreich, Einheit `spearman`)

Skript: `speerkaempfer_figur.py` (abgeleitet aus `ritter_figur.py`: gleicher Körper, Kopf,
Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/spearman/`.
Vorgabe: Spielwerte (Nahkampf, ab Rathaus 2, Bonus gegen Reiter), Fraktionsblatt Menschen (langer Speer).

## v02 — neue Person (abgenommen 2026-12-24)

Nur Haut, Gesicht und Haarfarbe sind neu (ART_STYLE 2.9, Vorschlag von Ufuk freigegeben), Ausrüstung und Frisur wie v01:

- [x] **Person:** junger Inder, warme braune Haut, keckes Grinsen mit einer hochgezogenen Braue.
- [x] **Gesicht:** bernsteinbraune Augen, kräftige schwarze Brauen, etwas längere Nase, kurzer Kinnbart.
- [x] **Haar:** schwarzbraun mit warmem Glanz.

Prüfungen streng: Augen und Brauen frei; sprite_qa 4/4 OK. Blau als größte Fläche: Front 23 %, 3/4 15 %, Seite 21 %,
Rücken 41 %. Die Bilder im Spiel zeigen seit 2026-12-24 v02.

## v01 — Referenz-Sheet (abgenommen 2026-12-23)

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Kopftuch** königsblau mit Stirnplatte aus Stahl (Goldstern, zwei Goldnieten), hinten geknotet,
      zwei lange flatternde Bänder mit Goldkante = das EINE Signatur-Accessoire.
- [x] **Haar** (v01 kupferrot, ab v02 schwarzbraun): wilde Tolle über der Stirnplatte, alle Spitzen zur selben Seite geschwungen,
      eine Strähne fällt über die Platte; Zacken an Schläfen und Nacken.
- [x] **Gesicht**: bis v01 glatt rasiert, türkise Augen, Grinsen; **ab v02 siehe unten**.
- [x] **Flügelspeer** rechts: 125 % der Körperhöhe, Stahlblatt mit Grat, Goldflügel, blauer Wimpel
      mit Goldkante, Stahlschuh am Boden.
- [x] **Turmschild** links: hoch, gewölbt, blau mit Goldstern und goldener Innenlinie, Stahlrand; hinten Holz.
- [x] **Rüstung** leicht: je eine Schulterplatte und Beinschienen aus Stahl, Leder an Armen und Füßen.
- [x] **Waffenrock** königsblau mit Goldstern und Goldsaum, blaues Halstuch, dunkelblaue Schärpe
      (kein Lederriemen: mit ihm war von vorn Braun die größte Fläche).

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,64; SPEER-FREI +0,032; SCHILD-FREI +0,204;
AUGEN-FREI und PONY-FREI in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 22 % | 15 % | 21 % | 41 % |
| Braun (Haar, Leder, Holz) | 14 % | 11 % | 11 % | 13 % |
| Stahl | 5 % | 7 % | 7 % | 6 % |

Offen:

- [x] Abnahme des Sheets durch Ufuk (2026-12-23).
- [x] Posen v01 gebaut, siehe unten.
- [ ] Bewegungen, App-Einbau.
- [ ] Stufen-Skins nach ART_STYLE 2.8.

## Posen v01 (2026-12-23), warten auf Abnahme

`speerkaempfer_figur.py -- <out> pose pose=idle|walk|attack|victory` → `menschen_spearman_<pose>-az45/az135_v01.png`,
Übersicht `menschen_spearman_posen_v02.png`. Ohne `pose=` bleibt das Referenz-Sheet gleich (geprüft, höchstens 1/255 Rauschen).

- [x] **Stehen:** Speer steht neben ihm auf dem Boden, Schild seitlich.
- [x] **Laufen:** Speer schräg vor dem Körper, Blatt außen oben, Schild vorn, Bänder wehen nach hinten.
- [x] **Angriff:** Ausfallschritt, der Speer stößt nach vorn, Schild deckt, Kampfschrei.
- [x] **Sieg:** Speer senkrecht in den Himmel gereckt, Schild erhoben.

Regeln für jede weitere Pose und die Bildfolgen:

- Der Speer bleibt gleich lang, nur die Griffstelle wandert (`GRIFF`: + = näher am Blatt).
- Flachseite des Blatts so drehen, dass sie in az45 UND az135 zu sehen ist (nie auf der Kante).
- Winkel Schaft/Unterarm mindestens 55 Grad, sonst läuft der Schaft durch die Armschiene.
- Speer immer auf der rechten Seite (+x) = in beiden Spielansichten vorn; nie quer vor Gesicht oder Rücken.
- Wimpel zur Seite (+x) wehen lassen, nach hinten steht er in az135 auf der Kante.

Prüfungen streng, ohne `soft`; Augen, Brauen und Mund überall 0 verdeckt; sprite_qa 8/8 OK.

| Pose | Schaft frei | Schild frei | Größte Fläche Blau az45 / az135 | Nächstgrößte (Braun) az45 / az135 |
|---|---|---|---|---|
| Stehen | +0,069 | +0,157 | 21 % / 46 % | 13 % / 10 % |
| Laufen | +0,097 | +0,229 | 18 % / 47 % | 13 % / 10 % |
| Angriff | +0,053 | +0,234 | 17 % / 45 % | 13 % / 10 % |
| Sieg | +0,018 | +0,128 | 20 % / 45 % | 12 % / 10 % |

## Bewegungen v01 (2026-12-23), warten auf Abnahme

Zeitlinien in `bewegung_daten.py` (`"spearman"`), Export `python einheit_export.py spearman rendern` / `packen`.

- [x] **Stehen** (8 Bilder), **Laufen** (12): Speer wippt außen mit, Wimpel und Bänder wehen nach hinten.
- [x] **Angriff** (30): 1. Ausfallschritt mit geradem Stoß, der Schaft gleitet durch die Hand; 2. Sprung und Stoß von oben.
- [x] **Jubel** (14), **Umfallen** (9): der Speer rutscht durch die Hand und liegt neben ihm.

Regeln, die beim Bauen aufgefallen sind:

- Das hintere Ende des Speers darf nicht in den Bauch: beim Ausholen Brustdrehung höchstens −18 Grad, Faust vor der Schulter.
- Der Rock wird über Oberschenkel, Knie und Schiene geschoben (`ueber_bein`), sonst sticht das Knie im Ausfallschritt durch.
- Der Lichtblitz liegt von beiden Kameras aus hinter dem Speer, damit das Blatt frei bleibt.

## Export und Prüfung v02 (abgenommen 2026-12-24)

- Alle 73 Bilder in vier Richtungen neu gerendert, Posenblatt `menschen_spearman_posen_v02`. Ausrüstung, Posen und Bewegungen wie v01.
- `sprite_qa`: 264 Einzelbilder und 8 Posenbilder ohne Warnung; `augen_pruefen.py`: 64 Bildpaare, 0 auffällig; Blau in jeder Pose größte Fläche.
- Augenregel `auge_am_rand` gilt auch für ihn: Im Angriff (3, 16, 19) stand das Auge von hinten als weißer Punkt am Gesichtsrand.
