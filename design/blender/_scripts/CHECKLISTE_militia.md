# Checkliste — Milizionär (Menschen Königreich)

Skript: `militia_figur.py` (Bauteile aus `cartoon_parts.py`, wie der Archer).
Referenz-Sheet: `design/blender/units/militia/menschen_militia_ref-sheet_vNN.png`.
Nach JEDER Generierung (Posen, Frames, Exporte) gegen diese Liste prüfen.

## Ausrüstung (verbindlich ab Abnahme des Referenz-Sheets)

- [ ] **Eisenhut** (Signatur-Accessoire): matte Stahlkuppel mit umlaufender
      Krempe, EIN kleiner Goldknauf oben. Krempe vorne leicht angehoben —
      Brauen und Augen bleiben aus der Spielkamera (az 0/45/315) frei.
- [ ] **Haar** braun, als schmales Band zwischen Krempe und Brauen sichtbar.
- [ ] **Bart** dunkelbraun, EINE geschlossene Form um Kinn und Kiefer,
      Oberkante knapp unter dem Mund (Mund bleibt frei), hinten offen.
- [ ] **Brauen** leicht entschlossen (innere Enden gesenkt, `brow_tilt` 0.018).
- [ ] **Tunika/Gambeson** Königsblau mit Kragen, kurze Ärmel mit Kappen.
- [ ] **Gürtel** Leder mit EINER Gold-Schnalle vorne.
- [ ] **Rock** Königsblau bis knapp über die Knie.
- [ ] **Stiefel** braunes Leder.
- [ ] **Armschienen** Leder an BEIDEN Unterarmen (Unterschied zum Archer: der
      hat nur links eine).
- [ ] **Schwert** in der RECHTEN Hand, aufrecht, 20° nach außen geneigt:
      Stahlklinge, Parierstange + Knauf Gold, Griff dunkles Leder.
      Länge ≥ 60 % der Figurenhöhe.
- [ ] **Rundschild** an der LINKEN Hand: Vorderseite Königsblau, Holzrand,
      GENAU EIN Gold-Buckel, Rückseite Holz mit Lederriemen.

## Bewusste Abweichungen von PROMPT_TEMPLATES §2

- Rote Schärpe / rotes Stirnband entfallen: ART_STYLE-Farbregel (Königsblau,
  Stahl/Leder, Gold) hat Vorrang, Rot gehört zu keiner Menschen-Rolle.
- Eisenhut statt Stirnband als Signatur (Entscheidung 2026-07-06).

## Eingebaute Prüfungen (Abbruch bei Verstoß)

ARM-FLUCHT, RADIUS-KONTINUITÄT, HAND-SAUM, SCHWERT-Länge, SCHWERT-FREI und
SCHILD-FREI (echter Flächen-Schnitt-Test + Mindestabstand), AUGEN-FREI und
MUND-FREI per Sichtstrahl aus der Spielkamera mit 0.02 Sicherheitsabstand.

## Messwerte v01 (2026-12-20)

| Wert | Ist | Regel |
|---|---|---|
| Figurenhöhe T | 2.622 | — |
| Kopfhöhen (mit / ohne Hut) | 2.56 / 2.83 | 2.0–3.0, Ziel ~2.5 |
| Hut/Schulter-Breite | 0.98 | 0.92–1.15 |
| Schwertlänge | 1.714 = 65 % T | ≥ 60 % |
| Schwert ↔ Körper / Faust | +0.068 / +0.075 | ≥ +0.01 / ≥ 0 |
| Schild ↔ Körper / Faust | +0.085 / +0.027 | ≥ +0.01 / ≥ +0.005 |
| Hand über Rocksaum R / L | +0.046 / +0.038 | ≥ +0.03 |
| Brauen/Augen vom Hut verdeckt | 0 (az 0/45/315) | 0 |
| Mund vom Bart verdeckt | 0 (az 0/45/315) | 0 |
| Farbanteile 3/4-Ansicht | Blau 38 %, Leder/Holz/Bart 24 %, Stahl 23 %, Haut 11 %, Gold 2 % | Blau größte Fläche (Archer: 36–50 %) |

## Offen / zur Abnahme

- [ ] Seitenansicht: Die Schwertspitze ragt hinter dem Hut hervor (Projektion
      der 30°-Kamera, Schwert steht hinter dem Körper) — kein Helmdorn.
