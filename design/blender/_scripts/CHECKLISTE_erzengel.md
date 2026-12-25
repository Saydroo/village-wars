# Checkliste — Erzengel (Menschen Königreich, Einheit `archangel`)

Skript: `erzengel_figur.py` (abgeleitet aus der abgenommenen `heilerin_figur.py`, Rüstung nach `schildtraegerin_figur.py`,
offene Hand nach `magier_figur.py`: gleicher Körper, Kopf, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/archangel/`.
Vorgabe: `docs/EINHEITEN_PLAN.md` (hellhäutige Frau, ab Rathaus 10, heilt und schlägt zu), ART_STYLE 2.8 (Stufe 10 „Göttlich"), 2.9 (Vielfalt).

## v03 — Referenz-Sheet (2026-12-25), wartet auf Abnahme

v03 = v02 mit weißen statt blauen Flügeln (Wunsch von Ufuk: normale weiße Engelsflügel, das Gold bleibt), sonst unverändert.

v01 wurde abgelehnt: „viel zu schlicht", „viel epischer und cooler", „nicht so freundlich". Nicht dorthin zurückbauen.

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Person:** hellhäutige Frau um die 30, leuchtend eisblaue Augen, zusammengezogene Brauen, strenger Mund,
      goldene Kriegszeichen unter den Augen. Kein Lächeln, keine Sommersprossen.
- [x] **Haar** kupferrot, vorn je drei spitze, geschwungene Strähnen über der Brust. Keine Zöpfe, keine Goldringe.
- [x] **Helm** aus blauem Email: Goldrand mit Stirnspitze und Wangenplatten, Goldkamm, Krone aus fünf Eiskristallen,
      hohe Helmflügel an den Schläfen, Schwingen-Relief bis zum Hinterkopf.
- [x] **Strahlenkranz** hinter dem Kopf: zwei Goldringe, 17 Strahlen, fünf Eiskristalle.
- [x] **Vier Flügel, weiß:** großes Paar hoch aufgerichtet, kleines Paar nach unten. Drei Weißtöne für die Federlagen, Goldspitzen,
      goldene Vorderkante mit Kralle und Kristall am Bug, goldene Fassung am Rücken.
- [x] **Rüstung** elfenbeinhell, blau und gold: blauer Kragen, dreilagige Schulterplatten mit Golddornen, Brustkristall mit
      Goldschwingen, Dornfedern an den Armschienen, Hüftplatten, Panzerschuhe mit Goldspitze.
- [x] **Schlachtrock** königsblau mit doppeltem Goldsaum und Goldwappen, vorn kürzer mit spitzer Bahn, hinten bodenlang.
- [x] **Flammenschwert** rechts: breite Kristallklinge im Flammenmantel, mit Flammen 92 % der Körperhöhe.
- [x] **Heiliges Feuer** brennt über der offenen linken Hand (heilt).

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,26 mit Helm; SCHWERT-FREI +0,015; KUGEL-FREI +0,079; LOCKEN-FREI +0,100;
FLUEGEL-FREI +0,059; SCHEIN-FREI +0,053; Augen, Brauen und Mund in 0/315/45 frei; sprite_qa 4/4 OK; size_check 257/257.

Größte zusammenhängende Fläche ohne Umrisslinien. Gemessen wird die Figur ohne Flügel (Aufruf mit `ohnefluegel`):

| Ansicht | Front | 3/4 | Seite | Rücken | az45 | az135 | az225 | az315 |
|---|---|---|---|---|---|---|---|---|
| Blau | 3 % | 4 % | 4 % | 10 % | 4 % | 5 % | 5 % | 4 % |
| zweitgrößte ohne Flügel | 2 % | 2 % | 3 % | 2 % | 2 % | 2 % | 2 % | 2 % |
| Weiß mit Flügeln | 5 % | 8 % | 7 % | 5 % | 13 % | 8 % | 6 % | 12 % |

Mit Flügeln ist Weiß außer am Rücken größer als Blau. Das weicht von ART_STYLE 2.2 ab und folgt aus dem Wunsch nach weißen Flügeln.

Regeln:

- **Kein weiteres Gold oder Weiß vorn auf Rock und Brust:** Blau ist dort nur knapp die größte Fläche. Ein größeres
  Rockwappen zerschneidet das Blau.
- **Helm nicht weglassen:** Nur mit Diadem war das rote Haar von vorn, schräg und von der Seite größer als Blau.
- **Flammen am Schwert als eine Fläche je Farbe** (`flammenmantel`): Einzelne Zungen sahen aus wie Holzscheite.
  `FLAMME` 0 bis 2 pi lässt sie für Bildfolgen an der Klinge hochwandern und schließt nahtlos.
- **Keine Haarstacheln seitlich am Helm:** Sie sahen aus wie Fell und verdeckten die Schultern.
- **Federn wie Schindeln schräg stellen** (`feder`): Flach übereinander schneiden sie sich und wirken zerknittert.
- **Goldfassung am Flügelansatz nicht weglassen:** In Weiß sieht der Ansatz sonst aus wie eine abgesägte Röhre.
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
