# Checkliste — Heilerin (Menschen Königreich, Einheit `healer`)

Skript: `heilerin_figur.py` (abgeleitet aus der abgenommenen `schildtraegerin_figur.py`: gleicher Körper, Kopf,
Fausthaltung, Cel-Shader, Konturen, Prüfungen; Zopf-Bausteine vom Axtkämpfer). Bilder: `design/blender/units/healer/`.
Vorgabe: `docs/EINHEITEN_PLAN.md` (asiatische Frau, ab Rathaus 7, heilt), ART_STYLE 2.9 (Vielfalt).

## v01 — Referenz-Sheet (abgenommen 2026-12-24)

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Person:** ostasiatische Frau um die 30, helle warme Haut, schmales Kinn, dunkelbraune runde Augen,
      innen leicht angehobene Brauen, sanftes Lächeln, Schönheitsfleck auf der linken Wange.
- [x] **Haar** schwarz mit gezeichneten Strähnen: gerader gezackter Pony, lange Strähne rechts, kurze links, dicker
      Flechtzopf über der linken Schulter = Signatur. Goldring oben am Zopf und Goldring vor der Quaste.
- [x] **Blätterkranz** aus Gold, vorn ein blauer Stein.
- [x] **Schleier** königsblau mit Goldsaum, vom Kranz auf den Rücken. Nicht weglassen, ebenso den oberen Zopfring:
      ohne beide ist schräg und von der Seite das schwarze Haar die größte Fläche statt Blau (2.2).
- [x] **Gewand** bodenlang königsblau, doppelter Goldsaum, weite Glockenärmel; Koller, Schulterkappen und Schürze weiß,
      auf der Schürze ein goldener Heilkraut-Zweig.
- [x] **Heilstab** rechts: 113 % der Körperhöhe, goldener Blätterring mit schwebendem blauem Kristall, zwei blaue Bänder.
- [x] **Heiltrank** links am Flaschenhals: runde Flasche, rote Flüssigkeit steht immer waagrecht.
- [x] **Gürtel:** rote und blaue Phiole vorn rechts, Ledertasche mit Verbandsrolle hinten links.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,66; STAB-FREI +0,018; Kristall–Ring +0,040; FLASCHE-FREI +0,089;
ZOPF-FREI +0,043; Augen, Brauen und Mund in 0/315/45 je 0 verdeckt; sprite_qa 4/4 OK; size_check 257/257.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 17 % | 9 % | 20 % | 30 % |
| Schwarzes Haar | 7 % | 7 % | 9 % | 10 % |

Der Farbtest `flaeche3.py` kennt kein schwarzes Haar; bei dunkelhaarigen Figuren Haar eigens messen.

## Werte und Verhalten (freigegeben 2026-12-24)

- Folgt den Verletzten, sonst der nächsten kämpfenden Einheit, und bleibt 2 Felder dahinter (`combat.healer_follow`).
- Stark: heilt den am schwersten Verletzten im Umkreis von 3 Feldern, 30 Leben je Sekunde.
- Schwach: greift nie an, nur 70 Leben, zwei Heilerinnen heilen nie gleichzeitig dieselbe Einheit. Ohne diese Grenze
  schafft eine Armee mit 11 Heilerinnen schon bei 20 Heilung den Albtraum-Dungeon zu 98 %.
- Sind nur noch Heilerinnen übrig, endet der Kampf. Logik `shared/game/healing.ts`, Tests `healing.test.ts`.
- Verworfen: „+50 % Schaden durch Wachtürme“ änderte in der Simulation nichts, sie läuft hinter der Truppe.
- Offen: die Heilung wächst nicht mit der Truppenstufe, nur das Leben (`getUnitCombatStats`).

## Bewegungen v01 (abgenommen 2026-12-24)

- [x] **Stehen:** ruhiger Atem, der Stab steht am Boden, die Flasche pendelt, Zopf, Schleier und Bänder schwingen nach.
- [x] **Laufen:** der Stab geht bei jedem zweiten Schritt mit, das Gewand folgt den Schienbeinen.
- [x] **Heilen 1, Lichtwurf:** Stab weit nach hinten, großer Bogen über den Kopf, die Spitze zeigt zum Verletzten, goldenes Licht löst sich.
- [x] **Heilen 2, Segen:** Heiltrank schwungvoll von unten in die Höhe, das Licht kommt aus der Flasche, der Stab steht am Boden.
- [x] **Jubel** und **Umfallen** (auf den Rücken, der Stab fällt daneben).

Regeln:

- **Stab beim Lichtwurf außen herum führen:** Vor dem Körper verdeckt der Ring das Gesicht. Die Hand greift dabei kürzer (`gr=-0.10`),
  sonst schneidet das Fußende durch den Leib.
- **Flasche seitlich heben,** sonst steckt sie im Ärmel oder hinter dem Zopf. Die Flüssigkeit bleibt in jeder Pose waagrecht (`LOT`).
- **Weißes Unterkleid** hängt an der Gewandfläche (`f_unter`, 0,062 darunter), sonst blitzt es durch das Blau.
- **Heil-Licht:** `licht` in `bewegung_daten.py` zeichnet Schein und Stern an Stab bzw. Flasche. `heil` in `bewegung.json` nennt je Zeitpunkt und
  Richtung den Startpunkt; die App lässt das Licht von dort zum Verletzten fliegen (`battleHeal.ts`): Ring am Boden, Plus-Zeichen, kein Blitzen, keine Zahlen.
- **Augenregel** wie bei Ritter und Katapult: Augen, die nur von der Kante zu sehen sind, werden ausgeblendet.

### Export und Prüfung (2026-12-24)
- 75 Bilder, 268 mit allen Richtungen; sprite_qa 268/268 und 8/8 Posenbilder OK, size_check 257/257 OK, 71 MB im Speicher.
- Blau ist in jeder Pose die größte zusammenhängende Fläche (14 bis 31 %), schwarzes Haar 5 bis 11 %.
- Hingenommen, weil unsichtbar: Gewand berührt den Stiefelschaft (Heilen 07/08, Umfallen 04 bis 06), Flasche die Armschiene (Jubel).
- Das abgenommene Referenz-Blatt ist nach dem Umbau des Skripts pixelgleich.
- Heil-Licht ohne Emulator ansehen: `node tools/testskripte/heil_vorschau.mjs <ordner>` zeichnet mit dem echten App-Code.
- Testkampf auf dem Emulator (2026-12-24): Im Dorf folgt sie den Rittern durch die Bresche bis zum Goldtresor, im Dungeon bleibt sie hinter
  ihnen. Ring und Plus-Zeichen hängen seitdem am Verletzten (`drawMended`), vorher schwebten sie vor Gebäuden. Jubel nur in der Vorschau gesehen.
- Bekannt: Sie folgt dem nächsten Verletzten, auch bei einem Kratzer. Wer weiter als 3 Felder vorn kämpft, wird nicht geheilt. Verworfen: „je
  schwerer verletzt, desto näher“ hebt den Dungeon von 47 auf 82 bis 84 %; mit 16 statt 30 Heilung passt er wieder, dafür sinkt das Dorf unter „ohne Heilerin“.
