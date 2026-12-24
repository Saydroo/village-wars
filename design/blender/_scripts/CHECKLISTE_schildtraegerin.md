# Checkliste — Schildträgerin (Menschen Königreich, Einheit `shieldbearer`)

Skript: `schildtraegerin_figur.py` (abgeleitet aus dem abgenommenen `speerkaempfer_figur.py`: gleicher
Körper, Kopf, Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/shieldbearer/`.
Vorgabe: Spielwerte (Nahkampf-Tank, ab Rathaus 3, langsam, Frontlinie), Fraktionsblatt Menschen
(großer Rundschild), ART_STYLE 2.9 (Vielfalt).

## v01 — Referenz-Sheet (2026-12-24), abgenommen

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Person:** Frau, tiefbraune Haut mit hellen Glanzkanten, goldbraune Augen mit Wimpernbogen, volle
      Lippen, ruhiges selbstsicheres Lächeln, kleine Goldkreolen.
- [x] **Haar** schwarzbraun, gedrehte Strähnen (Twists): oben in Reihen zu einem hohen Dutt mit Goldring
      gewickelt = Signatur-Accessoire; unten offen bis auf den Rücken, Goldringe an jeder zweiten Spitze.
- [x] **Stirnreif** aus Stahl mit Goldkanten, vorn Goldspitze mit blauem Stein.
- [x] **Rüstung** aus Stahl, voll wie beim Ritter: Halsberge, zweistufige Schulterplatten, Armschienen,
      Plattenstiefel mit Goldband. Keine verkürzte „Frauenrüstung".
- [x] **Waffenrock** königsblau mit Goldsaum, goldener Burgturm auf der Brust, dunkelblaue Schärpe.
- [x] **Umhang** königsblau bis zur Kniekehle, Goldsaum. Nicht weglassen: ohne ihn ist von hinten Haar
      die größte Fläche (2.2).
- [x] **Rundschild** links: vom Boden bis zum Kinn, blau, großer goldener Burgturm, dicker Stahlrand mit
      12 Goldnieten, nur EIN Goldring am Rand (ein zweiter teilt die blaue Fläche); hinten Bretter mit Griff.
- [x] **Streitkolben** rechts: 68 % der Körperhöhe, sechs kantige Schlagblätter, Dorn, Goldknauf, blauer Griff.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,62; KOLBEN-FREI +0,039; SCHAFT +0,057; SCHILD-FREI +0,185;
UMHANG-FREI +0,028; HAAR-FREI +0,016; AUGEN-FREI und PONY-FREI in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 16 % | 19 % | 17 % | 22 % |
| Braun (Haut, Haar, Holz zusammen) | 10 % | 8 % | 9 % | 18 % |

## Posen v01 (2026-12-24), warten auf Abnahme

Übersicht `menschen_shieldbearer_posen_v01.png`, Einzelbilder `…_<pose>-az45/az135_v01.png`.

- [x] **Stehen:** Schild steht vor ihr auf dem Boden, Kolben aufrecht nach außen geneigt.
- [x] **Laufen:** Schild vor dem Körper, Kolben senkrecht neben ihr, Umhang und Strähnen wehen nach hinten.
- [x] **Angriff:** hinter dem Schild vorgestemmt, Kolben neben dem Kopf ausgeholt, Kampfschrei.
- [x] **Sieg:** Kolben senkrecht in den Himmel, Schild zur Seite, Jubelruf.

Regeln für jede weitere Pose und die Bildfolgen:

- Kolben immer rechts (+x) und steil: nach rechts oben geneigt zeigt er in beiden Spielansichten zur Kamera und wirkt kurz.
- Winkel Kolben/Unterarm mindestens 58 Grad, sonst steckt der lange Griff in der Armschiene. Beim Schlag nach vorn den Ellbogen hochnehmen.
- Der Schild bleibt aufrecht, auch wenn sie sich vorbeugt (`schild_achsen` in `einheit_bewegung.py`); Oberkante unter dem Kinn.
- Offener Mund: Höhle deutlich dunkler als die Haut und mit vollen Lippen als Rand, sonst geht er unter.

Prüfungen streng, ohne `soft`; Augen und Mund überall 0 von Ausrüstung verdeckt; sprite_qa 8/8 OK.

| Pose | Kolben frei | Schaft frei | Schild frei | Umhang frei | Blau az45 / az135 | Nächstgrößte Fläche (Haar) |
|---|---|---|---|---|---|---|
| Stehen | +0,118 | +0,076 | +0,148 | +0,024 | 14 % / 23 % | 10 % / 16 % |
| Laufen | +0,108 | +0,070 | +0,263 | +0,034 | 13 % / 26 % | 10 % / 18 % |
| Angriff | +0,059 | +0,028 | +0,265 | +0,033 | 13 % / 26 % | 9 % / 17 % |
| Sieg | +0,064 | +0,021 | +0,129 | +0,029 | 14 % / 22 % | 10 % / 15 % |

## Bewegungen v01 (2026-12-24), warten auf Abnahme

Zeitlinien in `bewegung_daten.py` (`"shieldbearer"`), Export `python einheit_export.py shieldbearer rendern` / `packen`.

- [x] **Stehen** (8 Bilder): atmet hinter dem abgestellten Schild, Blick wandert. **Laufen** (12): schwerer Vormarsch hinter dem Schild.
- [x] **Angriff** (30): 1. Schildstoß mit Druckring; 2. Stampfschritt und Hammerschlag mit dem Kolben.
- [x] **Jubel** (16): schlägt mit dem Kolben auf den Schild und springt. **Umfallen** (9): Schild und Kolben liegen neben ihr.
- [x] Strähnen, Dutt und Umhang schwingen nach (Federn in `bild()`). Dreht oder hebt sie den Kopf, heben sich die Strähnen von Schulterplatten und Rücken.

### Export und Prüfung (2026-12-24)
- 75 Bilder, 268 mit allen Richtungen; sprite_qa 268/268 OK, 72 MB im Speicher.
- Leuchtband (Hammerschlag, Schildstoß) liegt je Kamera hinter dem Kopf (`hinter_kopf` in `einheit_bewegung.py`): Augen und Brauen bleiben frei.
- 8 Restbefunde (Umhang~Rock, Schaft~Armschiene, Umhang~Arm; höchstens 62 Punkte) in voller Größe angesehen: im Bild nicht zu erkennen.
- Emulator: Armee, Kampfleiste und Kampf mit gemischter Armee geprüft; Jubel und Umfallen nur in der Vorschau angesehen.
