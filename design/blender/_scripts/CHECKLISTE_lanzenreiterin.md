# Checkliste — Lanzenreiterin (Menschen Königreich, Einheit `lancer`)

Skript: `lanzenreiterin_figur.py` (Kopf, Haar und Barett aus dem abgenommenen Entwurf der Langbogenschützin, Rüstung wie bei
der Schildträgerin; gleicher Körper, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/lancer/`.
Vorgabe: Spielwerte (schneller Reiter, ab Rathaus 5, 4 Plätze), `docs/EINHEITEN_PLAN.md` (Brasilianerin), ART_STYLE 2.9.

## v01 — Referenz-Sheet (2026-12-24), wartet auf Abnahme

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [ ] **Person:** Brasilianerin um die 30, bronzefarbene Haut, haselnussbraune Augen, volle Lippen, halbes Lächeln.
- [ ] **Haar** dunkles Kastanienbraun, karamellfarbene Locken, links nach vorn, rechts Goldspange.
- [ ] **Barett** königsblau, schräg, Goldabzeichen, lange helle Feder mit blauer Spitze = Signatur-Accessoire.
- [ ] **Rüstung** voll aus Stahl: Halsberge, zweistufige Schulterplatten, Armschienen, Plattenstiefel mit Goldband; Reithandschuhe.
- [ ] **Waffenrock** königsblau mit Goldsaum, goldenes Hufeisen auf der Brust; kurzer **Reitumhang** bis zur Kruppe.
- [ ] **Lanze** rechts: 117 % der Körperhöhe, blau-helle Spirale, Handschutz aus Stahl, Stahlspitze, blauer Wimpel mit Goldrand.
- [ ] **Pferd:** Schimmel mit silbergrauer Mähne, große braune Augen, starke Beine mit Behang, dunkle Hufe, Goldring am Schweif.
- [ ] **Schabracke** königsblau über Rumpf und Hals, Bogensaum mit Goldborte, goldenes Hufeisen vorn und an beiden Seiten.
- [ ] **Rossstirn** aus Stahl mit Goldrand und blauem Stein; Zaumzeug braun, **Zügel blau** (braune zerteilen von vorn die blaue Fläche).

Regeln für Posen und Bildfolgen:

- Lanze nach außen UND leicht nach hinten neigen (`AX_LA`), sonst steht sie von rechts vor Barett und Feder.
- Der Handschutz sitzt eine Handbreit über der Faust, sonst schneidet er den Unterarm.
- Die Reiterin wird auf z = 0 gebaut, das Pferd um `SITZ` darunter (`pf()`); erst nach den Prüfungen hebt sich alles auf die Hufe.

Prüfungen streng, ohne `soft`: Kopfhöhen 2,54; LANZE-FREI +0,021; GRIFF +0,012; UMHANG +0,078; LOCKEN +0,041; FEDER +0,091;
ZÜGEL +0,017; STIEFEL +0,035; Hufe auf 0; Gesicht in 0/45/315 je 0 verdeckt; sprite_qa 4/4 OK; size_check 257 Strukturen, 0 zu groß.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 16 % | 19 % | 19 % | 16 % |
| Braun (Haut, Haar, Leder zusammen) | 9 % | 8 % | 10 % | 14 % |

## Vorschlag Vor- und Nachteile (wartet auf Freigabe)

Stark: Ansturm (nach 3 Feldern Anlauf bringt der erste Stoß sofort 3 Sekunden Schaden extra), halber Schaden durch Kanonen.
Schwach: halber Schaden gegen Mauern. Der Ansturm ist noch nicht im Spiel, im Dungeon noch nicht gerechnet.
