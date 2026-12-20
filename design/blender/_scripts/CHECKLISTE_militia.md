# Checkliste — Milizionär (Menschen Königreich)

Skript: `militia_figur.py` (Bauteile aus `cartoon_parts.py`, wie der Archer).
Referenz-Sheet: `design/blender/units/militia/menschen_militia_ref-sheet_vNN.png`.
Nach JEDER Generierung (Posen, Frames, Exporte) gegen diese Liste prüfen.

## Ausrüstung (verbindlich ab Abnahme des Referenz-Sheets)

- [ ] **Eisenhut** (Signatur-Accessoire): matte Stahlkuppel mit Längskamm und
      flacher, gerollter Krempe (seitlich/hinten leicht hängend), EIN Goldknauf oben. Krempe vorne leicht angehoben —
      Brauen und Augen bleiben aus der Spielkamera (az 0/45/315) frei.
- [ ] **Haar** braun, als schmales Band zwischen Krempe und Brauen sichtbar,
      hinten bis zum Nacken (kein kahler Hinterkopf in az135/az225).
- [ ] **Bart** dunkelbraun, EINE geschlossene Form um Kinn und Kiefer,
      Oberkante knapp unter dem Mund (Mund bleibt frei), Unterkante in
      Strähnen-Lappen mit leichter Kinnspitze, breiter kantiger Kiefer.
- [ ] **Schnauzer** dunkelbraun, kräftig, Mitte mit kleiner Kerbe, Enden
      hängen seitlich herab und laufen in den Bart. Mundlinie bleibt frei.
- [ ] **Augen** mit schweren Oberlidern (Haut, innen tiefer): entschlossener Blick.
- [ ] **Brauen** dick und buschig, innen dick und tief, außen schmal und höher
      (Stirnrunzeln).
- [ ] **Tunika/Gambeson** Königsblau mit Kragen, gepolsterte Brust,
      kurze Ärmel mit Polster-Kappen.
- [ ] **Schulterriemen** Leder, rechte Schulter → linke Hüfte, vorne und hinten.
- [ ] **Gürtel** Leder mit EINER Gold-Schnalle vorne.
- [ ] **Rock** dunkles Königsblau bis knapp über die Knie, gewellter Saum.
- [ ] **Hose** dunkles Königsblau (keine nackten Beine).
- [ ] **Stiefel** braunes Leder, klobig, umgeschlagene dunkle Stulpe,
      Fußspitzen leicht nach außen.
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
MUND-FREI per Sichtstrahl aus der Spielkamera mit 0.02 Sicherheitsabstand;
MUND-FREI prüft zusätzlich, dass der Schnauzer die Mundlinie nicht verdeckt.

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

## Messwerte v02 (2026-12-20, Stil-Überarbeitung „weniger Lego")

| Wert | Ist | Regel |
|---|---|---|
| Figurenhöhe T | 2.667 | — |
| Kopfhöhen (mit / ohne Hut) | 2.49 / 2.88 | 2.0–3.0, Ziel ~2.5 |
| Hut/Schulter-Breite | 0.92 | 0.92–1.15 |
| Schwertlänge | 1.771 = 66 % T | ≥ 60 % |
| Schwert ↔ Körper / Faust | +0.070 / +0.056 | ≥ +0.01 / ≥ 0 |
| Schild ↔ Körper / Faust | +0.090 / +0.015 | ≥ +0.01 / ≥ +0.005 |
| Hand über Rocksaum R / L | +0.048 / +0.040 | ≥ +0.03 |
| Brauen/Augen vom Hut verdeckt | 0 (az 0/45/315) | 0 |
| Mund vom Bart verdeckt | 0 (az 0/45/315) | 0 |
| Farbanteile 3/4-Ansicht | Blau 34 %, Leder/Holz/Bart 29 %, Stahl 27 %, Haut 8 %, Gold 3 % | Blau größte Fläche (Archer: 36–50 %) |

## v03 (2026-12-20, Nutzerwunsch „Schnauzer + Gesicht markanter")

Schnauzer, schwere Oberlider, dicke Brauen, breiterer Kiefer; Mund 0.025
tiefer und etwas schmaler (Platz unter dem Schnauzer). Körpermaße wie v02.
Farbanteile 3/4-Ansicht: Blau 34 %, Leder/Holz/Bart 31 %, Stahl 24 %,
Haut 7 %, Gold 3 %.

Stil v02/v03 gilt nur für den Milizionär. Wird er abgenommen, muss der Archer
nachziehen (Material/Licht, Hose, Stiefel) — für Lauf/Idle braucht das die
fehlende Mixamo-Datei `char1_walk.fbx`.

## Offen / zur Abnahme

- [ ] Seitenansicht: Die Schwertspitze ragt hinter dem Hut hervor (Projektion
      der 30°-Kamera, Schwert steht hinter dem Körper) — kein Helmdorn.
