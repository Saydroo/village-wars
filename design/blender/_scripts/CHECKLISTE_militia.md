# Checkliste — Milizionär (Menschen Königreich)

Skript: `militia_figur.py` (Bauteile aus `cartoon_parts.py`, wie der Archer).
Referenz-Sheet: `design/blender/units/militia/menschen_militia_ref-sheet_vNN.png`.
Nach JEDER Generierung (Posen, Frames, Exporte) gegen diese Liste prüfen.

## Ausrüstung (verbindlich ab Abnahme des Referenz-Sheets)

- [ ] **Eisenhut** (Signatur-Accessoire): matte Stahlkuppel mit Längskamm und
      flacher, gerollter Krempe (seitlich/hinten leicht hängend), EIN Goldknauf oben. Krempe vorne leicht angehoben —
      Brauen und Augen bleiben aus der Spielkamera (az 0/45/315) frei.
- [ ] **Haar** braun, als schmales Band zwischen Krempe und Brauen sichtbar,
      hinten bis zum Nacken (kein kahler Hinterkopf in az135/az225).
      Grobe plastische Straehnen (ungleich breit, leicht S-foermig, ~6 px bei
      80 px), Haaransatz und Nacken laufen in Straehnen-Spitzen aus; nahtlos
      rundum, mit echter Dicke (kein dunkler Spalt an der Schlaefe).
- [ ] **Bart** dunkelbraun, mit dem Schnauzer EINE geschlossene Form um Kinn
      und Kiefer: Oberkante direkt unter der Unterlippe, Unterkante in
      Strähnen-Lappen mit leichter Kinnspitze, breiter kantiger Kiefer.
      Straehnen laufen zur Kinnspitze zusammen und enden in Spitzen; an der
      Wangen-Oberkante kleine Haarspitzen statt glatter Schalenkante.
- [ ] **Schnauzer** voller Walross-Schnauzer (Volumen, kein Strich) direkt
      unter der Nase, aus drei Straehnen je Seite, Enden hängen seitlich herab
      und laufen in den Bart.
- [ ] **Mund** unter dem Schnauzer verborgen, nur eine trotzige, leicht
      rötliche Unterlippe schaut hervor.
- [ ] **Augen** klein und schmal (keine Kulleraugen), von den Brauen schräg
      angeschnitten, Iris bleibt zu ≥ 60 % sichtbar.
- [ ] **Brauen** dick, innen tief und breit, außen höher und schmaler
      (Stirnrunzeln), Enden rund auslaufend.
- [ ] **Nase** große Knollnase mit Nasenrücken und Nasenflügeln, leicht
      wärmer als die Haut.
- [ ] **Ohren** einfache Cartoon-Muschel, knapp über der Bart-Oberkante.
- [ ] **Tunika/Gambeson** Königsblau mit Kragen, gepolsterte Brust,
      kurze Ärmel mit Polster-Kappen.
- [ ] **Schulterriemen** Leder, rechte Schulter → linke Hüfte, vorne und hinten.
- [ ] **Gürtel** Leder mit EINER Gold-Schnalle vorne.
- [ ] **Rock** dunkles Königsblau bis knapp über die Knie, gewellter Saum.
- [ ] **Hose** dunkles Königsblau (keine nackten Beine).
- [ ] **Stiefel** braunes Leder, klobig, umgeschlagene dunkle Stulpe,
      Fußspitzen leicht nach außen.
- [ ] **Armschienen** Leder an BEIDEN Unterarmen (Unterschied zum Archer: der
      hat nur links eine).
- [ ] **Schwert** in der RECHTEN Hand, aufrecht, 20° nach außen geneigt:
      Stahlklinge, Parierstange + Knauf Gold, Griff dunkles Leder.
      Länge ≥ 60 % der Figurenhöhe.
- [ ] **Rundschild** an der LINKEN Hand: Vorderseite Königsblau, Holzrand,
      GENAU EIN Gold-Buckel, Rückseite Holz mit Lederriemen.

## Bewusste Abweichungen von PROMPT_TEMPLATES §2

- Rote Schärpe / rotes Stirnband entfallen: ART_STYLE-Farbregel (Königsblau,
  Stahl/Leder, Gold) hat Vorrang, Rot gehört zu keiner Menschen-Rolle.
- Eisenhut statt Stirnband als Signatur (Entscheidung 2026-07-06).

## Eingebaute Prüfungen (Abbruch bei Verstoß)

ARM-FLUCHT, RADIUS-KONTINUITÄT, HAND-SAUM, SCHWERT-Länge, SCHWERT-FREI und
SCHILD-FREI (echter Flächen-Schnitt-Test + Mindestabstand), AUGEN-FREI und
per Sichtstrahl aus der Spielkamera mit 0.02 Sicherheitsabstand;
LIPPE-SICHTBAR (Bart verdeckt die Unterlippe nicht, Schnauzer höchstens 50 %),
IRIS-SICHTBAR (Brauen verdecken höchstens 40 % der Iris).

## Messwerte v01 (2026-12-20)

| Wert | Ist | Regel |
|---|---|---|
| Figurenhöhe T | 2.622 | — |
| Kopfhöhen (mit / ohne Hut) | 2.56 / 2.83 | 2.0–3.0, Ziel ~2.5 |
| Hut/Schulter-Breite | 0.98 | 0.92–1.15 |
| Schwertlänge | 1.714 = 65 % T | ≥ 60 % |
| Schwert ↔ Körper / Faust | +0.068 / +0.075 | ≥ +0.01 / ≥ 0 |
| Schild ↔ Körper / Faust | +0.085 / +0.027 | ≥ +0.01 / ≥ +0.005 |
| Hand über Rocksaum R / L | +0.046 / +0.038 | ≥ +0.03 |
| Brauen/Augen vom Hut verdeckt | 0 (az 0/45/315) | 0 |
| Mund vom Bart verdeckt | 0 (az 0/45/315) | 0 |
| Farbanteile 3/4-Ansicht | Blau 38 %, Leder/Holz/Bart 24 %, Stahl 23 %, Haut 11 %, Gold 2 % | Blau größte Fläche (Archer: 36–50 %) |

## Messwerte v02 (2026-12-20, Stil-Überarbeitung „weniger Lego")

| Wert | Ist | Regel |
|---|---|---|
| Figurenhöhe T | 2.667 | — |
| Kopfhöhen (mit / ohne Hut) | 2.49 / 2.88 | 2.0–3.0, Ziel ~2.5 |
| Hut/Schulter-Breite | 0.92 | 0.92–1.15 |
| Schwertlänge | 1.771 = 66 % T | ≥ 60 % |
| Schwert ↔ Körper / Faust | +0.070 / +0.056 | ≥ +0.01 / ≥ 0 |
| Schild ↔ Körper / Faust | +0.090 / +0.015 | ≥ +0.01 / ≥ +0.005 |
| Hand über Rocksaum R / L | +0.048 / +0.040 | ≥ +0.03 |
| Brauen/Augen vom Hut verdeckt | 0 (az 0/45/315) | 0 |
| Mund vom Bart verdeckt | 0 (az 0/45/315) | 0 |
| Farbanteile 3/4-Ansicht | Blau 34 %, Leder/Holz/Bart 29 %, Stahl 27 %, Haut 8 %, Gold 3 % | Blau größte Fläche (Archer: 36–50 %) |

## v03 (2026-12-20, Nutzerwunsch „Schnauzer + Gesicht markanter")

Schnauzer, schwere Oberlider, dicke Brauen, breiterer Kiefer; Mund 0.025
tiefer und etwas schmaler (Platz unter dem Schnauzer). Körpermaße wie v02.
Farbanteile 3/4-Ansicht: Blau 34 %, Leder/Holz/Bart 31 %, Stahl 24 %,
Haut 7 %, Gold 3 %.

## v04 (2026-12-20, Nutzer: v03-Gesicht „gefällt mir immer noch nicht")

Charakterkopf neu: kleine schmale Augen unter dicken, schräg anschneidenden
Brauen; Knollnase mit Rücken und Flügeln; voller Walross-Schnauzer als
Volumen, der in den Bart läuft; Mund verborgen, nur Unterlippe sichtbar;
Ohren. Körpermaße wie v02.
Messwerte: Iris von den Brauen verdeckt 11–13 %, Unterlippe vom Schnauzer
verdeckt 33–40 %, vom Bart 0, Brauen/Augen vom Hut 0 (az 0/45/315).
Farbanteile 3/4-Ansicht: Blau 34 %, Leder/Holz/Bart 32 %, Stahl 23 %,
Haut 8 %, Gold 3 %.

## v05 (2026-12-20, Nutzer: Gesicht ok, Bart/Kopf-/Nackenhaar „viel zu glatt")

Haar als grobe, plastische Straehnen statt glatter Schalen (ART_STYLE 2.3:
keine Einzelhaare, nichts unter 4 px). 14 Straehnen rundum, ungleich breit
und leicht S-geschwungen; Bart-Straehnen laufen zur Kinnspitze zusammen und
enden in Spitzen; Haaransatz, Nacken und Wangen-Oberkante gezackt; Schnauzer
aus drei Straehnen je Seite. Kopf-/Nackenhaar mit echter Dicke (vorher dunkler
Spalt an der Schlaefe, schon in v04). Gesicht und Koerper unveraendert.
Messwerte: Unterlippe vom Schnauzer verdeckt 21–22 %, vom Bart 0; Iris
11–13 %; Brauen/Augen vom Hut 0.
Farbanteile 3/4-Ansicht: Blau 33 %, Leder/Holz/Bart 33 %, Stahl 23 %,
Haut 8 %, Gold 3 %.

## v06 Anime-Look (2026-12-20, Nutzer: „mehr wie ein Anime-Charakterdesign, also alles")

Umschaltbar: `militia_figur.py -- <out> <stage> anime`. Ohne `anime` entsteht
unverändert v05 (Soft-Look, Cycles).
- Rendering: EEVEE, ein hartes Hauptlicht, Cel-Shading mit 1 harter
  Schattenstufe (Schattenton = Lokalfarbe × Tönung: Haut rosig, Stoff/Metall
  kühl) + 1 Glanzform (Haar, Stahl, Gold, Leder) + schmales Kantenlicht auf
  der Lichtseite (ART_STYLE 2.3: max. 2 Schattenstufen + 1 Highlight).
- Konturen: Inverted Hull je Teil, dunkler Ton der jeweiligen Lokalfarbe
  (×0,22, kein Schwarz); Körper 0,016, Gesichtsteile 0,005–0,010.
- Gesicht: scharfe Anime-Augen (Augapfel oben schräg abgeschnitten, innen
  tiefer), dicker Wimpernstrich, hochovale Iris mit Verlauf + Pupille + zwei
  Glanzpunkten; schmale, spitz auslaufende Brauen; kleine Nase.
- Haar: 8 große Büschel statt 14 feiner Strähnen, lange Spitzen an Bart und
  Nacken; Pony aus 5 spitzen Strähnen unter der Krempe, Koteletten-Spitzen;
  Schnauzer als eine klare Form je Seite.
Messwerte: Brauen/Augen vom Hut 0; Iris von Brauen 14–18 %; Unterlippe vom
Schnauzer 39–49 % (Grenze 50 %), vom Bart 0; Körper/Waffen-Werte wie v05.
sprite_qa: alle 4 Ansichten OK.
Farbanteile 3/4-Ansicht: Blau 31 %, Leder/Holz/Bart 33 %, Stahl 21 %,
Haut 9 %, Gold 2 %.

Widerspricht der Entscheidung 2026-07-05 (Soft-Look ohne Outlines als
Standard, ART_STYLE 2.3/4.6). Wird v06 abgenommen: ART_STYLE anpassen und
Archer auf den Anime-Look umstellen.

Stil v02–v06 gilt nur für den Milizionär. Wird er abgenommen, muss der Archer
nachziehen (Material/Licht, Hose, Stiefel) — für Lauf/Idle braucht das die
fehlende Mixamo-Datei `char1_walk.fbx`.

## v07 — Anime-Haare (2026-12-20)

Nutzer zu v06: Gesicht gefällt, Haare „sehen noch nicht so gut aus“.
Gesicht unverändert; nur Haar/Bart (Anime-Modus):
- Kopfhaar aus einzelnen Büscheln (eigene Geometrie mit spitzem Ende statt
  verformter Kugel): 5 Pony-Büschel unter der Krempe, je Seite Schläfe,
  Kotelette und Büschel über dem Ohr, 7 Nacken-Büschel, die über den Kragen
  hängen. Darunter eine glatte, dunklere Haarkappe als Grundfläche.
- Typischer Anime-Glanzstreifen auf den Büscheln und am Bart (heller Bogen).
- Bart: hängt in Strähnen mit gezeichneten Trennlinien, liegt vorne im Licht
  (Schatten nur unter Kinn/Krempe), keine ausgefransten Wangenzotteln mehr.
- Kleine Teile (Schnauzer, Nase, Brauen, Augen) werfen keine Schlagschatten
  mehr auf den Bart; Schattenkante hart, aber ohne Treppen.
- Haaransatz unter der Krempe glatt (Kappe ohne Wülste, Schale nach außen).
Neue Prüfung PONY-FREI: Brauen vom Pony verdeckt 0 % (Grenze 20 %), Augen 0.
Messwerte sonst wie v06 (Hut 0, Iris 14–18 %, Unterlippe 39–49 %, Kopfhöhen
2,49, Schwert 66 %, Schwert/Schild frei). sprite_qa: alle 4 Ansichten OK.
Farbanteile 3/4-Ansicht: Blau 30 %, Leder/Holz/Bart 33 %, Stahl 22 %,
Haut 8 %, Gold 2 %.

## v08 — Haare detaillierter (2026-12-20)

Nutzer zu v07: „sieht besser aus, aber du kriegst das noch detaillierter hin“.
Gesicht unverändert; nur Haar/Bart/Schnauzer (Anime-Modus):
- Haar in Lagen: Unterschicht (Pony 5, Seiten, Nacken 7) plus kürzere
  Deckschicht-Strähnen dazwischen (Pony 4, je Seite 1, Nacken 6, außen je
  eine Gabel-Strähne).
- Gezeichnete Strähnenlinien in jedem Büschel, laufen zur Spitze zusammen.
- Glanzstreifen mit Zacken an der Unterkante (typischer Anime-Glanz), auch
  am Bart.
- Zweite, tiefere Schattenstufe (ART_STYLE 2.3: max. 2 Schatten + 1 Licht):
  am Ansatz der Unterschicht und als Keile zwischen den Bart-Strähnen.
- Bart: zusätzliche kurze Mittel-Linien unten (Strähnen teilen sich zur
  Spitze), auf die echte Bart-Oberfläche projiziert.
- Schnauzer: je Seite zwei Strähnenlinien.
Messwerte wie v07 (Hut 0, Pony über Brauen 0 %, Iris 14–18 %, Unterlippe
39–49 %, Kopfhöhen 2,49, Schwert 66 %, Schwert/Schild frei).
sprite_qa: alle 4 Ansichten OK. Farbanteile 3/4: Blau 30 %, Leder/Holz/Bart
34 %, Stahl 22 %, Haut 8 %, Gold 2 %.
Hinweis: Linien und Glanz-Zacken liegen unter 4 px Spielgröße; bei 80 px
lesen sie als „strukturiertes Haar“, einzeln sind sie dort nicht sichtbar.

## v09 — Bart neu (2026-12-20)

Nutzer zu v08: „sein bart stört mich, mach den besser“. Gesicht, Kopfhaar
und Körper unverändert; nur der Bart (Anime-Modus):
- Saubere Licht-/Schattenkante: Licht aus geglätteter, leicht nach
  vorn-oben gebogener Normale (Attribut bn) statt aus den Strähnen-Buckeln.
  Vorher: Bart halb hell, halb dunkel mit fleckiger Grenze quer durch die
  Mitte. Jetzt: vorn im Licht, Schatten als ruhiger Rand unten/rechts.
- Symmetrische Strähnen statt Zufallsbreiten: Mitte am längsten, nach außen
  kürzer -> Spatenbart mit klarer Spitze in der Mitte (BEARD_W, BEARD_TIPS).
- Glanzband aus der verformten Höhe: gerade Oberkante, spitze Zacken je
  Strähne nach unten (vorher breite, unförmige helle Fläche links).
- Dunkle V-Keile zwischen den Spitzen (zweite Schattenstufe), schmaler.
- Linien: Strähnen-Grenzen + Mittellinie der drei vorderen Strähnen.
Messwerte unverändert (Augen frei, Pony 0 %, Iris 14–18 %, Unterlippe
39–49 %, Kopfhöhen 2,49, Schwert 66 %, Schwert/Schild frei).
sprite_qa: alle 4 Ansichten OK. Farbanteile 3/4 unverändert zu v08 (Blau 31 %).

## Posen v01 (2026-12-20)

Referenz-Sheet v09 abgenommen (Nutzer: „ja mach weiter mit den Posen").
Aufruf: `blender -b --factory-startup --python militia_figur.py -- <out> pose anime pose=<idle|walk|attack|victory>`
rendert az45 + az135 (Spiel-Basisrichtungen; 315/225 entstehen im Export
per Spiegelung wie beim Bogenschützen) und az315 zur Kontrolle.
Ohne `pose=` entsteht weiter exakt v09 (Pixelvergleich aller 5 Sheet-Bilder:
identisch; Messwerte identisch).

Technik: Arme per Zwei-Knochen-IK (Oberarm 0,28, Unterarm bis Faustmitte
0,46) mit Ellbogen-Pol je Pose; Schritt/Grätsche als Scherung der Beine
unterhalb der Hüfte; Schwert-/Schildrichtung je Pose; offener Mund (Höhle,
Zahnreihe, Zunge) flach in den Bart eingesetzt.

| Pose | PROMPT_TEMPLATES §2 Schritt B | Umsetzung |
|---|---|---|
| Stehen | standing guard, sword resting on shoulder, shield at the side | Schwert über der rechten Schulter nach hinten-oben, Schild links an der Seite, Front nach vorn |
| Laufen | mid-stride marching pose, sword lowered, shield forward | **Abweichung:** Schwert an der Hüfte waagrecht zur Seite, leicht nach oben (s. u.), Schild vorn, rechtes Bein vor |
| Angriff | swinging the sword overhead, shield raised in front, wide stance | Ausholen: Schwert hinter dem Kopf, Schild vorn, breiter Stand (Grätsche, Füße 20° ausgedreht), Mund offen |
| Sieg | sword raised to the sky, shield lifted, cheering | Arm 40° über der Waagrechten, Klinge senkrecht neben dem Hut, Schild hoch, Mund offen |

Warum Laufen abweicht: Eine nach unten zeigende Klinge dieser Länge (1,53)
reicht in az45 bzw. az135 unter die Fußlinie (ART_STYLE 2.6). Nach vorn
gerichtet zeigt sie in az45 direkt auf die Kamera und wird zum Stummel.
Waagrecht zur Seite ist sie in beiden Spielrichtungen zu ~75 % sichtbar
und endet über den Füßen.

Neue Prüfungen für Posen (Abbruch bei Verstoß):
- SCHWERT-/SCHILD-FREI auch gegen Haare, Ohr, Hut, Kragen und den jeweils
  anderen Arm (vorher nur Rumpf).
- GESICHT-FREI az0/45/315: Waffen, Hände und Arme verdecken Brauen 0,
  Augen 0, Mund ≤ 20 %.
- FUESSE-BODEN: Sohle z −0,01 … +0,005.
- RADIUS-KONTINUITAET: Ärmelkante über dem Oberarm ≤ 0,045.
- LIPPE (offener Mund): sichtbare Vorderkappe vom Bart 0 verdeckt.

| Pose | Ellbogen R / L | Schwert frei | Schild frei | Gesicht (Brauen/Augen/Mund) |
|---|---|---|---|---|
| Stehen | 88° / 48° | +0,070 | +0,103 | 0 / 0 / 0 % |
| Laufen | 82° / 84° | +0,072 | +0,118 | 0 / 0 / 0 % |
| Angriff | 67° / 91° | +0,038 | +0,111 | 0 / 0 / 0 % (Schnauzer über Mund 2–4 %) |
| Sieg | 14° / 37° | +0,029 | +0,116 | 0 / 0 / 0 % (Schnauzer über Mund 2–4 %) |

sprite_qa: 8/8 OK (je Pose az45 + az135).
Farbanteile (gleiche Methode wie v09): Blau 26–33 %, Leder/Holz/Bart
30–40 % (v09-Sheet: 31 / 36). In az45 liegt der Schild auf der abgewandten
Seite, daher dort etwas weniger Blau als im Sheet (az315).
Dateien: `menschen_militia_<pose>-az45_v01.png`, `…-az135_v01.png`,
Übersicht `menschen_militia_posen_v01.png`.

## Bildfolgen v01 (2026-12-21, Posen v01 abgenommen)

Treiber `militia_export_clips.py` (System-Python) ruft `militia_figur.py`
je Bild zweimal auf: `measure` (Bildausschnitt aller Bilder und Richtungen)
und `clip` (Render 512 px → 256 px in die App, Manifest-Eintrag).

- **Richtungen = Spiel-Facings** (`GAME_VIEW`): az45 unten-links, az315
  unten-rechts, az135 oben-rechts, az225 oben-links. Die Figur (Blick +y)
  schaut aus Kamera az45 nach unten-rechts → Spiel az315. Nach links schauend
  (az45, az225) = Spiegelbild (Wurzel scale.x −1), wie beim Bogenschützen;
  das Schwert liegt so in allen vier Richtungen auf der Kameraseite.
  Erster Lauf hatte az45/az315 vertauscht (Blickrichtung gegen den
  Bogenschützen geprüft) → korrigiert.
- **Stehen:** 1 Bild (Wache).
- **Laufen:** 10 Bilder, 10 fps, Zyklus auf der Stelle: Schritt ±0,30,
  Schwungbein hebt bis 0,10, Rumpf wippt 0,03 nach unten (Fußkontakt), Arme
  schwingen gegenläufig mit. FUESSE-BODEN: Standbein −0,01 … +0,005, das
  Schwungbein darf darüber liegen.
- **Angriff:** 3 Schlüsselbilder, Reihenfolge 0,0,0,0,1,2,2,2,1,0 bei
  10 fps (1 s, passt zum Dauer-DPS ohne Angriffstakt in combat.ts):
  0 = Ausholen (abgenommene Pose), 1 = Schwung (Faust neben dem Kopf, Klinge
  steigt NEBEN dem Hut auf, Winkel Klinge/Unterarm 68°), 2 = Schlag nach
  vorn unten. Hand-Griff-Lage starr aus Bild 0 übernommen (Faust = Griff
  quer zum Unterarm; < 55° drückt der Knauf in den Unterarm).
- **Maßstab:** ein fester Bildausschnitt je Clip über alle Bilder und
  Richtungen (Rand 13 %), Master-Breite = ortho · 512 / 3,10 → gleicher
  physischer Maßstab wie der Bogenschütze. Fußpunkt-Anker je Clip und
  Richtung konstant (Prüfung im Treiber).
- Kein Kontur-Backen durch `build_unit_outline.js` (betrifft nur das alte
  Einzelbild `archer.png`) → keine doppelte Kontur.

Übersicht `menschen_militia_bildfolgen_v01.png` (oben je Richtung groß,
darunter Spielgröße 80 px auf #6A994E).

Prüfungen: sprite_qa 56/56 OK; mobile tsc 0 Fehler; shared-Tests 243/243.
Gerät (Emulator, emuclan, 2 Kämpfe): Laufen in allen 4 Richtungen mit
richtiger Blickrichtung, Angriff schaltet durch, Größe gleich Bogenschütze.
Gefunden (bestehende Spiellogik, nicht die Bilder): die Simulation zielt bei
jedem Gebäude auf das Ursprungsfeld (gx+0,5 / gy+0,5) = hintere Ecke, das
Gebäude wird aber mittig auf seinem Footprint gezeichnet. Nahkämpfer laufen
von vorn bis in die Grundfläche, von der Seite blicken sie zur Kamera.

## Offen / zur Abnahme

- [ ] Seitenansicht: Die Schwertspitze ragt hinter dem Hut hervor (Projektion
      der 30°-Kamera, Schwert steht hinter dem Körper) — kein Helmdorn.
- [x] Posen v01: vom Nutzer abgenommen (2026-12-21).
- [x] Export der 4 Richtungen, Lauf-/Angriffsbilder, App-Einbau (Bildfolgen v01).
- [x] Bildfolgen v01: vom Nutzer abgenommen (2026-12-21).
- [x] Kampflogik: Nahkampf-Ziel am Gebäuderand statt am Ursprungsfeld — freigegeben (2026-12-21),
      umgesetzt auf eigenem Branch `fix/nahkampf-gebaeuderand` (ab master, nicht gemergt).
- [x] ART_STYLE.md an den Anime-Look angepasst (2026-12-21: 1, 2.3, 2.4, 4.3, 4.6).
- [ ] Bogenschütze nachziehen: Referenz-Sheet v11 im Anime-Look gebaut
      (`archer_figur.py`, Branch `feat/anime-look`) — wartet auf Abnahme.

## Bewegungen v02 (2026-12-23, flüssig und mit zwei Angriffen)

Auftrag (Ufuk): „5-mal krasser … viel flüssiger angreifen … mehrere Animationen … nicht wie
eine Spielzeugfigur". Die abgenommene Figur bleibt unverändert, nur die Bewegung ist neu.
Zeitlinien in `bewegung_daten.py`, Skelett und Prüfung in `einheit_bewegung.py`, Export mit
`python einheit_export.py militia rendern` und `… packen` (je Richtung ein Sammelbild, App: `unitSheets.ts`).

| Bewegung | Bilder | Tempo | Inhalt |
|---|---|---|---|
| Stehen | 8 | 7/s | atmet |
| Laufen | 12 | 17/s | federnder Schritt, Arme gegengleich |
| Angriff | 30 | 17/s | 1. Sprunghieb von oben, 2. Schildstoß mit waagrechtem Hieb |
| Sieg | 14 | 15/s | springt und reckt Schwert und Schild (nur von vorn) |
| Umfallen | 9 | 15/s | kippt nach hinten, bleibt liegen |

- Berührungen laut Prüfung nur Knauf am eigenen Unterarm und beim Durchziehen Hand an der Tunika (gewollt).

**Gelernt (gilt für alle Einheiten):**
- Jede Bewegung von VORN (az45) UND HINTEN (az135) ansehen, az315/az225 sind die Spiegelbilder.
- Keine Hand auf dem Rücken: beim Ausholen Rumpfdrehung `d` höchstens −18° und Faust vor der Schulter (y ≥ 0,14).
- Keine lose Hand neben dem Kopf: Unterarm muss in jedem Bild zu sehen sein.
- Bildausschnitt `ortho` je Clip so groß, dass Klinge und Schweif nie den Rand berühren (`packen` bricht sonst ab).
- [ ] Bewegungen v02: Abnahme durch Ufuk offen.
