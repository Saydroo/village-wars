# Checkliste — Axtkämpfer (Menschen Königreich, Einheit `axeman`)

Skript: `axtkaempfer_figur.py` (abgeleitet aus `speerkaempfer_figur.py`: gleicher Körper, Kopf,
Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/axeman/`.
Vorgabe: Spielwerte (aggressiver Nahkampf, ab Rathaus 3, 2 Plätze), Fraktionsblatt Menschen (große Axt).

## v02 — Referenz-Sheet (2026-12-24)

v01 abgenommen; danach Wunsch von Ufuk: kein Stoffband im Haar (wirkte zu weiblich). v02 ist sonst gleich.

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Zopf** strohblond, hoch angesetzt, lang geflochten, Lederriemen am Ansatz und Goldring am Ende, KEIN Stoffband
      = das EINE Signatur-Accessoire.
- [x] **Haar**: wild zurückgeworfene Mähne, zwei lose Strähnen in der Stirn, schmaler geschorener Streifen über dem Ohr.
- [x] **Gesicht**: eisblaue Anime-Augen, Narbe auf der Stirn, zwei blaue Kriegsstriche je Wange,
      gefletschte Zähne, kurzer kantiger Vollbart mit Schnauzer (lang geflochten sah er wie ein Zwerg aus).
- [x] **Doppelaxt** rechts, zweihändig: 92 % der Körperhöhe, zwei große Stahlblätter mit heller Schneide,
      Goldfassung mit blauem Stein, Dorn, blaues Tuch unter dem Kopf. Kein Schild, kein Helm.
- [x] **Kleidung**: blaue Tunika mit goldenem Zackensaum, dicker heller Fellkragen, dunkelblaue Schärpe mit runder
      Stahlschnalle (Goldstern), kurzer ausgefranster Umhang, blaue Schulterplatte mit drei Dornen nur links,
      Lederarmschienen, Stiefel mit Fellstulpen.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,40; AXT-FREI +0,167 (Schaft +0,050); UMHANG-FREI +0,025;
ZOPF-FREI +0,246; AUGEN-FREI in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK; size_check 257/257 OK.
Umriss-Test: Axt 17° nach außen und 20° nach vorn geneigt, sonst verschmilzt sie in der 3/4-Ansicht mit dem Kopf.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 17 % | 12 % | 11 % | 20 % |
| Braun (Leder, Holz, Umrisse) | 5 % | 4 % | 9 % | 7 % |
| Haut | 5 % | 5 % | 7 % | 2 % |
| Blond | 3 % | 4 % | 6 % | 3 % |
| Fell und Stahl | 3 % | 4 % | 7 % | 4 % |

Ohne Umhang und mit Stahlplatte war von der Seite Fell/Stahl größer als Blau.

- [x] Vor- und Nachteile freigegeben und eingetragen (Mauern +100 %, Verteidigung +50 %, Schaden durch Wachtürme +50 %).
- [ ] Offen: Stufen-Skins nach ART_STYLE 2.8.

## Posen v01 (2026-12-24), warten auf Abnahme

Aufruf: `axtkaempfer_figur.py -- <ordner> pose pose=idle|walk|attack|victory`. Übersicht: `menschen_axeman_posen_v01.png`.

- [x] **Stehen:** Axt steht rechts neben ihm auf dem Knauf, linke Faust an der Hüfte.
- [x] **Laufen:** Axt einhändig rechts getragen, linke Faust pumpt, Zopf, Umhang und Tuch wehen nach hinten.
- [x] **Angriff:** Ausfallschritt, Axt über der rechten Schulter ausgeholt, linke Faust vorn, Kampfschrei.
- [x] **Sieg:** Axt senkrecht in den Himmel gereckt, linke Faust geballt.

Regeln für jede weitere Pose und die Bildfolgen:

- Axt immer rechts (+x); beidhändig greift die linke Faust mindestens 0,30 unter der rechten und liegt VOR dem Bauch.
- Ein Schaft nach rechts oben zeigt in az45 und az135 genau zur Kamera: für Standbilder steil halten, Blatt breit entlang ±y.
- Beidhändig reicht der linke Arm nur bei |Faust − Schulter| ≤ 0,734; `setze_axt` lässt die Hand dafür am Schaft gleiten.

Prüfungen streng, ohne `soft`; Augen und Mund überall 0 von Ausrüstung verdeckt; sprite_qa 8/8 OK.

| Pose | Axt frei | Schaft frei | Umhang frei | Größte Fläche Blau az45 / az135 | Nächstgrößte (Braun, Haut) az45 | Nächstgrößte (Hell) az135 |
|---|---|---|---|---|---|---|
| Stehen | +0,227 | +0,074 | +0,025 | 15 % / 21 % | 5 % | 10 % |
| Laufen | +0,153 | +0,087 | +0,052 | 12 % / 24 % | 10 % | 10 % |
| Angriff | +0,345 | +0,052 | +0,045 | 12 % / 25 % | 5 % | 9 % |
| Sieg | +0,327 | +0,023 | +0,047 | 17 % / 23 % | 8 % | 9 % |

## Bewegungen v01 (2026-12-24), warten auf Abnahme

Zeitlinien in `bewegung_daten.py` (`"axeman"`), Export `python einheit_export.py axeman rendern` / `packen`.

- [x] **Stehen** (8 Bilder): stützt sich auf die Axt, atmet, Blick wandert. **Laufen** (12): Sturmlauf, Axt wippt rechts.
- [x] **Angriff** (30): 1. beidhändiger Rundhieb wie beim Baumfällen; 2. Sprung und Spalthieb von oben.
- [x] **Jubel** (14): Sprung mit hochgereckter Axt, danach Faust ballen. **Umfallen** (9): die Axt liegt flach neben ihm.
- [x] Zopf, Umhang, Axttuch und Mähne schwingen nach (Federn in `bild()`).

Regeln, die beim Bauen aufgefallen sind:

- Der Rock muss über die Fellstulpen (Knie 0,265, Schaft 0,285), sonst sticht im Sprung Fell durch.
- Der Umhang wird mit 0,13 Abstand über die Beine geschoben; wo er den Rock berührt, liegt Blau auf Blau.
- Beim Umfallen legt sich der Zopf neben den Kopf, sonst steckt er im Boden.
