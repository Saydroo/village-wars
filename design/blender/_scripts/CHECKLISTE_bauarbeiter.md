# Checkliste — Bauarbeiter (Menschen Königreich, Baustellen)

Skript: `militia_figur.py` mit `rolle=bauarbeiter pose=hammer key=0..4` (Körper, Gesicht und Haar des
abgenommenen Milizionärs). Ohne `rolle=` bleibt der Milizionär unverändert.
Bilder: `bauarbeiter_export.py` → `design/blender/units/bauarbeiter/`; `baustelle_anime.py` stellt sie auf.
Er ist keine Kampfeinheit: nur eine Blickrichtung, keine Stufen.

## Aussehen

- [ ] **Strohhut** mit breiter Krempe und blauem Band; Augen und Brauen bleiben frei.
- [ ] **Haar und Bart** rotbraun (Unterschied zum Milizionär), Brauen freundlicher.
- [ ] **Hemd und Rock** königsblau, Gürtel mit Goldschnalle, Lederstulpen, braune Stiefel.
      **Kein Schultergurt:** Er teilt das Blau, dann ist Leder die größte Fläche (ART_STYLE 2.2).
- [ ] **Zimmermannshammer** in der rechten Hand, Stiel ≥ 60 % der Körperhöhe. Kein Schwert, kein Schild.
- [ ] Umrisslinien 1,7-fach (`linie=1.7`), weil er im Spiel nur etwa 41 px groß gezeichnet wird.

## Bewegung

- [ ] Fünf Bilder: 0 Ausholen, 1 und 2 oben, 3 Zuschlagen, 4 Treffer. Ein Schlag dauert 1,2 s (`SCHLAG`).
- [ ] Fußpunkt und Ausschnitt sind in allen Bildern gleich (der Export bricht sonst ab).
- [ ] Der Hammer trifft ein echtes Ziel: Pflock (Abschnitt 1), Zapfen am Riegel (2), Sparrenfuß (3).
- [ ] Er steht auf Boden oder Gerüst; Geländer davor verdeckt ihn richtig, nichts hängt vor dem Gesicht.
- [ ] Große und kleine Baustellen schlagen versetzt.
- [ ] „Effekte reduzieren" zeigt genau ein stehendes Bild (Treffer, ohne Schlagstern).
