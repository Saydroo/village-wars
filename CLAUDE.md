# CLAUDE.md — Village Wars

## Art-Regeln
- Bei JEDER Arbeit an Grafiken (Charaktere, Einheiten, Gebäude, Mauern, sonstige Strukturen) zuerst ART_STYLE.md vollständig lesen und alle Regeln darin strikt einhalten.
- Einheiten-Grafiken entstehen nur aus dem abgenommenen Blender-Figur-Skript der Einheit (ART_STYLE.md §4), nie neu gebaut; Ausrüstung und Posen stehen in `design/blender/_scripts/CHECKLISTE_<einheit>.md`.
- Nach jeder Generierung neuer Sprites automatisch "python tools/sprite_qa.py" auf die neuen Dateien ausführen und mir den Report zeigen.
- Warnungen aus dem QA-Report müssen behoben werden, bevor ein Sprite als fertig gilt.
- Keine Struktur ist größer als das Rathaus; vor jeder Abnahme `python tools/size_check.py` ausführen (ART_STYLE.md 2.7).
- Jede Struktur hat genau so viele Stufen wie das Rathaus (aktuell 10), jede mit eigener Grafik (ART_STYLE.md 2.8).
- Strukturen und Einheiten der Stufe N folgen in Farbton und Motiv dem Thema der Rathausstufe N (ART_STYLE.md 2.8).
