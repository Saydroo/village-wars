# CLAUDE.md — Village Wars

## Art-Regeln
- Bei JEDER Arbeit an Charakter- oder Einheiten-Grafiken zuerst ART_STYLE.md vollständig lesen und alle Regeln darin strikt einhalten.
- Einheiten-Grafiken entstehen nur aus dem abgenommenen Blender-Figur-Skript der Einheit (ART_STYLE.md §4), nie neu gebaut; Ausrüstung und Posen stehen in `design/blender/_scripts/CHECKLISTE_<einheit>.md`.
- Nach jeder Generierung neuer Sprites automatisch "python tools/sprite_qa.py" auf die neuen Dateien ausführen und mir den Report zeigen.
- Warnungen aus dem QA-Report müssen behoben werden, bevor ein Sprite als fertig gilt.
