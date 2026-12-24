# Checkliste — Armbrustschütze (Menschen Königreich, Einheit `crossbowman`)

Skript: `armbrustschuetze_figur.py` (abgeleitet aus der abgenommenen `schildtraegerin_figur.py`: gleicher
Körper, Kopf, Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/crossbowman/`.
Vorgabe: Spielwerte (Fernkampf, ab Rathaus 3), Fraktionsblatt Menschen, ART_STYLE 2.9 (Vielfalt).

## v01 — Referenz-Sheet (2026-12-24), abgenommen

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Person:** Mann um die 25, ostasiatisch, warmer heller Hautton, mandelförmige dunkelbraune Augen,
      gerade kräftige Brauen, glatt rasiert, ruhiger konzentrierter Blick.
- [x] **Haar** schwarz mit blauem Glanzband und helleren blauen Strähnenlinien (dunkle Linien sieht man auf
      Schwarz nicht), kurz und stufig, vorn eine nach hinten gestrichene Tolle, seitlich fallender Pony.
      Kein gerader Pony (Topfschnitt).
- [x] **Schützenbrille** auf der Stirn: zwei getrennte Goldringe, blaue Gläser, Lederband = Signatur-Accessoire.
- [x] **Schützenmantel** königsblau, knielang, vorn offen, Goldsaum, Stehkragen, sechs Goldknöpfe; auf dem
      Rücken ein goldener Bolzen, Spitze oben.
- [x] **Schulterpolster** aus Leder nur rechts (fängt den Rückstoß), zwei Goldränder, Goldnieten.
- [x] **Armbrust** rechts: 64 % der Körperhöhe, Holzschaft mit Goldbeschlag, breiter Stahlbogen mit Goldspitzen,
      gespannte Sehne, eingelegter Bolzen mit hellen Federn, Steigbügel vorn, Abzug unten.
- [x] **Bolzenköcher** links hinten am Gürtel, drei Bolzen mit hellen Federn (blaue gehen vor dem Mantel unter).
- [x] Armschienen und hohe Stiefel aus Leder.

Für Posen: Die Oberseite mit Sehne und Bolzen (`N_SW`) zeigt immer vom Boden weg, der Bogen ist vorn
(`+D_SW`), das Schulterstück hinten. In allen vier Spielrichtungen prüfen, auch von hinten. Der Bogenarm
darf optisch nicht an Gesicht oder Haar stoßen.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,56; ARMBRUST-FREI +0,107; Schaft +0,129; KOECHER-FREI +0,100;
MANTEL-FREI +0,041; AUGEN-FREI und PONY-FREI in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 17 % | 16 % | 22 % | 20 % |
| Braun (Leder und Holz) | 6 % | 7 % | 5 % | 6 % |

## Posen v01 (2026-12-24, wartet auf Abnahme)

Übersicht `menschen_crossbowman_posen_v01.png`, Einzelbilder `…_<pose>-az45/az135_v01.png` (aus den Spielbildern, Sieg nur von vorn: az45/az315).

- [x] **Stehen:** Armbrust aufrecht rechts neben ihm, nach außen geneigt, Sehne und Bolzen zur Kamera.
- [x] **Laufen:** Armbrust waagerecht an der Seite, Bogen vorn, der linke Arm pumpt.
- [x] **Angriff:** halb seitlich zum Ziel, linke Hand stützt den Vorderschaft, Kopf und Bolzen zeigen zum Ziel.
- [x] **Sieg:** Armbrust in den Himmel, linke Faust hoch, Jubelruf.

Regeln für jede weitere Pose und die Bildfolgen:

- `sw`/`n` der Armbrust gelten im Körperraum (`_ziel(az, el, roll)`): Drehen und Beugen verreißen den Schuss nicht.
- Die linke Hand kommt nie durch den Bogenarm: von unten außen vorbei (`AUSSEN`), oben drüber, dann auf Sehne oder Schaft.
- Beim Zielen die Oberseite 35 Grad zur Kamera rollen, beim Spannen und Auflegen fast flach halten.
- Rückansicht: Ein Auge, das man nur von der Kante sieht, steht sonst weiß über den Gesichtsrand hinaus
  (`auge_am_rand` in `einheit_bewegung.py` blendet es aus).
- Der Köcher liegt schräg am Mantel an (frei schwebend fiel er von der Seite und von hinten auf).

## Bewegungen v01 (2026-12-24, wartet auf Abnahme)

Zeitlinien in `bewegung_daten.py` (`"crossbowman"`), Export `python einheit_export.py crossbowman rendern` / `packen`.

- [x] **Stehen** (8 Bilder): atmet, sucht mit den Augen das Feld ab. **Laufen** (12): geduckter Laufschritt, der Mantel weht.
- [x] **Angriff** (36): 1. Schuss im Stehen, 2. Schuss aus dem Knien. Dazwischen lädt er wirklich nach:
      Sehne von oben greifen und mit dem ganzen Körper spannen, Bolzen aus dem Köcher holen, auflegen, anlegen.
- [x] **Jubel** (16): geht in die Knie und springt mit hochgerissener Armbrust. **Umfallen** (9): die Armbrust liegt neben ihm.
- [x] Mantelsaum und Tolle schwingen nach, im Knien legt sich der Mantel auf den Boden.

### Export und Prüfung (2026-12-24)
- 81 Bilder, 292 mit allen Richtungen; sprite_qa 292/292 OK, size_check 257/257 OK, 65 MB im Speicher.
- `tools/testskripte/augen_pruefen.py crossbowman`: 72 Bildpaare, kein fehlendes Auge.
- Blau ist in jeder Pose die größte zusammenhängende Fläche (ohne Umrisslinien 9–16 %, Haut höchstens 7 %, Braun höchstens 6 %).
- 25 Restbefunde (linke Hand~Mantel, Bogenarm~Arm beim Nachladen, Schaft~Armschiene im Liegen): Die auffälligen Haltungen in der
  Vergrößerung angesehen, im Bild nicht zu erkennen.
- Emulator: zwei Kämpfe gefilmt, von hinten und von vorn. Der Bolzen fliegt von der Armbrust los und trifft das Gebäude.
  Jubel und Umfallen nur in der Vorschau angesehen.
- Dungeon (Simulation, gleiche Plätze): schwächer als Bogenschützen, weil sein Bonus nur gegen Verteidigungsgebäude zählt.
