# Checkliste — Langbogenschützin (Menschen Königreich, Einheit `longbowman`)

Skript: `langbogenschuetzin_figur.py` (abgeleitet aus der abgenommenen `armbrustschuetze_figur.py`: gleicher
Körper, Kopf, Fausthaltung, Cel-Shader, Konturen, Prüfungen). Bilder: `design/blender/units/longbowman/`.
Vorgabe: Spielwerte (Fernkampf, ab Rathaus 4), Fraktionsblatt Menschen, ART_STYLE 2.9 (Vielfalt).

## v01 — Referenz-Sheet (2026-12-24), wartet auf Abnahme

Ausrüstung (jede Pose und jeder Skin muss sie zeigen):

- [x] **Person:** Frau um die 30, brasilianisch, bronzefarbene Haut, haselnussbraune Augen mit Wimpernbogen,
      geschwungene Brauen, volle Lippen, selbstbewusstes halbes Lächeln.
- [x] **Haar** kastanienbraun mit karamellfarbenen Ringellocken bis zum Nacken, Seitenscheitel. Links fällt es
      nach vorn, rechts (Zughand) hält es eine Goldspange mit blauem Stein zurück; goldener Ohrtropfen.
- [x] **Barett** königsblau, schräg nach rechts hinten, Goldrand, Goldabzeichen mit blauem Stein; lange
      cremefarbene Feder mit blauer Spitze = Signatur-Accessoire.
- [x] **Waffenrock** königsblau, Puffschultern mit Goldband, Goldsaum mit Flechtborte darüber.
- [x] **Umhang** königsblau bis zur Wade, Goldsaum, Goldbrosche links. Nicht weglassen: ohne ihn ist von hinten
      das Haar die größte Fläche.
- [x] **Langbogen** links: 115 % der Körperhöhe, schlichtes D aus honigfarbenem Eibenholz, blauer Griff,
      Goldringe, helle Hornspitzen. (Der Bogenschütze hat einen kurzen, geschwungenen Bogen.)
- [x] **Hüftköcher** rechts hinten, drei lange Pfeile mit hellen Federn; Schulterriemen, Gürteltasche.
- [x] Armschienen aus Leder, Schießhandschuh rechts, dunkelblaue Stiefel mit Goldband.

Für Posen: **Holz nach vorn, Sehne nach hinten, wie beim Schuss** (Korrektur des Nutzers beim Bogenschützen, v10).
Das Skript bricht ab, wenn `AUS_BO` nicht nach vorn zeigt. In allen vier Spielrichtungen prüfen, auch von hinten.
Der Bogen ist oben nach außen geneigt, sonst verschmilzt er im Umriss mit Kopf und Körper.

Prüfungen (alle streng, ohne `soft`): Kopfhöhen 2,54; BOGEN-FREI +0,126; Sehne +0,158; KOECHER-FREI +0,030;
UMHANG-FREI +0,014; LOCKEN-FREI +0,125; FEDER-FREI +0,091; AUGEN-FREI in 0/315/45 je 0 verdeckt; PONY-FREI
höchstens 16 % der Brauen (Grenze 20 %), Augen 0; sprite_qa 4/4 OK.

| Größte zusammenhängende Fläche | Front | 3/4 | Seite | Rücken |
|---|---|---|---|---|
| Blau | 15 % | 14,3 % | 21 % | 23 % |
| Braun (Haar, Leder und Hautschatten zusammen) | 8 % | 13,9 % | 12 % | 18 % |
