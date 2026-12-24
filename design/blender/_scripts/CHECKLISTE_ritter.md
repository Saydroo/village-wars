# Checkliste — Ritter (Menschen Königreich, Einheit `knight`)

Skript: `ritter_figur.py` (abgeleitet aus dem abgenommenen `militia_figur.py`: gleicher Körper,
Kopf, Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/knight/`.
Vorgabe: BRIEFING (Nahkampf-Tank, ab Rathaus 4, langsam), Fraktionsblatt Menschen (Plattenrüstung,
Schwert, blauer Schild mit Goldkreuz).

## v02 — neue Person (abgenommen 2026-12-24)

Nur Haut, Gesicht und Haar sind neu (ART_STYLE 2.9, Vorschlag von Ufuk freigegeben), Ausrüstung wie v01:

- [x] **Person:** dunkelhäutiger Mann um die 40, tiefbraune Haut, ruhiger, ernster Blick.
- [x] **Gesicht:** dunkelbraune Augen, flache kräftige Brauen, breite Nase, volle Unterlippe.
- [x] **Bart:** schwarzer Vollbart bis zu den Koteletten, am Kinn spitz; Haar kurz, unter dem Helm nur der Ansatz.

Prüfungen streng: LIPPE-SICHTBAR 18/27/27 % vom Schnauzer (höchstens 50); Augen und Brauen frei; sprite_qa 4/4 OK.
Blau als größte Fläche: Front 23 %, 3/4 14 %, Seite 31 %, Rücken 34 %. Die Bilder im Spiel zeigen seit 2026-12-24 v02.

## v01 — Referenz-Sheet (abgenommen 2026-12-23)

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Helm** aus Stahl: offenes Gesicht mit Goldrand, hochgeklapptes Visier mit zwei
      Sehschlitzen, Goldbolzen an den Schläfen, Goldreif um die Kuppel.
- [x] **Helmbusch** königsblau, 5 Büschel, nach hinten geschwungen = das EINE Signatur-Accessoire.
- [x] **Helmdecke**: blauer Stoff unter dem Goldreif über Hinterkopf und Nacken, gezackter
      Goldsaum. Nicht weglassen: ohne sie ist von der Seite und in 3/4 Stahl die größte Fläche (2.2).
- [x] **Gesicht**: bis v01 blaue Augen, honigblonder Schnauzer und Kinnbart; **ab v02 siehe unten**.
- [x] **Rüstung** aus Stahl: gestufte Schulterplatten, Armschienen, Panzerhandschuhe mit
      ausgestellter Stulpe, Plattenstiefel; Goldränder.
- [x] **Waffenrock** königsblau mit Goldkreuz auf der Brust und Goldsaum, dunkelblaue Schärpe mit
      Goldschnalle (kein Lederriemen, er würde die blaue Fläche teilen).
- [x] **Umhang** königsblau bis zur Wade, weite Falten, Goldsaum.
- [x] **Langschwert** rechts: 74 % der Körperhöhe, Hohlkehle, Goldparier und Goldknauf.
- [x] **Dreieckschild** links: blau, Goldkreuz, goldene Innenlinie, Stahlrand; hinten Holz mit Griff.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,52; SCHWERT-FREI +0,022; SCHILD-FREI +0,174;
AUGEN-FREI und PONY-FREI in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 23 % | 13 % | 31 % | 34 % |
| Stahl | 5 % | 10 % | 7 % | 5 % |

Offen:

- [x] Abnahme des Sheets durch Ufuk (2026-12-23).
- [x] Posen v01 (Stehen, Laufen, Angriff, Sieg) gebaut, siehe unten.
- [ ] Abnahme der Posen durch Ufuk.
- [ ] Danach: Bildfolgen in 4 Richtungen, App-Einbau.
- [ ] Stufen-Skins nach ART_STYLE 2.8 (Namen im BRIEFING: Knappe bis Legendärer Champion).

## Posen v01 (2026-12-23), warten auf Abnahme

`ritter_figur.py -- <out> pose pose=idle|walk|attack|victory` → `menschen_knight_<pose>-az45/az135_v01.png`,
Übersicht `menschen_knight_posen_v02.png`. Ohne `pose=` bleibt das Referenz-Sheet pixelgleich (geprüft).

- [x] **Stehen:** Schwert aufrecht neben dem Körper, nach außen geneigt; Schild seitlich.
- [x] **Laufen:** Schwert waagrecht zur Seite, Schild vorn, Umhang weht nach hinten.
- [x] **Angriff:** Schwert steil neben dem Kopf ausgeholt, breiter Stand, Kampfschrei.
- [x] **Sieg:** Schwert senkrecht in den Himmel, Schild erhoben.

Regeln für jede weitere Pose und die Bildfolgen:

- Klingen-Flachseite nach +x: so steht sie in az45 UND az135 nie auf der Kante.
- Winkel Knauf/Unterarm mindestens 58 Grad, sonst stößt der Knauf an die breite Stulpe.
- Schild weit links (Faust x ≤ -0,84), sonst ist er von hinten nicht zu sehen.
- Schulterplatten drehen zu 55 % mit dem Oberarm mit (`PLATTE_MIT`), der Umhang weht über `wehen`.

Prüfungen streng, ohne `soft`; Augen, Brauen und Mund überall 0 verdeckt; sprite_qa 8/8 OK.

| Pose | Schwert frei | Schild frei | Größte Fläche Blau az45 / az135 | Größte Fläche Stahl az45 / az135 |
|---|---|---|---|---|
| Stehen | +0,094 | +0,138 | 19 % / 33 % | 9 % / 5 % |
| Laufen | +0,018 | +0,200 | 17 % / 32 % | 6 % / 7 % |
| Angriff | +0,025 | +0,206 | 23 % / 34 % | 5 % / 6 % |
| Sieg | +0,013 | +0,082 | 21 % / 32 % | 7 % / 6 % |

## Bewegungen v02 (2026-12-23, flüssig und mit zwei Angriffen)

Auftrag (Ufuk): „5-mal krasser … viel flüssiger angreifen … mehrere Animationen … nicht wie
eine Spielzeugfigur". Die abgenommene Figur bleibt unverändert, nur die Bewegung ist neu.
Zeitlinien in `bewegung_daten.py`, Skelett und Prüfung in `einheit_bewegung.py`, Export mit
`python einheit_export.py knight rendern` und `… packen` (je Richtung ein Sammelbild, App: `unitSheets.ts`).

| Bewegung | Bilder | Tempo | Inhalt |
|---|---|---|---|
| Stehen | 8 | 6/s | atmet, Umhang und Federbusch schwingen |
| Laufen | 12 | 15/s | federnder Schritt, Umhang weht |
| Angriff | 30 | 16/s | 1. schräger Hieb mit Ausfallschritt, 2. Wirbelhieb im Sprung |
| Sieg | 14 | 14/s | Sprung mit Schwert zum Himmel (nur von vorn) |
| Umfallen | 9 | 14/s | kippt nach hinten, bleibt liegen |

- Berührungen laut Prüfung nur Knauf an der eigenen Panzerhand und beim Durchziehen Hand am Waffenrock (gewollt).

**Gelernt (gilt für alle Einheiten):**
- Jede Bewegung von VORN (az45) UND HINTEN (az135) ansehen, az315/az225 sind die Spiegelbilder.
- Keine Hand auf dem Rücken: beim Ausholen Rumpfdrehung `d` höchstens −18° und Faust vor der Schulter (y ≥ 0,14).
- Keine lose Hand neben dem Kopf: Unterarm muss in jedem Bild zu sehen sein.
- Bildausschnitt `ortho` je Clip so groß, dass Klinge und Schweif nie den Rand berühren (`packen` bricht sonst ab).
- [ ] Bewegungen v02: Abnahme durch Ufuk offen.

## Export und Prüfung v02 (abgenommen 2026-12-24)

- Alle 73 Bilder in vier Richtungen neu gerendert, Posenblatt `menschen_knight_posen_v02`. Ausrüstung, Posen und Bewegungen wie v01.
- `sprite_qa`: 264 Einzelbilder und 8 Posenbilder ohne Warnung; `augen_pruefen.py`: 64 Bildpaare, 0 auffällig; Blau in jeder Pose größte Fläche.
- Augenregel `auge_am_rand` gilt auch für ihn, Grenze 78 statt 62 Grad: Im Wirbelhieb (Angriff 20 und 21) dreht er der
  Rückenkamera das Gesicht zu, dort müssen beide Augen bleiben; bei 19 und 22 stünde sonst ein weißer Fleck am Helmrand.
- Er steht auch auf Titelbild, Siegesbild und in den Kopfbildern der Menüs: nach jeder Änderung `tools/build_ui_kopfbilder.py`.
