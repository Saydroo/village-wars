# ART_STYLE.md – Verbindlicher Art-Style für Village-Wars

> Oberste Instanz für alle Charakter- und Einheiten-Grafiken. Bei Konflikt mit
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
- 70/20/10: 70 % Fraktionsfarbe, 20 % Sekundär (Leder, Holz, Metall),
  10 % Akzent (Spitzen, Schnallen, Federn).
- Die größte zusammenhängende Fläche ist die Fraktionsfarbe (Kleidung), nie die Haut.
- Max. 6 bis 8 unterscheidbare Farbtöne pro Einheit.
- Haut dominiert nie (kein nackter Oberkörper; Ausnahme nur als Erkennungsmerkmal,
  dann großes farbiges Kleidungsstück als Ausgleich).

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
   oder abgenommene Versionen nie überschreiben. App-Bilder
   `einheit_zustand_azNN_fNN.png` (erzeugt von `<einheit>_export_clips.py`).
6. **Rendering:** Einheiten sind reine Blender-5.2-Renders mit EEVEE, Cel-Shader
   und Inverted-Hull-Umrisslinien, ohne KI-Nachbearbeitung. Referenz:
   `militia_figur.py` (Argument `anime`) und `archer_figur.py`.
   Gebäude bleiben vorerst beim weichen Cycles-Look, bis dafür entschieden wird.
