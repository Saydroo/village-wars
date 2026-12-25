# ART_STYLE.md – Verbindlicher Art-Style für Village-Wars

> Oberste Instanz für alle Grafiken: Einheiten, Gebäude, Mauern und sonstige Strukturen. Bei Konflikt mit
> einem Skript, Prompt oder einer Checkliste gewinnt diese Datei.

## 1. Ziel-Look

Freundlicher Mobile-Strategy-Look im **Anime-Stil**: Chibi-Proportionen, große
flache Farbflächen mit harten Cel-Schatten, farbige Umrisslinien, Anime-Augen,
Haar aus großen Büscheln. Sofort lesbar bei 80 px Höhe.
Referenz: Milizionär v09 und Bogenschütze v12.
**Nicht:** realistische Anatomie, painterly Fantasy, fotorealistisches Licht.

## 2. Harte Regeln

### 2.1 Proportionen
- Körper = 2,5 Kopfhöhen (erlaubt 2,0 bis 3,0).
- Kopf, Hände und Waffe übergroß; Waffe mind. 60 % der Körperhöhe.
- Beine kurz und stämmig, Füße groß und einfach, Hals kaum sichtbar.

### 2.2 Farben
- Die größte zusammenhängende Farbfläche ist in JEDER Ansicht und Pose die
  Fraktionsfarbe (Kleidung), nie Haut, Leder oder Holz. Wird bei jeder Abnahme gemessen.
  Ausnahme Erzengel (Ufuk, 2026-12-25): Seine weißen Flügel zählen nicht mit, gemessen wird die Figur ohne Flügel.
- Sekundärfarben (Leder, Holz, Metall) und Akzente (Spitzen, Schnallen) sind frei,
  solange diese Regel hält.

### 2.3 Shading und Linien
- Cel-Shading: harte Lichtkante, max. 2 Schattenstufen + 1 Highlight.
  Schatten farbig (Haut rosig, Stoff/Metall kühl), nie grau.
- Umrisslinien sind Pflicht: jedes Teil im dunklen Ton seiner eigenen Farbe
  (ca. 22 % Helligkeit), nie reines Schwarz; dünne Teile mit dünnerer Linie.
- Highlights klein und hart (Haar als Glanzband mit Zacken, Metall als schmaler
  Streifen). Kein Chrom, keine großen weißen Glanzflächen.
- Nichts unter 4 px Strukturgröße: kein Karo, keine Kettenringe, keine
  Einzelhaare, keine Muskeln/Adern, keine Faltenschraffur. Fell/Stoff nur über
  die Silhouettenkante andeuten.

### 2.4 Gesicht
- Anime-Augen (Wimpernstrich, Iris mit Verlauf, Pupille, zwei Glanzpunkte),
  schmale spitze Brauen, kleine Nase. Charakter über Augen- und Brauenform.
- Haar und Bart als wenige große Büschel mit Spitzen und gezeichneten Strähnen.
- Augen und Brauen sind NIE verdeckt (Kopfbedeckung, Pony); im Blender-Skript
  per Assert geprüft.
- Bei 80 px muss das Gesicht als Gesicht erkennbar sein.

### 2.5 Silhouette
- Jede Einheit ist als schwarze Silhouette eindeutig erkennbar.
- Fernkämpfer: Bogen steht seitlich ab. Nahkämpfer: Waffe und Schild klar
  getrennt vom Körper. Waffe und Arme verschmelzen nie zu einem Klumpen.

### 2.6 Kamera und Format
- Leicht erhöhte 3/4-Ansicht (ca. 30° von oben) wie die Spielkamera.
- Transparenter Hintergrund, Figur füllt 85 bis 90 % der Bildhöhe.
- Beide Füße auf einer Bodenlinie. Kein Bodenschatten im Sprite (macht die Engine).
- Kein Text und keine Level-Zahlen im Bild (gehören in die UI).

### 2.7 Größe: Das Rathaus ist immer das größte
- Keine Struktur (Gebäude, Mauer, Deko …) ist größer als das Rathaus derselben Stufe:
  weder in Höhe noch Breite noch Grundfläche, Fahnen und schwebende Teile zählen mit.
- Prüfung vor jeder Abnahme: `python tools/size_check.py`.

### 2.8 Stufen-Themen: Alles richtet sich nach dem Rathaus
- **Gleich viele Stufen:** Jede Struktur hat genau so viele Stufen wie das Rathaus (aktuell 10),
  jede mit eigener Grafik. Ein Entwurf ist erst vollständig, wenn alle Stufen da sind.

Jede Struktur und jede Einheit der Stufe N übernimmt das Thema der Rathausstufe N:
den Farbton und mindestens ein Motiv, das zu ihrer Funktion passt (Stufe 7 z. B.
Blitzspulen an der Kanone, Mauer aus dunklem Schiefer, Funken am Bogen).

| Stufe | Thema     | Farbton                             | Motive                                   |
|-------|-----------|-------------------------------------|------------------------------------------|
| 1     | Holz      | warmes Holz, cremefarbener Putz     | Fachwerk, Schindeln, Laterne             |
| 2     | Stein     | heller Naturstein, Holz             | Steinsockel, Uhr, Kaminrauch             |
| 3     | Metall    | Naturstein, Stahlgrau               | Stahlbeschläge, Spitzhelme               |
| 4     | Magie     | Naturstein, Türkis #8DEBFF          | schwebende Kristalle, Zauberring         |
| 5     | Legendär  | Weiß #ECE8E1, Gold                  | Krone, Goldkanten, Banner                |
| 6     | Himmel    | Marmor #F4F2F8, Gold, Himmelblau    | Wolken, schwebende Inseln                |
| 7     | Sturm     | Schiefer #8E97B5, Nachtblau #24448E | Gewitterwolke, Regen, Blitze             |
| 8     | Sonne     | Sandstein #F3E3C4, Gold             | Sonnenscheibe, Strahlen, Zwiebelkuppel   |
| 9     | Kosmos    | Flieder #ECE7F6, Violett #4B3FA8    | Sterne, Mond, Planetenringe              |
| 10    | Göttlich  | Marmor, Gold, Eiskristall #BFF4FF   | Strahlenkranz, Heiligenschein, Kristalle |

- Vorbild: `design/blender/buildings/town_hall_anime/menschen_town-hall_stufen_v05.png`.
- Keine Flügel an Strukturen (Ufuk, 2026-12-25). Himmlisch wirkt Stufe 10 durch den Strahlenkranz: feiner Goldring mit
  Kristallstrahlen, dreht sich langsam hinter dem Bauteil (`strahlenkranz()` in `town_hall_anime.py`). Der Erzengel behält seine Flügel.
- Die Fraktionsfarbe bleibt nach 2.2 die größte Fläche der Einheiten; das Thema
  bestimmt ihren Ton, die Nebenfarben und die Akzente.

### 2.9 Vielfalt: Jeder soll sich wiederfinden

- Neue Figuren sind Frauen und Männer mit verschiedenen Hauttönen und Herkünften, zum Beispiel hellhäutig, dunkelhäutig, asiatisch, lateinamerikanisch, arabisch.
- Pflicht bei den Menschen (Ufuk, 2026-12-24): hellhäutige, dunkelhäutige, asiatische und brasilianische Frauen UND Männer kommen alle vor.
  Wer welche Einheit ist, steht in `docs/EINHEITEN_PLAN.md`; vor jeder neuen Figur dort nachsehen.
- Keine zwei Figuren mit demselben Gesicht: Hautton, Haar, Gesichtsform und Ausdruck unterscheiden sich klar von allen fertigen.
- Hautton, Gesichtszüge, Augenform und Haar gehören zur Figur und stehen als Punkt in ihrer Checkliste.
- Gleiche Würde: Frauen tragen dieselbe volle Rüstung wie Männer, keine Klischees und keine Witzfiguren. Die Herkunft bestimmt nie Stärke oder Rolle.
- Dunkle Haut braucht helle Glanzkanten und eine Kontur im dunklen Hautton, damit das Gesicht bei 80 px lesbar bleibt.

## 3. Fraktionsfarben

Führende Quelle: die Fraktionsblätter in `design/referenzen/fraktionen/`.

| Fraktion  | Primär             | Sekundär                      | Akzent        |
|-----------|--------------------|-------------------------------|---------------|
| Menschen  | #2A5AA0 Königsblau | #A9AEB6 Stahl / #7A5230 Leder | #D8A94E Gold  |

- Menschen bleiben **blau** (Entscheidung 2026-12-22). Grün ist den Elfen vorbehalten.
- Die Palette jeder weiteren Fraktion wird festgelegt, BEVOR ihre erste Einheit
  entsteht. Keine zwei Fraktionen mit ähnlicher Primärfarbe.

## 4. Workflow pro Einheit

1. **Referenz-Sheet zuerst:** Front, 3/4, Seite, Rücken in neutraler Haltung.
   Posen erst, wenn Ufuk das Sheet abgenommen hat.
2. **Danach nur ableiten:** Posen, Bildfolgen und Skins entstehen aus demselben
   abgenommenen Figur-Skript (gleiche Geometrie und Ausrüstung), nie neu gebaut.
3. **Checkliste** `design/blender/_scripts/CHECKLISTE_<einheit>.md` mit der
   Ausrüstung führen und nach jeder Generierung dagegen prüfen.
4. **QA vor Abnahme** (`python tools/sprite_qa.py`, Warnungen müssen behoben sein):
   - 80-px-Test auf Grasgrün (#6A994E): Einheit und Rolle in unter 1 s erkennbar.
     Dünne helle Teile (Sehnen, Riemen) müssen einzeln sichtbar bleiben, sonst
     dicker oder dunkler bauen.
   - Silhouetten-Test: von allen anderen Einheiten der Fraktion unterscheidbar.
   - Alpha-Check: nichts abgeschnitten, keine halbtransparenten Artefakte.
5. **Dateinamen:** Design-Renders `fraktion_einheit_zweck_vXX.png`
   (z. B. `menschen_archer_ref-sheet_v12.png`); Version hochzählen, gezeigte
   oder abgenommene Versionen nie überschreiben. App-Bilder: je Richtung ein
   Sammelbild `einheit_azNN.webp` (erzeugt von `einheit_export.py`).
   Bewegungen stehen in `bewegung_daten.py` und bewegen die abgenommene Figur nur.
6. **Rendering:** Einheiten sind reine Blender-5.2-Renders mit EEVEE, Cel-Shader
   und Inverted-Hull-Umrisslinien, ohne KI-Nachbearbeitung. Referenz:
   `militia_figur.py` (Argument `anime`) und `archer_figur.py`.
   Gebäude und Mauern entstehen genauso (Baukasten `town_hall_anime.py`, je Stufe ein Bild).
