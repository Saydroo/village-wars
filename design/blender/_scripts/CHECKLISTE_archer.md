# Checkliste — Archer (Menschen Königreich)

> **Alte Bilder (2026-12-24 entfernt):** Überholte Fassungen und Prüfbilder, die hier noch genannt werden, liegen nur noch in Git.
> Zurückholen: `git checkout 8b0d243 -- <pfad>`.

Offene, **nicht blockierende** Feinschliff-Punkte am freigegebenen Kopf
(Kopf abgenommen am 2026-07-07). Bewusst zurückgestellt, beim nächsten
Kopf-/Sheet-Durchgang mitnehmen — kein Blocker für das v06-Sheet.

- [ ] **Feder-Ansatz etwas höher setzen.** Der Basispunkt der Goldfeder sitzt
      aktuell leicht zu tief an der Kapuze; Ansatz um ein Stück nach oben
      wandern lassen (in `unit_sheet_archer.py`: `fbase`-Phi bzw. z-Anteil des
      Ellipsoid-Ansatzpunkts anheben, Feder-Asserts bleiben gültig).
- [x] ~~**Kinnbart: leichte Fleckigkeit an der Unterkante glätten.**~~
      Entfällt mit v11: der Anime-Bogenschütze ist bartlos wie v10.

---
Erledigte/abgenommene Punkte am Kopf: Decal-Mund (glatte Fläche, dünne dunkle
Lächel-Linie), gerade Goldfeder mit Assert, geschlossene Kapuze ohne sichtbare
Kopfhaut, Schnauzer entfernt, Kinnbart zu den Mundwinkeln offen.

## v11 — Anime-Look (2026-12-21, Nutzer: „mach den Anime look weiter")

Neues Skript `archer_figur.py`, abgeleitet aus `militia_figur.py` (Milizionär
bleibt unverändert). Gleicher Körper und Stil wie der abgenommene Milizionär v09
(Gambeson-Rumpf, Polster-Schultern, Stiefel, Fäustlinge; Cel-Shader, farbige
Konturen, EEVEE). Ausrüstung und Design wie v10:

- [x] **Kapuze** „robinhood" mit gerader Goldfeder (`cp.build_hood`, unverändert).
      Haarkappe unter dem Stoff wird entfernt (stieß sonst hinten durch).
- [x] **Haar** nur als Anime-Pony (5 Büschel + 4 Deckbüschel) und je eine
      Seitensträhne vor dem Ohr — Rest liegt unter der Kapuze.
- [x] **Gesicht** jung, bartlos, freundlich: große offene Anime-Augen (Lidkante
      fast waagrecht), gebogene schmale Brauen, kleine Nase, Lächel-Linie.
- [x] **Langbogen** aufrecht in der linken Faust, 73 % der Körperhöhe,
      Sehne innen-vorn, Goldspitzen (Bauweise v10).
- [x] **Köcher** auf dem Rücken über der linken Schulter, 3 Pfeile mit
      Goldspitzen; Lage aus den echten Rückenpunkten berechnet, liegt auf dem
      Riemen auf. Riemen linke Schulter → rechte Hüfte.
- [x] **Armschiene** nur am linken Unterarm.

Prüfungen (Blender 5.2): Kopfhöhen 2,66; BOGEN-FREI +0,113; Bogenholz →
Armschiene +0,007, sichtbare Arm-Haut +0,156; SEHNE-FREI +0,096 (Schiene
+0,034); KOECHER-FREI +0,032 (Riemen +0,009); HAAR-KAPUZE +0,016; AUGEN-FREI
az0/315/45 je 0 verdeckt; PONY-FREI ≤ 1 %; sprite_qa 4/4 OK.
Farbanteile 3/4: Blau 45 %, Braun 34 %, Haut 16 %, Gold 1 %.

- [x] ~~Referenz-Sheet v11: Abnahme durch Nutzer.~~ Nicht abgenommen — Nutzer
      wünscht das Design nach seinem Anime-Referenzbild (→ v12).
- [ ] Danach: Posen (Stehen, Laufen, Angriff, Sieg), Bildfolgen 4 Richtungen,
      App-Einbau (ersetzt Mixamo-Lauf/Idle und alte Angriffsbilder).
- Hinweis: In der neutralen Referenzhaltung liegt der Bogen in der
  3/4-Silhouette nah am Körper (wie v10); die Posen müssen ihn seitlich
  abstehen lassen (ART_STYLE 2.5).

## v12 — nach Anime-Referenzbild des Nutzers (2026-12-21, „mach den Bogenschützen eher so")

Übernommen aus der Referenz (Dark-Fantasy-Anime-Bogenschütze), angepasst an
ART_STYLE (Chibi ~2,5 Kopfhöhen, Königsblau als Fraktionsfarbe):

- [x] **Gesicht** ernst/markant: schräge Anime-Augen, kräftige Brauen, schmaler Mund.
- [x] **Bart** kurz an Kinn und Kieferlinie (Wangen frei) + dünner Schnauzer,
      Bauweise aus dem Milizionär v09; dunkleres Haar.
- [x] **Kapuze** ohne Feder; **Schulterumhang** mit Zackensaum, Goldborte und
      Bronze-Brosche (Hülle aus dicht abgetasteten Körperflächen, liegt oben an).
- [x] **Lederwams** dunkelbraun, **Leinenärmel** creme mit Umschlag,
      **Armschienen an beiden Armen**, Stahlschnalle, **Gürteltasche**.
- [x] **Reflexbogen** mit Griffwicklung; Pfeile mit cremefarbenen Federn (3 Fahnen).
- [x] Hals/Rumpf-Oberkante in dunkler Halsschatten-Stufe (kein heller Hautstreifen
      zwischen Bart, Kapuze und Umhang).

Prüfungen (Blender 5.2, streng): Kopfhöhen 2,66; Bogen 74 % T; BOGEN-FREI +0,015;
BOGEN-ARM +0,024 / Haut +0,107; SEHNE-FREI +0,022 (Schiene +0,036); KOECHER-FREI
+0,010 (Riemen +0,063); HAAR-KAPUZE +0,016; BART-KAPUZE +0,000; UMHANG-FREI +0,017;
AUGEN-/IRIS-/PONY-FREI und MUND-SICHTBAR az0/315/45 je 0 %; sprite_qa 4/4 OK.
Farbanteile Front: Blau 40 %, Braun 39 %, Haut 15 %, Gold 1 % (v11: 47/31/19);
3/4: 41/38/15; Rücken: 62/29/5.

- [x] Referenz-Sheet v12 (`menschen_archer_ref-sheet_v12.png`): vom Nutzer
      abgenommen (2026-12-21, „ja mach").
- [ ] Offen beim Nutzer: Umhang grün wie in der Referenz? (ART_STYLE: Grün ist für
      die Elfen reserviert, Königsblau bleibt vorerst.)

## Posen v08 — Stehen, Laufen, Angriff, Sieg (2026-12-21, nach Referenz v12)

Dateien `menschen_archer_<pose>-az45|az135_v08.png`, Übersicht
`menschen_archer_posen_v08.png` (v08, weil v01–v07 der alten Pipeline belegt sind).
Spielansichten wie beim Milizionär: Kamera az45/az135, az315/az225 = Spiegelbild.
Referenz-Sheet v12 bleibt pixelgleich (Neu-Render, Abweichung 0).

- [x] **Stehen:** Bogen locker in der linken Faust, oben nach außen geneigt (steht
      in beiden Ansichten seitlich über die Silhouette), leichtes Lächeln.
- [x] **Laufen:** Laufzyklus wie Milizionär (Schritt, Schwungbein, Wippen, Armpendel),
      Bogen nach vorn geneigt; 12 Phasen streng geprüft.
- [x] **Angriff:** seitlicher Schützenstand (Körper im Spiel um 90° gedreht, Pfeil
      zeigt zum Ziel, Brust/Gesicht in beiden Ansichten sichtbar — kein Schuss mit
      dem Rücken zur Kamera), Bogenarm gestreckt, Sehne als V zur Zughand, Ellbogen
      der Zughand oben, Schusspfeil mit Goldspitze und hellen Federn, leicht nach oben.
- [x] **Sieg:** V-Pose — Bogen senkrecht hochgereckt (überragt die Kapuze), rechte
      Faust oben, offener Jubelmund (Bauweise Milizionär).
- [x] Umhang posenfest: liegt bei gehobenem Arm nur am Arm-Ansatz auf, Saum hebt
      sich über kreuzende Arme, bei hochgereckten Armen öffnet sich ein Armschlitz.

Prüfungen (streng, Stehen / Laufen / Angriff / Sieg): BOGEN-FREI +0,068 / +0,137 /
+0,207 / +0,330; BOGEN-ARM Schiene +0,026 / +0,031 / +0,025 / +0,054, Haut +0,028 /
+0,045 / +0,034 / +0,046; SEHNE-FREI +0,115 / +0,114 / +0,023 / +0,120; PFEIL-FREI
(Angriff) Körper +0,032, Bogen +0,006; KOECHER-FREI +0,010; UMHANG-FREI +0,009 /
+0,011 / +0,001 / +0,001; GESICHT-FREI az0/45/315 überall 0 verdeckt; FUESSE-BODEN
−0,004; Laufzyklus in 12 Phasen (0…0,9) ohne Warnung; sprite_qa 8/8 OK. Größte zusammenhängende Fläche überall Blau (ART_STYLE 2.2);
Gesamtanteil Braun liegt bei Angriff (az45/135) und Sieg az45 über Blau
(Wams, Bogen, Armschienen werden durch die gehobenen Arme frei).

- [x] Posen v08: vom Nutzer abgenommen (2026-12-21, „ja mach").
- [x] **Korrektur v09 (Nutzer: „hält den Bogen falsch rum"):** Bei Stehen und
      Laufen zeigte die Sehne nach außen/vorn und der Holzbogen zum Körper —
      umgekehrt zu Referenz-Sheet und Angriff. Jetzt Holz nach AUSSEN, Sehne
      zum Körper (innen, leicht vorn vor dem Unterarm). Bogen fast senkrecht,
      oben leicht nach außen/hinten: von vorn ein klares D neben dem Körper,
      von hinten ragt der obere Wurfarm über die Schulter. Linke Faust etwas
      weiter außen/höher (−0,90 / 0,92). Laufzyklus pendelt jetzt um die
      Faustlage aus der Posen-Tabelle. Dateien `..._idle|walk-az45|az135_v09.png`,
      Übersicht `menschen_archer_posen_v09.png` (Angriff/Sieg unverändert).
      Prüfungen streng: Stehen Holz +0,076, Schiene +0,044, Haut +0,047, Sehne
      +0,026 / Schiene +0,041, Umhang +0,008; Laufen in 12 Phasen ohne Warnung
      (Sehne ≥ +0,021); Referenz-Sheet unberührt; sprite_qa 4/4 OK.
- [x] Sieg: Nutzer bestätigt, dass er so bleibt („das passt so").
- [x] **Korrektur v10 (Nutzer: „vom Rücken aus ist der Bogen immer noch falsch
      rum"):** v09 hatte das Holz nur seitlich nach außen gedreht — das wirkte
      von vorn richtig, die Rückansicht blieb aber wie v08. Jetzt hält er den
      Bogen wie beim Schuss: Holz nach VORN, Sehne nach HINTEN (bow_out
      (−0,3 / 1 / 0), Achse (−0,28 / 0 / 1)). Von vorn weiter das D mit Holz
      außen, von hinten liegt die Sehne zur Kamera. Linke Faust beim Laufen auf
      y 0,13 (Umhang/Arm bei Rückschwung, Sehne/Umhang bei Vorschwung frei).
      Dateien `..._idle|walk-az45|az135_v10.png`, Übersicht
      `menschen_archer_posen_v10.png`. Prüfungen streng: Stehen Holz +0,090,
      Schiene +0,049, Haut +0,051, Sehne +0,040 / Schiene +0,039, Umhang
      +0,008; Laufen (Pose) Holz +0,095, Sehne +0,028, Umhang +0,011; Laufzyklus
      in 21 Phasen ohne Warnung; sprite_qa 4/4 OK; größte Fläche Blau.
- [x] Posen v10: vom Nutzer abgenommen (2026-12-21, „jetzt passt alles").

## Bildfolgen v01 (2026-12-21, Posen v10 abgenommen)

Export: `archer_export_clips.py` (Muster `militia_export_clips.py`), je Clip
EIN Bildausschnitt über alle Frames und Richtungen (ortho = 1,13 × größte
Ausdehnung), 512er Render → 256er App-Assets `archer_{clip}_az{AZ}_fNN.png`,
Manifest `unit_poses.archer` (Anker je Clip/Richtung, master = ortho · 512 / 3,10
wie beim Milizionär). Kontaktbogen `menschen_archer_bildfolgen_v01.png`.

- [x] Stehen: 1 Bild (abgenommene Standpose v10). master 466.
- [x] Laufen: 10 Phasen (0 … 0,9) des Zyklus, t = 0 = abgenommene Laufpose v10.
      master 483. Anker je Richtung über alle 10 Bilder identisch (geprüft).
- [x] Angriff: 3 Schlüsselbilder, master 481, Reihenfolge
      `[1,1,2,2,0,0,0,0,0,0]` bei 10 fps (1,0 s):
      - 0 Zielen = abgenommene Angriffspose v08 (pixelgleich, 0 Pixel Abweichung)
      - 1 Lösen: kein Pfeil, Sehne gerade, Zughand schwingt 0,22 hinter das Kinn
      - 2 Spannen: neuer Pfeil eingelegt, Zughand am Kinn, Auszug 0,70; der
        Bogenarm ist noch gebeugt (Ellbogen seitlich), der Bogen sitzt näher am
        Körper. Weiter vorn schnitte der kurze Chibi-Arm den Umhang (geprüft).
      Prüfungen streng alle drei bestanden. Spannen: Holz +0,016, Schiene
      +0,041, Haut +0,038, Sehne +0,047, Pfeil +0,032 / Bogen +0,006, Umhang
      +0,001, Gesicht in az45/315 frei.
- [x] Richtungen wie beim Milizionär: az45 unten-links, az315 unten-rechts,
      az135 oben-rechts, az225 oben-links; nach links schauend = Spiegelbild.
      Beim Angriff steht die Figur seitlich zum Ziel (YAW 90 über die Kamera,
      `game_cam` in archer_figur.py), der Pfeil zeigt in Blickrichtung (zum Ziel).
- [x] sprite_qa 56/56 ohne Warnung.
- [x] App: `humanUnitAssets.ts` lädt den Bogenschützen wie den Milizionär
      (ARCHER_FRAMES idle 1 / walk 10 / attack 3). Die alten Mixamo-Laufbilder
      (Bogen am Rücken) und der alte Custom-Angriff werden nicht mehr geladen;
      die alten Dateien (`archer_*_az*.png` Standbilder, `archer_walk_az*_f10.png`)
      liegen noch im Ordner, werden aber nicht gebündelt.
- [x] Typecheck Mobile + Gesamtprojekt 0 Fehler, Shared 246/246, Server 182/182.
- [x] Gerätetest (Emulator, 2 echte Kämpfe gegen Bot-Dörfer, 2026-12-21):
      Laufen in allen vier Richtungen mit Bogen in der Hand, Angriff zielt in
      allen vier Richtungen zum Rathaus, Zielen → Lösen → Spannen läuft im Takt
      durch, Größe passt zum Milizionär, hinter dem Rathaus korrekt verdeckt.
- [x] Bildfolgen v01: abgenommen (2026-12-22, mit der Freigabe zum Merge nach master).
- [x] Entschieden (2026-12-22, Nutzer): Kapuze/Umhang bleiben **blau** (Menschen = Blau, Grün bleibt den Elfen).
- [x] Aufgeräumt (2026-12-22): 16 alte App-Bilder der Vorgänger-Pipeline entfernt (`archer_{idle,walk,attack}_az*.png`, `archer_walk_az*_f10.png`), keine Verweise mehr.

## Bewegungen v02 (2026-12-23, flüssig und mit zwei Angriffen)

Auftrag (Ufuk): „5-mal krasser … viel flüssiger angreifen … mehrere Animationen … nicht wie
eine Spielzeugfigur". Die abgenommene Figur bleibt unverändert, nur die Bewegung ist neu.
Zeitlinien in `bewegung_daten.py`, Skelett und Prüfung in `einheit_bewegung.py`, Export mit
`python einheit_export.py archer rendern` und `… packen` (je Richtung ein Sammelbild, App: `unitSheets.ts`).

| Bewegung | Bilder | Tempo | Inhalt |
|---|---|---|---|
| Stehen | 8 | 6/s | atmet, Bogen wie Pose v10 (Holz nach vorn, Sehne nach hinten) |
| Laufen | 12 | 16/s | federnder Schritt, Bogenhaltung wie v10 |
| Angriff | 32 | 16/s | 1. Schuss im Stand, 2. Sprungschuss, dazwischen nachladen und spannen |
| Sieg | 14 | 14/s | Haltung der abgenommenen Pose bleibt, dazu Sprung (nur von vorn) |
| Umfallen | 9 | 14/s | kippt nach hinten, bleibt liegen |

- Nach dem Schuss schnellt die Hand nur bis zur Hüfte zurück, nicht hinter den Kopf.
- Den fliegenden Pfeil zeichnet die App zum Zeitpunkt `schuss` (`battleUnits.ts`).
- Beim Nachladen liegt der Bogen vor Rock und Bein (Berührung laut Prüfung, sieht in beiden Ansichten sauber aus).

**Gelernt (gilt für alle Einheiten):**
- Jede Bewegung von VORN (az45) UND HINTEN (az135) ansehen, az315/az225 sind die Spiegelbilder.
- Keine Hand auf dem Rücken: beim Ausholen Rumpfdrehung `d` höchstens −18° und Faust vor der Schulter (y ≥ 0,14).
- Keine lose Hand neben dem Kopf: Unterarm muss in jedem Bild zu sehen sein.
- Bildausschnitt `ortho` je Clip so groß, dass Klinge und Schweif nie den Rand berühren (`packen` bricht sonst ab).
- [ ] Bewegungen v02: Abnahme durch Ufuk offen.
