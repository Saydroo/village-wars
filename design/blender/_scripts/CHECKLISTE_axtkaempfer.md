# Checkliste — Axtkämpfer (Menschen Königreich, Einheit `axeman`)

Skript: `axtkaempfer_figur.py` (abgeleitet aus `speerkaempfer_figur.py`: gleicher Körper, Kopf,
Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/axeman/`.
Vorgabe: Spielwerte (aggressiver Nahkampf, ab Rathaus 3, 2 Plätze), Fraktionsblatt Menschen (große Axt).

## v01 — Referenz-Sheet (2026-12-24), wartet auf Abnahme

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Zopf** strohblond, hoch angesetzt, lang geflochten, blaues Band mit zwei Enden und Goldring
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

Offen:

- [ ] Abnahme des Sheets durch Ufuk.
- [ ] Vor- und Nachteile: Vorschlag 2026-12-24 (Mauern +100 %, Verteidigung +50 %, Schaden durch Wachtürme +50 %),
      erst nach Freigabe in `unit_matchups.units.axeman` eintragen.
- [ ] Posen, Bewegungen, App-Einbau.
- [ ] Stufen-Skins nach ART_STYLE 2.8.
