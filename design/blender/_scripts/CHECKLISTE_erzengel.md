# Checkliste — Erzengel (Menschen Königreich, Einheit `archangel`)

Skript: `erzengel_figur.py` (abgeleitet aus der abgenommenen `heilerin_figur.py`, Rüstung nach `schildtraegerin_figur.py`,
offene Hand nach `magier_figur.py`: gleicher Körper, Kopf, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/archangel/`.
Vorgabe: `docs/EINHEITEN_PLAN.md` (hellhäutige Frau, ab Rathaus 10, heilt und schlägt zu), ART_STYLE 2.8 (Stufe 10 „Göttlich"), 2.9 (Vielfalt).

## v03 — Referenz-Sheet (abgenommen 2026-12-25)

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

Mit Flügeln ist Weiß außer am Rücken größer als Blau. Das ist erlaubt (Ausnahme in ART_STYLE 2.2, freigegeben 2026-12-25).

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

## Werte (freigegeben 2026-12-25, in der Config)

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

## Bewegungen v01 (2026-12-25, wartet auf Abnahme)

- [x] **Stehen:** ruhiger Atem, die vier Flügel öffnen und schließen sich leicht, Handfeuer und Klinge lodern.
- [x] **Fliegen** (statt Laufen): dicht über dem Boden, der Schatten bleibt unten; kräftiger Schlag des großen Flügelpaars.
- [x] **Angriff 1, Himmelsschlag:** Schwert weit außen hoch, dann von oben nach vorn; Lichtring am Boden, die Flammensichel fliegt los.
- [x] **Angriff 2, Feuerkreis:** Drehhieb mit Feuerschweif; davor lodert das Handfeuer auf und schickt das Heil-Licht zum Verletzten.
- [x] **Jubel:** schwebt mit hochgerecktem Flammenschwert, das Feuer in der Hand wächst.
- [x] **Besiegt:** sinkt auf die Knie, die Feuer verlöschen, die Flügel legen sich an.

Regeln:

- **Schwert weit außen führen** (R x ab 0,9, `sw` x ab 0,3): Näher am Körper verdeckt die Klinge das Gesicht oder steckt in Schulter und Strahlenkranz.
- **Handfeuer brennt nach oben,** auch wenn sie sich neigt (`_LR` im Figur-Skript); Größe über `fg` und `sg`.
- **Gold und Wappen hängen am Rock** (`geheftet`), die Rockreihen dürfen sich nie überholen, sonst reißt der Saum.
- **Flammensichel** (`battleFlame.ts`): Der Flammenkranz am Boden zeigt den Flächenschaden; kein Blitzen, keine Zahlen.
- **Heilen nebenbei:** Bewegungen mit `segen` schicken das Heil-Licht zum Verletzten; wen sie heilt, sagt `patientsOf` (shared), dieselbe Regel wie im Server.

### Export und Prüfung (2026-12-25)
- 80 Bilder, 288 mit allen Richtungen; sprite_qa 288/288 und 10/10 Posenbilder OK, size_check 257/257 OK, 84 MB im Speicher.
- Ohne Flügel gemessen (`einheit_bewegung.py .. ohnefluegel`) ist Blau in allen Posen die größte Kleidungsfläche (4 bis 9 %, Gold, Haar und Haut 1 bis 5 %).
  Nur das Feuer an Klinge und Schweif ist in 6 von 24 gemessenen Ansichten größer, das ist ein Effekt.
- Das abgenommene Referenz-Blatt v03 ist nach dem Umbau des Skripts pixelgleich.
- Hingenommen, weil unsichtbar: Rock berührt das Stiefelknie, die Flügelwurzel den Federbüschel am Rücken.
- Testkämpfe auf dem Emulator (2026-12-25): Dorf von vorn und von hinten, eine Dungeon-Welle und ein Sieg mit 100 %. Sichel, Flammenkranz, Heil-Licht und Jubel
  sind zu sehen. Das Heil-Licht fliegt nur, wenn ein Verletzter höchstens 3 Felder entfernt ist. Im Dungeon stehen die Truppen eng.
