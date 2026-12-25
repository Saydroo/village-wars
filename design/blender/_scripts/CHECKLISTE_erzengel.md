# Checkliste — Erzengel (Menschen Königreich, Einheit `archangel`)

Skript: `erzengel_figur.py` (abgeleitet aus der abgenommenen `heilerin_figur.py`, Rüstung nach `schildtraegerin_figur.py`,
offene Hand nach `magier_figur.py`: gleicher Körper, Kopf, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/archangel/`.
Vorgabe: `docs/EINHEITEN_PLAN.md` (hellhäutige Frau, ab Rathaus 10, heilt und schlägt zu), ART_STYLE 2.8 (Stufe 10 „Göttlich"), 2.9 (Vielfalt).

## v01 — Referenz-Sheet (2026-12-25), wartet auf Abnahme

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Person:** hellhäutige Frau um die 30, eisblaue Augen, Sommersprossen, ruhiger, bestimmter Blick mit leichtem Lächeln.
- [x] **Haar** kupferrot; zwei lange gewellte Strähnen vor den Schultern, mit Goldringen gebündelt = Signatur.
- [x] **Helm** königsblau mit Goldrand und Goldgrat, vorn fünf Eiskristalle (Kristallkrone), an den Schläfen Goldfedern.
- [x] **Heiligenschein** golden, schwebt frei über dem Helm.
- [x] **Flügel** groß: königsblaue Deckfedern, Goldkante, weiße Schwungfedern mit eisblauen Spitzen.
- [x] **Rüstung:** Stahlkragen, zweilagige Schulterplatten, Armschienen, Hüftplatten und Stiefel, alles mit Goldrand.
- [x] **Waffenrock** wadenlang königsblau mit doppeltem Goldsaum, Goldstern mit Flügeln auf der Brust, Gürtel mit Kristallschnalle.
- [x] **Kristallschwert** rechts: 76 % der Körperhöhe, Parierstange aus Goldfedern.
- [x] **Lichtkugel** schwebt über der offenen linken Hand, Goldring und zwei Lichtfunken.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,40 mit Helm; SCHWERT-FREI +0,013; KUGEL-FREI +0,089; LOCKEN-FREI +0,122;
FLUEGEL-FREI +0,084; SCHEIN-FREI +0,116; Augen, Brauen und Mund in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK; size_check 257/257.

| Größte zusammenhängende Fläche ohne Umrisslinien | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 8 % | 9 % | 35 % | 35 % |
| zweitgrößte (Haar, Haut oder Weiß) | 5 % | 6 % | 5 % | 1 % |

Regeln:

- **Helm nicht weglassen:** Nur mit Diadem war das rote Haar von vorn, schräg und von der Seite größer als Blau.
- **Blauer Teil der Flügel groß lassen,** sonst ist von hinten Weiß die größte Fläche.
- **Federn wie Schindeln schräg stellen** (`feder`): Flach übereinander schneiden sie sich, das Blau wirkt zerknittert.
  Am Flügelbug weniger kurze Federn.
- **Lichtfunken aus zwei gekreuzten Sternen** (`funke`): Einer allein ist von der Seite ein Splitter.
- **Glanzpunkte der Augen flach** (wie beim Magier).

## Vorschlag Werte (wartet auf Freigabe, noch nicht in der Config)

`archangel`: `"heal_per_second": 20`, `"hp": 300` (statt 400); `"archangel": { "damage_vs_percent": { "unit": -50 } }`

Kampfcode: Heilen und Zuschlagen zugleich geht schon (`healAlly`). Exklusive Einheiten konnten bisher nie heilen, weil
`normalizeExclusive` den Wert fest auf 0 setzte; das ist behoben und ändert ohne Config-Wert nichts.

Dorf Stufe 10, Armee zu 80 % voll, 6 Ritter, 5 Axtkämpfer, Rest wie genannt (Zerstörung / Überlebende in %):

| Armee | jetzt | Vorschlag |
|---|---|---|
| 24 Bogenschützen | 82 / 22 | |
| 1 Erzengel, 16 Bogenschützen | 87 / 32 | 90 / 39 |
| 2 Erzengel, 8 Bogenschützen | 82 / 21 | 91 / 39 |
| 3 Erzengel | 82 / 11 | 88 / 21 |

Dungeon mit Boss (Truppenstufe 8, je 100 Läufe, Siege in %):

| Armee | Schwer (Erzengel: Vorschlag) | Albtraum jetzt | Albtraum Vorschlag |
|---|---|---|---|
| Bogenschützen | 91 | 33 | |
| 2 Heilerinnen | 99 | 31 | |
| 4 Magier | 98 | 36 | |
| 1 Erzengel | 100 | 23 | 41 |
| 2 Erzengel | 100 | 39 | 31 |
| 4 Erzengel | 100 | 98 | 42 |
| 8 Erzengel | 100 | 100 | 81 |

Verworfen: Heilung ohne Nachteil (Albtraum mit 2 Erzengeln 91 %), 400 Leben (mit 4 Erzengeln 70 %), 25 Heilung (mit 4 Erzengeln 79 %),
+50 % gegen Verteidigung (nur im Dorf stärker, dort ist sie schon vorn).
