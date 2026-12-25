# Einheiten-Plan (freigegeben 2026-12-24)

Vorgabe von Ufuk (2026-12-24): Menge deutlich verkleinern, ähnliche Einheiten herausnehmen, auch schon designte,
und durch volkseigene ersetzen, bei allen Völkern.

Regel: Jede Einheit hat im Volk genau eine Aufgabe, die keine andere hat. Menschen 12 (Allrounder), jedes andere Volk 10.
Die Ideen der anderen Völker stammen aus Ufuks Übersichtsbildern (`design/referenzen/fraktionen/`). * = schon in der Config.

## Menschen: 36 -> 12

| Einheit | Rathaus | Aufgabe | Wer | Figur |
|---|---|---|---|---|
| Milizionär | 1 | Plünderer | hellhäutiger Mann, braunes Haar und Bart | fertig |
| Bogenschütze | 2 | Reichweite | hellhäutiger Mann, brauner Bart, Kapuze | fertig |
| Speerkämpfer | 2 | gegen Einheiten | junger Inder, schwarzbraunes Haar, Kinnbart | fertig |
| Axtkämpfer | 3 | Mauerbrecher | blonder Mann mit Mähne und Bart | fertig |
| Schildträgerin | 3 | fängt Schüsse ab | dunkelhäutige Frau, gedrehte Strähnen | fertig |
| Armbrustschütze | 3 | Turmknacker | asiatischer Mann, schwarzes Haar | fertig |
| Ritter | 4 | zäher Nahkämpfer | dunkelhäutiger Mann um die 40, schwarzer Vollbart | fertig |
| Lanzenreiterin | 5 | schnell, Ansturm | Brasilianerin, bronzefarbene Haut, Locken | fertig |
| Katapult | 6 | Belagerung aus der Ferne | zwei Bediener: brasilianischer Mann und arabischer Mann | fertig |
| Heilerin | 7 | Heilung | asiatische Frau | fertig |
| Magier | 8 | Flächenschaden | dunkelhäutiger Mann | fertig |
| Erzengel | 10 | stärkste Einheit, heilt und schlägt zu | hellhäutige Frau | Figur v03 abgenommen, Bewegungen v01 im Spiel (2026-12-25, wartet auf Abnahme) |

**Vielfalt ist Pflicht** (Ufuk, 2026-12-24, „sehr wichtig"): Unter den Menschen müssen hellhäutige, dunkelhäutige, asiatische und
brasilianische Frauen und Männer vorkommen. Ändert sich eine Figur in der Spalte „Wer", muss eine andere die Gruppe übernehmen.

Weggefallen (24):

| Einheiten | Grund |
|---|---|
| Langbogenschützin | gleiche Aufgabe und Stärke wie Bogenschütze; Bogentechnik und Bewegungen gehen an die Elitebogenschützin der Elfen (Vorlage: `git show 45f632f`) |
| Paladin, Königsgarde, Champion, Runenritter, Hauptmann | stärkere Ritter ohne eigene Aufgabe |
| Berserker | gehört zu den Orks, dort gibt es ihn schon |
| Kanonier, Schnellfeuerkanone, Feuerwerfer, Belagerungsschütze | Pulver und Dampf gehören zu den Zwergen, sonst wie Katapult und Magier |
| Leichte und Schwere Kavallerie, Ritter des Ordens, Belagerungsritter | ein Reiter genügt: Lanzenreiterin |
| Rammbock, Trebuchet, Ballista, Belagerungsturm | wie Axtkämpfer, Katapult und Schildträgerin |
| Hoher Magier, Weiße Hexe | stärkere Fassung von Magier und Heiler |
| Drachenreiter | gehört zu den Drachenmenschen |
| Spion, Ingenieur | ihre Fähigkeiten gibt es im Kampf nicht |

## Andere Völker: je 10 eigene statt 5 gemeinsamer und 2 eigener

| Volk | Einheiten |
|---|---|
| Elfen | Elfenkrieger, Waldschütze*, Schildkriegerin, Klingentänzer*, Elitebogenschützin, Hirschreiter, Druide (heilt), Waldhexe, Baumwächter (Mauern), Phönix |
| Zwerge | Axtzwerg*, Axtwerfer, Schildträger, Flintenschütze, Sprengmeister, Runenschmied* (stärkt), Dampfbohrer (Mauern), Lavamagier, Kampfkessel, Gyrokopter |
| Orks | Ork-Schläger*, Speerwerfer, Berserker*, Wolfsreiter, Schamane (heilt), Blutmagier, Steinkatapult, Oger, Troll, Mantikor |
| Untote | Skelettsoldat*, Skelettbogenschütze, Zombie, Geist*, Skelettritter, Nekromant (erweckt), Seelenkanone, Gargoyle, Grabgolem, Todesdrache |
| Riesen | Keulenkrieger, Speerwerfer, Steinriese*, Felswerfer*, Säbelzahnreiter, Mammutreiter, Runenpriester (heilt), Frostriese, Sturmriese, Titan |
| Fischmenschen | Gezeitenkämpfer*, Harpunenschütze, Netzwerfer*, Seepferdreiter, Korallenheiler, Wellenrufer, Blasenwerfer, Naga-Krieger, Tiefenlauerer, Krakenmonarch |
| Drachenmenschen | Drakonier, Schilddrakonier, Drachenbrut*, Kristallschütze, Feuermagier, Kristallzauberer (heilt), Wyvernreiter, Feuerkatapult, Flammendrache*, Drachenlord |

Insgesamt 82 Einheiten, 12 fertig (alle Menschen), 70 offen.

## Reihenfolge

1. Erledigt 2026-12-24: die 24 Menschen-Einheiten sind aus Config, Texten und Tests, die Figur der Langbogenschützin ist gelöscht.
2. Erledigt 2026-12-25: alle 12 Menschen-Figuren sind gebaut. Als Nächstes Volk für Volk, zuerst die Palette des Volks festlegen.
3. Ein anderes Volk behält Milizionär, Bogenschütze, Ritter, Katapult und Heilerin, bis seine eigenen Einheiten fertig sind.
4. Werte und Freischaltung je Einheit wie bisher erst simulieren, dann freigeben.

Im Kampf wirken bisher nur Schaden, Heilung, Flächenschaden, Reichweite, Tempo, Ansturm sowie Vor- und Nachteile. Fliegen, Wut,
Ausweichen, Erwecken und Stärken müssen erst gebaut werden, jeweils zusammen mit der ersten Einheit, die sie braucht.
