# Checkliste Katapult (`catapult`, ab Rathaus 6)

Skripte: `katapult_figur.py` (Maschine, Look, Prüfungen, Bilder) lädt zweimal `katapult_bediener.py` (die beiden Männer).
Blatt und Vergleich: `python tools/testskripte/referenzblatt.py catapult "Katapult (neu)" <render-ordner> <ortho> lancer gesicht_lader_front=Lader gesicht_meister_front=Meister`

## Referenz-Blatt v01 (2026-12-24, wartet auf Abnahme)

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

## Für die Bewegungen vormerken
- Von hinten (az135/225) steht das Auge des Laders als weißer Rand über den Kopf hinaus: Augenregel `auge_am_rand` in `einheit_bewegung.py` mit einschalten.
- Angriff: Meister schlägt mit dem Hammer aus, Wurfarm schnellt gegen das Polster, Lader legt nach, Winde spannt zurück.
