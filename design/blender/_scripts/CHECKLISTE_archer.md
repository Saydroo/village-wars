# Checkliste — Archer (Menschen Königreich)

Offene, **nicht blockierende** Feinschliff-Punkte am freigegebenen Kopf
(Kopf abgenommen am 2026-07-07). Bewusst zurückgestellt, beim nächsten
Kopf-/Sheet-Durchgang mitnehmen — kein Blocker für das v06-Sheet.

- [ ] **Feder-Ansatz etwas höher setzen.** Der Basispunkt der Goldfeder sitzt
      aktuell leicht zu tief an der Kapuze; Ansatz um ein Stück nach oben
      wandern lassen (in `unit_sheet_archer.py`: `fbase`-Phi bzw. z-Anteil des
      Ellipsoid-Ansatzpunkts anheben, Feder-Asserts bleiben gültig).
- [x] ~~**Kinnbart: leichte Fleckigkeit an der Unterkante glätten.**~~
      Entfällt mit v11: der Anime-Bogenschütze ist bartlos wie v10.

---
Erledigte/abgenommene Punkte am Kopf: Decal-Mund (glatte Fläche, dünne dunkle
Lächel-Linie), gerade Goldfeder mit Assert, geschlossene Kapuze ohne sichtbare
Kopfhaut, Schnauzer entfernt, Kinnbart zu den Mundwinkeln offen.

## v11 — Anime-Look (2026-12-21, Nutzer: „mach den Anime look weiter")

Neues Skript `archer_figur.py`, abgeleitet aus `militia_figur.py` (Milizionär
bleibt unverändert). Gleicher Körper und Stil wie der abgenommene Milizionär v09
(Gambeson-Rumpf, Polster-Schultern, Stiefel, Fäustlinge; Cel-Shader, farbige
Konturen, EEVEE). Ausrüstung und Design wie v10:

- [x] **Kapuze** „robinhood" mit gerader Goldfeder (`cp.build_hood`, unverändert).
      Haarkappe unter dem Stoff wird entfernt (stieß sonst hinten durch).
- [x] **Haar** nur als Anime-Pony (5 Büschel + 4 Deckbüschel) und je eine
      Seitensträhne vor dem Ohr — Rest liegt unter der Kapuze.
- [x] **Gesicht** jung, bartlos, freundlich: große offene Anime-Augen (Lidkante
      fast waagrecht), gebogene schmale Brauen, kleine Nase, Lächel-Linie.
- [x] **Langbogen** aufrecht in der linken Faust, 73 % der Körperhöhe,
      Sehne innen-vorn, Goldspitzen (Bauweise v10).
- [x] **Köcher** auf dem Rücken über der linken Schulter, 3 Pfeile mit
      Goldspitzen; Lage aus den echten Rückenpunkten berechnet, liegt auf dem
      Riemen auf. Riemen linke Schulter → rechte Hüfte.
- [x] **Armschiene** nur am linken Unterarm.

Prüfungen (Blender 5.2): Kopfhöhen 2,66; BOGEN-FREI +0,113; Bogenholz →
Armschiene +0,007, sichtbare Arm-Haut +0,156; SEHNE-FREI +0,096 (Schiene
+0,034); KOECHER-FREI +0,032 (Riemen +0,009); HAAR-KAPUZE +0,016; AUGEN-FREI
az0/315/45 je 0 verdeckt; PONY-FREI ≤ 1 %; sprite_qa 4/4 OK.
Farbanteile 3/4: Blau 45 %, Braun 34 %, Haut 16 %, Gold 1 %.

- [ ] Referenz-Sheet v11 (`menschen_archer_ref-sheet_v11.png`): Abnahme durch Nutzer.
- [ ] Danach: Posen (Stehen, Laufen, Angriff, Sieg), Bildfolgen 4 Richtungen,
      App-Einbau (ersetzt Mixamo-Lauf/Idle und alte Angriffsbilder).
- Hinweis: In der neutralen Referenzhaltung liegt der Bogen in der
  3/4-Silhouette nah am Körper (wie v10); die Posen müssen ihn seitlich
  abstehen lassen (ART_STYLE 2.5).
