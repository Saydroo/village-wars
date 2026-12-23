# Checkliste — Speerkämpfer (Menschen Königreich, Einheit `spearman`)

Skript: `speerkaempfer_figur.py` (abgeleitet aus `ritter_figur.py`: gleicher Körper, Kopf,
Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/spearman/`.
Vorgabe: Spielwerte (Nahkampf, ab Rathaus 2, Bonus gegen Reiter), Fraktionsblatt Menschen (langer Speer).

## v01 — Referenz-Sheet (2026-12-23), wartet auf Abnahme

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Kopftuch** königsblau mit Stirnplatte aus Stahl (Goldstern, zwei Goldnieten), hinten geknotet,
      zwei lange flatternde Bänder mit Goldkante = das EINE Signatur-Accessoire.
- [x] **Haar** kupferrot: wilde Tolle über der Stirnplatte, alle Spitzen zur selben Seite geschwungen,
      eine Strähne fällt über die Platte; Zacken an Schläfen und Nacken.
- [x] **Gesicht**: jung, glatt rasiert, türkise Anime-Augen, Grinsen.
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

- [ ] Abnahme des Sheets durch Ufuk.
- [ ] Danach Posen und Bewegungen (von vorn UND hinten ansehen), dann App-Einbau.
- [ ] Stufen-Skins nach ART_STYLE 2.8.
