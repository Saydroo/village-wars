# Village Wars — Projekt-Status

> Bei Sessionstart zuerst lesen. Spec: [BRIEFING.md](../BRIEFING.md) (einzige Quelle der Wahrheit),
> Setup: [README.md](../README.md), Ausbauplan: [ROADMAP.md](ROADMAP.md), Grafik-Regeln: [ART_STYLE.md](../ART_STYLE.md).
> Die lange Fassung mit dem kompletten Verlauf bis 2026-12-20 (1510 Zeilen) liegt in Git:
> `git show a92f466:docs/STATUS.md`.

**Stand 2026-12-25:** Alle 6 Briefing-Phasen und das Programm „CoC-Level" (P1–P9) fertig.
Grafik im Anime-Look: alle 15 Menschen-Gebäude mit je 10 Stufen, Baustelle, Ruinen, Boden (Insel), alle 12 Menschen-Einheiten fertig; danach Volk für Volk.
Einheiten-Liste gekürzt (2026-12-24): Menschen 12, jedes andere Volk künftig 10 eigene, siehe `docs/EINHEITEN_PLAN.md`.
Interface seit 2026-12-23 komplett neu (siehe „Interface" unten).
Tests: Shared 311, Server 199 (`npm test`, `npm run test:server`, `npm run test:types`). DB-Migration 021.

---

## 1. Projekt

- Mobiles Aufbau- und Echtzeit-PvP-Strategiespiel (Clash of Clans × Age of Empires).
- Monorepo (npm workspaces): `apps/mobile` (Expo/React Native + Skia), `packages/shared`
  (Typen, Validierung, reine Spiellogik inkl. Kampfsimulation), `server` (Express, Socket.io, PostgreSQL).
- **Eiserne Regel:** Alle Zahlenwerte stehen in `server/config/game-config.json`, nie im Code.
  Der Server liefert sie über `GET /api/config`, die App cached sie.

## 2. Umgebung und Dev-Stack (diese Maschine)

- **Ordner-Übersicht:** `C:\Users\Ufuk\Claude Code\LIESMICH.txt` (was liegt wo), Testskripte: `tools/testskripte/LIESMICH.txt`, alle Tests: `python tools/leise.py bash tools/testskripte/alle_tests.sh`. Bei Änderungen mitpflegen.
- **Node 26** unter `C:\Program Files\nodejs`, ist NICHT im PATH der Tool-Shells. Vor node/npm:
  `$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')`
- **PostgreSQL 17** portabel unter `C:\Users\Ufuk\Claude Code\Werkzeuge\Testdatenbank`, Port **55432**, User `postgres` ohne Passwort,
  DB `village_wars`. Kein Docker, kein Redis (Matchmaking und Kampf laufen bewusst im Prozess).
  Von Hand: `& "C:\Users\Ufuk\Claude Code\Werkzeuge\Testdatenbank\pgsql\bin\pg_ctl.exe" -D "C:\Users\Ufuk\Claude Code\Werkzeuge\Testdatenbank\data" -o "-p 55432" -l "C:\Users\Ufuk\Claude Code\Werkzeuge\Testdatenbank\pg.log" start`.
  Migrationen: `npm run migrate --workspace @village-wars/server` (mit `DATABASE_URL=postgresql://postgres@localhost:55432/village_wars`).
- **Dev-Stack nur über die Scheduled Tasks** (laufen im Taskplaner-Dienst, überleben Shell-Ende, starten bei Absturz neu):
  `VW_Postgres` (:55432), `VW_Backend` (:4000), `VW_Metro` (:8081, startet mit Cache-Reset `-c`),
  `VW_BotPresence` (hält den Vollbasis-Bot `botfull` online als Verteidiger), `VW_Emulator` (Skript `emulator-daemon.ps1`, AVD `vw_pixel`, `-gpu host`; startet NICHT über dev-up.ps1,
  sondern per `Start-ScheduledTask VW_Emulator`).
  Alles auf einmal: `.\dev-up.ps1` (idempotent, setzt auch `adb reverse tcp:8081 tcp:8081` und `tcp:4000 tcp:4000`).
  Neu registrieren: `.\daemons-install.ps1`.
- **Android:** Android Studio (JBR = Java 21) unter `C:\Program Files\Android\Android Studio`, SDK unter
  `%LOCALAPPDATA%\Android\Sdk`, AVD `vw_pixel` (Pixel 6, API 35, x86_64, 4 GB RAM, WHPX).
  Windows-Defender-Ausnahme für `apps\mobile\android` ist gesetzt (sonst scheitert Gradle).
- **App-Stack:** Expo SDK 58.1.4, React Native 0.88.2, React 19.3, Skia 2.14, Reanimated 4.7.1 + Worklets,
  neue Architektur, Hermes. App mit TypeScript 6, Server/Shared mit TypeScript 5.9.
- **Blender 5.2.6 LTS** portabel unter `C:\Users\Ufuk\Claude Code\Werkzeuge\Blender\blender-5.2.6-windows-x64\` (gepflegt bis 07/2028),
  4.2.3 als Rückfall daneben. Pfad zentral in `design/blender/_scripts/blender_exe.py` (überschreibbar per `VW_BLENDER`).

### Android-Build (nur nach nativen Änderungen nötig)
```
JAVA_HOME = C:\Program Files\Android\Android Studio\jbr   ANDROID_HOME = %LOCALAPPDATA%\Android\Sdk
cd apps\mobile && npx expo prebuild --clean --platform android --no-install
cd apps\mobile\android && gradlew.bat :app:assembleDebug -PreactNativeArchitectures=x86_64 --console=plain
adb install -r apps\mobile\android\app\build\outputs\apk\debug\app-debug.apk
```
Gradle 9.4.1, NDK 27.1, compileSdk 37. Voller Neubau ~6 min. Das Config-Plugin
`apps/mobile/plugins/withWindowsBuildFixes.js` schreibt die Windows-Fixes (Defender, CMake-Pfadlänge) bei jedem prebuild.

## 3. Testkonten (lokale Dev-DB)

- `emuclan` / `emuclan123` — Haupt-Testkonto: Menschen, RH5, Leader von **EmuGarde [EMU]**.
  Sein Dorf ist das Referenz-Layout (Generator `tools/layout/emuclanLayout.ts`, DB-Applier `server/scripts/relayout_emuclan.ts`).
- `demobuild`, `demobuild2` / `demobuild123` · `dragontest1` / `dragontest123` (Drachenmenschen).
- `botfull` — Bot mit 80-Gebäude-Kopie des emuclan-Layouts, Gegner für Kampftests.
- Login am Emulator macht Claude selbst (Nutzerwunsch). Der „Anmelden"-Knopf liegt über der Tastatur, kein BACK drücken.

## 4. Was fertig ist

- **Phase 1–6:** Auth (JWT, E-Mail, Apple/Google-Prüfung), Dorf (Bauen, Upgrades, Produktion, Inventar),
  Echtzeit-PvP über Socket.io mit Bots und Matchmaking, Clans/Chat/Burg/Krieg/Ranglisten/Saisons,
  Dungeon (Schwierigkeiten, Zufallswellen, Boss) und Monetarisierung (Goldbarren, Skins, IAP im Sandbox-Modus),
  Effekte/Game Juice.
- **CoC-Level P1–P9:** Daily Rewards, Erfolge, Truppen-Level/Forschungslabor, Quests, Zielprioritäten, Helden,
  Season-Pass, Onboarding, Clan-Chat, Spenden-Anfragen, Freundschaftskämpfe. Limited-Time-Events
  (aktuell Winter-Event „Frostfeldzug", 20.12.2026–01.02.2027).
- **8 Fraktionen** inkl. Drachenmenschen. Grafik bisher nur für die **Menschen**.
- **Gebäude-Wirkungen:** Alle 10 Spezialgebäude, Kaserne, Labor und Heldenhalle wirken je Stufe
  (`packages/shared/src/game/buildingEffects.ts`, Werte in der Config, Tabellen im Briefing §5/§6). Es zählt die höchste
  fertige Stufe im Dorf. Mauern lassen sich alle auf einmal ausbauen; Mauer-HP wachsen jetzt wie im Briefing um 30 % je Stufe.
- **Kampf (Dez. 2026):** Nahkämpfer greifen an der Gebäudekante an, Verteidigungsreichweite ab der Grundfläche;
  Wegsuche der Angreifer in `packages/shared/src/game/pathing.ts` (eine Wegkarte je Einheitentyp, neu nur wenn ein Gebäude
  fällt oder eine Einheit dazukommt): offene Wege und erreichbare Gebäude zuerst, Mauern nur einschlagen, wenn es sich lohnt
  (`combat.wall_breach_weight`), Fernkämpfer schießen über Mauern. Karte ziehen im Kampf ohne Neu-Render; kein App-Hänger mehr, wenn der Server den Kampf nicht mehr kennt.

## 5. Grafik (Stand)

- **Gebäude:** alle 15 Menschen-Typen (mit Handelsposten) im Anime-Look mit eigenem Bild je Stufe; Spezialgebäude der anderen Fraktionen noch Vektor-Optik. Footprints in
  `packages/shared/src/game/footprints.ts`, Bild und Anker in `apps/mobile/src/assets/factions/humans/manifest.json`.
  Grid 44×44, Zoom in Dorf und Kampf bis 2× und heraus bis zur Gesamtübersicht (zwei Finger oder Knöpfe + / − / Übersicht), der Kampf startet mit Blick auf das ganze Dorf;
  gemeinsamer Weltmaßstab in `packages/shared/src/game/worldScale.ts`.
- **Blender-Skripte je Gebäude (Stufen 1–10):** Rathaus 1–10 (v03, `town_hall_anime.py`), Goldtresor (v01) und
  Wachturm (v04) 1–10 (`gebaeude_anime.py`, nutzt das Rathaus-Skript als Baukasten), Kanone 1–10 (v03, `kanone_anime.py`),
  Kaserne, Labor und Heldenhalle 1–10 (v01, `kaserne_anime.py`, `labor_anime.py`, `heldenhalle_anime.py`; gemeinsame
  Bauteile wie Waffen, Statue und Glaskolben in `militaer_teile.py`), Clanburg (`clanburg_anime.py`), Goldmine und
  Steinbruch (`bergbau_anime.py`), Holzfällerlager und Holzlager (`holz_anime.py`), Steinlager (`steinlager_anime.py`), Handelsposten (`handelsposten_anime.py`;
  alle v01, gemeinsame Bauteile wie Fels, Stämme, Kräne und Loren in `wirtschaft_teile.py`).
- **Stufe 10 ohne Flügel** (2026-12-25): überall `strahlenkranz()` aus dem Rathaus-Skript. Einzelne Stufen ersetzen:
  `town_hall_export.py <ordner> <fassung> 10 --typ=…`, die übrigen Stufen und das Manifest bleiben.
- **Dungeon-Tor (v01, `portal_anime.py`, Typ `dungeon_portal`, 10 Stufen nach Rathausstufe):** steht auf einer eigenen Insel mit
  Brücke vor der Küste (`PORTAL_SPOT` in `groundLayout.ts`, Boden v02), gezeichnet von `components/village/DungeonGate.tsx`.
  Zu: versiegelt mit Ketten. Offen: Ebenen, Lichter und Teilchen mit `open` im Manifest (`closedSprite()` lässt sie weg). Im Kampf immer zu.
- **Verteidigung zielt und schießt:** Kanone (alle Stufen) und Wachturm (außer 4, 7, 10: dort schießt die Spitze ohne
  Drehung) haben die Waffe als eigene Ebene in 24 Richtungen (`waffe()`/`schuss()` im Rathaus-Skript, Manifest `turn` und
  `shot`). Im Dorf schaut sie ruhig umher (`idleTurn`), im Kampf zielt sie auf das vom Server gemeldete `target_id`;
  Rückstoß, Geschoss und Einschlag zeichnet `rendering/battleWeapons.ts`.
- **Baustelle (v02, `baustelle_anime.py`):** Neubauten (Stufe 0) zeigen je nach Bauzeit Baugrube, Rohbau oder Dachstuhl,
  jeweils mit einem Bauarbeiter, der hämmert (`bauarbeiter_export.py`, `CHECKLISTE_bauarbeiter.md`). Bildfolgen in
  Gebäudeebenen: Manifest-Felder `slots` (sichtbar je Zeitschritt) und `rest` (Bild bei „Effekte reduzieren").
  Im Manifest Typ `site_2`/`site_3` (Grundfläche) mit den „Stufen" 1–3, Auswahl in `rendering/constructionSite.ts`.
- **Zerstörung im Kampf:** Das Gebäude ruckt, platzt in Bruchstücke seines eigenen Bilds, Staub und Trümmer in den Farben
  der Stufe fliegen, zurück bleibt eine brennende Ruine (`rendering/battleRuin.tsx`, rein auf dem UI-Thread, 2 s). Ruinen v01:
  `ruine_anime.py`, Manifest-Typen `ruin_1` (Mauer) bis `ruin_4` (Rathaus) nach Grundfläche, je 10 Stufen.
  Mit „Effekte reduzieren" nur Staub und stehende Ruine.
- **Schaden im Kampf:** wie bei Clash of Clans nur der Lebensbalken (`rendering/hpBar.ts`, auch im Dungeon): erscheint beim
  Treffer, blendet 2 s nach dem letzten aus. Kein Aufblitzen, keine Schadenszahlen (Entscheidung 2026-12-23).
- **Boden (v01):** Insel mit Wald, Klippe, Steg und Meer, im Dorf und im Kampf. `boden_anime.py` rendert Deko, Küste und
  Karte, `boden_export.py` packt den Atlas und schreibt `groundLayout.ts`; Wiese und Meer zeichnet `groundShader.ts`
  (Farben je Palette dort). Vorschau am PC: `boden_vorschau.mjs`. Dorf-Themes färben Wiese und Deko um.
- **Jahreszeiten (v01):** Dorf und Kampf wechseln nach Datum (`effects.map_season` in der Config, `mapSeasonAt` in shared).
  Gleiche Insel, je Jahreszeit eigener Atlas, eigene Palette, Extras (Schneemann, Kürbisse …) und Wetter (`seasonDrift.tsx`).
  Ansehen: `tools/testskripte/jahreszeit_zeigen.sh <spring|summer|autumn> [kampf]`.
  Die Gebäude bleiben absichtlich ohne Schnee (Entscheidung 2026-12-23). Das Wetter kostet nichts Messbares.
- **Mauer 1–10 (v01, `mauer_anime.py`):** acht Bildteile je Stufe (gerade, Laterne, Turm; je Richtung), Auswahl über
  `wallPiece()` in shared. Export je Teil mit `--typ=wall_…`, Übersichtsbogen mit `mauer_bogen.py`.
  - Export: `town_hall_export.py <ordner> <tag> --typ=<typ>` schreibt App-Bilder, Manifest `building_levels` und die
    require()-Liste `buildingLevelSources.ts`; mit `--entwurf` nur Design-Bilder und Größenvergleich vor der Abnahme.
  - App: `useBuildingLevelSprites` lädt nur die vorkommenden Stufen; ein neuer Typ braucht keinen App-Code. Solange ein
    Bild lädt, bleibt der Platz leer (beim Ausbau steht so lange die alte Stufe).
  - Bewegte Ebenen rechnet `buildingFxMath.ts`. Die alten Einzelbilder lädt die App nicht mehr; sie liegen nur noch
    für die Layout-Werkzeuge in `tools/` im Ordner.
- **Dorf und Kampf zeichnen komplett auf dem UI-Thread** (Reanimated + Skia). Regeln, damit die Last niedrig bleibt:
  - Keine Animation über React-State. Im Kampf meldet JS nur Ereignisse (`effects/battleFx.tsx`); Gebäude, Einheiten
    und Balken sind EIN Bild (`battleScene.tsx`).
  - Wenige Reanimated-Werte je Canvas: Skia liest beim Aufbau jeden einzeln und wartet dabei auf den UI-Thread
    (ein Wert je Gebäude = 2–3 s Stillstand).
  - Animierte Props immer über `sel()` bzw. `batched()` (`uiValues.ts`) anhängen: liest alle Werte mit EINER Abfrage
    (vorher ~900; Kartenaufbau 231 → 98 ms, auf gebremstem Emulator 2,6 → 0,2 s).
  - „LEVEL UP!", Funken und Pop-In im Dorf laufen über dieselbe Effekt-Ebene wie im Kampf (`useBattleFx`).
  - Vollbild-Canvas mit `opaque` (direkter Anzeigeweg), Umgebungs-Uhr 20 Bilder/s, Pause hinter Menü und Armee.
  - Bilder nur über `imageCache.ts` laden (ein Neuaufbau statt einem je Bild).
  - Animationen im Kampf: `liveLook.tsx` nimmt jede Gebäude-Optik EINMAL auf und frischt sie 20-mal je Sekunde auf, egal
    wie oft sie im Dorf steht. Nutzt Skia-Interna; fehlen die nach einem Update, bleibt das Bild stehen.
  - Wechseln die Effekte eines Gebäudes, muss `BuildingFxImage` neu beginnen (`key`), sonst Absturz „Missing uniform".
  - Speicher: Aufnahmen je Bild nur über `recordFrame` (`pictureRing.ts`) machen, sie gibt alte sofort frei. In der
    Zeichenschleife keine neuen `Skia.Paint()`/`Skia.XYWHRect()` (dafür `box()`): Hermes räumt deren nativen Speicher zu spät.
  - Im Kampf darf sich der React-Baum der Zeichenfläche nicht ändern (auch die Sperrzone ist ein UI-Thread-Bild):
    Ein Neuaufbau zeigt für ein Bild einen alten Stand.
  - Worklets merken sich ihre Helfer beim Anlegen: Ein Helfer muss in der Datei VOR allen Worklets stehen, die ihn nutzen,
    sonst „undefined is not a function" (der Typprüfer meldet das nicht).
  - Nach jedem Bildschirmwechsel und im Kampf alle 8 s räumt `freeMemory.ts` auf (JS 45 ms, UI-Thread 5 ms). Hermes sieht die
    Größe der Skia-Aufnahmen nicht; ohne den Anstoß im Kampf wuchs die App in großen Kämpfen (36 Einheiten) auf 780 MB,
    jetzt bleibt sie bei 505 MB (`GROSS=1 kampf_serie.sh`; `VOLL=1` mit 65 Einheiten auf Stufe 10; `LAST=1` misst zusätzlich die Auslastung).
  - Messwerte Emulator (100 % = 1 Kern): Dorf 98 → 15–24 je nach Stufe (`last_dorf.sh`), Kampf gegen 80 Gebäude 178 → 43 (5 Einheiten)
    bzw. 65–72 (36 Einheiten),
    Hänger beim Kampfstart 4,4 → 0,1 s. Messskripte: `tools/testskripte`.
- **Interface** (neu 2026-12-23): Farben, Abstände und Schriftgrößen nur in `apps/mobile/src/theme/index.ts`, Bausteine in
  `components/ui/` (`ScreenFrame` = Rahmen jedes Bildschirms, `Card`, `GameButton`, `Tabs`, `Bar`, `TaskCard`, `Field`, `Sheet`, `Txt`, `Icon`).
  Keine Emojis: 61 eigene Symbole aus `design/blender/_scripts/ui_symbole.py` → `tools/build_ui_icons.py`; Köpfe und Gebäudebilder → `tools/build_ui_portraits.py`
  (nach neuen Einheiten oder Gebäuden erneut ausführen). Der Kampfbildschirm hängt die Bedienung NICHT an `battleUpdate` (5/s), nur `LiveCanvas` tut das.
  Schwerster Kampf (65 Einheiten, Stufe 10): 57 bei frisch gestartetem Emulator, Gegnersuche 24.
  - Überschriften in Lilita One (`assets/fonts`, nur ein Schnitt → immer `fontWeight: 'normal'`), Logo und Titelbild in `TitleScene.tsx`.
  - Kopfbilder je Bildschirm: `tools/build_ui_kopfbilder.py`; Bänder, Strahlen, Muster: `ui_schmuck.py`.
  - Gegnersuche: `components/battle/MatchIntro.tsx` + `rendering/matchScene.ts` (Suche, Fund, Gegenüberstellung, Wolkenvorhang), Bilder aus
    `suche_szene.py`/`suche_inseln.py` → `tools/build_ui_szenen.py`. Antippen überspringt die Gegenüberstellung.
  - Dungeon-Kampf: `components/battle/DungeonBattleView.tsx` + `rendering/dungeonScene.ts`, Kampfplatz `dungeon_arena.py` (v02). Dieselben Figuren
    wie im Kampf, Gegner per Farbüberzug rot; Einheiten ohne eigene Bilder als Wappenscheibe. Kampfachse (`toArena`), Abstände (`GAP`, `CROWD`, `DEPTH`)
    und Bodengrenze (`FLOOR`, `BOWL`) sind reine Anzeige und müssen zu `R`, `DREH`, `LANG` und `FEUER` des Platzes passen. Ohne Emulator ansehen: `arena_vorschau.mjs`.
  - Rückfragen nur über `confirm()` aus `components/ui/ConfirmDialog.tsx`, Zurück-Taste nur über `components/ui/useBack.ts`.
  - Prüfen: `anmelden.sh` (Login), `ui_schnell.py` (Bildschirme), `kampf_rundgang.sh`, `suche_pruefen.sh`, `zurueck_pruefen.sh`, `serie.sh`,
    `kampf_film.sh` (Kampf mit eigener Armee filmen, stellt die Testkonten zurück), `dungeon_film.sh` (eine Dungeon-Welle filmen,
    öffnet den Dungeon nur für den Test). Werte durchrechnen: `dungeon_werte.ts`, `staerken_werte.ts` (nur Simulation).
- **Einheiten im Anime-Look** (Regeln: ART_STYLE.md, Blender-Skripte unter `design/blender/_scripts/`):
  - Milizionär: Sheet v09, Posen v01. Bogenschütze: Sheet v12, Posen v10. Ritter: Sheet v02, Posen v02. Speerkämpfer: Sheet v02, Posen v02. Axtkämpfer: Sheet v02, Posen v01. Schildträgerin: Sheet v01, Posen v01. Armbrustschütze: Sheet v01, Posen v01.
    Lanzenreiterin: Sheet v01, Posen v01. Katapult: Sheet v01, Posen v01. Heilerin: Sheet v01, Posen v01. Magier: Sheet v01, Posen v01.
  - Bewegungen (alle zehn): Stehen 8, Laufen 12, Angriff 30–36 (zwei Angriffe), Sieg 14–16, Umfallen 9 Bilder je Richtung.
    Katapult: ein Schuss je 3,75 s in 35 Bildern, ruhige Bilder stehen zwei Takte (`takte` in `bewegung.json`); Steinflug `drawStone`.
    Heilerin: Heil-Licht `battleHeal.ts`, Startpunkte `heil` in `bewegung.json`; wem sie folgt und wen sie heilt, steht in `shared/game/healing.ts`.
    Magier: Zauberstern `battleMagic.ts`, Startpunkte `stern` in `bewegung.json` (Kristall, Buch).
    Zeitlinien `bewegung_daten.py`, Skelett `einheit_bewegung.py`, Export `einheit_export.py`: je Richtung EIN Sammelbild
    plus `bewegung.json`. Einzelbilder in `Werkzeuge\Einheiten-Einzelbilder`.
  - App: `unitSheets.ts` lädt nur die Typen, die im Kampf vorkommen. `battleUnits.ts` rechnet auf dem UI-Thread den Weg
    zwischen zwei Server-Meldungen (5/s), Treffer, Pfeilflug, Umfallen und Jubel. Alles Optik, der Schaden kommt vom Server.
    Abstand: `shared/game/unitSpacing.ts` (`spreadUnits`) rückt Figuren auf derselben Stelle auseinander, nur die Anzeige.
    Kampf (`useUnitPlaces` in `battleScene.tsx`) und Dungeon teilen sie; Pfeile, Balken und Treffer folgen dem angezeigten Ort.
    Was bei einer Einheit vom Üblichen abweicht (Schatten, Reichweite, Platzbedarf, Abstand beim Schlagen), steht in `ANZEIGE`
    in `bewegung_daten.py` und kommt über `bewegung.json` in die App.
    Nach einem Sieg wartet `BattleScreen` 1,9 s, damit man den Jubel sieht, dann kommt das Ergebnis.
  - Übrige Einheiten haben noch keine Bilder.
- Checklisten je Einheit: `design/blender/_scripts/CHECKLISTE_<einheit>.md`. QA: `python tools/sprite_qa.py`.

- **Schonbetrieb:** Ufuk spielt nebenbei. Blender, Tests und Typprüfungen nur über `python tools/leise.py <befehl>` starten
  (läuft ein Spiel: 1 Prozess, 4 Threads, niedrigste Priorität auf CPU und Grafikkarte). Emulator: `leise.py --emulator`.

## 6. Offene Punkte

- **Grafik:** Ziel (Ufuk, 2026-12-22): Grafik und Technik insgesamt mehrere Stufen aufwerten.
  Konkret: Volk für Volk (`docs/EINHEITEN_PLAN.md`),
  Paletten der anderen Fraktionen festlegen.
- **Stufen:** Jede Struktur hat so viele Stufen wie das Rathaus (10, Entscheidung 2026-12-22; `getBuildingMaxLevel`),
  jede mit eigener Grafik. Kein Gebäude geht über die Rathausstufe hinaus (`needsHigherTownHall`, Server und App). Forschung geht
  bis zur Stufe des Labors, der Held bis zur Stufe der Heldenhalle. Lager lassen sich ausbauen (Kosten 2026-12-22 freigegeben); Rathaus Stufe 10 braucht je 3.
- **Bauen:** `placeBuilding` prüft nur die Ursprungskachel, nicht den Footprint — nötig, sobald Spieler frei bauen.
- **Config-Lücken:** keine mehr, jedes Gebäude hat Ausbaukosten bis Stufe 10. Neue Werte nie erfinden, mit Ufuk klären.
  `defense_building_cost_multiplier` (Orks) und `attack_speed_multiplier` (Elfen) stehen in der Config, wirken aber noch nicht.
- **Größe der Armee:** Das Rathaus bestimmt die Stellplätze (`army_housing`: 20 auf Stufe 1, je Stufe 5 mehr, 65 auf Stufe 10;
  `game/army.ts` in shared). Ausbildung stoppt bei voller Armee, in Kampf und Dungeon kommt höchstens diese Größe mit, der Held
  zählt nicht. Simulation gegen ein gleich hohes Dorf: mit erforschten Truppen 78–100 % Zerstörung, unerforscht ab Stufe 4 nur 39–71 %.
- **Ausbildungszeit:** Restzeit je Einheit, für alle zusammen und am Armee-Knopf im Dorf (`components/ui/Countdown.tsx`, tickt nur
  für sich). Fertige Einheiten lädt das Dorf von selbst nach. Ausgebildet wird nacheinander wie bei Clash of Clans
  (Entscheidung 2026-12-23): je Einheit eine Zeile in `unit_training_queue`, jede kommt einzeln an. `uiautomator dump` geht nicht, solange ein Countdown läuft.
- **Gegnersuche:** höchstens 1 Rathausstufe Unterschied (nach 60 s: 2), dann nach Trophäen (`matchmakingService.ts`). Nach 90 s ein
  Bot-Dorf ähnlicher Stufe, sonst das Übungsdorf auf der eigenen Stufe. Testgegner `botfull` steht deshalb wie `emuclan` auf Rathaus 5.
- **Vor- und Nachteile der Einheiten:** `unit_matchups` in der Config, Faktoren und Texte in `game/matchups.ts` (shared), genutzt von
  Kampf, Wegsuche, Dungeon, Armee und Kampfleiste. Fehlt ein Eintrag, bleibt der Schaden gleich. Werte nur nach Freigabe durch Ufuk ändern.
- **Dungeon-Balance** (freigegeben 2026-12-25): Forschung zählt, Flächenschaden auf Umstehende 10 %. Trupp 15/20/25/30 Plätze, Simulation für alle
  Wellen und Boss, bester Trupp / Schnitt aller Trupps: Leicht (Rathaus 3) 100/100 %, Normal (6) 77/38 %, Schwer (8) 79/45 %, Albtraum (10) 63/33 %.
- **Trupp im Dungeon** (2026-12-25): Auswahl in `components/dungeon/SquadPicker.tsx`, Prüfung auf dem Server (`pickSquad`, `dungeonCapacity` in
  `game/army.ts`), ohne Auswahl füllt `fitArmy` auf. Grenze und Gegner je Schwierigkeit: `army_housing` und `enemy_pool` in `dungeon.difficulties`
  (fehlen sie, gilt die ganze Armee und der gemeinsame Gegner-Pool). Trupps durchrechnen: `dungeon_trupp.ts`; mit Testwerten filmen: `dungeon_film.sh` (`WERTE`, `STUFE`, `WAHL`).
- **Zerstörung ohne Mauern:** In die Prozente gehen nur die Lebenspunkte der Gebäude ein (Entscheidung 2026-12-23). Fällt das
  letzte Gebäude, endet der Kampf mit 100 %, auch wenn Mauern stehen.
- **Nicht simuliert:** textuelle Einheiten-Spezialfähigkeiten (Regen, Dodge, Rage, Slow, Auren …),
  Fishfolk-Wasserbonus (kein Wasser-Tile), Clan-Krieg-Bot-Fallback.
- **Vor einem Release:** echte IAP-Prüfung (`services/iap/verify.ts`, `IAP_ALLOW_SANDBOX=false`),
  Account-Löschung mit FK-Audit (`REFERENCES players(id)` ohne `ON DELETE`).
- **Sound:** Cues sind verdrahtet, spielen aber nichts ab; zum Nachrüsten `expo-audio` einhängen (`setSoundPlayer`).
- **Vereinfachungen:** Training ohne Kaserne-Slots, Deploy auf jedem freien Feld, Kampf-Replay nur als
  Zusammenfassung, Redis erst bei mehreren Server-Instanzen, React-Navigation installiert aber ungenutzt.
- **npm audit:** 7 Lücken, 0 kritisch (zod braucht v4, uuid über node-cron/gaxios, minimatch im Expo-Tooling).

## 7. Bewusste Abweichungen vom Briefing

Sonst ist `game-config.json` 1:1 der Appendix. Ergänzt wurden:
- **Schema:** `players.password_hash`, `players.resources_updated_at`, Gebäude-Inventar (Einlagern statt Löschen,
  auch fürs Rathaus), Trainings-Queue, `battles.result` auf VARCHAR(20), FKs von Clan-Krieg und Spenden auf `ON DELETE SET NULL`.
- **Config:** `faction_change.cost_bars`, `economy` (Lager-Caps), Platzierungs- und Baukosten, `combat`
  (Tick, Tempo, Reichweiten, Gebäude-HP), `pvp.matchmaking`, Clan-Banner/Krieg/Wortfilter, Dungeon-Schwierigkeiten
  und Wellen-Generator, Skin-Katalog, IAP-Pakete, `effects` (rein kosmetisch).
- **Verhalten:** Platzieren kostet die Stufe-1-Kosten und startet auf Stufe 0 „im Bau". Clan-Krieg ändert keine
  Solo-Trophäen. Ranglisten-Gleichstand teilt den Rang. Dungeon wird server-seitig auto-aufgelöst (kein Live-Deploy).
  Saison-Belohnung geht an jedes Mitglied der Top-5-Clans. IAP akzeptiert lokal Sandbox-Belege `sandbox:<produkt>:<tx>`.
- Zusätzliche Endpunkte: Inventar, Clan-Liste/Burg/Krieg-Start/Befördern, Skin anwenden, Goldbarren-Pakete.

## 8. Stolperfallen

**Emulator**
- Vor jedem Gerätetest prüfen: `adb shell service check activity` muss „found" melden. Sonst hängt Android
  (Befund 21.12.2026: nach Stunden Laufzeit hing der Systemprozess, der Emulator war nicht mehr bedienbar)
  → `VW_Emulator` stoppen, die eigenen Emulator-Prozesse beenden, Task neu starten (Boot ~10–25 s).
- Wird nach Stunden zäh (Karte 8 statt 20 Bilder/s, `composer` ~90 % CPU): `adb emu kill`, warten bis `VW_Emulator`
  auf „Ready" steht, dann Task starten und `adb reverse` neu setzen. Vorher keiner Lastmessung trauen.
- Log pro Start: `logs/emulator_<Datum>_<Uhrzeit>.log`, es bleiben nur die letzten 5. Androids eigene
  Absturzberichte überleben einen Neustart: `adb shell dumpsys dropbox` (Zeiten in GMT).
- Schnellstart ohne Datei-Speicher (`QuickbootFileBacked = off` in `%USERPROFILE%\.android\advancedFeatures.ini`),
  damit Windows den Android-Speicher nicht auslagert. Sauber beenden mit `adb emu kill`.
- Nach Energiesparmodus/Neustart des PCs laufen die Dienste nicht mehr → `.\dev-up.ps1`.
- Screenshots in der Bash-Shell: `adb exec-out screencap -p > datei.png` (PowerShell-Umleitung zerstört Binärdaten).
- **Angemeldet bleiben (2026-12-25):** Nur eine Ablehnung des Servers meldet ab (`isRejected` in `api/client.ts`), nie eine Störung
  (kein Netz, 429, 5xx). Die erneuerte Anmeldung wird gespeichert. Ohne Verbindung zeigt `App.tsx` das an und versucht es alle 5 s neu.
  `force-stop` meldet also nicht mehr ab. War auf dem Gerät schon jemand angemeldet (`hasAccount`), steht „Anmelden" vorn. Prüfung: `tools/testskripte/anmeldung_pruefen.mjs` (läuft in `alle_tests.sh` mit).
  Kurzlebige Anmeldung zum Testen: Backend mit `JWT_ACCESS_EXPIRES=15s JWT_REFRESH_EXPIRES=60s` starten.
- Bilder über ~2000 px vor dem Ansehen verkleinern (1080×2400 sprengt das Bild-Limit).

**Build und Pakete**
- Nach SDK-Sprüngen legt npm Mobile-Pakete gern verschachtelt unter `apps/mobile/node_modules/` ab
  (doppelte `@types/react`, zu lange C++-Pfade): die Einträge aus `package-lock.json` und den Ordner löschen, `npm install`.
- Root-`package.json` hat `overrides` für `react`/`react-native`; bei jedem SDK-Sprung mitziehen.
- `metro.config.js` ist reiner Expo-Standard, es gibt keine `babel.config.js`.
- `game-config.json` wird per `readFileSync` gelesen, `tsx watch` lädt Änderungen daran nicht neu → Backend neu starten.

**Windows/PowerShell**
- JSON-Bodies mit `Invoke-WebRequest -Body ($obj | ConvertTo-Json -Compress)` senden, nicht mit curl; Fehlertext
  steht in `$_.ErrorDetails.Message`. `$pid` ist schreibgeschützt.
- `pg_ctl ... start` nie an eine Pipe hängen (hängt), Log per `-l`.
- PostgreSQL-BIGINT kommt als String zurück → `Number()` (siehe `server/src/services/mappers.ts`).
- Langpfad-Ordner löschen: `cmd /c rmdir /s /q "\\?\<pfad>"`.

**Blender**
- EEVEE heißt bis 4.x `BLENDER_EEVEE_NEXT`, ab 5.0 `BLENDER_EEVEE`; `lib_iso.setup_eevee()` wählt selbst
  und meldet fehlende Einstellungen.
- 5.2 rendert Gebäude-Schatten ~1–3 % heller als 4.2; abgenommene 4.2-Sprites bleiben, wie sie sind.
