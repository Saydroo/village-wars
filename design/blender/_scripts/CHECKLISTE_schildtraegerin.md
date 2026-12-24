# Checkliste — Schildträgerin (Menschen Königreich, Einheit `shieldbearer`)

Skript: `schildtraegerin_figur.py` (abgeleitet aus dem abgenommenen `speerkaempfer_figur.py`: gleicher
Körper, Kopf, Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/shieldbearer/`.
Vorgabe: Spielwerte (Nahkampf-Tank, ab Rathaus 3, langsam, Frontlinie), Fraktionsblatt Menschen
(großer Rundschild), ART_STYLE 2.9 (Vielfalt).

## v01 — Referenz-Sheet (2026-12-24), wartet auf Abnahme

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

Offen:

- [ ] Abnahme des Sheets und der Vor- und Nachteile durch Ufuk.
- [ ] Danach: Posen und Bewegungen, App-Einbau, Anzeigename „Schildträgerin".
