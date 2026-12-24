# Checkliste — Magier (Menschen Königreich, Einheit `mage`)

Skript: `magier_figur.py` (abgeleitet aus der abgenommenen `heilerin_figur.py`: gleicher Körper, Kopf, Fausthaltung,
Gewand, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/mage/`.
Vorgabe: `docs/EINHEITEN_PLAN.md` (dunkelhäutiger Mann, ab Rathaus 8, Flächenschaden), ART_STYLE 2.9 (Vielfalt).

## v01 — Referenz-Sheet (2026-12-24), wartet auf Abnahme

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Person:** dunkelhäutiger Mann um die 60, warme braune Augen, Lachfalten, eine Braue etwas höher: ruhiger, kluger
      Blick. Anderes Gesicht als der Ritter (um die 40, schwarzer Vollbart).
- [x] **Haar und Bart** silberweiß mit gezeichneten Strähnen; Schnauzer mit langen Spitzen und langer spitzer Bart = Signatur.
- [x] **Spitzhut** königsblau mit breiter Krempe und Goldrand, vorn und seitlich je ein Goldstern, hinten ein Mond; die Spitze
      fällt nach hinten links, daran eine Goldkugel.
- [x] **Gewand** bodenlang königsblau, doppelter Goldsaum, Goldsterne ringsum; dunkelblaue Vorderbahn mit Stern und Mond.
      Schulterkragen mit Goldstern im Rücken, Stahl-Schulterkappen, weite Glockenärmel.
- [x] **Sternenstab** rechts: 89 % der Körperhöhe, goldene Mondsichel mit schwebendem Sternkristall, blaues Band.
- [x] **Zauberbuch** schwebt offen über der linken Hand: blaue Runen, Goldrand, blaues Lesezeichen, drei Sternfunken.
- [x] **Gürtel:** Ledertasche hinten links, Schriftrolle hinten rechts.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,06 mit Hut; STAB-FREI +0,026; Kristall–Mond +0,027; BUCH-FREI +0,093;
BART-FREI +0,066; Augen, Brauen und Mund in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK; size_check 257/257.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 24 % | 15 % | 20 % | 18 % |
| zweitgrößte (Braun, Haut oder Silber) | 8 % | 10 % | 5 % | 4 % |

Regeln:

- **Krempe vorn hochgebogen lassen** (`krempe_pt`, `hut_schwung`): Verdeckt wird die Braue schräg von vorn durch die Mitte
  der Krempe, nicht durch den Rand über dem Auge.
- **Sterne aus waagrechten Reihen** (`stern`): Ein Netz, das zur Mitte läuft, hat dort Splitter; der Umriss scheint als Strich durch.
- **Glanzpunkte der Augen flach,** als Kugeln stehen sie von der Seite über den Gesichtsrand.
- **Lesezeichen kurz und blau,** lang und golden sah es von hinten aus wie ein Draht zwischen Buch und Hand.

## Vorschlag Vor- und Nachteile (wartet auf Freigabe, noch nicht in der Config)

`"mage": { "damage_vs_percent": { "defense": 50, "resource": 50, "wall": -50 } }`

Simulation, Armee zu drei Vierteln voll, 40 % Ritter, 20 % Axtkämpfer, 40 % der Plätze Schützen oder Magier, Zerstörung in %:

| Dorfstufe | Bogenschützen | Armbrustschützen | Magier jetzt | Magier Vorschlag |
|---|---|---|---|---|
| 8 | 67 | 79 | 49 | 67 |
| 9 | 73 | 78 | 56 | 71 |
| 10 | 71 | 74 | 50 | 59 |

Nur Magier: jetzt 85/93/87, Vorschlag 91/93/93; nur Bogenschützen 92/98/93. Dungeon unverändert, mit Boss: Schwer (Rathaus 8)
48 % gegen 43 % mit Bogenschützen, Albtraum (Rathaus 10) 41 gegen 37 %, mit 8 statt 4 Magiern 78 %.
Verworfen: weniger Schaden durch Wachtürme (ändert in gemischten Armeen nichts), mehr Schaden durch Kanonen (macht ihn wieder
zu schwach), −25 % gegen Einheiten (im Dungeon mit 4 Magiern nur noch 19 bis 30 %).
