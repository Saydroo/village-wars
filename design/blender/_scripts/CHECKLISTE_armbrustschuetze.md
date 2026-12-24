# Checkliste — Armbrustschütze (Menschen Königreich, Einheit `crossbowman`)

Skript: `armbrustschuetze_figur.py` (abgeleitet aus der abgenommenen `schildtraegerin_figur.py`: gleicher
Körper, Kopf, Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/crossbowman/`.
Vorgabe: Spielwerte (Fernkampf, ab Rathaus 3), Fraktionsblatt Menschen, ART_STYLE 2.9 (Vielfalt).

## v01 — Referenz-Sheet (2026-12-24), wartet auf Abnahme

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [ ] **Person:** Mann um die 25, ostasiatisch, warmer heller Hautton, mandelförmige dunkelbraune Augen,
      gerade kräftige Brauen, glatt rasiert, ruhiger konzentrierter Blick.
- [ ] **Haar** schwarz mit blauem Glanzband und helleren blauen Strähnenlinien (dunkle Linien sieht man auf
      Schwarz nicht), kurz und stufig, vorn eine nach hinten gestrichene Tolle, seitlich fallender Pony.
      Kein gerader Pony (Topfschnitt).
- [ ] **Schützenbrille** auf der Stirn: zwei getrennte Goldringe, blaue Gläser, Lederband = Signatur-Accessoire.
- [ ] **Schützenmantel** königsblau, knielang, vorn offen, Goldsaum, Stehkragen, sechs Goldknöpfe; auf dem
      Rücken ein goldener Bolzen, Spitze oben.
- [ ] **Schulterpolster** aus Leder nur rechts (fängt den Rückstoß), zwei Goldränder, Goldnieten.
- [ ] **Armbrust** rechts: 64 % der Körperhöhe, Holzschaft mit Goldbeschlag, breiter Stahlbogen mit Goldspitzen,
      gespannte Sehne, eingelegter Bolzen mit hellen Federn, Steigbügel vorn, Abzug unten.
- [ ] **Bolzenköcher** links hinten am Gürtel, drei Bolzen mit hellen Federn (blaue gehen vor dem Mantel unter).
- [ ] Armschienen und hohe Stiefel aus Leder.

Für Posen: Die Oberseite mit Sehne und Bolzen (`N_SW`) zeigt immer vom Boden weg, der Bogen ist vorn
(`+D_SW`), das Schulterstück hinten. In allen vier Spielrichtungen prüfen, auch von hinten. Der Bogenarm
darf optisch nicht an Gesicht oder Haar stoßen.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,56; ARMBRUST-FREI +0,107; Schaft +0,129; KOECHER-FREI +0,100;
MANTEL-FREI +0,041; AUGEN-FREI und PONY-FREI in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 17 % | 16 % | 22 % | 20 % |
| Braun (Leder und Holz) | 6 % | 7 % | 5 % | 6 % |
