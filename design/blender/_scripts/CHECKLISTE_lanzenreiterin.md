# Checkliste — Lanzenreiterin (Menschen Königreich, Einheit `lancer`)

Skript: `lanzenreiterin_figur.py` (Kopf, Haar und Barett aus dem abgenommenen Entwurf der Langbogenschützin, Rüstung wie bei
der Schildträgerin; gleicher Körper, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/lancer/`.
Vorgabe: Spielwerte (schneller Reiter, ab Rathaus 5, 4 Plätze), `docs/EINHEITEN_PLAN.md` (Brasilianerin), ART_STYLE 2.9.

## v01 — Referenz-Sheet (abgenommen 2026-12-24)

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Person:** Brasilianerin um die 30, bronzefarbene Haut, haselnussbraune Augen, volle Lippen, halbes Lächeln.
- [x] **Haar** dunkles Kastanienbraun, karamellfarbene Locken, links nach vorn, rechts Goldspange.
- [x] **Barett** königsblau, schräg, Goldabzeichen, lange helle Feder mit blauer Spitze = Signatur-Accessoire.
- [x] **Rüstung** voll aus Stahl: Halsberge, zweistufige Schulterplatten, Armschienen, Plattenstiefel mit Goldband; Reithandschuhe.
- [x] **Waffenrock** königsblau mit Goldsaum, goldenes Hufeisen auf der Brust; kurzer **Reitumhang** bis zur Kruppe.
- [x] **Lanze** rechts: 117 % der Körperhöhe, blau-helle Spirale, Handschutz aus Stahl, Stahlspitze, blauer Wimpel mit Goldrand.
- [x] **Pferd:** Schimmel mit silbergrauer Mähne, große braune Augen, starke Beine mit Behang, dunkle Hufe, Goldring am Schweif.
- [x] **Schabracke** königsblau über Rumpf und Hals, Bogensaum mit Goldborte, goldenes Hufeisen vorn und an beiden Seiten.
- [x] **Rossstirn** aus Stahl mit Goldrand und blauem Stein; Zaumzeug braun, **Zügel blau** (braune zerteilen von vorn die blaue Fläche).

Regeln für Posen und Bildfolgen:

- Lanze nach außen UND leicht nach hinten neigen (`AX_LA`), sonst steht sie von rechts vor Barett und Feder.
- Der Handschutz sitzt eine Handbreit über der Faust, sonst schneidet er den Unterarm.
- Die Reiterin wird auf z = 0 gebaut, das Pferd um `SITZ` darunter (`pf()`); erst nach den Prüfungen hebt sich alles auf die Hufe.

Prüfungen streng, ohne `soft`: Kopfhöhen 2,54; LANZE-FREI +0,021; GRIFF +0,012; UMHANG +0,078; LOCKEN +0,041; FEDER +0,091;
ZÜGEL +0,017; STIEFEL +0,035; Hufe auf 0; Gesicht in 0/45/315 je 0 verdeckt; sprite_qa 4/4 OK; size_check 257 Strukturen, 0 zu groß.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 16 % | 19 % | 19 % | 16 % |
| Braun (Haut, Haar, Leder zusammen) | 9 % | 8 % | 10 % | 14 % |

## Vor- und Nachteile (freigegeben 2026-12-24)

Stark: Ansturm (nach 3 Feldern Anlauf bringt der erste Stoß sofort 3 Sekunden Schaden extra), halber Schaden durch Kanonen.
Schwach: halber Schaden gegen Mauern. Der Ansturm wirkt im Dorfkampf und im Dungeon (`strikeSeconds` in `matchups.ts`).
Im Dungeon reitet sie im Schritt des Ritters (`dungeon.unit_speed`, freigegeben 2026-12-24), sonst gewänne sie dort immer.

## Bewegungen v01 (2026-12-24, wartet auf Abnahme)

Zeitlinien in `bewegung_daten.py` (`"lancer"`), Gerüst für Pferd und Reiterin in `reiter_geruest.py`,
Export `python einheit_export.py lancer rendern` / `packen`.

- [ ] **Stehen:** Pferd und Reiterin atmen, Schweif, Mähne, Feder und Wimpel bewegen sich. **Galopp** mit gesenkter Lanze und Flugphase.
- [ ] **Angriff** (32 Bilder): 1. Sprung nach vorn und gerader Stoß, 2. das Pferd bäumt sich auf, die Vorhufe schlagen,
      dann stößt die Lanze von oben herab, während es wieder aufsetzt.
- [ ] **Jubel:** das Pferd steigt, die Lanze geht hoch. **Umfallen:** Pferd und Reiterin kippen zusammen zur Seite.
- [ ] Mähne, Schweif, Umhang, Schabracke und Wimpel schwingen nach.

Regeln:

- Die Schabracke spannt sich zwischen den Beinen und folgt der Brust, sonst zerknittert sie beim Aufbäumen über den Hufen.
- Mähne und Schweif gehören zum Pferd (`ist_pferd`), sonst drehen sie sich mit dem Kopf der Reiterin.
- Im Jubel die Lanze nach außen und hinten neigen, im Sturz neben den Pferdehals legen: Sie darf nie vor das Gesicht.
- `ANZEIGE` in `bewegung_daten.py`: eigener Schatten, eigene Reichweite, größerer Platzbedarf neben anderen Figuren (`platz`)
  und Abstand beim Schlagen (`abstand`), sonst steckt das Pferd im Gebäude.

### Export und Prüfung (2026-12-24)
- 82 Bilder, 296 mit allen Richtungen; sprite_qa 296/296 und 8/8 Posenbilder OK, size_check 257/257 OK, 109 MB im Speicher
  (andere Einheiten 50–86 MB, das Pferd ist größer).
- `tools/testskripte/augen_pruefen.py lancer`: 72 Bildpaare, kein fehlendes Auge.
- Blau ist in jeder Pose die größte zusammenhängende Fläche. Das abgenommene Referenz-Sheet ist nach dem Umbau des Skripts unverändert.
- Restbefunde (Huf~Decke beim Aufbäumen, im Jubel und im Sturz; Hand~Tunika im Sturz): in der Vergrößerung angesehen, nicht zu erkennen.
- Emulator: Kämpfe von hinten und von vorn gefilmt. Galopp, Stoß, Aufbäumen und Sturz im Spiel gesehen, der Jubel nur in der Vorschau.
- Dungeon (200 Läufe je Zeile, mit Lanzenreiterinnen statt Rittern): Normal 60 %, Schwer 42 %, Albtraum 37 % (Ritter 58, 45 und 33 %).
