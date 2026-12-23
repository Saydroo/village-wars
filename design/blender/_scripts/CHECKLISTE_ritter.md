# Checkliste — Ritter (Menschen Königreich, Einheit `knight`)

Skript: `ritter_figur.py` (abgeleitet aus dem abgenommenen `militia_figur.py`: gleicher Körper,
Kopf, Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/knight/`.
Vorgabe: BRIEFING (Nahkampf-Tank, ab Rathaus 4, langsam), Fraktionsblatt Menschen (Plattenrüstung,
Schwert, blauer Schild mit Goldkreuz).

## v01 — Referenz-Sheet (2026-12-23), wartet auf Abnahme

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Helm** aus Stahl: offenes Gesicht mit Goldrand, hochgeklapptes Visier mit zwei
      Sehschlitzen, Goldbolzen an den Schläfen, Goldreif um die Kuppel.
- [x] **Helmbusch** königsblau, 5 Büschel, nach hinten geschwungen = das EINE Signatur-Accessoire.
- [x] **Helmdecke**: blauer Stoff unter dem Goldreif über Hinterkopf und Nacken, gezackter
      Goldsaum. Nicht weglassen: ohne sie ist von der Seite und in 3/4 Stahl die größte Fläche (2.2).
- [x] **Gesicht**: blaue Anime-Augen, honigblonder Schnauzer mit hochgezogenen Spitzen, Kinnbart.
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

- [ ] Abnahme des Sheets durch Ufuk.
- [ ] Danach: Posen (Stehen, Laufen, Angriff, Sieg), Bildfolgen in 4 Richtungen, App-Einbau.
      In den Posen den Schild seitlicher halten, damit er den Körper in 3/4 nicht verdeckt.
- [ ] Stufen-Skins nach ART_STYLE 2.8 (Namen im BRIEFING: Knappe bis Legendärer Champion).
