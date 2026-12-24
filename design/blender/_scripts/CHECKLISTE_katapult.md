# Checkliste Katapult (`catapult`, ab Rathaus 6)

Skripte: `katapult_figur.py` (Maschine, Look, Prüfungen, Bilder) lädt zweimal `katapult_bediener.py` (die beiden Männer).
Blatt und Vergleich: `python tools/testskripte/referenzblatt.py catapult "Katapult (neu)" <render-ordner> <ortho> lancer gesicht_lader_front=Lader gesicht_meister_front=Meister`

## Referenz-Blatt v01 (abgenommen 2026-12-24)

### Bediener (ART_STYLE 2.9, zwei neue Gesichter)
- [x] **Lader:** Brasilianer um die 28, bronzefarbene Haut, warmbraune Augen, breites Lachen, glatt rasiert, voller dunkelbrauner Lockenkopf
- [x] Lader trägt blaues Halstuch, Waffenrock mit Goldsaum, Lederpolster rechts, aufgekrempelte Ärmel; Steinkugel in einer Trage mit zwei Holmen
- [x] **Meister:** Araber um die 48, olivfarbene Haut, haselnussbraune Augen, ruhiger ernster Blick, gerade kräftige Nase
- [x] Meister trägt zurückgekämmtes schwarzes Haar mit silbernen Schläfen, gepflegten Vollbart mit Silber am Kinn, Stahlschultern mit Goldrand, Halsberge
- [x] Meister führt den langen Auslösehammer (rechts), Seilrolle links
- [x] Beide gleichrangig dargestellt, keine Klischees; kein Tuch im Haar

### Maschine
- [x] Königsblau gestrichener Rahmen mit Goldkanten und Stahlbeschlägen, vier Speichenräder mit Stahlreifen und Goldnabe
- [x] Blauer Schutzschild vorn mit Goldstern, Zierlinie und Bretterfugen; blaues Heckbanner mit Stern
- [x] Wurfarm im Seilbündel (Drehpunkt `DREH`, Winkel `ARM_W`), Löffel mit Goldrand und Steinkugel, Prallbalken mit blauem Polster
- [x] Spannwinde hinten mit Kurbelarmen und Zugseil zum Wurfarm

### Aufstellung
- [x] Lader hinten links am Löffel (dort kommt die Kugel hinein), Meister rechts am Seilbündel; so bleiben Räder, Rahmen und Wurfarm sichtbar

### Prüfungen (im Skript, Abbruch bei Verstoß)
- [x] Kopfhöhen 2,49 und 2,63 (erlaubt 2,0 bis 3,0); Füße und alle vier Räder auf einer Bodenlinie
- [x] Augen, Brauen und Mund beider Männer aus 0, 45 und 315 Grad frei
- [x] Werkzeug, Hände, Männer, Maschine und Wurfarm berühren sich nicht
- [x] `sprite_qa` 4 von 4 ohne Warnung; `size_check` 257 Strukturen, 0 zu groß
- [x] Blau ist in allen acht Ansichten die größte zusammenhängende Fläche (ohne Umrisslinien gemessen)

## Vor- und Nachteile (abgenommen, eingetragen)
+100 % gegen Mauern, +50 % gegen Verteidigung; +50 % Schaden durch Wachtürme.

## Bewegungen v01 (2026-12-24, wartet auf Abnahme)

Zeitlinien am Ende von `bewegung_daten.py` (`"catapult"`), je Clip drei Spuren: `m` Maschine, `a` Lader, `b` Meister (Zeiten in Takten).
Gerüst in `katapult_geruest.py`, Export `python einheit_export.py catapult rendern` / `packen`.

- [x] **Stehen:** beide atmen, der Lader wiegt die Kugel, der Meister behält das Feld im Auge, das Heckbanner weht.
- [x] **Fahren:** Lader schiebt hinten links mit ganzem Gewicht, Meister geht rechts mit und schiebt an der Strebe; Räder rollen passend zum Weg,
      der Rahmen federt, die Trage mit der Kugel liegt so lange im Rahmen.
- [x] **Angriff** (ein Schuss je 3,75 s): Meister holt aus und schlägt auf die Spannscheibe, der Arm schnellt hoch, die Kugel fliegt, der Rahmen ruckt.
      Dann zieht er den Arm in drei Zügen an der Winde herunter, der Lader legt die Kugel in den Löffel und holt eine neue vom Boden.
- [x] **Jubel:** Lader springt mit beiden Fäusten hoch (Trage liegt am Boden), Meister reißt den Hammer in die Luft.
- [x] **Zerstörung:** die rechten Räder brechen weg, der Rahmen sackt ab, das Schild kippt nach vorn, die Kugel rollt davon, beide fallen auf den Rücken.

Regeln:

- **Schlag seitlich:** Der Meister steht neben der Scheibe und führt den Hammer vor dem Körper nach links herunter (`treffer`). Frontal ginge der lange Stiel durch den Bauch.
  Zurück geht der Hammer unten vor dem Körper nach rechts, nie am Gesicht vorbei.
- **Wurfarm federt nach dem Schuss auf 72 Grad zurück:** Bliebe er senkrecht, stünde der Löffel vor dem Gesicht des Meisters.
- **Hammerstiel hat feste Länge** (`hammer_ab`); die Faust greift um (`gr`), der Stiel wird nie kürzer oder länger.
- **Laden:** `laden` setzt die Kugel genau in den Löffel. Der Arm ist dafür auf 21,5 Grad gezogen, höher käme der Lader nicht an die Schale, ohne sein Gesicht zu streifen.
- **Weg des Laders:** Er dreht sich nach außen weg und kommt von hinten an den Löffel, sonst zieht er die Kugel durch Winde und Banner.
- **Nicht gespiegelt:** Anders als bei einzelnen Figuren zeigen die vier Richtungen echte Ansichten (`KAMERA`), mal steht der eine, mal der andere Mann vorn.
- **Speicher:** `bilder` rendert ruhige Stellen des Angriffs nur jeden zweiten Takt, die App hält diese Bilder länger (`takte`). 150 px je Figur-Einheit beim Rendern, 68 im Atlas (`ANZEIGE`).
  `packen` wählt die Breite des Sammelbilds, bei der am wenigsten Platz verschenkt wird.
- **Steinkugel im Flug:** `stein` in `bewegung.json` ist der Abflugpunkt je Richtung, die App zeichnet sie (`drawStone` in `battleWeapons.ts`): hoher Bogen, Schatten, Staub und Brocken, kein Blitzen.
- **Augenregel:** Ein Auge, das nur noch von der Kante zu sehen ist (über 84 Grad), wird für diese Kamera ausgeblendet (`augen`), sonst steht es von hinten als weißer Fleck über den Rand.
- **Platz:** `platz=3.6` in `ANZEIGE`, sonst stehen mehrere Katapulte ineinander. Das Kartenbild (`kopf_catapult`) zeigt die ganze Maschine (`GANZ` in `build_ui_portraits.py`).
- Schnelle Prüfung ohne Rendern: `python tools/testskripte/bewegung_probe.py catapult <ordner> pruefen attack:8,34`.

### Export und Prüfung (2026-12-24)
- 79 Bilder, 288 mit allen Richtungen; sprite_qa 288/288 und 8/8 Posenbilder OK, size_check 257/257 OK, 111 MB im Speicher.
- Berührungsprüfung über alle Bilder ohne Befund. Das abgenommene Referenz-Blatt ist nach dem Umbau der Skripte pixelgleich.
- Blau ist in jeder Pose die größte zusammenhängende Fläche (ohne Umrisslinien gemessen).
- Emulator: Kämpfe von hinten und von vorn gefilmt, Fahren, Schuss, Zerstörung und Jubel im Spiel gesehen.
  Die Kugel startet am Löffel und schlägt am Gebäude ein.
- Bekannt: Steht ein Katapult direkt an einer Mauer, ragt die breite Maschine hinein (nur Anzeige).
